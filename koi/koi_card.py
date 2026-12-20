"""Frame the git-koi GIF in a small koi-style card.

    python3 koi/koi_card.py koi/koi.gif koi/koi-card.svg

Run by .github/workflows/git-koi.yml right after the Action draws the day's koi.
The GIF is embedded, since GitHub blocks outside links inside an SVG.
"""
import base64
import importlib.util
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("make_cards", ROOT / "assets/cards/make_cards.py")
mc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mc)


def koi_card(gif_path):
    uri = "data:image/gif;base64," + base64.b64encode(Path(gif_path).read_bytes()).decode()
    W, H = 880, 280
    px, py, pw, ph = 300, 18, 562, 244          # the pond the koi roams
    k = 210                                     # size of the koi's frame
    # a slow wander through the pond (top-left corner of the frame), closed loop
    path = (f"M{px-30},{py+20} C{px+120},{py-60} {px+260},{py+90} {px+380},{py-10} "
            f"S{px+420},{py+110} {px+300},{py+70} S{px+60},{py+120} {px-20},{py+70} "
            f"S{px-90},{py+60} {px-30},{py+20} Z")
    lines = ["A pixel koi that swims here", "every day, drawn from my", "public GitHub activity."]
    text = "".join(f'<text x="34" y="{104 + i*22}" font-family="{mc.SANS}" font-size="15" fill="{mc.TEXT}" fill-opacity="0.82">{t}</text>'
                   for i, t in enumerate(lines))
    rip = "".join(
        f'<ellipse cx="{x}" cy="{y}" rx="10" ry="3" fill="none" stroke="{mc.PINK}" stroke-opacity="0">'
        f'<animate attributeName="rx" values="6;44" dur="5s" begin="{d}s" repeatCount="indefinite"/>'
        f'<animate attributeName="ry" values="2;12" dur="5s" begin="{d}s" repeatCount="indefinite"/>'
        f'<animate attributeName="stroke-opacity" values="0.35;0" dur="5s" begin="{d}s" repeatCount="indefinite"/></ellipse>'
        for x, y, d in [(px+120, py+170, 0), (px+420, py+80, 1.7), (px+300, py+200, 3.4)])
    body = f'''  <linearGradient id="waterg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#1b0e14"/><stop offset="1" stop-color="#0a0709"/>
  </linearGradient>
  <clipPath id="pondclip"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14"/></clipPath>
  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="url(#waterg)"/>
  <g clip-path="url(#pondclip)">
    {rip}
    {mc.art("waves-right", px+pw-300, py+ph-66, 300, 68, 'opacity="0.55"')}
    <g>
      <animateMotion dur="38s" repeatCount="indefinite" path="{path}"/>
      <image x="0" y="0" width="{k}" height="{k}" href="{uri}" style="image-rendering:pixelated"/>
    </g>
    {mc.art("lotus-pad", px+18, py+ph-70, 86, 64)}
  </g>
  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="none" stroke="{mc.RED}" stroke-opacity="0.45"/>
{mc.title(14, 62, "My Koi", mc.ICON_KOI)}
  {text}
  <text x="34" y="190" font-family="{mc.SANS}" font-size="14" font-weight="600" fill="{mc.RED}">More commits, bigger koi.</text>
{mc.chips(34, 206, ["updates daily", "git-koi"], 240)}
  <text x="34" y="256" font-family="{mc.SANS}" font-size="10" fill="{mc.DIM}">drawn {date.today():%d %b %Y}</text>'''
    return mc.card(W, H, "My koi: a pixel koi that swims freely around a pond every day, drawn from my public GitHub activity. More commits, bigger koi.", body)

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    Path(out).write_text(koi_card(src))
    print("wrote", out)
