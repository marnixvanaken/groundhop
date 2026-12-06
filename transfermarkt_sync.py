#!/usr/bin/env python3
"""
Transfermarkt sync — haal de gekoppelde wedstrijden op
=====================================================

Leest data/tm_match_map.json en haalt voor elke koppeling het wedstrijdrapport
plus de opstelling op. Het resultaat komt in data/selected_matches_tm.json, in
exact het schema van selected_matches.json.

Het originele selected_matches.json wordt NIET aangeraakt. Zolang de migratie
niet af is blijft dat de werkende bron, en kun je de twee naast elkaar leggen.

Elke wedstrijd wordt na het parsen gecachet in data/tm_match_cache/, zodat een
onderbroken of herhaalde run niet opnieuw gaat downloaden. Wissen van die map
forceert een verse ophaal.

Gebruik
-------
    python3 transfermarkt_sync.py              # alles wat nog niet gecachet is
    python3 transfermarkt_sync.py --limit 5    # eerst een handvol proberen
    python3 transfermarkt_sync.py --force      # negeer de cache
    python3 transfermarkt_sync.py --rapport    # alleen de stand, zonder ophalen
"""

from __future__ import annotations

import argparse
import json
import random
import time
from datetime import date
from pathlib import Path

import opslaan

from transfermarkt_poc import BASE, fetch, parse_match
import transfermarkt_paden as paden
from transfermarkt_selectie import SELECTIE, lees as lees_selectie, nog_te_spelen

SELECTED = Path("data/selected_matches.json")
MATCH_MAP = Path("data/tm_match_map.json")
UITGESTELD = Path("data/tm_uitgesteld.json")
CACHE = Path("data/tm_match_cache")
# Vóór de omwisseling naast de Sofascore-lijst, erna de lijst zelf. Twee
# wedstrijdlijsten die uit elkaar lopen is erger dan één die overschreven wordt.
UITVOER = paden.wedstrijden()

MIN_DELAY, MAX_DELAY = 2.0, 4.0

# Velden die het dashboard gebruikt en die we per wedstrijd willen tellen, om
# na afloop te kunnen zeggen wat de overstap concreet heeft opgeleverd.
# `round` is bij Transfermarkt vaak leeg bij bekerduels: daar staat een fase
# ("Groepsfase", "Achtste finale") in plaats van een nummer, en die komt in
# `round_name` terecht. Beide velden tellen mee, anders leest het rapport een
# betere weergave als verlies. Het dashboard toont `round` overigens alleen bij
# zoekresultaten uit de live Sofascore-API (dashboard.html:1604), nooit vanuit
# een opgeslagen wedstrijd.
TELVELDEN = ["date", "tournament", "round", "round_name", "venue", "attendance",
             "referee", "goals", "cards", "substitutions", "lineup"]


def wacht():
    time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))


def gevuld(record: dict, veld: str) -> bool:
    """Is dit veld daadwerkelijk gevuld? Lege lijsten en dicts tellen niet mee."""
    waarde = record.get(veld)
    if veld == "venue":
        return bool((waarde or {}).get("name"))
    if veld == "referee":
        return bool((waarde or {}).get("name"))
    if veld == "lineup":
        return bool((waarde or {}).get("home")) and bool((waarde or {}).get("away"))
    if isinstance(waarde, (list, dict)):
        return bool(waarde)
    return waarde not in (None, "", 0)


def haal_wedstrijd(tm_id: int, force: bool = False) -> dict | None:
    """Haalt en parst één wedstrijd. Gebruikt de cache tenzij --force."""
    CACHE.mkdir(parents=True, exist_ok=True)
    pad = CACHE / f"{tm_id}.json"
    if pad.exists() and not force:
        return json.loads(pad.read_text("utf-8"))

    try:
        html = fetch(f"{BASE}/spielbericht/index/spielbericht/{tm_id}")
        wacht()
        try:
            lineup_html = fetch(f"{BASE}/spielbericht/aufstellung/spielbericht/{tm_id}")
        except SystemExit:
            lineup_html = None      # opstelling ontbreekt: de rest blijft bruikbaar
    except SystemExit as e:
        print(f"    ✗ ophalen mislukt: {e}")
        return None

    try:
        record, diag = parse_match(html, tm_id, lineup_html)
    except Exception as e:
        # Een parserfout op één wedstrijd mag de andere 163 niet meenemen.
        print(f"    ✗ parsen mislukt: {type(e).__name__}: {e}")
        return None
    gemist = [r[0] for r in diag.rows if r[1] == "GEMIST"]
    record["_gemist"] = gemist

    # De cache wordt nooit ververst, dus alleen een afgelopen wedstrijd mag
    # erin. Wie een duel toevoegt op de dag zelf, krijgt anders voorgoed de
    # voorbeschouwing: geen uitslag, geen opstelling. Nu blijft hij in de
    # selectie staan en pakt de nachtelijke sync hem op zodra hij gespeeld is.
    reden = nog_niet_definitief(record)
    if reden:
        print(f"    … {reden} — de volgende sync probeert het opnieuw")
        return None
    opslaan.schrijf(pad, json.dumps(record, ensure_ascii=False, indent=2))
    return record


