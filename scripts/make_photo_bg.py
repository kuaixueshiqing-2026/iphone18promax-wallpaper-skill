#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把用户提供的照片/画作处理成 18 Pro Max 壁纸背景层（画意版）。

流程（沿用 skill 的压暗参数体系）：
  cover 裁切 → 降饱和 / 青绿分级 / 全局压暗
  → 分层虚化（文字带更虚，上下保留画意）
  → 文字带墨绿雾遮罩 + 顶部时钟/底部按钮暗角 + 四角暗角
  → 校验文字带亮度 < 0.28

输出两版：全文版字多压得重（默认 0.64），金句版字大让画多露（默认 0.46）。
实测青绿山水：0.184 / 0.252，均通过。

用法
  python make_photo_bg.py --src ~/Pictures/青绿山水.jpg --outdir out
  python make_photo_bg.py --src photo.jpg --tag photo --full-amp 0.70 --gem-amp 0.50
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

W, H = 1320, 2868
DARK = np.array([0.027, 0.051, 0.039], np.float32)   # #070d0a 墨绿黑
LUM_W = np.array([0.2126, 0.7152, 0.0722], np.float32)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def to_img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def cover(src: Path) -> Image.Image:
    im = Image.open(src).convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = max(0, (im.width - W) // 2)
    y = max(0, (im.height - H) // 2)
    return im.crop((x, y, x + W, y + H))


def make(src: Path, out: Path, band_amp: float) -> float:
    a = np.asarray(cover(src), np.float32) / 255
    g = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    a = g + (a - g) * 0.82                        # 降饱和
    a *= np.array([0.93, 1.02, 0.97], np.float32)  # 压红提绿
    a *= 0.82                                     # 全局压暗
    base = to_img(a)

    # 分层虚化：上下画意较清晰，文字带沉入雾中
    soft = np.asarray(base.filter(ImageFilter.GaussianBlur(4)), np.float32) / 255
    mist = np.asarray(base.filter(ImageFilter.GaussianBlur(15)), np.float32) / 255
    yy = np.arange(H, dtype=np.float32)[:, None]
    focus = smoothstep(850, 1200, yy) * (1 - smoothstep(2200, 2500, yy))
    a = soft * (1 - 0.85 * focus[..., None]) + mist * (0.85 * focus[..., None])

    # 文字带雾 + 系统 UI 区暗角 + 四角暗角
    band = smoothstep(820, 1150, yy) * (1 - smoothstep(2250, 2550, yy))
    edge = np.maximum(1 - smoothstep(620, 900, yy), smoothstep(2420, 2680, yy))
    alpha = np.maximum(band_amp * band, 0.45 * edge)          # (H,1)
    xx = np.arange(W, dtype=np.float32)[None, :]
    rad = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
    alpha = np.maximum(alpha, np.clip((rad - 0.62) / 1.0, 0, 1) * 0.18)
    a = a * (1 - alpha[..., None]) + DARK * alpha[..., None]

    to_img(a).save(out, optimize=True)
    lum = a @ LUM_W
    tb = float(lum[1050:2220].mean())
    print(f"{out.name}  band_amp={band_amp}  文字带亮度={tb:.3f} "
          f"(标准 <0.28)  顶部={lum[:760].mean():.3f}  底部={lum[2500:].mean():.3f}")
    return tb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="用户提供的照片/画作路径")
    ap.add_argument("--outdir", default=".", help="输出目录")
    ap.add_argument("--tag", default="qinglv", help="文件名标签（默认 qinglv）")
    ap.add_argument("--full-amp", type=float, default=0.64, help="全文版压暗强度")
    ap.add_argument("--gem-amp", type=float, default=0.46, help="金句版压暗强度")
    a = ap.parse_args()

    src = Path(a.src).expanduser().resolve()
    if not src.exists():
        raise SystemExit(f"找不到图片：{src}")
    outdir = Path(a.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    vals = [
        make(src, outdir / f"bg-{a.tag}-full.png", a.full_amp),
        make(src, outdir / f"bg-{a.tag}-gem.png", a.gem_amp),
    ]
    if any(v >= 0.28 for v in vals):
        raise SystemExit("文字带过亮，白字会糊；调大 --full-amp / --gem-amp 后重跑")
    print(f"\nOK  2 张画意背景层，文字带亮度 {min(vals):.3f}–{max(vals):.3f}")


if __name__ == "__main__":
    main()
