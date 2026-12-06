// 渲染 18 Pro Max 竖排壁纸：1320×2868 PNG + 锁屏安全区几何校验
//
//   NODE_PATH=~/.workbuddy/binaries/node/workspace/node_modules \
//     node render_18promax.js out/a.html out/b.html
//   不带参数时渲染当前目录下全部 .html（跳过 _ 开头的草稿）
//
// 校验：每列与落款都落在 y 760..2500、左右边距 >=160、页面无滚动溢出。
// 任一 FAIL 时 exit 2 —— 不要改阈值，回头改 make_18promax.py 的字号/断句。
const puppeteer = require('puppeteer');
const fs = require('fs');
const path = require('path');

const W = 1320, H = 2868;
const SAFE_TOP = 760, SAFE_BOTTOM = 2500, MIN_MARGIN = 160;

const args = process.argv.slice(2);
const files = args.length ? args : fs.readdirSync(process.cwd())
  .filter(f => f.endsWith('.html') && !f.startsWith('_')).sort();

if (!files.length) {
  console.error('usage: node render_18promax.js <wallpaper.html> [more.html ...]');
  process.exit(1);
}

(async () => {
  const browser = await puppeteer.launch({
    headless: true,
    args: ['--no-sandbox', '--font-render-hinting=none'],
  });
  let failed = false;

  for (const f of files) {
    const abs = path.resolve(f);
    const page = await browser.newPage();
    await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
    await page.goto('file://' + abs, { waitUntil: 'networkidle0' });
    const png = abs.replace(/\.html$/, '.png');
    await page.screenshot({ path: png, clip: { x: 0, y: 0, width: W, height: H } });

    const geo = await page.evaluate(() => {
      const box = (s) => {
        const el = document.querySelector(s);
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return {
          x: Math.round(r.left), y: Math.round(r.top),
          w: Math.round(r.width), h: Math.round(r.height),
          right: Math.round(r.right), bottom: Math.round(r.bottom),
        };
      };
      return {
        quote: box('.quote'), attrib: box('.attrib'), rule: box('.rule'),
        cols: [...document.querySelectorAll('.quote p')].map(p => {
          const r = p.getBoundingClientRect();
          return {
            x: Math.round(r.left), y: Math.round(r.top),
            right: Math.round(r.right), bottom: Math.round(r.bottom),
            h: Math.round(r.height), txt: p.textContent,
          };
        }),
        scroll: [document.body.scrollWidth, document.body.scrollHeight],
      };
    });

    const problems = [];
    if (geo.scroll[0] > W || geo.scroll[1] > H) {
      problems.push(`页面溢出 ${geo.scroll.join('x')}`);
    }
    for (const c of geo.cols) {
      if (c.y < SAFE_TOP || c.bottom > SAFE_BOTTOM) {
        problems.push(`列「${c.txt}」越出安全区 y=${c.y}..${c.bottom}`);
      }
    }
    if (geo.attrib && (geo.attrib.y < SAFE_TOP || geo.attrib.bottom > SAFE_BOTTOM)) {
      problems.push(`落款越出安全区 y=${geo.attrib.y}..${geo.attrib.bottom}`);
    }
    const left = Math.min(...geo.cols.map(c => c.x),
                          geo.attrib ? geo.attrib.x : W);
    const right = Math.max(...geo.cols.map(c => c.right),
                           geo.attrib ? geo.attrib.right : 0);
    if (left < MIN_MARGIN || right > W - MIN_MARGIN) {
      problems.push(`左右边距不足 left=${left} right=${W - right}`);
    }
    if (geo.cols.length < 1) problems.push('没有正文列（检查 .quote p 是否 display:block）');
    if (problems.length) failed = true;

    console.log(JSON.stringify({
      file: path.basename(abs),
      cols: geo.cols.length,
      quote: geo.quote, attrib: geo.attrib,
      textLeft: left, textRight: right,
      status: problems.length ? 'FAIL ' + problems.join('; ') : 'PASS',
    }));
    await page.close();
  }
  await browser.close();
  if (failed) process.exit(2);
})();
