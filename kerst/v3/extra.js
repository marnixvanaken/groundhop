// Ronde 3: gedeeld door tv en telefoon.

// Drie honden: 0 is bruin en 1 is zwart, met elk een eigen halsband, 2 is een roodbruine
// krullenbol. muts = 1 geeft een kerstmuts. --rand is de lichte rand eromheen.
window.hondkop = (i, muts = 0, klasse = '') => {
  const rand = 'style="stroke:var(--rand,#fff3dc)" stroke-width="5" stroke-linejoin="round"';
  const hoed = '<path d="M27 21Q35-7 66 1q18 6 20 20-10-6-16-2z" fill="#d7263d"/><path d="M22 24q28-12 55-2v8q-27-9-55 2z" fill="#fff"/><circle cx="87" cy="25" r="6" fill="#fff"/>';
  let kop;
  if (i % 3 < 2) {
    const [band, licht, donker, vacht, glans, oor, snuit, neus, glim, brauw, oog] = [
      ['#d7263d', '#ff8a94', '#4a2a20', '#5f382a', '#7d4e3b', '#3b2018', '#7a4a38', '#3a1d18', '#8d6153', '#8a5a45', '#d08a35'],
      ['#2f9fd6', '#a5defa', '#1b1c22', '#2c2d35', '#4a4c58', '#17181d', '#43454f', '#0c0c0f', '#80828e', '#666875', '#a8692c']
    ][i % 3];
    const omtrek = 'M50 13Q66 13 74 22Q86 20 92 34Q97 50 91 62Q86 69 79 62Q78 76 69 84L70 97H30L31 84Q22 76 21 62Q14 69 9 62Q3 50 8 34Q14 20 26 22Q34 13 50 13z';
    kop = `<path d="${omtrek}" fill="${donker}" ${rand}/><path d="M31 82Q50 95 69 82L70 97H30z" fill="${donker}"/><path d="M29 84Q50 97 71 84L72 92Q50 104 28 92z" fill="${band}"/><circle cx="50" cy="97" r="4.500" fill="${licht}"/>
      <path d="M50 13Q80 13 80 48Q80 70 69 82Q60 90 50 90Q40 90 31 82Q20 70 20 48Q20 13 50 13z" fill="${vacht}"/><path d="M50 15Q66 15 69 30Q60 25 50 25Q40 25 31 30Q34 15 50 15z" fill="${glans}"/>
      <path d="M27 21Q12 19 8 34Q3 50 9 62Q15 70 21 61Q28 47 30 30z" fill="${oor}"/><path d="M73 21Q88 19 92 34Q97 50 91 62Q85 70 79 61Q72 47 70 30z" fill="${oor}"/>
      <path d="M50 46Q61 46 66 58Q72 68 66 77Q59 85 50 85Q41 85 34 77Q28 68 34 58Q39 46 50 46z" fill="${snuit}"/>
      <path d="M36 71Q50 90 64 71Q58 77 50 76Q42 77 36 71z" fill="#2b1310"/><path d="M42 77Q50 74 58 77Q56 87 50 87Q44 87 42 77z" fill="#f0808d"/><path d="M50 78v6" stroke="#c9566a" stroke-width="1.500"/>
      <path d="M50 64v9Q42 80 35 71M50 73Q58 80 65 71" fill="none" stroke="#2b1310" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M40 57Q41 51 50 51Q59 51 60 57Q59 65 50 66Q41 65 40 57z" fill="${neus}"/><path d="M44 55q6-3 12 0" stroke="${glim}" stroke-width="2" fill="none" stroke-linecap="round"/>
      <path d="M29 34q6-4 12 0M59 34q6-4 12 0" stroke="${brauw}" stroke-width="3" fill="none" stroke-linecap="round"/>
      ${[36, 64].map(x => `<ellipse cx="${x}" cy="43" rx="6" ry="5.500" fill="#2b1310"/><circle cx="${x}" cy="43" r="4.500" fill="${oog}"/><circle cx="${x}" cy="43" r="2.400" fill="#1a0b08"/><circle cx="${x + 1.6}" cy="41.300" r="1.300" fill="#fff"/>`).join('')}`;
  } else {
    const krul = (l, k, extra = '') => l.map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${k}" ${extra}/>`).join('');
    const oor = [[14, 44, 9], [10, 55, 9], [12, 66, 9], [20, 72, 8], [20, 57, 9], [86, 44, 9], [90, 55, 9], [88, 66, 9], [80, 72, 8], [80, 57, 9]];
    const vacht = [[50, 17, 11], [36, 20, 11], [64, 20, 11], [25, 30, 11], [75, 30, 11], [21, 43, 10], [79, 43, 10], [25, 66, 10], [75, 66, 10], [33, 78, 10], [67, 78, 10], [50, 84, 11], [42, 82, 10], [58, 82, 10]];
    const lok = (x, y, r, k) => `<path d="M${x - r} ${y}a${r} ${r} 0 1 1 ${r} ${r}a${r * .5} ${r * .5} 0 0 1 0-${r}" fill="none" stroke="${k}" stroke-width="1.800" stroke-linecap="round"/>`;
    kop = `<g ${rand}>${krul([...oor, ...vacht], '#8f4118')}</g>${krul(oor, '#8f4118')}${krul(vacht, '#b45a26')}<circle cx="50" cy="50" r="33" fill="#b45a26"/>
      ${[[13, 48], [10, 60], [17, 69], [21, 57], [87, 48], [90, 60], [83, 69], [79, 57]].map(([x, y]) => lok(x, y, 4, '#c97038')).join('')}${[[50, 15], [37, 19], [63, 19], [27, 30], [73, 30], [44, 27], [57, 27], [24, 46], [76, 46], [28, 62], [72, 62], [34, 77], [66, 77]].map(([x, y]) => lok(x, y, 4, '#d98549')).join('')}
      ${krul([[41, 63, 10], [59, 63, 10], [50, 60, 11], [44, 73, 9], [56, 73, 9]], '#cd7a40')}${lok(36, 65, 3, '#e79b63')}${lok(64, 65, 3, '#e79b63')}
      <path d="M43 72Q50 79 57 72Q56 83 50 83Q44 83 43 72z" fill="#f0808d"/><path d="M50 62v7Q44 76 38 70M50 69Q56 76 62 70" fill="none" stroke="#34130a" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M42 56Q43 51 50 51Q57 51 58 56Q57 63 50 64Q43 63 42 56z" fill="#1f0f0c"/><path d="M46 54.500q4-2 8 0" stroke="#6b5650" stroke-width="1.800" fill="none" stroke-linecap="round"/>
      ${[37, 63].map(x => `<circle cx="${x}" cy="45" r="5.600" fill="#1f0f0c"/><circle cx="${x + 1.8}" cy="43" r="1.900" fill="#fff"/><circle cx="${x - 2}" cy="47" r=".9" fill="#fff"/>`).join('')}`;
  }
  return `<svg class="hond ${klasse}" viewBox="-3 -6 106 110" aria-hidden="true">${kop}${muts ? hoed : ''}</svg>`;
};

// Zaaglijnen: x (0 tot 1) op hoogte y (0 tot 1), per plank iets bochtiger
window.zaaglijn = (n, y) => .5 + [0, .16, .2][n % 3] * Math.sin(y * [3, 6.3, 11][n % 3]) + [.1, 0, .04][n % 3] * (y - .5) * 2;

// Zo ver kom je in de spoedrit zonder te botsen (in meters)
window.RACETOP = duur => { let d = 0; for (let t = 0; t < duur; t += .05) d += Math.min(1.5, .75 + t * .028) * .05; return d * 100; };
