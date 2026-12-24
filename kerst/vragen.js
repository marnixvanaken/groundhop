// Vragen van de kerstquiz. Alleen de tv laadt dit bestand; telefoons krijgen de
// antwoorden pas bij de onthulling.
//
// lengte: 1 = zit altijd in de quiz, 2 = vanaf "normaal", 3 = alleen in "lang".
// Bij mc, melodie en hints staat het goede antwoord altijd vooraan; de tv husselt.

window.UITLEG = {
  mc: 'Eén antwoord is goed. Tik snel!',
  koppel: 'Tik links, tik dan rechts wat erbij hoort. Elk goed paar telt.',
  volgorde: 'Tik alles aan in de goede volgorde.',
  getal: 'Schuif naar je beste gok. Dichtbij levert ook punten op.',
  kaart: 'Zet je speld op de kaart. Hoe dichterbij, hoe meer punten.',
  woord: 'Tik de letters in de goede volgorde. Onderweg krijg je hulp.',
  snel: 'Tien stellingen: waar of niet waar? Een fout kost een goed antwoord.',
  ballen: 'Tik de ballen op volgorde, van 1 tot en met 15.',
  plaatje: 'Tik twee vakjes aan om ze te wisselen. Maak het plaatje heel.',
  kluis: 'Vier plaatjes, zeven pogingen. Groen: goede plek. Geel: zit erin, andere plek.',
  hints: 'Elke paar tellen een hint erbij. Je mag maar één keer antwoorden!',
  melodie: 'Luister naar de tv en herken het liedje.',
  som: 'Zoek de drie getallen en reken het uit.'
};
window.SOORT = {
  mc: 'Kies er één', koppel: 'Koppelen', volgorde: 'Zet op volgorde', getal: 'Schat het getal', kaart: 'Prik op de kaart',
  woord: 'Letterpuzzel', snel: 'Waar of niet waar', ballen: 'Versier de boom', plaatje: 'Wisselpuzzel', kluis: 'Kraak de kluis',
  hints: 'Rara, wie of wat', melodie: 'Raad het lied', som: 'Rekenkluis'
};

