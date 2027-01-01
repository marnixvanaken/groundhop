/* GroundHop — gedeelde helpers voor alle schermen.

   Beeld doet hier werk, het is geen versiering: een clublogo vervangt een
   clubnaam, een portret maakt een opstelling leesbaar als mensen, een vlag
   draagt de nationaliteit die anders een landcode zou zijn.

   Van de 3016 spelers staan er 300 lokaal, dus elke afbeelding heeft een
   terugval nodig die er niet uitziet als een fout.
*/

const DAG = ['zondag','maandag','dinsdag','woensdag','donderdag','vrijdag','zaterdag'];
const MND = ['januari','februari','maart','april','mei','juni','juli','augustus',
             'september','oktober','november','december'];
const KORT = ['jan','feb','mrt','apr','mei','jun','jul','aug','sep','okt','nov','dec'];

function datum(iso, voluit){
  const d = new Date(iso + 'T12:00:00');
  return voluit
    ? `${DAG[d.getDay()]} ${d.getDate()} ${MND[d.getMonth()]} ${d.getFullYear()}`
    : `${d.getDate()} ${KORT[d.getMonth()]} ${d.getFullYear()}`;
}

const getal = n => n == null ? '—' : n.toLocaleString('nl-NL');
const comp  = n => n.replace('VriendenLoterij ', '').replace('Eurojackpot ', '');

/* Vlaggen als emoji in plaats van plaatjes: geen bestanden, geen netwerk, en
   op iOS tekent het systeem ze zelf. De bron gebruikt eigen codes voor de
   Britse landsdelen, die als tag-reeks hun eigen vlag hebben. Noord-Ierland
   heeft er geen; daar blijft de landcode staan. */
const LANDSDEEL = {en:'gbeng', sx:'gbsct', wl:'gbwls', wa:'gbwls'};

function vlagEmoji(code){
  const deel = LANDSDEEL[code];
  if (deel){
    return '\u{1F3F4}' + [...deel].map(c => String.fromCodePoint(0xE0000 + c.charCodeAt(0))).join('')
           + '\u{E007F}';
  }
  // Noord-Ierland heeft geen eigen vlag-emoji; letters zouden als fout lezen.
  if (code.length !== 2 || code === 'nx') return '';
  return [...code].map(c => String.fromCodePoint(0x1F1E6 + c.charCodeAt(0) - 97)).join('');
}

/* Vlaggen als afbeelding, uit app/vlaggen/ (flag-icons, MIT). Een emoji
   tekent elk systeem anders, en Windows toont er alleen letters. Laadt de
   afbeelding niet, dan valt hij terug op de emoji. */
const VLAGBESTAND = {en: 'gb-eng', sx: 'gb-sct', wa: 'gb-wls', wl: 'gb-wls', nx: 'gb-nir'};
function vlag(a2, klasse = 'vlag-img'){
  if (!a2) return '';
  const code = a2.toLowerCase();
  return `<img class="${klasse}" src="vlaggen/${VLAGBESTAND[code] || code}.svg" alt="${esc(landNaam(code))}"`
       + ` loading="lazy" onerror="this.outerHTML='${vlagEmoji(code)}'">`;
}

function initialen(naam, letters){
  return naam.replace(/^(FC|AFC|SC|Jong|RSC|KAA)\s+/, '')
             .split(/[\s.]+/).map(w => w[0] || '').join('')
             .slice(0, letters).toUpperCase();
}

/* Eén renderer voor alle afbeeldingen. Ontbreekt het bestand of laadt het
   niet, dan komt er een cirkel met initialen in plaats van een kapot icoon. */
