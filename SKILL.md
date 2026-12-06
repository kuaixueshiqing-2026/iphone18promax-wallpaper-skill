---
name: iphone18promax-wallpaper-skill
agent_created: true
description: |
  制作 iPhone 竖排中文壁纸，当前默认机型 **iPhone 18 Pro Max（1320×2868 / 460ppi）**。
  当用户要求把一段中文——国学语录、古文小品、诗词、偈语、座右铭、
  《东坡志林》/《传习录》句子——做成手机壁纸时触发。
  触发词：手机壁纸、锁屏壁纸、主屏壁纸、iPhone 18 Pro Max / 18promax 壁纸、
  换机型尺寸、壁纸改安全区、长文字号适配、灵动岛与圆角避让、
  「用清明上河图/清明上河园作背景」「用千里江山图作背景」「把这张图片做成背景」、
  壁纸换底、多版对照、安全区校验卡。
  能力：素版墨绿黑金渐变；公版古画长卷底（张择端《清明上河图》宋本、王希孟
  《千里江山图》）；用户上传照片的虚化压暗画意底；全文版/金句版两种排版；
  18 PM 锁屏安全区自动校验（顶部 0–760、底部 2500–2868、左右 ≥160px）。
  旧机型 `17promax` / `16promax` / `15promax` / `17pro` 仍可用。
  不适用：横屏壁纸、动态壁纸、含人物摄影主体的商业设计、非中文排版。
---

# iPhone 壁纸（竖排中文 · 18 Pro Max）

把一段中文做成手机壁纸。核心不是「加个字到图上」，而是三件事：**版式几何算对**、
**底图压得住字**、**避开 iOS 锁屏 UI**。

---

## 0. 开工前先确认

| 项 | 默认 | 说明 |
|---|---|---|
| 机型 | `18promax` 1320×2868 | 18 PM 与 17 PM 分辨率相同，改的是安全区 |
| 底 | 素版渐变 | 古画底 / 照片底要先做背景层（§2、§3） |
| 排版 | 全文版 + 金句版 | 长文拆列，金句取核心两句 |
| 落款 | 必填 | 出处，书名号也算一个字 |

**两条路线**：

- **推荐 · §1–§4 的 18 PM 全链路**：`make_18promax.py` → 背景层 → 渲染 → 校验卡。
  自动做安全区适配、长文缩排、2px 金线、变体矩阵。
- **旧机型 / 单张快速版**：直接用 `make_wallpaper.py`（§5），保留兼容。

环境变量（下面命令统一用）：

```bash
PY=/Users/xuguang/.workbuddy/binaries/python/envs/default/bin/python   # 有 numpy + PIL
NODE=~/.workbuddy/binaries/node/workspace/node_modules                  # 有 puppeteer
S=~/.workbuddy/skills/iphone18promax-wallpaper-skill/scripts
OUT=./wallpaper-out
mkdir -p "$OUT"
```

---

## 1. 素版（最快，18 Pro Max）

```bash
# 任意文本，长文自动算最大可用字号
$PY $S/make_18promax.py \
  -l "江山风月本无常主" -l "闲者便是主人" \
  -a "苏轼·临皋闲题" -o "$OUT/gem.html" --auto-size

# 或：预置文本，一次出「全文 + 金句」两版素版
$PY $S/make_18promax.py --preset lingao --outdir "$OUT"        # 71 字 / 8 列 / 68px
$PY $S/make_18promax.py --preset chengtiansi --outdir "$OUT"   # 85 字 / 7 列 / 76px
```

85 字若按 14 个短句各占一列，字号会被宽度压到 46px、文字块又宽又扁；
预设把《记承天寺夜游》按句读**合并成 7 个长列**（14/14/14/13/11/9/10 字），
76px、左右 220px、上下 206/197px。这是刻意取舍，不是错误。

`--auto-size` 同时解「上下安全区」与「左右最小边距 160px」两个约束；
71 字 8 列算出 76px，但**交付版取 68px 多留白**——自动值是上界，不是审美默认值。

## 2. 公版古画长卷底（清明上河图 / 千里江山图）

用户说「清明上河园」时按《清明上河图》**宋本**理解（详见
`references/scroll-sources.md`：清院本、开封主题公园都不要）。

```bash
# 2a. 一次性：下载全卷到 ~/.cache/iphone-wallpaper/（已缓存则离线秒过）
$PY $S/fetch_scroll_source.py --preset all

# 2b. 可选：换取景位置前先看候选联系表
$PY $S/pick_scroll_pos.py --source qingming --outdir "$OUT"
#    已手挑验证：清明 pos 0.62、千里江山 pos 0.762

# 2c. 生成 4 张背景层（两幅画 × 全文/金句两种压暗强度）
$PY $S/make_scroll_layers.py --preset all --outdir "$OUT"
#    -> bg-qm-full.png / bg-qm-gem.png / bg-ql-full.png / bg-ql-gem.png
#    实测文字带亮度 0.162 / 0.193 / 0.179 / 0.195（标准 < 0.28）
```

