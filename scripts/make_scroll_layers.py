#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从已缓存的公版长卷生成 18 Pro Max 背景层（全文版 / 金句版各一张）。

直接 import 本 skill 的 make_scroll_bg.py 取 trim_mount / build，
**跳过 commons_info 联网**——Wikimedia 大文件下载常 SSL EOF，全卷应先由
fetch_scroll_source.py 落到 ~/.cache/iphone-wallpaper/ 再复用。

两版压暗强度不同：全文版字多，压得重；金句版字大，让画多露一点。
判据与 skill 一致：text-band 亮度 < 0.28（骨白字对比度 > 7:1）。

用法
  python make_scroll_layers.py --preset all --outdir out
  python make_scroll_layers.py --preset qingming --outdir out --pos 0.62
  python make_scroll_layers.py --preset qianli --outdir out --width 1320 --height 2868
"""
from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
CACHE = Path.home() / ".cache" / "iphone-wallpaper"
SKILL_SCROLL_BG = HERE / "make_scroll_bg.py"
W, H = 1320, 2868

spec = importlib.util.spec_from_file_location("msb", SKILL_SCROLL_BG)
msb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(msb)

# preset -> (缓存定位器, 手挑取景位置, 全文/金句各自的调色参数)
#   sat, grade, key, band_dim, edge_dim
SCROLLS = {
    "qingming": {
        "file": "Alongtheriver_QingMing.jpg",
        "tag": "qm",
        "pos": 0.62,
        "full": dict(sat=0.72, grade=[0.98, 0.96, 0.90], key=0.56,
                     band_dim=0.46, edge_dim=0.50),
        "gem": dict(sat=0.76, grade=[0.98, 0.96, 0.90], key=0.62,
                    band_dim=0.38, edge_dim=0.46),
    },
    "qianli": {
        "file": "Wang_Ximeng*.jpg",
        "tag": "ql",
        "pos": 0.762,
        "full": dict(sat=0.78, grade=[0.86, 1.02, 0.92], key=0.60,
                     band_dim=0.40, edge_dim=0.48),
        "gem": dict(sat=0.78, grade=[0.86, 1.02, 0.92], key=0.62,
                    band_dim=0.34, edge_dim=0.46),
    },
}


def source_path(preset: str) -> Path:
    pat = SCROLLS[preset]["file"]
    hits = sorted(CACHE.glob(pat))
    if not hits:
        raise SystemExit(
            f"缓存里没有 {preset} 全卷（{CACHE / pat}）。\n"
            f"先跑：python fetch_scroll_source.py --preset {preset}")
    return hits[0]


def load(preset: str) -> Image.Image:
    src = source_path(preset)
    im = Image.open(src).convert("RGB")
    top, bot = msb.trim_mount(im)
    im = im.crop((0, top, im.width, bot))
    print(f"load  {src.name[:52]}  {im.width}x{im.height} (mount {top}..{bot})")
    return im


def make_one(im: Image.Image, outdir: Path, tag: str, variant: str,
             pos: float, params: dict, w: int, h: int) -> float:
    result, lum, band_lum = msb.build(
        im, w, h, pos, sat=params["sat"], grade=params["grade"],
        key=params["key"], lift=0.012,
        band_dim=params["band_dim"], edge_dim=params["edge_dim"])
    out = outdir / f"bg-{tag}-{variant}.png"
    result.save(out, optimize=True)
    flag = "OK" if band_lum < 0.28 else "!! TOO BRIGHT"
    print(f"{out.name:18s} pos={pos:.3f}  mean={lum:.3f}  "
          f"text-band={band_lum:.3f}  {flag}")
    return band_lum


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", default="all",
                    choices=[*SCROLLS, "all"], help="长卷预设（默认 all）")
    ap.add_argument("--outdir", default=".", help="背景层输出目录")
    ap.add_argument("--width", type=int, default=W)
    ap.add_argument("--height", type=int, default=H)
    ap.add_argument("--pos", type=float, help="覆盖该预设的手挑取景位置 0–1")
    a = ap.parse_args()

    outdir = Path(a.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    keys = list(SCROLLS) if a.preset == "all" else [a.preset]
    results = {}
    for key in keys:
        cfg = SCROLLS[key]
        im = load(key)
        pos = a.pos if a.pos is not None else cfg["pos"]
        for variant in ("full", "gem"):
            results[f"{cfg['tag']}-{variant}"] = make_one(
                im, outdir, cfg["tag"], variant, pos, cfg[variant],
                a.width, a.height)
    bad = [k for k, v in results.items() if v >= 0.28]
    if bad:
        raise SystemExit(f"文字带过亮：{bad}；调大 SCROLLS 里的 band_dim 或降低 key 后重跑")
    print(f"\nOK  {len(results)} 张背景层，文字带亮度 "
          f"{min(results.values()):.3f}–{max(results.values()):.3f}（标准 < 0.28）")


if __name__ == "__main__":
    main()