function beeld(src, klasse, fallbackKlasse, tekst){
  const terugval = `<div class="${fallbackKlasse}">${tekst}</div>`;
  if (!src) return terugval;
  const escaped = terugval.replace(/"/g, '&quot;');
  return `<img class="${klasse}" src="${src}" alt="" loading="lazy" onerror="this.outerHTML='${escaped}'">`;
}

const logo    = (src, naam, mini) =>
  beeld(src, mini ? 'crest-mini' : 'crest',
        mini ? 'crest-fallback mini' : 'crest-fallback', initialen(naam, 3));

const portret = (src, naam) =>
  beeld(src, 'avatar', 'avatar-fallback', initialen(naam, 2));

/* donker: een logo met donkere inkt, dat de donkere stand omkeert (groundhop.css). */
const compLogo = (src, donker) => src
  ? `<img class="comp-logo${donker ? ' donker' : ''}" src="${src}" alt="" loading="lazy" onerror="this.remove()">`
  : '';
/* Hetzelfde op naam, voor lijsten die alleen de naam van de competitie kennen
   (een duel, de ranglijst op een club of stadion). */
function compLogoVan(naam){
  const c = (window.APP?.comps || []).find(x => x.name === naam);
  return compLogo(c?.logo, c?.donker);
}

/* De kleur van een club, en de tekstkleur die daarop leesbaar is: uit zijn
   logo (clubkleuren.py), via build_app_data.py in APP.kleuren. Zonder kleur
   een neutraal donkergrijs. */
const kleurVan = id => window.APP?.kleuren?.[id] || ['#3a4249', '#ffffff'];

/* De twee helften van het veld. Spelen twee ploegen in bijna dezelfde kleur,
   dan wordt de kant van de uitclub donkerder, of bij een lichte kleur met
   donkere tekst juist lichter. Zo blijf je de middenlijn zien, en wordt de
   tekst erop alleen leesbaarder. */
function helften(h, a){
  const [k1, t1] = kleurVan(h);
  let [k2, t2] = kleurVan(a);
  const rgb = k => [1, 3, 5].map(i => parseInt(k.slice(i, i + 2), 16));
  const A = rgb(k1), B = rgb(k2);
  if (Math.hypot(...A.map((x, i) => x - B[i])) < 70){
    const f = t2 === '#ffffff' ? x => x * 0.68 : x => x + (255 - x) * 0.4;
    k2 = '#' + B.map(x => Math.round(f(x)).toString(16).padStart(2, '0')).join('');
  }
  return `--k1:${k1};--t1:${t1};--k2:${k2};--t2:${t2}`;
}

/* Eén duel groot, als veld van bovenaf: op Home het volgende duel, op de
   wedstrijd het scorebord. h en a: {id, naam, crest, href}. In de middencirkel
   staat de stand, of (tijdstip) de aftraptijd. Met href is het hele veld één
   link (naar Transfermarkt); zonder href leiden de clubs en de competitie elk
   naar hun eigen scherm. */
function veldKaart({h, a, links, rechts, rechtsHref, groot, klein, tijdstip, href}){
  const kant = (c, z) => {
    const tag = !href && c.href ? 'a' : 'span';
    return `<${tag} class="veld-kant ${z}"${tag === 'a' ? ` href="${c.href}"` : ''}>
      <span class="schijf">${logo(c.crest, c.naam)}</span><span class="veld-naam">${esc(c.naam)}</span></${tag}>`;
  };
  const tag = href ? 'a' : 'div';
  return `
    <${tag} class="veld-kaart" style="${helften(h.id, a.id)}"${href ? ` href="${href}" target="_blank" rel="noopener"` : ''}>
      <i class="midden"></i><i class="cirkel"></i><i class="doel l"></i><i class="doel r"></i>
      <span class="veld-top l">${links}</span>
      ${!href && rechtsHref ? `<a class="veld-top r" href="${rechtsHref}">${rechts}</a>` : `<span class="veld-top r">${rechts}</span>`}
      ${kant(h, 'l')}${kant(a, 'r')}
      <span class="veld-bol"><b class="${tijdstip ? 'tijdstip' : 'uitslag'}">${groot}</b>${klein ? `<small>${klein}</small>` : ''}</span>
    </${tag}>`;
}

/* De kop van een club, speler of competitie: het beeld op de middenstip, in
   de kleur van de club. */
function held({kleur, beeld, titel, sub}){
  return `
    <div class="held" style="--k:${kleur[0]};--t:${kleur[1]}">
      <i class="midden"></i><i class="cirkel"></i><span class="held-beeld">${beeld}</span>
      <h2>${titel}</h2>${sub ? `<p>${sub}</p>` : ''}
    </div>`;
}

/* De datum als blokje links in een duelrij. Het jaar staat er alleen bij als
   het niet vanzelf spreekt: bij een duel van langer dan tien maanden geleden. */
function dagVak(iso){
  const d = new Date(iso + 'T12:00:00');
  const ver = Math.abs(Date.now() - d) > 300 * 864e5;
  return `<span class="duel-dag"><b>${d.getDate()}</b><span>${KORT[d.getMonth()]}${
    ver ? ` ’${String(d.getFullYear()).slice(2)}` : ''}</span></span>`;
}

/* De twee ploegen onder elkaar, met hun goals. De winnaar vet; zonder uitslag
   of bij gelijkspel allebei. */
function ploegen(h, a, hs, as){
  const gespeeld = hs != null && as != null;
  const regel = (c, goals, wint) => `
    <span class="duel-ploeg${wint ? ' wint' : ''}">${logo(c.crest, c.naam, true)}<span class="duel-naam">${esc(c.naam)}</span>${
      gespeeld ? `<span class="duel-goals">${goals}</span>` : ''}</span>`;
  return regel(h, hs, !gespeeld || hs >= as) + regel(a, as, !gespeeld || as >= hs);
}

/* Eén duel als rij in een lijst, voor elk scherm hetzelfde. Alleen het
   element en wat er rechts staat mogen verschillen: een link met een pijl,
   of een knop met een keuzebolletje.

   Een wedstrijd die nog gespeeld moet worden heeft geen uitslag; dan blijft
   die kolom leeg in plaats van een verzonnen 0–0 te tonen. Van Transfermarkt
   komt de uitslag als tekst ('2–1', soms met 'n.V.' of 'n.E.' erachter). */
function duel(m, {tag = 'a', attrs = '', eind = '<span class="chev" aria-hidden="true">›</span>'} = {}){
  let hs = m.home_score, as = m.away_score, rest = '';
  const s = hs == null && /^\s*(\d+)\s*[:–-]\s*(\d+)\s*(.*)$/.exec(m.score || '');
  if (s){ hs = +s[1]; as = +s[2]; rest = s[3] && ` · ${esc(s[3])}`; }
  return `
    <${tag} class="duel"${attrs}>
      ${dagVak(m.date)}
      <span class="duel-main">
        ${ploegen({naam: m.home, crest: m.home_crest}, {naam: m.away, crest: m.away_crest}, hs, as)}
        <span class="duel-meta">${comp(m.tournament)}${rest}</span>
      </span>
      <span></span>
      ${eind}
    </${tag}>`;
}

const seizoenLabel = j => `${String(j).slice(2)}/${String(j + 1).slice(2)}`;
const esc = t => String(t ?? '').replace(/[&<>"]/g,
  c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));

/* ── Data ────────────────────────────────────────────────────────────────
   Alles komt uit window.APP (app-data.js) en window.SPELERS (speler-data.js),
   gebouwd door app/build_app_data.py. Opzoeken gebeurt lui, zodat de
   volgorde van de scripttags er niet toe doet. */
let _clubs, _wedstrijden;
function club(id){
  if (!_clubs){ _clubs = {}; (window.APP?.clubs || []).forEach(c => _clubs[c.id] = c); }
  return _clubs[id] || {id, name: '?', crest: null, count: 0};
}
function wedstrijd(id){
  if (!_wedstrijden){ _wedstrijden = {}; (window.APP?.matches || []).forEach(m => _wedstrijden[m.id] = m); }
  return _wedstrijden[id];
}
const stadion = key => (window.APP?.venues || []).find(v => v.key === key);

const wedstrijdHref = id  => `wedstrijddetail.html#id=${id}`;
const stadionHref   = key => `stadiondetail.html#v=${encodeURIComponent(key)}`;
const spelerHref    = id  => `speler.html#id=${id}`;
const clubHref      = id  => `club.html#id=${id}`;
const compHref      = naam => `competitie.html#t=${encodeURIComponent(naam)}`;
// Het clublogo op Transfermarkt, voor een club die je nog nooit zag.
const tmWapen       = id  => `https://img.a.transfermarkt.technology/wappen/normquad/${id}.png`;
const albumHref     = id  => `album.html#id=${encodeURIComponent(id)}`;

/* Een wedstrijd uit APP in de vorm die duel() leest. */
function alsDuel(m){
  const h = club(m.hid), a = club(m.aid);
  return {date: m.date, tournament: m.t, home: h.name, away: a.name,
          home_crest: h.crest, away_crest: a.crest, home_score: m.hs, away_score: m.as};
}
const duelLink = m => duel(alsDuel(m), {attrs: ` href="${wedstrijdHref(m.id)}"`});

/* ── Gepland ──────────────────────────────────────────────────────────────
   De duels in je selectie die nog gespeeld moeten worden (APP.gepland, van
   build_app_data.py), het eerste bovenaan. Een duel van gisteren, of een dat
   al opgehaald is, valt weg: dat staat dan bij je gespeelde duels. Een tik
   opent het duel op Transfermarkt; hier heeft het nog geen eigen pagina. */
const tmDuel = id => `https://www.transfermarkt.nl/spielbericht/index/spielbericht/${id}`;
function isoVandaag(){
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
function gepland(){
  const vandaag = isoVandaag();
  return (window.APP?.gepland || []).filter(g => g.date >= vandaag && !wedstrijd(g.id));
}
/* 'vandaag', 'morgen', 'over 5 dagen'. */
function overHoeLang(iso){
  const dagen = Math.round((new Date(iso + 'T12:00:00') - new Date(isoVandaag() + 'T12:00:00')) / 864e5);
  return dagen <= 0 ? 'vandaag' : dagen === 1 ? 'morgen' : dagen === 2 ? 'overmorgen' : `over ${dagen} dagen`;
}
/* Nog nooit geweest, of al zo vaak: dezelfde woorden als In de buurt. */
function grondTag(n){
  if (n == null) return '';
  return n ? `<span class="tag-gezien">✓ ${n}×</span>` : '<span class="tag-nieuw">nieuw</span>';
}
function geplandRij(g){
  // Met het stadion erbij zegt het logo van de competitie genoeg.
  const waar = g.comp
    ? `<span title="${esc(comp(g.comp))}">${compLogo(g.logo, g.donker)}</span>${esc(g.st || comp(g.comp))}`
    : esc(g.st || '');
  return `
    <a class="duel" href="${tmDuel(g.id)}" target="_blank" rel="noopener">
      ${dagVak(g.date)}
      <span class="duel-main">
        ${ploegen(g.h, g.a)}
        <span class="duel-meta">${waar}</span>
      </span>
      <span class="duel-rechts">${g.t ? `<span class="duel-tijd">${g.t}</span>` : ''}${grondTag(g.n)}</span>
      <span class="chev" aria-hidden="true">›</span>
    </a>`;
}

/* De achternaam, met tussenvoegsel: 'Luuk de Jong' wordt 'de Jong'. */
function achternaam(naam){
  const w = String(naam || '?').split(' ');
  let i = w.length - 1;
  while (i > 0 && /^[a-z]/.test(w[i - 1])) i--;
  return w.slice(i).join(' ');
}

/* De goals op een lijn van 0 tot 90 minuten (120 na verlenging). Een naam
   past alleen als de vorige goal aan die kant ver genoeg weg is; anders staat
   alleen de minuut erbij, of niets. */
function goalLijn(m){
  const goals = m.goals.filter(g => g.min != null);
  if (!goals.length) return '';
  const h = club(m.hid);
  const eind = Math.max(...goals.map(g => g.min)) > 95 ? 120 : 90;
  // Per kant: waar het vorige label staat en hoe breed het half is (in % van
  // de lijn), zodat een minuut niet over een naam ervoor heen valt.
  const vorige = {boven: {x: -99, half: 0}, onder: {x: -99, half: 0}};
  let thuis = 0, uit = 0;
  const punten = goals.map(g => {
    const kant = g.team === h.name ? 'boven' : 'onder';
    if (kant === 'boven') thuis++; else uit++;
    const x = Math.min(100, (Math.min(g.min, eind) + Math.min(g.add || 0, 5) * 0.2) / eind * 100);
    const min = `${g.min}${g.add ? '+' + g.add : ''}'`;
    const gat = x - vorige[kant].x - vorige[kant].half;
    const label = gat >= 12 ? `${esc(achternaam(g.p))} ${min}` : gat >= 4.5 ? min : '';
    if (label) vorige[kant] = {x, half: label === min ? 4.5 : 12};
    const plek = x < 10 ? ' links' : x > 90 ? ' rechts' : '';
    const stip = '<span class="stip"></span>', tekst = label ? `<b>${label}</b>` : '';
    return `<div class="gp ${kant}${plek}" style="left:${x.toFixed(1)}%;--t:${(x / 50).toFixed(2)}s"
      data-stand="${thuis}–${uit}">${kant === 'boven' ? tekst + stip : stip + tekst}</div>`;
  }).join('');
  const rust = `<div class="rustlijn" style="left:${(45 / eind * 100).toFixed(1)}%"></div>`
    + (eind === 120 ? '<div class="rustlijn" style="left:75%"></div>' : '');
  const lezen = goals.map(g => `${g.p} ${g.min}e minuut`).join(', ');
  return `<div class="tijd" role="img" aria-label="Goals: ${esc(lezen)}">
    <div class="lijn"></div><div class="loop"></div>${rust}${punten}</div>`;
}

/* Een chiprij die niet op één regel past, schuift. Na opnieuw tekenen staat
   hij weer waar hij stond (vorige), met de gekozen chip in beeld; een
   vervaagde rand wijst aan aan welke kant er nog meer staat. */
function schuifrij(rij, vorige = 0){
  if (!rij) return;
  rij.scrollLeft = vorige;
  const knop = rij.querySelector('[aria-pressed="true"]');
  if (knop){
    const l = knop.offsetLeft, r = l + knop.offsetWidth, marge = 40;
    if (l - marge < rij.scrollLeft) rij.scrollLeft = l - marge;
    else if (r + marge > rij.scrollLeft + rij.clientWidth) rij.scrollLeft = r + marge - rij.clientWidth;
  }
  const rand = () => {
    rij.classList.toggle('meer-links', rij.scrollLeft > 1);
    rij.classList.toggle('meer-rechts', rij.scrollLeft + rij.clientWidth < rij.scrollWidth - 1);
  };
  rand();
  rij.addEventListener('scroll', rand, {passive: true});
}

/* Parameters staan achter de # en niet achter de ?: een statische host kan
   een querystring weggooien, een hash nooit. */
const param = naam => new URLSearchParams(location.hash.slice(1)).get(naam);

/* ── Navigatie ─────────────────────────────────────────────────────────── */
const TABS = [
  ['home',    'index.html',   'Home',    '<path d="M3 10.5 12 3l9 7.5V21H3z"/>'],
  ['duels',   'duels.html',   'Duels',   '<circle cx="12" cy="12" r="9"/><path d="M12 3v18M3 12h18"/>'],
  ['grounds', 'grounds.html', 'Grounds', '<path d="M12 21s7-5.5 7-11a7 7 0 1 0-14 0c0 5.5 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>'],
  ['spelers', 'spelers.html', 'Spelers', '<circle cx="12" cy="8" r="3.5"/><path d="M5 20c0-3.5 3-6 7-6s7 2.5 7 6"/>'],
  ['meer',    'meer.html',    'Meer',    '<circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/>'],
];

/* Op een breed scherm is de tabbalk een zijbalk (groundhop.css), en daar is
   plaats voor meer: het merk bovenaan, de schermen die op een telefoon onder
   Meer zitten, en Toevoegen als knop onderaan. Op een telefoon blijven die
   verborgen en is het de gewone tabbalk. */
const ZIJ = [
  ['collecties.html', 'Collecties', '<path d="M4 4h6.5v6.5H4zM13.5 4H20v6.5h-6.5zM4 13.5h6.5V20H4zM13.5 13.5H20V20h-6.5z"/>'],
  ['nieuwtjes.html',  'Nieuwtjes',  '<path d="M12 3.2l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.5l-5.2 2.7 1-5.8-4.2-4.1 5.8-.8z"/>'],
  ['buurt.html',      'In de buurt', '<circle cx="12" cy="12" r="8.5"/><path d="m15.6 8.4-2.1 5.1-5.1 2.1 2.1-5.1z"/>'],
];
const MERK_SVG = `<svg class="zij-teken" viewBox="0 0 32 32" aria-hidden="true">
  <rect width="32" height="32" rx="9"/><path d="M16 4v24"/><circle cx="16" cy="16" r="6"/></svg>`;

/* Een detailscherm dat onder meer dan één tab hangt (een club zie je vanaf
   Home, Meer en elke wedstrijd) houdt de tab actief waar je vandaan kwam,
   zoals op iOS. Zonder geheugen valt het terug op de tab die je meegeeft. */
function tabbalk(actief, vanHerkomst){
  try {
    if (vanHerkomst) actief = sessionStorage.getItem('gh-tab') || actief;
    else sessionStorage.setItem('gh-tab', actief);
  } catch {}
  const i = TABS.findIndex(([k]) => k === actief);
  const hier = location.pathname.split('/').pop() || 'index.html';
  const balk = document.querySelector('.tabbar');
  // Staat dit scherm zelf in de zijbalk, dan wijst de zijbalk het daar aan
  // en niet bij Meer.
  balk.classList.toggle('zij-hier', hier === 'toevoegen.html' || ZIJ.some(([href]) => href === hier));
  const huidig = href => href === hier ? ' aria-current="page"' : '';
  balk.innerHTML = `
    <a class="zij-merk" href="index.html" aria-label="GroundHop">${MERK_SVG}<span><b>Ground</b>Hop</span></a>
    <div class="tabs">${
      (i >= 0 ? `<span class="tab-lens" style="--i:${i}" aria-hidden="true"></span>` : '')
      + TABS.map(([k, href, label, svg]) =>
      `<a href="${href}"${k === actief ? ' aria-current="page"' : ''}>
         <svg viewBox="0 0 24 24" aria-hidden="true">${svg}</svg>${label}</a>`).join('')}
    </div>
    <div class="zij-extra">
      <span class="zij-kop">Ontdek</span>
      ${ZIJ.map(([href, label, svg]) => `<a href="${href}"${huidig(href)}>
         <svg viewBox="0 0 24 24" aria-hidden="true">${svg}</svg><span>${label}</span></a>`).join('')}
    </div>
    <a class="zij-knop" href="toevoegen.html"${huidig('toevoegen.html')} title="Wedstrijd toevoegen">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg><span>Wedstrijd toevoegen</span></a>`;
}

/* De terugknop noemt het scherm waar je vandaan kwam, zoals op iOS. Is dat
   niet te achterhalen — een gedeelde link, een nieuw tabblad — dan wijst hij
   naar de lijst waar dit scherm onder valt. */
const TITELS = {
  'index.html': 'Home', 'duels.html': 'Duels', 'grounds.html': 'Grounds',
  'spelers.html': 'Spelers', 'meer.html': 'Meer', 'wedstrijddetail.html': 'Wedstrijd',
  'stadiondetail.html': 'Stadion', 'speler.html': 'Speler', 'toevoegen.html': 'Toevoegen',
  'club.html': 'Club', 'competitie.html': 'Competitie',
  'collecties.html': 'Collecties', 'album.html': 'Album', 'nieuwtjes.html': 'Nieuwtjes',
  'buurt.html': 'In de buurt',
};

function vorigeScherm(){
  try {
    const r = new URL(document.referrer);
    if (r.origin !== location.origin) return null;
    const bestand = r.pathname.split('/').pop() || 'index.html';
    return TITELS[bestand] ? bestand : null;
  } catch { return null; }
}

function terugknop(label, href){
  const vorige = vorigeScherm();
  return `
    <a class="back" href="${href}" data-terug="${vorige ? 1 : ''}">
      <svg width="11" height="18" viewBox="0 0 11 18" fill="none" stroke="currentColor"
           stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M9.5 1.5 2 9l7.5 7.5"/></svg>
      <span>${vorige ? TITELS[vorige] : label}</span>
    </a>`;
}

document.addEventListener('click', e => {
  const a = e.target.closest('[data-terug="1"]');
  if (a && history.length > 1){ e.preventDefault(); history.back(); }
});

/* ── Seizoensreeks ─────────────────────────────────────────────────────────
   Eén reeks, één kleur, geen legenda. Lege seizoenen staan als nul in de
   reeks: overslaan maakt van een onderbreking een doorlopende lijn. Alleen
   de hoogste staaf krijgt een zichtbaar getal; elke staaf draagt zijn waarde
   in de aria-tekst. uiteinden: alleen het eerste en laatste seizoen benoemd,
   voor de smalle grafiek op Home. */
function seizoensreeks(datums, {uiteinden = false} = {}){
  const telling = {};
  datums.forEach(d => { const j = seizoenVan(d); telling[j] = (telling[j] || 0) + 1; });
  const jaren = Object.keys(telling).map(Number);
  if (jaren.length < 2) return null;
  const rijen = [];
  for (let j = Math.min(...jaren); j <= Math.max(...jaren); j++){
    rijen.push({name: seizoenLabel(j), value: telling[j] || 0});
  }
  const max = Math.max(...rijen.map(r => r.value));
  const leeg = rijen.filter(r => !r.value).length;
  // Een label past onder een staaf tot een seizoen of negen. Daarboven krijgt
  // elke zoveelste er een, geteld vanaf het laatste seizoen zodat het meest
  // recente altijd benoemd is.
  const stap = Math.ceil(rijen.length / 8);
  const toonLabel = i => (rijen.length - 1 - i) % stap === 0;
  const as = uiteinden
    ? `<div class="bar-axis uiteinden"><span>${rijen[0].name}</span><span>${rijen.at(-1).name}</span></div>`
    : `<div class="bar-axis">${rijen.map((b, i) => `<span>${toonLabel(i) ? b.name : ''}</span>`).join('')}</div>`;
  return {rijen, leeg, html: `
    <div class="chart">
      <div class="bars" role="img"
           aria-label="Duels per seizoen: ${rijen.map(b => `${b.name} ${b.value}`).join(', ')}">
        ${rijen.map((b, i) => `
          <div title="${b.name}: ${b.value} duels" style="--i:${i}">
            <div class="bar-top num">${b.value === max ? b.value : ''}</div>
            <div class="bar-fill${b.value ? '' : ' leeg'}"
                 style="height:${b.value ? Math.max(4, b.value / max * 100) : 2}%;--i:${i}"></div>
          </div>`).join('')}
      </div>
      ${as}
    </div>`};
}

function seizoenVan(iso){
  const j = +iso.slice(0, 4), m = +iso.slice(5, 7);
  return m >= 7 ? j : j - 1;
}

/* Een lijst met een verhoudingsbalkje eronder. */
function ranglijst(rijen){
  if (!rijen.length) return '';
  const max = Math.max(...rijen.map(r => r.count));
  return `<div class="rank">${rijen.map(r => `
    <${r.href ? `a href="${r.href}"` : 'div'} class="rank-item">
      <div class="rank-row">
        ${r.beeld || ''}
        <span class="naam">${r.name}</span>
        <span class="aantal num">${r.count}×</span>
      </div>
      <div class="rank-bar"><i style="width:${r.count / max * 100}%"></i></div>
    </${r.href ? 'a' : 'div'}>`).join('')}</div>`;
}

function zonderData(bestand){
  return `<div class="card"><div class="note" style="border-top:0">Geen data gevonden.
    GroundHop bouwt die bij het starten (<code>app/build_app_data.py</code>). Herstart
    GroundHop en open ${bestand} daarna opnieuw.</div></div>`;
}

/* Diakrieten weg en alleen letters en cijfers, zodat 'munchen' München vindt
   en 'goahead' Go Ahead Eagles. */
const plat = t => String(t || '').toLowerCase().normalize('NFD')
  .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]/g, '');