## 3. 用户照片 / 画作底（画意版）

```bash
$PY $S/make_photo_bg.py --src /path/to/IMG_2210.JPG --outdir "$OUT"
# -> bg-qinglv-full.png / bg-qinglv-gem.png
# cover 裁切 → 降饱和青绿分级 → 分层虚化 → 文字带墨绿雾 → 系统 UI 暗角
# 实测文字带亮度 0.184 / 0.252，均通过
```

压太亮就调大 `--full-amp` / `--gem-amp`（默认 0.64 / 0.46）。

## 4. 变体矩阵 → 渲染 → 校验

```bash
# 4a. 全文/金句 × 素版 + 三组背景 = 8 个 HTML
$PY $S/make_18promax.py --preset lingao --outdir "$OUT" \
  --bg-pair 清明:bg-qm-full.png:bg-qm-gem.png \
  --bg-pair 千里江山:bg-ql-full.png:bg-ql-gem.png \
  --bg-pair 画意:bg-qinglv-full.png:bg-qinglv-gem.png

# 4b. 渲染 1320×2868 PNG + 安全区几何校验（FAIL 会 exit 2）
cd "$OUT" && NODE_PATH=$NODE node $S/render_18promax.js

# 4c. 600px 预览 + 锁屏安全区校验卡 + 多版对照图
$PY $S/preview_safearea.py --dir "$OUT" \
  --base 临皋闲题_壁纸_18ProMax_全文_清明.png \
  --contact "临皋闲题_壁纸_18ProMax_全文_清明.png:清明上河图·全文" \
           "临皋闲题_壁纸_18ProMax_金句_清明.png:清明上河图·金句" \
           "临皋闲题_壁纸_18ProMax_全文_千里江山.png:千里江山图·全文" \
           "临皋闲题_壁纸_18ProMax_金句_千里江山.png:千里江山图·金句"
```

`--bg-pair` 格式 `标签:全文版背景:金句版背景`；只要一种排版时可用两段式
`标签:背景`（所有变体共用）。背景文件须与 HTML 同目录。
`--no-plain` 跳过素版；`--variants 全文` 只生成全文版；
单张模式用 `-l/-a/-o/--bg`。

只出两幅长卷全文版的实例：

```bash
$PY $S/make_18promax.py --preset chengtiansi --variants 全文 --no-plain \
  --outdir "$OUT" \
  --bg-pair 清明:bg-qm-full.png --bg-pair 千里江山:bg-ql-full.png
```

**渲染后用图片工具看一眼对照图**，逐项确认：

- [ ] 每句独立成一整列，没有在右边界折行
- [ ] 列序从右到左：第一句在最右，落款在最左
- [ ] 文字块 y 落在 760–2500，左右边距 ≥160px（脚本已 PASS）
- [ ] 落款金色，与正文间有一道 2px 细线
- [ ] 骨白字在画底上清晰（text-band 亮度 **< 0.28**）
- [ ] 顶部 0–760 与底部 2500+ 无文字

---

## 5. 旧机型 / 单张快速版（保留兼容）

```bash
# 素版
$PY $S/make_wallpaper.py \
  -l "身之主宰便是心" -l "心之所发便是意" \
  -l "意之本体便是知" -l "意之所在便是物" \
  -a "《传习录 · 徐爱录》" -d 17promax --skin evergreen -o "$OUT/legacy.html"

# 单张古画底（联网 Commons 元数据；大文件不稳时优先用 §2 的缓存链路）
$PY $S/make_scroll_bg.py qianli --device 17promax --outdir "$OUT"

# 渲染（Chrome headless 截图，输出同名 .png + 600px 预览）
$S/render.sh "$OUT/legacy.html"
```

`make_scroll_bg.py` 的 `PRESETS` 现含 `qianli` 与 `qingming`；
`--pos` 手挑、`--dump-profile` 看全卷剖面。配色 `--skin evergreen|crimson|blue|ink`。

---

## 失败模式（全部踩过，别再踩）

**1. 字数必须推导，不能假设。** 曾把「身之主宰便是心」当 6 字算 `body_h`，
实际 7 字，文字块高出 123px，中心下沉、底部撞安全区。
脚本从文本 `len()` 读取；**不要手改这个公式**。

**2. `.quote p` 必须是 `display: block`。** 在 `writing-mode: vertical-rl` 下
容器块轴是水平的（右→左）：block 子元素 = 每句一列；`inline` 会把四句
**流成一根长列**，在右边界折行。同时保留 `white-space: nowrap` 作第二道保险。

**3. `letter-spacing` 会在每个字后加空隙，含最后一个。** 视觉高度是
`size*n + letter*(n-1)`，容器高度要留 `letter` 余量，否则末字被裁。

