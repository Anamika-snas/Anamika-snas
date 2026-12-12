#!/usr/bin/env python3
"""Koi pond contribution graph — a watercolor pond.

Each day is a patch of water. More contributions -> deeper, darker water.
One kohaku koi swims from square to square like the snake game, eating every
day you contributed; the pond refills and it starts again. It grows as it eats,
and its full size depends on your yearly contributions (full at FULL_AT). Animated SVG (SMIL), no JS, no web
fonts, so it renders inside a GitHub README <img>.

Usage:
  GITHUB_TOKEN=... python3 koi.py <user> <out_dir>          # fetch from GitHub
  python3 koi.py <user> <out_dir> --data calendar.json      # use saved GraphQL JSON
  add --bg picture.jpg to paint the pond with a picture
"""
import datetime
import json
import math
import os
import sys
import urllib.request

FULL_AT = 1000            # contributions for a fully grown koi
MIN_SIZE, MAX_SIZE = 0.40, 0.85
SPEED = 95               # px per second while swimming
MAX_LOOP = 70            # seconds; speed up if the route is longer
CELL, GAP = 11, 3
STEP = CELL + GAP
MX, MT, MB = 34, 30, 54   # pond margins: sides, top, bottom (footer lives in bottom)

SERIF = "'Hiragino Mincho ProN','Yu Mincho','Noto Serif JP',Georgia,'Times New Roman',serif"

# The pond is a painting: same teal water in both modes. Only the footer text changes.
POND = {
    "base": ("#2a9a9c", "#137080", "#0b4b60"),           # centre -> edge
    "blot": ("#3fb3ad", "#0d5c70", "#1b8a8f"),             # watercolor blooms
    "water": ["#c4f1e8", "#a3e6da", "#52b8b8", "#13627c", "#05263b"],
    "shadow": "#05303f",
    "pad": ("#c8df3a", "#97c22e", "#6f9c22"),              # light, mid, vein
    "foam": "#e9fbf7",
    "rim": "#0b4b60",
}
FOOTER = {
    "koi": {"ink": "#0f4a57", "muted": "#4f8790"},
    "koi-dark": {"ink": "#d6f2ee", "muted": "#7fb3b5"},
}
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{
contributionCount contributionLevel date}}}}}}"""

# koi pointing +x: head at x=+28, tail tip at x=-66
BODY = ("M28,0 C28,-6.5 21,-10 11,-10 C-1,-10 -14,-7.5 -25,-4 "
        "C-31,-2 -35,0 -35,0 C-35,0 -31,2 -25,4 "
        "C-14,7.5 -1,10 11,10 C21,10 28,6.5 28,0 Z")
TAIL = ("M-32,0 C-40,-4 -48,-13 -66,-15 C-58,-9 -54,-4 -56,0 "
        "C-54,4 -58,9 -66,15 C-48,13 -40,4 -32,0 Z")
FIN = "M0,0 C-1,-11 -10,-17 -19,-17 C-15,-12 -10,-6 -6,0 Z"   # pectoral, rooted at 0,0


def fetch(user):
    token = os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def calendar(data):
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def fin_stripes(n, length, spread):
    return "".join(
        f'<path d="M-2,0 Q{-length * 0.55:.1f},{-spread * (k + 1) / n * 0.7:.1f} {-length:.1f},{-spread * (k + 1) / n:.1f}"/>'
        for k in range(n))


def koi(tid, size):
    cid = f"kb-{tid}"
    fin = f"""<path d="{FIN}" fill="#fdf7ef" fill-opacity="0.92"/>
      <g stroke="#e9c9b5" stroke-width="0.45" fill="none" opacity="0.9">{fin_stripes(5, 17, 16)}</g>"""
    return f"""<g transform="scale({size:.3f})">
  <defs><clipPath id="{cid}"><path d="{BODY}"/></clipPath></defs>
  <!-- tail -->
  <g>
    <path d="{TAIL}" fill="#fdf7ef" fill-opacity="0.9"/>
    <g stroke="#ecc8b0" stroke-width="0.5" fill="none" opacity="0.85">
      <path d="M-33,0 C-42,-3 -50,-8 -62,-12"/><path d="M-33,0 C-43,-1.5 -50,-4 -58,-6"/>
      <path d="M-33,0 C-43,1.5 -50,4 -58,6"/><path d="M-33,0 C-42,3 -50,8 -62,12"/>
    </g>
    <path d="M-34,-1 C-40,-6 -46,-10 -52,-11" stroke="#f08a4c" stroke-width="1.2" fill="none" opacity="0.5"/>
    <animateTransform attributeName="transform" type="rotate" values="-14 -32 0;14 -32 0;-14 -32 0" dur="1.8s" repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1"/>
  </g>
  <!-- pectoral fins -->
  <g transform="translate(8,-8)"><g>{fin}
    <animateTransform attributeName="transform" type="rotate" values="0;-22;0" dur="1.8s" repeatCount="indefinite"/></g></g>
  <g transform="translate(8,8) scale(1,-1)"><g>{fin}
    <animateTransform attributeName="transform" type="rotate" values="0;-22;0" dur="1.8s" begin="-0.9s" repeatCount="indefinite"/></g></g>
  <!-- small pelvic fins -->
  <path d="M-12,-6 C-15,-11 -20,-12 -23,-11 C-20,-9 -17,-7 -15,-5 Z" fill="#fdf7ef" fill-opacity="0.85"/>
  <path d="M-12,6 C-15,11 -20,12 -23,11 C-20,9 -17,7 -15,5 Z" fill="#fdf7ef" fill-opacity="0.85"/>
  <!-- body -->
  <path d="{BODY}" fill="#fbf3e6"/>
  <g clip-path="url(#{cid})" filter="url(#rough-{tid})">
    <ellipse cx="17" cy="0" rx="8.5" ry="7.2" fill="#e4501d"/>
    <path d="M7,-11 C4,-5 6,-1 2,2 C-2,5 -7,3 -8,-1 C-9,-6 -5,-11 7,-11 Z" fill="#ee7426"/>
    <path d="M-4,4 C-6,9 -12,11 -15,8 C-17,5 -14,2 -9,1 C-7,0 -5,1 -4,4 Z" fill="#e85e22"/>
    <path d="M-16,-9 C-18,-4 -22,-2 -26,-3 C-27,-6 -22,-9 -16,-9 Z" fill="#f08a2c"/>
    <path d="M-24,3 C-27,5 -31,4 -33,2 C-30,1 -27,1 -24,3 Z" fill="#ee7426"/>
    <ellipse cx="-2" cy="-2.5" rx="22" ry="1.8" fill="#ffffff" opacity="0.35"/>
    <path d="M-35,0 C-14,10 10,11 28,2 L28,12 L-35,12 Z" fill="#b8865f" opacity="0.13"/>
  </g>
  <circle cx="22.5" cy="-5.2" r="1.1" fill="#3a2a22"/>
  <circle cx="22.5" cy="5.2" r="1.1" fill="#3a2a22"/>
  <path d="M27,-2.5 q3,-1 5,-4.5 M27,2.5 q3,1 5,4.5" stroke="#f3e4d2" stroke-width="0.7" fill="none" stroke-linecap="round"/>
