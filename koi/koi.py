#!/usr/bin/env python3
"""Koi pond contribution graph — a watercolor pond.

Each day is a patch of water. More contributions -> deeper, darker water.
One kohaku koi (the drawing in koi-art.svg) glides around the pond in a
smooth endless loop, waving its tail and fins. Its size depends on
your yearly contributions (full at FULL_AT). Animated SVG (SMIL), no JS, no web
fonts, so it renders inside a GitHub README <img>.

Usage:
  GITHUB_TOKEN=... python3 koi.py <user> <out_dir>          # fetch from GitHub
  python3 koi.py <user> <out_dir> --data calendar.json      # use saved GraphQL JSON
  add --bg picture.jpg to paint the pond with a picture
"""
import bisect
import datetime
import json
import math
import os
import random
import re
import sys
import urllib.request

FULL_AT = 1000            # contributions for a fully grown koi
MIN_SIZE, MAX_SIZE = 0.40, 0.85
SPEED = 78               # px per second while swimming
BEAT = 1.05              # seconds per tail beat
FRAMES = 8               # body poses per tail beat
ANCHOR = 17              # point of the fish (its head) that rides the path
CELL, GAP = 11, 3
STEP = CELL + GAP
MX, MT, MB = 34, 30, 54   # pond margins: sides, top, bottom (footer lives in bottom)

SERIF = "'Hiragino Mincho ProN','Yu Mincho','Noto Serif JP',Georgia,'Times New Roman',serif"

# The pond is a painting: same teal water in both modes. Only the footer text changes.
POND = {
    "base": ("#9c2a40", "#801322", "#600b14"),           # centre -> edge
    "blot": ("#b33f59", "#700d19", "#8f1b30"),             # watercolor blooms
    "water": ["#f1c4d1", "#e6a3b5", "#b85266", "#7c131e", "#3b0507"],
    "shadow": "#3f050b",
    "pad": ("#c8df3a", "#97c22e", "#6f9c22"),              # light, mid, vein
    "foam": "#fbe9ee",
    "rim": "#600b14",
}
FOOTER = {
    "koi": {"ink": "#570f18", "muted": "#904f58"},
    "koi-dark": {"ink": "#f2d6dd", "muted": "#b57f89"},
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
ART = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "koi-art.svg")).read()
ART_BEAT = 2.0            # seconds per tail beat for the koi-art fish (its file says 2.8s)
ART_DEFS = ART[ART.index("<defs>") + 6:ART.index("</defs>")].replace('dur="2.8s"', f'dur="{ART_BEAT}s"')
ART_CX, ART_CY, ART_LEN, ART_HEAD = 880, 255, 590, 1094   # body centre, length and mouth x in koi-art.svg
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


