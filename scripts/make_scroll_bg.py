#!/usr/bin/env python3
"""Turn a public-domain scroll painting into a graded wallpaper background layer.

Pipeline
  1. fetch   Wikimedia Commons file (verify Public Domain, prefer the JPEG full
             scan — the thumbnail API silently caps huge PNGs at 3840px wide)
  2. trim    detect and cut the blank top/bottom mount bands
  3. frame   score sliding windows along the scroll, pick (or accept) a crop
             position, then cut a vertical slice at the device aspect ratio
  4. grade   Lanczos upscale -> unsharp -> desaturate -> colour grade -> key down
  5. scrim   darken the centre text band and the top/bottom system-UI zones

Usage
  python make_scroll_bg.py qianli --device 17promax
  python make_scroll_bg.py "File:Some Scroll.jpg" --device 15promax --pos 0.762
  python make_scroll_bg.py qianli --device 17promax --dump-profile
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageFilter
except ImportError:
    sys.exit("Need Pillow + numpy. Use:\n"
             "  /Users/xuguang/.workbuddy/binaries/python/envs/default/bin/python "
             + __file__)

# ---------------------------------------------------------------- presets
# Verified public-domain scrolls. See references/scroll-sources.md.
PRESETS = {
    "qianli": "File:Wang Ximeng. A Thousand Li of Rivers and Mountains. "
              "(Complete, 51,3x1191,5 cm). 1113. Palace museum, Beijing.jpg",
    # 张择端宋本全卷。不要用清院本（清代宫廷重绘，色彩与构图都不同），
    # 也不要把「清明上河园」（开封主题公园）当成画名。详见 scroll-sources.md
    "qingming": "File:Alongtheriver QingMing.jpg",
}
# Hand-picked crop positions (0-1 along the scroll) validated by eye.
# Auto-scoring is a good first guess; these reproduce the shipped wallpapers.
PRESET_POS = {"qianli": 0.762, "qingming": 0.62}

DEVICES = {           # slug: (w, h, base font px)
    "18promax": (1320, 2868, 96),
    "17promax": (1320, 2868, 96),
    "15promax": (1290, 2796, 94),
    "17pro":    (1206, 2622, 88),
    "16promax": (1320, 2868, 96),
}

API = "https://commons.wikimedia.org/w/api.php"
UA = "iphone-wallpaper-skill/1.0 (local wallpaper generation)"
CACHE = Path.home() / ".cache" / "iphone-wallpaper"


# ---------------------------------------------------------------- fetch
def strip_html(s: str) -> str:
    import re
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()[:60]


def commons_info(title: str) -> dict:
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "prop": "imageinfo",
        "iiprop": "url|size|extmetadata", "titles": title,
    })
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    pages = data["query"]["pages"]
    page = next(iter(pages.values()))
    if "imageinfo" not in page:
        sys.exit(f"Commons page not found: {title}")
    ii = page["imageinfo"][0]
    meta = ii.get("extmetadata", {})
    return {
        "url": ii["url"],
        "width": ii["width"],
        "height": ii["height"],
        "license": meta.get("LicenseShortName", {}).get("value", "?"),
        "artist": strip_html(meta.get("Artist", {}).get("value", "?")),
        "date": strip_html(meta.get("DateTimeOriginal", {}).get("value", "?")),
    }


def fetch(url: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    # strip any ?utm_... query before taking the filename, or the cache key
    # gains a query string and every run re-downloads
    name = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1])
    dest = CACHE / name
    if dest.exists() and dest.stat().st_size > 0:
        print(f"cache  {dest}  ({dest.stat().st_size/1e6:.1f} MB)")
        return dest
    print(f"fetch  {url}")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=600) as r:
        dest.write_bytes(r.read())
    print(f"saved  {dest}  ({dest.stat().st_size/1e6:.1f} MB)")
    return dest


# ---------------------------------------------------------------- analyse
def trim_mount(img: Image.Image):
    """Cut flat top/bottom mount bands. Returns (top, bottom) pixel rows."""
    small = np.asarray(img.convert("L").resize((1000, 160)),
                       dtype=np.float32) / 255.0
    var = np.abs(np.diff(small, axis=0)).mean(axis=1)       # per ROW — axis 1, not 0
    flat = set(np.where(var < 0.004)[0].tolist())
    n = len(var)
    top = 0
    while top < n and top in flat:
        top += 1
    bot = n
    while bot > top and (bot - 1) in flat:
        bot -= 1
    scale = img.height / 160.0
    return int(top * scale), min(int(bot * scale), img.height)


def profile(img: Image.Image, content_top: int, content_bot: int) -> np.ndarray:
    """Per-column luminance / green excess / detail density, 1000 samples."""
    band = img.crop((0, content_top, img.width, content_bot))
    arr = np.asarray(band.convert("RGB").resize((1000, 200)),
                     dtype=np.float32) / 255.0
    lum = arr.mean(axis=2)
    col_lum = lum.mean(axis=0)
    col_green = (arr[:, :, 1] - (arr[:, :, 0] + arr[:, :, 2]) / 2).mean(axis=0)
    col_detail = np.abs(np.diff(lum, axis=0)).mean(axis=0)
    col_range = lum.max(axis=0) - lum.min(axis=0)
    return np.stack([col_lum, col_green, col_detail, col_range])


def pick_position(prof: np.ndarray, win: float) -> float:
    """Sliding-window score -> centre of the best full-height crop window."""
    n = prof.shape[1]
    w = max(int(win * n), 1)
    detail, green, rng = prof[2], prof[1], prof[3]
    csum = lambda a: np.concatenate([[0.0], np.cumsum(a)])
    cd, cg, cr = csum(detail), csum(green), csum(rng)
    ends = np.arange(w, n + 1)
    sd = (cd[ends] - cd[ends - w]) / w
    sg = (cg[ends] - cg[ends - w]) / w
    sr = (cr[ends] - cr[ends - w]) / w
    score = sd / (detail.mean() + 1e-6) + 1.4 * np.clip(sg * 8, -1, 2) \
        + 1.2 * (sr / (rng.mean() + 1e-6))
    # keep 6% clear at each end: those are colophons / seams, not painting
    lo, hi = int(0.06 * (n - w)), int(0.94 * (n - w))
    score[:lo] = score[hi:] = -1e9
    best = int(np.argmax(score)) + w / 2
    return min(max(best / n, 0.0), 1.0)


# ---------------------------------------------------------------- grade
def build(img: Image.Image, w: int, h: int, pos: float, *,
          sat: float, grade, key, lift, band_dim, edge_dim):
    content_h = img.height
    crop_w = content_h * w / h
    cx = int((img.width - crop_w) * pos)
    crop = img.crop((cx, 0, cx + int(crop_w), content_h))
    print(f"crop   {crop.width}x{crop.height} at x={cx} ({pos:.1%})")

    out = crop.resize((w, h), Image.LANCZOS)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.4, percent=52, threshold=3))

    arr = np.asarray(out.convert("RGB"), dtype=np.float32) / 255.0
    grey = arr.mean(axis=2, keepdims=True)
    arr = grey + (arr - grey) * sat
    arr = arr * np.array(grade, dtype=np.float32)
    arr = np.clip(arr * key + lift, 0, 1)

    # scrim: 1 = untouched, 0 = fully replaced by near-black
    y = np.linspace(0, 1, h, dtype=np.float32)
    band = np.exp(-((y - 0.5) / 0.17) ** 2)
    edges = np.clip((np.abs(y - 0.5) - 0.34) / 0.16, 0, 1) ** 2
    scrim = np.clip(1.0 - (band_dim * band + edge_dim * edges), 0, 1)[:, None, None]
    floor = np.array([0.031, 0.043, 0.037], dtype=np.float32)
    arr = arr * scrim + floor * (1.0 - scrim)

    result = Image.fromarray((arr * 255).astype(np.uint8))
    lum = float(np.asarray(result.convert("L"), dtype=np.float32).mean() / 255)
    band_lum = float(np.asarray(
        result.crop((0, int(h * 0.36), w, int(h * 0.64))).convert("L"),
        dtype=np.float32).mean() / 255)
    return result, lum, band_lum


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="preset key (qianli) or Commons 'File:...' title")
    ap.add_argument("--device", default="18promax", choices=sorted(DEVICES))
    ap.add_argument("--width", type=int, help="override device width")
    ap.add_argument("--height", type=int, help="override device height")
    ap.add_argument("--pos", type=float, help="crop position 0-1 (default: auto)")
    ap.add_argument("--sat", type=float, default=0.78)
    ap.add_argument("--grade", default="0.86,1.02,0.92")
    ap.add_argument("--key", type=float, default=0.60)
    ap.add_argument("--lift", type=float, default=0.012)
    ap.add_argument("--band-dim", type=float, default=0.34)
    ap.add_argument("--edge-dim", type=float, default=0.46)
    ap.add_argument("--outdir", default=".")
    ap.add_argument("--tag", default=None, help="output filename tag (default: source key)")
    ap.add_argument("--dump-profile", action="store_true")
    a = ap.parse_args()

    dw, dh, _ = DEVICES[a.device]
    w, h = a.width or dw, a.height or dh
    title = PRESETS.get(a.source, a.source)

    info = commons_info(title)
    print(f"source {info['width']}x{info['height']}  license={info['license']}")
    print(f"       artist={info['artist']}  date={info['date'][:20]}")
    if "public domain" not in info["license"].lower():
        print(f"!! WARNING: license is '{info['license']}' — confirm reuse rights.")
    if info["height"] < h * 0.5:
        print(f"!! WARNING: source height {info['height']} "
              f"is far below target {h}; expect soft upscaling.")

    path = fetch(info["url"])
    img = Image.open(path).convert("RGB")

    top, bot = trim_mount(img)
    print(f"mount  content rows {top}..{bot} of {img.height}")
    img = img.crop((0, top, img.width, bot))

    prof = profile(img, 0, img.height)
    if a.dump_profile:
        for i in range(0, 1000, 25):
            print(f"  x={i/10:5.1f}%  lum={prof[0][i]:.3f}  green={prof[1][i]:+.3f} "
                  f"  detail={prof[2][i]:.4f}  range={prof[3][i]:.3f}")
    pos = a.pos
    if pos is None:
        pos = PRESET_POS.get(a.source)
        if pos is not None:
            print("pos    preset for this scroll")
    if pos is None:
        pos = pick_position(prof, img.height * w / h / img.width)
        print("pos    auto-scored")
    print(f"pos    {pos:.4f}")

    grade = [float(x) for x in a.grade.split(",")]
    result, lum, band_lum = build(img, w, h, pos, sat=a.sat, grade=grade,
                                  key=a.key, lift=a.lift,
                                  band_dim=a.band_dim, edge_dim=a.edge_dim)

    tag = a.tag or (a.source if a.source in PRESETS else "scroll")
    out = Path(a.outdir) / f"bg-{tag}-{w}x{h}.png"
    result.save(out, optimize=True)
    print(f"write  {out}  ({out.stat().st_size/1e6:.2f} MB)")
    print(f"lum    mean={lum:.3f}  text-band={band_lum:.3f}  "
          f"(band < 0.28 keeps bone-white text above ~7:1)")


if __name__ == "__main__":
    main()