**4. Wikimedia 缩略图 API 会静默降分辨率。** 153767×6110 的 PNG 要 40000px，
API 只给 3840px 宽（高 153px），做壁纸必糊。**用 JPEG 全卷**。

**5. 自动取景会挑到题跋。** 卷首 0–3%、卷尾 98–99% 是装裱纸/题跋，
亮度 0.6–0.84、细节分高但不是画心。先 `trim_mount` 裁装裱，再在 6%–94% 打分；
长卷一律先看 `pick_scroll_pos.py` 的候选联系表再定 `--pos`。

**6. scrim 遮罩要三维广播。** numpy 里 `scrim[:, None]` 形状 `(h,1)`，
对 `(h,w,3)` 乘不进去，必须 `scrim[:, None, None]`。

**7. 大文件下载别信 curl 的 returncode。** `Alongtheriver_QingMing.jpg`
19.3 MB，curl 报 `(28) Connection timed out` 但字节已完整。必须验
文件大小 + `PIL.Image.verify()`；先写 `.part` 再原子替换。
`make_scroll_layers.py` 完全离线读缓存，不碰 `commons_info`。

**8. 1px 金线在 460ppi 真机上几乎看不见。** `make_18promax.py` 统一改 2px。

**9. 灵动岛变窄 ≠ 顶部禁区可变小。** 18 PM 灵动岛约 290×112px，但 iOS
为时钟/日期/通知预留的 UI 区域未变，所以顶部禁区从 700 **上调到 760**。

**10. `numpy` 只在指定 Python 里。** 系统 `python3` 有 PIL 但无 numpy；
所有图像数组脚本用 `~/.workbuddy/binaries/python/envs/default/bin/python`。
`np.arange(H, dtype=np.float32)` 必须写 `dtype=`，不能当第二位置参数。

**11. Puppeteer 的 `NODE_PATH` 是 `~/.workbuddy/binaries/node/workspace/node_modules`**，
不是 `~/.cache/puppeteer/...`；后者只有 Chromium 二进制。

---

## 参数速查

### make_18promax.py

| 参数 | 默认 | 用途 |
|---|---|---|
| `-l/--line` | 单张模式必填 | 一句一列，重复传 |
| `-a/--attrib` | 空 | 落款 |
| `-o/--out` | 单张模式必填 | 输出 `.html` |
| `--bg` | 无 | 背景图文件名（须与 HTML 同目录） |
| `--size` / `--attrib-size` | 按预设 | 正文 / 落款字号 px |
| `--auto-size` | 关 | 求安全区内最大字号 |
| `--preset` | 无 | 预设文本：`lingao`、`chengtiansi` |
| `--outdir` | `.` | 预设模式输出目录 |
| `--variants` | 全部 | 只生成指定排版，逗号分隔，如 `全文` |
| `--bg-pair` | 无 | `标签:背景` 或 `标签:全文背景:金句背景`，可重复 |
| `--no-plain` | 关 | 跳过素版，只出带背景版本 |

### 其它脚本

| 脚本 | 关键参数 |
|---|---|
| `make_scroll_layers.py` | `--preset qingming\|qianli\|all`、`--outdir`、`--pos` |
| `make_photo_bg.py` | `--src`、`--outdir`、`--tag`、`--full-amp`、`--gem-amp` |
| `fetch_scroll_source.py` | `--preset`、`--force` |
| `pick_scroll_pos.py` | `--source`、`--outdir`、`--positions` |
| `render_18promax.js` | 位置参数 = HTML 列表；缺省渲染目录内全部 `.html` |
| `preview_safearea.py` | `--dir`、`--base`、`--text-box`、`--contact`、`--no-card` |
| `make_wallpaper.py` | `-l` `-a` `-d` `--size` `--attrib-size` `--bg` `--skin` `-o` |
| `make_scroll_bg.py` | `source` `--device` `--pos` `--dump-profile` `--outdir` |

---

## 设计取舍

- **竖排从右到左**：`vertical-rl` 符合传统阅读；第一句在最右列，落款在最左。
- **落款从基线悬挂**：`a_top = top + body_h - a_h`，与正文底部对齐。
- **噪点层**：OLED 上大面积渐变必出色带，`feTurbulence` 5% overlay 解决。
- **全文版压得更重**：字多、列密，文字带 `band_dim` 比金句版高 0.06–0.08。
- **几何对称**：同为七言四句时不同文本应得到完全相同的布局数字
  （17 PM 恒为 `block=556x834 top=1017`）。数字变了说明字数算错。

## 相关文件

- `references/devices.md` — 机型分辨率、18 PM 安全区、长文适配实测值
- `references/scroll-sources.md` — 两张长卷的版本辨析、取景、调色、下载坑
- `scripts/make_18promax.py` — 18 PM 核心（安全区 / 自动字号 / 变体矩阵）
- `assets/examples/` 无；示例背景层与成品见工作区 `output/wallpaper/`
