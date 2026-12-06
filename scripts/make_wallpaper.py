#!/usr/bin/env python3
"""Vertical-typeset iPhone wallpaper from Chinese text (quotes, poems, mottos).

The vertical-rl / upright CSS column model has three traps that this script
closes by construction — see §"Failure modes" in SKILL.md:
  * character count is read from the text, never assumed
  * every line is an independent block column (display:block, not inline)
  * every line is white-space:nowrap, so a column can never wrap

Usage
  python make_wallpaper.py --line "无善无恶心之体" --line "有善有恶意之动" \
      --line "知善知恶是良知" --line "为善去恶是格物" \
      --attrib "《传习录 · 下》" --device 17promax --bg bg-qianli-1320x2868.png

  python make_wallpaper.py -l "身之主宰便是心" -l "心之所发便是意" \
      -l "意之本体便是知" -l "意之所在便是物" \
      -a "《传习录 · 徐爱录》" -d 17promax          # plain gradient ground
"""
from __future__ import annotations

import argparse
from pathlib import Path

DEVICES = {           # slug: (w, h, base font px)  — see references/devices.md
    "18promax": (1320, 2868, 96),   # 与 17 PM 同分辨率；安全区另见 make_18promax.py
    "17promax": (1320, 2868, 96),
    "15promax": (1290, 2796, 94),
    "17pro":    (1206, 2622, 88),
    "16promax": (1320, 2868, 96),
}

SKINS = {
    #          ink-deep    mid/tint    text        accent
    "evergreen": ("#070d0a", "#0e1a14", "#ece7d9", "#c9a227"),  # 墨绿 · 黑 · 金
    "crimson":   ("#0d0708", "#1c0f11", "#efe6de", "#c9a227"),  # 暗红 · 黑 · 金
    "blue":      ("#06090f", "#0f1826", "#e6ebf0", "#c9a227"),  # 蓝 · 黑 · 金
    "ink":       ("#0a0a0a", "#1c1c1c", "#e8e5dc", "#b98f2a"),  # 纯墨 · 灰阶 · 旧金
}

SERIF = ("'Songti SC', 'STSong', 'Source Han Serif SC', 'SimSun', "
         "'Songti TC', serif")

GRAIN = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' "
         "width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence "
         "type='fractalNoise' baseFrequency='0.85' numOctaves='3'/%3E%3C/filter"
         "%3E%3Crect width='160' height='160' filter='url(%23n)'/%3E%3C/svg%3E\")")


