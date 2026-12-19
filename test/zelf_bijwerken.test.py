#!/usr/bin/env python3
"""
Werkt GroundHop op de Green zichzelf bij?
=========================================

Op Home Assistant kijkt server.py elk uur of er een nieuwe versie op GitHub
staat (opstarten.nieuwe_code). Zo ja, dan stopt hij met code HERSTART en haalt
opstarten.py die versie op. Deze toets doet dat na met een nagemaakte GitHub
(een kale repo) in een tijdelijke map:

- Alleen nieuwe data op GitHub (wat publiceer.py daar zet) telt niet.
- Nieuwe code wel; dan geeft nieuwe_code de commit van GitHub.
- Na een herstart vanaf dezelfde versie (het bijwerken lukte niet) wacht hij
  een dag, anders herstart hij elk uur.
- Bijwerken laat de eigen data van de Green staan, ook als die verschilt van
  wat er op GitHub staat, zonder conflictregels in de JSON.

    python3 test/zelf_bijwerken.test.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MAP = Path(__file__).resolve().parent.parent
DATA = "data/tm_selectie.json"


def git(map: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=map, capture_output=True, text=True,
                       env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr}")
    return r.stdout.strip()


def commit(map: Path, pad: str, inhoud: str, bericht: str):
    (map / pad).parent.mkdir(parents=True, exist_ok=True)
    (map / pad).write_text(inhoud, "utf-8")
    git(map, "add", pad)
    git(map, "commit", "-q", "-m", bericht)
    git(map, "push", "-q")


def python(map: Path, thuis: Path, code: str) -> str:
    """Draai `code` met opstarten.py uit `map`, zoals in de add-on."""
    env = {**os.environ, "GROUNDHOP_ADDON": "1", "HOME": str(thuis),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    r = subprocess.run([sys.executable, "-c", code], cwd=map, capture_output=True,
                       text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return r.stdout.strip()


def main() -> int:
    fouten = []

    def klopt(ok: bool, wat: str):
        print(f"  {'✓' if ok else '✗'} {wat}")
        if not ok:
            fouten.append(wat)

    tmp = Path(tempfile.mkdtemp(prefix="groundhop-bijwerken-"))
    try:
        github, ik, green, thuis = tmp / "github.git", tmp / "ik", tmp / "green", tmp / "thuis"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(github)], check=True)
        subprocess.run(["git", "clone", "-q", str(github), str(ik)], check=True,
                       capture_output=True)
        git(ik, "checkout", "-q", "-b", "main")
        for f in ("opstarten.py", "publiceer.py", "opslaan.py"):
            shutil.copy(MAP / f, ik / f)
        (ik / "data").mkdir()
        (ik / DATA).write_text(json.dumps([{"match_id": 1}], indent=1) + "\n", "utf-8")
        git(ik, "add", ".")
        git(ik, "commit", "-q", "-m", "begin")
        git(ik, "push", "-q", "-u", "origin", "main")
        subprocess.run(["git", "clone", "-q", str(github), str(green)], check=True,
                       capture_output=True)

        nieuw = "import opstarten; print(opstarten.nieuwe_code() or '')"
        klopt(python(green, thuis, nieuw) == "", "niets nieuw op GitHub: geen herstart")

        # Wat publiceer.py vanaf de Green live zet: alleen data.
        commit(ik, DATA, json.dumps([{"match_id": 1}, {"match_id": 2}], indent=1) + "\n",
               "Data bijgewerkt vanaf Home Assistant")
        klopt(python(green, thuis, nieuw) == "", "alleen nieuwe data: geen herstart")

        commit(ik, "app/scherm.html", "<p>nieuw</p>\n", "Nieuw scherm")
        doel = git(ik, "rev-parse", "HEAD")
        klopt(python(green, thuis, nieuw) == doel, "nieuwe code: herstart naar de commit van GitHub")

        head = git(green, "rev-parse", "HEAD")
        uit = python(green, thuis, f"""
import opstarten, time
print(opstarten.mag_herstarten({head!r}))
opstarten.noteer_herstart({head!r}, {doel!r})
print(opstarten.mag_herstarten({head!r}))
print(opstarten.mag_herstarten("andere"))
print(opstarten.mag_herstarten({head!r}, nu=time.time() + 25 * 3600))
""").split()
        klopt(uit == ["True", "False", "True", "True"],
              f"na een mislukte herstart een dag wachten (kreeg {uit})")

        # De Green zette een wedstrijd in zijn selectie die nog niet live staat;
        # op GitHub staat een oudere versie dan de zijne, en die verschilt van
        # wat de Green had opgehaald.
        eigen = json.dumps([{"match_id": 1}, {"match_id": 2}, {"match_id": 3}], indent=1) + "\n"
        (green / DATA).write_text(eigen, "utf-8")
        uit = python(green, thuis, "import opstarten; print(opstarten.bijwerken())")
        klopt(git(green, "rev-parse", "HEAD") == doel, "bijwerken haalt de nieuwe versie op")
        klopt((green / "app/scherm.html").exists(), "de nieuwe code staat op de Green")
        klopt((green / DATA).read_text("utf-8") == eigen,
              "de eigen data van de Green blijft staan, zonder conflictregels")
        klopt(git(green, "stash", "list") == "", "niets achtergebleven in git stash")
        klopt(python(green, thuis, nieuw) == "", "daarna: niets nieuw meer")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if not fouten:
        print("  ✓ zelf bijwerken klopt")
    return 1 if fouten else 0


if __name__ == "__main__":
    sys.exit(main())
