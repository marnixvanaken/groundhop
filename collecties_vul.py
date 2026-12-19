#!/usr/bin/env python3
"""
Houdt de albums bij met gegevens van Transfermarkt. Draait op de server (de
Green of de laptop): bij
het starten van GroundHop en na elke sync. Doet alleen iets als er iets
ontbreekt of verouderd is.

1. Het seizoen. Op 1 januari en op 1 juli haalt hij van elke competitie de
   clubs en stadions opnieuw op, elk voor zijn eigen seizoen. Een competitie
   van augustus tot mei gaat op 1 juli naar het nieuwe seizoen (2026/27, dan
   2027/28); een competitie die in een kalenderjaar speelt (Noorwegen,
   Brazilië) gaat op 1 januari (2026, dan 2027). Op de andere datum ververst
   hij alleen. Eén pagina per competitie voor de clubs, één voor de stadions;
   ontbreekt daar een stadion, dan de pagina van die club zelf.
   Resultaat: data/collecties_seizoen.json.

2. Nieuwe albums. Zag je drie clubs die nu in dezelfde competitie spelen en
   heeft die competitie nog geen album, dan komt het er vanzelf bij. Per club
   kijkt hij op Transfermarkt in welke competitie die nu speelt: de competitie
   in de kop van de clubpagina. Bekers en Europese toernooien staan daar niet;
   landenteams en jeugdteams slaat hij over. Wat hij vond, bewaart hij tot de
   volgende peildatum in data/collecties_clubs.json. Een album dat zo ontstond,
   blijft staan.

3. Transfermarkt-nummers van clubs in de terugvallijst zonder nummer, zodat
   ook die een (grijs) logo krijgen: data/collecties_ids.json.

Twijfel wordt niet opgeslagen. Klopt het aantal clubs van een competitie niet,
of vindt hij er geen, dan blijft de vorige lijst staan en zegt hij dat. Liever
een album van vorig seizoen dan een half album. Is Transfermarkt onbereikbaar,
dan stopt hij en probeert hij het de volgende keer opnieuw.

De clubs worden herkend aan hun link (/startseite/verein/<id>/saison_id/<jaar>),
de stadions aan de hunne (/stadion/verein/<id>) en een competitie aan
/startseite/wettbewerb/<code>, niet aan class-namen: die verandert
Transfermarkt vaker dan zijn adressen. Alleen de kop van een clubpagina vindt
hij aan zijn class (data-header); vindt hij die niet, dan telt de club niet mee.

Gebruik
-------
    python3 collecties_vul.py              # werk bij wat ontbreekt of verouderd is
    python3 collecties_vul.py --opnieuw    # haal alle lijsten opnieuw op
    python3 collecties_vul.py --dump       # bewaar de pagina's in data/tm_debug/
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import opslaan

COLLECTIES = Path("data/collecties.json")
SEIZOEN = Path("data/collecties_seizoen.json")
IDS = Path("data/collecties_ids.json")
CLUBS = Path("data/collecties_clubs.json")
DASHBOARD = Path("data/dashboard_data.json")
DEBUG = Path("data/tm_debug")

CLUB_RE = re.compile(r"/startseite/verein/(\d+)/saison_id/(\d{4})")
STADION_RE = re.compile(r"/stadion/verein/(\d+)")
WETTBEWERB_RE = re.compile(r"/startseite/wettbewerb/([A-Z0-9]+)")
MIN_CLUBS, MAX_CLUBS = 8, 24

# Vanaf zoveel gezien clubs krijgt een competitie vanzelf een album.
DREMPEL = 3

# Landen- en jeugdteams spelen geen competitie; die slaat hij over. Een
# landenteam heet als het land (de nationaliteiten in je data), een jeugdteam
# draagt zijn leeftijd in de naam. "Jong PSV" speelt gewoon in de KKD.
JEUGD_RE = re.compile(r"\b(U ?\d{2}|Onder \d{2})\b")

# Een competitie is een code van letters en één cijfer voor het niveau (NL1,
# GB2, L3, BRA1, AR1N); bekers en internationale toernooien hebben dat niet
# (NLP, CL, EURO, U21Q). Een paar competities hebben toch een code zonder cijfer.
COMPETITIE_RE = re.compile(r"[A-Z]{1,4}\d[A-Z]?")
COMPETITIE_ZONDER_CIJFER = {"NTD", "CSL"}

# Transfermarkt zet de naam niet altijd bij de link in de kop (soms staat er
# alleen een logo); dan de naam die we zelf kennen.
COMPETITIENAAM = {
    "NL1": "Eredivisie", "NL2": "Keuken Kampioen Divisie", "NTD": "Tweede Divisie",
    "BE1": "Jupiler Pro League", "BE2": "Challenger Pro League",
    "L1": "Bundesliga", "L2": "2. Bundesliga", "L3": "3. Liga",
    "GB1": "Premier League", "GB2": "Championship", "ES1": "LaLiga", "ES2": "LaLiga2",
    "IT1": "Serie A", "IT2": "Serie B", "FR1": "Ligue 1", "FR2": "Ligue 2",
    "PO1": "Liga Portugal", "TR1": "Süper Lig", "SC1": "Scottish Premiership",
}

# Het land bij de letters van de code, voor het vlaggetje. Engeland, Schotland,
# Wales en Noord-Ierland zoals Transfermarkt ze codeert (en, sx, wa, nx). Een
# code die hier niet staat, krijgt geen vlag; het album komt er wel.
LAND_OP_CODE = {
    "NL": "nl", "NTD": "nl", "BE": "be", "GB": "en", "SC": "sx", "WAL": "wa",
    "NIR": "nx", "IR": "ie", "L": "de", "ES": "es", "IT": "it", "FR": "fr",
    "PO": "pt", "A": "at", "C": "ch", "DK": "dk", "NO": "no", "SE": "se",
    "FI": "fi", "TR": "tr", "GR": "gr", "RU": "ru", "UKR": "ua", "PL": "pl",
    "TS": "cz", "KR": "hr", "SER": "rs", "RO": "ro", "BU": "bg", "UNG": "hu",
    "ISR": "il", "ZYP": "cy", "MT": "mt", "BRA": "br", "AR": "ar", "MLS": "us",
    "JAP": "jp", "RSK": "kr", "CSL": "cn",
}

# Competities die in een kalenderjaar spelen, op de letters van hun code.
# Transfermarkt nummert die op het jaar ervoor: saison_id 2025 is seizoen 2026.
# Japan speelt vanaf 2026/27 van augustus tot mei en staat er dus niet in.
KALENDERJAAR = {"NO", "SE", "FI", "IR", "BRA", "AR", "MLS", "RSK", "CSL"}


class Onbereikbaar(Exception):
    """Transfermarkt antwoordt niet; de rest kan tot de volgende keer wachten."""


def letters(code: str) -> str:
    m = re.match(r"[A-Z]+", code or "")
    return m.group(0) if m else ""


def is_competitie(code: str | None) -> bool:
    return bool(code) and (bool(COMPETITIE_RE.fullmatch(code)) or code in COMPETITIE_ZONDER_CIJFER)


def peildatum(vandaag: date | None = None) -> date:
    """De laatste seizoenswissel: 1 juli of 1 januari."""
    d = vandaag or date.today()
    return date(d.year, 7, 1) if d.month >= 7 else date(d.year, 1, 1)


def seizoen_van(code: str, vandaag: date | None = None) -> tuple[int, str]:
    """(saison_id op Transfermarkt, naam van het seizoen) van een competitie."""
    d = vandaag or date.today()
    if letters(code) in KALENDERJAAR:
        return d.year - 1, str(d.year)
    jaar = d.year if d.month >= 7 else d.year - 1
    return jaar, f"{jaar}/{(jaar + 1) % 100:02d}"


def lees_clubs(html: str, jaar: int, soep) -> list[dict]:
    """De clubs uit de competitiepagina: de tabel met de meeste clublinks van
    dit seizoen, in de volgorde van de pagina."""
    beste = []
    for tabel in soep(html).find_all("table"):
        gezien, clubs = set(), []
        for a in tabel.find_all("a", href=CLUB_RE):
            m = CLUB_RE.search(a["href"])
            cid, saison = int(m.group(1)), int(m.group(2))
            naam = (a.get("title") or a.get_text(strip=True)).strip()
            if saison != jaar or not naam or cid in gezien:
                continue
            gezien.add(cid)
            clubs.append({"naam": naam, "tm": cid})
        if len(clubs) > len(beste):
            beste = clubs
    return beste


def lees_stadions(html: str, soep) -> dict[int, str]:
    """{club-id: stadionnaam} uit elke link naar een stadion met tekst erin."""
    uit = {}
    for a in soep(html).find_all("a", href=STADION_RE):
        naam = a.get_text(" ", strip=True)
        if naam and len(naam) > 2:
            uit.setdefault(int(STADION_RE.search(a["href"]).group(1)), naam)
    return uit


def lees_competitie(html: str, soep) -> tuple[str, str] | None:
    """(code, naam) van de competitie waarin een club nu speelt: de eerste
    link naar een competitie in de kop van de clubpagina."""
    for kop in soep(html).select('[class*="data-header"]'):
        links = kop.find_all("a", href=WETTBEWERB_RE)
        if not links:
            continue
        code = WETTBEWERB_RE.search(links[0]["href"]).group(1)
        if not is_competitie(code):
            return None
        # Vaak eerst het logo (zonder tekst), daarna de naam als tekst.
        for a in links:
            if WETTBEWERB_RE.search(a["href"]).group(1) != code:
                continue
            img = a.find("img")
            naam = (a.get("title") or a.get_text(" ", strip=True)
                    or ((img.get("title") or img.get("alt")) if img else "") or "").strip()
            if naam:
                return code, naam
        return code, COMPETITIENAAM.get(code, "")
    return None


def haal(url: str, dump: bool, naam: str) -> str:
    """Een pagina van Transfermarkt. Een 404 geldt voor die ene pagina
    (SystemExit); al het andere betekent dat Transfermarkt nu niet wil."""
    from transfermarkt_poc import fetch
    try:
        return fetch(url, DEBUG if dump else None, naam)
    except SystemExit as e:
        if "HTTP 404" in str(e):
            raise
        raise Onbereikbaar(str(e)) from None


def haal_lijst(code: str, jaar: int, dump: bool) -> list[dict] | None:
    """De clubs van een competitie in één seizoen, met hun stadion."""
    from transfermarkt_poc import BASE, soep
    from transfermarkt_map import wacht

    try:
        html = haal(f"{BASE}/x/startseite/wettbewerb/{code}/saison_id/{jaar}", dump,
                    f"{code}-{jaar}-clubs")
    except SystemExit as e:
        print(f"    ! {e} — de vorige lijst blijft staan")
        return None
    clubs = lees_clubs(html, jaar, soep)
    if not MIN_CLUBS <= len(clubs) <= MAX_CLUBS:
        print(f"    ! {len(clubs)} clubs gevonden, dat klopt niet — de vorige lijst blijft staan."
              f" Draai met --dump en stuur data/tm_debug/{code}-{jaar}-clubs.html mee.")
        return None
    wacht()
    stadions = {}
    try:
        stadions = lees_stadions(haal(f"{BASE}/x/stadien/wettbewerb/{code}/saison_id/{jaar}",
                                      dump, f"{code}-{jaar}-stadions"), soep)
    except SystemExit as e:
        print(f"    ! stadionpagina: {e}")
    for c in clubs:
        if c["tm"] not in stadions:
            wacht()
            try:
                html = haal(f"{BASE}/x/startseite/verein/{c['tm']}/saison_id/{jaar}", False, "")
                stadions.update({k: v for k, v in lees_stadions(html, soep).items() if k == c["tm"]})
            except SystemExit:
                pass
        c["stadion"] = stadions.get(c["tm"])
    zonder = [c["naam"] for c in clubs if not c["stadion"]]
    print(f"    ✓ {len(clubs)} clubs" + (f"; zonder stadion: {', '.join(zonder)}" if zonder else ""))
    wacht()
    return clubs


def laad_seizoen() -> dict:
    """data/collecties_seizoen.json, ook in de oude vorm: daarin stond één
    seizoen voor alle competities, en per competitie alleen de clubs."""
    if not SEIZOEN.exists():
        return {"competities": {}}
    oud = json.loads(SEIZOEN.read_text("utf-8"))
    comps = {}
    for cid, e in (oud.get("competities") or {}).items():
        if isinstance(e, list):
            j = oud["seizoen"]
            e = {"seizoen": f"{j}/{(j + 1) % 100:02d}", "saison_id": j,
                 "opgehaald": oud.get("opgehaald", "2000-01-01"), "clubs": e}
        comps[cid] = e
    return {"competities": comps}


def alle_competities(ref: dict, sz: dict) -> list[dict]:
    """Elke competitie met een album: eerst die uit collecties.json, dan die
    er vanzelf bij kwamen."""
    uit = [{"id": c["id"], "naam": c["naam"], "tm_code": c.get("tm_code")} for c in ref["competities"]]
    eigen = {c["id"] for c in uit}
    uit += [{"id": cid, "naam": e["naam"], "tm_code": e["tm_code"]}
            for cid, e in sz["competities"].items() if e.get("auto") and cid not in eigen]
    return uit


def ververs(ref: dict, sz: dict, vandaag: date, dump: bool, opnieuw: bool) -> None:
    """Haal elke lijst op die er nog niet is of van voor de laatste peildatum
    is. Elke lijst wordt meteen bewaard: valt Transfermarkt halverwege weg,
    dan hoeft wat binnen is niet opnieuw."""
    peil = peildatum(vandaag).isoformat()
    for comp in alle_competities(ref, sz):
        code = comp["tm_code"]
        e = sz["competities"].get(comp["id"])
        if not code or (e and not opnieuw and e.get("opgehaald", "") >= peil):
            continue
        jaar, label = seizoen_van(code, vandaag)
        print(f"  {comp['naam']} {label} ophalen")
        clubs = haal_lijst(code, jaar, dump)
        if clubs is None:
            continue
        sz["competities"][comp["id"]] = {**(e or {}), "seizoen": label, "saison_id": jaar,
                                         "opgehaald": vandaag.isoformat(), "clubs": clubs}
        bewaar(sz)


def zoek_competities(d: dict, ref: dict, sz: dict, vandaag: date, dump: bool) -> dict:
    """Per gezien club de competitie waarin hij nu speelt, voor de clubs die
    nog in geen album staan. Bewaard tot de volgende peildatum."""
    from transfermarkt_poc import BASE, soep
    from transfermarkt_map import wacht

    peil = peildatum(vandaag).isoformat()
    cache = json.loads(CLUBS.read_text("utf-8")) if CLUBS.exists() else {}
    if cache.get("peildatum") != peil:
        cache = {"peildatum": peil, "clubs": {}}
    # Wie in een album van dit seizoen staat, hoeft niet opgezocht. De
    # terugvallijst telt alleen zolang er geen lijst van dit seizoen is: een
    # club die toen nog in de Premier League speelde, kan nu in de Championship
    # spelen.
    in_album = {c["tm"] for e in sz["competities"].values() for c in e["clubs"]}
    in_album |= {c.get("tm") for comp in ref["competities"] if comp["id"] not in sz["competities"]
                 for c in comp["clubs"]}
    landen = {p.get("nationality") for p in d.get("players", [])} - {None}
    te_doen = [t for t in d.get("teams_visited", [])
               if t["id"] not in in_album and str(t["id"]) not in cache["clubs"]
               and t["name"] not in landen and not JEUGD_RE.search(t["name"])]
    if te_doen:
        print(f"  in welke competitie spelen ze nu: {len(te_doen)} clubs opzoeken")
    try:
        for t in te_doen:
            try:
                html = haal(f"{BASE}/x/startseite/verein/{t['id']}", dump, f"club-{t['id']}")
                gevonden = lees_competitie(html, soep)
            except SystemExit:
                gevonden = None
            cache["clubs"][str(t["id"])] = {"naam": t["name"], "code": gevonden and gevonden[0],
                                            "competitie": gevonden and gevonden[1]}
            print(f"    {t['name']}: {gevonden[1] + ' (' + gevonden[0] + ')' if gevonden else '—'}")
            wacht()
    finally:
        opslaan.schrijf(CLUBS, json.dumps(cache, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    return cache


def nieuwe_albums(cache: dict, ref: dict, sz: dict, vandaag: date, dump: bool) -> None:
    """Een album voor elke competitie zonder album waarin je DREMPEL clubs zag."""
    bekend = {c.get("tm_code") for c in alle_competities(ref, sz)}
    per_code = Counter(c["code"] for c in cache["clubs"].values() if c.get("code"))
    for code, n in per_code.most_common():
        if n < DREMPEL or code in bekend:
            continue
        clubs_hier = [c for c in cache["clubs"].values() if c.get("code") == code]
        naam = (Counter(c["competitie"] for c in clubs_hier if c.get("competitie")).most_common(1)
                or [(COMPETITIENAAM.get(code, code),)])[0][0]
        jaar, label = seizoen_van(code, vandaag)
        print(f"  nieuw album: {naam} {label} — je zag {', '.join(c['naam'] for c in clubs_hier)}")
        clubs = haal_lijst(code, jaar, dump)
        if clubs is None:
            continue
        sz["competities"][code.lower()] = {
            "naam": naam, "land": LAND_OP_CODE.get(letters(code)), "tm_code": code, "auto": True,
            "seizoen": label, "saison_id": jaar, "opgehaald": vandaag.isoformat(), "clubs": clubs}
        bewaar(sz)


def haal_ids(ref: dict) -> None:
    import transfermarkt_map as tmap
    bekend = json.loads(IDS.read_text("utf-8")) if IDS.exists() else {}
    te_doen = [c["naam"] for comp in ref["competities"] for c in comp["clubs"]
               if not c.get("tm") and c["naam"] not in bekend]
    if not te_doen:
        return
    print(f"  clubnummers opzoeken voor de collecties: {len(te_doen)}")
    for naam in te_doen:
        kandidaten, fout = tmap.zoek_club_met_status(naam)
        if fout:
            print("    ! Transfermarkt onbereikbaar — later opnieuw")
            break
        club, twijfel = tmap.kies_club(naam, kandidaten)
        if club:
            bekend[naam] = club["id"]
            print(f"    ✓ {naam}: {club['id']} ({club['name']})")
        else:
            print(f"    ? {naam}: " + ("twijfel tussen " + ", ".join(k["name"] for k in twijfel[:3])
                                      if twijfel else "niet gevonden"))
        tmap.wacht()
    opslaan.schrijf(IDS, json.dumps(bekend, ensure_ascii=False, indent=1, sort_keys=True) + "\n")


def bewaar(sz: dict) -> None:
    opslaan.schrijf(SEIZOEN, json.dumps(sz, ensure_ascii=False, indent=1) + "\n")


def main():
    ref = json.loads(COLLECTIES.read_text("utf-8"))
    vandaag = date.today()
    dump, opnieuw = "--dump" in sys.argv, "--opnieuw" in sys.argv
    sz = laad_seizoen()
    # Een album dat zonder naam ontstond (alleen een logo in de kop).
    for e in sz["competities"].values():
        if e.get("auto") and not e.get("naam"):
            e["naam"] = COMPETITIENAAM.get(e.get("tm_code"), e.get("tm_code") or "")
            bewaar(sz)
    try:
        ververs(ref, sz, vandaag, dump, opnieuw)
        # Nieuwe albums alleen met data van Transfermarkt: de clubnummers van
        # SofaScore zijn andere.
        d = json.loads(DASHBOARD.read_text("utf-8")) if DASHBOARD.exists() else {}
        if d.get("source") == "transfermarkt":
            cache = zoek_competities(d, ref, sz, vandaag, dump)
            nieuwe_albums(cache, ref, sz, vandaag, dump)
    except Onbereikbaar as e:
        print(f"    ! Transfermarkt onbereikbaar ({e.args[0].strip()}) — de volgende keer opnieuw")
    # Nummers opzoeken is alleen nodig voor de terugvallijst; staat elke
    # competitie in het seizoensbestand, dan heeft elke club zijn nummer al.
    if not all(c["id"] in sz["competities"] for c in ref["competities"]):
        haal_ids(ref)


if __name__ == "__main__":
    # Een fout in de albums mag het starten of een sync niet tegenhouden: de
    # wedstrijden zelf moeten gewoon in de app komen.
    try:
        main()
    except Exception as e:
        print(f"  ! collecties bijwerken mislukte: {type(e).__name__}: {e}")
