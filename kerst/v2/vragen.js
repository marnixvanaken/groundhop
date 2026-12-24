// Kerstquiz v2: 22 onderwerpen, gekozen door de spelers zelf. Alleen de tv laadt dit bestand.
// Bij mc, reeks, vlaggen en dartquiz staat het goede antwoord vooraan; de tv husselt.
// De laatste vraag (met inzet) kiest de tv elke keer zelf uit de vragen met finale: 1.
// 'wie' is het nummer van de speler die het onderwerp koos; de namen staan niet hier,
// maar achter het hekje in de link van het tv-scherm.

window.UITLEG = {
  koppel: 'Tik links, tik dan rechts wat erbij hoort. Elk goed paar telt.',
  volgorde: 'Tik alles aan in de goede volgorde.',
  kaart: 'Zet je speld op de kaart. Hoe dichterbij, hoe meer punten.',
  snel: 'Veeg naar links of rechts. Een fout kost een goed antwoord.',
  reeks: 'Acht keer kiezen, zo snel je kunt. Een fout kost een beetje.',
  vlaggen: 'Tik de goede vlag. Kijk uit voor dubbelgangers!',
  beurs: 'Koop laag, verkoop hoog. Je begint met 1.000 euro en hebt 24 tellen.',
  lichten: 'Vijf rode lampen. Gaan ze uit? Tik! Te vroeg is een valse start.',
  hooghouden: 'Tik tegen de bal en houd hem hoog. Je langste reeks telt.',
  dartquiz: 'Zes vragen. Gooi je pijl als het vizier over het goede antwoord gaat.',
  tel: 'Je ziet vijf tellen lang een berg kerstballen. Daarna schat je hoeveel het er waren.',
  landen: 'Houd de knop vast om te remmen. Drie pogingen, de zachtste landing telt.',
  pijp: 'Tik op een buis om hem te draaien. Leid het water van de kraan naar het glas.'
};
window.SOORT = {
  koppel: 'Koppelen', volgorde: 'Zet op volgorde', kaart: 'Prik op de kaart', snel: 'Snelvuur', reeks: 'Snelle reeks',
  vlaggen: 'Vlaggenparade', beurs: 'De beursvloer', lichten: 'Lights out!', hooghouden: 'Hooghouden', dartquiz: 'Darten met antwoorden',
  tel: 'Schat de steekproef', landen: 'Zet hem aan de grond', pijp: 'Leg de leiding'
};
// Reeks met steeds dezelfde knoppen op dezelfde plek
const vast = (keuzes, lijst) => lijst.map(([v, k]) => [v, [keuzes[k], ...keuzes.filter((_, i) => i !== k)]]);
const HUIZEN = ['Griffoendor', 'Zwadderich', 'Ravenklauw', 'Huffelpuf'];