/* Het zoekveld in de bovenbalk: zoekt terwijl je typt, wist met ✕ of Esc. */
function koppelZoekveld(bijInvoer){
  const veld = document.getElementById('zoek'), wis = document.getElementById('wis');
  veld.addEventListener('input', () => { wis.hidden = !veld.value; bijInvoer(veld.value.trim()); });
  wis.addEventListener('click', () => {
    veld.value = ''; wis.hidden = true; veld.focus(); bijInvoer('');
  });
  veld.addEventListener('keydown', e => { if (e.key === 'Escape') wis.click(); });
}

const POSITIE = {G: 'Keeper', D: 'Verdediger', M: 'Middenvelder', F: 'Aanvaller'};

function leeftijd(dob, op){
  if (!dob) return null;
  const a = new Date(dob + 'T12:00:00'), b = op ? new Date(op + 'T12:00:00') : new Date();
  let j = b.getFullYear() - a.getFullYear();
  if (b.getMonth() < a.getMonth() || (b.getMonth() === a.getMonth() && b.getDate() < a.getDate())) j--;
  return j;
}

const clubOpNaam = naam => (window.APP?.clubs || []).find(c => c.name === naam);

/* ── Collecties ──────────────────────────────────────────────────────────
   Landnamen komen van de browser zelf (Intl.DisplayNames), in het Nederlands.
   Transfermarkt heeft eigen codes voor de Britse landsdelen en Kosovo. */
