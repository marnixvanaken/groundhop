#!/usr/bin/env python3
"""
Leest de proef voor Vakantie een speelplan goed, zonder Transfermarkt?
======================================================================

De pagina met het hele speelplan van een competitie is hier nagebootst: een
tabel per speelronde, met de datum en de tijd alleen bij het eerste duel van
een dag. Getoetst wordt of elk duel zijn eigen datum en tijd krijgt, of een
ronde die nog niet is ingedeeld als voorlopig telt, en of een onbekende code
via een club wordt opgezocht.

    python3 test/vakantie.test.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

MAP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MAP))
os.chdir(tempfile.mkdtemp(prefix="groundhop-vakantie-"))
import collecties_vul  # noqa: E402
import transfermarkt_map as tmap  # noqa: E402
import transfermarkt_poc as poc  # noqa: E402
import vakantie as v  # noqa: E402

tmap.wacht = lambda: None


def duel(mid, datum, tijd, thuis, uit, stand="-:-"):
    club = lambda c: (f'<td class="hauptlink"><a title="Club {c}" href="/club-{c}/spielplan/verein/{c}/saison_id/2026">Club {c}</a></td>'
                      f'<td><a href="/club-{c}/spielplan/verein/{c}/saison_id/2026"><img alt="Club {c}"></a></td>')
    return (f"<tr><td>{datum}</td><td>{tijd}</td>{club(thuis)}"
            f'<td><a href="/a_b/index/spielbericht/{mid}">{stand}</a></td>{club(uit)}</tr>')


def pagina(*rondes):
    kop = "<tr><th>Datum</th><th>Tijd</th><th>Thuis</th><th>Uitslag</th><th>Uit</th></tr>"
    return "<html><body>" + "".join(f"<div><h2>Speeldag</h2><table>{kop}{''.join(r)}</table></div>" for r in rondes) + "</body></html>"


DATUM = '<a href="/x/waspassiertheute/aktuell/new/datum/{}">{}</a>'
RONDES = (
    [duel(1, "vr 21-08-26", "21:00", 11, 12, "2:1"),
     duel(2, "za 22-08-26", "13:30", 13, 14, "0:0"),
     duel(3, "", "", 15, 16, "10:0")],
    [duel(4, DATUM.format("2027-02-27", "za 27-02-27"), "13:30", 12, 11),
     duel(5, "", "16:00", 14, 13),
     duel(6, "zo 28-02-27", "", 16, 15)],
    # Nog niet ingedeeld: de hele ronde op één moment.
    [duel(10 + i, "za 06-03-27" if not i else "", "16:00" if not i else "", 20 + 2 * i, 21 + 2 * i) for i in range(6)],
)


class Speelplan(unittest.TestCase):
    def setUp(self):
        self.duels = {d["id"]: d for d in v.lees_speelplan(pagina(*RONDES))}

    def test_elk_duel_een_keer_met_de_goede_clubs(self):
        self.assertEqual(len(self.duels), 12)
        self.assertEqual((self.duels[4]["h"]["id"], self.duels[4]["a"]["id"]), (12, 11))
        self.assertEqual(self.duels[4]["h"]["naam"], "Club 12")

    def test_datum_en_tijd_gelden_ook_voor_de_lege_rijen_eronder(self):
        self.assertEqual((self.duels[3]["d"], self.duels[3]["t"]), ("2026-08-22", "13:30"))
        self.assertEqual((self.duels[5]["d"], self.duels[5]["t"]), ("2027-02-27", "16:00"))

    def test_een_nieuwe_dag_zonder_tijd_erft_de_tijd_van_gisteren_niet(self):
        self.assertEqual((self.duels[6]["d"], self.duels[6]["t"]), ("2027-02-28", None))

    def test_gespeeld_of_niet(self):
        self.assertTrue(self.duels[3]["gespeeld"])
        self.assertFalse(self.duels[4]["gespeeld"])

    def test_samenvatting(self):
        s = v.vat_samen(list(self.duels.values()), "2027-01-01")
        self.assertEqual((s["duels"], s["gespeeld"], s["komend"], s["laatste"]), (12, 3, 9, "2027-03-06"))
        self.assertEqual(s["in_periode"]["2027-02-27"], {"duels": 2, "met_tijd": 2, "voorlopig": False})
        self.assertTrue(s["in_periode"]["2027-02-28"]["voorlopig"])
        self.assertTrue(s["in_periode"]["2027-03-06"]["voorlopig"])
        self.assertEqual(s["voorbeelden"][0], "2027-02-27 13:30 Club 12 - Club 11")

    def test_een_lege_pagina_geeft_geen_fout(self):
        self.assertEqual(v.vat_samen(v.lees_speelplan("<html></html>"), "2027-01-01")["duels"], 0)


class Proef(unittest.TestCase):
    """De hele ronde, met een nagemaakte Transfermarkt."""

    def setUp(self):
        v.UITVOER.unlink(missing_ok=True)
        self.paginas = {}
        poc.fetch = self.haal
        tmap.zoek_club_met_status = lambda naam: ([{"id": 99, "name": naam}], None)

    def haal(self, url, *_):
        for deel, html in self.paginas.items():
            if deel in url:
                return html
        raise SystemExit("  ✗ HTTP 404 van Transfermarkt.")

    def test_onbekende_code_via_een_club(self):
        self.paginas = {
            "/startseite/verein/99": '<header class="data-header"><span class="data-header__club">'
                                     '<a title="Liga" href="/x/startseite/wettbewerb/CRX1">Liga</a></span></header>',
            "/gesamtspielplan/wettbewerb/CRX1/": pagina(*RONDES)}
        u = v.proef_een("Costa Rica", None, "Saprissa", "2027-01-01")
        self.assertEqual((u["code"], u["code_via"], u["duels"]), ("CRX1", "Saprissa", 12))
        self.assertNotIn("fout", u)

    def test_onbereikbaar_telt_niet_als_gedraaid(self):
        Path("data").mkdir(exist_ok=True)
        tmap.zoek_club_met_status = lambda naam: ([], "HTTP 403")
        self.assertEqual(v.proef(), 1)
        self.assertFalse(v.gedaan())
        self.assertFalse(json.loads(v.UITVOER.read_text("utf-8"))["bereikbaar"])

    def test_een_uitkomst_staat_er_en_de_proef_draait_niet_nog_eens(self):
        Path("data").mkdir(exist_ok=True)
        self.paginas = {"/gesamtspielplan/wettbewerb/GB1/": pagina(*RONDES)}
        self.assertEqual(v.proef(), 0)
        self.assertTrue(v.gedaan())
        uit = json.loads(v.UITVOER.read_text("utf-8"))["competities"]
        self.assertEqual(len(uit), len(v.COMPETITIES))
        self.assertEqual(uit[0]["duels"], 12)
        self.assertIn("404", uit[1]["fout"])

    def test_een_onleesbare_pagina_neemt_een_fragment_mee(self):
        self.paginas = {"/gesamtspielplan/wettbewerb/GB1/": "<div>anders</div>" * 50}
        u = v.proef_een("Premier League", "GB1", "Arsenal FC", "2027-01-01")
        self.assertEqual(u["duels"], 0)
        self.assertIn("anders", u["fragment"])


if __name__ == "__main__":
    assert collecties_vul.seizoen_van("MLS1")
    unittest.main(verbosity=1)
