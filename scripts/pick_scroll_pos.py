#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""长卷取景候选联系表：按目标竖幅比例裁 N 个候选窗，供人工挑位置。

自动打分（make_scroll_bg.py 的 pick_position）常落在题跋或留白，
长卷务必先看一遍候选图再定 --pos。已手挑验证：
  清明上河图（宋本）pos 0.62    千里江山图 pos 0.762

用法
  python pick_scroll_pos.py --source qingming --outdir out
  python pick_scroll_pos.py --source qianli --positions 0.70,0.74,0.78,0.82
  python pick_scroll_pos.py --source /path/to/scroll.jpg --outdir out
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CACHE = Path.home() / ".cache" / "iphone-wallpaper"
W, H = 1320, 2868
DEFAULT_POS = [0.10, 0.22, 0.34, 0.46, 0.54, 0.62, 0.74, 0.86]
CW, CH = 240, 521
ALIASES = {
    "qingming": "Alongtheriver_QingMing.jpg",
    "qianli": "Wang_Ximeng*.jpg",
}


def font(sz: int):
    for p in ("/System/Library/Fonts/Supplemental/Arial.ttf",
              "/System/Library/Fonts/STHeiti Medium.ttc"):
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            continue
    return ImageFont.load_default()


def resolve(source: str) -> Path:
    if source in ALIASES:
        hits = sorted(CACHE.glob(ALIASES[source]))
        if not hits:
            raise SystemExit(f"缓存缺失，先跑 fetch_scroll_source.py --preset {source}")
        return hits[0]
    p = Path(source).expanduser().resolve()
    if not p.exists():
        raise SystemExit(f"找不到长卷文件：{p}")
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="qingming",
                    help="qingming / qianli / 本地长卷路径")
    ap.add_argument("--outdir", default=".", help="联系表输出目录")
    ap.add_argument("--positions", help="逗号分隔的 0–1 位置（默认 8 个）")
    a = ap.parse_args()

    src = resolve(a.source)
    positions = ([float(x) for x in a.positions.split(",")]
                 if a.positions else DEFAULT_POS)
    im = Image.open(src).convert("RGB")
    crop_w = round(im.height * W / H)
    print(f"source {src.name[:50]}  {im.width}x{im.height}  crop_w={crop_w}")

    cols = 4
    rows = (len(positions) + cols - 1) // cols
    sheet = Image.new("RGB",
                      (cols * CW + (cols + 1) * 16,
                       rows * (CH + 34) + (rows + 1) * 16),
                      (250, 249, 244))
    dr = ImageDraw.Draw(sheet)
    f = font(20)

    for i, pos in enumerate(positions):
        x = int((im.width - crop_w) * max(0.0, min(1.0, pos)))
        tile = im.crop((x, 0, x + crop_w, im.height)).resize((CW, CH), Image.LANCZOS)
        cx = 16 + (i % cols) * (CW + 16)
        cy = 16 + (i // cols) * (CH + 34 + 16)
        sheet.paste(tile, (cx, cy))
        dr.text((cx + 4, cy + CH + 5), f"pos {pos:.2f}   x={x}",
                font=f, fill=(42, 42, 40))

    outdir = Path(a.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f"_取景候选_{Path(src).stem[:20]}.png"
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
