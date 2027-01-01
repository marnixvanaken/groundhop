/* De tribune van Tifo: ruim vierduizend kaartjes, elk met een voor- en een
   achterkant, in WebGL. Een plaatje is een raster van BREED × HOOG kleuren;
   toon() laat elk kaartje naar zijn nieuwe kleur omklappen, in een golf.

   Alles draait in de shader: per kaartje staan plek, twee kleuren en een
   vertraging vast, dus een wissel kost maar één keer een buffer. */
const BREED = 52, HOOG = 54, RAND = 13;           // RAND: kaartjes links en rechts buiten beeld
const KOL = BREED + RAND * 2;
const RINGEN = [18, 36];                          // hier zit een gang tussen twee ringen

function Tribune(canvas){
  const gl = canvas.getContext('webgl2', {antialias: true, alpha: false, powerPreference: 'high-performance'});
  if (!gl) return null;
  const LED = KOL * RINGEN.length, LAMP = 40;      // de ledboarding in elke gang, en de lampen onder het dak
  const N = KOL * HOOG + LED + LAMP;

  const KAART_V = `#version 300 es
  layout(location=0) in vec2 hoek;
  layout(location=1) in vec3 plek;
  layout(location=2) in vec3 kA;
  layout(location=3) in vec3 kB;
  layout(location=4) in vec4 eigen;               // vertraging, toeval, soort, kolom
  uniform mat4 kijk; uniform float tijd, klap, golfX, golfT, duur, flits; uniform vec3 mist;
  out vec3 kleur; out vec2 uv;
  float rond(float x){ return x < .5 ? 4.*x*x*x : 1. - pow(-2.*x+2., 3.)/2.; }
  void main(){
    float p = rond(clamp((klap - eigen.x) / duur, 0., 1.));
    float led = min(eigen.z, 1.), lamp = step(1.5, eigen.z);
    float hoekje = 3.14159 * p + (1. - led) * sin(tijd * (1.1 + eigen.y) + eigen.y * 60.) * .09;
    float c = cos(hoekje), s = sin(hoekje);
    vec2 h = hoek * mix(vec2(.93, .80), mix(vec2(1.02, .46), vec2(.95, .62), lamp), led);
    vec3 q = plek + vec3(h.x, h.y * mix(c, 1., led), h.y * mix(s, 0., led));
    float d = plek.x - golfX;
    float op = exp(-d * d / 26.) * golfT * (1. - led);
    q.y += op * 2.1 + sin(3.14159 * p) * .55 * (1. - led);
    q.z += op * .9;
    vec3 k = p < .5 ? kA : kB;
    float licht = mix(.60 + .40 * abs(c), .92, led);
    float baan = .84 + .24 * smoothstep(0., 46., plek.y) - .0042 * abs(plek.x);
    k *= licht * baan * (1. + op * .55);
    k = mix(k, vec3(1.25, 1.24, 1.16), lamp);
    // Af en toe flitst er een telefoon.
    float f = fract(eigen.y * 917. + tijd * .07);
    k += flits * (1. - led) * smoothstep(.0016, 0., abs(f - .5)) * vec3(1.1, 1.1, 1.);
    float ver = smoothstep(20., 46., abs(plek.x));
    kleur = mix(k, mist, ver * (.82 - .5 * lamp));
    uv = hoek;
    gl_Position = kijk * vec4(q, 1.);
  }`;
  const KAART_F = `#version 300 es
  precision mediump float; in vec3 kleur; in vec2 uv; out vec4 uit;
  void main(){ float r = smoothstep(.5, .40, max(abs(uv.x), abs(uv.y))); uit = vec4(kleur * (.82 + .18 * r), 1.); }`;
  /* Rook en lichtmasten: één vlak over het hele beeld. */
  const ROOK_V = `#version 300 es
  layout(location=0) in vec2 hoek; out vec2 uv; void main(){ uv = hoek + .5; gl_Position = vec4(hoek * 2., 0., 1.); }`;
  const ROOK_F = `#version 300 es
  precision highp float; in vec2 uv; out vec4 uit;
  uniform float tijd, sterk, vorm; uniform vec3 rook, mist;
  float r(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(r(i), r(i+vec2(1,0)), f.x), mix(r(i+vec2(0,1)), r(i+vec2(1,1)), f.x), f.y); }
  float wolk(vec2 p){ float a = .5, s = 0.; for (int i = 0; i < 4; i++){ s += a * n(p); p = p * 2.03 + 7.; a *= .5; } return s; }
  void main(){
    vec2 p = vec2(uv.x * vorm, uv.y);
    float w = wolk(p * 2.6 + vec2(tijd * .05, -tijd * .16) + wolk(p * 2. - tijd * .06) * 1.6);
    float laag = smoothstep(1.05, .0, uv.y) * smoothstep(-.1, .22, uv.y);
    float a = clamp((w - .34) * 2.1, 0., 1.) * laag * sterk;
    vec3 k = mix(rook, vec3(1.), .10 + .25 * w) * a;
    // twee lichtmasten, hoog in de hoeken
    for (int i = 0; i < 2; i++){
      vec2 m = vec2(i == 0 ? .04 : .96, 1.02); float d = length((uv - m) * vec2(vorm, 1.));
      k += vec3(1., .99, .93) * (.030 / (d * d * 6. + .035)) * .42;
    }
    float dek = a * .86;
    float onder = smoothstep(.17, .03, uv.y);      // loopt over in de inhoud
    uit = vec4(mix(k, mist, onder), max(dek, onder));
  }`;

  /* Het veld ervoor: gemaaide banen in de kleur van de sfeer, met de
     middenlijn en de middencirkel. Jij staat op de middenstip. */
  const VELD_V = `#version 300 es
  layout(location=0) in vec2 hoek; uniform mat4 kijk; uniform float diep; out vec2 w;
  void main(){ w = vec2(hoek.x * 150., mix(1.5, diep, hoek.y + .5)); gl_Position = kijk * vec4(w.x, -1.6, w.y, 1.); }`;
  const VELD_F = `#version 300 es
  precision highp float; in vec2 w; out vec4 uit; uniform vec3 mist; uniform float diep;
  float lijn(float d, float b){ return 1. - smoothstep(b - .05, b + fwidth(d) + .05, abs(d)); }
  void main(){
    float baan = step(.5, fract(w.x / 11. + .25));
    vec3 k = mist * mix(1.45, 1.95, baan) + .018;
    k *= 1.25 - .55 * smoothstep(0., 60., abs(w.x));
    float l = max(lijn(w.y - 5., .16), lijn(w.x, .16) * step(5., w.y));
    l = max(l, lijn(length(vec2(w.x, w.y - diep + 9.)) - 17., .16));
    uit = vec4(mix(k, vec3(1.), l * .62), 1.);
  }`;

  const maak = (v, f) => {
    const p = gl.createProgram();
    for (const [s, t] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]){
      const o = gl.createShader(s); gl.shaderSource(o, t); gl.compileShader(o);
      if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(o));
      gl.attachShader(p, o);
    }
    gl.linkProgram(p);
    return {p, u: new Proxy({}, {get: (c, n) => c[n] ??= gl.getUniformLocation(p, n)})};
  };
  const kaart = maak(KAART_V, KAART_F), rookP = maak(ROOK_V, ROOK_F), veld = maak(VELD_V, VELD_F);

  // ── De plekken: een gebogen tribune in drie ringen, met trappen ertussen
  const plek = new Float32Array(N * 3), eigen = new Float32Array(N * 4);
  const kA = new Float32Array(N * 3), kB = new Float32Array(N * 3);
  const R = 54, rij = (r, z = 0) => { const k = RINGEN.filter(x => r >= x).length; return [r * .80 + k * 1.15, -(r * .42 + k * .8) + z]; };
  const zetPlek = (i, kol, y, z) => {
    const x0 = kol - KOL / 2 + .5, trap = Math.floor((x0 + 45.5) / 13) * .42 - 1.26, a = (x0 + trap) / R;
    plek.set([Math.sin(a) * (R - z), y, z + R - Math.cos(a) * R], i * 3);
  };
  let i = 0;
  for (let r = 0; r < HOOG; r++) for (let k = 0; k < KOL; k++, i++){
    const [y, z] = rij(r); zetPlek(i, k, y, z); eigen.set([0, Math.random(), 0, k], i * 4);
  }
  for (const r of RINGEN) for (let k = 0; k < KOL; k++, i++){
    const [y, z] = rij(r); zetPlek(i, k, y - 1.0, z + .5); eigen.set([0, Math.random(), 1, k], i * 4);
  }
  for (let k = 0; k < LAMP; k++, i++){
    const [y, z] = rij(HOOG), a = (k - LAMP / 2 + .5) * 1.95 / R;
    plek.set([Math.sin(a) * (R - z - 6), y + 3.4, z + 6 + R - Math.cos(a) * R], i * 3); eigen.set([0, Math.random(), 2, k], i * 4);
  }

  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const buf = (data, loc, n, per, soort = gl.STATIC_DRAW) => {
    const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, soort);
    gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, n, gl.FLOAT, false, 0, 0); gl.vertexAttribDivisor(loc, per); return b;
  };
  buf(new Float32Array([-.5, -.5, .5, -.5, -.5, .5, .5, .5]), 0, 2, 0);
  buf(plek, 1, 3, 1);
  const bA = buf(kA, 2, 3, 1, gl.DYNAMIC_DRAW), bB = buf(kB, 3, 3, 1, gl.DYNAMIC_DRAW), bE = buf(eigen, 4, 4, 1, gl.DYNAMIC_DRAW);
  const vul = (b, d) => { gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d); };

  const st = {klapStart: -99, duur: .42, golfX: 0, golfT: 0, golfStart: -99, golfVan: 0, mist: [0, .1, .06], mistNaar: [0, .1, .06],
    rook: [1, 1, 1], sterk: 0, sterkNaar: .10, kijkX: 0, kijkY: 0, dicht: 0, aan: true, flits: 1, langste: 1};
  let t0 = performance.now(), nu = 0;

  /* pixels: BREED*HOOG*3, 0–1, van linksboven. richting: hoe de golf loopt. */
  function toon(px, {richting = 'links', led = [1, 1, 1], tempo = 1, buiten} = {}){
    // Wat al omgeklapt is, telt als voorkant voor de volgende wissel.
    const k = (nu - st.klapStart);
    for (let j = 0; j < N; j++) if (k > eigen[j * 4] + st.duur * .5) for (let c = 0; c < 3; c++) kA[j * 3 + c] = kB[j * 3 + c];
    let lang = 0;
    for (let r = 0, j = 0; r < HOOG; r++) for (let q = 0; q < KOL; q++, j++){
      const x = q - RAND, in_ = x >= 0 && x < BREED, o = ((HOOG - 1 - r) * BREED + klem(x, 0, BREED - 1)) * 3;
      const ruis = .93 + eigen[j * 4 + 1] * .12, bron = in_ || !buiten ? px : null;
      for (let c = 0; c < 3; c++) kB[j * 3 + c] = (bron ? px[o + c] : buiten(x, r)[c]) * ruis;
      const ux = x / BREED, uy = r / HOOG, t = eigen[j * 4 + 1] * .16;
      const d = richting === 'links' ? ux * .62 : richting === 'rechts' ? (1 - ux) * .62 : richting === 'op' ? uy * .55
        : richting === 'midden' ? Math.hypot(ux - .5, uy - .5) * .9 : eigen[j * 4 + 1] * .5;
      eigen[j * 4] = Math.max(0, d + .12) / tempo + t; lang = Math.max(lang, eigen[j * 4]);
    }
    for (let j = KOL * HOOG; j < KOL * HOOG + LED; j++){ kB.set(led, j * 3); eigen[j * 4] = Math.max(0, (eigen[j * 4 + 3] - RAND) / BREED * .6); }
    vul(bA, kA); vul(bB, kB); vul(bE, eigen);
    st.klapStart = RUSTIG ? nu - 9 : nu; st.langste = lang;
  }
  const golf = x => { st.golfVan = x; st.golfStart = nu; };
  const sfeer = (mist, rook, sterk = .1) => { st.mistNaar = mist; st.rook = rook; st.sterkNaar = sterk; };
  const stoot = (rook, s = 1.1) => { st.rook = rook; st.sterk = Math.max(st.sterk, RUSTIG ? .2 : s); };

  function maat(){
    const d = Math.min(2, devicePixelRatio || 1), b = canvas.clientWidth, h = canvas.clientHeight;
    if (canvas.width !== Math.round(b * d) || canvas.height !== Math.round(h * d)){ canvas.width = Math.round(b * d); canvas.height = Math.round(h * d); }
  }
  /* Camera: op de middenstip, blik omhoog. Zoomt zo dat BREED kaartjes passen. */
  function kijkMatrix(vorm){
    const fov = .62, f = 1 / Math.tan(fov / 2), half = (BREED / 2 + 1.2) * (1 - st.dicht * .22);
    const afstand = Math.max(half * f / vorm, 27 * f);
    st.diep = afstand + 3;
    const oog = [st.kijkX * 7, 10 + st.kijkY * 3 - st.dicht * 2, afstand + 3], doel = [st.kijkX * 1.2, 19.5 + st.dicht * 4, -10];
    const z = nrm(sub(oog, doel)), x = nrm(kruis([0, 1, 0], z)), y = kruis(z, x);
    const V = [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, oog), -dot(y, oog), -dot(z, oog), 1];
    const n = 1, v = 400, P = [f / vorm, 0, 0, 0, 0, f, 0, 0, 0, 0, (v + n) / (n - v), -1, 0, 0, 2 * v * n / (n - v), 0];
    const M = new Float32Array(16);
    for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) for (let c = 0; c < 4; c++) M[a * 4 + b] += P[c * 4 + b] * V[a * 4 + c];
    return M;
  }
  const sub = (a, b) => a.map((x, j) => x - b[j]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const nrm = a => { const l = Math.hypot(...a); return a.map(x => x / l); };
  const kruis = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

  function teken(ms){
    requestAnimationFrame(teken);
    if (!st.aan || PAUZE || document.hidden) return;
    nu = (ms - t0) / 1000;
    maat();
    if (!canvas.width || !canvas.height) return;
    st.mist = st.mist.map((x, j) => mix(x, st.mistNaar[j], .06));
    st.sterk = mix(st.sterk, st.sterkNaar, .012);
    const g = (nu - st.golfStart) / 1.5, vorm = canvas.width / canvas.height;
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(...st.mist, 1); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
    const kijk = kijkMatrix(vorm); gl.bindVertexArray(vao);
    gl.useProgram(veld.p); gl.uniformMatrix4fv(veld.u.kijk, false, kijk); gl.uniform1f(veld.u.diep, st.diep - 4); gl.uniform3fv(veld.u.mist, st.mist);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.useProgram(kaart.p); gl.uniformMatrix4fv(kaart.u.kijk, false, kijk);
    gl.uniform1f(kaart.u.tijd, RUSTIG ? 0 : nu); gl.uniform1f(kaart.u.klap, nu - st.klapStart); gl.uniform1f(kaart.u.duur, st.duur); gl.uniform1f(kaart.u.flits, st.flits);
    // De wave vertrekt waar je tikt en loopt naar de verste kant.
    const kant = st.golfVan > 0 ? -1 : 1;
    gl.uniform1f(kaart.u.golfX, st.golfVan + kant * g * 74); gl.uniform1f(kaart.u.golfT, g > 0 && g < 1 && !RUSTIG ? Math.min(1, g * 9) * Math.min(1, (1 - g) * 5) : 0);
    gl.uniform3fv(kaart.u.mist, st.mist);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, N);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(rookP.p);
    gl.uniform1f(rookP.u.tijd, RUSTIG ? 3 : nu); gl.uniform1f(rookP.u.sterk, st.sterk); gl.uniform1f(rookP.u.vorm, vorm);
    gl.uniform3fv(rookP.u.rook, st.rook); gl.uniform3fv(rookP.u.mist, st.mist);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  requestAnimationFrame(teken);
  return {toon, golf, sfeer, stoot, st};
}

