#!/usr/bin/env python3
"""
GroundHop starten op Windows. GroundHop.bat roept dit aan; op de Mac doet
GroundHop.command hetzelfde.

Haalt de nieuwste versie op, installeert wat ontbreekt, start de server en
opent de app in je browser. Laat het venster open zolang je GroundHop
gebruikt; sluit het om te stoppen.

Dit staat in Python en niet in het .bat-bestand zelf: cmd leest een .bat regel
voor regel terwijl hij draait, en git pull kan dat bestand onder zijn handen
veranderen. Python leest een script in één keer.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

MAP = Path(__file__).resolve().parent
ADRES = "http://localhost:4000"
# In de add-on van Home Assistant (homeassistant/groundhop/run.sh) is er geen
# scherm en geen browser: daar open je de app op je telefoon of laptop.
ADDON = bool(os.environ.get("GROUNDHOP_ADDON"))
# Met deze code stopt server.py als er op GitHub een nieuwe versie staat (zie
# zelf_bijwerken in server.py); dan begint dit script weer van voren af aan.
HERSTART = 75
# Wanneer de server laatst opnieuw startte voor een nieuwe versie, en vanaf welke.
STAND = Path.home() / ".groundhop" / "zelf_bijwerken.json"


def draait_al() -> bool:
    """Antwoordt er al iets op de poort? Net als curl in GroundHop.command telt
    elk antwoord, ook een foutcode."""
    zonder_proxy = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        zonder_proxy.open(ADRES + "/api/bron", timeout=2)
        return True
    except urllib.error.HTTPError:
        return True
    except Exception:
        return False


def git(*args: str, timeout: float | None = None) -> subprocess.CompletedProcess:
    # Zonder terminal kan git niet om een wachtwoord vragen; laat hem dan
    # meteen stoppen in plaats van te wachten.
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=MAP,
                          encoding="utf-8", errors="replace", timeout=timeout,
                          env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})


def vingerafdruk() -> str:
    return hashlib.sha1(Path(__file__).read_bytes()).hexdigest()


def bijwerken() -> bool:
    """Haalt de nieuwste versie op. Geeft True als dit script zelf veranderde."""
    if not shutil.which("git"):
        print("  ! Git ontbreekt; ik start de versie die er staat.")
        print("    Installeer Git for Windows (git-scm.com) om bij te werken.")
        return False
    import publiceer  # alleen voor de lijst bestanden; standaardbibliotheek

    voor = vingerafdruk()
    # publiceer.py zet data rechtstreeks op GitHub. Een bestand dat daar zo voor
    # het eerst verschijnt, staat hier nog als nieuw, en dan weigert git pull
    # ("would be overwritten"). Even opzij, en daarna de eigen versie terug:
    # die van deze laptop is de nieuwste.
    # Op de Green geldt dat voor alle data: alles op GitHub komt van hier. Laat
    # je die aan git stash over, dan kan hij bij eigen, nog niet live gezette
    # data conflictregels in de JSON zetten.
    opzij = []
    for f in publiceer.BESTANDEN:
        pad = MAP / f
        if not pad.exists():
            continue
        nieuw = git("ls-files", "--error-unmatch", f).returncode != 0
        gewijzigd = (ADDON and not nieuw
                     and git("diff", "--quiet", "HEAD", "--", f).returncode != 0)
        if nieuw or gewijzigd:
            pad.replace(pad.with_name(pad.name + ".lokaal"))
            if gewijzigd:
                git("checkout", "HEAD", "--", f)
            opzij.append(pad)
    try:
        # --autostash zet je eigen, nog niet gepubliceerde data even opzij en
        # daarna terug.
        r = git("pull", "--ff-only", "--autostash", "-q")
    finally:
        for pad in opzij:
            pad.with_name(pad.name + ".lokaal").replace(pad)
    if r.returncode != 0:
        print("  ! Bijwerken lukte niet; ik start de versie die er staat.")
        for regel in (r.stderr or r.stdout).strip().splitlines():
            print(f"    {regel}")
        return False
    print("  ✓ Nieuwste versie")
    return vingerafdruk() != voor


def nieuwe_code() -> str | None:
    """Staat er op GitHub een nieuwe versie van de code? Geeft dan die commit,
    anders None.

    Alleen nieuwe data telt niet: publiceer.py zet die zelf op GitHub, dus die
    staat hier al. Dit haalt alleen op (git fetch) en verandert niets aan de
    bestanden; bijwerken() doet dat bij het starten.
    """
    import publiceer
    if not shutil.which("git"):
        return None
    try:
        if git("fetch", "-q", timeout=300).returncode != 0:
            return None  # geen internet of GitHub hapert: het volgende uur weer
    except subprocess.TimeoutExpired:
        return None
    head = git("rev-parse", "HEAD").stdout.strip()
    doel = git("rev-parse", "@{u}").stdout.strip()
    if not head or not doel or head == doel:
        return None
    # Kan git pull --ff-only er niet komen, dan helpt opnieuw starten niet.
    if git("merge-base", "--is-ancestor", head, doel).returncode != 0:
        return None
    r = git("diff", "--name-only", head, doel)
    if r.returncode != 0:
        return None
    code = [f for f in r.stdout.splitlines() if f and f not in publiceer.BESTANDEN]
    return doel if code else None


def mag_herstarten(head: str, nu: float | None = None) -> bool:
    """Niet opnieuw starten als dat vanaf deze versie al eens gebeurde en het
    bijwerken toen niet lukte: dan zou de server elk uur herstarten. Na een
    dag mag het weer."""
    import json
    try:
        stand = json.loads(STAND.read_text("utf-8"))
    except (OSError, ValueError):
        return True
    nu = time.time() if nu is None else nu
    return not (stand.get("van") == head and nu - stand.get("tijd", 0) < 24 * 3600)


def noteer_herstart(head: str, doel: str):
    import json
    STAND.parent.mkdir(parents=True, exist_ok=True)
    STAND.write_text(json.dumps({"van": head, "naar": doel, "tijd": time.time()}), "utf-8")


def installeren():
    try:
        import bs4, curl_cffi, lxml, rich  # noqa: F401
        return
    except ImportError:
        pass
    print("  … onderdelen installeren (eenmalig)")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "-q",
                        "-r", "requirements.txt"])
    if r.returncode != 0:
        print("  ! Installeren lukte niet (zie hierboven).")


def schijfruimte():
    """Op een volle schijf strandt alles halverwege het opslaan; zeg het meteen."""
    try:
        vrij = shutil.disk_usage(MAP).free
    except OSError:
        return
    if vrij < 500 * 1024 ** 2:
        print(f"  ✗ Nog maar {vrij // 1024 ** 2} MB vrij op de schijf. Zo kan GroundHop"
              " niets opslaan: maak eerst ruimte vrij.")


def wakker_houden():
    """Zolang de server draait, valt Windows niet in slaap: anders slaat hij de
    nachtelijke ronde en het ophalen van de marktwaarde over. Het deksel dicht
    doet hem nog wel slapen. Geldt tot dit proces stopt."""
    if sys.platform == "win32":
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)


def main() -> int:
    os.chdir(MAP)
    print()
    print("  ⚽ GroundHop")
    print("  ─────────────────────────────")
    schijfruimte()

    if draait_al():
        print("  ✓ Draait al — de app gaat open.")
        webbrowser.open(ADRES)
        return 0

    # Verandert dit script zelf mee, dan start het opnieuw: de stappen hieronder
    # zijn al ingelezen, en de nieuwe zouden anders pas bij de volgende start
    # gebeuren.
    # Wat een volle schijf of een crash half schreef, eerst rechtzetten: anders
    # struikelt de eerste stap die het leest.
    import opslaan
    opslaan.meld(opslaan.herstel())

    if "--bijgewerkt" not in sys.argv and bijwerken():
        print("  ↻ het startbestand is bijgewerkt — opnieuw starten")
        return subprocess.run([sys.executable, __file__, "--bijgewerkt"]).returncode

    installeren()

    # De albums bijwerken (een nieuw seizoen op 1 januari en 1 juli, een nieuwe
    # competitie bij drie gezien clubs), en wat daardoor veranderde meteen live
    # zetten.
    subprocess.run([sys.executable, "collecties_vul.py"])
    subprocess.run([sys.executable, "publiceer.py", "--als-gekoppeld"])

    if subprocess.run([sys.executable, "app/build_app_data.py"],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        print("  ✓ App-data bijgewerkt")

    if ADDON:
        # Het IP-adres van de Green is hier niet te zien: de add-on draait in
        # een eigen netwerkje binnen Home Assistant.
        print("  ✓ Server start — open http://<IP-adres van de Green>:4000 op je telefoon of laptop.")
        print("    Het IP-adres staat in Home Assistant onder Instellingen → Systeem → Netwerk.")
    else:
        threading.Timer(2, webbrowser.open, [ADRES]).start()
        print("  ✓ Server start — laat dit venster open, sluit het om te stoppen.")
    print()
    wakker_houden()
    try:
        code = subprocess.run([sys.executable, "server.py"]).returncode
    except KeyboardInterrupt:
        return 0
    if code == HERSTART:
        # Van voren af aan, met de nieuwe versie van dit script: bijwerken,
        # installeren, albums, app-data en de server.
        print("  ↻ Nieuwe versie op GitHub — GroundHop start opnieuw")
        sys.stdout.flush()
        os.execv(sys.executable, [sys.executable, str(MAP / "opstarten.py")])
    return code


if __name__ == "__main__":
    sys.exit(main())