def nog_niet_definitief(record: dict, vandaag: str | None = None) -> str | None:
    """Een reden als dit record nog niet in de cache mag, anders None.

    Zonder eindstand is de wedstrijd niet gespeeld. Met een eindstand op de dag
    zelf kan het een tussenstand zijn, en vult Transfermarkt de opstelling en
    wissels vaak pas later aan. Pas de dag erna is het rapport af.
    """
    vandaag = vandaag or date.today().isoformat()
    if record.get("home_score") is None or record.get("away_score") is None:
        return "nog geen eindstand"
    if (record.get("date") or "") >= vandaag:
        return "gespeeld op de dag zelf"
    return None


def rapporteer(records: list[dict], mapping: dict, origineel: list[dict]):
    """Vergelijkt de opbrengst met de bestaande data."""
    n = len(records)
    print(f"\n{'=' * 78}\n  OPBRENGST — {n} wedstrijden opgehaald\n{'=' * 78}")
    if not n:
        return

    oud = {str(m["id"]): m for m in origineel}
    # Welke Sofascore-wedstrijd hoort bij welke TM-wedstrijd?
    tm_naar_sofa = {str(v["tm_match_id"]): k for k, v in mapping.items()}
    # Na de omwisseling staat er in SELECTED Transfermarkt-data, en dan wijst
    # geen enkele sleutel meer ergens heen. Een kolom vol nullen zou dan lezen
    # als totaal verlies, terwijl er niets te vergelijken valt — dus weglaten
    # en zeggen waarom.
    vergelijkbaar = sum(1 for r in records
                        if tm_naar_sofa.get(str(r["id"])) in oud)

    if vergelijkbaar:
        print(f"  {'veld':<16} {'Transfermarkt':>16}   {'was (Sofascore)':>16}")
        print(f"  {'-' * 16} {'-' * 16}   {'-' * 16}")
    else:
        print(f"  Er staat geen Sofascore-data meer naast om mee te vergelijken —")
        print(f"  {SELECTED} is al omgewisseld. De oude staat in data/sofascore_archief/.")
        print(f"\n  {'veld':<16} {'Transfermarkt':>16}")
        print(f"  {'-' * 16} {'-' * 16}")
    for veld in TELVELDEN:
        nieuw = sum(1 for r in records if gevuld(r, veld))
        if not vergelijkbaar:
            print(f"  {veld:<16} {nieuw:>7} / {n:<6}")
            continue
        oud_n = 0
        for r in records:
            sofa_id = tm_naar_sofa.get(str(r["id"]))
            if sofa_id and sofa_id in oud and gevuld(oud[sofa_id], veld):
                oud_n += 1
        pijl = "  ↑" if nieuw > oud_n else ("  ↓" if nieuw < oud_n else "   ")
        print(f"  {veld:<16} {nieuw:>7} / {n:<6} {pijl} {oud_n:>7} / {n}")

    problemen = [r for r in records if r.get("_gemist")]
    if problemen:
        print(f"\n  ▼ {len(problemen)} wedstrijden met gemiste velden:")
        for r in problemen[:10]:
            print(f"    {r.get('date', '?')}  {r['home_team']['name']} - "
                  f"{r['away_team']['name']}: {', '.join(r['_gemist'])}")
        if len(problemen) > 10:
            print(f"    ... en nog {len(problemen) - 10}")
    else:
        print(f"\n  Geen enkel gemist veld.")