const LANDNAAM = {en: 'Engeland', sx: 'Schotland', wa: 'Wales', wl: 'Wales', nx: 'Noord-Ierland', xk: 'Kosovo'};
let _regio;
function landNaam(code){
  if (LANDNAAM[code]) return LANDNAAM[code];
  try {
    _regio ||= new Intl.DisplayNames(['nl'], {type: 'region'});
    return _regio.of(code.toUpperCase()) || code.toUpperCase();
  } catch { return code.toUpperCase(); }
}

/* Een meter: hoeveel van het album je al hebt. Groen op een lichtere baan van
   hetzelfde groen; het getal ernaast staat in tekstkleur. */
function meter(gezien, totaal){
  const pct = totaal ? Math.round(gezien / totaal * 100) : 0;
  return `<div class="meter" role="img" aria-label="${gezien} van ${totaal}"><i style="width:${pct}%"></i></div>`;
}

const albums = () => window.APP?.albums || [];
const album  = id => albums().find(a => a.id === id);
const albumNaam = a => a.soort === 'landen' ? `Spelers uit ${a.titel}` : `${a.titel} · ${a.groep}`;

/* Een bedrag zoals Transfermarkt het schrijft: € 15 mln, € 7,5 mln, € 450.000. */
function euro(n){
  if (n == null) return '—';
  if (n >= 1e6){
    const m = n / 1e6;
    return `€ ${m.toLocaleString('nl-NL', {maximumFractionDigits: m < 10 ? 1 : 0})} mln`;
  }
  return `€ ${n.toLocaleString('nl-NL')}`;
}

