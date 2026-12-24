// Verbinding tussen tv en telefoons.
//
// De tv en elke telefoon praten via openbare MQTT-servers. Ze gebruiken er een
// paar tegelijk: valt er een uit, dan loopt het spel door op de andere. Berichten zijn
// versleuteld met de spelcode en dubbele berichten worden genegeerd.

window.Net = (() => {
  const lokaal = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
  const eigen = lokaal && new URLSearchParams(location.search).get('ws');
  const SERVERS = eigen ? eigen.split(',') : [
    'wss://mqtt.eclipseprojects.io:443/mqtt',
    'wss://broker.hivemq.com:8884/mqtt',
    'wss://broker.emqx.io:8084/mqtt',
    'wss://test.mosquitto.org:8081/mqtt'
  ];
  const enc = new TextEncoder(), dec = new TextDecoder();
  const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
  const naarB64 = b => { let s = ''; for (const x of b) s += String.fromCharCode(x); return btoa(s); };
  const vanB64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const willekeurig = n => hex(crypto.getRandomValues(new Uint8Array(n)));

  async function verbind(code, rol, bijBericht, bijStatus) {
    const zaad = await crypto.subtle.digest('SHA-256', enc.encode('kerstquiz-2026/' + code));
    const kamer = hex(await crypto.subtle.digest('SHA-256', enc.encode('kamer/' + code))).slice(0, 20);
    const sleutel = await crypto.subtle.importKey('raw', zaad, 'AES-GCM', false, ['encrypt', 'decrypt']);
    const naarTv = `kq26/${kamer}/s`, vanTv = `kq26/${kamer}/t`;
    const uit = rol === 'tv' ? vanTv : naarTv, inn = rol === 'tv' ? naarTv : vanTv;
    const gezien = new Set();
    const clients = SERVERS.map(url => {
      const c = mqtt.connect(url, {
        clientId: 'kq' + willekeurig(8), keepalive: 20, reconnectPeriod: 1500, connectTimeout: 7000, clean: true
      });
      c.on('connect', () => { c.subscribe(inn); status(); });
      c.on('close', status);
      c.on('error', () => {});
      c.on('message', (_, ruw) => ontvang(ruw.toString(), true));
      return c;
    });
    async function ontvang(tekst, gewoon) {
        try {
          const b = vanB64(tekst);
          if (b.length < 20) return;
          const klaar = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b.slice(0, 12) }, sleutel, b.slice(12));
          const m = JSON.parse(dec.decode(klaar));
          if (gewoon) gehoord = Date.now();
          if (gezien.has(m.i)) return;
          gezien.add(m.i);
          if (gezien.size > 3000) gezien.delete(gezien.values().next().value);
          bijBericht(m.d);
        } catch (e) { /* bericht van iemand anders of beschadigd: overslaan */ }
    }
    // Reservelijn via de eigen website. De tv houdt die altijd open; een telefoon
    // gebruikt hem alleen als de gewone lijnen niets opleveren.
    let gehoord = Date.now(), httpOk = 0, laatsteStand = null, bezig = false;
    const reserve = () => rol === 'tv' || !clients.some(c => c.connected) || Date.now() - gehoord > 6000;
    async function http(bericht) {
      try {
        const r = await fetch('/api/kerst', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(rol === 'tv' ? { k: kamer, tv: 1, t: laatsteStand || undefined } : { k: kamer, s: bericht }) });
        if (!r.ok) return;
        const was = Date.now() - httpOk < 5000; httpOk = Date.now(); if (!was) status();
        for (const m of (await r.json()).m) ontvang(m);
      } catch (e) { /* geen internet: volgende keer beter */ }
    }
    setInterval(async () => { if (bezig || !reserve()) return; bezig = true; await http(); bezig = false; }, 900);
    setInterval(status, 4000);
    function status() { bijStatus(clients.filter(c => c.connected).length + (Date.now() - httpOk < 5000 ? 1 : 0), clients.length + 1); }
    return {
      async stuur(d, bewaar) {
        const iv = crypto.getRandomValues(new Uint8Array(12));
        const ct = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, sleutel, enc.encode(JSON.stringify({ i: willekeurig(6), d }))));
        const b = new Uint8Array(12 + ct.length); b.set(iv); b.set(ct, 12);
        const s = naarB64(b);
        for (const c of clients) if (c.connected) c.publish(uit, s, { qos: 0, retain: !!bewaar });
        if (rol === 'tv') laatsteStand = s; else if (reserve()) http(s);
      },
      wis() { for (const c of clients) if (c.connected) c.publish(uit, '', { retain: true }); },
      wakker() { for (const c of clients) if (!c.connected) c.reconnect(); },
      aantal: () => clients.filter(c => c.connected).length
    };
  }
  return { verbind, willekeurig };
})();

