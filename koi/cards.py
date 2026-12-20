"""Live profile cards: GitHub Stats and Pinned Projects.

    GITHUB_TOKEN=... python3 koi/cards.py <user> <out_dir>

Run daily by .github/workflows/koi.yml, which pushes the SVGs to the output branch.
"""
import importlib.util
import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("make_cards", ROOT / "assets/cards/make_cards.py")
mc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mc)

# name on the card, repo (None = private), blurb lines, icon
PINNED = [
    ("CrediPay", "UPI-Credit-Score-for-Small-Shops-", ["UPI Credit Score for", "Small Shops"], "credipay"),
    ("AuraLoop", "finance-controller", ["Gen-Z Finance", "Prototype"], "aura"),
    ("Campus Connect ERP", None, ["MLRIT ERP Portal"], "erp"),
]
ERP_LANG = ("TypeScript", "#3178c6")

QUERY = """query($login:String!){
  user(login:$login){
    contributionsCollection{
      totalCommitContributions restrictedContributionsCount
      contributionCalendar{ totalContributions weeks{ contributionDays{ contributionCount } } }
    }
    pullRequests{ totalCount }
    issues{ totalCount }
    %s
  }
}"""
REPO = 'r%d: repository(name:"%s"){ stargazerCount primaryLanguage{ name color } }'


def fetch(user):
    repos = " ".join(REPO % (i, r) for i, (_, r, _, _) in enumerate(PINNED) if r)
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY % repos, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        out = json.load(r)
    if out.get("errors"):
        raise SystemExit(out["errors"])
    return out["data"]["user"]


def short(n):
    return f"{n/1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


ICON_COMMIT = f'<circle r="5" fill="none" stroke="{mc.RED}" stroke-width="2"/><path d="M-10,0 H-5 M5,0 H10" stroke="{mc.RED}" stroke-width="2"/>'
ICON_PR = f'<circle cx="-4" cy="-6" r="2.5" fill="none" stroke="{mc.RED}" stroke-width="1.8"/><circle cx="-4" cy="6" r="2.5" fill="none" stroke="{mc.RED}" stroke-width="1.8"/><circle cx="5" cy="6" r="2.5" fill="none" stroke="{mc.RED}" stroke-width="1.8"/><path d="M-4,-3.5 V3.5 M5,3.5 V-2 C5,-5 3,-6 0,-6" fill="none" stroke="{mc.RED}" stroke-width="1.8"/>'
ICON_ISSUE = f'<circle r="7" fill="none" stroke="{mc.RED}" stroke-width="1.8"/><circle r="1.8" fill="{mc.RED}"/>'
ICON_STAR = f'<path d="M0,-8 L2.4,-2.5 L8,-2.4 L3.6,1.2 L5,7 L0,3.8 L-5,7 L-3.6,1.2 L-8,-2.4 L-2.4,-2.5 Z" fill="{mc.RED}"/>'


def stats(u):
    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]][-52:]
    contrib = cal["totalContributions"]
    active = sum(1 for d in days if d) / max(1, len(days))

    rows = [("Commits (last year)", short(cc["totalCommitContributions"]), ICON_COMMIT),
            ("Total PRs", short(u["pullRequests"]["totalCount"]), ICON_PR),
            ("Total Issues", short(u["issues"]["totalCount"]), ICON_ISSUE),
            ("Contributions (last year)", short(contrib), ICON_STAR)]
    lines = []
    for i, (label, val, icon) in enumerate(rows):
        y = 104 + i * 36
        lines.append(f'<g transform="translate(262,{y-5})">{icon}</g>'
                     f'<text x="282" y="{y}" font-family="{mc.SANS}" font-size="14" fill="{mc.MUTED}">{label}</text>'
                     f'<text x="494" y="{y}" text-anchor="end" font-family="{mc.SANS}" font-size="17" font-weight="600" fill="{mc.TEXT}">{val}</text>')

    cx, cy, r = 128, 148, 62
    circ = 2 * 3.14159 * r
    arc = circ * max(0.04, active)
    ring = f'''  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#2a1a1f" stroke-width="9"/>
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{mc.RED}" stroke-width="9" stroke-linecap="round"
    stroke-dasharray="{arc:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})"/>
  <text x="{cx}" y="{cy+r+30}" text-anchor="middle" font-family="{mc.SANS}" font-size="12" fill="{mc.DIM}">{active*100:.0f}% of days active</text>'''

    peak = max(weeks) or 1
    bw = 456 / len(weeks)
    bars = []
    for i, n in enumerate(weeks):
        h = 3 + 34 * n / peak
        bars.append(f'<rect x="{30 + i*bw:.1f}" y="{300 - h:.1f}" width="{bw*0.55:.1f}" height="{h:.1f}" rx="1" fill="{mc.RED}" opacity="{0.35 + 0.65*n/peak:.2f}"/>')

    body = f'''{mc.title(20, 44, "GitHub Stats", mc.ICON_BARS)}
{ring}
  <clipPath id="ringclip"><circle cx="{cx}" cy="{cy}" r="{r-9}"/></clipPath>
  <g clip-path="url(#ringclip)">{mc.art("avatar", cx-r+6, cy-r+6, 2*r-12, 2*r-12)}</g>
  {"".join(lines)}
  {"".join(bars)}
  <text x="490" y="316" text-anchor="end" font-family="{mc.SANS}" font-size="10" fill="{mc.DIM}">weekly contributions · updated {date.today():%d %b %Y}</text>'''
    label = (f"GitHub stats: {cc['totalCommitContributions']} commits in the last year, "
             f"{u['pullRequests']['totalCount']} pull requests, {u['issues']['totalCount']} issues, "
             f"{contrib} contributions in the last year, active on {active*100:.0f}% of days.")
    return mc.card(520, 320, label, body)