window.VRAGEN = [
  { id: 'finance', wie: 0, cat: 'Finance', type: 'beurs', tijd: 34, vast: 1,
    titel: 'Word rijk in 24 tellen', sub: 'Iedereen krijgt dezelfde koers',
    weetje: 'Echt beleggen gaat trager. Er zit ook minder kerstmuziek bij.' },
  { id: 'potter', finale: 1, wie: 0, cat: 'Harry Potter', type: 'reeks', tijd: 45, woorden: 1, keuzes: HUIZEN,
    soort: 'De Sorteerhoed', uitleg: 'Zet tien tovenaars in de goede afdeling. Een fout kost een beetje.',
    titel: 'In welke afdeling hoort…', tv: 'De Sorteerhoed is naar de kapper. Jij mag het overnemen.',
    reeks: vast(HUIZEN, [['Hermelien Griffel', 0], ['Draco Malfidus', 1], ['Loena Leeflang', 2], ['Carlo Kannewasser', 3], ['Marcel Lubbermans', 0],
      ['Severus Sneep', 1], ['Cho Chang', 2], ['Newt Scamander', 3], ['Heer Voldemort', 1], ['Nymphadora Tops', 3]]),
    weetje: 'Tien punten voor Griffoendor! Zomaar, zoals altijd.' },

  { id: 'friends', wie: 1, cat: 'Friends', type: 'koppel', tijd: 45,
    titel: 'Welke Friend hoort hierbij?',
    paren: [['Smelly Cat', 'Phoebe'], ['We were on a break!', 'Ross'], ['How you doin’?', 'Joey'], ['Schoonmaken als hobby', 'Monica'], ['Rende weg van haar eigen bruiloft', 'Rachel'], ['Could I BE any funnier?', 'Chandler']],
    weetje: 'Ze waren op een break. Einde discussie.' },
  { id: 'water', wie: 1, cat: 'Drinkwater', type: 'pijp', tijd: 70,
    titel: 'Leid het water naar het glas',
    weetje: 'Nederland heeft zo’n 120.000 kilometer waterleiding. Dat is drie keer de aarde rond.' },

  { id: 'rammstein', wie: 2, cat: 'Rammstein', type: 'reeks', tijd: 45,
    soort: 'Emoji met vuur', uitleg: 'Acht nummers van Rammstein in emoji. Een fout kost een beetje.',
    titel: 'Welk nummer van Rammstein is dit?', tv: 'Acht nummers in emoji. Vlammenwerpers graag buiten laten.',
    reeks: [
      ['🔥🆓', ['Feuer frei!', 'Benzin', 'Mein Herz brennt', 'Rammlied']],
      ['👼', ['Engel', 'Ohne dich', 'Sonne', 'Seemann']],
      ['⛽', ['Benzin', 'Keine Lust', 'Asche zu Asche', 'Haifisch']],
      ['❤️🔥', ['Mein Herz brennt', 'Feuer frei!', 'Sehnsucht', 'Engel']],
      ['🗽🍔', ['Amerika', 'Moskau', 'Ausländer', 'Deutschland']],
      ['🌹🔴', ['Rosenrot', 'Frühling in Paris', 'Ohne dich', 'Mutter']],
      ['☀️', ['Sonne', 'Morgenstern', 'Feuer frei!', 'Stein um Stein']],
      ['🦈', ['Haifisch', 'Reise, Reise', 'Seemann', 'Waidmanns Heil']]
    ],
    weetje: 'Eins, zwei, drei, vier… de rest mag je zelf roepen.' },
  { id: 'f1', wie: 2, cat: 'Formule 1', type: 'lichten', tijd: 42, vast: 1, wacht: [1500, 700, 2300, 1100],
    titel: 'It’s lights out and away we go', sub: 'Vier starts. Je gemiddelde reactietijd telt.',
    weetje: 'Dit jaar stonden er voor het eerst sinds 2016 weer elf teams op de grid.' },

  { id: 'bonjovi', wie: 3, cat: 'Bon Jovi', type: 'koppel', tijd: 40,
    titel: 'Maak de titels van Bon Jovi af',
    paren: [['Livin’ on', 'a Prayer'], ['You Give Love', 'a Bad Name'], ['Wanted Dead', 'or Alive'], ['It’s', 'My Life'], ['Bed of', 'Roses'], ['Keep', 'the Faith']],
    weetje: 'Bij het refrein geldt: hoe valser, hoe beter.' },
  { id: 'koken', wie: 3, cat: 'Koken', type: 'volgorde', tijd: 45,
    titel: 'Hoe heet moet het van binnen zijn?', sub: 'Kerntemperatuur, van laag naar hoog', van2: 'Laagst', tot: 'Hoogst',
    items: [['Biefstuk, rood', '48 °C'], ['Lamsbout, rosé', '55 °C'], ['Varkenshaas, rosé', '60 °C'], ['Gehaktbal', '70 °C'], ['Kip', '75 °C'], ['Pulled pork', '85 °C of meer']],
    weetje: 'Rode biefstuk: prima. Rode kip: nog even terug in de oven.' },

  { id: 'nederpop', wie: 4, cat: 'Nederpop jaren 80', type: 'snel', tijd: 40, stijl: 'cassette', knoppen: ['Andere tijd', 'Jaren 80'],
    soort: 'Jaren 80 of niet?', uitleg: 'Komt dit nummer uit de jaren 80? Veeg naar links of rechts. Een fout kost een goed antwoord.',
    titel: 'Jaren 80 of andere tijd?', tv: 'Potlood erbij voor het bandje. Tien nummers, welke zijn echt uit de jaren 80?',
    stellingen: [
      ['België van Het Goede Doel', 1, '1982'], ['Dromen zijn bedrog van Marco Borsato', 0, '1994'], ['Over de muur van Klein Orkest', 1, '1984'], ['Het is een nacht van Guus Meeuwis', 0, '1995'], ['Stiekem gedanst van Toontje Lager', 1, '1983'],
      ['Banger hart van Rob de Nijs', 0, '1996'], ['Je loog tegen mij van Drukwerk', 1, '1981'], ['Iedereen is van de wereld van The Scene', 0, '1990, net niet'], ['Mag het licht uit van De Dijk', 1, '1987'], ['Zoutelande van BLØF', 0, '2017']
    ],
    weetje: 'Schoudervullingen waren toen ook heel normaal.' },
  { id: 'omgeving', wie: 4, cat: 'Omgevingsrecht', type: 'snel', tijd: 45, stijl: 'blauwdruk', knoppen: ['Mag zo', 'Vergunning'],
    soort: 'Mag dat zomaar?', uitleg: 'Mag je dit bouwen zonder vergunning? Veeg naar links of rechts. Een fout kost een goed antwoord.',
    titel: 'Mag dat zomaar, of heb je een vergunning nodig?', sub: 'Landelijke regels, bij een gewoon huis', tv: 'Het Omgevingsloket is dicht met Kerst. Jullie beslissen.',
    stellingen: [
      ['Een zonnescherm aan de gevel', 0], ['Een gloednieuw huis', 1, 'Goh'], ['Een vlaggenmast van 5 meter', 0, 'Tot 6 meter'], ['Een dakkapel aan de voorkant', 1], ['Zonnepanelen op het schuine dak', 0],
      ['Een balkon aan je huis', 1], ['Een tuinhek van 1 meter hoog', 0], ['De nok van je dak verhogen', 1], ['Een lage dakkapel aan de achterkant', 0, 'Tot 1,75 meter hoog'], ['Een dakkapel op een rijksmonument', 1]
    ],
    weetje: 'Bij twijfel: het Omgevingsloket. Of iemand aan deze tafel, na de koffie.' },

  { id: 'top2000', finale: 1, wie: 5, cat: 'Top 2000', type: 'volgorde', tijd: 45,
    titel: 'Van oud naar nieuw', sub: 'Zes klassiekers uit de Top 2000', van2: 'Oudste', tot: 'Nieuwste',
    items: [['Yesterday', 'The Beatles, 1965'], ['Hotel California', 'Eagles, 1976'], ['Purple Rain', 'Prince, 1984'], ['Smells Like Teen Spirit', 'Nirvana, 1991'], ['Viva la Vida', 'Coldplay, 2008'], ['Someone Like You', 'Adele, 2011']],
    weetje: 'Vannacht om twaalf uur begint hij weer. Wakker blijven dus.' },
  { id: 'curacao', wie: 5, cat: 'Curaçao', type: 'kaart', tijd: 30, kaart: 'carib', plek: [12.19, -68.99], schaal: 130, naam: 'Curaçao',
    titel: 'Waar ligt Curaçao?', sub: 'Pas op: Aruba en Bonaire liggen er vlak naast',
    weetje: 'Curaçao was dit jaar het kleinste land ooit op een WK voetbal, en pakte meteen een punt.' },

  { id: 'vlaggen', wie: 6, cat: 'Vlaggen', type: 'vlaggen', tijd: 45,
    titel: 'Welke vlag hoort bij…', tv: 'Negen landen, en overal dubbelgangers.',
    reeks: [['Ivoorkust', ['ci', 'ie', 'it', 'in']], ['Noorwegen', ['no', 'is', 'dk', 'fi']], ['Luxemburg', ['lu', 'nl', 'ru', 'py']], ['Indonesië', ['id', 'pl', 'at', 'pe']], ['Slovenië', ['si', 'sk', 'ru', 'cz']],
      ['Roemenië', ['ro', 'be', 'ml', 'co']], ['Nieuw-Zeeland', ['nz', 'au', 'gb', 'fr']], ['Palau', ['pw', 'jp', 'bd', 'gl']], ['Qatar', ['qa', 'bh', 'lv', 'pl']]],
    weetje: 'De vlaggen van Indonesië en Monaco zijn bijna gelijk. Die hebben we je bespaard.' },
  { id: 'brazilie', wie: 6, cat: 'Brazilië', type: 'hooghouden', tijd: 38, vast: 1,
    titel: 'Speel als een Braziliaan', sub: '25 tellen hooghouden op het strand van Rio',
    weetje: 'Brazilië werd vijf keer wereldkampioen. Niemand vaker.' },

  { id: 'darts', wie: 7, cat: 'WK Darts 2026', type: 'dartquiz', tijd: 60,
    titel: 'Gooi je pijl in het goede antwoord', tv: 'Zes vragen over het WK Darts 2026. Weten én mikken.',
    reeks: [
      ['Wie werd wereldkampioen?', ['Littler', 'Humphries', 'Van Gerwen', 'Anderson']],
      ['Wat werd het in de finale?', ['7-1', '7-3', '7-5', '7-6']],
      ['Van wie won Van Veen in de halve finale?', ['Anderson', 'Searle', 'Clayton', 'Hood']],
      ['Hoeveel pond kreeg de winnaar?', ['1 miljoen', '500.000', '750.000', '2 miljoen']],
      ['Hoeveel darters deden mee?', ['128', '96', '64', '72']],
      ['Wat is de hoogste finish?', ['170', '180', '167', '161']]
    ],
    weetje: 'Gian van Veen haalde de finale en hield er 400.000 pond aan over.' },
  { id: 'statistiek', wie: 7, cat: 'Statistiek', type: 'tel', tijd: 36, min: 10, max: 250, stap: 1, antwoord: 74, marge: 45, eenheid: 'ballen',
    titel: 'Hoeveel kerstballen zie je?', sub: 'Tellen lukt niet. Schatten wel.',
    weetje: 'Vaak zit het gemiddelde van de groep dichter bij dan de meeste losse gokken.' },

  { id: 'kinderboeken', finale: 1, wie: 8, cat: 'Kinderboeken', type: 'reeks', tijd: 45,
    soort: 'Emojiboeken', uitleg: 'Acht kinderboeken in emoji. Een fout kost een beetje.',
    titel: 'Welk kinderboek is dit?', tv: 'Acht boeken in emoji. Voorlezen mag, voorzeggen niet.',
    reeks: [
      ['🐛🍎🍰', ['Rupsje Nooitgenoeg', 'Kikker is verliefd', 'Boer Boris', 'Dikkie Dik']],
      ['🐺👓', ['Dolfje Weerwolfje', 'De Griezelbus', 'Roodkapje', 'De Gruffalo']],
      ['🍫🏭🎫', ['Sjakie en de chocoladefabriek', 'De GVR', 'Matilda', 'Pietje Bell']],
      ['🐱👩🏠', ['Minoes', 'Otje', 'Floddertje', 'Jip en Janneke']],
      ['👖⚔️⛪', ['Kruistocht in spijkerbroek', 'Koning van Katoren', 'Oorlogswinter', 'De brief voor de koning']],
      ['🐸💚🦆', ['Kikker is verliefd', 'De lelijke eend', 'Rupsje Nooitgenoeg', 'Nijntje']],
      ['🚒🏢🐦', ['Pluk van de Petteflet', 'Abeltje', 'Minoes', 'Brandweerman Sam']],
      ['✉️👑🐎', ['De brief voor de koning', 'Kruistocht in spijkerbroek', 'Koning van Katoren', 'Pinkeltje']]
    ],
    weetje: 'Nog één hoofdstuk dan. En daarna echt slapen.' },
  { id: 'pedagogiek', wie: 8, cat: 'Pedagogiek', type: 'koppel', tijd: 50,
    titel: 'Welk idee hoort bij welke denker?',
    paren: [['Montessori', 'Help mij het zelf te doen'], ['Pavlov', 'Bel, hond, kwijl'], ['Bowlby', 'Hechting'], ['Piaget', 'Ontwikkeling in fasen'], ['Vygotsky', 'Zone van de naaste ontwikkeling'], ['Skinner', 'Leren door beloning en straf']],
    weetje: 'Wie dit goed had, krijgt een sticker.' },

  { id: 'wk', finale: 1, wie: 9, cat: 'WK voetbal', type: 'volgorde', tijd: 45,
    titel: 'Welk WK-moment kwam eerst?', van2: 'Eerst', tot: 'Laatst',
    items: [['Cruijff verliest van Beckenbauer', '1974'], ['De Hand van God', '1986'], ['Bergkamp tegen Argentinië', '1998'], ['De kopstoot van Zidane', '2006'], ['Vuvuzela’s, overal vuvuzela’s', '2010'], ['De snoekduik van Van Persie', '2014']],
    weetje: 'Over strafschoppen praten we vanavond niet.' },
  { id: 'ruimte', wie: 9, cat: 'Ruimtevaart', type: 'landen', tijd: 48, vast: 1,
    titel: 'Zet de maanlander zacht neer',
    weetje: 'In april vlogen er voor het eerst sinds 1972 weer mensen om de maan.' },

  { id: 'nieuws', finale: 1, wie: 10, cat: 'Nieuws 2026', type: 'snel', tijd: 45, stijl: 'krant', knoppen: ['Verzonnen', 'Echt gebeurd'],
    soort: 'Echt of nepnieuws', uitleg: 'Is dit in 2026 echt gebeurd? Veeg naar links of rechts. Een fout kost een goed antwoord.',
    titel: 'Echt gebeurd in 2026, of verzonnen?', tv: 'Tien koppen op je telefoon. De helft komt van onze eigen redactie.',
    stellingen: [
      ['Kat zit zes dagen vast in spouwmuur', 1, 'In Amsterdam'], ['Koning opent snackbar in tuin van Soestdijk', 0], ['Klaas van Kruistum haalt wereldrecord op gemotoriseerde klomp', 1], ['Assen en Enschede ruilen van provincie', 0], ['Jamai Loman wint Maestro', 1, 'In februari'],
      ['Eiffeltoren tijdelijk verhuisd naar Lyon', 0], ['Goudvis vestigt afstandsrecord in eigen karretje', 1, 'Guinness keurde het goed'], ['NS rijdt hele maand zonder vertraging', 0, 'Haha'], ['Britten krijgen nieuwe premier: Andy Burnham', 1, 'Sinds 20 juli'], ['Oliebol met rozijnen officieel verboden', 0, 'Nog niet']
    ],
    weetje: 'De goudvis was niet bereikbaar voor commentaar.' },
  { id: 'police', wie: 10, cat: 'The Police', type: 'snel', tijd: 40, stijl: 'politie', knoppen: ['Sting solo', 'The Police'],
    soort: 'The Police of Sting?', uitleg: 'Is dit nummer van The Police of van Sting alleen? Veeg naar links of rechts. Een fout kost een goed antwoord.',
    titel: 'The Police of Sting solo?', tv: 'Zelfde stem, andere band. Aanhouden of laten gaan?',
    stellingen: [
      ['Message in a Bottle', 1], ['Fields of Gold', 0], ['So Lonely', 1], ['Englishman in New York', 0], ['Walking on the Moon', 1],
      ['Shape of My Heart', 0], ['Every Breath You Take', 1], ['Russians', 0], ['Can’t Stand Losing You', 1], ['Desert Rose', 0]
    ],
    weetje: 'Niet gebeld? Dan gaan we er stil vandoor. So lonely.' }
];