/* ── Plaatjes voor de tribune ────────────────────────────────────────────
   Getekend op een canvas van BREED × HOOG. Een kaartje staat op het scherm
   iets breder dan hoog; REK trekt tekst en logo's daarom iets uit. */
const REK = 1.2;
const doek = document.createElement('canvas'); doek.width = BREED; doek.height = HOOG;
const dk = doek.getContext('2d', {willReadFrequently: true});
const rgb = k => [1, 3, 5].map(i => parseInt(k.slice(i, i + 2), 16) / 255);
const hex = a => '#' + a.map(x => Math.round(klem(x, 0, 1) * 255).toString(16).padStart(2, '0')).join('');
const meng = (a, b, t) => hex(rgb(a).map((x, i) => mix(x, rgb(b)[i], t)));
const helder = k => { const [r, g, b] = rgb(k); return .3 * r + .59 * g + .11 * b; };
function plaat(f){
  dk.setTransform(1, 0, 0, 1, 0, 0); dk.clearRect(0, 0, BREED, HOOG); dk.globalAlpha = 1; f(dk);
  const d = dk.getImageData(0, 0, BREED, HOOG).data, uit = new Float32Array(BREED * HOOG * 3);
  for (let i = 0; i < BREED * HOOG; i++) for (let c = 0; c < 3; c++) uit[i * 3 + c] = d[i * 4 + c] / 255;
  return uit;
}
/* Tekst die precies in een vak past. */
function groot(c, tekst, x, y, b, h, kleur, dikte = 800){
  c.save(); c.font = `${dikte} 100px Outfit, sans-serif`; c.textBaseline = 'alphabetic';
  const m = c.measureText(tekst), tb = m.actualBoundingBoxLeft + m.actualBoundingBoxRight, th = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent;
  const s = Math.min(b / tb, h / th / REK);
  c.translate(x + (b - tb * s) / 2, y + (h - th * s * REK) / 2); c.scale(s, s * REK);
  c.fillStyle = kleur; c.fillText(tekst, m.actualBoundingBoxLeft, m.actualBoundingBoxAscent); c.restore();
}
function plaatje(c, im, mx, my, maat){
  const s = maat / Math.max(im.naturalWidth, im.naturalHeight), b = im.naturalWidth * s, h = im.naturalHeight * s * REK;
  c.imageSmoothingQuality = 'high'; c.drawImage(im, mx - b / 2, my - h / 2, b, h);
}
