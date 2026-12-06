#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""18 Pro Max 壁纸：批量 600px 预览 + 锁屏安全区校验卡 + 多版对照图。

示意卡不是真机 UI 截图，用于目视确认文字块是否落在安全区；iOS 控件位置为估算。

用法
  python preview_safearea.py --dir out
  python preview_safearea.py --dir out --base 临皋闲题_壁纸_18ProMax_全文_清明.png \
      --text-box 212,1078,1108,2209
  python preview_safearea.py --dir out \
      --contact 全文_清明.png:清明上河图·全文 金句_清明.png:清明上河图·金句 \
                全文_千里江山.png:千里江山图·全文 金句_千里江山.png:千里江山图·金句
"""
from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1320, 2868
S = 600 / H
PW = round(W * S)                 # 276
SAFE_TOP, SAFE_BOT = 760, 2500
ISLAND = (515, 33, 805, 145)      # 第三方实测约 290×112 px，垂直位置为示意估算
DEFAULT_TEXT_BOX = (212, 1078, 1108, 2209)   # 71 字全文版实测文字范围（含落款）
FONT_CANDIDATES = (
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
)


def font(sz: int):
    for p in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            continue
    return ImageFont.load_default()


def sc(v: float) -> int:
    return round(v * S)


def wallpapers(d: Path) -> list[Path]:
    return sorted(p for p in d.glob("*.png")
                  if not p.name.startswith("bg-")
                  and "-preview" not in p.name
                  and "安全区校验卡" not in p.name
                  and "对照" not in p.name)


def make_previews(d: Path, items: list[Path]) -> None:
    for p in items:
        im = Image.open(p).convert("RGB")
        if im.size == (W, H):
            im.resize((PW, 600), Image.LANCZOS).save(d / f"{p.stem}-preview.png")
    print(f"previews: {len(items)} -> {PW}x600")


def make_card(d: Path, base: Path, text_box: tuple[int, int, int, int],
              out_name: str) -> Path:
    preview = d / f"{base.stem}-preview.png"
    if not preview.exists():
        base_img = Image.open(base).convert("RGBA").resize((PW, 600), Image.LANCZOS)
    else:
        base_img = Image.open(preview).convert("RGBA")

    card = Image.new("RGBA", (PW + 300, 660), (250, 249, 244, 255))
    card.paste(base_img, (16, 30))

    ov = Image.new("RGBA", card.size, (0, 0, 0, 0))
    o = ImageDraw.Draw(ov)
    o.rectangle((16, 30, 16 + PW, 30 + sc(SAFE_TOP)), fill=(190, 60, 60, 55))
    o.rectangle((16, 30 + sc(SAFE_BOT), 16 + PW, 630), fill=(190, 60, 60, 55))
    card = Image.alpha_composite(card, ov)
    d2 = ImageDraw.Draw(card)

    ix0, iy0, ix1, iy1 = (16 + sc(ISLAND[0]), 30 + sc(ISLAND[1]),
                          16 + sc(ISLAND[2]), 30 + sc(ISLAND[3]))
    d2.rounded_rectangle((ix0, iy0, ix1, iy1), radius=10, fill=(12, 12, 14, 235))
    d2.text((16 + PW // 2 - 34, 30 + sc(190)), "9:41",
            font=font(52), fill=(255, 255, 255, 175))
    d2.text((16 + PW // 2 - 50, 30 + sc(500)), "11月14日 星期六",
            font=font(13), fill=(255, 255, 255, 155))

    bx0, by0, bx1, by1 = (16 + sc(text_box[0]), 30 + sc(text_box[1]),
                          16 + sc(text_box[2]), 30 + sc(text_box[3]))
    for x in range(bx0, bx1, 8):
        d2.line((x, by0, min(x + 4, bx1), by0), fill=(31, 107, 67, 230), width=1)
        d2.line((x, by1, min(x + 4, bx1), by1), fill=(31, 107, 67, 230), width=1)
    for y in range(by0, by1, 8):
        d2.line((bx0, y, bx0, min(y + 4, by1)), fill=(31, 107, 67, 230), width=1)
        d2.line((bx1, y, bx1, min(y + 4, by1)), fill=(31, 107, 67, 230), width=1)

    for cx in (16 + 62, 16 + PW - 62):
        d2.ellipse((cx - 16, 30 + sc(2620) - 16, cx + 16, 30 + sc(2620) + 16),
                   fill=(255, 255, 255, 70))
    d2.rounded_rectangle((16 + PW // 2 - 38, 30 + sc(2810),
                          16 + PW // 2 + 38, 30 + sc(2818)),
                         radius=4, fill=(255, 255, 255, 150))

    X = 16 + PW + 20
    d2.text((X, 26), "锁屏安全区校验", font=font(21), fill=(31, 107, 67, 255))
    d2.line((X, 60, X + 258, 60), fill=(201, 169, 97, 255), width=2)
    rows = [
        ("画布", f"{W} × {H} px"),
        ("像素密度", "460 ppi（Apple 官方）"),
        ("顶部禁区", f"0 – {SAFE_TOP} px"),
        ("底部禁区", f"{SAFE_BOT} – {H} px"),
        ("文字块", f"y {text_box[1]} – {text_box[3]}"),
        ("上 / 下余量", f"{text_box[1] - SAFE_TOP} / {SAFE_BOT - text_box[3]} px"),
        ("左右边距", f"{text_box[0]} px"),
        ("灵动岛", "约 290 × 112 px"),
    ]
    y = 78
    for k, v in rows:
        d2.text((X, y), k, font=font(14), fill=(110, 110, 102, 255))
        d2.text((X, y + 18), v, font=font(16), fill=(42, 42, 40, 255))
        y += 50
    d2.line((X, y - 4, X + 258, y - 4), fill=(220, 220, 212, 255), width=1)
    d2.text((X, y + 6), "红色带 = 系统 UI 禁区", font=font(13), fill=(160, 70, 70, 255))
    d2.text((X, y + 26), "绿虚线 = 实际文字范围", font=font(13), fill=(31, 107, 67, 255))
    d2.text((X, y + 50), "iOS 控件位置为示意估算，", font=font(12), fill=(124, 124, 116, 255))
    d2.text((X, y + 68), "非真机截图；以实机为准。", font=font(12), fill=(124, 124, 116, 255))

    out = d / out_name
    card.convert("RGB").save(out)
    print("card:", out.name)
    return out


def make_contact(d: Path, specs: list[str], out_name: str) -> Path:
    items = []
    for spec in specs:
        name, _, label = spec.partition(":")
        p = d / name
        if not p.exists():
            print(f"!! skip missing {name}")
            continue
        items.append((p, label or p.stem))
    if not items:
        raise ValueError("没有可用的对照图条目")
    CW, CH, GAP = 240, 521, 20
    width = len(items) * CW + (len(items) + 1) * GAP
    height = 60 + CH + 46 + 30
    sheet = Image.new("RGB", (width, height), (250, 249, 244))
    dr = ImageDraw.Draw(sheet)
    dr.text((GAP, 18), "18 Pro Max · 多版对照", font=font(22), fill=(31, 107, 67))
    dr.line((GAP, 52, width - GAP, 52), fill=(201, 169, 97), width=2)
    for i, (p, label) in enumerate(items):
        im = Image.open(p).convert("RGB").resize((CW, CH), Image.LANCZOS)
        x = GAP + i * (CW + GAP)
        sheet.paste(im, (x, 60))
        dr.text((x + 2, 60 + CH + 10), label, font=font(16), fill=(42, 42, 40))
    dr.text((GAP, height - 24), f"均为 {W} × {H} px · iPhone 18 Pro Max",
            font=font(12), fill=(124, 124, 116))
    out = d / out_name
    sheet.save(out)
    print("contact:", out.name, sheet.size)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".", help="壁纸 PNG 所在目录")
    ap.add_argument("--base", help="校验卡使用的壁纸 PNG 文件名（默认第一张）")
    ap.add_argument("--text-box", default=",".join(map(str, DEFAULT_TEXT_BOX)),
                    help="实际文字范围 x0,y0,x1,y1（含落款）")
    ap.add_argument("--card-out", default="安全区校验卡.png")
    ap.add_argument("--contact", nargs="*", default=[], metavar="FILE:LABEL",
                    help="对照图条目，可给多个")
    ap.add_argument("--contact-out", default="多版对照.png")
    ap.add_argument("--no-card", action="store_true")
    a = ap.parse_args()

    d = Path(a.dir).resolve()
    items = wallpapers(d)
    if not items:
        raise SystemExit(f"目录里没有壁纸 PNG：{d}")
    make_previews(d, items)
    if not a.no_card:
        base = d / a.base if a.base else items[0]
        tb = tuple(int(x) for x in a.text_box.split(","))
        if len(tb) != 4:
            raise SystemExit("--text-box 需为 4 个整数 x0,y0,x1,y1")
        make_card(d, base, tb, a.card_out)
    if a.contact:
        make_contact(d, a.contact, a.contact_out)


if __name__ == "__main__":
    main()
