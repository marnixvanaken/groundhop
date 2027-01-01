/* Gedeeld door de drie varianten: gegevens opzoeken, datums, beweging.
   Alles komt uit window.GH (data.js, gemaakt door bouw.py). */
const $ = (s, w = document) => w.querySelector(s), $$ = (s, w = document) => [...w.querySelectorAll(s)];
const esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const KORT = ['jan', 'feb', 'mrt', 'apr', 'mei', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec'];
const DAG = ['zondag', 'maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag'];
const dag = iso => new Date(iso + 'T12:00:00');
const datum = iso => { const d = dag(iso); return `${d.getDate()} ${KORT[d.getMonth()]} ${d.getFullYear()}`; };
const datumKort = iso => { const d = dag(iso); return `${d.getDate()} ${KORT[d.getMonth()]}`; };
const getal = n => n == null ? '–' : n.toLocaleString('nl-NL');
const achternaam = n => { const w = String(n).split(' '); let i = w.length - 1; while (i > 0 && /^[a-z]/.test(w[i - 1])) i--; return w.slice(i).join(' '); };
const minuut = g => `${g[0]}${g[1] ? '+' + g[1] : ''}'`;
const RUSTIG = matchMedia('(prefers-reduced-motion: reduce)').matches;
const klem = (x, a, b) => Math.min(b, Math.max(a, x));
const mix = (a, b, t) => a + (b - a) * t;

/* De logo's en portretten zitten in beelden-club.js en beelden-speler.js; elk
   pad in de gegevens wordt hier een adres in het geheugen. */
if (window.BEELDEN){ const adres = {}, loop = o => { for (const k in o){ const v = o[k]; if (k === 'b' && typeof v === 'string') o[k] = adres[v] ??= BEELDEN[v] ? URL.createObjectURL(new Blob([Uint8Array.from(atob(BEELDEN[v]), c => c.charCodeAt(0))], {type: 'image/webp'})) : v; else if (v && typeof v === 'object') loop(v); } }; loop(GH); delete window.BEELDEN; }

const club = id => GH.clubs[id] || {n: '?', x: 0, b: null, k: ['#3a4249', '#ffffff']};
const initialen = n => n.replace(/^(FC|AFC|SC|sc|Jong|RSC|KAA)\s+/, '').split(/[\s.-]+/).map(w => w[0] || '').join('').slice(0, 3).toUpperCase();
const wapen = (id, klas = 'wapen') => { const c = club(id);
  return c.b ? `<img class="${klas}" src="${c.b}" alt="" draggable="false">` : `<span class="${klas} leeg">${initialen(c.n)}</span>`; };
const duelMet = id => GH.duels.find(d => d.id === id);
const nieuwste = GH.duels.at(-1), volgende = GH.straks[0];
/* Hoeveel dagen nog. */
const overDagen = iso => Math.max(0, Math.round((dag(iso) - new Date(new Date().setHours(12, 0, 0, 0))) / 864e5));
const overTekst = iso => { const n = overDagen(iso); return n === 0 ? 'vandaag' : n === 1 ? 'morgen' : `over ${n} dagen`; };
const LANDNAAM = {en: 'Engeland', sx: 'Schotland', wa: 'Wales', wl: 'Wales', nx: 'Noord-Ierland', xk: 'Kosovo'};
const regio = new Intl.DisplayNames(['nl'], {type: 'region'});
const landNaam = c => { try { return LANDNAAM[c] || regio.of(c.toUpperCase()); } catch { return c.toUpperCase(); } };
const POS = {G: 'keeper', D: 'verdediger', M: 'middenvelder', F: 'aanvaller'};
const seizoenVan = iso => +iso.slice(0, 4) - (+iso.slice(5, 7) < 7 ? 1 : 0);
const seizoen = j => `${String(j).slice(2)}/${String(j + 1).slice(2)}`;

/* Een vast toevalsgetal per zaadje: elk duel krijgt steeds hetzelfde patroon. */
const toeval = zaad => () => { zaad |= 0; zaad = zaad + 0x6D2B79F5 | 0; let t = Math.imul(zaad ^ zaad >>> 15, 1 | zaad);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

/* Een veer die je onderweg een ander doel mag geven. */
function veer(begin, zet, {stijf = 170, demp = 26} = {}){
  let x = begin, v = 0, doel = begin, loopt = 0, vorig = 0;
  const stap = nu => {
    const dt = Math.min(.032, (nu - vorig) / 1000 || .016); vorig = nu;
    for (let i = 0; i < 2; i++){ v += (-stijf * (x - doel) - demp * v) * dt / 2; x += v * dt / 2; }
    if (Math.abs(v) < .01 && Math.abs(x - doel) < .001){ x = doel; v = 0; loopt = 0; zet(x); return; }
    zet(x); loopt = requestAnimationFrame(stap);
  };
  return {
    naar(d, snelheid){ doel = d; if (snelheid != null) v = snelheid;
      if (RUSTIG){ x = d; v = 0; zet(x); return; }
      if (!loopt){ vorig = performance.now(); loopt = requestAnimationFrame(stap); } },
    nu(d){ x = doel = d; v = 0; zet(d); },
    get x(){ return x; }, get doel(){ return doel; },
  };
}
/* Een getal dat oploopt tot zijn eindstand. */
function tel(el, naar, van = 0, ms = 900){
  if (RUSTIG || van === naar){ el.textContent = getal(naar); return; }
  const t0 = performance.now(); el._tel = t0;
  const f = nu => { if (el._tel !== t0) return; const p = klem((nu - t0) / ms, 0, 1), e = 1 - Math.pow(1 - p, 4);
    el.textContent = getal(Math.round(mix(van, naar, e))); if (p < 1) requestAnimationFrame(f); };
  requestAnimationFrame(f);
}

/* De vergelijkpagina kiest het scherm; los geopend doet de eigen navigatie dat. */
const SCHERMEN = ['home', 'duel', 'grounds', 'spelers', 'album'];
function koppelSchermen(ga){
  const uitHash = () => { const s = location.hash.slice(1); return SCHERMEN.includes(s) ? s : 'home'; };
  addEventListener('message', e => { if (SCHERMEN.includes(e.data?.scherm)) ga(e.data.scherm, true); });
  addEventListener('hashchange', () => ga(uitHash(), true));
  ga(uitHash(), true);
}
/* In de vergelijkpagina staat een variant in een lijst met de naam 'proef'; die
   zegt ook wanneer hij uit beeld is, dan hoeft er niets getekend te worden. */
let PAUZE = false;
addEventListener('message', e => { if (typeof e.data?.pauze === 'boolean') PAUZE = e.data.pauze; });
if (window.name !== 'proef') document.documentElement.classList.add('los');
if (window.name !== 'proef') document.body.insertAdjacentHTML('beforeend', '<a class="vergelijk" href="index.html">Vergelijken</a>');
const meld = s => { try { if (parent !== window) parent.postMessage({gekozen: s}, '*'); } catch {} };
