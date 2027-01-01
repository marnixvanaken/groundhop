#!/usr/bin/env node
/* Tekent elk land als eigen vlak voor de variant Hop (wereld met je spelers).
   Zelfde projectie als app/kaart.js: de wereld is 1000 eenheden breed.

     npm pack world-atlas topojson-client i18n-iso-countries   (en uitpakken)
     node design/2027/landen.mjs <wa/package> <tc/package> <iso/package> landen.js */
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
const [wa, tc, iso, uit] = process.argv.slice(2);
const { feature } = createRequire(import.meta.url)(resolve(tc, 'dist/topojson-client.js'));
const wereld = JSON.parse(readFileSync(resolve(wa, 'countries-50m.json'), 'utf8'));
const a2 = Object.fromEntries(JSON.parse(readFileSync(resolve(iso, 'codes.json'), 'utf8')).map(c => [c[2], c[0].toLowerCase()]));
const merc = b => Math.log(Math.tan(Math.PI / 4 + b * Math.PI / 360));
const X = lon => (lon + 180) / 0.36;
const Y = lat => (merc(72) - merc(Math.max(-58, Math.min(80, lat)))) * 1000 / (2 * Math.PI);
function dun(p, t){
  if (p.length < 4) return p;
  const houd = new Uint8Array(p.length); houd[0] = houd[p.length - 1] = 1;
  let ver = 1, d0 = -1;
  p.forEach((c, i) => { const e = Math.hypot(c[0] - p[0][0], c[1] - p[0][1]); if (e > d0){ d0 = e; ver = i; } });
  houd[ver] = 1;
  const stapel = [[0, ver], [ver, p.length - 1]];
  while (stapel.length){
    const [a, b] = stapel.pop(), [ax, ay] = p[a], [bx, by] = p[b], l = Math.hypot(bx - ax, by - ay) || 1e-9;
    let d = -1, k = -1;
    for (let j = a + 1; j < b; j++){ const e = Math.abs((bx - ax) * (ay - p[j][1]) - (ax - p[j][0]) * (by - ay)) / l; if (e > d){ d = e; k = j; } }
    if (d > t){ houd[k] = 1; stapel.push([a, k], [k, b]); }
  }
  return p.filter((_, i) => houd[i]);
}
const opp = p => Math.abs(p.reduce((s, c, i) => { const n = p[(i + 1) % p.length]; return s + c[0] * n[1] - n[0] * c[1]; }, 0) / 2);
const LAND = {};
for (const f of feature(wereld, wereld.objects.countries).features){
  const code = f.properties.name === 'Kosovo' ? 'xk' : a2[f.id];
  if (!code || code === 'aq') continue;
  const ringen = (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates).map(v => v[0])
    // Een land over de datumgrens (Rusland, Fiji) loopt aan de oostkant door.
    .map(r => { const om = Math.max(...r.map(c => c[0])) - Math.min(...r.map(c => c[0])) > 180 || (code === 'ru' && r[0][0] < 0);
      return r.map(([lo, la]) => [X(om && lo < 0 ? lo + 360 : lo), Y(la)]); });
  const groot = Math.max(...ringen.map(opp));
  const g = ringen.map(r => [opp(r), r]).sort((a, b) => b[0] - a[0]);
  const vak = g[0][1];
  const d = g.filter(([o], i) => i === 0 || o > Math.max(0.5, groot * 0.012)).map(([, r]) => dun(r, 0.22))
    .filter(r => r.length > 2).map(r => 'M' + r.slice(0, -1).map(c => c.map(n => +n.toFixed(1)).join(' ')).join('L') + 'Z').join('');
  LAND[code] = [d, +(vak.reduce((s, c) => s + c[0], 0) / vak.length).toFixed(1), +(vak.reduce((s, c) => s + c[1], 0) / vak.length).toFixed(1)];
}
writeFileSync(uit, 'window.LAND=' + JSON.stringify(LAND) + ';\n');
console.log(Object.keys(LAND).length, 'landen', readFileSync(uit).length, 'bytes');