def glyph(kind):
    R, P = mc.RED, mc.PINK
    if kind == "credipay":
        return f'<path d="M9,-9 A12,12 0 1,0 9,9" fill="none" stroke="{R}" stroke-width="5" stroke-linecap="round"/><path d="M-2,-4 L6,-4 M-2,4 L6,4" stroke="{P}" stroke-width="2" stroke-linecap="round"/>'
    if kind == "aura":
        return (f'<circle r="11" fill="none" stroke="{R}" stroke-width="3" stroke-dasharray="52 18">'
                f'<animateTransform attributeName="transform" type="rotate" values="0;360" dur="6s" repeatCount="indefinite"/></circle>'
                f'<circle r="5" fill="none" stroke="{P}" stroke-width="2"/>')
    return f'<path d="M-12,-4 L0,-11 L12,-4 Z M-10,9 H10 M-8,-2 V7 M-3,-2 V7 M3,-2 V7 M8,-2 V7" fill="{R}" stroke="{R}" stroke-width="2" stroke-linejoin="round"/>'


def pinned(u):
    tiles = []
    for i, (name, repo, blurb, kind) in enumerate(PINNED):
        x, y, w, h = 22 + i * 228, 70, 216, 156
        if repo:
            info = u[f"r{i}"]
            lang = info["primaryLanguage"] or {"name": "—", "color": mc.DIM}
            lname, lcol = lang["name"], lang["color"] or mc.DIM
            right = f'<g transform="translate({x+w-38},{y+h-22})">{ICON_STAR.replace(mc.RED, mc.MUTED)}</g><text x="{x+w-14}" y="{y+h-17}" text-anchor="end" font-family="{mc.SANS}" font-size="12" fill="{mc.MUTED}">{info["stargazerCount"]}</text>'
        else:
            lname, lcol = ERP_LANG
            right = f'<text x="{x+w-14}" y="{y+h-17}" text-anchor="end" font-family="{mc.SANS}" font-size="12" fill="{mc.MUTED}">live &#8599;</text>'
        nsize = 15 if len(name) < 14 else 13.5
        desc = "".join(f'<text x="{x+66}" y="{y+52 + j*16}" font-family="{mc.SANS}" font-size="12" fill="{mc.MUTED}">{t}</text>' for j, t in enumerate(blurb))
        tiles.append(f'''  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#130c10" stroke="{mc.LINE}"/>
  <rect x="{x+14}" y="{y+16}" width="40" height="40" rx="9" fill="#1f1216" stroke="{mc.LINE}"/>
  <g transform="translate({x+34},{y+36})">{glyph(kind)}</g>
  <text x="{x+66}" y="{y+32}" font-family="{mc.SANS}" font-size="{nsize}" font-weight="600" fill="{mc.TEXT}">{name}</text>
  {desc}
  <circle cx="{x+20}" cy="{y+h-21}" r="5" fill="{lcol}"/>
  <text x="{x+31}" y="{y+h-17}" font-family="{mc.SANS}" font-size="12" fill="{mc.MUTED}">{lname}</text>
  {right}''')
    body = f'''{mc.title(16, 40, "Pinned Projects", ICON_PIN_SMALL)}
  <text x="702" y="46" text-anchor="end" font-family="{mc.SANS}" font-size="13" fill="{mc.DIM}">View all &#8594;</text>
{chr(10).join(tiles)}'''
    return mc.card(720, 250, "Pinned projects: CrediPay, a UPI credit score for small shops; AuraLoop, a Gen-Z finance prototype; Campus Connect ERP, the MLRIT ERP portal.", body)


ICON_PIN_SMALL = mc.ICON_PIN
SLICES = [(0, 244), (244, 472), (472, 720)]   # cut halfway between the project tiles


def main():
    user, out = sys.argv[1], sys.argv[2]
    if "--data" in sys.argv:
        u = json.loads(Path(sys.argv[sys.argv.index("--data") + 1]).read_text())
    else:
        u = fetch(user)
    os.makedirs(out, exist_ok=True)
    Path(out, "stats.svg").write_text(stats(u))
    card = pinned(u)
    Path(out, "pinned.svg").write_text(card)
    # one slice per project, so each can link to its own repo in the README
    for i, (x0, x1) in enumerate(SLICES, 1):
        Path(out, f"pinned-{i}.svg").write_text(card.replace(
            'width="720" height="250" viewBox="0 0 720 250"',
            f'width="{x1 - x0}" height="250" viewBox="{x0} 0 {x1 - x0} 250"', 1))
    print(f"wrote stats.svg, pinned.svg and {len(SLICES)} pinned slices to {out}")


if __name__ == "__main__":
    main()
