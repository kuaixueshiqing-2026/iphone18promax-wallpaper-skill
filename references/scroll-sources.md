# 公版古画资源（Wikimedia Commons，已验证）

两张长卷底已固化为 `make_scroll_layers.py` 的预设：`qingming`、`qianli`。
用户说「清明上河园」「清明上河图」「千里江山图」做背景时都走这里。

## 名称辨析（别搞错）

- **清明上河图**：北宋张择端绢本设色长卷，故宫博物院藏。本 skill 用的是**宋本**。
- **清院本清明上河图**：清代宫廷画院重绘本，构图、色彩、人物完全不同，
  Commons 上文件更大更艳，**不要用**。
- **清明上河园**：河南开封的宋代文化**主题公园**，是实景景区不是古画。
  用户口误说「用清明上河园作背景」时，按《清明上河图》宋本理解即可；
  Commons 的 `Millennium City Park` 分类是景区照片，不采用。

---

## 已验证可用

### 1. 清明上河图 · 张择端 · 北宋 · 故宫博物院
- **Commons 标题**：`File:Alongtheriver QingMing.jpg`
- 预设键：`qingming`，tag `qm`
- 全卷 **38414 × 1800**，JPEG，约 **19.3 MB**，Public domain
- 缓存文件名：`~/.cache/iphone-wallpaper/Alongtheriver_QingMing.jpg`
- **手挑取景 pos 0.62**（曾做 8 格候选联系表 `_清明上河图_取景候选.png`，
  0.62 处屋舍与虹桥附近层次最丰富、留白适中）
- 调色：宋本是**浅褐绢本**，不能套千里江山的青绿分级。用
  `grade [0.98, 0.96, 0.90]` 轻压蓝、`sat 0.72–0.76`；
  全文版 `key 0.56 / band_dim 0.46`，金句版 `key 0.62 / band_dim 0.38`。
- 实测文字带亮度：全文 **0.162**、金句 **0.193**（标准 < 0.28）

### 2. 千里江山图 · 王希孟 · 1113 · 故宫博物院
- **Commons 标题**：
  `File:Wang Ximeng. A Thousand Li of Rivers and Mountains. (Complete, 51,3x1191,5 cm). 1113. Palace museum, Beijing.jpg`
- 预设键：`qianli`，tag `ql`
- 全卷 **39974 × 1600**，JPEG，约 14 MB，Public domain
- 缓存文件名：`~/.cache/iphone-wallpaper/Wang_Ximeng*.jpg`
- **手挑取景 pos 0.762**（群峰密集区；自动打分常落 75.3%，接近）
- 长宽比 24.98 : 1，切竖幅需裁 2.173 : 1 的窄条并 Lanczos 升采样约 1.79×
- 调色：石绿石青极艳，`sat 0.78`、`grade [0.86, 1.02, 0.92]` 压红提绿；
  全文 `key 0.60 / band_dim 0.40`，金句 `key 0.62 / band_dim 0.34`
- 实测文字带亮度：全文 **0.179**、金句 **0.195**

**不要用**千里江山图的 PNG 版本（`王希孟千里江山图卷.png`，153767×6110）——
`iiurlwidth` 请求 40000px 时 API 只返回 3840×153 的缩略图，做壁纸必糊。

**取景**：全卷画心约 4%–97%（首尾是装裱与题跋）。
- 群峰密集区 75–79%
- 石绿（malachite）峰值在 52%、82–85%
- 卷首 0–3% 是题跋区，亮度 0.735–0.840，细节分虚高，**不是画心**

---

## 下载与缓存（坑都在这）

`upload.wikimedia.org` 上 15–20 MB 原始文件，Python `urllib` 常报
`ssl.SSLEOFError: EOF occurred in violation of protocol` 或 handshake timeout。
Commons API 本身也可能超时。**统一走 `fetch_scroll_source.py`**：

```bash
PY=/Users/xuguang/.workbuddy/binaries/python/envs/default/bin/python
S=~/.workbuddy/skills/iphone18promax-wallpaper-skill/scripts
$PY $S/fetch_scroll_source.py --preset all
```

要点：
- `curl -L --retry 2 --max-time 900` 比 urllib 稳。
- curl **可能报 `(28) Connection timed out` 但 19320386 字节已完整下载**——
  不能只看 returncode，必须验文件大小 + `PIL.Image.verify()`。
- 先写 `.part`，验过才原子替换，避免半截文件污染缓存。
- `make_scroll_layers.py` **不联网**，直接读缓存 + import `make_scroll_bg.py`
  的 `trim_mount` / `build`，所以离线可重复出图。

## 加新画：三步

1. Commons 搜画名，优先挑 **JPEG 且高度 ≥ 目标壁纸高度一半** 的文件。
2. 加进 `make_scroll_bg.py` 的 `PRESETS` / `PRESET_POS`，以及
   `make_scroll_layers.py` 的 `SCROLLS`（含 full/gem 两套调色参数）。
3. 跑 `pick_scroll_pos.py --source 新画` 出候选联系表，人工挑 `--pos`，
   再跑 `--dump-profile` 复核。自动打分常挑到题跋或留白。

脚本会校验 `LicenseShortName` 含 "public domain"，否则打 WARNING。
**商用前仍应自行确认权利状态**——脚本只做提示，不做法律判断。

## 调色基线

| 步 | 千里江山图 | 清明上河图 | 说明 |
|---|---|---|---|
| 饱和度 | ×0.78 | ×0.72 / 0.76 | 石绿原色极艳；绢本只需轻降 |
| 色调分级 | RGB ×[0.86, 1.02, 0.92] | ×[0.98, 0.96, 0.90] | 前者压红提绿，后者压蓝保暖褐 |
| 压暗 key | 0.60 / 0.62 | 0.56 / 0.62 | 全文版压得更重 |
| scrim 文字带 | 0.40 / 0.34 | 0.46 / 0.38 | 高斯窗，中心 y=0.5，σ=0.17 |
| scrim 上下缘 | 0.48 / 0.46 | 0.50 / 0.46 | 距中心 >0.34 后二次曲线衰减 |

判据：脚本打印的 `text-band` 亮度 **< 0.28** 时，骨白 `#ece7d9` 文字对比度 > 7:1。
若换底（浅色绢本、水墨、用户照片），需重新调 `key` 与 `band_dim` 并重看该数值。

## 长卷切竖幅的几何

```
crop_w = content_h × 1320 / 2868
cx     = (img.width - crop_w) × pos
crop   = img.crop((cx, 0, cx+crop_w, content_h)) → resize(1320, 2868)
```

`trim_mount()` 先裁掉上下平白装裱带，否则 `content_h` 被装裱抬高、
裁出的窄条里会混进纸边。`pick_position()` 只在 6%–94% 区间打分，避首尾题跋。
