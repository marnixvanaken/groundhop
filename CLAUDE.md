# GroundHop

Praat altijd Nederlands met de gebruiker, ook in korte antwoorden en stappenlijstjes.

Staat een wijziging op main, geef dan het pad naar het startbestand op de laptop.
Dat haalt de nieuwste versie op. Sluit eerst een open GroundHop-venster; anders
opent hij alleen de app en werkt hij niets bij.

    C:\Users\marni\groundhop\GroundHop.bat

## Collecties

De albums (clubs en stadions per competitie) volgen altijd het lopende seizoen.

- Op 1 januari en 1 juli haalt `collecties_vul.py` alle lijsten opnieuw op bij
  Transfermarkt, elk voor zijn eigen seizoen: een competitie van augustus tot mei
  wisselt op 1 juli (2026/27, dan 2027/28), een in een kalenderjaar (Noorwegen,
  Brazilië) op 1 januari (2026, dan 2027). Dat gaat elk jaar vanzelf; zet nergens
  een seizoen met de hand vast.
- Zag de gebruiker drie clubs die nu in dezelfde competitie spelen, dan krijgt die
  competitie vanzelf een album, met het vlaggetje van het land. Bekers, Europese
  toernooien, landenteams en jeugdteams tellen niet mee. Een album blijft staan.
- De vaste competities en hun terugvallijsten staan in `data/collecties.json`; wat
  de laptop ophaalt, staat in `data/collecties_seizoen.json`. Vanuit de cloud is
  Transfermarkt niet bereikbaar: de juiste lijsten komen van de laptop.
- Test: `python3 test/collecties.test.py`.

## Desktop

Vanaf 900 pixels breed is GroundHop een schermvullend dashboard: de tabbalk
wordt een zijbalk (smal tot 1440 pixels, daarboven met namen), en de kaarten
staan in kolommen. Alles zit in één laag onderin `app/groundhop.css` en in
`metselwerk()` in `app/groundhop.js`; op een telefoon verandert er niets.

- Elk scherm krijgt vanzelf het metselwerk. Wat de volle breedte moet nemen,
  krijgt `.breed`; de rijen in een `.rijen` daarbinnen lopen dan in kolommen.
- Home heeft een eigen raster (`data-indeling="eigen"` op main, CSS in
  `index.html`): twee, drie of vier kolommen, tot de onderkant van het scherm.
- Test: `node test/breedte.test.mjs --desktop` (zonder `--desktop`: telefoon).

## Home Assistant

`homeassistant/groundhop/` is een add-on die GroundHop dag en nacht draait op een
Home Assistant (de Green van de gebruiker), met de nachtronde van `server.py`. De
repo is via `repository.yaml` als add-on-repository toe te voegen. Bij elke start
haalt `run.sh` de nieuwste versie op en start het `opstarten.py`, net als
`GroundHop.bat`. Draait GroundHop op de Green, dan werkt hij zichzelf bij:
`zelf_bijwerken` in `server.py` kijkt elk uur of er nieuwe code op main staat
(data telt niet) en stopt de server dan met code 75 zodra er niets loopt;
`opstarten.py` begint dan opnieuw. Een herstart van de add-on werkt hem meteen
bij. De uitleg voor de gebruiker staat in `DOCS.md`.

- Test: `python3 test/homeassistant.test.py` en `python3 test/zelf_bijwerken.test.py`.