class Swim:
    """A closed, smooth route, and the fish's bent body at every moment on it."""

    def __init__(self, pts, size):
        self.size = size
        n = len(pts)
        self.path = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
        self.line, self.at = [pts[0]], [0.0]
        for i in range(n):              # closed Catmull-Rom curve
            p0, p1, p2, p3 = (pts[(i + k) % n] for k in (-1, 0, 1, 2))
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            self.path += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
            for k in range(1, 61):
                t = k / 60
                q = tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * e
                          for a, b, c, e in zip(p1, c1, c2, p2))
                self.at.append(self.at[-1] + math.dist(self.line[-1], q))
                self.line.append(q)
        self.length = self.at[-1]
        self.beats = max(1, round(self.length / SPEED / BEAT))   # whole beats, so the loop is seamless
        self.T = self.length / SPEED

    def point(self, s):
        s %= self.length
        i = min(max(bisect.bisect_right(self.at, s), 1), len(self.at) - 1)
        f = (s - self.at[i - 1]) / ((self.at[i] - self.at[i - 1]) or 1)
        a, b = self.line[i - 1], self.line[i]
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f

    def heading(self, s):
        a, b = self.point(s - 2), self.point(s + 2)
        return math.atan2(b[1] - a[1], b[0] - a[0])

    def warp(self, x, y, t):
        """Fish point (x, y) at loop time t (0..1): its spine lies along the route."""
        s = t * self.length
        px, py = self.point(s)
        h = self.heading(s)
        back = ANCHOR - x
        qx, qy = self.point(s - back * self.size)
        hq = self.heading(s - back * self.size)
        # swimming wave: starts at the head, gets wider and later toward the tail
        u = max(back, 0) / 83
        y += 9 * u ** 1.6 * math.sin(2 * math.pi * (self.beats * t - 0.75 * u))
        dx = (qx - y * self.size * math.sin(hq) - px) / self.size
        dy = (qy + y * self.size * math.cos(hq) - py) / self.size
        return (ANCHOR + dx * math.cos(h) + dy * math.sin(h),
                -dx * math.sin(h) + dy * math.cos(h))

    def bend(self, d, attrs):
        """<path> for d (absolute M/L/C/Z only) that bends as the fish swims."""
        def pose(t):
            return re.sub(r"(-?[\d.]+),(-?[\d.]+)",
                          lambda m: "{:.1f},{:.1f}".format(*self.warp(float(m[1]), float(m[2]), t)), d)
        n = self.beats * FRAMES
        poses = [pose(k / n) for k in range(n)]
        return (f'<path d="{poses[0]}" {attrs}><animate attributeName="d" dur="{self.T:.2f}s" '
                f'repeatCount="indefinite" values="{";".join(poses + poses[:1])}"/></path>')

    def motion(self):
        return (f'<animateMotion dur="{self.T:.2f}s" repeatCount="indefinite" rotate="auto" '
                f'calcMode="paced" path="{self.path}"/>')


def koi(tid, swim):
    cid = f"kb-{tid}"
    b = swim.bend
    fin = f"""<path d="{FIN}" fill="#fdf7ef" fill-opacity="0.92"/>
      <g stroke="#e9c9b5" stroke-width="0.45" fill="none" opacity="0.9">{fin_stripes(5, 17, 16)}</g>"""
    rays = ("M-33,0 C-42,-3 -50,-8 -62,-12 M-33,0 C-43,-1.5 -50,-4 -58,-6 "
            "M-33,0 C-43,1.5 -50,4 -58,6 M-33,0 C-42,3 -50,8 -62,12")
    pelvic = ("M-12,-6 C-15,-11 -20,-12 -23,-11 C-20,-9 -17,-7 -15,-5 Z "
              "M-12,6 C-15,11 -20,12 -23,11 C-20,9 -17,7 -15,5 Z")
    flap = ('<animateTransform attributeName="transform" type="rotate" values="4;-14;4" dur="1.9s" '
            'repeatCount="indefinite" calcMode="spline" keyTimes="0;0.5;1" keySplines=".45 0 .55 1;.45 0 .55 1"/>')
    return f"""<g transform="scale({swim.size:.3f}) translate({-ANCHOR},0)">
  <defs><clipPath id="{cid}">{b(BODY, "")}</clipPath></defs>
  <!-- tail -->
  {b(TAIL, 'fill="#fdf7ef" fill-opacity="0.9"')}
  {b(rays, 'stroke="#ecc8b0" stroke-width="0.5" fill="none" opacity="0.85"')}
  {b("M-34,-1 C-40,-6 -46,-10 -52,-11", 'stroke="#f08a4c" stroke-width="1.2" fill="none" opacity="0.5"')}
  <!-- pectoral fins -->
  <g transform="translate(8,-8)"><g>{fin}{flap}</g></g>
  <g transform="translate(8,8) scale(1,-1)"><g>{fin}{flap}</g></g>
  <!-- small pelvic fins -->
  {b(pelvic, 'fill="#fdf7ef" fill-opacity="0.85"')}
  <!-- body -->
  {b(BODY, 'fill="#fbf3e6"')}
  <g clip-path="url(#{cid})">
    <ellipse cx="17" cy="0" rx="8.5" ry="7.2" fill="#e4501d"/>
    {b("M7,-11 C4,-5 6,-1 2,2 C-2,5 -7,3 -8,-1 C-9,-6 -5,-11 7,-11 Z", 'fill="#ee7426"')}
    {b("M-4,4 C-6,9 -12,11 -15,8 C-17,5 -14,2 -9,1 C-7,0 -5,1 -4,4 Z M-24,3 C-27,5 -31,4 -33,2 C-30,1 -27,1 -24,3 Z", 'fill="#e85e22"')}
    {b("M-16,-9 C-18,-4 -22,-2 -26,-3 C-27,-6 -22,-9 -16,-9 Z", 'fill="#f08a2c"')}
    {b("M20,-2.5 C10,-5 -12,-5 -24,-2.5 C-12,-0.5 10,-0.5 20,-2.5 Z", 'fill="#ffffff" opacity="0.35"')}
  </g>
  <circle cx="22.5" cy="-5.2" r="1.1" fill="#3a2a22"/>
  <circle cx="22.5" cy="5.2" r="1.1" fill="#3a2a22"/>
  <path d="M27,-2.5 q3,-1 5,-4.5 M27,2.5 q3,1 5,4.5" stroke="#f3e4d2" stroke-width="0.7" fill="none" stroke-linecap="round"/>
</g>"""


