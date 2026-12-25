// Kerstquiz v3: 24 vragen door elkaar en een laatste vraag met inzet. Alleen de tv laadt dit bestand.
// {p0} tot {p6} zijn de spelers en {h0} tot {h2} de honden. De namen staan niet hier, maar
// achter het hekje in de link van het tv-scherm: /kerst/v3/tv#Naam,Naam,...;Hond,Hond,Hond
// Bij hints, reeks en pixel staat het goede antwoord vooraan; de tv husselt.

window.UITLEG = {
  koppel: 'Tik links, tik dan rechts wat erbij hoort. Elk goed paar telt.',
  volgorde: 'Tik alles aan in de goede volgorde.',
  kaart: 'Zet je speld op de kaart. Hoe dichterbij, hoe meer punten.',
  getal: 'Schuif naar jouw gok. Hoe dichterbij, hoe meer punten.',
  hints: 'Er komt steeds een hint bij. Gok vroeg voor meer punten, maar je hebt maar één kans.',
  woord: 'Zet de letters goed. Duurt het lang, dan krijg je hulp.',
  snel: 'Veeg naar links of rechts. Een fout kost een goed antwoord.',
  reeks: 'Acht keer kiezen, zo snel je kunt. Een fout kost een beetje.',
  penalty: 'Veeg de bal in het doel. Kijk waar de keeper loopt en schiet de andere kant op.',
  tennis: 'Schuif je racket heen en weer en houd de rally gaande. Je langste rally telt.',
  fiets: 'Tik links, rechts, links, rechts. Zo snel als je benen kunnen.',
  race: 'Tik links of rechts om van baan te wisselen. Botsen kost tijd.',
  zaag: 'Volg de stippellijn met je vinger. Netjes is belangrijker dan snel.',
  bord: 'Tik op een bord om op te scheppen. Niemand mag een leeg bord hebben, maar te vol is knoeien.',
  vang: 'Schuif {h0} heen en weer. Vang wat een hond mag eten en ontwijk de rest.',
  zoek: 'De honden hebben zich verstopt. Tik ze aan. Een misser kost tijd.',
  blaf: 'Kijk welke hond blaft en doe het na. Elke ronde komt er een blaf bij.',
  klok: 'Draai de wijzer naar de goede tijd. Het is hier acht uur ’s avonds.',
  budget: 'Tik gebouwen aan tot je precies op het bedrag uitkomt.',
  tijd: 'Houd de knop twintig tellen vast. Na drie tellen verdwijnt de klok.',
  mep: 'Tik de asperges zodra ze boven komen. Niet op {h2} tikken!',
  pixel: 'Het beeld wordt langzaam scherp. Hoe eerder je het ziet, hoe meer punten.'
};
window.SOORT = {
  koppel: 'Koppelen', volgorde: 'Zet op volgorde', kaart: 'Prik op de kaart', getal: 'Schat het getal', hints: 'Wie ben ik?', woord: 'Lettersoep',
  snel: 'Snelvuur', reeks: 'Snelle reeks', penalty: 'Strafschoppen', tennis: 'De rally', fiets: 'Bergop', race: 'Spoedrit', zaag: 'Zaagwerk',
  bord: 'Wie wil er nog?', vang: 'Hapje vangen', zoek: 'Verstoppertje', blaf: 'Blafconcert', klok: 'Hoe laat is het daar?', budget: 'Bouw een wijk',
  tijd: 'Handen wassen', mep: 'Asperges steken', pixel: 'Wat ziet de computer?'
};

