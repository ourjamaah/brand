# /// script
# dependencies = ["fonttools", "resvg-py", "pillow"]
# ///
"""Build every logo file in dist/ from the symbol geometry and the fonts in fonts/.

Run: uv run build.py
"""
import io
from pathlib import Path

import resvg_py
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image

ROOT = Path(__file__).parent
OUT = ROOT / "dist"
NAVY, CREAM, GOLD = "#1f3461", "#fdf9ef", "#c8963e"
NAME, MISSION = "Our Jamaah", "Bringing Muslims together, one jamaah at a time."


def symbol(ink, gold, x=0, y=0, size=64):
    """The ring of people around the Ka'bah; the front person (gold) is the one joining."""
    caps = "".join(
        f'<rect x="27.5" y="3" width="9" height="14" rx="4.5" transform="rotate({a} 32 32)"/>'
        for a in (0, 45, 90, 135, 225, 270, 315)
    )
    s = size / 64
    return (
        f'<g transform="translate({x} {y}) scale({s})"><g fill="{ink}">{caps}'
        f'<rect x="25" y="25" width="14" height="14" rx="4"/></g>'
        f'<rect x="27.5" y="47" width="9" height="14" rx="4.5" fill="{gold}"/></g>'
    )


def text_path(font_file, weight, text, size):
    """Text as outlines, so the files need no font installed. Returns (d, x0, y0, x1, y1)."""
    font = instantiateVariableFont(TTFont(ROOT / "fonts" / font_file), {"wght": weight})
    gs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    k = size / font["head"].unitsPerEm
    svg, bounds, x = SVGPathPen(gs), BoundsPen(gs), 0
    for ch in text:
        g = cmap[ord(ch)]
        t = (k, 0, 0, -k, x, 0)  # flip y: font units are y-up
        gs[g].draw(TransformPen(svg, t))
        gs[g].draw(TransformPen(bounds, t))
        x += hmtx[g][0] * k
    return (svg.getCommands(), *bounds.bounds)


def svg_doc(w, h, body, bg=None):
    rect = f'<rect width="{w}" height="{h}" fill="{bg}"/>' if bg else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{rect}{body}</svg>\n'


def write(name, svg, png_sizes=()):
    (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")
    for px in png_sizes:
        png = bytes(resvg_py.svg_to_bytes(svg_string=svg, width=px))
        (OUT / f"{name}-{px}.png").write_bytes(png)


def main():
    OUT.mkdir(exist_ok=True)
    word, wx0, wy0, wx1, wy1 = text_path("Nunito.ttf", 800, NAME, 44)
    ww, wh = wx1 - wx0, wy1 - wy0
    schemes = {"color": (NAVY, GOLD, NAVY), "reverse": (CREAM, GOLD, CREAM),
               "black": ("#000", "#000", "#000"), "white": ("#fff", "#fff", "#fff")}

    for scheme, (ink, gold, text) in schemes.items():
        write(f"symbol-{scheme}", svg_doc(64, 64, symbol(ink, gold)), (512,))
        # Horizontal: symbol, a gap of a quarter symbol, then the name centred on it.
        w, h = 64 + 16 + ww, 64
        body = symbol(ink, gold) + f'<path fill="{text}" transform="translate({80 - wx0} {32 - wy0 - wh / 2})" d="{word}"/>'
        write(f"logo-horizontal-{scheme}", svg_doc(w, h, body), (1200,))
        # Stacked: symbol above the name.
        w, h = max(ww, 64), 64 + 14 + wh
        body = symbol(ink, gold, (w - 64) / 2) + f'<path fill="{text}" transform="translate({(w - ww) / 2 - wx0} {78 - wy0})" d="{word}"/>'
        write(f"logo-stacked-{scheme}", svg_doc(w, h, body), (800,))

    # App icon and favicons: reversed symbol on a navy rounded square.
    icon = svg_doc(64, 64, f'<rect width="64" height="64" rx="14" fill="{NAVY}"/>' + symbol(CREAM, GOLD, 8, 8, 48))
    write("icon", icon, (16, 32, 48, 180, 192, 512))
    imgs = [Image.open(OUT / f"icon-{s}.png") for s in (16, 32, 48)]
    imgs[0].save(OUT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)], append_images=imgs[1:])

    # Social preview image (1200x630).
    m, mx0, my0, mx1, _ = text_path("Figtree.ttf", 500, MISSION, 40)
    big = 2.2  # scale of the horizontal lockup
    lw = (64 + 16 + ww) * big
    lx = (1200 - lw) / 2
    body = (f'<g transform="translate({lx} 210) scale({big})">' + symbol(CREAM, GOLD)
            + f'<path fill="{CREAM}" transform="translate({80 - wx0} {32 - wy0 - wh / 2})" d="{word}"/></g>'
            + f'<path fill="{CREAM}" opacity=".85" transform="translate({(1200 - (mx1 - mx0)) / 2 - mx0} 420)" d="{m}"/>')
    write("og-image", svg_doc(1200, 630, body, NAVY), (1200,))

    # YouTube: avatar 800x800 (shown as a circle), banner 2560x1440 (keep art in the central 1546x423), watermark 150x150.
    write("youtube-avatar", svg_doc(800, 800, symbol(CREAM, GOLD, 160, 160, 480), NAVY), (800,))
    s = 3.4
    lw = (64 + 16 + ww) * s
    body = (f'<g transform="translate({(2560 - lw) / 2} {720 - 32 * s - 40})" >'
            + f'<g transform="scale({s})">' + symbol(CREAM, GOLD)
            + f'<path fill="{CREAM}" transform="translate({80 - wx0} {32 - wy0 - wh / 2})" d="{word}"/></g></g>'
            + f'<path fill="{CREAM}" opacity=".85" transform="translate({(2560 - (mx1 - mx0)) / 2 - mx0} {720 + 32 * s + 30})" d="{m}"/>')
    write("youtube-banner", svg_doc(2560, 1440, body, NAVY), (2560,))
    # GitHub organization profile README banner (1280x320).
    s, lw = 1.9, (64 + 16 + ww) * 1.9
    body = (f'<g transform="translate({(1280 - lw) / 2} 70) scale({s})">' + symbol(CREAM, GOLD)
            + f'<path fill="{CREAM}" transform="translate({80 - wx0} {32 - wy0 - wh / 2})" d="{word}"/></g>'
            + f'<path fill="{CREAM}" opacity=".85" transform="translate({(1280 - (mx1 - mx0) * .8) / 2 - mx0 * .8} 255) scale(.8)" d="{m}"/>')
    write("github-banner", svg_doc(1280, 320, body, NAVY), (1280,))
    write("youtube-watermark", svg_doc(150, 150, symbol("#fff", "#fff", 15, 15, 120)), (150,))
    print(f"wrote {len(list(OUT.iterdir()))} files to {OUT}")


if __name__ == "__main__":
    main()
