#!/usr/bin/env python3
"""
Klopt de add-on voor Home Assistant (homeassistant/groundhop/)?
================================================================

Home Assistant bouwt de add-on zelf, op de Green, uit wat er op GitHub staat.
Gaat daar iets mis, dan zie je dat pas in het logboek van de add-on. Deze toets
rekent het vooraf na:

- Home Assistant zoekt in de hele repo naar bestanden met de naam config.yaml
  of config.json en houdt elk daarvan voor een add-on. Er mag er dus maar één
  zijn.
- De Dockerfile installeert dezelfde onderdelen als requirements.txt.
- De poort in config.yaml is die van server.py.
- run.sh en de Dockerfile hebben Unix-regeleinden; met CRLF start bash niet.

    python3 test/homeassistant.test.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

MAP = Path(__file__).resolve().parent.parent
ADDON = MAP / "homeassistant" / "groundhop"


def bestanden() -> list[str]:
    """Wat er op GitHub staat (en dus wat Home Assistant ziet)."""
    r = subprocess.run(["git", "ls-files"], cwd=MAP, capture_output=True, text=True)
    if r.returncode == 0:
        return r.stdout.splitlines()
    return [str(p.relative_to(MAP)) for p in MAP.rglob("*")
            if p.is_file() and ".git" not in p.parts and "node_modules" not in p.parts]


def pakketten() -> list[str]:
    namen = []
    for regel in (MAP / "requirements.txt").read_text("utf-8").splitlines():
        regel = regel.split("#")[0].strip()
        if regel:
            namen.append(re.split(r"[<>=!~\[ ]", regel)[0].lower())
    return namen


def main() -> int:
    fouten = []
    config = (ADDON / "config.yaml").read_text("utf-8")
    dockerfile = (ADDON / "Dockerfile").read_text("utf-8")
    run = (ADDON / "run.sh").read_bytes()

    if not (MAP / "repository.yaml").is_file():
        fouten.append("repository.yaml ontbreekt in de hoofdmap")

    configs = [f for f in bestanden()
               if Path(f).name in ("config.yaml", "config.yml", "config.json")
               and not any(d.startswith(".") or d == "rootfs" for d in Path(f).parts)]
    if configs != ["homeassistant/groundhop/config.yaml"]:
        fouten.append(f"Home Assistant ziet deze bestanden als add-on: {configs}")

    for pakket in pakketten():
        if not re.search(rf'"{re.escape(pakket)}[<>=!~"]', dockerfile, re.I):
            fouten.append(f"{pakket} staat in requirements.txt maar niet in de Dockerfile")

    poort = re.search(r"^PORT = (\d+)", (MAP / "server.py").read_text("utf-8"), re.M).group(1)
    if f"{poort}/tcp: {poort}" not in config or f"[PORT:{poort}]" not in config:
        fouten.append(f"config.yaml gebruikt niet poort {poort} van server.py")

    if not re.search(r'^version: "\d+\.\d+\.\d+"$', config, re.M):
        fouten.append('config.yaml mist een versie als "1.2.3"')
    if not re.search(r"^  - aarch64$", config, re.M):
        fouten.append("config.yaml mist aarch64 (de processor van de Green)")
    if "addon_config:rw" not in config:
        fouten.append("config.yaml geeft de map voor de data van de laptop niet door")

    if not run.startswith(b"#!/usr/bin/env bash\n"):
        fouten.append("run.sh begint niet met #!/usr/bin/env bash")
    for naam, inhoud in (("run.sh", run), ("Dockerfile", dockerfile.encode())):
        if b"\r" in inhoud:
            fouten.append(f"{naam} heeft CRLF-regeleinden")
    if b"exec python3 opstarten.py" not in run or b"GROUNDHOP_ADDON=1" not in run:
        fouten.append("run.sh start opstarten.py niet als add-on")
    if "GROUNDHOP_ADDON" not in (MAP / "opstarten.py").read_text("utf-8"):
        fouten.append("opstarten.py kijkt niet of hij in de add-on draait")

    for f in fouten:
        print(f"  ✗ {f}")
    if not fouten:
        print("  ✓ add-on voor Home Assistant klopt")
    return 1 if fouten else 0


if __name__ == "__main__":
    sys.exit(main())