// Melodietjes voor de speeldoos: [toonhoogte, tellen]
window.LIEDJES = {
  jingle: [[71,1],[71,1],[71,2],[71,1],[71,1],[71,2],[71,1],[74,1],[67,1.5],[69,.5],[71,4],[72,1],[72,1],[72,1.5],[72,.5],[72,1],[71,1],[71,1],[71,.5],[71,.5],[74,1],[74,1],[72,1],[69,1],[67,4]],
  dennenboom: [[60,.5],[65,.75],[65,.25],[65,1.5],[67,.5],[69,.75],[69,.25],[69,1.5],[69,.5],[67,.5],[69,.5],[70,1],[64,1],[67,1],[65,1.5]],
  stille: [[67,1.5],[69,.5],[67,1],[64,3],[67,1.5],[69,.5],[67,1],[64,3],[74,2],[74,1],[71,3],[72,2],[72,1],[67,3]],
  wish: [[67,1],[72,1],[72,.5],[74,.5],[72,.5],[71,.5],[69,1],[69,1],[69,1],[74,1],[74,.5],[76,.5],[74,.5],[72,.5],[71,1],[67,1],[67,1],[76,1],[76,.5],[77,.5],[76,.5],[74,.5],[72,1],[69,1],[67,.5],[67,.5],[69,1],[74,1],[71,1],[72,2]],
  deck: [[79,1.5],[77,.5],[76,1],[74,1],[72,1],[74,1],[76,1],[72,1],[74,.5],[76,.5],[77,.5],[74,.5],[76,1.5],[74,.5],[72,1],[71,1],[72,2]]
};