/* ── Terugkomen ──────────────────────────────────────────────────────────
   Wanneer je GroundHop op dit apparaat het laatst gebruikte. Elk scherm
   schrijft het bij openen en bij weggaan; Home leest wat er vóór dit bezoek
   stond, voor de intro na een lange afwezigheid. 0 betekent: nog nooit. Is
   er geen opslag, dan telt het als net gebruikt, zodat de intro niet bij
   elk bezoek speelt. */
function laatstGebruikt(){
  try { return Number(localStorage.getItem('gh-laatst')) || 0; } catch { return Date.now(); }
}
function gebruiktNu(){
  try { localStorage.setItem('gh-laatst', String(Date.now())); } catch {}
}
const VORIG_GEBRUIK = laatstGebruikt();
gebruiktNu();
document.addEventListener('visibilitychange', () => { if (document.hidden) gebruiktNu(); });


/* ── Beweging ────────────────────────────────────────────────────────────
   Wat in groundhop.css niet alleen kan: een teller die van het ene getal
   naar het andere rolt, het vlak van een keuzeschakelaar dat meeschuift,
   balken die pas groeien als ze in beeld komen, en verversen door Home
   omlaag te trekken. Met 'Verminder beweging' aan doet dit allemaal niets. */
const RUSTIG = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* Een getal dat van van naar naar rolt. Elk cijfer dat verandert wordt een
   strookje van het oude naar het nieuwe cijfer, altijd omhoog, zoals een
   teller in een stadion; cijfers die gelijk blijven staan stil. */