window.VRAGEN = [
  // ---------- Opwarmen
  { id: 'kinderwoord', cat: 'Opwarmen', lengte: 1, type: 'mc', tijd: 20,
    titel: 'Wat is het Kinderwoord van het Jaar 2026?',
    opties: ['Faaah', 'Skeerlijk', 'Bruhmoment', 'Zes-zeven'],
    weetje: 'Faaah roep je als er iets geks of stoms gebeurt. In 2025 won 6-7.' },
  { id: 'ballen', cat: 'Opwarmen', lengte: 1, type: 'ballen', tijd: 40, n: 15,
    titel: 'Versier de boom: tik 1 tot en met 15',
    weetje: 'Wie dit wint, mag morgen ook thuis de boom doen.' },
  { id: 'koeltekaart', cat: 'Opwarmen', lengte: 1, type: 'woord', tijd: 60, woord: 'KOELTEKAART',
    titel: 'Het Van Dale Woord van het Jaar 2026',
    sub: 'Een plattegrond met plekken waar je tijdens een hittegolf kunt afkoelen',
    weetje: 'Koeltekaart won in Nederland én België, na een recordwarme zomer.' },

  // ---------- Sport
  { id: 'sportwinnaars', cat: 'Sport', lengte: 1, type: 'koppel', tijd: 45,
    titel: 'Wie won wat in 2026?',
    paren: [['Tour de France', 'Tadej Pogačar'], ['Giro d’Italia', 'Jonas Vingegaard'], ['Formule 1-titel', 'Kimi Antonelli'],
      ['Olympisch goud 500 m', 'Femke Kok'], ['Olympisch goud 1000 m', 'Jutta Leerdam']],
    weetje: 'Pogačar won zijn vijfde Tour en evenaarde daarmee het record.' },
  { id: 'cortina', cat: 'Sport', lengte: 1, type: 'kaart', tijd: 30, kaart: 'eu', plek: [46.54, 12.14], schaal: 420,
    titel: 'Waar ligt Cortina d’Ampezzo?', sub: 'Samen met Milaan het decor van de Winterspelen', naam: 'Cortina d’Ampezzo',
    weetje: 'Nederland won op deze Spelen twintig medailles. Tien keer goud was een record.' },
  { id: 'antonelli', cat: 'Sport', lengte: 2, type: 'woord', tijd: 50, woord: 'ANTONELLI',
    titel: 'De jongste Formule 1-kampioen ooit', sub: 'Alleen de achternaam',
    weetje: 'Kimi Antonelli was 20 en de eerste Italiaanse kampioen sinds 1953.' },
  { id: 'sepang', cat: 'Sport', lengte: 3, type: 'kaart', tijd: 35, kaart: 'wereld', plek: [2.76, 101.74], schaal: 2300,
    titel: 'De Formule 1-race van Bahrein verhuisde. Waarheen?', sub: 'Zet je speld waar de race echt werd gereden', naam: 'Sepang, Maleisië',
    weetje: 'De Grand Prix van Bahrein werd in Maleisië verreden. Verstappen won.' },
  { id: 'snelvuur', cat: 'Sport', lengte: 1, type: 'snel', tijd: 50,
    titel: 'Snelvuur: waar of niet waar?',
    stellingen: [
      ['Nederland won tien keer goud op de Winterspelen', 1],
      ['Max Verstappen werd dit jaar wereldkampioen', 0, 'Hij werd tweede, achter Antonelli'],
      ['Oranje lag uit het WK na strafschoppen tegen Marokko', 1],
      ['Lionel Messi werd topscorer van het WK', 0, 'Dat was Mbappé, met tien goals'],
      ['PSV werd voor de derde keer op rij kampioen', 1],
      ['Boer zoekt Vrouw won de Gouden Televizier-Ring', 0, 'Dat was De Bondgenoten'],
      ['In het kabinet-Jetten zitten D66, VVD en CDA', 1],
      ['Metallica was de grote naam op Pinkpop', 0, 'Dat waren Foo Fighters, The Cure en Twenty One Pilots'],
      ['De Tour de France begon in Barcelona', 1],
      ['Het Songfestival was in Zwitserland', 0, 'Het was in Wenen, Oostenrijk']
    ],
    weetje: 'Onthoud die eerste en die van PSV. Die heb je straks misschien nodig.' },

  // ---------- Nieuws
  { id: 'tijdlijn', cat: 'Nieuws', lengte: 1, type: 'volgorde', tijd: 45,
    titel: 'Wat gebeurde eerst?', van: 'Eerst', tot: 'Laatst',
    items: [['Kabinet-Jetten op het bordes', '23 februari'], ['PSV vroegste kampioen ooit', '5 april'], ['Bulgarije wint het Songfestival', '16 mei'],
      ['Spanje wereldkampioen voetbal', '19 juli'], ['Zonsverduistering', '12 augustus']],
    weetje: 'PSV was nog nooit zo vroeg in het jaar kampioen.' },
  { id: 'hitte', cat: 'Nieuws', lengte: 1, type: 'getal', tijd: 30, min: 30, max: 45, stap: 0.1, antwoord: 39.4, marge: 3, eenheid: '°C',
    titel: 'Hoe heet werd het op de heetste dag van de zomer?', sub: 'Gemeten in het Limburgse Ell, op 26 juni',
    weetje: 'Het KNMI gaf die dag voor het eerst code rood voor hitte.' },
  { id: 'ell', cat: 'Nieuws', lengte: 1, type: 'kaart', tijd: 30, kaart: 'nl', plek: [51.215, 5.79], schaal: 45,
    titel: 'En waar ligt Ell precies?', sub: 'De heetste plek van Nederland', naam: 'Ell',
    weetje: 'Ell ligt in Midden-Limburg, tussen Weert en Roermond.' },
  { id: 'artemis', cat: 'Nieuws', lengte: 3, type: 'getal', tijd: 30, min: 300000, max: 500000, stap: 1000, antwoord: 406771, marge: 70000, eenheid: 'km',
    titel: 'Hoe ver van de aarde kwamen de astronauten van Artemis II?', sub: 'In april vlogen vier mensen om de maan',
    weetje: 'Nooit eerder waren mensen zo ver van huis.' },
  { id: 'well', cat: 'Nieuws', lengte: 2, type: 'mc', tijd: 25,
    titel: 'Wat gebeurde er dit jaar met drie huizen in het Limburgse Well?',
    opties: ['Ze werden anderhalve meter opgetild', 'Ze voeren per boot over de Maas', 'Ze werden voor één euro verkocht', 'Ze kregen een glijbaan naar de Maas'],
    weetje: 'Zo blijven ze droog als de Maas hoog staat.' },
  { id: 'kluis', cat: 'Nieuws', lengte: 2, type: 'kluis', tijd: 90, symbolen: ['🎄', '⭐', '🎁', '🔔', '⛄', '🕯️'], code: [2, 4, 0, 3],
    titel: 'Pauzepuzzel: kraak de kerstkluis', sub: 'Elk plaatje zit er hooguit één keer in',
    weetje: 'Slim beginnen: gebruik in je eerste twee pogingen alle zes de plaatjes.' },

  // ---------- Muziek, film en tv
  { id: 'emoji', cat: 'Muziek, film en tv', lengte: 1, type: 'koppel', tijd: 45, groot: 1,
    titel: 'Welke film uit 2026 is dit?',
    paren: [['🤠🚀🧸', 'Toy Story 5'], ['😈👠👜', 'The Devil Wears Prada 2'], ['🕷️🏙️🆕', 'Spider-Man: Brand New Day'],
      ['🍄⭐🌌', 'The Super Mario Galaxy Movie'], ['⛵🐴🏛️', 'The Odyssey']],
    weetje: 'Alle vijf stonden in de wereldwijde top 10 van dit jaar.' },
  { id: 'dolly', cat: 'Muziek, film en tv', lengte: 1, type: 'hints', tijd: 40,
    titel: 'Wie ben ik?', opties: ['Dolly Parton', 'Loretta Lynn', 'Barbra Streisand', 'Diana Ross', 'Reba McEntire', 'Cher'],
    hints: ['Ik werd in januari 1946 geboren in Tennessee', 'Ik schreef mijn eerste liedje toen ik zes was', 'Ik was de peettante van Miley Cyrus', 'Ik overleed in augustus, tachtig jaar oud', 'Mijn ‘Jolene’ steeg in de Top 2000 van plek 98 naar plek 10'],
    weetje: 'Jolene stond nog nooit zo hoog in de Top 2000.' },
  { id: 'top2000', cat: 'Muziek, film en tv', lengte: 1, type: 'koppel', tijd: 45,
    titel: 'Top 10 van de Top 2000: wie zingt wat?',
    paren: [['Piano Man', 'Billy Joel'], ['Fix You', 'Coldplay'], ['Black', 'Pearl Jam'], ['Avond', 'Boudewijn de Groot'], ['Wish You Were Here', 'Pink Floyd']],
    weetje: 'Vannacht om middernacht begint de Top 2000.' },
  { id: 'bangaranga', cat: 'Muziek, film en tv', lengte: 3, type: 'woord', tijd: 55, woord: 'BANGARANGA',
    titel: 'Het winnende lied van het Songfestival', sub: 'Gezongen door Dara',
    weetje: 'Het was de eerste zege ooit voor Bulgarije.' },
  { id: 'kassa', cat: 'Muziek, film en tv', lengte: 2, type: 'volgorde', tijd: 45,
    titel: 'Welke film verdiende wereldwijd het meest?', van: 'Meest', tot: 'Minst',
    items: [['Spider-Man: Brand New Day', '$ 2,5 miljard'], ['The Odyssey', '$ 1,8 miljard'], ['Toy Story 5', '$ 1,1 miljard'], ['The Devil Wears Prada 2', '$ 0,7 miljard'], ['The Hunger Games: Sunrise on the Reaping', '$ 0,6 miljard']],
    weetje: 'Spider-Man haalde als enige meer dan twee miljard dollar op.' },
  { id: 'land', cat: 'Muziek, film en tv', lengte: 2, type: 'hints', tijd: 40,
    titel: 'Welk land ben ik?', opties: ['Bulgarije', 'Roemenië', 'Kroatië', 'Griekenland', 'Servië', 'Slovenië'],
    hints: ['Ik lig aan zee', 'Ik sta bekend om rozenolie en yoghurt', 'Bij mij schrijven ze in het cyrillisch', 'Sinds 1 januari 2026 betaal je bij mij met de euro', 'Ik won dit jaar het Songfestival met Bangaranga'],
    weetje: 'Dara won ruim, met 516 punten.' },
  { id: 'tv', cat: 'Muziek, film en tv', lengte: 3, type: 'koppel', tijd: 45,
    titel: 'Wie won welke tv-prijs?',
    paren: [['Wie is de Mol?', 'Bram Krikke'], ['De Slimste Mens (najaar)', 'Mats Akkerman'], ['Ring voor beste presentator', 'Jan Versteegh'], ['Ring voor beste acteur', 'Annet Malherbe'], ['Ring voor talent', 'Daan Alferink']],
    weetje: 'De Gouden Televizier-Ring zelf ging naar De Bondgenoten.' },

  // ---------- Limburg en kerst
  { id: 'limburg', cat: 'Limburg en kerst', lengte: 1, type: 'koppel', tijd: 45,
    titel: 'Welk nieuws hoort bij welke plaats?',
    paren: [['Landgraaf', 'Foo Fighters en The Cure'], ['Ell', 'Heetste plek van Nederland'], ['Roermond', 'Troon van Cuypers komt terug'], ['Maastricht', 'Uitreiking Michelinsterren'], ['Venlo', '120 hulpvoertuigen voor zieke kinderen']],
    weetje: 'Die troon kwam na ruim 120 jaar terug naar het Cuypershuis.' },
  { id: 'speeldoos', cat: 'Limburg en kerst', lengte: 1, type: 'melodie', tijd: 30, lied: 'dennenboom', tempo: 62,
    titel: 'Welk kerstlied speelt de speeldoos?', opties: ['O dennenboom', 'Stille nacht', 'Jingle Bells', 'We Wish You a Merry Christmas'],
    weetje: 'Van oorsprong een Duits lied: O Tannenbaum.' },
  { id: 'achterstevoren', cat: 'Limburg en kerst', lengte: 2, type: 'melodie', tijd: 30, lied: 'jingle', tempo: 150, omgekeerd: 1,
    titel: 'Welk kerstlied klinkt hier achterstevoren?', opties: ['Jingle Bells', 'Stille nacht', 'O dennenboom', 'We Wish You a Merry Christmas'],
    weetje: 'Luister maar: zo hoort het.' },
  { id: 'plaatje', cat: 'Limburg en kerst', lengte: 1, type: 'plaatje', tijd: 75,
    titel: 'Maak de kerstkaart heel',
    weetje: 'Twaalf vakjes en geen druppel lijm nodig.' },

  // ---------- Finale
  { id: 'som', cat: 'Finale', lengte: 1, type: 'som', tijd: 50, antwoord: 29,
    titel: 'Reken uit',
    regels: [['', 'Nederlandse gouden medailles op de Winterspelen'], ['×', 'titels op rij voor PSV'], ['−', 'goals in de WK-finale']],
    oplossing: '10 × 3 − 1 = 29',
    weetje: 'Spanje won de WK-finale met 1-0 van Argentinië.' },
  { id: 'finale', cat: 'Finale', lengte: 1, type: 'mc', tijd: 30, inzet: 1,
    titel: 'Dit is de 28e Top 2000. Hoe vaak stond Bohemian Rhapsody op 1?',
    opties: ['23 keer', '19 keer', '21 keer', '26 keer'],
    weetje: 'Queen staat voor de 23e keer bovenaan.' }
];