window.VRAGEN = [
  // ---- Nieuws van 2026
  { id: 'tijdlijn', cat: 'Nieuws 2026', type: 'volgorde', tijd: 45, finale: 1,
    titel: 'Wat gebeurde dit jaar eerst?', van2: 'Eerst', tot: 'Laatst',
    items: [['Prinses Amalia wordt korporaal', '23 januari'], ['Stemmen voor de gemeenteraad', '18 maart'], ['WK asperges schillen', '24 mei'], ['De Tour de France begint', '4 juli'], ['Zverev wint de US Open', 'September'], ['Sinterklaas komt aan in Grave', '14 november']],
    weetje: 'Ja, het WK asperges schillen bestaat echt. En het was hier in het dorp.' },
  { id: 'krant', cat: 'Nieuws 2026', type: 'snel', tijd: 45, finale: 1, stijl: 'krant', knoppen: ['Verzonnen', 'Echt gebeurd'],
    soort: 'Echt of nepnieuws', uitleg: 'Is dit in 2026 echt gebeurd? Veeg naar links of rechts. Een fout kost een goed antwoord.',
    titel: 'Echt gebeurd in 2026, of verzonnen?', tv: 'Tien koppen op je telefoon. De helft komt van onze eigen redactie.',
    stellingen: [
      ['Labrador hangt was op en haalt wereldrecord', 1, 'Met wasknijpers'], ['Golden retriever gekozen tot burgemeester in Drenthe', 0, '{h0} wil wel'], ['Bewoners vinden koe naast de trampoline', 1, 'In Waspik'], ['Frikandel krijgt plek op werelderfgoedlijst', 0, 'Terecht zou het zijn'], ['Loslopende hond legt snelweg een kwartier stil', 1, 'De A28, in juli'],
      ['Kamer stemt voor verplichte siësta in de zomer', 0, 'Helaas'], ['Wasbeer reist per ongeluk mee naar Wit-Rusland', 1, 'Vanuit Amerika'], ['Weerman biedt heel Limburg excuses aan voor de regen', 0], ['Braadworst van 65.000 legoblokjes is grootste ter wereld', 1, 'Twee meter lang'], ['Zwitserland verkoopt een halve berg aan Nederland', 0, 'Te duur']
    ],
    weetje: 'Een hond die de was ophangt. {h0} en {h1} doen alsof ze niets horen.' },
  { id: 'emoji', cat: 'Nieuws 2026', type: 'reeks', tijd: 45, finale: 1,
    soort: 'Emojinieuws', uitleg: 'Acht keer nieuws uit 2026 in emoji. Een fout kost een beetje.',
    titel: 'Welk nieuws uit 2026 is dit?', tv: 'Acht keer nieuws in emoji. {p6} heeft intussen nog soep.',
    reeks: [
      ['🌑☀️😎', ['Zonsverduistering', 'Hittegolf', 'Zomertijd afgeschaft', 'Zonnebrillen verboden']],
      ['🎤🇳🇱🚫', ['Geen Nederland op het Songfestival', 'Karaokeverbod in de trein', 'Volkslied afgeschaft', 'Staking bij de radio']],
      ['🧊🛒💻', ['Vriezers in supermarkten gehackt', 'IJsjes alleen nog online', 'Kassa’s bevroren door kou', 'Laptop bij de diepvriespizza']],
      ['🚀🌕👨‍🚀', ['Mensen vliegen weer om de maan', 'Supermarkt opent op de maan', 'Volle maan afgelast', 'Hond in de ruimte']],
      ['🧊🚗🔴', ['Code rood door ijzel', 'Rode auto verboden', 'Elfstedentocht met de auto', 'IJs op de renbaan']],
      ['🎮⏳🌴', ['GTA 6 is er eindelijk', 'Gamen op recept', 'Schermverbod op vakantie', 'Spelcomputer op Bali gevonden']],
      ['⛸️🥇🔟', ['Tien keer goud op de Spelen', 'Tien baantjes trekken', 'Schaatsen tien euro duurder', 'Tien jaar geen ijs']],
      ['⚡🏠🕯️', ['22.000 huizen zonder stroom', 'Kaarsen in de aanbieding', 'Blikseminslag in kerk', 'Energie wordt gratis']]
    ],
    weetje: 'Emoji lezen is gewoon hiërogliefen, maar dan met meer aubergines.' },
  { id: 'amalia', cat: 'Nieuws 2026', type: 'hints', tijd: 50,
    titel: 'Wie ben ik?', opties: ['Prinses Amalia', 'Prinses Alexia', 'Koningin Máxima', 'Jutta Leerdam', 'Femke Kok', 'Prinses Ariane'],
    hints: ['In januari kreeg ik mijn eigen baret.', 'In april begon ik bij de luchtmacht.', 'Ik studeer rechten in Amsterdam.', 'Ik ben de oudste van drie zussen.', 'Later neem ik het bedrijf van mijn vader over.'],
    weetje: 'Korporaal, en later de baas van alle generaals.' },
  { id: 'winnaars', cat: 'Sport 2026', type: 'koppel', tijd: 50,
    titel: 'Wie won wat op de fiets of de baan?',
    paren: [['Parijs-Roubaix', 'Wout van Aert'], ['Wimbledon', 'Jannik Sinner'], ['US Open', 'Alexander Zverev'], ['Ronde van Spanje', 'Enric Mas'], ['Amstel Gold Race', 'Remco Evenepoel'], ['Australian Open', 'Carlos Alcaraz']],
    weetje: 'Drie met een racket, drie met een fiets. Niemand deed allebei.' },
  { id: 'tour', cat: 'Wielrennen', type: 'kaart', tijd: 30, kaart: 'eu', plek: [41.39, 2.17], schaal: 420, naam: 'Barcelona',
    titel: 'Waar begon dit jaar de Tour de France?', sub: 'Tip: niet in Frankrijk',
    weetje: 'De Tour begon in Barcelona. Omfietsen is ook fietsen.' },
  { id: 'huis', cat: 'Wonen', type: 'getal', tijd: 30, min: 250000, max: 850000, stap: 1000, antwoord: 499000, marge: 170000, eenheid: 'euro',
    titel: 'Wat kostte een gemiddeld koophuis in november?', sub: 'Bestaande woningen, heel Nederland',
    weetje: 'Het waren er 499.072, zegt het CBS. Die laatste 72 euro was de deurmat.' },
  { id: 'panenka', cat: 'Voetbal', type: 'woord', tijd: 60, woord: 'PANENKA',
    titel: 'Een strafschop met een boogje', sub: 'Heel Nederland zocht dit jaar op wat het is',
    weetje: 'Zacht door het midden, en dan doen alsof het de bedoeling was.' },

  // ---- Kiezen en koppelen
  { id: 'chatbot', cat: 'Kunstmatige intelligentie', type: 'snel', tijd: 45, stijl: 'chat', knoppen: ['Chatbot', 'Schoonmoeder'], neutraal: 1,
    soort: 'Chatbot of schoonmoeder?', uitleg: 'Wie zegt dit: de chatbot of een schoonmoeder? Veeg naar links of rechts. Een fout kost een goed antwoord.',
    titel: 'Wie zegt dit?', tv: 'Tien uitspraken. De ene weet alles, de andere is een computer.',
    stellingen: [
      ['Goede vraag! Hier zijn vijf opties.', 0], ['Neem nog wat, er is genoeg.', 1], ['Excuses voor de verwarring, je hebt helemaal gelijk.', 0, 'Hoor je de ander nooit zeggen'], ['Je ziet wat bleek. Eet je wel goed?', 1], ['Wil je dat ik dit in een tabel zet?', 0],
      ['Doe je een jas aan? Het is fris.', 1], ['Ik heb geen toegang tot actuele informatie.', 0, 'De ander wel. Altijd'], ['Ik heb maar wat extra gemaakt.', 1, 'Voor twaalf man'], ['Als taalmodel heb ik geen mening.', 0], ['Is dat alles wat je opschept?', 1]
    ],
    weetje: 'De chatbot heeft vijf opties. {p6} heeft vijf schalen.' },
  { id: 'vacature', cat: 'Werk', type: 'koppel', tijd: 55,
    soort: 'Vacature, vertaald', titel: 'Wat staat hier eigenlijk?', uitleg: 'Links staat vacaturetaal, rechts wat het echt betekent. Tik links, tik dan rechts.',
    paren: [['We zijn net een familie', 'Ruzie, maar met taart'], ['Marktconform salaris', 'Schrik niet van het bedrag'], ['Stressbestendig', 'Je doet drie banen'], ['Flexibele werktijden', 'Ook op zondagavond'], ['Informele sfeer', 'Er staat een tafeltennistafel'], ['Geen dag is hetzelfde', 'Niemand heeft een planning']],
    weetje: 'Eerlijke vacatures bestaan ook. Daar reageert alleen niemand op.' },
  { id: 'dokter', cat: 'Dokterstaal', type: 'koppel', tijd: 50,
    soort: 'Doktersbriefje', titel: 'Wat heeft de patiënt?', uitleg: 'Links het deftige woord, rechts gewoon Nederlands. Tik links, tik dan rechts.',
    paren: [['Epistaxis', 'Bloedneus'], ['Singultus', 'De hik'], ['Cutis anserina', 'Kippenvel'], ['Borborygmi', 'Rommelende buik'], ['Cerumen', 'Oorsmeer'], ['Hallux', 'Grote teen']],
    weetje: 'Met borborygmi hoef je hier niet rond te lopen. Er is altijd nog wat.' },
  { id: 'klok', cat: 'Op reis', type: 'klok', tijd: 60, steden: [['New York', 14], ['Kaapstad', 21], ['Bangkok', 2], ['Tokio', 4], ['Sydney', 6]],
    titel: 'Hier is het 20.00 uur. En daar?',
    weetje: 'Handig als je straks naar huis belt, {p2}. {p6} neemt altijd op.' },
  { id: 'budget', cat: 'Stad en geld', type: 'budget', tijd: 75, doel: 250, vast0: 8,
    posten: [['🏫', 'School', 86], ['🏘️', 'Rijtjeshuizen', 97], ['🌳', 'Park', 29], ['🐾', 'Dierenkliniek', 58], ['🍟', 'Frituur', 14], ['⚽', 'Voetbalveld', 35], ['🚲', 'Fietsbrug', 42], ['🏢', 'Appartementen', 113], ['🐕', 'Hondenveld', 9]],
    titel: 'Geef precies 25 miljoen uit', sub: 'Het hondenveld is verplicht, zegt {h2}',
    weetje: 'De begroting klopt. {p3} pinkt een traantje weg.' },
  { id: 'pixel', cat: 'Kunstmatige intelligentie', type: 'pixel', tijd: 60, vast: 1,
    titel: 'Wat zie je?', tv: 'De computer kijkt nog wat wazig. Zie jij het al?',
    reeks: [['🎾', ['Tennisbal', 'Citroen', 'Maan', 'Kerstbal']], ['🐕', ['Hond', 'Vos', 'Paard', 'Croissant']], ['🚑', ['Ambulance', 'IJskar', 'Camper', 'Koelkast']], ['🧳', ['Koffer', 'Broodrooster', 'Schatkist', 'Boekenkast']], ['🎅', ['Kerstman', 'Sinterklaas', 'Tomaat', 'Brandweerman']], ['🚴', ['Wielrenner', 'Skiër', 'Ruiter', 'Kapstok']]],
    weetje: 'Een computer heeft duizenden foto’s nodig om een hond te herkennen. {h1} ruikt het gewoon.' },

  // ---- Minigames
  { id: 'penalty', cat: 'Voetbal', type: 'penalty', tijd: 45, n: 5, titel: 'Vijf strafschoppen', sub: 'De keeper heeft al twee borden op', tv: 'Vijf strafschoppen. Juichen mag, glijden over het kleed niet.',
    weetje: 'De keeper vraagt een herkansing aan. Afgewezen.' },
  { id: 'tennis', cat: 'Tennis', type: 'tennis', tijd: 40, vast: 1, duur: 28, titel: 'Houd de bal in het spel', tv: 'Mis je hem? Dan is hij van {h1}.',
    weetje: '{h1} heeft alle gemiste ballen. Je krijgt ze niet terug.' },
  { id: 'fiets', cat: 'Wielrennen', type: 'fiets', tijd: 28, vast: 1, duur: 15, titel: 'Trap de Cauberg op', sub: 'Links, rechts, links, rechts', tv: 'Vijftien tellen klimmen. Met die kerstmaaltijd erbij.',
    weetje: 'Goed voor één hap toetje.' },
  { id: 'race', cat: 'Onderweg', type: 'race', tijd: 38, vast: 1, duur: 26, titel: 'Met zwaailicht door de drukte', tv: 'Haast! {p6} heeft het eten op tafel staan.',
    weetje: '{p5} rijdt dit al jaren zonder één kerstbal te raken.' },
  { id: 'zaag', cat: 'Klussen', type: 'zaag', tijd: 50, n: 3, titel: 'Zaag netjes langs de lijn', tv: 'Drie planken. Twee keer meten, één keer zagen.',
    weetje: '{p5} doet dit zonder stippellijn. En met een kop koffie in de andere hand.' },
  { id: 'bord', cat: 'Aan tafel', type: 'bord', tijd: 38, vast: 1, duur: 26, titel: 'Houd ieders bord gevuld', tv: 'Zeven borden, één opscheplepel. {p6} doet dit elke week.',
    weetje: 'Wie nu nog honger heeft, heeft niet goed naar {p6} geluisterd.' },
  { id: 'vang', cat: 'Dieren', type: 'vang', tijd: 36, vast: 1, duur: 26, titel: 'Wat mag {h0} eten?', sub: 'Vang het goede, ontwijk het foute', tv: 'Niet alles op de kersttafel is goed voor een hond.',
    weetje: 'Chocola, druiven en ui zijn giftig voor honden. Vraag maar aan {p4}.' },
  { id: 'zoek', cat: 'Dieren', type: 'zoek', tijd: 60, titel: 'Waar zijn de honden?', tv: '{h0}, {h1} en {h2} zijn zoek. Iemand moet ze vinden voor het toetje.',
    weetje: 'Ze zaten gewoon onder de tafel. Bij wie er het meest knoeit.' },
  { id: 'blaf', cat: 'Dieren', type: 'blaf', tijd: 80, vast: 1, titel: 'Doe de honden na', tv: 'Onthoud wie er blafte. Meeblaffen mag.',
    weetje: 'De buren denken er het hunne van.' },
  { id: 'tijd', cat: 'Gezondheid', type: 'tijd', tijd: 50, vast: 1, doel: 20, titel: 'Was je handen precies 20 tellen', sub: 'Loslaten als je denkt dat het twintig is', tv: 'Twintig tellen. Niet hardop tellen, dat is valsspelen.',
    weetje: 'Twintig tellen is twee keer ‘Lang zal hij leven’. Zachtjes, bij de kraan.' },
  { id: 'mep', cat: 'Uit het dorp', type: 'mep', tijd: 36, vast: 1, duur: 26, titel: 'Steek de asperges', sub: 'Maar laat {h2} met rust', tv: '{h2} is net nieuw en graaft graag mee.',
    weetje: 'Het is pas in april weer aspergetijd. Oefenen mag nu al.' }
];