function rol(van, naar){
  const a = getal(van), b = getal(naar);
  const lengte = Math.max(a.length, b.length);
  const oud = a.padStart(lengte, ' '), nieuw = b.padStart(lengte, ' ');
  return `<span class="rol" aria-label="${b}">${[...nieuw].map((c, i) => {
    const o = oud[i];
    if (o === c) return `<span aria-hidden="true">${c}</span>`;
    let stappen = [o];
    if (/\d/.test(o) && /\d/.test(c)){
      for (let d = +o; d !== +c; ) { d = (d + 1) % 10; stappen.push(String(d)); }
    } else stappen.push(c);
    return `<span class="cijfer" aria-hidden="true"><i style="--n:${stappen.length - 1}">${
      stappen.map(x => `<span>${x === ' ' ? '&nbsp;' : x}</span>`).join('')}</i></span>`;
  }).join('')}</span>`;
}

/* Een korte melding bovenaan, die vanzelf weer gaat. */
const VINKJE = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10.5l4 4 8-9"/></svg>';
function toonMelding(html, ms = 2600){
  let t = document.querySelector('.gh-toast');
  if (!t){
    t = document.createElement('div');
    t.className = 'gh-toast'; t.setAttribute('role', 'status');
    document.body.append(t);
  }
  t.innerHTML = VINKJE + html;
  requestAnimationFrame(() => t.classList.add('zien'));
  clearTimeout(toonMelding.t);
  toonMelding.t = setTimeout(() => t.classList.remove('zien'), ms);
}