// Gedeelde hulpjes
window.esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// Elke speler is een kerstbal: 15 kleuren met elk een eigen patroon.
window.BALLEN = [
  ['#d7263d', '#ffd9a0', 'streep'], ['#f2b632', '#8a3b12', 'ster'], ['#4fb3bf', '#0b3a44', 'golf'],
  ['#f7f3e8', '#d7263d', 'streep'], ['#8c5bd6', '#f4e4ff', 'stip'], ['#ff7a3d', '#fff1cf', 'ruit'],
  ['#2f6fde', '#dcebff', 'ster'], ['#f59ac1', '#8b1e4f', 'golf'], ['#9bd14b', '#24510f', 'stip'],
  ['#7b2d3b', '#f2b632', 'ruit'], ['#c9d3da', '#2b4a63', 'golf'], ['#1fa187', '#eafff5', 'streep'],
  ['#ffd94a', '#1d5fae', 'stip'], ['#b5532a', '#ffe7c7', 'ster'], ['#e64fb0', '#ffffff', 'ruit'],
  ['#355c4d', '#ffdf8f', 'stip'], ['#5ad1ff', '#7a1431', 'ruit'], ['#ffffff', '#1b7f4b', 'ster']
];
window.bal = (k, klasse = '') => {
  const [a, b, p] = BALLEN[(k | 0) % BALLEN.length];
  const vorm = {
    streep: `<path d="M8 44h84v7H8zM6 57h88v7H6z" fill="${b}"/>`,
    ster: `<path d="M50 34l5.6 13 14 1.200-10.700 9.200 3.300 13.700L50 63.800l-12.200 7.300 3.300-13.700-10.700-9.200 14-1.200z" fill="${b}"/>`,
    golf: `<path d="M5 50q11-12 22.500 0t22.500 0 22.500 0T95 50v9q-11 12-22.500 0T50 59t-22.500 0T5 59z" fill="${b}"/>`,
    stip: `<g fill="${b}"><circle cx="30" cy="45" r="5.500"/><circle cx="50" cy="38" r="5.500"/><circle cx="70" cy="45" r="5.500"/><circle cx="38" cy="64" r="5.500"/><circle cx="62" cy="64" r="5.500"/><circle cx="50" cy="80" r="5"/></g>`,
    ruit: `<path d="M20 54l10-14 10 14-10 14zM40 54l10-14 10 14-10 14zM60 54l10-14 10 14-10 14z" fill="${b}"/>`
  }[p];
  return `<svg class="bal ${klasse}" viewBox="0 0 100 108" aria-hidden="true"><path d="M50 2a7 7 0 0 1 7 7v4H43V9a7 7 0 0 1 7-7z" fill="none" stroke="#f2b632" stroke-width="3"/><path d="M40 11h20v9H40z" fill="#e0a21e"/><clipPath id="b${k}"><circle cx="50" cy="60" r="42"/></clipPath><g clip-path="url(#b${k})"><circle cx="50" cy="60" r="42" fill="${a}"/>${vorm}<path d="M50 102a42 42 0 0 0 36-63 46 46 0 0 1-60 55 42 42 0 0 0 24 8z" fill="#000" opacity=".16"/></g><ellipse cx="34" cy="39" rx="9" ry="6" fill="#fff" opacity=".65" transform="rotate(-38 34 39)"/></svg>`;
};