def main():
    p = argparse.ArgumentParser(description="Haal de gekoppelde wedstrijden op")
    p.add_argument("--limit", type=int, help="stop na zoveel wedstrijden")
    p.add_argument("--force", action="store_true", help="negeer de cache")
    p.add_argument("--rapport", action="store_true",
                   help="toon alleen de stand, haal niets op")
    args = p.parse_args()

    # De selectie is de bron zodra hij bestaat; de koppeling is dan nog
    # uitsluitend herkomst. Zonder selectie draait de oude weg door, zodat een
    # half gemigreerde installatie niet stukloopt.
    selectie = lees_selectie()
    if selectie:
        mapping = {}
        for s in selectie:
            sleutel = str(s.get("sofascore_id") or f"tm{s['match_id']}")
            mapping[sleutel] = {"tm_match_id": int(s["match_id"]),
                                "date": s.get("date", ""),
                                "sofascore_label": s.get("label", "")}
        print(f"  {len(mapping)} wedstrijden in {SELECTIE}")
    elif MATCH_MAP.exists():
        mapping = json.loads(MATCH_MAP.read_text("utf-8"))
        print(f"  {len(mapping)} koppelingen in {MATCH_MAP}")
        print(f"    ! nog geen {SELECTIE} — draai transfermarkt_selectie.py --seed")
    else:
        raise SystemExit(f"  Geen {SELECTIE} en geen {MATCH_MAP} — draai eerst\n"
                         f"  transfermarkt_map.py --map en daarna "
                         f"transfermarkt_selectie.py --seed")
    try:
        origineel = json.loads(SELECTED.read_text("utf-8")) if SELECTED.exists() else []
    except ValueError:
        # Half geschreven (een volle schijf): alleen de vergelijking mist hem.
        print(f"  ! {SELECTED} is onleesbaar; de vergelijking slaat hem over")
        origineel = []

    if UITGESTELD.exists():
        uit = json.loads(UITGESTELD.read_text("utf-8"))
        print(f"  {len(uit)} wedstrijden uitgesteld (zie {UITGESTELD})")

    CACHE.mkdir(parents=True, exist_ok=True)
    # Een half geschreven wedstrijd telt niet als opgehaald: weg ermee, dan
    # haalt deze ronde hem opnieuw op.
    gecachet = set()
    for p in CACHE.glob("*.json"):
        if opslaan.leesbaar(p):
            gecachet.add(p.stem)
        else:
            p.unlink()
            print(f"  ! {p} was half geschreven; wordt opnieuw opgehaald")
    open_ = [(k, v) for k, v in mapping.items()
             if args.force or str(v["tm_match_id"]) not in gecachet]
    te_doen = [(k, v) for k, v in open_ if not nog_te_spelen(v)]
    print(f"  {len(gecachet)} al gecachet, {len(te_doen)} te doen")
    if len(open_) > len(te_doen):
        print(f"  {len(open_) - len(te_doen)} op vandaag of later — "
              f"die haalt de sync de dag na de wedstrijd op")

    if not args.rapport and te_doen:
        if args.limit:
            te_doen = te_doen[:args.limit]
            print(f"  beperkt tot {len(te_doen)}")
        print()
        mislukt = []
        for i, (sofa_id, info) in enumerate(te_doen, 1):
            print(f"  [{i}/{len(te_doen)}] {info['date']}  {info['sofascore_label']}")
            if haal_wedstrijd(info["tm_match_id"], args.force) is None:
                mislukt.append(f"{info['date']}  {info['sofascore_label']}")
            wacht()
        if mislukt:
            print(f"\n  ▼ {len(mislukt)} wedstrijden niet opgehaald — draai opnieuw,")
            print(f"    de rest zit in de cache en wordt overgeslagen:")
            for r in mislukt:
                print(f"    {r}")

    # Alles wat in de cache zit en in de mapping voorkomt, wordt uitvoer.
    wil = {str(v["tm_match_id"]) for v in mapping.values()}
    records = []
    for pad in sorted(CACHE.glob("*.json")):
        if pad.stem in wil:
            records.append(json.loads(pad.read_text("utf-8")))
    records.sort(key=lambda r: r.get("date") or "")

    rapporteer(records, mapping, origineel)

    # Het zoektabblad in het dashboard zoekt bij Sofascore en markeert een
    # resultaat als "al opgeslagen" door het event-ID te vergelijken met de
    # opgeslagen wedstrijden. Een Transfermarkt-record draagt een TM-ID, dus dat
    # zou na de overstap op niets meer matchen en zou elke wedstrijd die je al
    # hebt opnieuw aanbieden. De koppeling die we toch al hebben lost dat op:
    # we schrijven het Sofascore-ID mee, als herkomst, niet als sleutel.
    tm_naar_sofa = {str(v["tm_match_id"]): int(k)
                    for k, v in mapping.items() if k.isdigit()}
    schoon = []
    for r in records:
        rec = {k: v for k, v in r.items() if not k.startswith("_")}
        sofa = tm_naar_sofa.get(str(r["id"]))
        if sofa is not None:
            rec["sofascore_id"] = sofa
        schoon.append(rec)
    opslaan.schrijf(UITVOER, json.dumps(schoon, ensure_ascii=False, indent=2))
    print(f"\n  ✓ {UITVOER} geschreven ({len(schoon)} wedstrijden)")
    if UITVOER != SELECTED:
        print(f"    {SELECTED} is ongewijzigd — vergelijk eerst, vervang daarna.")


if __name__ == "__main__":
    main()