/* Balken, ranglijsten en meters groeien pas als ze in beeld komen. De klasse
   'kijkt' op <html> zet ze op pauze tot dan; zonder dit script staat die er
   niet en groeien ze meteen. */
if (!RUSTIG && 'IntersectionObserver' in window){
  document.documentElement.classList.add('kijkt');
  const kijker = new IntersectionObserver(items => items.forEach(x => {
    if (x.isIntersecting){ x.target.classList.add('in-beeld'); kijker.unobserve(x.target); }
  }), {rootMargin: '0px 0px -8% 0px'});
  const zoek = wortel => wortel.querySelectorAll?.('.chart, .rank, .meter').forEach(el => {
    if (!el.classList.contains('in-beeld')) kijker.observe(el);
  });
  new MutationObserver(lijst => lijst.forEach(m => m.addedNodes.forEach(n => {
    if (n.nodeType !== 1) return;
    if (n.matches('.chart, .rank, .meter')) kijker.observe(n);
    zoek(n);
  }))).observe(document.documentElement, {childList: true, subtree: true});
  document.addEventListener('DOMContentLoaded', () => zoek(document));
  zoek(document);
}

/* Een keuzeschakelaar wordt bij elke keuze opnieuw getekend. Onthoud waar het
   zwarte vlak stond, en laat een los vlak van daar naar de nieuwe keuze
   schuiven zodra het scherm opnieuw getekend is. */
const groepSleutel = g => (g.getAttribute('aria-label') || '') + '|'
  + [...g.querySelectorAll('button')].map(b => b.textContent.trim()).join('|');
document.addEventListener('click', e => {
  if (RUSTIG) return;
  const knop = e.target.closest('.seg button, .chips button');
  if (!knop) return;
  const groep = knop.parentElement, oud = groep.querySelector('[aria-pressed="true"]');
  if (!oud || oud === knop) return;
  const g = groep.getBoundingClientRect(), o = oud.getBoundingClientRect();
  const van = {sleutel: groepSleutel(groep), links: o.left - g.left + groep.scrollLeft, breed: o.width};
  requestAnimationFrame(() => {
    const nieuw = [...document.querySelectorAll('.seg, .chips')].find(x => groepSleutel(x) === van.sleutel);
    const keuze = nieuw && nieuw.querySelector('[aria-pressed="true"]');
    if (!keuze) return;
    const g2 = nieuw.getBoundingClientRect(), k = keuze.getBoundingClientRect();
    const links = k.left - g2.left + nieuw.scrollLeft;
    const pil = document.createElement('i');
    pil.className = 'seg-pil';
    pil.style.cssText = `left:${links}px; width:${k.width}px;`;
    nieuw.classList.add('pil-loopt');
    nieuw.prepend(pil);
    const anim = pil.animate([
      {transform: `translateX(${van.links - links}px)`, width: `${van.breed}px`},
      {transform: 'none', width: `${k.width}px`},
    ], {duration: 280, easing: 'cubic-bezier(.2,.8,.2,1)'});
    const klaar = () => { pil.remove(); nieuw.classList.remove('pil-loopt'); };
    anim.onfinish = klaar; anim.oncancel = klaar;
  });
}, true);