def render(w, h, size, lines, attrib, out, bg=None, skin="evergreen",
           a_size=None):
    # ---- character count is DERIVED, never assumed -------------------------
    counts = [len(l) for l in lines]
    chars = max(counts)
    if len(set(counts)) > 1:
        print(f"!! lines differ in length {counts} — traditional vertical typesetting "
              f"expects equal columns. Layout uses the longest ({chars}).")
    for ln, c in zip(lines, counts):
        print(f"   {c} chars  {ln}")

    ink, mid, text, accent = SKINS[skin]

    col_gap = round(size * 1.45)         # column pitch (block axis in vertical-rl)
    letter = round(size * 0.28)          # gap between characters in a column
    ncols = len(lines)

    body_h = size * chars + letter * (chars - 1)
    body_w = col_gap * ncols

    a_size = a_size or round(size * 0.32)
    a_chars = len(attrib)
    a_letter = round(a_size * 0.34)
    a_h = a_size * a_chars + a_letter * (a_chars - 1)
    a_w = round(a_size * 1.5)
    if a_h > body_h:
        # Short lines get a big font; the attribution is 9+ chars, so it can
        # outgrow the body column and stick out above the text.
        print(f"!! attribution column {a_h}px is taller than the body {body_h}px — "
              f"it will rise above the text. Use --attrib-size <= "
              f"{int(body_h / (a_chars + 0.34 * (a_chars - 1)))}, "
              f"or shorten the attribution.")

    gap = round(size * 0.94)             # space between body and attribution
    block_w = body_w + gap + a_w
    right = round((w - block_w) / 2)
    top = round(h * 0.50 - body_h / 2)   # optically centred; iOS safe zones clear
    a_top = top + body_h - a_h           # attribution hangs from the baseline
    a_right = right + body_w + gap

    # divider sits centred in the gap
    rule_right = a_right - round(gap / 2)
    rule_top = top + round(size * 0.5)
    rule_h = body_h - round(size * 1.0)

    if bg:
        ground = (f"    background-image: url('{Path(bg).name}');\n"
                  f"    background-size: {w}px {h}px;\n"
                  f"    background-position: center;\n"
                  f"    background-repeat: no-repeat;\n"
                  f"    background-color: {ink};")
    else:
        ground = (f"    background: radial-gradient(120% 70% at 50% 32%, "
                  f"{mid} 0%, {ink} 62%, #000 100%);")

    cols = "\n".join(f"      <p>{ln}</p>" for ln in lines)
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"/>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{ width: {w}px; height: {h}px; overflow: hidden; }}
  body {{
{ground}
    position: relative;
  }}
  /* Fine grain — stops a flat gradient from banding on OLED panels. */
  body::after {{
    content: ''; position: absolute; inset: 0; pointer-events: none;
    opacity: 0.05; mix-blend-mode: overlay;
    background-image: {GRAIN};
  }}
  .quote {{
    position: absolute; right: {right}px; top: {top}px;
    width: {body_w}px; height: {body_h + letter}px;
    writing-mode: vertical-rl; text-orientation: upright;
    white-space: nowrap;                /* a column never folds onto itself */
    font-family: {SERIF};
    font-size: {size}px; line-height: {col_gap}px; letter-spacing: {letter}px;
    color: {text};
  }}
  .quote p {{ display: block; }}        /* block = one column per line */
  .rule {{
    position: absolute; right: {rule_right}px; top: {rule_top}px;
    width: 1px; height: {rule_h}px;
    background: linear-gradient(to bottom, transparent 0%,
      {accent}4D 22%, {accent}4D 78%, transparent 100%);
  }}
  .attrib {{
    position: absolute; right: {a_right}px; top: {a_top}px;
    writing-mode: vertical-rl; text-orientation: upright;
    white-space: nowrap;
    font-family: {SERIF};
    font-size: {a_size}px; line-height: {a_w}px; letter-spacing: {a_letter}px;
    color: {accent}; opacity: 0.88;
  }}
</style>
</head>
<body>
  <div class="quote">
{cols}
  </div>
  <div class="rule"></div>
  <div class="attrib">{attrib}</div>
</body>
</html>
"""
    out.write_text(html, encoding="utf-8")
    print(f"write  {out.name}  {w}x{h}  size={size}  chars={chars}  "
          f"block={body_w}x{body_h}  top={top}  bottom={top + body_h}")
    print(f"       attrib {a_chars} chars  top={a_top}  "
          f"safe-zone clear: top {top}px / bottom {h - (top + body_h)}px")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-l", "--line", action="append", required=True,
                    dest="lines", help="one line per column (repeatable)")
    ap.add_argument("-a", "--attrib", default="", help="source attribution")
    ap.add_argument("-d", "--device", default="18promax", choices=sorted(DEVICES))
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    ap.add_argument("--size", type=int, help="base font size (default: per device)")
    ap.add_argument("--attrib-size", type=int, dest="a_size",
                    help="attribution font size (default: 0.32 x body size)")
    ap.add_argument("--bg", help="background image filename (relative to output dir)")
    ap.add_argument("--skin", default="evergreen", choices=sorted(SKINS))
    ap.add_argument("-o", "--out", required=True, help="output .html path")
    a = ap.parse_args()

    dw, dh, dsize = DEVICES[a.device]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    render(a.width or dw, a.height or dh, a.size or dsize,
           a.lines, a.attrib, out, bg=a.bg, skin=a.skin, a_size=a.a_size)


if __name__ == "__main__":
    main()
