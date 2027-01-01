// Doen de schermen wat ze moeten doen?
//
// breedte.test.mjs kijkt of alles past; deze toets tikt en kijkt wat er
// gebeurt. Hij draait op je echte data (python3 app/build_app_data.py), met
// animaties aan, want daar zit een deel van de code:
//
//   kleuren    tekst op een clubkleur haalt altijd 4,5:1, ook als de uitclub
//              op dezelfde kleur lijkt en lichter of donkerder wordt
//   Home       de tijdlijn speelt af en eindigt op de echte stand; na de intro
//              staan de tellers goed; de pop-up gaat open en weer dicht
//   Wedstrijd  clubs en competitie zijn aan te tikken
//   Grounds    elke ground staat op de kaart, een groep zoomt in, een open
//              rondje zegt welk stadion het is, en een nieuwe ground laat de
//              pins vallen
//   Spelers    het podium heeft vlaggen, en verdwijnt als je zoekt
//   In de buurt  Meer filters zegt hoe ze staan
//
//     npm i playwright && npx playwright install chromium
//     node --test test/schermen.test.mjs
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const MAP = fileURLToPath(new URL('..', import.meta.url));
const SOORT = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml'};

let server, browser, basis;
before(async () => {
  server = createServer(async (req, res) => {
    const pad = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^([/\\])+/, '');
    try {
      const inhoud = await readFile(join(MAP, pad));
      res.writeHead(200, {'Content-Type': SOORT[extname(pad)] || 'application/octet-stream'});
      res.end(inhoud);
    } catch { res.writeHead(404); res.end(); }
  });
  await new Promise(klaar => server.listen(0, '127.0.0.1', klaar));
  basis = `http://127.0.0.1:${server.address().port}/app/`;
  browser = await chromium.launch(process.env.CHROMIUM ? {executablePath: process.env.CHROMIUM} : {});
});
after(async () => { await browser?.close(); server?.close(); });

/* Een scherm openen met wat dit apparaat al onthouden had; elke fout in de
   pagina laat de toets zakken. */
async function open(pad, {opslag = {}, breed = 390, hoog = 844} = {}){
  const ctx = await browser.newContext({viewport: {width: breed, height: hoog}});
  await ctx.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
  await ctx.addInitScript(o => {
    const alles = {'gh-laatst': String(Date.now()), 'gh-tijdlijn': 'x', ...o};
    if (!sessionStorage.getItem('toets')) for (const [k, v] of Object.entries(alles)) localStorage.setItem(k, v);
    sessionStorage.setItem('toets', '1');
  }, opslag);
  const p = await ctx.newPage();
  p.fouten = [];
  p.on('pageerror', e => p.fouten.push(e.message));
  await p.goto(basis + pad, {waitUntil: 'load'});
  return p;
}
const klaar = async p => { assert.deepEqual(p.fouten, []); await p.context().close(); };

