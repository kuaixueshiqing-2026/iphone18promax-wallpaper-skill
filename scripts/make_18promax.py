#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iPhone 18 Pro Max 竖排中文壁纸：安全区适配 + 长文自动缩排 + 变体矩阵。

画布 1320×2868 与 17 Pro Max 相同（Apple 官方规格），真正要改的是三件事：
  1. 长文字号下降、留白加大（71 字 / 8 列：96px → 68px）；
  2. 文字块整体下移 200px，居中于锁屏安全区 760–2500；
  3. 顶部禁区取 760px（比旧默认 700 更保守）。灵动岛虽变窄，
     但 iOS 为其预留的 UI 区域未变，故不缩小顶部禁区。
另：skill 默认 1px 金线在 460ppi 真机上过淡，加粗到 2px。

核心函数 build() 可被其它脚本 import（make_scroll_layers / make_photo_bg 的产物
通过 --bg-pair 传入）。它调用本 skill 的 make_wallpaper.py 生成 HTML，再做正则
后处理与几何断言；不重造竖排排版模型。

用法
  # 任意文本，单张
  python make_18promax.py -l "江山风月" -l "本无常主" -a "苏轼·临皋闲题" \
      -o out/gem.html --size 110 --attrib-size 35

  # 长文自动算最大可用字号
  python make_18promax.py -l "..." -l "..." -a "《出处》" -o out/full.html --auto-size

  # 预置《临皋闲题》全文/金句 × 素版 + 多组背景
  python make_18promax.py --preset lingao --outdir out \
      --bg-pair 清明:bg-qm-full.png:bg-qm-gem.png \
      --bg-pair 千里江山:bg-ql-full.png:bg-ql-gem.png \
      --bg-pair 画意:bg-qinglv-full.png:bg-qinglv-gem.png

  --preset chengtiansi --variants 全文 --no-plain --outdir out \
      --bg-pair 清明:bg-qm-full.png --bg-pair 千里江山:bg-ql-full.png

  --bg-pair 支持 标签:背景（所有变体共用）或 标签:全文背景:金句背景；
  背景文件须与输出 HTML 同目录。--variants 可只挑一种排版。
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GENERATOR = HERE / "make_wallpaper.py"

W, H = 1320, 2868
SAFE_TOP, SAFE_BOTTOM = 760, 2500
SHIFT = 200                 # 文字块整体下移量
RULE_PX = 2                 # 金色分隔线宽度（skill 默认 1px 太淡）
MIN_SIDE_MARGIN = 160       # 避开圆角与视差缩放

# ---------------------------------------------------------------- 预置文本
FULL_LINGAO = [
    "临皋亭下八十数步便是大江",
    "其半是峨眉雪水",
    "吾饮食沐浴皆取焉",
    "何必归乡哉",
    "江山风月本无常主",
    "闲者便是主人",
    "闻范子丰新第园池与此孰胜",
    "所不如者上无两税及助役钱耳",
]
GEM_LINGAO = ["江山风月本无常主", "闲者便是主人"]

# 《记承天寺夜游》85 字（无标点）。按句读合并成 7 个长列，不硬拆词；
# 竖排传统省略标点，与《临皋闲题》版一致。17 个短句若各占一列会缩到 46px，
# 在 460ppi 上偏小且文字块宽扁失衡，故合并为长列。
FULL_CHENGTIANSI = [
    "元丰六年十月十二日夜解衣欲睡",   # 14
    "月色入户欣然起行念无与为乐者",   # 14
    "遂至承天寺寻张怀民怀民亦未寝",   # 14
    "相与步于中庭庭下如积水空明",     # 13
    "水中藻荇交横盖竹柏影也",         # 11
    "何夜无月何处无竹柏",             # 9
    "但少闲人如吾两人者耳",           # 10
]
GEM_CHENGTIANSI = ["庭下如积水空明", "但少闲人如吾两人者耳"]

PRESETS = {
    "lingao": {
        "title": "临皋闲题",
        "variants": {
            # name: (lines, attrib, size, attrib_size)
            "全文": (FULL_LINGAO, "《东坡志林·临皋闲题》", 68, 27),
            "金句": (GEM_LINGAO, "苏轼·临皋闲题", 110, 35),
        },
    },
    "chengtiansi": {
        "title": "记承天寺夜游",
        "variants": {
            "全文": (FULL_CHENGTIANSI, "《东坡志林·记承天寺夜游》", 76, 27),
            "金句": (GEM_CHENGTIANSI, "苏轼·记承天寺夜游", 110, 35),
        },
    },
}


