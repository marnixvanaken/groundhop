#!/usr/bin/env python3
"""
Zoekt de kleur van elke club uit zijn logo, voor het veld op Home en op een
wedstrijd, de kop van een club of speler en het podium bij Spelers.

Draait op de server na elke sync en haalt alleen het logo op van een club die
nog geen kleur heeft: een nieuwe club krijgt zijn kleur dus vanzelf. Het
resultaat staat in data/clubkleuren.json, op Transfermarkt-nummer:

    {"383": ["#d8232a", "#ffffff"], ...}     de kleur, en de tekstkleur erop

De tekstkleur haalt op de kleur altijd minstens 4,5:1 (de norm voor gewone
tekst): wit, en is de kleur daar te licht voor, dan bijna-zwart. Halen ze het
allebei net niet, dan wordt de kleur iets donkerder.

Een logo zegt niet altijd wat een club draagt: soms wint een gouden rand of een
donkere achtergrond. Zulke clubs staan met de hand in MET_DE_HAND; die
gaan voor. Lukt een logo niet, dan blijft de club zonder kleur en toont de app
een neutraal donkergrijs; de volgende keer probeert hij het opnieuw.

Gebruik
-------
    python3 clubkleuren.py              # alleen wat ontbreekt
    python3 clubkleuren.py --opnieuw    # alle logo's opnieuw
"""

from __future__ import annotations

import colorsys
import json
import struct
import sys
import time
import urllib.error
import urllib.request
import zlib
from collections import defaultdict
from datetime import date
from pathlib import Path

UITVOER = Path("data/clubkleuren.json")
DASHBOARD = Path("data/dashboard_data.json")
SELECTIE = Path("data/tm_selectie.json")
BUURT = Path("data/in_de_buurt.json")
LOGO = "https://img.a.transfermarkt.technology/wappen/normquad/{}.png"

WIT, ZWART = "#ffffff", "#14171a"
NORM = 4.5
STOP_NA = 3       # zoveel logo's achter elkaar mislukt: geen internet, stoppen

MET_DE_HAND = {
    "1268": ["#ffe100", ZWART],     # ADO Den Haag
    "610": ["#c8102e", WIT],        # AFC Ajax
    "13": ["#c8202f", WIT],         # Atlético Madrid
    "16": ["#fde100", ZWART],       # Borussia Dortmund
    "3892": ["#1559b7", WIT],       # FC Eindhoven
    "1435": ["#ffd200", ZWART],     # Go Ahead Eagles
    "132": ["#ffd500", ZWART],      # NAC Breda
    "3379": ["#f58220", ZWART],     # Nederland
    "11944": ["#f58220", ZWART],    # Nederland Onder 21
    "383": ["#d8232a", WIT],        # PSV
    "50627": ["#d8232a", WIT],      # PSV UEFA U19
    "192": ["#ffd500", ZWART],      # Roda JC
    "368": ["#cd1524", WIT],        # Sevilla FC
    "468": ["#d4001a", WIT],        # Sparta Rotterdam
    "9715": ["#d8232a", WIT],       # Jong PSV
    "499": ["#ffd400", ZWART],      # Vitesse Arnhem
    "1426": ["#ffdd00", ZWART],     # VVV-Venlo
    "403": ["#c4122f", WIT],        # Willem II
}


# ─── Kleur ───────────────────────────────────────────────────────────────────

def rgb(hex_: str) -> tuple[int, int, int]:
    return tuple(int(hex_[i:i + 2], 16) for i in (1, 3, 5))


def helderheid(kleur) -> float:
    """Relatieve luminantie volgens WCAG, 0 (zwart) tot 1 (wit)."""
    r, g, b = (x / 255 for x in kleur)
    r, g, b = (x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in (r, g, b))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    x, y = helderheid(rgb(a)), helderheid(rgb(b))
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def als_hex(kleur) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(x))) for x in kleur)


def met_tekst(kleur) -> list[str]:
    """[kleur, tekstkleur] die samen de norm halen."""
    if contrast(als_hex(kleur), ZWART) >= 6:
        return [als_hex(kleur), ZWART]
    kleur = list(kleur)
    while contrast(als_hex(kleur), WIT) < NORM + 0.1:
        kleur = [x * 0.97 for x in kleur]
    return [als_hex(kleur), WIT]


