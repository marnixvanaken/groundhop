#!/usr/bin/env node
/* Tekent de landen voor app/kaart.js (KAARTLAND).

   Eén tekening voor elke inzoom: rond Nederland tot op een paar honderd meter
   nauwkeurig, verder in Europa grover, en aan de andere kant van de wereld
   alleen de grote lijn. Elke grens wordt één keer vereenvoudigd en door beide
   landen gebruikt, dus ze sluiten overal aan. Zo blijft de hele wereld onder
   de 100 KB.

   Bron: Natural Earth 10m (publiek domein), via het npm-pakket world-atlas.
   Eenmalig draaien; de uitkomst staat in git.

     npm pack world-atlas && tar xf world-atlas-*.tgz
     node tools/kaart_landen.mjs package/countries-10m.json
*/
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const KAART = fileURLToPath(new URL('../app/kaart.js', import.meta.url));
const wereld = JSON.parse(readFileSync(process.argv[2], 'utf8'));

// Zelfde maten als opKaart() in app/kaart.js: de wereld is 1000 breed.
const merc = b => Math.log(Math.tan(Math.PI / 4 + b * Math.PI / 360));
const X = lon => (lon + 180) * (1000 / 360);
const Y = lat => (merc(72) - merc(Math.max(-62, Math.min(83.5, lat)))) * (1000 / (2 * Math.PI));

// Hoeveel graden een grens mag afwijken, per gebied [west, zuid, oost, noord].
const in_ = (lon, lat, [w, z, o, n]) => lon >= w && lon <= o && lat >= z && lat <= n;
const tolerantie = (lon, lat) => in_(lon, lat, [2.2, 50, 8.5, 53.8]) ? 0.012
  : in_(lon, lat, [-6, 47, 12, 56]) ? 0.03 : in_(lon, lat, [-11, 34, 30, 62]) ? 0.08 : 0.45;
// Kleinere eilanden dan dit (in vierkante eenheden) vallen weg.
const kleinst = t => t <= 0.012 ? 0.002 : t <= 0.03 ? 0.02 : t <= 0.1 ? 0.12 : 3;

/* Douglas-Peucker: laat elk punt weg dat minder dan `t` van de lijn af ligt. */
function vereenvoudig(p, t){
  if (p.length < 3) return p;
  const houd = new Uint8Array(p.length);
  houd[0] = houd[p.length - 1] = 1;
  const stapel = [[0, p.length - 1]];
  if (p[0][0] === p.at(-1)[0] && p[0][1] === p.at(-1)[1]){     // een eiland: knip hem doormidden
    let ver = 0, d = -1;
    p.forEach((c, i) => { const e = Math.hypot(c[0] - p[0][0], c[1] - p[0][1]); if (e > d){ d = e; ver = i; } });
    houd[ver] = 1;
    stapel[0] = [0, ver];
    stapel.push([ver, p.length - 1]);
  }
  while (stapel.length){
    const [a, b] = stapel.pop(), [ax, ay] = p[a], [bx, by] = p[b], lang = Math.hypot(bx - ax, by - ay) || 1e-9;
    let d = -1, i = -1;
    for (let j = a + 1; j < b; j++){
      const e = Math.abs((bx - ax) * (ay - p[j][1]) - (ax - p[j][0]) * (by - ay)) / lang;
      if (e > d){ d = e; i = j; }
    }
    if (d > t){ houd[i] = 1; stapel.push([a, i], [i, b]); }
  }
  return p.filter((_, i) => houd[i]);
}

const {scale, translate} = wereld.transform;
const grenzen = wereld.arcs.map(boog => {
  let x = 0, y = 0;
  const p = boog.map(([dx, dy]) => [(x += dx) * scale[0] + translate[0], (y += dy) * scale[1] + translate[1]]);
  return vereenvoudig(p, Math.min(9, ...p.map(([lon, lat]) => tolerantie(lon, lat))));
});
const ring = bogen => bogen.reduce((uit, i) => {
  const b = i < 0 ? [...grenzen[~i]].reverse() : grenzen[i];
  return uit.concat(uit.length ? b.slice(1) : b);
}, []);

const getal = n => String(n).replace(/^(-?)0\./, '$1.');
function pad(punten, decimalen){
  let d = '', x = 0, y = 0, eerste = true;
  punten.forEach(([px, py], i) => {
    const nx = +px.toFixed(decimalen), ny = +py.toFixed(decimalen);
    if (!i) d = `M${nx} ${ny}`;
    else {
      const dx = +(nx - x).toFixed(decimalen), dy = +(ny - y).toFixed(decimalen);
      if (!dx && !dy) return;
      d += `${eerste ? 'l' : ' '}${getal(dx)} ${getal(dy)}`;
      eerste = false;
    }
    x = nx; y = ny;
  });
  return d + 'z';
}

let land = '';
for (const g of wereld.objects.countries.geometries){
  if (g.id === '010' || !g.arcs) continue;      // Antarctica
  for (const ringen of g.type === 'Polygon' ? [g.arcs] : g.arcs) for (const r of ringen){
    // Een land over de datumgrens (Rusland, Fiji) loopt door, en staat dan twee keer.
    let vorige = null, sprong = 0;
    const p = ring(r).map(([lon, lat]) => {
      if (vorige !== null) sprong += lon - vorige > 180 ? -360 : lon - vorige < -180 ? 360 : 0;
      vorige = lon;
      return [lon + sprong, lat];
    });
    const lons = p.map(c => c[0]), keren = [0];
    if (Math.max(...lons) > 180.01) keren.push(-360);
    if (Math.min(...lons) < -180.01) keren.push(360);
    for (const k of keren){
      const q = p.map(([lon, lat]) => [X(lon + k), Y(lat)]), xs = q.map(c => c[0]), ys = q.map(c => c[1]);
      const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
      if (q.length < 4 || y1 < -2 || y0 > 484 || x1 < 0 || x0 > 1000) continue;
      const t = tolerantie(p[0][0] + k, p[0][1]);
      if ((x1 - x0) * (y1 - y0) >= kleinst(t)) land += pad(q, t < 0.1 ? 2 : 1);
    }
  }
}

const bron = readFileSync(KAART, 'utf8');
writeFileSync(KAART, bron.replace(/const KAARTLAND = '[^']*';/, () => `const KAARTLAND = '${land}';`));
console.log(`  app/kaart.js: landen ${(land.length / 1024).toFixed(0)} KB`);
