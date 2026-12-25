// Ronde 3: gedeeld door tv en telefoon.

// Drie hondenkoppen, elk met een eigen vacht. muts = 1 geeft een kerstmuts.
window.hondkop = (i, muts = 0, klasse = '') => {
  const [vacht, oor, snuit, extra] = [
    ['#b5763c', '#7a4a22', '#f3dcb8', ''],
    ['#3d3f4a', '#23242c', '#f2ece2', '<path d="M46 20h8l5 34H41z" fill="#f2ece2"/>'],
    ['#f1d59b', '#d6a24f', '#fff7e4', '<circle cx="68" cy="45" r="13" fill="#d6a24f"/>']
  ][i % 3];
  return `<svg class="hond ${klasse}" viewBox="0 0 100 100" aria-hidden="true"><path d="M24 26Q2 26 6 60q3 18 16 8l10-34zM76 26q22 0 18 34-3 18-16 8L68 34z" fill="${oor}"/><path d="M50 16q32 0 32 36 0 38-32 38T18 52q0-36 32-36z" fill="${vacht}"/>${extra}<ellipse cx="50" cy="68" rx="22" ry="18" fill="${snuit}"/><path d="M43 78h14v8a7 7 0 0 1-14 0z" fill="#ef6a7c"/><path d="M50 66v9q-8 8-15 2M50 75q8 8 15 2" fill="none" stroke="#2a2020" stroke-width="2.500" stroke-linecap="round"/><path d="M41 58q9-6 18 0-1 9-9 9t-9-9z" fill="#2a2020"/><circle cx="36" cy="45" r="5.500" fill="#2a2020"/><circle cx="64" cy="45" r="5.500" fill="#2a2020"/><circle cx="38" cy="43" r="1.800" fill="#fff"/><circle cx="66" cy="43" r="1.800" fill="#fff"/>${muts ? '<path d="M26 22Q34-6 66 2q18 6 20 20-10-6-16-2z" fill="#d7263d"/><path d="M22 24q28-12 54-2v8q-27-9-54 2z" fill="#fff"/><circle cx="87" cy="25" r="6" fill="#fff"/>' : ''}</svg>`;
};

// Zaaglijnen: x (0 tot 1) op hoogte y (0 tot 1), per plank iets bochtiger
window.zaaglijn = (n, y) => .5 + [0, .16, .2][n % 3] * Math.sin(y * [3, 6.3, 11][n % 3]) + [.1, 0, .04][n % 3] * (y - .5) * 2;

// Zo ver kom je in de spoedrit zonder te botsen (in meters)
window.RACETOP = duur => { let d = 0; for (let t = 0; t < duur; t += .05) d += Math.min(1.5, .75 + t * .028) * .05; return d * 100; };
