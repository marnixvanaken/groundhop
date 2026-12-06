#!/usr/bin/env python3
"""
Werken de albums zoals bedoeld, zonder Transfermarkt?
=====================================================

collecties_vul.py praat met Transfermarkt; hier staat dat buiten spel. De
pagina's zijn nagebootst, net genoeg om te zien of hij:

- op 1 januari en 1 juli het juiste seizoen kiest, ook voor een competitie in
  een kalenderjaar (Transfermarkt nummert die op het jaar ervoor: een duel in
  de Braziliaanse Série A op 31 augustus 2025 staat in saison_id 2024);
- de competitie van een club uit de kop van de clubpagina leest, en niet uit
  het menu erboven;
- een album toevoegt bij drie gezien clubs en niet bij twee;
- alleen ophaalt wat ontbreekt of van voor de laatste peildatum is;
- het oude seizoensbestand (één seizoen voor alles) nog leest.

    python3 test/collecties.test.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import types
import unittest
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup

MAP = Path(__file__).resolve().parent.parent

# Transfermarkt nagebootst: geen netwerk, en geen wachttijd tussen pagina's.
_poc = types.ModuleType("transfermarkt_poc")
_poc.BASE = "https://tm.test"
_poc.soep = lambda html: BeautifulSoup(html, "html.parser")
_poc.fetch = lambda url, dump=None, naam="": PAGINAS[url]
_map = types.ModuleType("transfermarkt_map")
_map.wacht = lambda: None
sys.modules["transfermarkt_poc"] = _poc
sys.modules["transfermarkt_map"] = _map
sys.path.insert(0, str(MAP))
import collecties_vul as cv  # noqa: E402

PAGINAS: dict[str, str] = {}
OPGEHAALD: list[str] = []


def clubpagina(competitie: tuple[str, str] | None) -> str:
    """Een clubpagina: bovenaan het menu met de grote competities, daaronder
    de kop met de competitie van de club zelf."""
    menu = '<nav><a href="/premier-league/startseite/wettbewerb/GB1">Premier League</a></nav>'
    kop = ""
    if competitie:
        code, naam = competitie
        kop = (f'<span class="data-header__club"><a title="{naam}" '
               f'href="/x/startseite/wettbewerb/{code}">{naam}</a></span>')
    return f'<html><body>{menu}<header class="data-header">{kop}</header></body></html>'


def lijst(code: str, n: int, eerste: int) -> list[dict]:
    return [{"naam": f"{code} club {i}", "tm": eerste + i, "stadion": f"{code} stadion {i}"} for i in range(n)]


def nep_haal_lijst(code, jaar, dump):
    OPGEHAALD.append(f"{code}-{jaar}")
    return lijst(code, 18, {"GB2": 1000, "L3": 2000, "NO1": 3000}.get(code, 9000))


class Seizoenen(unittest.TestCase):
    def test_peildatum(self):
        for dag, peil in [("2026-12-05", "2026-07-01"), ("2027-01-01", "2027-01-01"),
                          ("2027-06-30", "2027-01-01"), ("2027-07-01", "2027-07-01")]:
            self.assertEqual(cv.peildatum(date.fromisoformat(dag)).isoformat(), peil, dag)

    def test_augustus_tot_mei(self):
        self.assertEqual(cv.seizoen_van("GB2", date(2026, 12, 5)), (2026, "2026/27"))
        self.assertEqual(cv.seizoen_van("GB2", date(2027, 3, 1)), (2026, "2026/27"))
        self.assertEqual(cv.seizoen_van("GB2", date(2027, 7, 1)), (2027, "2027/28"))

    def test_kalenderjaar(self):
        self.assertEqual(cv.seizoen_van("NO1", date(2026, 12, 5)), (2025, "2026"))
        self.assertEqual(cv.seizoen_van("NO1", date(2027, 1, 1)), (2026, "2027"))
        # Uit je eigen data: Flamengo - Grêmio, 31 augustus 2025, saison_id 2024.
        self.assertEqual(cv.seizoen_van("BRA1", date(2025, 8, 31)), (2024, "2025"))


class Clubpagina(unittest.TestCase):
    def test_competitie_uit_de_kop(self):
        self.assertEqual(cv.lees_competitie(clubpagina(("GB2", "Championship")), _poc.soep),
                         ("GB2", "Championship"))

    def test_naam_na_het_logo(self):
        html = ('<header class="data-header"><a href="/x/startseite/wettbewerb/L3"><img src="l3.png"></a>'
                '<a href="/x/startseite/wettbewerb/L3"> 3. Liga </a></header>')
        self.assertEqual(cv.lees_competitie(html, _poc.soep), ("L3", "3. Liga"))

    def test_naam_uit_het_logo(self):
        html = ('<header class="data-header"><a href="/x/startseite/wettbewerb/GB2">'
                '<img src="gb2.png" alt="Championship"></a></header>')
        self.assertEqual(cv.lees_competitie(html, _poc.soep), ("GB2", "Championship"))

    def test_zonder_naam_de_bekende(self):
        html = '<header class="data-header"><a href="/x/startseite/wettbewerb/L3"><img src="l3.png"></a></header>'
        self.assertEqual(cv.lees_competitie(html, _poc.soep), ("L3", "3. Liga"))
        html = '<header class="data-header"><a href="/x/startseite/wettbewerb/XY9"></a></header>'
        self.assertEqual(cv.lees_competitie(html, _poc.soep), ("XY9", ""))

    def test_landenteam_zonder_competitie(self):
        self.assertIsNone(cv.lees_competitie(clubpagina(None), _poc.soep))

    def test_beker_telt_niet(self):
        self.assertIsNone(cv.lees_competitie(clubpagina(("CL", "Champions League")), _poc.soep))

    def test_codes(self):
        for code in ("NL1", "L3", "GB2", "AR1N", "MT1N", "NTD"):
            self.assertTrue(cv.is_competitie(code), code)
        for code in ("CL", "NLP", "EURO", "U21Q", "19YL", None):
            self.assertFalse(cv.is_competitie(code), code)


class Ronde(unittest.TestCase):
    """Een hele ronde in een lege map, met de clubs uit je data van nu."""

    def setUp(self):
        self.oud = os.getcwd()
        self.map = tempfile.TemporaryDirectory()
        os.chdir(self.map.name)
        Path("data").mkdir()
        ref = {"competities": [
            {"id": "eredivisie", "naam": "Eredivisie", "land": "nl", "seizoen": "2025/26",
             "tm_code": "NL1", "clubs": lijst("NL1", 18, 100)},
            {"id": "premier-league", "naam": "Premier League", "land": "en", "seizoen": "2025/26",
             "tm_code": "GB1", "clubs": lijst("GB1", 20, 500)},
        ]}
        Path("data/collecties.json").write_text(json.dumps(ref), "utf-8")
        # De oude vorm, opgehaald na 1 juli: de Eredivisie is vers, de Premier
        # League ontbreekt nog.
        Path("data/collecties_seizoen.json").write_text(json.dumps(
            {"seizoen": 2026, "opgehaald": "2026-09-26", "competities": {"eredivisie": lijst("NL1", 18, 100)}}),
            "utf-8")
        teams = ([("Millwall FC", 1, "GB2"), ("Watford FC", 2, "GB2"), ("Leicester City", 3, "GB2"),
                  ("Hannover 96", 4, "L2"), ("Fortuna Düsseldorf", 5, "L2"),
                  ("Nederland", 6, None), ("Nederland Onder 21", 7, None), ("PSV UEFA U19", 8, None),
                  ("PSV", 100, "NL1")])
        Path("data/dashboard_data.json").write_text(json.dumps({
            "source": "transfermarkt",
            "players": [{"nationality": "Nederland"}],
            "teams_visited": [{"id": i, "name": n} for n, i, _ in teams]}), "utf-8")
        PAGINAS.clear()
        OPGEHAALD.clear()
        namen = {"GB2": "Championship", "L2": "2. Bundesliga"}
        for _, i, code in teams:
            PAGINAS[f"{_poc.BASE}/x/startseite/verein/{i}"] = clubpagina(code and (code, namen.get(code, code)))
        self.echt = cv.haal_lijst
        cv.haal_lijst = nep_haal_lijst

    def tearDown(self):
        cv.haal_lijst = self.echt
        os.chdir(self.oud)
        self.map.cleanup()

    def draai(self, dag: str):
        echt = cv.date
        cv.date = type("nepdatum", (date,), {"today": classmethod(lambda c: date.fromisoformat(dag))})
        try:
            cv.main()
        finally:
            cv.date = echt
        return json.loads(Path("data/collecties_seizoen.json").read_text("utf-8"))["competities"]

    def test_drie_clubs_geeft_een_album(self):
        comps = self.draai("2026-12-05")
        # Alleen wat ontbrak, en de nieuwe competitie.
        self.assertEqual(OPGEHAALD, ["GB1-2026", "GB2-2026"])
        self.assertIn("gb2", comps)
        self.assertNotIn("l2", comps)
        gb2 = comps["gb2"]
        self.assertEqual((gb2["naam"], gb2["land"], gb2["seizoen"], gb2["auto"]),
                         ("Championship", "en", "2026/27", True))
        self.assertEqual(comps["eredivisie"]["seizoen"], "2026/27")
        # Landen- en jeugdteams zijn niet opgezocht, PSV (in een album) ook niet.
        cache = json.loads(Path("data/collecties_clubs.json").read_text("utf-8"))
        self.assertEqual(sorted(cache["clubs"]), ["1", "2", "3", "4", "5"])

    def test_tweede_ronde_doet_niets(self):
        self.draai("2026-12-05")
        OPGEHAALD.clear()
        self.draai("2026-12-20")
        self.assertEqual(OPGEHAALD, [])

    def test_een_januari_alles_opnieuw(self):
        self.draai("2026-12-05")
        OPGEHAALD.clear()
        comps = self.draai("2027-01-01")
        self.assertEqual(sorted(OPGEHAALD), ["GB1-2026", "GB2-2026", "NL1-2026"])
        self.assertEqual(comps["gb2"]["opgehaald"], "2027-01-01")

    def test_een_juli_volgend_seizoen(self):
        self.draai("2026-12-05")
        OPGEHAALD.clear()
        comps = self.draai("2027-07-01")
        self.assertEqual(sorted(OPGEHAALD), ["GB1-2027", "GB2-2027", "NL1-2027"])
        self.assertEqual(comps["eredivisie"]["seizoen"], "2027/28")

    def test_gedegradeerd_uit_de_terugvallijst(self):
        # Burnley staat in de terugvallijst van de Premier League (2025/26),
        # maar niet in die van dit seizoen: dan telt hij voor de Championship.
        ref = json.loads(Path("data/collecties.json").read_text("utf-8"))
        ref["competities"][1]["clubs"].append({"naam": "Burnley FC", "tm": 1132, "stadion": "Turf Moor"})
        Path("data/collecties.json").write_text(json.dumps(ref), "utf-8")
        d = json.loads(Path("data/dashboard_data.json").read_text("utf-8"))
        d["teams_visited"] = [t for t in d["teams_visited"] if t["id"] != 3] + [{"id": 1132, "name": "Burnley FC"}]
        Path("data/dashboard_data.json").write_text(json.dumps(d), "utf-8")
        PAGINAS[f"{_poc.BASE}/x/startseite/verein/1132"] = clubpagina(("GB2", "Championship"))
        comps = self.draai("2026-12-05")
        self.assertIn("gb2", comps)

    def test_album_zonder_naam_krijgt_er_een(self):
        sz = json.loads(Path("data/collecties_seizoen.json").read_text("utf-8"))
        sz["competities"]["l3"] = {"naam": "", "land": "de", "tm_code": "L3", "auto": True,
                                   "seizoen": "2026/27", "saison_id": 2026,
                                   "opgehaald": "2026-12-05", "clubs": lijst("L3", 20, 2000)}
        Path("data/collecties_seizoen.json").write_text(json.dumps(sz), "utf-8")
        comps = self.draai("2026-12-06")
        self.assertEqual(comps["l3"]["naam"], "3. Liga")

    def test_twee_clubs_is_te_weinig(self):
        Path("data/dashboard_data.json").write_text(json.dumps({
            "source": "transfermarkt", "players": [],
            "teams_visited": [{"id": 4, "name": "Hannover 96"}, {"id": 5, "name": "Fortuna Düsseldorf"}]}),
            "utf-8")
        comps = self.draai("2026-12-05")
        self.assertEqual([k for k, v in comps.items() if v.get("auto")], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