def koi_shadow(swim):
    fill = f'fill="{POND["shadow"]}"'
    return (f'<g transform="scale({swim.size:.3f}) translate({-ANCHOR},0)">{swim.bend(BODY, fill)}{swim.bend(TAIL, fill)}'
            f'<path d="M8,-8 L-11,-25 L-2,-8 Z M8,8 L-11,25 L-2,8 Z" {fill}/></g>')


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
            f'<g>{anim}<path d="{pad}" fill="url(#padg)"/>'
            f'<g stroke="{vein}" stroke-width="0.9" opacity="0.6" fill="none">{veins}</g></g></g>')


def swirl(x, y, r, rot, begin):
    """White painted ripple arcs."""
    arcs = "".join(
        f'<path d="M{-r * (1 + k * 0.35):.1f},0 A{r * (1 + k * 0.35):.1f},{r * (1 + k * 0.35) * 0.75:.1f} 0 0 1 '
        f'{r * (1 + k * 0.35) * 0.6:.1f},{-r * (1 + k * 0.35) * 0.6:.1f}" stroke-width="{1.4 - k * 0.35:.2f}"/>'
        for k in range(3))
    return (f'<g transform="translate({x},{y}) rotate({rot})" fill="none" stroke="{POND["foam"]}" '
            f'stroke-linecap="round" opacity="0.7">{arcs}'
            f'<animate attributeName="opacity" values="0.75;0.25;0.75" dur="4s" begin="{begin}s" repeatCount="indefinite"/></g>')


def bubbles(x, y, begin):
    out = []
    for k, (dx, dy, r) in enumerate([(0, 0, 1.6), (5, -4, 1.0), (-3, -8, 1.3), (7, -11, 0.8)]):
        out.append(
            f'<circle cx="{x + dx}" cy="{y + dy}" r="{r}" fill="none" stroke="{POND["foam"]}" stroke-width="0.7">'
            f'<animate attributeName="opacity" values="0;0.9;0" dur="3s" begin="{begin + k * 0.35}s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{y + dy};{y + dy - 6}" dur="3s" begin="{begin + k * 0.35}s" repeatCount="indefinite"/>'
            f'</circle>')
    return "".join(out)


def shimmer(W, H, rng):
    """Soft patches of light drifting over the water."""
    out = []
    for _ in range(5):
        cx, cy = rng.uniform(40, W - 40), rng.uniform(20, H - 20)
        rx, ry = rng.uniform(40, 90), rng.uniform(10, 22)
        d, dx = rng.randint(6, 11), rng.choice([-1, 1]) * rng.randint(25, 55)
        out.append(f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx:.0f}" ry="{ry:.0f}" fill="url(#glint)" opacity="0.06">'
                   f'<animateTransform attributeName="transform" type="translate" values="0 0;{dx} {dx // 3};0 0" dur="{d}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="opacity" values="0.08;0.3;0.08" dur="{d / 2:.1f}s" repeatCount="indefinite"/></ellipse>')
    return "".join(out)


