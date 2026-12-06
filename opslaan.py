#!/usr/bin/env python3
"""
Opslaan zonder halve bestanden
==============================

Wie een bestand in één keer overschrijft en dan stokt (een volle schijf, een
crash, de stekker), houdt een half bestand over: een stuk JSON, of niets. De
volgende stap struikelt daar dan over, en de vorige versie is weg.

schrijf()  zet de tekst eerst naast het bestand en vervangt het daarna in één
           keer. Mislukt het, dan blijft het oude bestand heel.
herstel()  loopt bij het starten de JSON in data/ na. Wat niet te lezen is:
             in een cache       weg; de keten haalt het opnieuw op
             in git             terug zoals het daar staat: wat de laptop
                                live zet, staat daar in de laatste versie
             al het andere      opzij als <naam>.kapot, zodat de keten het
                                opnieuw maakt en de oude inhoud bewaard blijft

    python3 opslaan.py             # data/ nalopen en herstellen
    python3 opslaan.py --zelftest
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

DATA = Path("data")
# Staat in git, maar daar in een oude versie: de sync schrijft hem elke ronde
# opnieuw en zet hem niet live. Liever even geen lijst (dan wacht de keten op
# de sync) dan een oude (dan zou het dashboard terugvallen).
NIET_UIT_GIT = {"data/selected_matches.json"}


def schrijf(pad: Path, tekst: str) -> None:
    """Als pad.write_text(tekst, "utf-8"), maar nooit half."""
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    tijdelijk = pad.with_name(pad.name + ".nieuw")
    try:
        tijdelijk.write_text(tekst, "utf-8")
        for poging in range(10):
            try:
                tijdelijk.replace(pad)
                return
            except PermissionError:     # Windows: iemand leest het net
                if poging == 9:
                    raise
                time.sleep(0.5)
    except OSError:
        tijdelijk.unlink(missing_ok=True)
        raise


def leesbaar(pad: Path) -> bool:
    try:
        json.loads(Path(pad).read_bytes())
        return True
    except (ValueError, OSError):
        return False


def _in_git(pad: Path) -> bool:
    try:
        return subprocess.run(["git", "ls-files", "--error-unmatch", str(pad)],
                              capture_output=True).returncode == 0
    except OSError:                     # geen git
        return False


def _uit_git(pad: Path) -> bool:
    try:
        return subprocess.run(["git", "checkout", "--", str(pad)],
                              capture_output=True).returncode == 0
    except OSError:
        return False


def herstel(map_: Path = DATA, git: bool = True) -> list[tuple[Path, str]]:
    """Ruimt onleesbare JSON op. Geeft [(pad, wat er gebeurde)]."""
    gedaan = []
    for pad in sorted(Path(map_).rglob("*.json")):
        if leesbaar(pad):
            continue
        if any("cache" in deel for deel in pad.parent.parts):
            pad.unlink(missing_ok=True)
            gedaan.append((pad, "weggegooid, wordt opnieuw opgehaald"))
            continue
        if (git and pad.as_posix() not in NIET_UIT_GIT and _in_git(pad)
                and _uit_git(pad) and leesbaar(pad)):
            gedaan.append((pad, "teruggezet uit git"))
            continue
        pad.replace(pad.with_name(pad.name + ".kapot"))
        gedaan.append((pad, f"opzij gezet als {pad.name}.kapot, wordt opnieuw gemaakt"))
    return gedaan


def meld(gedaan: list[tuple[Path, str]]) -> None:
    if gedaan:
        print(f"  ! {len(gedaan)} half geschreven bestand(en) hersteld:")
        for pad, wat in gedaan:
            print(f"    {pad.as_posix()}: {wat}")


# ─── Zelftest ────────────────────────────────────────────────────────────────

def zelftest() -> int:
    import errno
    import tempfile
    fout = 0

    def toets(naam, kreeg, verwacht):
        nonlocal fout
        goed = kreeg == verwacht
        print(f"  {'ok  ' if goed else 'FOUT'} {naam}")
        if not goed:
            print(f"       verwacht {verwacht!r}, kreeg {kreeg!r}")
            fout += 1

    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        pad = d / "x.json"
        schrijf(pad, '{"oud": 1}')
        toets("schrijven", json.loads(pad.read_text("utf-8")), {"oud": 1})

        echt = Path.write_text

        def vol(self, *a, **k):
            echt(self, "{half")
            raise OSError(errno.ENOSPC, "No space left on device")

        Path.write_text = vol
        try:
            schrijf(pad, '{"nieuw": 2}')
            toets("een volle schijf geeft een fout", "geen fout", "fout")
        except OSError as e:
            toets("een volle schijf geeft een fout", e.errno, errno.ENOSPC)
        finally:
            Path.write_text = echt
        toets("en laat het oude bestand heel", json.loads(pad.read_text("utf-8")), {"oud": 1})
        toets("zonder rommel ernaast", sorted(p.name for p in d.iterdir()), ["x.json"])

        (d / "goed.json").write_text('{"a": 1}')
        (d / "leeg.json").write_text("")
        (d / "half.json").write_text('[{"id": 1}, {"i')
        (d / "tm_match_cache").mkdir()
        (d / "tm_match_cache" / "1.json").write_text('{"id"')
        (d / "tm_match_cache" / "2.json").write_text('{"id": 2}')
        gedaan = {p.relative_to(d).as_posix(): wat for p, wat in herstel(d, git=False)}
        toets("alleen wat niet te lezen is", sorted(gedaan),
              ["half.json", "leeg.json", "tm_match_cache/1.json"])
        toets("een kapotte cache gaat weg", (d / "tm_match_cache" / "1.json").exists(), False)
        toets("een goede cache blijft", (d / "tm_match_cache" / "2.json").exists(), True)
        toets("de rest gaat opzij, met inhoud", (d / "half.json.kapot").read_text(), '[{"id": 1}, {"i')
        toets("en is daarmee weg voor de keten", (d / "half.json").exists(), False)
        toets("een goed bestand blijft staan", (d / "goed.json").read_text(), '{"a": 1}')
        toets("een tweede keer is er niets te doen", herstel(d, git=False), [])

    print("\n  alles goed" if not fout else f"\n  {fout} fout")
    return 1 if fout else 0


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--zelftest" in sys.argv:
        sys.exit(zelftest())
    gedaan = herstel()
    meld(gedaan)
    if not gedaan:
        print("  ✓ alle bestanden in data/ zijn te lezen")
