import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import puppeteer from 'puppeteer';

const ROOT = path.resolve('public');
const OUT = path.resolve('frames');
fs.mkdirSync(OUT, { recursive: true });
const FPS = 30, DUR = 47.15, N = Math.ceil(FPS * DUR);

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.glb': 'model/gltf-binary', '.mp3': 'audio/mpeg', '.json': 'application/json', '.css': 'text/css' };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]);
  const fp = path.join(ROOT, u === '/' ? 'index.html' : u);
  if (!fp.startsWith(ROOT) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) { res.writeHead(404); res.end('not found'); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(fp)] || 'application/octet-stream' });
  fs.createReadStream(fp).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
console.log('server on', port);

const base = ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--hide-scrollbars', '--mute-audio'];
const CONFIGS = [
  { name: 'A headless plain', headless: true, args: [...base] },
  { name: 'B headless angle swiftshader-webgl', headless: true, args: [...base, '--use-gl=angle', '--use-angle=swiftshader-webgl'] },
  { name: 'C headless angle swiftshader +noVulkan', headless: true, args: [...base, '--use-gl=angle', '--use-angle=swiftshader', '--disable-features=Vulkan'] },
  { name: 'D headless angle swiftshader inproc', headless: true, args: [...base, '--use-gl=angle', '--use-angle=swiftshader', '--in-process-gpu', '--disable-gpu-sandbox'] },
  { name: 'E headless swiftshader legacy', headless: true, args: [...base, '--use-gl=swiftshader', '--disable-gpu-sandbox', '--no-zygote'] },
  { name: 'F headless disable-gpu', headless: true, args: [...base, '--disable-gpu'] },
  { name: 'G shell angle swiftshader', headless: 'shell', args: [...base, '--use-gl=angle', '--use-angle=swiftshader'] },
  { name: 'H xvfb angle swiftshader', headless: false, args: [...base, '--use-gl=angle', '--use-angle=swiftshader'] },
  { name: 'I xvfb egl', headless: false, args: [...base, '--use-gl=egl'] },
  { name: 'J xvfb plain', headless: false, args: [...base] },
];

async function tryConfig(cfg) {
  let browser;
  try {
    browser = await puppeteer.launch({ headless: cfg.headless, args: cfg.args, timeout: 60000 });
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
    page.on('console', m => { const tx = m.text(); if (tx.startsWith('MODEL') || tx.startsWith('THREE')) console.log('[page]', tx); });
    page.on('pageerror', e => console.log('[pageerror]', e.message));
    await page.goto(`http://127.0.0.1:${port}/index.html`, { waitUntil: 'load', timeout: 120000 });
    await page.waitForFunction('window.READY === true', { timeout: 90000 });
    return { browser, page };
  } catch (e) {
    console.log(cfg.name, '— failed:', String(e.message).split('\n')[0]);
    try { await browser?.close(); } catch (_) {}
    return null;
  }
}

let chosen = null;
for (const cfg of CONFIGS) {
  chosen = await tryConfig(cfg);
  if (chosen) { console.log('USING CONFIG:', cfg.name); break; }
}
if (!chosen) { console.log('NO WEBGL CONFIG WORKED'); server.close(); process.exit(1); }
const { browser, page } = chosen;

const t0 = Date.now();
for (let i = 0; i < N; i++) {
  const t = i / FPS;
  const b64 = await page.evaluate((tt) => {
    window.seek(tt);
    return document.getElementById('c2').toDataURL('image/jpeg', 0.85).slice(23);
  }, t);
  fs.writeFileSync(path.join(OUT, `f_${String(i).padStart(4, '0')}.jpg`), Buffer.from(b64, 'base64'));
  if (i % 100 === 0 || i === N - 1) console.log(`frame ${i + 1}/${N}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
}
await browser.close();
server.close();
console.log('done frames:', N);
