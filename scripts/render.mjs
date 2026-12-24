import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import puppeteer from 'puppeteer';

const ROOT = path.resolve('public');
const OUT = path.resolve('frames');
fs.mkdirSync(OUT, { recursive: true });
const FPS = 30;
const DUR = 47.15;
const N = Math.ceil(FPS * DUR);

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

const browser = await puppeteer.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--hide-scrollbars', '--mute-audio']
});
const page = await browser.newPage();
page.on('console', m => console.log('[page]', m.text()));
page.on('pageerror', e => console.log('[pageerror]', e.message));
await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
await page.goto(`http://127.0.0.1:${port}/index.html`, { waitUntil: 'load', timeout: 120000 });
await page.waitForFunction('window.READY === true', { timeout: 180000 });
console.log('page READY');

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
