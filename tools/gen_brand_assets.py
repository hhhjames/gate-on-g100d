"""Generate the 「片门 GATE」 brand identity SVGs (logo-dark.svg & logo-light.svg).

Faithfully reproduces the 片门 GATE Brand Logo Identity Specification Sheet:
  - 4 crisp corner L-brackets framing the optical gate square
  - Tall hollow film-gate aperture on the left
  - Precision optical '+' crosshair in the center
  - 3x5 tapering pixel/Bayer optical matrix on the right
  - Exact font-independent <path> outlines for "片门 GATE" and subtitle "<MODEL> // M4:3 DARKROOM"
    (extracted from toolbox/web/gate_ui_medium.otf & design/ui/assets.json Barlow Medium / Condensed)

Usage:
    python -B tools/gen_brand_assets.py [--model DC-G100D] [--out docs/images]
"""
from __future__ import annotations

import argparse
import base64
import io
import json
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
TOP = HERE.parent


def load_fonts():
    zh_path = TOP / "toolbox" / "web" / "gate_ui_medium.otf"
    zh = TTFont(str(zh_path))
    assets = json.loads((TOP / "design" / "ui" / "assets.json").read_text("utf-8"))
    latin = TTFont(io.BytesIO(base64.b64decode(assets["Barlow-Medium"])))
    mono = TTFont(io.BytesIO(base64.b64decode(assets["BarlowCondensed-SemiBold"])))
    return zh, latin, mono


def text_path(font: TTFont, text: str, x: float, baseline_y: float, px: float, tracking: float = 0.0) -> tuple[str, float]:
    cmap = font.getBestCmap()
    gset = font.getGlyphSet()
    upm = float(font["head"].unitsPerEm)
    scale = px / upm
    pen = SVGPathPen(gset)
    cur_x = x
    for i, ch in enumerate(text):
        if ch == " ":
            cur_x += px * 0.28 + tracking
            continue
        gname = cmap[ord(ch)]
        tpen = TransformPen(pen, (scale, 0, 0, -scale, cur_x, baseline_y))
        gset[gname].draw(tpen)
        adv = float(font["hmtx"][gname][0]) * scale
        cur_x += adv + (tracking if i + 1 < len(text) else 0.0)
    return pen.getCommands(), cur_x - x


def gate_mark_svg(x0: float, y0: float, size: float, ink: str, accent: str) -> str:
    """Draw the signature 片门 GATE geometric mark in a [size x size] box at (x0, y0)."""
    s = size / 100.0
    parts: list[str] = []

    def rect(x: float, y: float, w: float, h: float, fill: str, r: float = 0.0) -> None:
        rx = f' rx="{r * s:.2f}"' if r > 0 else ""
        parts.append(
            f'<rect x="{x0 + x * s:.2f}" y="{y0 + y * s:.2f}" '
            f'width="{w * s:.2f}" height="{h * s:.2f}"{rx} fill="{fill}"/>'
        )

    # 4 corner L-brackets (thickness 8.5, arm 26)
    t, a = 8.5, 25.5
    # Top-left
    rect(0, 0, a, t, ink)
    rect(0, 0, t, a, ink)
    # Top-right
    rect(100 - a, 0, a, t, ink)
    rect(100 - t, 0, t, a, ink)
    # Bottom-left
    rect(0, 100 - t, a, t, ink)
    rect(0, 100 - a, t, a, ink)
    # Bottom-right
    rect(100 - a, 100 - t, a, t, ink)
    rect(100 - t, 100 - a, t, a, ink)

    # Left vertical hollow film-gate aperture (exact proportion from spec sheet)
    gx, gy, gw, gh, gt = 16.5, 19.0, 26.0, 62.0, 6.4
    parts.append(
        f'<path fill="{ink}" fill-rule="evenodd" d="'
        f'M{x0 + gx * s:.2f},{y0 + gy * s:.2f} h{gw * s:.2f} v{gh * s:.2f} h{-gw * s:.2f} Z '
        f'M{x0 + (gx + gt) * s:.2f},{y0 + (gy + gt) * s:.2f} h{(gw - 2 * gt) * s:.2f} v{(gh - 2 * gt) * s:.2f} h{-(gw - 2 * gt) * s:.2f} Z"/>'
    )

    # Center precision optical '+' crosshair (accent)
    rect(46.0, 48.6, 8.8, 2.8, accent)
    rect(49.0, 45.6, 2.8, 8.8, accent)

    # Right 3x5 tapering pixel / Bayer optical matrix (accent)
    col_x = (58.2, 69.8, 79.4)
    col_w = (8.4, 6.2, 4.4)
    col_h = (9.4, 8.0, 6.6)
    row_centers = (24.0, 37.0, 50.0, 63.0, 76.0)
    for cx, cw, ch in zip(col_x, col_w, col_h):
        for rc in row_centers:
            rect(cx, rc - ch / 2.0, cw, ch, accent)

    return "\n  ".join(parts)


def make_lockup_svg(
    model: str,
    ink: str,
    accent: str,
    divider: str,
    sub_color: str,
    zh_font: TTFont,
    latin_font: TTFont,
    mono_font: TTFont,
    label: str,
) -> str:
    # Horizontal lockup viewBox 600 x 148
    mark = gate_mark_svg(18, 20, 108, ink, accent)
    d_zh, w_zh = text_path(zh_font, "片门", 178, 84, 58, tracking=3.5)
    d_gate, _ = text_path(latin_font, "GATE", 178 + w_zh + 18, 84, 60, tracking=3.2)
    subtitle = f"{model} // M4:3 DARKROOM"
    d_sub, _ = text_path(mono_font, subtitle, 180, 118, 19.5, tracking=2.6)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 148" width="600" height="148" role="img" aria-label="{label}">
  <title>{label}</title>
  {mark}
  <rect x="150" y="22" width="1.8" height="104" fill="{divider}"/>
  <path d="{d_zh}" fill="{accent}"/>
  <path d="{d_gate}" fill="{ink}"/>
  <path d="{d_sub}" fill="{sub_color}"/>
</svg>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="DC-G100D", help="Camera model shown in lockup subtitle (e.g. DC-G100D or DC-G100)")
    ap.add_argument("--out", type=Path, default=TOP / "docs" / "images", help="Output directory for logo-dark.svg and logo-light.svg")
    args = ap.parse_args()

    zh, latin, mono = load_fonts()
    args.out.mkdir(parents=True, exist_ok=True)
    label = f"片门 GATE — {args.model}"

    dark_svg = make_lockup_svg(
        model=args.model,
        ink="#F3F4EF",
        accent="#C8FF2E",
        divider="#5C6258",
        sub_color="#A8ADA4",
        zh_font=zh,
        latin_font=latin,
        mono_font=mono,
        label=label,
    )
    light_svg = make_lockup_svg(
        model=args.model,
        ink="#1B1E21",
        accent="#EE4B17",
        divider="#BDB8AE",
        sub_color="#565A5F",
        zh_font=zh,
        latin_font=latin,
        mono_font=mono,
        label=label,
    )
    (args.out / "logo-dark.svg").write_text(dark_svg, encoding="utf-8", newline="\n")
    (args.out / "logo-light.svg").write_text(light_svg, encoding="utf-8", newline="\n")
    print(f"Wrote {args.out / 'logo-dark.svg'} ({len(dark_svg)} B) and {args.out / 'logo-light.svg'} ({len(light_svg)} B)")


if __name__ == "__main__":
    main()
