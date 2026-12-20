"""Koi-style profile cards.

Static cards:  python3 assets/cards/make_cards.py
Live cards (GitHub Stats, Pinned Projects) come from koi/cards.py, which the
daily workflow runs; it imports the helpers below.

Every card reads the koi drawing from assets/dna-pond.svg so all fish match,
and the tech icons from assets/tech-stack.svg.
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent
POND = (ASSETS / "dna-pond.svg").read_text()
KOI_DEFS = POND[POND.index("  <!-- koi, heading +x"):POND.index("</defs>")]

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
SERIF = "Georgia,'Times New Roman',serif"
INK, INK2, LINE = "#0d0b0f", "#150b10", "#3a1e24"
RED, PINK, TEXT, MUTED, DIM = "#e5484d", "#f4a7b0", "#efe6e1", "#b3adb1", "#8b8790"


def card(w, h, label, body, extra_defs=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">
<defs>
  <linearGradient id="cardbg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{INK}"/><stop offset="1" stop-color="{INK2}"/>
  </linearGradient>
  <radialGradient id="redglow" cx="85%" cy="30%" r="60%">
    <stop offset="0" stop-color="{RED}" stop-opacity="0.13"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#b3262c"/><stop offset="1" stop-color="{RED}"/>
  </linearGradient>
  <clipPath id="cardclip"><rect width="{w}" height="{h}" rx="14"/></clipPath>
{KOI_DEFS}{extra_defs}
</defs>
<g clip-path="url(#cardclip)">
  <rect width="{w}" height="{h}" fill="url(#cardbg)"/>
  <rect width="{w}" height="{h}" fill="url(#redglow)"/>
{body}
</g>
<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14" fill="none" stroke="{LINE}"/>
</svg>
'''


def koi(x, y, rot, scale, bob=4, dur=6):
    """One koi, drifting gently in place."""
    return f'''  <g transform="translate({x},{y})">
    <g><animateTransform attributeName="transform" type="translate" values="0,0;{bob},{-bob};0,0" dur="{dur}s" repeatCount="indefinite"/>
      <use href="#koi" xlink:href="#koi" transform="rotate({rot}) scale({scale})"/>
    </g>
  </g>'''


def ripples(x, y, rx, ry, n=3, op=0.22):
    out = []
    for i in range(n):
        k = 1 + i * 0.45
        out.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx*k:.0f}" ry="{ry*k:.0f}" fill="none" stroke="{PINK}" stroke-opacity="{op/(i+1):.3f}"/>')
    return "  " + "".join(out)


def swirls(x, y, s=1.0, op=1.0):
    """Brush-stroke water swirls behind a koi."""
    return f'''  <g transform="translate({x},{y}) scale({s})" fill="none" stroke="{RED}" stroke-linecap="round">
    <path d="M-60,-110 C40,-140 120,-60 110,20 C100,100 20,140 -50,130" stroke-opacity="{0.16*op:.2f}" stroke-width="9"/>
    <path d="M-40,-90 C40,-110 100,-50 92,20 C84,80 20,112 -30,110" stroke-opacity="{0.11*op:.2f}" stroke-width="3"/>
    <path d="M-120,120 C-80,70 -20,50 40,60" stroke-opacity="{0.09*op:.2f}" stroke-width="6"/>
    <path d="M-100,-40 C-70,-70 -30,-80 0,-75" stroke="{PINK}" stroke-opacity="{0.12*op:.2f}" stroke-width="2"/>
  </g>'''


def lotus(x, y, s=1.0):
    return f'''  <g transform="translate({x},{y}) scale({s})">
    <ellipse cx="0" cy="9" rx="22" ry="5" fill="#1f2a2e"/>
    <path d="M0,7 C-6,-3 -6,-13 0,-20 C6,-13 6,-3 0,7 Z" fill="{PINK}"/>
    <path d="M0,7 C-11,3 -17,-7 -16,-15 C-8,-12 -2,-4 0,7 Z" fill="{PINK}" opacity="0.85"/>
    <path d="M0,7 C11,3 17,-7 16,-15 C8,-12 2,-4 0,7 Z" fill="{PINK}" opacity="0.85"/>
    <path d="M0,7 C-15,7 -22,0 -23,-5 C-13,-5 -5,0 0,7 Z" fill="{RED}" opacity="0.75"/>
    <path d="M0,7 C15,7 22,0 23,-5 C13,-5 5,0 0,7 Z" fill="{RED}" opacity="0.75"/>
    <circle cx="0" cy="-3" r="2.4" fill="#ffd9a8"><animate attributeName="opacity" values="1;0.45;1" dur="3s" repeatCount="indefinite"/></circle>
  </g>'''


def title(x, y, text, icon, size=19):
    return f'''  <g transform="translate({x+10},{y})">{icon}</g>
  <text x="{x+32}" y="{y+6}" font-family="{SANS}" font-size="{size}" font-weight="600" fill="{TEXT}">{text}</text>'''


ICON_KOI = f'<path d="M-9,4 C-4,-6 6,-8 12,-3 C8,-1 6,2 2,4 C-2,6 -6,6 -9,4 Z M-9,4 L-14,0 L-13,8 Z" fill="{RED}"/>'
ICON_BOOK = f'<path d="M-11,-7 H-2 C0,-7 1,-6 1,-4 V9 C1,7 0,6 -2,6 H-11 Z M13,-7 H4 C2,-7 1,-6 1,-4 V9 C1,7 2,6 4,6 H13 Z" fill="none" stroke="{RED}" stroke-width="2" stroke-linejoin="round"/>'
ICON_CODE = f'<path d="M-5,-7 L-12,0 L-5,7 M5,-7 L12,0 L5,7 M2,-10 L-2,10" fill="none" stroke="{RED}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
ICON_BARS = f'<rect x="-11" y="1" width="5" height="9" fill="{RED}"/><rect x="-3" y="-4" width="5" height="14" fill="{RED}"/><rect x="5" y="-10" width="5" height="20" fill="{RED}"/>'
ICON_PIN = f'<path d="M3,-11 L11,-3 L7,-2 L2,3 L3,8 L0,11 L-4,4 L-10,10 L-11,9 L-5,3 L-11,-1 L-8,-4 L-3,-3 L2,-8 Z" fill="{RED}"/>'


def chips(x, y, items, maxw):
    out, cx, cy = [], x, y
    for t in items:
        w = len(t) * 7.4 + 26
        if cx + w > x + maxw:
            cx, cy = x, cy + 33
        out.append(f'<rect x="{cx}" y="{cy}" width="{w:.0f}" height="26" rx="6" fill="#1c1217" stroke="{LINE}"/>'
                   f'<text x="{cx + w/2:.0f}" y="{cy+17}" text-anchor="middle" font-family="{SANS}" font-size="12.5" fill="{MUTED}">{t}</text>')
        cx += w + 9
    return "  " + "".join(out)


def tech_icons():
    s = (ASSETS / "tech-stack.svg").read_text()
    uris = re.findall(r'href="(data:image/svg\+xml;base64,[A-Za-z0-9+/=]+)"', s)
    names = ["Python", "JavaScript", "TypeScript", "Java", "C", "HTML", "CSS", "React", "Next.js",
             "Tailwind", "Vite", "Node.js", "Express", "FastAPI", "MySQL", "MongoDB", "Firebase",
             "Supabase", "SQLite", "TensorFlow", "OpenCV", "scikit-learn", "Git", "GitHub", "VS Code",
             "Postman", "Figma", "Vercel", "Netlify", "Electron", "Arduino"]
    return dict(zip(names, uris))


ART = ASSETS / "art"


def art(name, x, y, w, h, extra=""):
    """Embed a painted piece from assets/art (GitHub blocks outside links inside SVG)."""
    import base64
    f = next(ART.glob(name + ".*"))
    mime = {"webp": "image/webp", "jpg": "image/jpeg", "png": "image/png"}[f.suffix[1:]]
    uri = f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode()
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="{uri}" xlink:href="{uri}" preserveAspectRatio="xMidYMid meet" {extra}/>'


def drift(inner, dx=3, dy=-4, dur=7):
    return (f'<g><animateTransform attributeName="transform" type="translate" values="0,0;{dx},{dy};0,0" '
            f'dur="{dur}s" repeatCount="indefinite"/>{inner}</g>')


# ---------------------------------------------------------------- static cards

def about():
    bio = ["A developer who enjoys turning ideas into",
           "real solutions. I love exploring new technologies,",
           "from AI to systems, and building projects that",
           "actually make an impact."]
    lines = "".join(f'<text x="30" y="{122 + i*23}" font-family="{SANS}" font-size="15" fill="{TEXT}" fill-opacity="0.82">{t}</text>' for i, t in enumerate(bio))
    body = f'''  {drift(art("koi-swirl", 378, 70, 250, 161))}
  {art("lotus-pad", 520, 236, 96, 71)}
{title(20, 44, "About Me", ICON_KOI)}
  <text x="30" y="90" font-family="{SANS}" font-size="17" fill="{TEXT}">Hey, I&#8217;m Anamika! &#128075;</text>
  {lines}
  <text x="30" y="232" font-family="{SANS}" font-size="14" font-weight="600" fill="{RED}">Currently Exploring:</text>
{chips(30, 244, ["Full Stack", "Machine Learning", "Systems", "Flutter", "Game Dev", "Open Source"], 400)}'''
    return card(620, 320, "About me. Hey, I'm Anamika! A developer who enjoys turning ideas into real solutions. I love exploring new technologies, from AI to systems, and building projects that actually make an impact. Currently exploring: full stack, machine learning, systems, Flutter, game dev and open source.", body)


TECH_ROW = ["Java", "Python", "C", "JavaScript", "TypeScript", "React", "Next.js", "Node.js",
            "Firebase", "Supabase", "TensorFlow", "Git", "MongoDB", "FastAPI"]


def techstack():
    icons = tech_icons()
    slot = 57
    out = []
    for i, n in enumerate(TECH_ROW):
        cx = 42 + i * slot
        out.append(f'<image x="{cx-15}" y="64" width="30" height="30" href="{icons[n]}" xlink:href="{icons[n]}"/>'
                   f'<text x="{cx}" y="114" text-anchor="middle" font-family="{SANS}" font-size="10" fill="{MUTED}">{n}</text>')
    body = f'''  {drift(art("koi-ink", 802, 34, 76, 64), 2, -3, 6)}
{title(16, 36, "Tech Stack", ICON_CODE)}
  {"".join(out)}'''
    return card(880, 136, "Tech stack: " + ", ".join(TECH_ROW) + ".", body)


def learning():
    items = [("Advanced React &amp; Next.js", 0.70), ("Machine Learning in Healthcare", 0.42), ("System Design", 0.56)]
    w = 220
    rows, clips = [], []
    for i, (t, f) in enumerate(items):
        y = 96 + i * 52
        rows.append(f'''  <text x="30" y="{y}" font-family="{SANS}" font-size="14" fill="{TEXT}">{t}</text>
  <rect x="30" y="{y+10}" width="{w}" height="5" rx="2.5" fill="#2a1a1f"/>
  <rect x="30" y="{y+10}" width="{w*f:.0f}" height="5" rx="2.5" fill="url(#bar)"/>
  <rect x="30" y="{y+10}" width="36" height="5" fill="#fff" opacity="0.28" clip-path="url(#bar{i})">
    <animate attributeName="x" values="{30-36};{30 + w*f:.0f}" dur="2.6s" begin="{i*0.6}s" repeatCount="indefinite"/></rect>''')
        clips.append(f'<clipPath id="bar{i}"><rect x="30" y="{y+10}" width="{w*f:.0f}" height="5" rx="2.5"/></clipPath>')
    body = f'''  {drift(art("koi-ink", 262, 78, 170, 143), 3, -3, 7)}
{title(18, 44, "Currently Learning", ICON_BOOK, 18)}
{chr(10).join(rows)}'''
    return card(420, 250, "Currently learning: advanced React and Next.js; machine learning in healthcare; system design.", body, "".join(clips))


def quote():
    body = f'''  {art("waves-left", 196, 126, 236, 56)}
  {drift(art("lotus-pad", 318, 30, 100, 74), 0, -3, 5)}
  <text x="26" y="62" font-family="{SERIF}" font-size="54" fill="{RED}">&#8220;</text>
  <text x="30" y="90" font-family="{SERIF}" font-size="21" fill="{RED}">Stay curious.</text>
  <text x="30" y="118" font-family="{SERIF}" font-size="21" fill="{RED}">Keep swimming upstream.</text>'''
    return card(430, 170, "Stay curious. Keep swimming upstream.", body)


def farewell():
    body = f'''  {art("torii", 284, 18, 150, 129)}
  <text x="150" y="80" text-anchor="middle" font-family="{SERIF}" font-size="23" fill="{TEXT}">On to the next</text>
  <text x="150" y="108" text-anchor="middle" font-family="{SERIF}" font-size="23" fill="{TEXT}">challenge&#8230;</text>
  <path d="M70,130 H140 M160,130 H230" stroke="{RED}" stroke-opacity="0.6"/>
  <path d="M150,122 L153,130 L150,138 L147,130 Z" fill="{RED}"/>'''
    return card(430, 170, "On to the next challenge.", body)


def banner():
    W, H = 1663, 328
    body = f'''  {art("scene", 0, 0, W, H)}
  <ellipse cx="830" cy="130" rx="380" ry="100" fill="url(#hush)"/>
  <text x="830" y="130" text-anchor="middle" font-family="{SERIF}" font-size="74" fill="{TEXT}">Anamika <tspan fill="{RED}">Kumari</tspan></text>
  <text x="830" y="178" text-anchor="middle" font-family="{SERIF}" font-size="24" letter-spacing="9" fill="{TEXT}" fill-opacity="0.8">Build  ·  Learn  ·  Create</text>'''
    hush = '<radialGradient id="hush"><stop offset="0" stop-color="#07060a" stop-opacity="0.75"/><stop offset="1" stop-color="#07060a" stop-opacity="0"/></radialGradient>'
    return card(W, H, "Anamika Kumari. Build, learn, create. Two koi swim a dark lotus pond under a full moon, beside a torii gate.", body, hush)


STATIC = {"banner": banner, "about": about, "techstack": techstack, "learning": learning, "quote": quote, "farewell": farewell}

if __name__ == "__main__":
    for name, fn in STATIC.items():
        (HERE / f"{name}.svg").write_text(fn())
        print("wrote", name)