# ---------------------------------------------------------------- 几何
def body_height(lines: list[str], size: int) -> int:
    """与 make_wallpaper.py 的公式一致：size*n + letter*(n-1)。"""
    chars = max(len(l) for l in lines)
    letter = round(size * 0.28)
    return size * chars + letter * (chars - 1)


def block_width(lines: list[str], size: int, a_size: int) -> int:
    col_gap = round(size * 1.45)
    gap = round(size * 0.94)
    a_w = round(a_size * 1.5)
    return col_gap * len(lines) + gap + a_w


def auto_size(lines: list[str], *, attrib_len: int = 11, a_ratio: float = 0.40,
              start: int = 140) -> tuple[int, int]:
    """求同时满足上下安全区与左右最小边距的最大字号。

    上界来自两个约束：
      top    = round(H/2 - body_h/2) + SHIFT >= SAFE_TOP
      bottom = top + body_h                  <= SAFE_BOTTOM
    即 body_h <= 2 * (SAFE_BOTTOM - H/2 - SHIFT)。
    宽度要求 block_w <= W - 2*MIN_SIDE_MARGIN。
    返回 (size, attrib_size)；attrib_size 按 size*a_ratio 并额外限制不超过
    正文列高允许的落款字号（避免落款列高出正文）。
    """
    max_body = 2 * (SAFE_BOTTOM - H / 2 - SHIFT)
    chars = max(len(l) for l in lines)
    best = None
    for size in range(start, 39, -1):
        a_size = round(size * a_ratio)
        bh = body_height(lines, size)
        if bh > max_body:
            continue
        if block_width(lines, size, a_size) > W - 2 * MIN_SIDE_MARGIN:
            continue
        # 落款列不能高于正文列
        na = max(1, attrib_len)
        a_letter = round(a_size * 0.34)
        if a_size * na + a_letter * (na - 1) > bh:
            continue
        best = (size, a_size)
        break
    if best is None:
        raise ValueError("文本过长：无法在 18 Pro Max 安全区内排下，请先精简或拆句")
    return best


def build(out: Path, lines: list[str], attrib: str, size: int, a_size: int,
          bg: str | None = None, *, shift: int = SHIFT,
          rule_px: int = RULE_PX, check: bool = True, verbose: bool = True) -> dict:
    """生成一张 18 Pro Max 壁纸 HTML，返回几何信息。"""
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if bg and not (out.parent / Path(bg).name).exists():
        print(f"!! WARNING: 背景文件不在输出目录：{bg}（HTML 会引用相对文件名）")

    cmd = [sys.executable, str(GENERATOR)]
    for ln in lines:
        cmd += ["-l", ln]
    cmd += ["-a", attrib, "--width", str(W), "--height", str(H),
            "--size", str(size), "--attrib-size", str(a_size),
            "--skin", "evergreen", "-o", str(out)]
    if bg:
        cmd += ["--bg", Path(bg).name]
    subprocess.run(cmd, check=True)

    html = out.read_text(encoding="utf-8")
    for cls in ("quote", "rule", "attrib"):
        pat = rf"(\.{cls}\s*\{{[^}}]*?top:\s*)(\d+)(px;)"
        html, n = re.subn(
            pat, lambda m: f"{m.group(1)}{int(m.group(2)) + shift}{m.group(3)}",
            html, count=1, flags=re.S)
        assert n == 1, f"未能调整 .{cls} 的 top"
    html, n = re.subn(r"(\.rule\s*\{[^}]*?width:\s*)1px",
                      rf"\g<1>{rule_px}px", html, count=1, flags=re.S)
    assert n == 1, "未能加粗金色分隔线"
    out.write_text(html, encoding="utf-8")

    chars = max(len(l) for l in lines)
    letter = round(size * 0.28)
    body_h = body_height(lines, size)
    a_letter = round(a_size * 0.34)
    a_h = a_size * len(attrib) + a_letter * (len(attrib) - 1)
    top = round(H * 0.50 - body_h / 2) + shift
    bottom = top + body_h
    right = round((W - block_width(lines, size, a_size)) / 2)
    geo = dict(file=out.name, chars=sum(len(l) for l in lines),
               cols=len(lines), longest=chars, size=size,
               top=top, bottom=bottom, right=right,
               body_h=body_h, a_h=a_h, bg=Path(bg).name if bg else None)

    if verbose:
        print(f"[{out.name}]  {geo['chars']} 字 / {geo['cols']} 列 / 最长 {chars} 字  "
              f"字号 {size}px")
        print(f"   文字块 y={top}..{bottom}  左右边距 {right}px  "
              f"顶部余量 {top - SAFE_TOP}px / 底部余量 {SAFE_BOTTOM - bottom}px")
    if check:
        assert top >= SAFE_TOP and bottom <= SAFE_BOTTOM, "文字块越出锁屏安全区"
        assert right >= MIN_SIDE_MARGIN, "左右边距不足以避开圆角与视差缩放"
        assert a_h <= body_h, "落款列高于正文列"
        assert bottom + a_letter <= H, "落款底部越界"
    return geo


