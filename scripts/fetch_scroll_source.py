#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""下载公版长卷全卷到 ~/.cache/iphone-wallpaper/，供 make_scroll_layers.py 复用。

Wikimedia 的坑（都踩过）：
  * `upload.wikimedia.org` 上 15–20 MB 的原始文件，urllib 常报
    SSL EOF / handshake timeout；curl 更稳。
  * curl 可能报 "(28) Connection timed out" 但**字节已完整下载**——
    所以不能只看 returncode，要验文件大小 + PIL 能打开。
  * Commons 缩略图 API 对超大 PNG 会静默降到 3840px 宽，必须用原始 JPEG 全卷。

用法
  python fetch_scroll_source.py --preset qingming
  python fetch_scroll_source.py --preset all
  python fetch_scroll_source.py --preset qianli --force
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
CACHE = Path.home() / ".cache" / "iphone-wallpaper"
API = "https://commons.wikimedia.org/w/api.php"
UA = "iphone-wallpaper-skill/1.0 (local wallpaper generation)"
MIN_BYTES = 1_000_000

# 首选标题 + 备选（大文件失败时退到分段/局部，画质会降，仅在应急时用）
PRESETS = {
    "qingming": [
        ("File:Alongtheriver QingMing.jpg", "宋本全卷 38414×1800 · PD"),
        ("File:Along the River During the Qingming Festival Section 2.jpg",
         "宋本第 2 段 7683×1800 · CC0（降级备选）"),
    ],
    "qianli": [
        ("File:Wang Ximeng. A Thousand Li of Rivers and Mountains. "
         "(Complete, 51,3x1191,5 cm). 1113. Palace museum, Beijing.jpg",
         "千里江山图全卷 39974×1600 · PD"),
    ],
}
# 已验证的缓存文件名；命中且 --force 未开时直接跳过 Commons 元数据请求，
# 这样离线也能确认缓存状态（API 握手经常超时）。
CACHE_PATTERNS = {
    "qingming": "Alongtheriver_QingMing.jpg",
    "qianli": "Wang_Ximeng*.jpg",
}


def info(title: str) -> dict:
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "prop": "imageinfo",
        "iiprop": "url|size|extmetadata", "titles": title,
    })
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=45) as r:
        data = json.load(r)
    page = next(iter(data["query"]["pages"].values()))
    if "imageinfo" not in page:
        raise RuntimeError(f"Commons 页面不存在：{title}")
    ii = page["imageinfo"][0]
    return {
        "url": ii["url"],
        "name": urllib.parse.unquote(
            urllib.parse.urlsplit(ii["url"]).path.rsplit("/", 1)[-1]),
        "w": ii["width"], "h": ii["height"],
        "license": ii.get("extmetadata", {})
                     .get("LicenseShortName", {}).get("value", "?"),
    }


def valid(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < MIN_BYTES:
        return False
    try:
        with Image.open(path) as im:
            im.verify()
        return True
    except Exception:
        return False


def download(url: str, dest: Path) -> None:
    # 先写 .part，成功后才原子替换，避免半截文件污染缓存
    part = dest.with_suffix(dest.suffix + ".part")
    cmd = ["curl", "-sS", "-L", "--retry", "2", "--max-time", "900",
           "-A", UA, "-o", str(part), url]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not valid(part):
        raise RuntimeError(
            f"下载不完整（curl rc={proc.returncode} {proc.stderr.strip()[:120]}）"
            f" size={part.stat().st_size if part.exists() else 0}")
    part.replace(dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", default="all", choices=[*PRESETS, "all"])
    ap.add_argument("--force", action="store_true", help="忽略已有缓存重新下载")
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    keys = list(PRESETS) if a.preset == "all" else [a.preset]

    for key in keys:
        print(f"\n=== {key} ===")
        if not a.force:
            hits = [p for p in sorted(CACHE.glob(CACHE_PATTERNS[key])) if valid(p)]
            if hits:
                print(f"  cached  {hits[0]}  {hits[0].stat().st_size/1e6:.1f} MB  (离线跳过元数据)")
                continue
        for title, note in PRESETS[key]:
            try:
                m = info(title)
            except Exception as e:
                print(f"!! metadata 失败: {type(e).__name__}: {str(e)[:100]}")
                continue
            dest = CACHE / m["name"]
            print(f"[{note}]  {m['w']}x{m['h']}  {m['license']}")
            if "public domain" not in m["license"].lower() and "cc0" not in m["license"].lower():
                print(f"!! WARNING: 许可为 {m['license']}，商用前自行确认权利状态")
            if valid(dest) and not a.force:
                print(f"  cached  {dest}  {dest.stat().st_size/1e6:.1f} MB")
                break
            try:
                download(m["url"], dest)
                print(f"  saved   {dest}  {dest.stat().st_size/1e6:.1f} MB")
                break
            except Exception as e:
                print(f"!! 下载失败 {e}")
        else:
            print(f"!! {key} 所有候选都失败；可手动放入 {CACHE}/")
    print("\ncache:", sorted(p.name for p in CACHE.glob("*.jpg")))


if __name__ == "__main__":
    main()