test('tekst op een clubkleur is overal leesbaar', async () => {
  const p = await open('duels.html');
  const r = await p.evaluate(() => {
    const lum = k => { const [r, g, b] = [1, 3, 5].map(i => parseInt(k.slice(i, i + 2), 16) / 255)
      .map(x => x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
    const c = (a, b) => (Math.max(lum(a), lum(b)) + 0.05) / (Math.min(lum(a), lum(b)) + 0.05);
    const paren = APP.clubs.flatMap(h => APP.clubs.slice(0, 60).map(a => [h.id, a.id]));
    const laagst = Math.min(...paren.map(([h, a]) => {
      const d = Object.fromEntries(helften(h, a).split(';').map(x => x.split(':')));
      return Math.min(c(d['--k1'], d['--t1']), c(d['--k2'], d['--t2']));
    }));
    return {laagst, zonder: APP.source === 'transfermarkt' ? APP.clubs.filter(x => !APP.kleuren[x.id]).map(x => x.name) : []};
  });
  assert.ok(r.laagst >= 4.5, `laagste contrast ${r.laagst.toFixed(2)}`);
  assert.deepEqual(r.zonder, [], 'clubs zonder kleur: draai python3 clubkleuren.py');
  await klaar(p);
});

test('Home: de tijdlijn speelt af en eindigt op de echte stand', async () => {
  const p = await open('index.html');
  const stand = () => p.$$eval('#laatste .duel-goals', els => els.map(e => e.textContent));
  const echt = await p.evaluate(() => { const m = APP.matches[0]; return m.goals.length ? [String(m.hs), String(m.as)] : null; });
  if (echt){
    await p.waitForSelector('#laatste .tijd.speelt');
    await p.waitForTimeout(2700);
    assert.deepEqual(await stand(), echt);
  }
  // De stip ligt op zijn minuut, ook aan de rand van de lijn.
  const naast = await p.$$eval('.tijd .gp', els => els.map(e => {
    const t = e.closest('.tijd').getBoundingClientRect(), s = e.querySelector('.stip').getBoundingClientRect();
    return Math.abs((s.left + s.right) / 2 - (t.left + t.width * parseFloat(e.style.left) / 100));
  }));
  assert.ok(naast.every(n => n < 1), `stip ${Math.max(...naast)}px naast zijn minuut`);
  await klaar(p);
});

test('Home: na de intro staan de tellers goed', async () => {
  const p = await open('index.html', {opslag: {'gh-laatst': '1'}});
  await p.waitForSelector('.intro');
  await p.waitForSelector('.intro', {state: 'detached', timeout: 6000});
  await p.waitForTimeout(1100);
  const [toont, hoort] = await p.evaluate(() => [
    [...document.querySelectorAll('[data-tel]')].map(e => e.textContent),
    [...document.querySelectorAll('[data-tel]')].map(e => getal(Number(e.dataset.tel)))]);
  assert.equal(toont.length, 6);
  assert.deepEqual(toont, hoort);
  await klaar(p);
});

test('Home: de pop-up van een nieuw duel gaat open en dicht', async () => {
  const p = await open('index.html#nieuw');
  await p.waitForSelector('.blad .bord');
  await p.waitForTimeout(700);
  await p.click('.blad-sluit');
  await p.waitForSelector('.blad', {state: 'detached'});
  await klaar(p);
});

test('Wedstrijd: clubs en competitie zijn aan te tikken', async () => {
  const p = await open('wedstrijddetail.html');
  const m = await p.evaluate(() => { const m = APP.matches[0]; return {h: m.hid, a: m.aid, t: m.t}; });
  assert.deepEqual(await p.$$eval('.veld-kaart a', as => as.map(a => a.getAttribute('href'))), [
    `competitie.html#t=${encodeURIComponent(m.t)}`, `club.html#id=${m.h}`, `club.html#id=${m.a}`]);
  await p.click('.veld-kant.l');
  await p.waitForURL(/club\.html/);
  assert.ok(await p.$('.held'));
  await klaar(p);
});

test('Grounds: de kaart telt, zoomt en vertelt', async () => {
  const p = await open('grounds.html', {opslag: {'gh-grounds': '9999'}});
  const opKaart = () => p.evaluate(() => GROEPEN.reduce((n, g) => n + g.v.length, 0));
  const metPlek = await p.evaluate(() => MET_PLEK.length);
  await p.click('[data-uitsnede="2"]');
  assert.equal(await opKaart(), metPlek, 'op Alles staat elke ground');

  // Blijf op de grootste groep tikken: na een paar keer ligt er één los.
  for (let i = 0; i < 12; i++){
    const g = await p.evaluate(() => { const i = GROEPEN.findIndex(g => g.v.length > 1); return i; });
    if (g < 0) break;
    const voor = await p.evaluate(() => K.uitsnede.w);
    await p.click(`[data-groep="${g}"]`, {force: true});
    assert.ok(await p.evaluate(() => K.uitsnede.w) < voor, 'een tik op een groep zoomt in');
  }
  assert.equal(await p.$$eval('[data-uitsnede][aria-pressed="true"]', b => b.length), 0);
  await p.click('[data-uitsnede="0"]');

  // Een los stadion toont zijn naam en leidt erheen.
  const los = await p.evaluate(() => GROEPEN.findIndex(g => g.v.length === 1 && g.y < 250));
  const naam = await p.evaluate(i => GROEPEN[i].v[0].name, los);
  await p.click(`[data-groep="${los}"]`, {force: true});
  assert.equal(await p.textContent('.gk-info b'), naam);
  assert.match(await p.getAttribute('a.gk-info', 'href'), /^stadiondetail\.html/);

  // Een open rondje zegt welk stadion het is; op Mijn grounds zijn ze weg.
  const ring = await p.evaluate(() => {
    const vrij = RONDJES.find(r => r.y < 250 && GROEPEN.every(g => Math.hypot(g.x - r.x, g.y - r.y) > 30)
      && RONDJES.every(q => q === r || Math.hypot(q.x - r.x, q.y - r.y) > 12));
    return vrij && {x: vrij.x, y: vrij.y, naam: vrij.v.naam};
  });
  if (ring){
    await p.click('.gk', {position: {x: ring.x + 4, y: ring.y + 3}});
    assert.equal(await p.textContent('.gk-info b'), ring.naam);
    assert.match(await p.textContent('.gk-info small'), /nog niet geweest/);
    await p.click('[data-ook="0"]');
    assert.equal(await p.$$eval('.gk .open', x => x.length), 0);
    assert.equal(await p.$('.gk-info'), null);
  }
  await klaar(p);
});

test('Grounds: een nieuwe ground laat de pins vallen', async () => {
  const p = await open('grounds.html', {opslag: {'gh-grounds': '1'}});
  assert.ok(await p.$('.gk.vult'));
  await p.waitForTimeout(900);
  assert.match(await p.textContent('.gk-jaar'), /^20\d\d$/);
  await p.waitForSelector('.gk:not(.vult)');
  await klaar(p);
});

test('Spelers: een podium met vlaggen, en een gewone lijst bij zoeken', async () => {
  for (const [breed, hoog, n] of [[390, 844, 3], [1440, 900, 6]]){
    const p = await open('spelers.html', {breed, hoog});
    assert.equal(await p.$$eval('.podium a', a => a.length), n);
    assert.equal(await p.$$eval('.podium .vlag-img', a => a.length), n);
    assert.equal(await p.textContent('.speler .rang'), String(n + 1));
    await p.fill('#zoek', 'de jong');
    assert.equal(await p.$('.podium'), null);
    assert.ok(await p.$('.speler'));
    await klaar(p);
  }
});

test('In de buurt: Meer filters zegt hoe ze staan', async () => {
  const p = await open('buurt.html');
  if (await p.evaluate(() => !!window.BUURT)){
    assert.equal(await p.textContent('#filter-stand'), 'alle stadions · op datum');
    await p.click('.meer-filters summary');
    await p.click('[data-sorteer="afstand"]');
    await p.click('[data-stadion="nieuw"]');
    assert.equal(await p.textContent('#filter-stand'), 'nieuw voor mij · op afstand');
    assert.ok(await p.isVisible('[data-stadion="nieuw"]'), 'blijft open');
  }
  await klaar(p);
});
