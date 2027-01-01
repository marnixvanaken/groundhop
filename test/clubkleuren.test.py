#!/usr/bin/env python3
"""
Klopt de kleur die clubkleuren.py uit een logo haalt?
=====================================================

Zonder internet: de logo's zijn hier zelf getekend, als PNG met elk van de
vijf rijfilters die in een PNG mogen zitten. Getoetst wordt of de juiste kleur
wint, of de tekst erop leesbaar is, of een bestaande kleur nooit verdwijnt, en
of data/clubkleuren.json zelf aan de norm voldoet.

    python3 test/clubkleuren.test.py
"""

from __future__ import annotations

import json
import os
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

MAP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MAP))
import clubkleuren as ck  # noqa: E402

ck.time.sleep = lambda _: None
ROOD, WIT, GEEL, ZWART, NIETS = (200, 20, 30, 255), (255, 255, 255, 255), (255, 221, 0, 255), (10, 10, 10, 255), (0, 0, 0, 0)


def png(rijen, filter_=0) -> bytes:
    """Een PNG (RGBA) van rijen pixels, met overal hetzelfde rijfilter."""
    breed, vorige, rauw = len(rijen[0]), [0] * (4 * len(rijen[0])), b""
    for rij in rijen:
        r, uit = [x for p in rij for x in p], []
        for i, x in enumerate(r):
            a, b, c = (r[i - 4] if i > 3 else 0), vorige[i], (vorige[i - 4] if i > 3 else 0)
            p = a + b - c
            paeth = a if abs(p - a) <= abs(p - b) and abs(p - a) <= abs(p - c) else b if abs(p - b) <= abs(p - c) else c
            uit.append((x - (0, a, b, (a + b) // 2, paeth)[filter_]) % 256)
        rauw += bytes([filter_]) + bytes(uit)
        vorige = r
    deel = lambda naam, d: struct.pack(">I", len(d)) + naam + d + struct.pack(">I", zlib.crc32(naam + d))
    return (b"\x89PNG\r\n\x1a\n" + deel(b"IHDR", struct.pack(">IIBBBBB", breed, len(rijen), 8, 6, 0, 0, 0))
            + deel(b"IDAT", zlib.compress(rauw)) + deel(b"IEND", b""))


LOGO = [[NIETS, ROOD, ROOD, WIT], [ROOD, ROOD, WIT, WIT], [ZWART, ROOD, ROOD, WIT], [NIETS, ROOD, ROOD, NIETS]]


class Kleur(unittest.TestCase):
    def test_elk_rijfilter_geeft_dezelfde_pixels(self):
        for f in range(5):
            self.assertEqual(ck.punten(png(LOGO, f)), [p for rij in LOGO for p in rij], f"filter {f}")

    def test_iets_anders_dan_een_png_is_geen_logo(self):
        self.assertIsNone(ck.punten(b"<html>"))

    def test_de_clubkleur_wint_van_wit_en_zwart(self):
        kleur, tekst = ck.kleur_van(ck.punten(png(LOGO)))
        r, g, b = ck.rgb(kleur)
        self.assertTrue(r > 150 and g < 60 and b < 60, kleur)
        self.assertEqual(tekst, ck.WIT)

    def test_op_een_lichte_kleur_staat_donkere_tekst(self):
        self.assertEqual(ck.kleur_van([GEEL] * 9)[1], ck.ZWART)

    def test_een_zwart_wit_logo_wordt_donker(self):
        self.assertLess(ck.helderheid(ck.rgb(ck.kleur_van([ZWART] * 5 + [WIT] * 5)[0])), 0.05)
        self.assertIsNone(ck.kleur_van([WIT, NIETS]))

    def test_elke_kleur_haalt_de_norm(self):
        for r in range(0, 256, 51):
            for g in range(0, 256, 51):
                for b in range(0, 256, 51):
                    k, t = ck.met_tekst((r, g, b))
                    self.assertGreaterEqual(ck.contrast(k, t), ck.NORM, (r, g, b))

    def test_de_opgeslagen_kleuren_ook(self):
        for club, (k, t) in json.loads((MAP / ck.UITVOER).read_text("utf-8")).items():
            self.assertGreaterEqual(ck.contrast(k, t), ck.NORM, club)


class Ronde(unittest.TestCase):
    def setUp(self):
        os.chdir(tempfile.mkdtemp(prefix="groundhop-kleuren-"))
        Path("data").mkdir()
        duel = {"home_team": {"id": 1, "name": "Een"}, "away_team": {"id": 2, "name": "Twee"}}
        ck.DASHBOARD.write_text(json.dumps({"source": "transfermarkt", "matches": [duel]}), "utf-8")
        self.gevraagd = []

    def draai(self, haal):
        ck.haal = lambda c: self.gevraagd.append(c) or haal(c)
        self.assertEqual(ck.main(), 0)
        return json.loads(ck.UITVOER.read_text("utf-8"))

    def test_alleen_wat_ontbreekt_wordt_opgehaald(self):
        ck.UITVOER.write_text('{"1": ["#123456", "#ffffff"]}', "utf-8")
        uit = self.draai(lambda c: png(LOGO))
        self.assertEqual(self.gevraagd, ["2"])
        self.assertEqual(uit["1"], ["#123456", "#ffffff"])
        self.assertIn("2", uit)

    def test_zonder_internet_blijft_alles_staan(self):
        def weg(_):
            raise OSError("geen verbinding")
        ck.UITVOER.write_text('{"1": ["#123456", "#ffffff"]}', "utf-8")
        self.assertEqual(self.draai(weg)["1"], ["#123456", "#ffffff"])

    def test_met_de_hand_gaat_voor(self):
        self.assertEqual(self.draai(lambda c: None)["383"], ck.MET_DE_HAND["383"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