def petals(W, H, rng):
    """Sakura petals floating across the pond."""
    out = []
    for _ in range(7):
        y0, d = rng.uniform(-10, H * 0.8), rng.randint(9, 15)
        sc, spin = rng.uniform(0.35, 0.6), rng.randint(3, 5)
        path = (f"M-20,{y0:.0f} C{W * 0.25:.0f},{y0 + 50:.0f} {W * 0.5:.0f},{y0 - 25:.0f} {W * 0.7:.0f},{y0 + 60:.0f} "
                f"S{W * 0.95:.0f},{y0 + 40:.0f} {W + 20},{y0 + 90:.0f}")
        out.append(f'<g opacity="0.85"><animateMotion dur="{d}s" begin="{-rng.uniform(0, d):.1f}s" repeatCount="indefinite" rotate="auto" path="{path}"/>'
                   f'<g transform="scale({sc:.2f})"><path d="M0,-9 C7,-9 9,-2 6,4 C4,8 0,9 0,9 C0,9 -4,8 -6,4 C-9,-2 -7,-9 0,-9 Z" fill="#ffd1dc">'
                   f'<animateTransform attributeName="transform" type="rotate" values="0;360" dur="{spin}s" repeatCount="indefinite"/></path></g></g>')
    return "".join(out)


def koi_art(size):
    """The koi from koi-art.svg, centred on the swim point, as long as the old drawn koi."""
    k = 94 * size / ART_LEN
    ease = "0.45 0 0.55 1;0.45 0 0.55 1"
    # head swings side to side with each tail beat, and the fish surges a little
    sway = (f'<animateTransform attributeName="transform" type="rotate" values="-7;7;-7" keyTimes="0;0.5;1" '
            f'calcMode="spline" keySplines="{ease}" dur="{ART_BEAT}s" repeatCount="indefinite"/>')
    surge = (f'<animateTransform attributeName="transform" type="translate" values="0,0;3,0;0,0" keyTimes="0;0.5;1" '
             f'calcMode="spline" keySplines="{ease}" dur="{ART_BEAT / 2}s" repeatCount="indefinite"/>')
    return (f'<g>{surge}<g>{sway}<g transform="scale({k:.4f}) translate({-ART_CX},{-ART_CY})">'
            f'<use href="#koiart"/></g></g></g>')


def mouth_bubbles(size):
    """Little bubbles puffed from the koi's mouth; they ride along with the fish."""
    mx = (ART_HEAD - ART_CX) * 94 * size / ART_LEN + 2
    out = []
    for k, (side, r) in enumerate([(-1, 1.5), (1, 1.0), (-1, 1.2)]):
        b = k * 0.6
        out.append(f'<circle cx="{mx:.1f}" cy="0" r="{r}" fill="none" stroke="{POND["foam"]}" stroke-width="0.7" opacity="0">'
                   f'<animate attributeName="cx" values="{mx:.1f};{mx + 4:.1f}" dur="1.85s" begin="{b}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="cy" values="0;{side * 10}" dur="1.85s" begin="{b}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="opacity" values="0;0.85;0" dur="1.85s" begin="{b}s" repeatCount="indefinite"/></circle>')
    return "".join(out)