</g>"""


def koi_shadow(size):
    return (f'<g transform="scale({size:.3f})"><path d="{BODY}" fill="{POND["shadow"]}"/>'
            f'<path d="{TAIL}" fill="{POND["shadow"]}"/>'
            f'<path d="M8,-8 L-11,-25 L-2,-8 Z M8,8 L-11,25 L-2,8 Z" fill="{POND["shadow"]}"/></g>')


def lily(x, y, r, rot, drift=0):
    """Bright lime lily pad with a notch and painted veins."""
    light, mid, vein = POND["pad"]
    a0, a1 = math.radians(rot - 12), math.radians(rot + 12)
    p0 = (r * math.cos(a0), r * math.sin(a0))
    p1 = (r * math.cos(a1), r * math.sin(a1))
    pad = f"M0,0 L{p0[0]:.1f},{p0[1]:.1f} A{r},{r} 0 1 0 {p1[0]:.1f},{p1[1]:.1f} Z"
    veins = "".join(
        f'<path d="M0,0 L{r * 0.9 * math.cos(math.radians(rot + 30 + k * 37)):.1f},'
        f'{r * 0.9 * math.sin(math.radians(rot + 30 + k * 37)):.1f}"/>'
        for k in range(9))
    anim = (f'<animateTransform attributeName="transform" type="rotate" additive="sum" '
            f'values="0;{drift};0" dur="16s" repeatCount="indefinite"/>') if drift else ""
    return (f'<g transform="translate({x},{y})">'
            f'<ellipse cx="3" cy="4" rx="{r}" ry="{r * 0.92}" fill="{POND["shadow"]}" opacity="0.45" filter="url(#soft)"/>'
            f'<g>{anim}<path d="{pad}" fill="url(#padg)" filter="url(#rough-pad)"/>'
            f'<g stroke="{vein}" stroke-width="0.9" opacity="0.6" fill="none">{veins}</g></g></g>')


def swirl(x, y, r, rot, begin):
    """White painted ripple arcs."""
    arcs = "".join(
        f'<path d="M{-r * (1 + k * 0.35):.1f},0 A{r * (1 + k * 0.35):.1f},{r * (1 + k * 0.35) * 0.75:.1f} 0 0 1 '
        f'{r * (1 + k * 0.35) * 0.6:.1f},{-r * (1 + k * 0.35) * 0.6:.1f}" stroke-width="{1.4 - k * 0.35:.2f}"/>'
        for k in range(3))
    return (f'<g transform="translate({x},{y}) rotate({rot})" fill="none" stroke="{POND["foam"]}" '
            f'stroke-linecap="round" opacity="0.7">{arcs}'
            f'<animate attributeName="opacity" values="0.75;0.25;0.75" dur="6s" begin="{begin}s" repeatCount="indefinite"/></g>')


def bubbles(x, y, begin):
    out = []
    for k, (dx, dy, r) in enumerate([(0, 0, 1.6), (5, -4, 1.0), (-3, -8, 1.3), (7, -11, 0.8)]):
        out.append(
            f'<circle cx="{x + dx}" cy="{y + dy}" r="{r}" fill="none" stroke="{POND["foam"]}" stroke-width="0.7">'
            f'<animate attributeName="opacity" values="0;0.9;0" dur="4.5s" begin="{begin + k * 0.5}s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{y + dy};{y + dy - 6}" dur="4.5s" begin="{begin + k * 0.5}s" repeatCount="indefinite"/>'
            f'</circle>')
    return "".join(out)


def render(cal, user, theme, bg=None):
    f = FOOTER[theme]
    tid = theme
    weeks = cal["weeks"]
    total = cal["totalContributions"]
    grown = min(total, FULL_AT) / FULL_AT
    size = MIN_SIZE + (MAX_SIZE - MIN_SIZE) * grown

    gw, gh = len(weeks) * STEP - GAP, 7 * STEP - GAP
    W, H = gw + 2 * MX, gh + MT + MB
    pond_h = gh + MT + 22

    # every day + where it sits
    days = []
    for x, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            row = (datetime.date.fromisoformat(d["date"]).weekday() + 1) % 7  # Sunday = 0
            days.append((x, row, LEVELS.get(d["contributionLevel"], 0), d))

    # route: sweep column by column, zigzagging up and down (like the snake game)
    centre = lambda x, r: (MX + x * STEP + CELL / 2, MT + r * STEP + CELL / 2)
    start = (MX - 40, MT + gh / 2)
    route = sorted((i for i, (_, _, lvl, _) in enumerate(days) if lvl > 0),
                   key=lambda i: (days[i][0], days[i][1] if days[i][0] % 2 == 0 else -days[i][1]))
    exit_pt = (W + 50, MT + gh / 2)
    pts = [start] + [centre(days[i][0], days[i][1]) for i in route] + [exit_pt]

    # open Catmull-Rom path through the route; measure each piece for timing
    path = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    seg_len = []
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        path += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
        prev, L = p1, 0.0
        for k in range(1, 13):
            t = k / 12
            q = [(1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * e
                 for a, b, c, e in zip(p1, c1, c2, p2)]
            L += math.dist(prev, q)
            prev = q
        seg_len.append(L)
    total_len = sum(seg_len) or 1
    swim_t = max(total_len / SPEED, 8)
    swim_t = min(swim_t, MAX_LOOP)
    REST = 3.0                      # pond refills while the koi is away
    T = swim_t + REST
    k_end = swim_t / T              # path finishes here, then koi waits off-screen
    eat_at = {}
    acc = seg_len[0]
    for j, i in enumerate(route):
        eat_at[i] = acc / total_len * k_end
        acc += seg_len[j + 1]

    cells = []
    for i, (x, row, lvl, d) in enumerate(days):
        n = d["contributionCount"]
        op = 0.2 if lvl == 0 else 0.95
        anim = ""
        if i in eat_at:
            t = eat_at[i]
            empty = POND["water"][0]
            anim = (f'<animate attributeName="fill" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite" '
                    f'keyTimes="0;{t:.4f};{k_end + 0.35 * (1 - k_end):.4f}" values="{POND["water"][lvl]};{empty};{POND["water"][lvl]}"/>'
                    f'<animate attributeName="fill-opacity" dur="{T:.2f}s" repeatCount="indefinite" '
                    f'keyTimes="0;{t:.4f};{min(t + 0.004, 0.999):.4f};{k_end + 0.2 * (1 - k_end):.4f};{k_end + 0.6 * (1 - k_end):.4f};1" '
                    f'values="{op};{op};0.2;0.2;{op};{op}"/>')
        cells.append(
            f'<rect x="{MX + x * STEP}" y="{MT + row * STEP}" width="{CELL}" height="{CELL}" rx="3.5" '
            f'fill="{POND["water"][lvl]}" fill-opacity="{op}">{anim}'
            f'<title>{d["date"]} · {n} contribution{"s" if n != 1 else ""}</title></rect>')

    motion = (f'<animateMotion dur="{T:.2f}s" repeatCount="indefinite" rotate="auto" '
              f'keyPoints="0;1;1" keyTimes="0;{k_end:.4f};1" calcMode="linear" path="{path}"/>')
    # grows as it eats: 55% of its size at the start, full size at the end
    grow = (f'<animateTransform attributeName="transform" type="scale" dur="{T:.2f}s" repeatCount="indefinite" '
            f'keyTimes="0;{k_end:.4f};1" values="{size * 0.55:.3f};{size:.3f};{size:.3f}"/>')

    pct = round(grown * 100)
    bar_w = 140
    fy = pond_h + 22
    label = f"{total:,} contributions this year"
    grown_lbl = "fully grown" if pct >= 100 else f"{pct}% grown"
    b0, b1, b2 = POND["base"]
    bl0, bl1, bl2 = POND["blot"]
    pl, pm, _ = POND["pad"]

    if bg:
        # picture background, dimmed a little so the squares stay readable
        water_layer = (f'<image href="{bg}" x="6" y="6" width="{W - 12}" height="{pond_h}" preserveAspectRatio="xMidYMid slice"/>'
                       f'<rect x="6" y="6" width="{W - 12}" height="{pond_h}" fill="#04243a" opacity="0.38"/>')
        pads = ""   # underwater scene: no lily pads on the surface
    else:
        water_layer = (f'<rect x="6" y="6" width="{W - 12}" height="{pond_h}" fill="{bl0}" opacity="0.55" filter="url(#bloom-{tid})"/>'
                       f'<rect x="6" y="6" width="{W - 12}" height="{pond_h}" fill="{bl1}" opacity="0.45" filter="url(#bloom-{tid})" transform="translate({W} 0) scale(-1 1)"/>')
        pads = "".join([lily(MX - 12, MT + gh - 2, 26, 200, drift=4),
                        lily(MX + 26, MT + gh + 18, 14, 250, drift=-5),
                        lily(W - MX + 6, MT + 2, 24, 120, drift=-4),
                        lily(W - MX - 30, MT - 16, 14, 60, drift=5),
                        lily(MX + gw * 0.52, MT + gh + 20, 12, 300, drift=4)])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Koi pond: {label}, koi {grown_lbl}">
<defs>
  <radialGradient id="pond-{tid}" cx="50%" cy="45%" r="75%">
    <stop offset="0" stop-color="{b0}"/><stop offset="0.55" stop-color="{b1}"/><stop offset="1" stop-color="{b2}"/>
  </radialGradient>
  <radialGradient id="padg" cx="40%" cy="40%" r="70%">
    <stop offset="0" stop-color="{pl}"/><stop offset="1" stop-color="{pm}"/>
  </radialGradient>
  <!-- watercolor blooms: noise thresholded into soft pigment pools -->
  <filter id="bloom-{tid}" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.012 0.03" numOctaves="4" seed="11" result="n"/>
    <feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -3.2 1.9" result="m"/>
    <feComposite in="SourceGraphic" in2="m" operator="in"/>
  </filter>
  <filter id="grain-{tid}" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3"/>
    <feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.09 0"/>
  </filter>
  <filter id="rough-{tid}" x="-10%" y="-10%" width="120%" height="120%">
    <feTurbulence type="fractalNoise" baseFrequency="0.35" numOctaves="2" seed="5" result="t"/>
    <feDisplacementMap in="SourceGraphic" in2="t" scale="2.6" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="rough-pad" x="-10%" y="-10%" width="120%" height="120%">
    <feTurbulence type="fractalNoise" baseFrequency="0.08" numOctaves="2" seed="9" result="t"/>
    <feDisplacementMap in="SourceGraphic" in2="t" scale="3" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.6"/></filter>
  <clipPath id="clip-{tid}"><rect x="6" y="6" width="{W - 12}" height="{pond_h}" rx="22"/></clipPath>
  <linearGradient id="bar-{tid}" x1="0" x2="1"><stop offset="0" stop-color="#e4501d"/><stop offset="1" stop-color="#f6a35c"/></linearGradient>
</defs>

<g clip-path="url(#clip-{tid})">
  <rect x="6" y="6" width="{W - 12}" height="{pond_h}" fill="url(#pond-{tid})"/>
  {water_layer}

  <g>{''.join(cells)}</g>

  {swirl(MX + gw * 0.12, MT + gh * 0.25, 9, 20, 0)}
  {swirl(MX + gw * 0.40, MT + gh * 0.85, 11, 200, 1.5)}
  {swirl(MX + gw * 0.70, MT + gh * 0.15, 8, 140, 3)}
  {swirl(MX + gw * 0.93, MT + gh * 0.70, 10, 300, 4.5)}
  {bubbles(MX + gw * 0.25, MT + gh * 0.6, 0)}
  {bubbles(MX + gw * 0.82, MT + gh * 0.45, 2.2)}

  <!-- koi: deep shadow below, fish above -->
  <g opacity="0.55" filter="url(#soft)">
    <g transform="translate(9,13)"><g>{grow}<g transform="translate(-28,0)">{koi_shadow(1)}</g></g></g>
    {motion}
  </g>
  <g><g>{grow}<g transform="translate(-28,0)">{koi(tid, 1)}</g></g>{motion}</g>

  {pads}

  <rect x="6" y="6" width="{W - 12}" height="{pond_h}" filter="url(#grain-{tid})"/>
</g>
<rect x="6.5" y="6.5" width="{W - 13}" height="{pond_h - 1}" rx="22" fill="none" stroke="{POND['rim']}" stroke-opacity="0.6"/>

<g font-family="{SERIF}">
  <g transform="translate({MX - 4},{fy - 15})">
    <rect width="20" height="20" rx="2.5" fill="#c8321f"/>
    <rect x="1.8" y="1.8" width="16.4" height="16.4" rx="1.6" fill="none" stroke="#f6e6d8" stroke-width="0.7" opacity="0.8"/>
    <text x="10" y="14.6" text-anchor="middle" font-size="13" fill="#f6e6d8">鯉</text>
  </g>
  <text x="{MX + 26}" y="{fy}" font-size="13" letter-spacing="0.6" fill="{f['ink']}" font-style="italic">the koi is {grown_lbl}</text>
  <g transform="translate({W / 2 - bar_w / 2},{fy - 4})">
    <rect width="{bar_w}" height="3" rx="1.5" fill="{f['muted']}" opacity="0.3"/>
    <rect width="{bar_w * grown:.1f}" height="3" rx="1.5" fill="url(#bar-{tid})"/>
    <circle cx="{bar_w * grown:.1f}" cy="1.5" r="3.2" fill="#e4501d"/>
  </g>
  <text x="{W - MX + 4}" y="{fy}" text-anchor="end" font-size="11" letter-spacing="2.2" fill="{f['muted']}">{label.upper()}</text>
</g>
</svg>
"""


def main():
    user, out = sys.argv[1], sys.argv[2]
    if "--data" in sys.argv:
        with open(sys.argv[sys.argv.index("--data") + 1]) as fh:
            data = json.load(fh)
    else:
        data = fetch(user)
    cal = calendar(data)
    bg = None
    if "--bg" in sys.argv:   # embed a picture as the pond (GitHub blocks outside links inside SVG)
        import base64, mimetypes
        bg_path = sys.argv[sys.argv.index("--bg") + 1]
        mime = mimetypes.guess_type(bg_path)[0] or "image/jpeg"
        with open(bg_path, "rb") as fh:
            bg = f"data:{mime};base64," + base64.b64encode(fh.read()).decode()
    os.makedirs(out, exist_ok=True)
    for theme in FOOTER:
        with open(os.path.join(out, f"{theme}.svg"), "w") as fh:
            fh.write(render(cal, user, theme, bg))
    print(f"{cal['totalContributions']} contributions -> wrote {list(FOOTER)} to {out}")


if __name__ == "__main__":
    main()
