import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import puppeteer from 'puppeteer';

const ROOT = path.resolve('public');
const OUT = path.resolve('frames');
const QA = path.resolve('qa');
fs.mkdirSync(OUT, { recursive: true });
fs.mkdirSync(QA, { recursive: true });

const FPS = 30, DUR = 47.15, N = Math.ceil(FPS * DUR);
const MODE = (process.env.MODE || 'full').toLowerCase();
const SAMPLE = (process.env.SAMPLE || '1.2,5.0,8.6,12.0,17.6,21.0,25.4,29.0,31.6,34.8,39.5,42.5,45.6,47.0')
  .split(',').map(s => parseFloat(s.trim())).filter(v => !isNaN(v));

const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.glb': 'model/gltf-binary', '.mp3': 'audio/mpeg', '.json': 'application/json', '.css': 'text/css',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2'
};
const server = http.createServer((req, res) => {
  let u;
  try { u = decodeURIComponent(req.url.split('?')[0]); } catch (e) { res.writeHead(400); res.end('bad request'); return; }
  const fp = path.join(ROOT, u === '/' ? 'index.html' : u);
  const inside = fp === ROOT || fp.startsWith(ROOT + path.sep);
  if (!inside || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) { res.writeHead(404); res.end('not found'); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(fp)] || 'application/octet-stream' });
  const stream = fs.createReadStream(fp);
  stream.on('error', () => res.destroy());
  stream.pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
console.log('server on', port, 'mode', MODE);

const base = ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage',
  '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--hide-scrollbars', '--mute-audio',
  '--force-device-scale-factor=1', '--disable-lcd-text', '--font-render-hinting=medium'];
const CONFIGS = [
  { name: 'A headless plain', headless: true, args: [...base] },
  { name: 'B headless angle swiftshader', headless: true, args: [...base, '--use-gl=angle', '--use-angle=swiftshader-webgl'] },
  { name: 'C headless angle swiftshader inproc', headless: true, args: [...base, '--use-gl=angle', '--use-angle=swiftshader', '--in-process-gpu', '--disable-gpu-sandbox'] },
  { name: 'D xvfb plain', headless: false, args: [...base] },
  { name: 'E xvfb angle swiftshader', headless: false, args: [...base, '--use-gl=angle', '--use-angle=swiftshader'] },
];

const pageErrors = [];
async function tryConfig(cfg) {
  let browser;
  try {
    browser = await puppeteer.launch({ headless: cfg.headless, args: cfg.args, timeout: 90000 });
    const page = await browser.newPage();
    await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
    await page.goto('about:blank');
    const gl = await page.evaluate(() => {
      const c = document.createElement('canvas');
      const g = c.getContext('webgl2') || c.getContext('webgl');
      if (!g) return null;
      const dbg = g.getExtension('WEBGL_debug_renderer_info');
      return dbg ? g.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'webgl-ok';
    });
    if (!gl) { console.log(cfg.name, '— no webgl'); await browser.close(); return null; }
    console.log(cfg.name, '— webgl:', gl);
    page.on('console', m => {
      const tx = m.text();
      if (/^(MODEL|FONTS|POST|ENV|INIT|WARN|QA)/.test(tx)) console.log('[page]', tx);
    });
    page.on('pageerror', e => { pageErrors.push(String(e.message)); console.log('[pageerror]', e.message); });
    await page.goto(`http://127.0.0.1:${port}/index.html`, { waitUntil: 'load', timeout: 180000 });
    await page.waitForFunction('window.READY === true', { timeout: 180000, polling: 500 });
    return { browser, page, gl };
  } catch (e) {
    console.log(cfg.name, '— failed:', String(e.message).split('\n')[0]);
    try { await browser?.close(); } catch (_) { }
    return null;
  }
}

let chosen = null;
for (const cfg of CONFIGS) {
  chosen = await tryConfig(cfg);
  if (chosen) { console.log('USING CONFIG:', cfg.name); break; }
}
if (!chosen) {
  console.log('NO WEBGL CONFIG WORKED');
  console.log('pageerrors:', JSON.stringify(pageErrors));
  server.close();
  process.exit(1);
}
const { browser, page, gl } = chosen;

const info = await page.evaluate(() => window.QAINFO);
console.log('QAINFO: ' + JSON.stringify(info, null, 1));

/* ---------- text probe ---------- */
{
  const durl = await page.evaluate(() => window.textProbe());
  fs.writeFileSync(path.join(QA, 'text_probe.png'), Buffer.from(durl.split(',')[1], 'base64'));
  console.log('wrote qa/text_probe.png');
}

/* ---------- bench + determinism ---------- */
{
  const t0 = Date.now();
  const FR = 24;
  for (let i = 0; i < FR; i++) {
    await page.evaluate(tt => window.seek(tt), 12 + i / FPS);
    await page.evaluate(() => document.getElementById('c2').toDataURL('image/jpeg', 0.9).length);
  }
  const ms = (Date.now() - t0) / FR;
  console.log(`BENCH: ${ms.toFixed(0)} ms/frame -> full render est ${(ms * N / 60000).toFixed(1)} min`);

  const a = await page.evaluate(() => { window.seek(5); return document.getElementById('c2').toDataURL('image/jpeg', 0.8); });
  await page.evaluate(() => window.seek(30));
  const b = await page.evaluate(() => { window.seek(5); return document.getElementById('c2').toDataURL('image/jpeg', 0.8); });
  console.log('SEEK-DETERMINISM:', a === b ? 'OK' : 'DIFFERS');
}

/* ---------- frames ---------- */
if (MODE === 'preview') {
  for (const t of SAMPLE) {
    const durl = await page.evaluate(tt => { window.seek(tt); return document.getElementById('c2').toDataURL('image/png'); }, t);
    const name = 't' + String(t.toFixed(1)).replace('.', '_') + '.png';
    fs.writeFileSync(path.join(QA, name), Buffer.from(durl.split(',')[1], 'base64'));
    console.log('wrote qa/' + name);
  }
  for (let i = 0; i < 6; i++) {
    const t = 8.6 + i / FPS;
    const durl = await page.evaluate(tt => { window.seek(tt); return document.getElementById('c2').toDataURL('image/png'); }, t);
    fs.writeFileSync(path.join(QA, 'strip_' + i + '.png'), Buffer.from(durl.split(',')[1], 'base64'));
  }
  console.log('wrote qa/strip_0..5.png');
} else {
  const t0 = Date.now();
  for (let i = 0; i < N; i++) {
    const t = i / FPS;
    const b64 = await page.evaluate(tt => {
      window.seek(tt);
      return document.getElementById('c2').toDataURL('image/jpeg', 0.93).slice(23);
    }, t);
    fs.writeFileSync(path.join(OUT, `f_${String(i).padStart(4, '0')}.jpg`), Buffer.from(b64, 'base64'));
    if (i % 100 === 0 || i === N - 1) console.log(`frame ${i + 1}/${N}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  console.log('done frames:', N);
}

console.log('pageerrors:', pageErrors.length ? JSON.stringify(pageErrors) : 'none');
await browser.close();
server.close();
