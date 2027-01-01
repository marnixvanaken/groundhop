#!/usr/bin/env python3
"""
Vakantie: welk voetbal er te zien is op je bestemming. Nu nog alleen de proef.

Voor In de buurt haalt buurt.py één pagina per club op. Voor een
vakantiekaart van de hele wereld zijn dat er veel te veel. Transfermarkt heeft
ook één pagina met het hele speelplan van een competitie:

    /x/gesamtspielplan/wettbewerb/<code>/saison_id/<jaar>

De proef haalt die pagina op van zes competities die zo veel mogelijk van
elkaar verschillen, en schrijft in data/vakantie_proef.json wat erin stond:
hoeveel duels, tot wanneer, hoeveel met een tijd, en wat er in de
voorjaarsvakantie gespeeld wordt. Vanuit de cloud is Transfermarkt niet
bereikbaar, dus de server draait dit één keer (server.py) en zet de uitkomst
op GitHub. Pas als de proef slaagt, komt er een scherm Vakantie.

Van een paar competities is de code niet zeker. Staat er op een code niets, of
is er geen code, dan zoekt de proef een bekende club uit die competitie op en
leest de code van diens clubpagina.

Gebruik
-------
    python3 vakantie.py --proef      # haal de zes op en schrijf de uitkomst
    python3 vakantie.py --toon       # toon de laatste uitkomst
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

UITVOER = Path("data/vakantie_proef.json")

# Hoger zetten laat de server de proef nog één keer draaien.
VERSIE = 1
# De voorjaarsvakantie (week 8 en 9), waar de schermen op getekend zijn.
PERIODE = ("2027-02-22", "2027-03-07")

# Naam, code op Transfermarkt (None: onbekend) en een club die er speelt.
COMPETITIES = [
    ("Premier League", "GB1", "Arsenal FC"),
    ("LaLiga", "ES1", "Real Madrid"),
    ("Major League Soccer", "MLS1", "Los Angeles FC"),
    ("J1 League", "JAP1", "Kashima Antlers"),
    ("Thai League", "THA1", "Buriram United"),
    ("Primera División (Costa Rica)", None, "Deportivo Saprissa"),
]

DUEL_RE = re.compile(r"/spielbericht/(\d+)")
CLUB_RE = re.compile(r"/verein/(\d+)")


def lees_speelplan(html: str) -> list[dict]:
    """Alle duels op de pagina: {'id', 'd', 't', 'h', 'a', 'gespeeld'}.

    Elke speelronde is een tabel. De datum en de tijd staan daarin alleen bij
    het eerste duel van een dag of een tijdstip; de rijen eronder zijn leeg en
    horen bij wat erboven staat. Een nieuwe tabel begint weer zonder. De
    thuisclub is de eerste clublink in de rij, de uitclub de tweede. Geen
    class-namen: die verandert Transfermarkt vaker dan zijn adressen.
    """
    from transfermarkt_map import _datum_uit_rij, tijd_uit_rij, uitslag_uit_rij
    from transfermarkt_poc import soep

    duels, gezien = [], set()
    for tabel in soep(html).find_all("table"):
        if tabel.find("table"):      # een tabel om de echte tabellen heen
            continue
        datum = tijd = None
        for rij in tabel.find_all("tr"):
            link = rij.find("a", href=DUEL_RE)
            clubs = []
            for a in rij.find_all("a", href=CLUB_RE):
                cid = int(CLUB_RE.search(a["href"]).group(1))
                naam = a.get_text(strip=True) or a.get("title") or ""
                bekend = next((c for c in clubs if c["id"] == cid), None)
                if bekend:
                    bekend["naam"] = bekend["naam"] or naam
                else:
                    clubs.append({"id": cid, "naam": naam})
            # De datum staat in een cel zonder clubs, en anders in een eigen rij.
            los = " ".join(td.get_text(" ", strip=True) for td in rij.find_all(["td", "th"])
                           if not td.find("a", href=CLUB_RE) and not td.find("a", href=DUEL_RE))
            nieuw = _datum_uit_rij(los)
            if nieuw and nieuw != datum:
                datum, tijd = nieuw, None
            tijd = tijd_uit_rij(los) or tijd
            if not link or len(clubs) != 2:
                continue
            mid = int(DUEL_RE.search(link["href"]).group(1))
            if mid in gezien:
                continue
            gezien.add(mid)
            duels.append({"id": mid, "d": datum, "t": tijd, "h": clubs[0], "a": clubs[1],
                          "gespeeld": uitslag_uit_rij(link.get_text(strip=True), "") is not None})
    return duels


def voorlopig(duels: list[dict]) -> bool:
    """Een ronde die nog niet is ingedeeld: geen tijden, of elk duel op
    hetzelfde moment. Dan staat de datum er alleen als plaatshouder."""
    momenten = {(d["d"], d["t"]) for d in duels}
    return not any(d["t"] for d in duels) or (len(duels) >= 6 and len(momenten) == 1)


def vat_samen(duels: list[dict], vandaag: str, periode: tuple[str, str] = PERIODE) -> dict:
    """Wat de pagina waard is voor een vakantiekaart."""
    komend = [d for d in duels if d["d"] and d["d"] >= vandaag and not d["gespeeld"]]
    straks = sorted((d for d in komend if periode[0] <= d["d"] <= periode[1]),
                    key=lambda d: (d["d"], d["t"] or "99"))
    per_dag: dict[str, list[dict]] = {}
    for d in straks:
        per_dag.setdefault(d["d"], []).append(d)
    return {
        "duels": len(duels),
        "met_datum": sum(1 for d in duels if d["d"]),
        "gespeeld": sum(1 for d in duels if d["gespeeld"]),
        "komend": len(komend),
        "komend_met_tijd": sum(1 for d in komend if d["t"]),
        "laatste": max((d["d"] for d in komend), default=None),
        "clubs": len({c["id"] for d in duels for c in (d["h"], d["a"])}),
        "in_periode": {dag: {"duels": len(ds), "met_tijd": sum(1 for d in ds if d["t"]),
                             "voorlopig": voorlopig(ds)} for dag, ds in per_dag.items()},
        # Om de tijden na te kunnen lopen: zijn ze plaatselijk of Nederlands?
        "voorbeelden": [f"{d['d']} {d['t'] or '--:--'} {d['h']['naam']} - {d['a']['naam']}"
                        for d in (straks or komend)[:6]],
    }


def code_van_club(club: str) -> tuple[str, str] | None:
    """(code, naam) van de competitie waarin deze club nu speelt."""
    from collecties_vul import lees_competitie
    from transfermarkt_map import wacht, zoek_club_met_status
    from transfermarkt_poc import BASE, fetch, soep

    gevonden, fout = zoek_club_met_status(club)
    if fout or not gevonden:
        print(f"    ! {club} niet gevonden{f': {fout}' if fout else ''}")
        return None
    wacht()
    return lees_competitie(fetch(f"{BASE}/x/startseite/verein/{gevonden[0]['id']}"), soep)


def proef_een(naam: str, code: str | None, club: str, vandaag: str) -> dict:
    from collecties_vul import seizoen_van
    from transfermarkt_map import wacht
    from transfermarkt_poc import BASE, fetch

    uit: dict = {"naam": naam, "code": code}
    html, duels = "", []
    for poging in ("code", "club"):
        if poging == "club":
            wacht()
            try:
                gevonden = code_van_club(club)
            except (Exception, SystemExit) as e:
                uit.setdefault("fout", str(e).strip()[:200])
                break
            if not gevonden or gevonden[0] == code:
                break
            uit["code"], uit["naam_op_transfermarkt"] = gevonden
            uit["code_via"] = club
            wacht()
        elif not code:
            continue
        jaar, seizoen = seizoen_van(uit["code"])
        uit.update(saison_id=jaar, seizoen=seizoen)
        try:
            html = fetch(f"{BASE}/x/gesamtspielplan/wettbewerb/{uit['code']}/saison_id/{jaar}")
            uit.pop("fout", None)
        except (Exception, SystemExit) as e:
            uit["fout"] = str(e).strip()[:200]
            continue
        duels = lees_speelplan(html)
        if duels:
            break
    uit["bytes"] = len(html)
    uit.update(vat_samen(duels, vandaag))
    # Las de parser te weinig, dan een stukje van de pagina erbij, zodat vanuit
    # de cloud te zien is hoe hij er echt uitziet.
    if html and uit["met_datum"] < max(1, 0.9 * uit["duels"]):
        plek = DUEL_RE.search(html)
        midden = plek.start() if plek else len(html) // 2
        uit["fragment"] = re.sub(r"\s+", " ", html[max(0, midden - 1500):midden + 1000])
    return uit


def proef() -> int:
    from transfermarkt_map import wacht
    import opslaan

    nu = datetime.now()
    uitkomsten = []
    for i, (naam, code, club) in enumerate(COMPETITIES):
        if i:
            wacht()
        print(f"  … {naam}")
        u = proef_een(naam, code, club, nu.date().isoformat())
        print(f"    {u['duels']} duels, {u['komend']} nog te spelen, tot {u['laatste'] or '?'}"
              + (f" — {u['fout']}" if u.get("fout") else ""))
        uitkomsten.append(u)
    # Helemaal niets opgehaald: geen internet, of Transfermarkt houdt de deur
    # dicht. Dat is ook een uitkomst, maar de server probeert het dan de
    # volgende nacht opnieuw.
    bereikbaar = any(u["bytes"] for u in uitkomsten)
    opslaan.schrijf(UITVOER, json.dumps(
        {"versie": VERSIE, "gedraaid": nu.isoformat(timespec="seconds"), "bereikbaar": bereikbaar,
         "periode": list(PERIODE), "competities": uitkomsten}, ensure_ascii=False, indent=1) + "\n")
    if not bereikbaar:
        print("  ✗ Transfermarkt was niet bereikbaar; de volgende nacht opnieuw")
        return 1
    print(f"  ✓ uitkomst in {UITVOER}")
    return 0


def gedaan() -> bool:
    """Is deze versie van de proef al gedraaid, met iets om te lezen?"""
    try:
        d = json.loads(UITVOER.read_text("utf-8"))
        return bool(d.get("bereikbaar")) and d.get("versie", 0) >= VERSIE
    except (OSError, ValueError, AttributeError):
        return False


def toon() -> int:
    if not UITVOER.exists():
        print("  De proef is nog niet gedraaid.")
        return 1
    data = json.loads(UITVOER.read_text("utf-8"))
    print(f"  Proef van {data['gedraaid']}")
    for u in data["competities"]:
        print(f"\n  {u['naam']} ({u['code']}): {u['duels']} duels, {u['komend_met_tijd']} van"
              f" {u['komend']} komende met tijd, tot {u['laatste']}")
        for dag, x in u["in_periode"].items():
            print(f"    {dag}: {x['duels']} duels, {x['met_tijd']} met tijd"
                  + (" (voorlopig)" if x["voorlopig"] else ""))
        for v in u["voorbeelden"]:
            print(f"      {v}")
        if u.get("fout"):
            print(f"    ! {u['fout']}")
    return 0


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--proef" in sys.argv:
        sys.exit(proef())
    if "--toon" in sys.argv:
        sys.exit(toon())
    print(__doc__)