/* ── Desktop: metselwerk ─────────────────────────────────────────────────
   Op een breed scherm staan de kaarten in kolommen naast elkaar
   (groundhop.css, .metsel). Een gewoon raster maakt elke rij zo hoog als zijn
   hoogste kaart, zodat er onder een korte kaart een gat valt. Hier krijgt
   elke kaart zoveel rijtjes van 4 pixels als hij hoog is: de volgende kaart in
   die kolom sluit er dan direct onder aan, als stenen in een muur. Groeit een
   kaart (een keuze, een plaatje dat laadt), dan schuift de kolom mee.

   Alleen de breedte bepaalt of het raster aan staat; dit script zet de
   hoogtes altijd. In de stapel van een telefoon doen die niets. Een scherm
   met een eigen indeling (Home) zet data-indeling="eigen" op main. */
const DESKTOP = matchMedia('(min-width: 900px) and (min-height: 500px)');
const METSEL_RIJ = 4;

function metselwerk(vak){
  if (!vak || vak._metsel || !('ResizeObserver' in window)) return;
  vak._metsel = true;
  vak.classList.add('metsel');
  const zet = (el, hoog) => {
    const tussen = parseFloat(getComputedStyle(vak).columnGap) || 0;
    el.style.gridRowEnd = hoog ? `span ${Math.ceil((hoog + tussen) / METSEL_RIJ)}` : 'span 1';
  };
  const kijker = new ResizeObserver(items => items.forEach(x =>
    zet(x.target, x.borderBoxSize?.[0]?.blockSize ?? x.target.offsetHeight)));
  // Een kaart die breder of smaller wordt (een ander venster, een andere
  // tussenruimte) meldt zich ook: dan rekent hij opnieuw.
  new MutationObserver(lijst => lijst.forEach(m => {
    m.removedNodes.forEach(n => n.nodeType === 1 && kijker.unobserve(n));
    m.addedNodes.forEach(n => n.nodeType === 1 && kijker.observe(n));
  })).observe(vak, {childList: true});
  [...vak.children].forEach(el => kijker.observe(el));
}
{
  const main = document.querySelector('main');
  const start = m => { if (m && m.dataset.indeling !== 'eigen') metselwerk(m); };
  if (main) start(main);
  else document.addEventListener('DOMContentLoaded', () => start(document.querySelector('main')));
}

/* ── Verversen ───────────────────────────────────────────────────────────
   Op het beginscherm heeft de app geen browser om te verversen. Trek een
   scherm omlaag: de bal uit de intro komt mee, hopt terwijl de pagina
   opnieuw laadt, en daarna zegt een melding (of op Home de pop-up) wat er
   nieuw is. */
const BAL_SVG = `<svg class="gh-bal" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="9"/>
  <path d="M10 6.2 13.61 8.83 12.23 13.07H7.77L6.39 8.83z"/>
  <path d="M10 6.2V1M13.61 8.83l4.95-1.61M12.23 13.07l3.06 4.21M7.77 13.07l-3.06 4.21M6.39 8.83l-4.95-1.61"/></svg>`;
let VERVERST = false;
try {
  const t = Number(sessionStorage.getItem('gh-ververst'));
  VERVERST = t > 0 && Date.now() - t < 20000;
  sessionStorage.removeItem('gh-ververst');
} catch {}

function trekOmTeVerversen(){
  const main = document.querySelector('main');
  if (!main || !('ontouchstart' in window)) return;
  const bal = document.createElement('div');
  bal.className = 'ververs';
  bal.innerHTML = BAL_SVG;
  document.body.append(bal);
  const DREMPEL = 72, MAX = 110;
  let start = null, afstand = 0, bezig = false;
  const zet = y => {
    main.style.transform = y ? `translateY(${y}px)` : '';
    bal.style.opacity = Math.min(1, y / DREMPEL);
    bal.style.transform = `scale(${0.5 + Math.min(1, y / DREMPEL) / 2}) rotate(${y * 4}deg)`;
  };
  main.addEventListener('touchstart', e => {
    start = !bezig && main.scrollTop <= 0 && e.touches.length === 1 ? e.touches[0].clientY : null;
    afstand = 0;
    main.classList.remove('veert');
  }, {passive: true});
  main.addEventListener('touchmove', e => {
    if (start == null) return;
    const dy = e.touches[0].clientY - start;
    if (dy <= 0){ zet(0); afstand = 0; return; }
    e.preventDefault();
    afstand = Math.min(MAX, dy * 0.5);
    zet(afstand);
  }, {passive: false});
  main.addEventListener('touchend', () => {
    if (start == null) return;
    start = null;
    main.classList.add('veert');
    if (afstand >= DREMPEL){
      bezig = true;
      zet(DREMPEL * 0.8);
      bal.style.transform = '';
      bal.classList.add('hopt');
      try { sessionStorage.setItem('gh-ververst', String(Date.now())); } catch {}
      setTimeout(() => location.reload(), 650);
    } else zet(0);
  });
}