def food(x, y):
    """A pellet drops in and sends out a ripple, every 6 seconds."""
    return (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="1.8" fill="#f3c27a" opacity="0">'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.05;0.6;0.7" dur="6s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{y - 14:.0f};{y:.0f};{y + 3:.0f};{y + 3:.0f}" keyTimes="0;0.1;0.6;1" dur="6s" repeatCount="indefinite"/></circle>'
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="2" fill="none" stroke="{POND["foam"]}" stroke-width="1" opacity="0">'
            f'<animate attributeName="r" values="2;26;26" keyTimes="0;0.4;1" dur="6s" begin="0.6s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.6;0;0" keyTimes="0;0.4;1" dur="6s" begin="0.6s" repeatCount="indefinite"/></circle>')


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

    # route: a lazy loop, out along the top and back along the bottom (fractions of the pond)
    swim = Swim([(6 + fx * (W - 12), 6 + fy * pond_h) for fx, fy in [
        (0.17, 0.24), (0.33, 0.36), (0.50, 0.26), (0.67, 0.38), (0.83, 0.24), (0.915, 0.50),
        (0.83, 0.78), (0.67, 0.66), (0.50, 0.77), (0.33, 0.64), (0.17, 0.78), (0.085, 0.50)]], size)

    rng = random.Random(7)
    cells = []
    for x, row, lvl, d in days:
        n = d["contributionCount"]
        op = 0.2 if lvl == 0 else 0.95
        lo = 0.4 if lvl == 0 else 0.7
        twinkle = "" if rng.random() > 0.12 else (f'<animate attributeName="fill-opacity" values="{op};{lo};{op}" dur="{rng.uniform(1.9, 4.2):.1f}s" '
                   f'begin="{rng.uniform(0, 4):.1f}s" repeatCount="indefinite"/>')
        cells.append(
            f'<rect x="{MX + x * STEP}" y="{MT + row * STEP}" width="{CELL}" height="{CELL}" rx="3.5" '
            f'fill="{POND["water"][lvl]}" fill-opacity="{op}">{twinkle}'
            f'<title>{d["date"]} · {n} contribution{"s" if n != 1 else ""}</title></rect>')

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
                       f'<rect x="6" y="6" width="{W - 12}" height="{pond_h}" fill="#3a0406" opacity="0.38"/>')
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
    <feTurbulence type="fractalNoise" baseFrequency="0.012 0.03" numOctaves="2" seed="11" result="n"/>
    <feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -3.2 1.9" result="m"/>
    <feComposite in="SourceGraphic" in2="m" operator="in"/>
  </filter>
  <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.6"/></filter>
  <clipPath id="clip-{tid}"><rect x="6" y="6" width="{W - 12}" height="{pond_h}" rx="22"/></clipPath>
  {ART_DEFS}
  <radialGradient id="glint"><stop offset="0" stop-color="{POND['foam']}"/><stop offset="1" stop-color="{POND['foam']}" stop-opacity="0"/></radialGradient>
  <linearGradient id="bar-{tid}" x1="0" x2="1"><stop offset="0" stop-color="#e4501d"/><stop offset="1" stop-color="#f6a35c"/></linearGradient>
</defs>

<g clip-path="url(#clip-{tid})">
  <rect x="6" y="6" width="{W - 12}" height="{pond_h}" fill="url(#pond-{tid})"/>
  {water_layer}

  {shimmer(W, pond_h, rng)}
  <g>{''.join(cells)}</g>

  {swirl(MX + gw * 0.12, MT + gh * 0.25, 9, 20, 0)}
  {swirl(MX + gw * 0.40, MT + gh * 0.85, 11, 200, 1.5)}
  {swirl(MX + gw * 0.70, MT + gh * 0.15, 8, 140, 3)}
  {swirl(MX + gw * 0.93, MT + gh * 0.70, 10, 300, 4.5)}
  {bubbles(MX + gw * 0.25, MT + gh * 0.6, 0)}
  {bubbles(MX + gw * 0.82, MT + gh * 0.45, 2.2)}

  <!-- koi (its drawing carries its own soft shadow) -->
  <g>{koi_art(size)}{mouth_bubbles(size)}{swim.motion()}</g>
  {food(*swim.point(swim.length * 0.3))}

  {pads}
  {petals(W, pond_h, rng)}
</g>
<rect x="6.5" y="6.5" width="{W - 13}" height="{pond_h - 1}" rx="22" fill="none" stroke="{POND['rim']}" stroke-opacity="0.6"/>

<g font-family="{SERIF}">
  <g transform="translate({MX - 4},{fy - 15})">
    <rect width="20" height="20" rx="2.5" fill="#c8321f"/>
    <rect x="1.8" y="1.8" width="16.4" height="16.4" rx="1.6" fill="none" stroke="#f6e6d8" stroke-width="0.7" opacity="0.8"/>
    <path d="M3.5,11.5 C6,6.5 11,5.5 15.5,8.5 C13,9.5 11.5,11 9.5,12.5 C7.5,13.5 5.5,13 3.5,11.5 Z M3.5,11.5 L1.5,9 L2,14 Z" fill="#f6e6d8"/>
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