// Melodietjes voor de speeldoos: [toonhoogte, tellen]
window.LIEDJES = {
  jingle: [[71,1],[71,1],[71,2],[71,1],[71,1],[71,2],[71,1],[74,1],[67,1.5],[69,.5],[71,4],[72,1],[72,1],[72,1.5],[72,.5],[72,1],[71,1],[71,1],[71,.5],[71,.5],[74,1],[74,1],[72,1],[69,1],[67,4]],
  dennenboom: [[60,.5],[65,.75],[65,.25],[65,1.5],[67,.5],[69,.75],[69,.25],[69,1.5],[69,.5],[67,.5],[69,.5],[70,1],[64,1],[67,1],[65,1.5]],
  stille: [[67,1.5],[69,.5],[67,1],[64,3],[67,1.5],[69,.5],[67,1],[64,3],[74,2],[74,1],[71,3],[72,2],[72,1],[67,3]],
  wish: [[67,1],[72,1],[72,.5],[74,.5],[72,.5],[71,.5],[69,1],[69,1],[69,1],[74,1],[74,.5],[76,.5],[74,.5],[72,.5],[71,1],[67,1],[67,1],[76,1],[76,.5],[77,.5],[76,.5],[74,.5],[72,1],[69,1],[67,.5],[67,.5],[69,1],[74,1],[71,1],[72,2]],
  deck: [[79,1.5],[77,.5],[76,1],[74,1],[72,1],[74,1],[76,1],[72,1],[74,.5],[76,.5],[77,.5],[74,.5],[76,1.5],[74,.5],[72,1],[71,1],[72,2]]
};