def punten(png: bytes) -> list[tuple[int, int, int, int]] | None:
    """De pixels van een PNG als (r, g, b, a). Alleen de soort die Transfermarkt
    levert: 8 bits per kanaal, met of zonder doorzichtigheid. Zo is er geen
    beeldbibliotheek nodig op de Green."""
    if png[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    breed, hoog, diep, soort, _, _, geweven = struct.unpack(">IIBBBBB", png[16:29])
    if diep != 8 or soort not in (2, 6) or geweven:
        return None
    data, i = b"", 8
    while i < len(png):
        lengte, naam = struct.unpack(">I4s", png[i:i + 8])
        if naam == b"IDAT":
            data += png[i + 8:i + 8 + lengte]
        i += 12 + lengte
    rauw, n = zlib.decompress(data), 4 if soort == 6 else 3
    uit, vorige, rij = [], bytearray(breed * n), breed * n + 1
    for y in range(hoog):
        filter_, regel = rauw[y * rij], bytearray(rauw[y * rij + 1:(y + 1) * rij])
        for x in range(breed * n):
            links = regel[x - n] if x >= n else 0
            boven = vorige[x]
            if filter_ == 1:
                regel[x] = (regel[x] + links) & 255
            elif filter_ == 2:
                regel[x] = (regel[x] + boven) & 255
            elif filter_ == 3:
                regel[x] = (regel[x] + (links + boven) // 2) & 255
            elif filter_ == 4:
                schuin = vorige[x - n] if x >= n else 0
                p = links + boven - schuin
                keuze = min((abs(p - links), 0, links), (abs(p - boven), 1, boven), (abs(p - schuin), 2, schuin))
                regel[x] = (regel[x] + keuze[2]) & 255
        uit += [(*regel[x:x + 3], regel[x + 3] if n == 4 else 255) for x in range(0, breed * n, n)]
        vorige = regel
    return uit


def kleur_van(pixels) -> list[str] | None:
    """De kleur die het logo draagt. Elke pixel stemt op zijn tint (achttien
    vakken), een felle zwaarder dan een fletse. Wit en grijs tellen niet mee:
    dat is in bijna elk logo de achtergrond. Zwart wint alleen als er weinig
    anders is."""
    stemmen, som = defaultdict(float), defaultdict(lambda: [0, 0, 0, 0])
    for r, g, b, a in pixels:
        if a < 200:
            continue
        tint, fel, licht = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if fel >= 0.32 and licht >= 0.22:
            vak = round(tint * 18) % 18
            stemmen[vak] += 0.6 + fel * 0.6
        elif licht < 0.3:
            vak = "zwart"
            stemmen[vak] += 0.28
        else:
            continue
        for i, x in enumerate((r, g, b, 1)):
            som[vak][i] += x
    if not stemmen:
        return None
    vak = max(stemmen, key=stemmen.get)
    r, g, b, n = som[vak]
    tint, fel, licht = colorsys.rgb_to_hsv(r / n / 255, g / n / 255, b / n / 255)
    if vak != "zwart":      # het gemiddelde van randen en schaduw is wat flets
        fel, licht = min(1, max(fel, 0.62) * 1.05), min(licht, 0.93)
    return met_tekst([x * 255 for x in colorsys.hsv_to_rgb(tint, fel, licht)])


# ─── Clubs ───────────────────────────────────────────────────────────────────

def lees(pad: Path, anders):
    try:
        return json.loads(pad.read_text("utf-8"))
    except (OSError, ValueError):
        return anders


def nodig() -> dict[str, str]:
    """{nummer: naam} van elke club in je duels, en van de duels die je gepland hebt."""
    uit = {}
    for m in lees(DASHBOARD, {}).get("matches", []):
        for kant in ("home_team", "away_team"):
            uit[str(m[kant]["id"])] = m[kant]["name"]
    b, vandaag = lees(BUURT, {}), date.today().isoformat()
    selectie = lees(SELECTIE, [])
    gepland = {str(s.get("match_id")) for s in selectie if isinstance(s, dict)
               and (s.get("date") or "") >= vandaag} if isinstance(selectie, list) else set()
    for w in b.get("wedstrijden", []):
        if str(w["id"]) in gepland:
            for c in (str(w["h"]), str(w["a"])):
                uit.setdefault(c, (b.get("clubs") or {}).get(c, "?"))
    return uit


def haal(club: str) -> bytes | None:
    """Het logo; None als Transfermarkt er geen heeft (404)."""
    verzoek = urllib.request.Request(LOGO.format(club), headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(verzoek, timeout=15) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def main() -> int:
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # De nummers zijn van Transfermarkt; een export van Sofascore heeft andere.
    if lees(DASHBOARD, {}).get("source") != "transfermarkt":
        return 0
    clubs, oud = nodig(), lees(UITVOER, {})
    kleuren = {} if "--opnieuw" in sys.argv else dict(oud)
    mislukt = 0
    for club, naam in clubs.items():
        if club in kleuren or club in MET_DE_HAND:
            continue
        try:
            png = haal(club)
            kleur = kleur_van(punten(png) or []) if png else None
            mislukt = 0
        except (OSError, ValueError, zlib.error, struct.error) as e:
            print(f"  ! logo van {naam} lukte niet: {e}")
            mislukt += 1
            if mislukt >= STOP_NA:
                print("  ! clubkleuren: gestopt; de volgende keer verder")
                break
            continue
        if kleur:
            kleuren[club] = kleur
            print(f"  ✓ kleur van {naam}: {kleur[0]}")
        time.sleep(0.2)
    # Ook na --opnieuw zonder internet nooit een kleur kwijtraken.
    kleuren = {**oud, **kleuren, **MET_DE_HAND}
    if kleuren != oud:
        import opslaan
        regels = ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}"
                            for k, v in sorted(kleuren.items(), key=lambda x: int(x[0])))
        opslaan.schrijf(UITVOER, "{\n" + regels + "\n}\n")
    return 0


if __name__ == "__main__":
    # Een kleur is versiering: gaat er iets mis, dan gaat de sync gewoon door.
    try:
        sys.exit(main())
    except Exception as e:      # noqa: BLE001
        print(f"  ! clubkleuren: {e}")
        sys.exit(0)
