#!/usr/bin/env python3
"""
In de buurt: welke wedstrijden de komende weken gespeeld worden, en waar.

Draait op de server (de Green of de laptop; elke nacht, of met de knop op het
scherm In de buurt) en
schrijft data/in_de_buurt.json. Die gaat live zoals de rest van je data; de app
rekent daarna op je telefoon zelf uit wat er binnen je straal valt. Zo werkt
het scherm ook op de live site, waar je locatie wél mag worden opgevraagd (een
browser geeft die alleen aan https of localhost).

Werkwijze
---------
1. Per competitie in COMPETITIES de clubs en hun stadion, één keer per seizoen
   (dezelfde pagina's als de albums: collecties_vul.py).
2. Per club het speelschema van dit seizoen, net als Toevoegen. Dat bevat ook
   beker- en Europese duels, en de thuisclub zegt waar er gespeeld wordt.
   Bekerduels bij een club buiten de lijst (een amateurclub in de KNVB Beker)
   gaan mee als die club een plek op de kaart heeft.
3. Een coördinaat per stadion, één keer, in deze volgorde:
     buurt_plekken.json  met de hand opgezocht, per club (zie hieronder)
     venue_coords.json   je eigen, met de hand nagelopen lijst
     Wikidata            de club met dit Transfermarkt-nummer → zijn thuisstadion
     OpenStreetMap       de stadionnaam in het land van de competitie
   Kent Wikidata een club buiten de lijsten niet, dan komt de stadionnaam van
   zijn clubpagina bij Transfermarkt, en de plek van OpenStreetMap.
   Wat gevonden is staat in data/buurt_stadions.json.

   Vindt geen van allen een club, dan hoort hij in data/buurt_plekken.json,
   op zijn Transfermarkt-nummer: met lat en lon, of met een adres (of een
   lijst adressen, de eerste die OpenStreetMap kent telt). "zeker": false
   geeft het duel een ± in de app. Dat bestand schrijft alleen git, nooit de
   server; buurt_stadions.json zet de server zelf live, en daar zou een
   wijziging met de hand bij de volgende nacht verdwijnen.

Twijfel wordt niet opgeslagen. Lukt een speelschema niet, dan blijven de duels
van die club uit de vorige ronde staan. Lukt er geen enkel, dan blijft het hele
bestand zoals het was.

Gebruik
-------
    python3 buurt.py                 # alles ophalen (± 15 minuten)
    python3 buurt.py --opnieuw       # ook de clublijsten opnieuw ophalen
    python3 buurt.py --club 383      # toon wat de parser van één club leest
    python3 buurt.py --rond 51.44,5.47,50   # wat er nu binnen 50 km staat
    python3 buurt.py --zelftest
"""

from __future__ import annotations

import errno
import json
import math
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

UITVOER = Path("data/in_de_buurt.json")
STADIONS = Path("data/buurt_stadions.json")
VOORTGANG = Path("data/buurt_voortgang.json")
VENUE_COORDS = Path("data/venue_coords.json")
HANDMATIG = Path("data/buurt_plekken.json")
DEBUG = Path("data/tm_debug")

# Zo ver vooruit: genoeg om een weekend te plannen, en klein genoeg voor een
# telefoon. Het venster schuift elke nacht op.
DAGEN = 60

# De competities waarvan de clubs meedoen, met hun niveau in hun land. Elke
# club brengt zijn hele speelschema mee: beker en Europa dus ook. Een
# competitie erbij kost een minuut per nacht (een speelschema per club).
# De Regionalliga West (RLW) stond erin, maar Transfermarkt gaf op die code
# geen clubs; een nieuwe code eerst proberen met --club op een van zijn clubs.
#   code op Transfermarkt, naam, land (voor OpenStreetMap), niveau
COMPETITIES = [
    ("NL1", "Eredivisie", "nl", 1),
    ("NL2", "Keuken Kampioen Divisie", "nl", 2),
    ("NTD", "Tweede Divisie", "nl", 3),
    ("BE1", "Jupiler Pro League", "be", 1),
    ("BE2", "Challenger Pro League", "be", 2),
    ("L1", "Bundesliga", "de", 1),
    ("L2", "2. Bundesliga", "de", 2),
    ("L3", "3. Liga", "de", 3),
    ("FR1", "Ligue 1", "fr", 1),
    ("FR2", "Ligue 2", "fr", 2),
]

# Competities die niet in de lijst staan maar wel in een speelschema opduiken.
# Play-offs horen bij het niveau waar ze om gaan; de supercup is een beker.
NIVEAU_EXTRA = {"EJPL": 1, "POBE": 1, "PON2": 2, "NLSC": "beker"}
EUROPA = {"CL", "CLQ", "EL", "ELQ", "UCOL", "UCOQ", "ECLQ", "19YL", "USC"}
NIVEAU = {code: niveau for code, _, _, niveau in COMPETITIES} | NIVEAU_EXTRA
# Transfermarkt zet de naam niet altijd in de rij; deze kennen we zelf.
NAMEN = {code: naam for code, naam, _, _ in COMPETITIES} | {
    "CL": "Champions League", "EL": "Europa League", "UCOL": "Conference League",
    "NLP": "KNVB Beker", "DFB": "DFB-Pokal", "FRCF": "Coupe de France"}

MIN_CLUBS, MAX_CLUBS = 12, 24
WACHT_OPNIEUW = 20        # seconden voor een tweede poging op een speelschema
STOP_NA = 5               # zoveel clubs achter elkaar mislukt: stoppen
OPNIEUW_PROBEREN = 30     # dagen voordat een stadion zonder plek weer gezocht wordt

# Wikidata en OpenStreetMap willen weten wie er vraagt; geen persoonsgegevens.
UA = "GroundHop/1.0 (persoonlijke voetbalapp)"


# ─── Kleine hulp ─────────────────────────────────────────────────────────────

def plat(tekst) -> str:
    """Alleen letters en cijfers, zonder accenten: 'Stadion "Galgenwaard"' en
    'Stadion Galgenwaard' zijn dan hetzelfde."""
    t = unicodedata.normalize("NFKD", str(tekst or "")).encode("ascii", "ignore").decode()
    return "".join(c for c in t.lower() if c.isalnum())


