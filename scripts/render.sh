#!/bin/zsh
# Render wallpaper HTML files to PNG at exact device resolution, plus previews.
#
#   ./render.sh wallpaper-sijujiao-17promax.html wallpaper-sijujiao-15promax.html
#
# The HTML must declare html,body { width:Npx; height:Npx } — the window size is
# read from the file itself, so one command handles mixed device sizes.
#
# Run OUTSIDE the command sandbox: Chrome headless hangs indefinitely when its
# network/socket access is blocked. If a run stalls, check for orphans first:
#   pgrep -fl 'headless=new'      # then: for p in $(pgrep -f 'headless=new'); kill -9 $p; done
set -euo pipefail
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
[[ -x "$CHROME" ]] || { echo "Chrome not found at $CHROME" >&2; exit 1; }

for f in "$@"; do
  line=$(grep -oE 'width: [0-9]+px; height: [0-9]+px' "$f" | head -1)
  [[ -n "$line" ]] || { echo "cannot read size from $f" >&2; exit 1; }
  nums=(${(f)"$(grep -oE '[0-9]+' <<< "$line")"})
  w=${nums[1]}; h=${nums[2]}
  [[ -n "$w" && -n "$h" ]] || { echo "cannot parse size from $f" >&2; exit 1; }

  base="${f%.html}"
  echo "render ${w}x${h}  -> ${base}.png"

  # Uses the DEFAULT Chrome profile on purpose. A fresh --user-data-dir triggers
  # macOS first-run permission prompts that headless mode waits on forever.
  # The cost is that back-to-back launches can collide (exit 133, no PNG), which
  # the retry below absorbs.
  got=""
  for attempt in 1 2 3; do
    "$CHROME" --headless=new --disable-gpu --disable-dev-shm-usage \
              --force-device-scale-factor=1 --hide-scrollbars \
              --window-size="${w},${h}" \
              --screenshot="${base}.png" "file://$PWD/$f" >/dev/null 2>&1 || true
    got=$(sips -g pixelWidth -g pixelHeight "${base}.png" 2>/dev/null \
          | awk '/pixelWidth/{a=$2} /pixelHeight/{b=$2} END{print a"x"b}')
    [[ "$got" == "${w}x${h}" ]] && break
    echo "  attempt ${attempt} failed (got ${got:-nothing}) — retrying"
    sleep 2
  done

  [[ "$got" == "${w}x${h}" ]] || { echo "!! FAILED ${base}.png: want ${w}x${h}, got ${got:-none}" >&2; exit 1; }
  sips -Z 600 "${base}.png" --out "${base}-preview.png" >/dev/null
  sleep 1
done
echo "done"
