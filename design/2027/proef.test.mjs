// Doen de drie ontwerpvarianten wat ze beloven? Met een echte muis: slepen,
// scheuren, vegen en afspelen.   node --test design/2027/proef.test.mjs
import { describe, test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright'), HIER = fileURLToPath(new URL('.', import.meta.url));
const SOORT = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp'};
let server, b, basis;
before(async () => { server = createServer((q, r) => { const p = join(HIER, normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname))); try { const d = readFileSync(p); r.writeHead(200, {'Content-Type': SOORT[extname(p)] || 'text/plain'}); r.end(d); } catch { r.writeHead(404); r.end(); } });
  await new Promise(k => server.listen(0, '127.0.0.1', k)); basis = `http://127.0.0.1:${server.address().port}/`;
  b = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']}); });
after(async () => { await b?.close(); server?.close(); });
async function open(pad, o = {}){ const c = await b.newContext({viewport: {width: 390, height: 844}, ...o}), p = await c.newPage(); p.fouten = []; p.on('pageerror', e => p.fouten.push(e.message));
  p.on('response', r => r.status() === 404 && !r.url().endsWith('favicon.ico') && p.fouten.push('404 ' + r.url())); await p.goto(basis + pad, {waitUntil: 'load'}); await p.waitForTimeout(900); return p; }
const klaar = async p => { assert.deepEqual(p.fouten, []); await p.context().close(); };
async function sleep(p, a, z, n = 12){ await p.mouse.move(...a); await p.mouse.down(); for (let i = 1; i <= n; i++) await p.mouse.move(a[0] + (z[0] - a[0]) * i / n, a[1] + (z[1] - a[1]) * i / n); await p.mouse.up(); }
const midden = async (p, s) => { const r = await p.locator(s).first().boundingBox(); return [r.x + r.width / 2, r.y + r.height / 2]; };
const opties = {concurrency: 4};
describe('varianten', opties, () => {
  for (const v of ['tifo', 'hop', 'kaartje']) for (const [breed, hoog] of [[360, 640], [390, 844], [1280, 800]]) test(`${v} op ${breed}: elk scherm past en geeft geen fout`, async () => {
    const p = await open(v + '.html', {viewport: {width: breed, height: hoog}});
    for (const s of ['duel', 'grounds', 'spelers', 'album', 'home']){ await p.click(`#nav [data-ga=${s}]`); await p.waitForTimeout(350);
      const r = await p.evaluate(() => ({breed: document.documentElement.scrollWidth - innerWidth, klein: [...document.querySelectorAll('button')].filter(b => b.offsetParent && b.getBoundingClientRect().height < 43 && !b.matches('#greep')).map(b => b.id || b.className || b.textContent).slice(0, 4)}));
      assert.ok(r.breed <= 0, `${s} is ${r.breed}px te breed`); assert.deepEqual(r.klein, [], `${s}: te kleine knoppen`); }
    await klaar(p); });
  test('tifo: slepen over de klok zet de stand van die minuut', async () => { const p = await open('tifo.html#duel'); await p.waitForTimeout(600); const r = await p.locator('#klok').boundingBox(), y = r.y + r.height / 2;
    await sleep(p, [r.x + r.width - 2, y], [r.x + r.width * 36 / 90, y]); assert.equal(await p.locator('#greep').textContent(), "36'"); assert.equal(await p.locator('.klok .g.in_').count(), 2);
    await p.focus('#klok'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); assert.equal(await p.locator('.klok .g.in_').count(), 3); await klaar(p); });
  test('tifo: afspelen eindigt op de eindstand', async () => { const p = await open('tifo.html#duel'); await p.click('#speel'); await p.waitForFunction(() => document.querySelector('#speel').textContent.startsWith('Speel'), null, {timeout: 50000}); assert.equal(await p.locator('#greep').textContent(), "90'"); await klaar(p); });
  test('hop: het blad gaat open door te slepen, en weer dicht', async () => { const p = await open('hop.html#grounds'); await p.waitForTimeout(700); const g = await midden(p, '#greep'); await sleep(p, g, [g[0], g[1] - 320]); await p.waitForTimeout(900); assert.ok(await p.locator('#blad.op').count());
    const h = await midden(p, '#greep'); await sleep(p, h, [h[0], h[1] + 360]); await p.waitForTimeout(900); assert.equal(await p.locator('#blad.op').count(), 0); await klaar(p); });
  test('hop: de reis telt van 0 tot al je duels', async () => { const p = await open('hop.html#home'); const eind = await p.locator('#n-d').textContent(); await p.click('#speel'); await p.waitForTimeout(1500); assert.ok(+await p.locator('#n-d').textContent() < +eind);
    await p.waitForFunction(e => document.querySelector('#n-d').textContent === e, eind, {timeout: 55000}); await klaar(p); });
  test('hop: duel afspelen eindigt op de eindstand', async () => { const p = await open('hop.html#duel'); await p.click('#speelduel'); await p.waitForTimeout(600); assert.equal(await p.locator('#d-stand').textContent(), '0–0'); await p.waitForFunction(() => document.querySelector('#speelduel').textContent.startsWith('Speel'), null, {timeout: 50000}); assert.equal(await p.locator('#d-stand').textContent(), '6–2'); await klaar(p); });
  test('kaartje: half trekken veert terug, doortrekken scheurt', async () => { const p = await open('kaartje.html#home'); await p.waitForTimeout(700); const a = await midden(p, '#strook'), n = +await p.locator('#aantal').textContent(); await sleep(p, a, [a[0], a[1] + 45]); await p.waitForTimeout(900); assert.equal(+await p.locator('#aantal').textContent(), n);
    await sleep(p, a, [a[0] + 6, a[1] + 170]); await p.waitForTimeout(1500); assert.equal(+await p.locator('#aantal').textContent(), n + 1); await p.click('#heel'); await p.waitForTimeout(300); assert.equal(+await p.locator('#aantal').textContent(), n); await klaar(p); });
  test('kaartje: een plaatje weggooien toont de volgende', async () => { const p = await open('kaartje.html#spelers'); await p.waitForTimeout(600); const a = await midden(p, '.plaat_'); await sleep(p, a, [a[0] + 190, a[1]]); await p.waitForTimeout(500); assert.match(await p.locator('#snr').textContent(), /^2 van/); await klaar(p); });
  test('kaartje: scannen eindigt op de eindstand', async () => { const p = await open('kaartje.html#duel'); await p.waitForTimeout(500); const v = '[data-v="4715062"] '; await p.click(v + '[data-scan]'); await p.waitForTimeout(400); assert.equal(await p.locator(v + '[data-s="0"]').textContent(), '0'); await p.waitForFunction(s => document.querySelector(s + '[data-scan]').textContent.startsWith('Scan'), v, {timeout: 50000}); assert.equal(await p.locator(v + '[data-s="0"]').textContent(), '6'); await klaar(p); });
  test('vergelijkpagina: kiezen laadt de variant, en binnen klikken loopt mee', async () => { const p = await open('index.html', {viewport: {width: 1440, height: 900}}); await p.click('#v-hop'); await p.click('#s-duel'); await p.waitForTimeout(1200); const f = p.frames().find(x => x.url().includes('hop.html')); assert.ok(await f.locator('#speelduel').count());
    await f.click('#nav [data-ga=spelers]'); await p.waitForTimeout(300); assert.equal(await p.locator('#s-spelers').getAttribute('aria-pressed'), 'true'); assert.match(await p.locator('#was').getAttribute('src'), /spelers/); await klaar(p); });
  for (const breed of [360, 390, 720, 1440]) test(`vergelijkpagina past op ${breed}`, async () => { const p = await open('index.html', {viewport: {width: breed, height: 900}}); assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth)); await klaar(p); });
});
