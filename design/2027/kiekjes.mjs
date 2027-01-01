#!/usr/bin/env node
/* Maakt de schermafbeeldingen voor index.html: voor/ (de app zoals hij is) en
   na/ (de drie varianten). Eerst app/build_app_data.py en bouw.py draaien.

     node design/2027/kiekjes.mjs [voor|tifo|hop|kaartje]      zonder keuze: alles */
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright');
const WORTEL = fileURLToPath(new URL('../..', import.meta.url)), HIER = fileURLToPath(new URL('.', import.meta.url));
const SOORT = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.webp': 'image/webp'};
const server = createServer((q, r) => { const p = join(WORTEL, normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname)));
  try { const d = readFileSync(p); r.writeHead(200, {'Content-Type': SOORT[extname(p)] || 'application/octet-stream'}); r.end(d); } catch { r.writeHead(404); r.end(); } });
await new Promise(k => server.listen(0, '127.0.0.1', k));
const basis = `http://127.0.0.1:${server.address().port}/`;
const APP = {home: 'index.html', duel: 'wedstrijddetail.html#id=4715062', grounds: 'grounds.html', spelers: 'spelers.html', album: 'album.html#id=eredivisie-clubs'};
const WACHT = {voor: 1800, tifo: 5200, hop: 3200, kaartje: 2200};
const b = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
// Chromium zelf zet de afbeelding om naar webp, zodat er niets extra's nodig is.
const naarWebp = async (p, png) => Buffer.from(await p.evaluate(async b64 => { const im = new Image(); im.src = 'data:image/png;base64,' + b64; await im.decode(); const k = document.createElement('canvas'); k.width = im.width; k.height = im.height; k.getContext('2d').drawImage(im, 0, 0); return k.toDataURL('image/webp', .84).split(',')[1]; }, png.toString('base64')), 'base64');
const leeg = await (await b.newContext()).newPage(); let fout = 0;
await Promise.all((process.argv[2] ? [process.argv[2]] : ['voor', 'tifo', 'hop', 'kaartje']).flatMap(v => Object.keys(APP).map(async s => {
  const c = await b.newContext({viewport: {width: 390, height: 844}, deviceScaleFactor: 2, hasTouch: true, colorScheme: 'light', reducedMotion: v === 'voor' ? 'reduce' : 'no-preference'});
  await c.addInitScript(() => { window.name = 'proef'; localStorage.setItem('gh-laatst', String(Date.now())); localStorage.setItem('gh-tijdlijn', 'x'); });
  const p = await c.newPage(); p.on('pageerror', e => { fout++; console.log('FOUT', v, s, e.message); });
  await p.goto(basis + (v === 'voor' ? 'app/' + APP[s] : `design/2027/${v}.html#${s}`), {waitUntil: 'load'}); await p.waitForTimeout(WACHT[v]);
  const map = join(HIER, v === 'voor' ? 'voor' : 'na'); mkdirSync(map, {recursive: true});
  writeFileSync(join(map, `${v === 'voor' ? '' : v + '-'}${s}.webp`), await naarWebp(leeg, await p.screenshot({timeout: 60000}))); await c.close();
})));
await b.close(); server.close(); console.log(fout ? `${fout} fouten` : 'klaar'); process.exit(fout ? 1 : 0);