def afstand_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Hemelsbreed, over de bol."""
    (la1, lo1), (la2, lo2) = [(math.radians(x), math.radians(y)) for x, y in (a, b)]
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def lees_json(pad: Path, anders):
    try:
        return json.loads(pad.read_text("utf-8"))
    except (OSError, ValueError):
        return anders


def schrijf_json(pad: Path, data, inspringen=None):
    """Nooit half: lukt het schrijven niet, dan blijft het oude bestand heel."""
    import opslaan
    opslaan.schrijf(pad, json.dumps(data, ensure_ascii=False, indent=inspringen) + "\n")


def voortgang(stap: str, klaar: int = 0, totaal: int = 0):
    """Voor het scherm: hoe ver de laptop is."""
    try:
        schrijf_json(VOORTGANG, {"stap": stap, "klaar": klaar, "totaal": totaal,
                                 "tijd": datetime.now().isoformat(timespec="seconds")})
    except OSError:
        pass


def niveau_van(comp: dict | None, standaard):
    """Het niveau van een duel: 1, 2, 3, 4, 'beker' of 'europa'.

    Een bekende competitie heeft het hare. Een UEFA-toernooi of een beker
    herken je ook zonder lijst. De rest (een competitie die er niet in staat)
    krijgt het niveau van de liga van de thuisclub.
    """
    if not comp:
        return standaard
    code = comp.get("code") or ""
    if code in NIVEAU:
        return NIVEAU[code]
    if code in EUROPA or "uefa" in (comp.get("naam") or "").lower():
        return "europa"
    if comp.get("beker"):
        return "beker"
    return standaard


# ─── Duels verzamelen ────────────────────────────────────────────────────────

def verzamel(schemas: dict[int, list[dict]], clubs: dict[int, dict],
             vandaag: str, tot: str) -> tuple[list[dict], dict, dict]:
    """Van speelschema's per club naar één lijst duels in het venster.

    schemas: {club-id: rijen uit transfermarkt_map.speelschema}
    clubs:   {club-id: {'naam', 'niveau', ...}} — de clubs uit COMPETITIES

    Een duel staat in de schema's van beide clubs; het telt één keer. Waar hij
    gespeeld wordt zegt de thuisclub. Een rij zonder thuis/uit valt af: dan is
    niet te zeggen in welk stadion.

    Geeft (duels, competities, clubnamen).
    """
    duels, comps, namen = {}, {}, {}
    for club_id, rijen in schemas.items():
        eigen = clubs.get(club_id) or {}
        if eigen.get("naam"):
            namen[club_id] = eigen["naam"]
        for w in rijen or []:
            if w.get("uitslag") or not (vandaag <= (w.get("date") or "") <= tot):
                continue
            tegen = (w.get("clubs") or [None])[0]
            if not tegen or not tegen.get("id"):
                continue
            if w.get("kant") == "thuis":
                thuis, uit = club_id, tegen["id"]
            elif w.get("kant") == "uit":
                thuis, uit = tegen["id"], club_id
            else:
                continue
            namen.setdefault(tegen["id"], tegen.get("name") or "?")

            comp = w.get("comp") or None
            # Zonder competitie (de parser vond hem niet) het niveau van de
            # liga van de thuisclub, of anders van de club zelf.
            standaard = (clubs.get(thuis) or eigen).get("niveau")
            code = comp["code"] if comp else None
            if code and code not in comps:
                comps[code] = {"naam": comp.get("naam") or NAMEN.get(code) or code,
                               "niveau": niveau_van(comp, standaard)}
            elif code and comp.get("naam") and comps[code]["naam"] == code:
                comps[code]["naam"] = comp["naam"]

            oud = duels.get(w["match_id"])
            nieuw = {"id": w["match_id"], "d": w["date"], "t": w.get("tijd"),
                     "h": thuis, "a": uit, "c": code,
                     "n": None if code else standaard}
            # Twee keer gezien: wat de ene kant mist, vult de andere aan.
            if oud:
                for k in ("t", "c"):
                    oud[k] = oud[k] or nieuw[k]
                if oud["c"]:
                    oud["n"] = None
            else:
                duels[w["match_id"]] = nieuw
    lijst = sorted(duels.values(), key=lambda d: (d["d"], d["t"] or "99", d["id"]))
    return lijst, comps, namen


# ─── Plekken ─────────────────────────────────────────────────────────────────

PUNT_RE = re.compile(r"Point\(\s*([-\d.eE]+)\s+([-\d.eE]+)\s*\)")


def lees_punt(wkt: str | None) -> tuple[float, float] | None:
    """'Point(5.4674 51.4417)' → (51.4417, 5.4674). Wikidata zet lengte voorop."""
    m = PUNT_RE.search(wkt or "")
    if not m:
        return None
    lon, lat = float(m.group(1)), float(m.group(2))
    return (lat, lon) if -90 <= lat <= 90 and -180 <= lon <= 180 else None


def eigen_plekken() -> dict[str, dict]:
    """venue_coords.json op platte naam, aliassen inbegrepen."""
    uit = {}
    for v in lees_json(VENUE_COORDS, {}).get("venues", []):
        for naam in [v["name"], *v.get("aliases", []), v.get("display")]:
            if naam:
                uit[plat(naam)] = v
    return uit


def kies_stadion(kandidaten: list[dict], tm_naam: str | None) -> dict | None:
    """Een club met meer dan één stadion zonder einddatum bij Wikidata: het
    stadion waarvan de naam op die van Transfermarkt lijkt, anders het eerste."""
    if not kandidaten:
        return None
    doel = plat(tm_naam)
    if doel:
        for k in kandidaten:
            n = plat(k["naam"])
            if n and (n == doel or (len(n) >= 5 and n in doel) or (len(doel) >= 5 and doel in n)):
                return k
    return kandidaten[0]


def wikidata_antwoord(data: dict, tm_namen: dict[int, str | None]) -> dict[int, dict]:
    """Leest het SPARQL-antwoord: {club-id: {'stadion', 'lat', 'lon', 'bron'}}.

    Een stadion met een plek gaat voor; heeft Wikidata alleen de plek van de
    club zelf, dan die (meestal de stad, dus 'controleren').
    """
    stadions, club_plek = {}, {}
    for r in data.get("results", {}).get("bindings", []):
        try:
            cid = int(r["tm"]["value"])
        except (KeyError, ValueError):
            continue
        punt = lees_punt((r.get("vcoord") or {}).get("value"))
        if punt:
            naam = (r.get("venueLabel") or {}).get("value") or ""
            if re.fullmatch(r"Q\d+", naam):      # geen label in onze talen
                naam = ""
            lijst = stadions.setdefault(cid, [])
            if not any(k["lat"] == punt[0] and k["lon"] == punt[1] for k in lijst):
                lijst.append({"naam": naam, "lat": punt[0], "lon": punt[1]})
        cpunt = lees_punt((r.get("ccoord") or {}).get("value"))
        if cpunt:
            club_plek.setdefault(cid, cpunt)
    uit = {}
    for cid in set(stadions) | set(club_plek):
        k = kies_stadion(stadions.get(cid, []), tm_namen.get(cid))
        if k:
            uit[cid] = {"stadion": k["naam"] or None, "lat": k["lat"], "lon": k["lon"],
                        "bron": "wikidata"}
        else:
            lat, lon = club_plek[cid]
            uit[cid] = {"stadion": None, "lat": lat, "lon": lon, "bron": "wikidata-club"}
    return uit


SPARQL = """
SELECT ?tm ?venueLabel ?vcoord ?ccoord WHERE {
  VALUES ?tm { %s }
  ?club wdt:P7223 ?tm .
  OPTIONAL {
    ?club p:P115 ?st . ?st ps:P115 ?venue .
    FILTER NOT EXISTS { ?st pq:P582 ?eind . }
    ?venue wdt:P625 ?vcoord .
  }
  OPTIONAL { ?club wdt:P625 ?ccoord . }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "nl,en,de,fr,es,it,pt". }
}"""


def wikidata(tm_namen: dict[int, str | None]) -> dict[int, dict]:
    """Thuisstadion en plek bij Wikidata, op Transfermarkt-nummer (P7223).
    Eén vraag per honderd clubs."""
    uit, ids = {}, sorted(tm_namen)
    for i in range(0, len(ids), 100):
        deel = ids[i:i + 100]
        vraag = SPARQL % " ".join(f'"{x}"' for x in deel)
        verzoek = urllib.request.Request(
            "https://query.wikidata.org/sparql",
            data=urllib.parse.urlencode({"query": vraag}).encode(),
            headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
        try:
            with urllib.request.urlopen(verzoek, timeout=60) as r:
                uit.update(wikidata_antwoord(json.loads(r.read().decode("utf-8")),
                                             {x: tm_namen[x] for x in deel}))
        except Exception as e:
            print(f"    ! Wikidata: {type(e).__name__}: {e}")
        time.sleep(1)
    return uit


# Een sportpark staat op de kaart vaak als recreatieterrein.
OSM_SOORT = {"stadium", "sports_centre", "pitch", "track", "recreation_ground"}


def zoeknamen(stadion: str) -> list[str]:
    """Hoe een stadion op de kaart kan heten. Transfermarkt zet er
    aanhalingstekens en een tweede naam tussen haakjes bij
    ('Sportpark "De Kalverhoek" (AFAS Trainingscomplex)'); op de kaart staat
    het zonder, onder de ene of de andere naam."""
    kaal = re.sub(r'["„“”]', "", stadion)
    uit = []
    for naam in [re.sub(r"\([^)]*\)", " ", kaal), *re.findall(r"\(([^)]*)\)", kaal)]:
        naam = " ".join(naam.split())
        if len(naam) > 2 and naam not in uit:
            uit.append(naam)
    return uit


def nominatim(tekst: str, land: str | None, aantal: int) -> list[dict] | None:
    """Een zoekvraag aan OpenStreetMap. None als het niet lukte."""
    q = {"q": tekst, "format": "jsonv2", "limit": aantal}
    if land:
        q["countrycodes"] = land
    verzoek = urllib.request.Request(
        "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(q),
        headers={"User-Agent": UA, "Accept-Language": "nl,en"})
    try:
        with urllib.request.urlopen(verzoek, timeout=30) as r:
            return json.loads(r.read().decode("utf-8")) or []
    except Exception as e:
        print(f"    ! OpenStreetMap: {type(e).__name__}: {e}")
        return None
    finally:
        time.sleep(1.1)             # hun regel: hooguit één vraag per seconde


def openstreetmap(stadion: str, land: str | None) -> tuple[float, float] | None:
    """De stadionnaam bij OpenStreetMap, binnen het land van de competitie.
    Een sportterrein gaat voor op een straat of halte met dezelfde naam."""
    for naam in zoeknamen(stadion):
        treffers = nominatim(naam, land, 5)
        if treffers is None:
            return None
        beste = next((t for t in treffers if t.get("type") in OSM_SOORT), None)
        if beste:
            return float(beste["lat"]), float(beste["lon"])
    return None


def adres_punt(adressen: list[str], land: str | None) -> tuple[float, float] | None:
    """Het eerste adres (of de eerste plaats) dat OpenStreetMap kent. Een adres
    is geen stadionnaam: elk soort antwoord telt."""
    for adres in adressen:
        treffers = nominatim(adres, land, 1)
        if treffers is None:
            return None
        if treffers:
            return float(treffers[0]["lat"]), float(treffers[0]["lon"])
    return None


def handmatige_plekken() -> dict[str, dict]:
    """data/buurt_plekken.json: per Transfermarkt-nummer een stadion dat met de
    hand is opgezocht, voor clubs die Wikidata en OpenStreetMap niet vinden."""
    return {str(k): v for k, v in lees_json(HANDMATIG, {}).get("clubs", {}).items()
            if isinstance(v, dict) and not str(k).startswith("_")}


def is_handmatig(c: dict) -> bool:
    return str(c.get("bron") or "").startswith("handmatig")


def handmatig_toepassen(c: dict, h: dict, land: str | None) -> None:
    """Zet de plek uit buurt_plekken.json in de cache. Een adres wordt één keer
    opgezocht en onthouden; pas als het adres verandert, opnieuw."""
    if h.get("stadion"):
        c["stadion"] = h["stadion"]
    c["bron"] = "handmatig" if h.get("zeker", True) else "handmatig-ongeveer"
    c.pop("geprobeerd", None)
    if h.get("lat") is not None and h.get("lon") is not None:
        c.update(lat=float(h["lat"]), lon=float(h["lon"]))
        return
    adressen = h.get("adres") or []
    adressen = [adressen] if isinstance(adressen, str) else list(adressen)
    if not adressen:
        return
    if c.get("hand_adres") != adressen or not c.get("hand_punt"):
        punt = adres_punt(adressen, h.get("land") or land)
        if not punt:
            for weg in ("lat", "lon"):
                c.pop(weg, None)
            print(f"    ? adres niet gevonden: {adressen[0]} ({c.get('naam')})")
            return
        c["hand_adres"], c["hand_punt"] = adressen, [round(punt[0], 5), round(punt[1], 5)]
    c["lat"], c["lon"] = c["hand_punt"]


def stadion_van_club(club_id: int) -> str | None:
    """De stadionnaam op de clubpagina bij Transfermarkt. Voor een club buiten
    de lijsten, zoals een amateurclub in de beker, die Wikidata niet kent."""
    from collecties_vul import lees_stadions
    from transfermarkt_map import wacht
    from transfermarkt_poc import BASE, fetch, soep

    try:
        html = fetch(f"{BASE}/x/startseite/verein/{club_id}")
    except SystemExit:
        return None
    finally:
        wacht()
    return lees_stadions(html, soep).get(club_id)


def zoek_plekken(nodig: dict[int, dict], cache: dict, vandaag: date) -> None:
    """Vult cache['clubs'][id] aan met lat/lon voor elk stadion dat nog geen plek heeft.

    nodig: {club-id: {'naam', 'stadion' (van Transfermarkt of None), 'land'}}
    """
    clubs = cache.setdefault("clubs", {})
    eigen = eigen_plekken()
    hand = handmatige_plekken()
    open_ = {}
    for cid, info in nodig.items():
        c = clubs.setdefault(str(cid), {})
        if str(cid) in hand:
            for k in ("naam", "land"):
                if info.get(k):
                    c[k] = info[k]
            handmatig_toepassen(c, hand[str(cid)], info.get("land"))
            continue
        for k in ("naam", "stadion", "land"):
            if info.get(k) and not is_handmatig(c):
                # Een andere stadionnaam dan vorige keer (verhuisd, of een
                # nieuwe sponsor): dan ook opnieuw zoeken waar het ligt.
                if k == "stadion" and c.get("stadion") and c["stadion"] != info[k]:
                    for weg in ("lat", "lon", "bron", "geprobeerd"):
                        c.pop(weg, None)
                c[k] = info[k]
        if c.get("lat") is not None:
            continue
        v = eigen.get(plat(c.get("stadion")))
        if v:
            c.update(lat=v["lat"], lon=v["lon"], bron="venue_coords")
            continue
        geprobeerd = c.get("geprobeerd")
        if geprobeerd and (vandaag - date.fromisoformat(geprobeerd)).days < OPNIEUW_PROBEREN:
            continue
        open_[cid] = c

    if not open_:
        return
    print(f"  plekken zoeken voor {len(open_)} stadions")
    gevonden = wikidata({cid: c.get("stadion") for cid, c in open_.items()})
    for cid, g in gevonden.items():
        c = open_.get(cid)
        if c is None:
            continue
        c.update(lat=round(g["lat"], 5), lon=round(g["lon"], 5), bron=g["bron"])
        if not c.get("stadion") and g.get("stadion"):
            c["stadion"] = g["stadion"]
    tm_mislukt = 0
    for cid, c in open_.items():
        if c.get("lat") is not None:
            c.pop("geprobeerd", None)
            continue
        # Geen naam: die staat op de clubpagina. Houdt Transfermarkt ons een
        # paar keer tegen, dan de volgende keer verder.
        if not c.get("stadion") and tm_mislukt < 3:
            c["stadion"] = stadion_van_club(int(cid))
            tm_mislukt = 0 if c["stadion"] else tm_mislukt + 1
            v = eigen.get(plat(c.get("stadion")))
            if v:
                c.update(lat=v["lat"], lon=v["lon"], bron="venue_coords")
                c.pop("geprobeerd", None)
                continue
        punt = openstreetmap(c["stadion"], c.get("land")) if c.get("stadion") else None
        if punt:
            c.update(lat=round(punt[0], 5), lon=round(punt[1], 5), bron="openstreetmap")
            c.pop("geprobeerd", None)
        else:
            c["geprobeerd"] = vandaag.isoformat()
            print(f"    ? geen plek voor {c.get('stadion') or '(geen stadionnaam)'} ({c.get('naam')})")


# ─── Transfermarkt ───────────────────────────────────────────────────────────

def haal_clublijst(code: str, jaar: int, dump: bool) -> list[dict] | None:
    """De clubs van een competitie met hun stadion: [{'naam', 'tm', 'stadion'}].
    None als het niet lukte of het aantal niet klopt."""
    from collecties_vul import lees_clubs, lees_stadions
    from transfermarkt_map import wacht
    from transfermarkt_poc import BASE, fetch, soep

    try:
        html = fetch(f"{BASE}/x/startseite/wettbewerb/{code}/saison_id/{jaar}",
                     DEBUG if dump else None, f"{code}-{jaar}-clubs")
    except SystemExit as e:
        print(f"    ! {e}")
        return None
    clubs = lees_clubs(html, jaar, soep)
    if not MIN_CLUBS <= len(clubs) <= MAX_CLUBS:
        print(f"    ! {len(clubs)} clubs gevonden voor {code}, dat klopt niet")
        return None
    wacht()
    stadions = {}
    try:
        stadions = lees_stadions(fetch(f"{BASE}/x/stadien/wettbewerb/{code}/saison_id/{jaar}",
                                       DEBUG if dump else None, f"{code}-{jaar}-stadions"), soep)
    except SystemExit as e:
        print(f"    ! stadionpagina: {e}")
    for c in clubs:
        if c["tm"] not in stadions:
            wacht()
            try:
                html = fetch(f"{BASE}/x/startseite/verein/{c['tm']}/saison_id/{jaar}")
                stadions.update({k: v for k, v in lees_stadions(html, soep).items() if k == c["tm"]})
            except SystemExit:
                pass
        c["stadion"] = stadions.get(c["tm"])
    return clubs


def clublijsten(cache: dict, jaar: int, opnieuw: bool, dump: bool) -> dict[int, dict]:
    """{club-id: {'naam', 'stadion', 'land', 'niveau', 'comp'}} voor alle COMPETITIES.

    Eén keer per seizoen opgehaald. Lukt een competitie niet, dan blijft de
    lijst van vorig seizoen staan: liever een paar oude clubs dan geen.
    """
    from transfermarkt_map import wacht

    comps = cache.setdefault("competities", {})
    for code, naam, land, _ in COMPETITIES:
        huidig = comps.get(code) or {}
        if huidig.get("seizoen") == jaar and huidig.get("clubs") and not opnieuw:
            continue
        print(f"  {naam} {jaar}/{(jaar + 1) % 100:02d}: clubs en stadions")
        lijst = haal_clublijst(code, jaar, dump)
        if lijst is None:
            print("    ! de vorige lijst blijft staan" if huidig.get("clubs") else "    ! overgeslagen")
            continue
        comps[code] = {"seizoen": jaar, "clubs": [c["tm"] for c in lijst]}
        for c in lijst:
            info = cache.setdefault("clubs", {}).setdefault(str(c["tm"]), {})
            if not is_handmatig(info):
                if info.get("stadion") and c.get("stadion") and info["stadion"] != c["stadion"]:
                    for weg in ("lat", "lon", "bron", "geprobeerd"):
                        info.pop(weg, None)
                info["stadion"] = c.get("stadion") or info.get("stadion")
            info.update(naam=c["naam"], land=land)
        wacht()
    cache["seizoen"] = jaar

    uit = {}
    for code, naam, land, niveau in COMPETITIES:
        for cid in (comps.get(code) or {}).get("clubs", []):
            info = cache["clubs"].get(str(cid), {})
            uit.setdefault(cid, {"naam": info.get("naam"), "stadion": info.get("stadion"),
                                 "land": land, "niveau": niveau, "comp": code})
    return uit


# ─── Hoofdprogramma ──────────────────────────────────────────────────────────

def uitvoer(duels: list[dict], comps: dict, namen: dict, cache: dict,
            vandaag: date, tot: date) -> dict:
    """Het bestand voor de app. Een duel zonder plek kan de app niet plaatsen
    en valt weg; hoeveel dat er zijn, staat erbij."""
    stadions, mee = {}, []
    for d in duels:
        c = cache.get("clubs", {}).get(str(d["h"])) or {}
        if c.get("lat") is None:
            continue
        stadions[str(d["h"])] = {
            "naam": c.get("stadion") or f"Stadion van {namen.get(d['h']) or c.get('naam') or '?'}",
            "lat": c["lat"], "lon": c["lon"],
            # Een plek uit OpenStreetMap of van de club (de stad) kan ernaast liggen.
            "zeker": c.get("bron") in ("venue_coords", "wikidata", "handmatig"),
        }
        mee.append(d)
    gebruikt = {d["h"] for d in mee} | {d["a"] for d in mee}
    return {
        "opgehaald": datetime.now().isoformat(timespec="seconds"),
        "vanaf": vandaag.isoformat(), "tot": tot.isoformat(),
        "competities": {k: v for k, v in comps.items() if any(d["c"] == k for d in mee)},
        "clubs": {str(k): v for k, v in namen.items() if k in gebruikt},
        "stadions": stadions,
        "wedstrijden": mee,
        "zonder_plek": len(duels) - len(mee),
    }


def oude_duels(club_id: int, vorige: dict, vandaag: str) -> list[dict]:
    """De duels van een club uit de vorige ronde, terug in de vorm van een
    speelschema, voor als zijn schema nu niet op te halen is."""
    uit = []
    for d in vorige.get("wedstrijden", []):
        if d["d"] < vandaag or club_id not in (d["h"], d["a"]):
            continue
        thuis = d["h"] == club_id
        tegen = d["a"] if thuis else d["h"]
        comp = vorige.get("competities", {}).get(d["c"]) if d.get("c") else None
        uit.append({"match_id": d["id"], "date": d["d"], "tijd": d.get("t"),
                    "kant": "thuis" if thuis else "uit", "uitslag": None,
                    "clubs": [{"id": tegen, "name": vorige.get("clubs", {}).get(str(tegen), "?")}],
                    "comp": {"code": d["c"], "naam": comp["naam"] if comp else d["c"],
                             "beker": comp and comp.get("niveau") == "beker"} if d.get("c") else None})
    return uit


def haal_alles(opnieuw: bool = False, dump: bool = False) -> int:
    import transfermarkt_map as tmap

    vandaag = date.today()
    tot = vandaag + timedelta(days=DAGEN)
    jaar = tmap.huidig_seizoen(vandaag)
    cache = lees_json(STADIONS, {})
    vorige = lees_json(UITVOER, {})

    voortgang("clubs")
    clubs = clublijsten(cache, jaar, opnieuw, dump)
    schrijf_json(STADIONS, cache, 1)
    if not clubs:
        print("  ✗ geen enkele clublijst — er verandert niets")
        voortgang("klaar")
        return 1

    schemas, mislukt = {}, []
    ids = list(clubs)
    op_rij = 0
    for i, cid in enumerate(ids):
        voortgang("speelschema's", i, len(ids))
        rijen = []
        # Houdt Transfermarkt ons vijf clubs achter elkaar tegen, dan heeft
        # verder vragen geen zin: de rest krijgt zijn duels van de vorige ronde.
        if op_rij < STOP_NA:
            print(f"  [{i + 1}/{len(ids)}] {clubs[cid].get('naam') or cid}", flush=True)
            rijen = tmap.speelschema(cid, jaar)
            if not rijen:
                # Meestal Cloudflare die even afremt (403): wachten helpt.
                print(f"    … over {WACHT_OPNIEUW} s nog een keer", flush=True)
                time.sleep(WACHT_OPNIEUW)
                rijen = tmap.speelschema(cid, jaar)
            tmap.wacht()
        op_rij = 0 if rijen else op_rij + 1
        if not rijen:
            mislukt.append(cid)
            rijen = oude_duels(cid, vorige, vandaag.isoformat())
        schemas[cid] = rijen
    if op_rij >= STOP_NA:
        print(f"  ! Transfermarkt hield {STOP_NA} clubs achter elkaar tegen; gestopt")
    if len(mislukt) == len(ids):
        print("  ✗ geen enkel speelschema opgehaald — het vorige bestand blijft staan")
        voortgang("klaar")
        return 1

    duels, comps, namen = verzamel(schemas, clubs, vandaag.isoformat(), tot.isoformat())
    # Een plek voor elk stadion waar gespeeld wordt: dat van de thuisclub.
    nodig = {}
    for d in duels:
        eigen = clubs.get(d["h"]) or {}
        tegen_land = (clubs.get(d["a"]) or {}).get("land")
        nodig[d["h"]] = {"naam": namen.get(d["h"]), "stadion": eigen.get("stadion"),
                         # Een amateurclub in de beker speelt in het land van zijn tegenstander.
                         "land": eigen.get("land") or (tegen_land if d["c"] not in EUROPA else None)}
    voortgang("plekken", 0, len(nodig))
    zoek_plekken(nodig, cache, vandaag)
    schrijf_json(STADIONS, cache, 1)

    data = uitvoer(duels, comps, namen, cache, vandaag, tot)
    schrijf_json(UITVOER, data)
    voortgang("klaar")
    print(f"  ✓ {len(data['wedstrijden'])} duels in {len(data['stadions'])} stadions tot {tot:%d-%m}"
          + (f"; {data['zonder_plek']} zonder plek" if data["zonder_plek"] else "")
          + (f"; {len(mislukt)} speelschema's niet opgehaald (vorige ronde gebruikt)" if mislukt else ""))
    return 0


def toon_club(club_id: int):
    """Wat de parser van één speelschema leest: om te controleren of hij de
    aftraptijd en de competitie vindt."""
    import transfermarkt_map as tmap
    vandaag = date.today().isoformat()
    rijen = tmap.speelschema(club_id, tmap.huidig_seizoen(), ruw=True)
    komend = [w for w in rijen if w["date"] >= vandaag]
    print(f"\n  {len(rijen)} duels dit seizoen, {len(komend)} nog te spelen\n")
    for w in komend[:20]:
        tegen = (w["clubs"] or [{"name": "?"}])[0]["name"]
        comp = w.get("comp") or {}
        print(f"   {w['date']} {w.get('tijd') or '--:--'}  {w.get('kant') or '?':5}  "
              f"{tegen:<28} {comp.get('code') or '?':5} {comp.get('naam') or ''}"
              f"{' (beker)' if comp.get('beker') else ''}")
    if komend and not any(w.get("comp") for w in komend):
        print("\n  ! geen competitie gevonden in de rijen; In de buurt valt dan terug op het niveau van de liga")
    zonder = next((w for w in komend if not w.get("comp") or not w["comp"].get("naam")), None)
    if zonder:
        print(f"\n  Een rij zonder (naam van de) competitie, zoals Transfermarkt hem geeft:\n")
        print("  " + re.sub(r"\s+", " ", zonder.get("html") or "")[:2500])


def toon_rond(lat: float, lon: float, km: float):
    data = lees_json(UITVOER, {})
    st = data.get("stadions", {})
    namen = data.get("clubs", {})
    vandaag = date.today().isoformat()
    for d in data.get("wedstrijden", []):
        s = st.get(str(d["h"]))
        if not s or d["d"] < vandaag:
            continue
        a = afstand_km((lat, lon), (s["lat"], s["lon"]))
        if a <= km:
            comp = data["competities"].get(d["c"], {}).get("naam", "") if d.get("c") else ""
            print(f"  {d['d']} {d.get('t') or '--:--'}  {a:5.0f} km  "
                  f"{namen.get(str(d['h']))} – {namen.get(str(d['a']))}  ({comp}, {s['naam']})")


# ─── Zelftest ────────────────────────────────────────────────────────────────

def zelftest() -> int:
    fout = 0

    def toets(naam, kreeg, verwacht):
        nonlocal fout
        goed = kreeg == verwacht
        print(f"  {'ok  ' if goed else 'FOUT'} {naam}")
        if not goed:
            print(f"       verwacht {verwacht!r}, kreeg {kreeg!r}")
            fout += 1

    print("\n── niveau ──")
    toets("een competitie uit de lijst", niveau_van({"code": "NL2"}, 1), 2)
    toets("de Champions League is Europees", niveau_van({"code": "CL", "naam": ""}, 1), "europa")
    toets("een onbekend UEFA-toernooi ook", niveau_van({"code": "XYZ", "naam": "UEFA Iets"}, 1), "europa")
    toets("een beker herken je aan de link", niveau_van({"code": "DFB", "beker": True}, 1), "beker")
    toets("de supercup telt als beker", niveau_van({"code": "NLSC", "beker": True}, 1), "beker")
    toets("play-offs om de titel horen bij niveau 1", niveau_van({"code": "EJPL"}, 1), 1)
    toets("onbekend: het niveau van de liga", niveau_van({"code": "ZZ9"}, 3), 3)
    toets("geen competitie: het niveau van de liga", niveau_van(None, 2), 2)

    print("\n── duels verzamelen ──")
    clubs = {383: {"naam": "PSV", "niveau": 1}, 610: {"naam": "Ajax", "niveau": 1},
             1426: {"naam": "VVV-Venlo", "niveau": 2}}
    nl1 = {"code": "NL1", "naam": "Eredivisie", "beker": False}
    schemas = {
        383: [
            {"match_id": 1, "date": "2026-12-06", "tijd": "16:45", "kant": "thuis", "uitslag": None,
             "clubs": [{"id": 610, "name": "Ajax Amsterdam"}], "comp": nl1},
            {"match_id": 2, "date": "2026-11-01", "kant": "thuis", "uitslag": "2:0",
             "clubs": [{"id": 610, "name": "Ajax"}], "comp": nl1},
            {"match_id": 3, "date": "2026-12-17", "tijd": None, "kant": "uit", "uitslag": None,
             "clubs": [{"id": 9999, "name": "VV Amateur"}],
             "comp": {"code": "NLP", "naam": "KNVB Beker", "beker": True}},
            {"match_id": 4, "date": "2027-03-01", "kant": "thuis", "uitslag": None,
             "clubs": [{"id": 610, "name": "Ajax"}], "comp": nl1},
            {"match_id": 5, "date": "2026-12-20", "kant": None, "uitslag": None,
             "clubs": [{"id": 610, "name": "Ajax"}], "comp": nl1},
        ],
        610: [
            {"match_id": 1, "date": "2026-12-06", "tijd": None, "kant": "uit", "uitslag": None,
             "clubs": [{"id": 383, "name": "PSV Eindhoven"}], "comp": None},
        ],
        1426: [
            {"match_id": 6, "date": "2026-12-12", "tijd": "20:00", "kant": "thuis", "uitslag": None,
             "clubs": [{"id": 1268, "name": "ADO Den Haag"}], "comp": None},
        ],
    }
    duels, comps, namen = verzamel(schemas, clubs, "2026-12-05", "2027-02-03")
    toets("gespeeld, buiten het venster en zonder thuis/uit vallen af",
          [d["id"] for d in duels], [1, 6, 3])
    toets("een duel uit twee schema's telt één keer, met de tijd van de thuisclub",
          duels[0], {"id": 1, "d": "2026-12-06", "t": "16:45", "h": 383, "a": 610, "c": "NL1", "n": None})
    toets("een uitduel speelt bij de tegenstander", (duels[2]["h"], duels[2]["a"]), (9999, 383))
    toets("de beker krijgt zijn naam en niveau", comps["NLP"], {"naam": "KNVB Beker", "niveau": "beker"})
    toets("zonder competitie: het niveau van de liga van de thuisclub", (duels[1]["c"], duels[1]["n"]),
          (None, 2))
    toets("de eigen naam uit de clublijst", namen[383], "PSV")
    toets("zonder naam in de rij: de naam die we kennen", comps["NL1"]["naam"], "Eredivisie")
    toets("de tegenstander met de naam uit het schema", namen[9999], "VV Amateur")

    print("\n── plekken ──")
    toets("Wikidata zet lengte voor breedte", lees_punt("Point(5.4674 51.4417)"), (51.4417, 5.4674))
    toets("onzin is geen plek", lees_punt("Point(abc)"), None)
    toets("buiten de aarde ook niet", lees_punt("Point(5 95)"), None)
    antwoord = {"results": {"bindings": [
        {"tm": {"value": "383"}, "venueLabel": {"value": "Philips Stadion"},
         "vcoord": {"value": "Point(5.4674 51.4417)"}, "ccoord": {"value": "Point(5.47 51.44)"}},
        {"tm": {"value": "383"}, "venueLabel": {"value": "De Herdgang"},
         "vcoord": {"value": "Point(5.43 51.45)"}},
        {"tm": {"value": "234"}, "venueLabel": {"value": "Q1234"},
         "vcoord": {"value": "Point(4.5231 51.8939)"}},
        {"tm": {"value": "7"}, "ccoord": {"value": "Point(4.0 52.0)"}},
        {"tm": {"value": "x"}},
    ]}}
    w = wikidata_antwoord(antwoord, {383: "Philips Stadion", 234: 'Stadion Feijenoord "De Kuip"', 7: None})
    toets("het stadion dat op de naam van Transfermarkt lijkt", (w[383]["stadion"], w[383]["lat"]),
          ("Philips Stadion", 51.4417))
    toets("een label dat alleen een Q-nummer is telt niet als naam", w[234]["stadion"], None)
    toets("alleen de plek van de club: te controleren", (w[7]["bron"], w[7]["lat"]), ("wikidata-club", 52.0))
    toets("een onleesbaar nummer valt weg", sorted(w), [7, 234, 383])
    toets("zonder naam van Transfermarkt het eerste stadion",
          kies_stadion([{"naam": "A"}, {"naam": "B"}], None), {"naam": "A"})
    toets("een sponsornaam die de kern bevat", kies_stadion(
        [{"naam": "Stadion Galgenwaard"}, {"naam": "Sportpark Zoudenbalch"}], 'Stadion "Galgenwaard"'),
        {"naam": "Stadion Galgenwaard"})

    toets("aanhalingstekens en haakjes eraf, de naam tussen haakjes als tweede",
          zoeknamen('Sportpark "De Kalverhoek" (AFAS Trainingscomplex)'),
          ["Sportpark De Kalverhoek", "AFAS Trainingscomplex"])
    toets("een gewone naam blijft zoals hij is", zoeknamen("Philips Stadion"), ["Philips Stadion"])
    toets("een afkorting van twee letters zoekt niet mee", zoeknamen("Sportpark Noord (VV)"),
          ["Sportpark Noord"])

    # De volgorde: Wikidata, dan de clubpagina voor een naam, dan de kaart.
    echt = {k: globals()[k] for k in ("wikidata", "stadion_van_club", "openstreetmap")}
    gevraagd = []
    globals().update(
        wikidata=lambda namen: {2: {"stadion": "Stadion Twee", "lat": 52.0, "lon": 5.0,
                                    "bron": "wikidata"}},
        stadion_van_club=lambda cid: gevraagd.append(cid) or {1: 'Sportpark "Eén"'}.get(cid),
        openstreetmap=lambda naam, land: (51.5, 4.5) if naam == 'Sportpark "Eén"' else None)
    try:
        c = {"clubs": {"3": {"naam": "Drie", "geprobeerd": "2026-12-01"}}}
        zoek_plekken({1: {"naam": "Eén", "stadion": None, "land": "nl"},
                      2: {"naam": "Twee", "stadion": None, "land": "nl"},
                      3: {"naam": "Drie", "stadion": None, "land": "nl"},
                      4: {"naam": "Vier", "stadion": None, "land": "be"}}, c, date(2026, 12, 5))
    finally:
        globals().update(echt)
    k = c["clubs"]
    toets("een naamloze club krijgt de naam van zijn clubpagina en een plek",
          (k["1"]["stadion"], k["1"]["lat"], k["1"]["bron"]), ('Sportpark "Eén"', 51.5, "openstreetmap"))
    toets("wat Wikidata vond, vraagt Transfermarkt niet nog eens", gevraagd, [1, 4])
    toets("wat net geprobeerd is, wacht een maand", "lat" in k["3"] or "stadion" in k["3"], False)
    toets("niets gevonden: de datum staat erbij", k["4"].get("geprobeerd"), "2026-12-05")

    print("\n── met de hand opgezocht (buurt_plekken.json) ──")
    echt = {k: globals()[k] for k in ("handmatige_plekken", "nominatim", "wikidata")}
    gevraagd = []
    def nep_nominatim(tekst, land, aantal):
        gevraagd.append((tekst, land))
        return [{"lat": "52.1", "lon": "4.9", "type": "house"}] if tekst == "Laan 2, Dorp" else []
    globals().update(
        handmatige_plekken=lambda: {
            "5": {"stadion": "Sportpark Vijf", "lat": 51.0, "lon": 4.0},
            "6": {"adres": ["Straat 1, Nergens", "Laan 2, Dorp"], "land": "nl", "zeker": False},
            "7": {"adres": "Onvindbaar"}},
        nominatim=nep_nominatim,
        wikidata=lambda namen: {})
    try:
        c = {"clubs": {"5": {"naam": "Vijf", "stadion": "Oud", "lat": 1.0, "lon": 1.0,
                             "bron": "openstreetmap", "geprobeerd": "2026-12-01"}}}
        nodig = {5: {"naam": "Vijf", "stadion": "Oud", "land": "nl"},
                 6: {"naam": "Zes", "stadion": None, "land": "nl"},
                 7: {"naam": "Zeven", "stadion": None, "land": "fr"}}
        zoek_plekken(nodig, c, date(2026, 12, 5))
        eerste = list(gevraagd)
        zoek_plekken(nodig, c, date(2026, 12, 6))
    finally:
        globals().update(echt)
    k = c["clubs"]
    toets("coördinaten met de hand gaan voor op OpenStreetMap",
          (k["5"]["stadion"], k["5"]["lat"], k["5"]["bron"], "geprobeerd" in k["5"]),
          ("Sportpark Vijf", 51.0, "handmatig", False))
    toets("het eerste adres dat OpenStreetMap kent, telt",
          (k["6"]["lat"], k["6"]["lon"], k["6"]["bron"]), (52.1, 4.9, "handmatig-ongeveer"))
    toets("een adres zoekt in het land van de club",
          eerste[:3], [("Straat 1, Nergens", "nl"), ("Laan 2, Dorp", "nl"), ("Onvindbaar", "fr")])
    toets("een gevonden adres wordt niet nog eens gevraagd, een onvindbaar wel",
          gevraagd[len(eerste):], [("Onvindbaar", "fr")])
    toets("een onvindbaar adres geeft geen plek", "lat" in k["7"], False)
    data = uitvoer([{"id": 9, "h": 6, "a": 5, "c": "NLP", "d": "2026-12-20"}], {}, {6: "Zes", 5: "Vijf"},
                   c, date(2026, 12, 5), date(2027, 2, 3))
    toets("niet zeker: een ± in de app", data["stadions"]["6"]["zeker"], False)
    toets("een naamloos stadion heet naar de club", data["stadions"]["6"]["naam"], "Stadion van Zes")
    echte = handmatige_plekken()
    toets("buurt_plekken.json is leesbaar en elke club heeft een plek of een adres",
          [cid for cid, h in echte.items() if not (h.get("adres") or (h.get("lat") and h.get("lon")))], [])

    print("\n── afstand ──")
    eindhoven, venlo = (51.4417, 5.4674), (51.3711, 6.1836)
    toets("Philips Stadion – De Koel is ± 50 km", round(afstand_km(eindhoven, venlo)), 50)
    toets("tot jezelf is nul", afstand_km(eindhoven, eindhoven), 0.0)

    print("\n── uitvoer ──")
    cache = {"clubs": {"383": {"naam": "PSV", "stadion": "Philips Stadion", "lat": 51.44, "lon": 5.47,
                               "bron": "venue_coords"},
                       "1426": {"naam": "VVV-Venlo", "stadion": "De Koel", "lat": 51.37, "lon": 6.18,
                                "bron": "openstreetmap"}}}
    data = uitvoer(duels, comps, namen, cache, date(2026, 12, 5), date(2027, 2, 3))
    toets("een duel zonder plek valt weg en wordt geteld",
          ([d["id"] for d in data["wedstrijden"]], data["zonder_plek"]), ([1, 6], 1))
    toets("een plek uit OpenStreetMap is niet zeker", data["stadions"]["1426"]["zeker"], False)
    toets("alleen clubs die in een duel staan", sorted(data["clubs"]), ["1268", "1426", "383", "610"])
    toets("alleen competities die in een duel staan", list(data["competities"]), ["NL1"])

    print("\n── terugval op de vorige ronde ──")
    terug = oude_duels(383, data, "2026-12-05")
    toets("de duels van de club komen terug als speelschema",
          [(w["match_id"], w["kant"], w["clubs"][0]["id"]) for w in terug], [(1, "thuis", 610)])
    opnieuw, _, _ = verzamel({383: terug}, clubs, "2026-12-05", "2027-02-03")
    toets("en leveren hetzelfde duel op", opnieuw[0], data["wedstrijden"][0])

    print("\n  alles goed" if not fout else f"\n  {fout} fout")
    return 1 if fout else 0


def main() -> int:
    import argparse
    p = argparse.ArgumentParser(description="Wedstrijden in de buurt ophalen")
    p.add_argument("--opnieuw", action="store_true", help="ook de clublijsten opnieuw ophalen")
    p.add_argument("--dump", action="store_true", help="bewaar de competitiepagina's in data/tm_debug/")
    p.add_argument("--club", type=int, help="toon wat de parser van deze club leest")
    p.add_argument("--rond", help="lat,lon[,km]: wat er binnen die straal staat")
    p.add_argument("--zelftest", action="store_true")
    args = p.parse_args()
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if args.zelftest:
        return zelftest()
    if args.club:
        toon_club(args.club)
        return 0
    if args.rond:
        delen = [float(x) for x in args.rond.split(",")]
        toon_rond(delen[0], delen[1], delen[2] if len(delen) > 2 else 50)
        return 0
    try:
        return haal_alles(args.opnieuw, args.dump)
    except OSError as e:
        if e.errno != errno.ENOSPC:
            raise
        print("  ✗ De schijf is vol, dus er kon niets worden opgeslagen. Het vorige"
              " overzicht blijft staan; maak ruimte vrij en probeer het opnieuw.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
