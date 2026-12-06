# iphone18promax-wallpaper-skill

WorkBuddy skill：制作 iPhone 18 Pro Max 竖排中文壁纸。核心是版式几何算对、底图压得住字、避开 iOS 锁屏 UI。

## 规格

| 项 | 值 |
|---|---|
| 默认机型 | iPhone 18 Pro Max，1320×2868 / 460ppi |
| 顶部安全区 | 0–760 px（时钟/日期/灵动岛） |
| 底部安全区 | 2500–2868 px（Dock） |
| 左右边距 | ≥160 px |
| 竖排方向 | `vertical-rl`，从右到左，落款在最左 |

兼容旧机型：`17promax` / `16promax` / `15promax` / `17pro`。

## 能力

- 素版墨绿/黑/金渐变
- 公版古画长卷底：张择端《清明上河图》宋本、王希孟《千里江山图》
- 用户上传照片的虚化压暗画意底
- 全文版 / 金句版两种排版
- 安全区自动校验、长文缩排、2px 金线、变体矩阵

## 快速开始

```bash
PY=/Users/xuguang/.workbuddy/binaries/python/envs/default/bin/python
NODE=~/.workbuddy/binaries/node/workspace/node_modules
S=~/.workbuddy/skills/iphone18promax-wallpaper-skill/scripts

# 素版，自动算最大字号
$PY $S/make_18promax.py \
  -l "江山风月本无常主" -l "闲者便是主人" \
  -a "苏轼·临皋闲题" -o wallpaper.html --auto-size

# 渲染 + 安全区校验
cd outdir && NODE_PATH=$NODE node $S/render_18promax.js
```

完整流程见 `SKILL.md`。

## 依赖

- Python 3 + numpy + Pillow（用 `~/.workbuddy/binaries/python/envs/default/bin/python`）
- Puppeteer：`NODE_PATH=~/.workbuddy/binaries/node/workspace/node_modules`

## 参考

- `references/devices.md` — 机型分辨率与安全区
- `references/scroll-sources.md` — 古画版本辨析、取景、下载坑

完整说明见 `SKILL.md`。