// Vaste willekeur: elke telefoon krijgt dezelfde puzzel.
window.zaadjes = zaad => { let a = zaad >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
window.hussel = (lijst, rnd = Math.random) => { const l = [...lijst]; for (let i = l.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [l[i], l[j]] = [l[j], l[i]]; } return l; };

// Kaart: van scherm naar aarde en terug.
window.Kaart = {
  naarXY(k, lat, lon) {
    const R = Math.PI / 180, my = l => k.merc ? Math.log(Math.tan(Math.PI / 4 + l * R / 2)) : l * R;
    return [(lon - k.lon0) * R * k.k, (my(k.lat1) - my(lat)) * k.k];
  },
  naarGeo(k, x, y) {
    const R = Math.PI / 180, top = k.merc ? Math.log(Math.tan(Math.PI / 4 + k.lat1 * R / 2)) : k.lat1 * R, m = top - y / k.k;
    return [k.merc ? (2 * Math.atan(Math.exp(m)) - Math.PI / 2) / R : m / R, k.lon0 + x / k.k / R];
  },
  km(a, b) {
    const R = Math.PI / 180, s = Math.sin((b[0] - a[0]) * R / 2) ** 2 + Math.cos(a[0] * R) * Math.cos(b[0] * R) * Math.sin((b[1] - a[1]) * R / 2) ** 2;
    return 12742 * Math.asin(Math.sqrt(s));
  },
  svg(naam, extra = '', attrs = '') {
    const k = KAARTEN[naam];
    const steden = naam === 'nl' ? [['Amsterdam', 52.37, 4.9], ['Groningen', 53.22, 6.57], ['Eindhoven', 51.44, 5.48], ['Middelburg', 51.5, 3.61], ['Enschede', 52.22, 6.89]] : [];
    return `<svg class="kaart" viewBox="0 0 ${k.w} ${k.h}" ${attrs}><rect width="${k.w}" height="${k.h}" class="zee"/><g class="land">${k.rest.map(d => `<path d="${d}"/>`).join('')}</g><path class="land ned" d="${k.nl}"/>${steden.map(([n, a, o]) => { const [x, y] = this.naarXY(k, a, o); return `<g class="stad"><circle cx="${x}" cy="${y}" r="4"/><text x="${n === 'Enschede' ? x - 8 : x + 8}" y="${y + 5}" ${n === 'Enschede' ? 'text-anchor="end"' : ''}>${n}</text></g>`; }).join('')}${extra}</svg>`;
  }
};

// Plaatje voor de schuifpuzzel: elk van de 12 vakjes heeft een eigen herkenbaar detail.
window.PLAATJE = 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 400" width="900" height="1200">
<rect width="300" height="400" fill="#17345c"/><rect y="150" width="300" height="100" fill="#1f4474"/>
<circle cx="50" cy="48" r="30" fill="#ffe9a8"/><circle cx="41" cy="40" r="5" fill="#ecd185"/><circle cx="58" cy="56" r="7" fill="#ecd185"/>
<g fill="#fff"><circle cx="16" cy="90" r="2"/><circle cx="92" cy="22" r="2"/><circle cx="118" cy="66" r="2.500"/><circle cx="190" cy="16" r="2"/><circle cx="184" cy="80" r="2"/><circle cx="286" cy="90" r="2.500"/><circle cx="22" cy="150" r="2"/><circle cx="70" cy="118" r="2.500"/><circle cx="232" cy="130" r="2"/><circle cx="280" cy="160" r="2"/></g>
<g><path d="M208 52h60q8 0 10-10h6q-1 22-18 22h-54q-12 0-14-14z" fill="#d7263d"/><path d="M206 74h74" stroke="#f2b632" stroke-width="4" stroke-linecap="round"/><circle cx="242" cy="34" r="9" fill="#ffd9b8"/><path d="M232 30q10-20 22-8l6 8z" fill="#d7263d"/><circle cx="261" cy="30" r="4" fill="#fff"/><path d="M230 52q12-18 26 0z" fill="#b51d32"/><path d="M233 37q9 12 18 0v8q-9 9-18 0z" fill="#fff"/></g>
<path d="M0 250Q70 205 150 240T300 222V400H0z" fill="#e9f3fa"/><path d="M0 320Q90 285 180 318T300 306V400H0z" fill="#fff"/>
<g><rect x="14" y="196" width="76" height="66" fill="#a8482c"/><path d="M4 200l48-44 48 44z" fill="#5a2418"/><path d="M4 200l48-44 48 44-8 1-40-35-40 35z" fill="#fff"/><rect x="72" y="150" width="13" height="28" fill="#5a2418"/><path d="M78 146q-10-10 2-18t0-18" stroke="#c9d8e6" stroke-width="6" fill="none" stroke-linecap="round"/><rect x="24" y="210" width="20" height="20" fill="#ffd76a"/><path d="M34 210v20M24 220h20" stroke="#5a2418" stroke-width="2"/><rect x="58" y="216" width="22" height="46" rx="3" fill="#1b5a40"/><circle cx="69" cy="230" r="6" fill="none" stroke="#d7263d" stroke-width="3"/></g>
<g><rect x="141" y="318" width="20" height="30" fill="#6b3a1e"/><path d="M151 116l34 60h-18l32 54h-20l38 90H85l38-90h-20l32-54h-18z" fill="#1c7a4c"/><path d="M151 116l34 60h-18l32 54h-20l38 90h-66z" fill="#15603b"/><path d="M151 88l8 17 19 2-14 13 4 19-17-9-17 9 4-19-14-13 19-2z" fill="#f2b632"/><g><circle cx="140" cy="168" r="7" fill="#d7263d"/><circle cx="164" cy="196" r="7" fill="#f2b632"/><circle cx="128" cy="216" r="7" fill="#5ad1ff"/><circle cx="176" cy="256" r="8" fill="#d7263d"/><circle cx="144" cy="250" r="7" fill="#fff"/><circle cx="112" cy="288" r="8" fill="#f2b632"/><circle cx="154" cy="294" r="8" fill="#f59ac1"/><circle cx="192" cy="300" r="8" fill="#5ad1ff"/></g></g>
<g><circle cx="256" cy="284" r="30" fill="#fff" stroke="#c8d9e6" stroke-width="2"/><circle cx="256" cy="238" r="21" fill="#fff" stroke="#c8d9e6" stroke-width="2"/><circle cx="249" cy="233" r="3"/><circle cx="264" cy="233" r="3"/><path d="M256 239l20 5-20 4z" fill="#ff7a3d"/><path d="M236 256q20 10 40 0l2 9q-22 10-44 0z" fill="#d7263d"/><rect x="266" y="262" width="10" height="26" fill="#d7263d"/><rect x="236" y="214" width="40" height="6"/><rect x="243" y="192" width="26" height="24"/><circle cx="256" cy="278" r="3"/><circle cx="256" cy="292" r="3"/></g>
<g><rect x="16" y="336" width="54" height="42" fill="#8c5bd6"/><path d="M39 336h9v42h-9z" fill="#ffe9a8"/><path d="M43 336q-18-20-20-6t20 6q18-20 20-6t-20 6" fill="none" stroke="#ffe9a8" stroke-width="5"/></g>
<g><rect x="112" y="350" width="70" height="34" fill="#d7263d"/><path d="M112 362h70v9h-70z" fill="#fff"/><path d="M143 350h9v34h-9z" fill="#fff"/></g>
<g><path d="M214 384q-14 4-14-6h84q12 0 8-16" stroke="#6b3a1e" stroke-width="6" fill="none" stroke-linecap="round"/><path d="M212 350h62v12h-62z" fill="#f2b632"/><path d="M222 362v16M264 362v16" stroke="#6b3a1e" stroke-width="5"/></g>
</svg>`);