// Kerstliedjes als [toon, tellen]; alle melodieën zijn uit de negentiende eeuw of ouder.
window.LIEDJES = {
  jingle: [[71,1],[71,1],[71,2],[71,1],[71,1],[71,2],[71,1],[74,1],[67,1.5],[69,.5],[71,4],[72,1],[72,1],[72,1.5],[72,.5],[72,1],[71,1],[71,1],[71,.5],[71,.5],[74,1],[74,1],[72,1],[69,1],[67,4]],
  dennenboom: [[60,.5],[65,.75],[65,.25],[65,1.5],[67,.5],[69,.75],[69,.25],[69,1.5],[69,.5],[67,.5],[69,.5],[70,1],[64,1],[67,1],[65,1.5]],
  stille: [[67,1.5],[69,.5],[67,1],[64,3],[67,1.5],[69,.5],[67,1],[64,3],[74,2],[74,1],[71,3],[72,2],[72,1],[67,3]],
  wish: [[67,1],[72,1],[72,.5],[74,.5],[72,.5],[71,.5],[69,1],[69,1],[69,1],[74,1],[74,.5],[76,.5],[74,.5],[72,.5],[71,1],[67,1],[67,1],[76,1],[76,.5],[77,.5],[76,.5],[74,.5],[72,1],[69,1],[67,.5],[67,.5],[69,1],[74,1],[71,1],[72,2]],
  deck: [[79,1.5],[77,.5],[76,1],[74,1],[72,1],[74,1],[76,1],[72,1],[74,.5],[76,.5],[77,.5],[74,.5],[76,1.5],[74,.5],[72,1],[71,1],[72,2]]
};