def preset_build(preset: str, outdir: Path, pairs: list[tuple[str, str, str]],
                 *, plain: bool = True, variants: list[str] | None = None) -> list[dict]:
    """按预设生成「选定的排版变体 × 素版 + N 组背景」的变体矩阵。"""
    if preset not in PRESETS:
        raise ValueError(f"未知预设 {preset}；可用 {list(PRESETS)}")
    cfg = PRESETS[preset]
    title = cfg["title"]
    wanted = variants or list(cfg["variants"])
    unknown = [v for v in wanted if v not in cfg["variants"]]
    if unknown:
        raise ValueError(f"未知变体 {unknown}；该预设可用 {list(cfg['variants'])}")
    outdir.mkdir(parents=True, exist_ok=True)
    geos = []
    for variant in wanted:
        lines, attrib, size, a_size = cfg["variants"][variant]
        if plain:
            geos.append(build(outdir / f"{title}_壁纸_18ProMax_{variant}.html",
                              lines, attrib, size, a_size))
        for tag, bg_full, bg_gem in pairs:
            bg = bg_full if variant == "全文" else bg_gem
            geos.append(build(outdir / f"{title}_壁纸_18ProMax_{variant}_{tag}.html",
                              lines, attrib, size, a_size, bg=bg))
    print(f"\nOK  {preset}: 共 {len(geos)} 个 18 Pro Max HTML")
    return geos


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-l", "--line", action="append", dest="lines",
                    help="一句一列（可重复）")
    ap.add_argument("-a", "--attrib", default="", help="落款")
    ap.add_argument("-o", "--out", help="输出 .html（单张模式）")
    ap.add_argument("--bg", help="背景图文件名，须与输出 HTML 同目录")
    ap.add_argument("--size", type=int, help="正文字号 px")
    ap.add_argument("--attrib-size", type=int, dest="a_size", help="落款字号 px")
    ap.add_argument("--auto-size", action="store_true",
                    help="长文自动求安全区内最大字号（覆盖 --size/--attrib-size）")
    ap.add_argument("--preset", help="预设文本，如 lingao（与单张模式互斥）")
    ap.add_argument("--outdir", default=".", help="预设模式的输出目录")
    ap.add_argument("--bg-pair", action="append", default=[],
                    metavar="TAG:BG 或 TAG:FULL:GEM",
                    help="预设模式的背景组，可重复；两段格式表示所有变体共用一张背景")
    ap.add_argument("--variants", help="只生成指定排版变体，逗号分隔（默认全部）")
    ap.add_argument("--no-plain", action="store_true", help="预设模式跳过素版")
    ap.add_argument("--no-check", action="store_true", help="跳过几何断言（调试用）")
    a = ap.parse_args()

    if a.preset:
        pairs = []
        for spec in a.bg_pair:
            parts = spec.split(":")
            if len(parts) == 2:
                parts = [parts[0], parts[1], parts[1]]
            if len(parts) != 3:
                ap.error(f"--bg-pair 需为 标签:背景 或 标签:全文背景:金句背景，收到 {spec!r}")
            pairs.append(tuple(parts))
        want = [v.strip() for v in a.variants.split(",")] if a.variants else None
        preset_build(a.preset, Path(a.outdir).resolve(), pairs,
                     plain=not a.no_plain, variants=want)
        return

    if not a.lines or not a.out:
        ap.error("单张模式需要 -l 至少一次，以及 -o")
    size, a_size = a.size, a.a_size
    if a.auto_size or size is None:
        size, a_size = auto_size(a.lines, attrib_len=len(a.attrib) or 11)
        if a.auto_size and a.a_size:
            a_size = a.a_size
        print(f"auto-size -> 正文 {size}px / 落款 {a_size}px")
    a_size = a_size or round(size * 0.32)
    build(Path(a.out), a.lines, a.attrib, size, a_size,
          bg=a.bg, check=not a.no_check)


if __name__ == "__main__":
    main()
