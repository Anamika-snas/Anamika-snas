"""Let the git-koi koi swim a wide pond card, turning to face where it goes.

    python3 koi/koi_card.py koi/koi.gif koi/koi-card.svg      (needs Pillow)

Run by .github/workflows/git-koi.yml right after the Action draws the day's koi.
The koi itself is drawn by git-koi (https://github.com/yalongwastaken/git-koi).
In its GIF the koi circles a 512x512 frame. Here each frame is cut around the
koi and turned so the koi faces right; the card then moves that koi along a
path with rotate="auto", so it always swims head first. Pictures are embedded,
since GitHub blocks outside links inside an SVG.
"""
import base64
import importlib.util
import io
import math
import sys
from datetime import date
from pathlib import Path

from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("make_cards", ROOT / "assets/cards/make_cards.py")
mc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mc)

GIT_KOI = "github.com/yalongwastaken/git-koi"
STEP = 3            # keep every 3rd GIF frame
SMOOTH = 4          # frames either side used to find the koi's heading
SIZE = 0.8          # koi size in the card; frames are shrunk to this when built, so the browser never rescales them


def centroid(frame):
    a = frame.getchannel("A")
    w, h = a.size
    px = a.load()
    sx = sy = n = 0
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            if px[x, y]:
                sx += x; sy += y; n += 1
    return (sx / n, sy / n) if n else (w / 2, h / 2)


def swimmer(gif_path, scale=1.0):
    """Animated WebP of the koi facing right, at `scale`, plus where its centre sits in it."""
    gif = Image.open(gif_path)
    frames = [f.convert("RGBA") for f in ImageSequence.Iterator(gif)]
    delay = gif.info.get("duration", 70)
    cs = [centroid(f) for f in frames]
    n = len(frames)
    heads = []
    for i in range(n):
        (x0, y0), (x1, y1) = cs[(i - SMOOTH) % n], cs[(i + SMOOTH) % n]
        heads.append(math.degrees(math.atan2(y1 - y0, x1 - x0)))

    side = 2 * max(frames[0].size)
    turned = []
    for i in range(0, n, STEP):
        canvas = Image.new("RGBA", (side, side))
        cx, cy = cs[i]
        canvas.paste(frames[i], (round(side / 2 - cx), round(side / 2 - cy)))
        # PIL turns counter-clockwise; the heading is measured clockwise (y points down)
        turned.append(canvas.rotate(heads[i], resample=Image.NEAREST, center=(side / 2, side / 2)))

    box = None
    for t in turned:
        b = t.getbbox()
        if b:
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    size = (round((box[2] - box[0]) * scale), round((box[3] - box[1]) * scale))
    sprites = [t.crop(box).resize(size, Image.NEAREST) for t in turned]
    buf = io.BytesIO()
    sprites[0].save(buf, "WEBP", save_all=True, append_images=sprites[1:], duration=delay * STEP,
                    loop=0, lossless=True, method=6)
    return buf.getvalue(), size, ((side / 2 - box[0]) * scale, (side / 2 - box[1]) * scale)


def koi_card(gif_path):
    webp, (sw, sh), (ox, oy) = swimmer(gif_path, SIZE)
    uri = "data:image/webp;base64," + base64.b64encode(webp).decode()
    W, H = 880, 280
    px, py, pw, ph = 300, 18, 562, 244          # the pond the koi roams
    # one smooth loop through the pond, for the koi's centre
    path = ("M440,95 C520,62 690,62 775,110 C830,145 805,200 715,200 "
            "C625,200 565,155 480,168 C405,182 365,140 440,95 Z")
    lines = ["A pixel koi that swims here", "every day, drawn from my", "public GitHub activity."]
    text = "".join(f'<text x="34" y="{98 + i*22}" font-family="{mc.SANS}" font-size="15" fill="{mc.TEXT}" fill-opacity="0.82">{t}</text>'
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
      <animateMotion dur="34s" repeatCount="indefinite" rotate="auto" path="{path}"/>
      <image x="{-ox:.1f}" y="{-oy:.1f}" width="{sw}" height="{sh}" href="{uri}" style="image-rendering:pixelated"/>
    </g>
    {mc.art("lotus-pad", px+18, py+ph-70, 86, 64)}
  </g>
  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="none" stroke="{mc.RED}" stroke-opacity="0.45"/>
{mc.title(14, 56, "My Koi", mc.ICON_KOI)}
  {text}
  <text x="34" y="182" font-family="{mc.SANS}" font-size="14" font-weight="600" fill="{mc.RED}">More commits, bigger koi.</text>
{mc.chips(34, 196, ["updates daily", "git-koi"], 240)}
  <text x="34" y="246" font-family="{mc.SANS}" font-size="10.5" fill="{mc.DIM}">Koi by git-koi · {GIT_KOI}</text>
  <text x="34" y="262" font-family="{mc.SANS}" font-size="10" fill="{mc.DIM}">drawn {date.today():%d %b %Y}</text>'''
    return mc.card(W, H, f"My koi: a pixel koi drawn by git-koi ({GIT_KOI}) from my public GitHub activity, swimming freely around a pond. More commits, bigger koi.", body)


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    Path(out).write_text(koi_card(src))
    print("wrote", out)
