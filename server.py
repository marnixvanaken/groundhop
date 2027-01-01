#!/usr/bin/env python3
"""
Match Tracker Server — vervangt 'python3 -m http.server'
- Serveert dashboard.html en statische bestanden
- Proxiet Sofascore API calls (omzeilt CORS)
- Slaat wedstrijdselecties op in data/selected_matches.json
"""

from __future__ import annotations  # PEP 604-annotaties op Python 3.9 (macOS CLT)

import json
import os
import sys
import time
import random
import subprocess
import threading
from pathlib import Path
import opslaan
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, unquote, parse_qs

# Zorg dat werkdirectory altijd de map van dit script is (ook bij scheduled tasks)
os.chdir(Path(__file__).parent)

_sync_status = {"running": False, "last": None, "error": None}

def beeldtype(body):
    """De bestanden in img/ dragen geen extensie; image/png beweren over een
    webp levert bij sommige browsers een gebroken plaatje op."""
    if body[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if body[:4] == b"RIFF" and body[8:12] == b"WEBP":
        return "image/webp"
    if body[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    return "application/octet-stream"


def daily_scheduler():
    """Draai elke dag om 00:00 automatisch een sync."""
    import datetime
    while True:
        now = datetime.datetime.now()
        # Bereken seconden tot volgende middernacht
        midnight = (now + datetime.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        wait_secs = (midnight - now).total_seconds()
        time.sleep(wait_secs)
        print("  [scheduler] Dagelijkse sync gestart (00:00)")
        # Tussen de stappen zijn de sloten even vrij; zelf bijwerken moet de
        # hele ronde afwachten.
        _nacht["bezig"] = True
        try:
            run_sync()
            nachtelijke_marktwaarde()
            haal_buurt()
            vakantie_proef()
        finally:
            _nacht["bezig"] = False

_nacht = {"bezig": False}
threading.Thread(target=daily_scheduler, daemon=True).start()

def tm_selectie():
    """De Transfermarkt-selectie, of None als die niet veilig te bepalen is.

    Bestaat data/tm_selectie.json nog niet, dan komt de verzameling uit de
    oude koppeling (tm_match_map.json), en anders uit het dashboard. Een eerste
    toevoeging zou anders een selectie van één wedstrijd schrijven, en de sync
    exporteert daarna alleen die ene: je verzameling krimpt stilletjes tot één
    duel. Daarom wordt de selectie dan eerst opgebouwd, zoals --seed doet.
    """
    import transfermarkt_selectie as tsel
    return tsel.lees() or tsel.opgebouwd()


def huidige_bron():
    """Welke bron voedt het dashboard op dit moment: 'transfermarkt' of 'sofascore'?

    De export schrijft zijn eigen herkomst mee in `source`. Daarop afgaan in
    plaats van op een aparte instelling betekent dat de omwisseling zichzelf
    aankondigt: zodra dashboard_data.json van Transfermarkt komt, draait de
    server de Transfermarkt-keten. Er is niets om te vergeten om te zetten.
    """
    f = DATA_DIR / "dashboard_data.json"
    if not f.exists():
        return "sofascore"
    try:
        return json.loads(f.read_text("utf-8")).get("source") or "sofascore"
    except Exception:
        return "sofascore"


# Per bron: wat er moet draaien om de wedstrijden op te halen, en wat er moet
# draaien om alleen opnieuw te exporteren. De eerste kan uren duren, de tweede
# seconden — vandaar dat opslaan alleen de tweede start. De laatste stap bouwt
# de data van de app (app/), anders ziet die een nieuwe wedstrijd pas na een
# handmatige bouw.
KETENS = {
    "sofascore": {
        "sync": [["sofascore_tracker.py", "--download"],
                 ["sofascore_tracker.py", "--export"],
                 ["app/build_app_data.py"]],
        "export": [["sofascore_tracker.py", "--export"],
                   ["app/build_app_data.py"]],
    },
    # transfermarkt_profiles.py hoort er wél tussen. players.py leidt af wie
    # speelde en hoe lang; geboortedatum, positie en nationaliteit staan alleen
    # op het spelersprofiel, en het dashboard leest die samengevoegde laag.
    # Zonder deze stap krijgt een nieuwe speler geen profiel en valt hij uit de
    # export — zonder foutmelding, want de laag van de vorige run staat er nog.
    # De stap is incrementeel: alleen wie nog niet in de cache zit wordt
    # opgehaald, dus na een paar nieuwe wedstrijden kost het minuten, geen uren.
    # collecties_vul.py kijkt daarna of een nieuwe club een album oplevert (de
    # derde uit een competitie zonder album). clubkleuren.py zoekt de kleur van
    # een nieuwe club uit zijn logo.
    "transfermarkt": {
        "sync": [["transfermarkt_sync.py"],
                 ["transfermarkt_players.py"],
                 ["transfermarkt_profiles.py"],
                 ["transfermarkt_dashboard.py", "--uitvoer", "data/dashboard_data.json"],
                 ["collecties_vul.py"],
                 ["clubkleuren.py"],
                 ["app/build_app_data.py"]],
        "export": [["transfermarkt_players.py"],
                   ["transfermarkt_profiles.py"],
                   ["transfermarkt_dashboard.py", "--uitvoer", "data/dashboard_data.json"],
                   ["app/build_app_data.py"]],
    },
}


def draai_keten(soort):
    """Draait de stappen van de actieve bron, en stopt bij de eerste die faalt.

    Doorgaan na een mislukte stap zou een export opleveren uit half opgehaalde
    data, en dat is erger dan geen export: het dashboard toont dan stilletjes
    te weinig wedstrijden.
    """
    bron = huidige_bron()
    for stap in KETENS[bron][soort]:
        r = subprocess.run([sys.executable] + stap, timeout=86400, check=False)
        if r.returncode != 0:
            return f"{stap[0]} stopte met code {r.returncode}"
    return None


_sync_slot = threading.Lock()


def run_sync():
    """Draai de keten van de actieve bron op de achtergrond.

    Wie toevoegt terwijl er al een ronde loopt, valt buiten die ronde: de sync
    las de selectie bij zijn start. Zonder vervolg bleef zo'n wedstrijd in de
    selectie staan (groen vinkje) tot de nachtelijke sync. Daarom zet toevoegen
    tijdens een ronde de vlag 'opnieuw', en draait hier dan meteen nog een
    ronde achteraan.
    """
    if not _sync_slot.acquire(blocking=False):
        _sync_status["opnieuw"] = True
        return
    try:
        while True:
            _sync_status.update(running=True, error=None, opnieuw=False, bron=huidige_bron())
            try:
                _sync_status["error"] = draai_keten("sync")
                _sync_status["last"] = time.strftime("%d-%m %H:%M:%S")
            except Exception as e:
                _sync_status["error"] = str(e)
            if not _sync_status.get("opnieuw"):
                break
            print("  ↻ tijdens het ophalen is er iets toegevoegd — nog een ronde")
        # Gelukt en gekoppeld met GitHub: meteen live zetten. Dan hoeft er na
        # het toevoegen niets meer met de hand naar GitHub.
        if not _sync_status["error"]:
            zet_live()
    finally:
        _sync_status["running"] = False
        _sync_slot.release()


def _marktwaarde_ronde(aantal: int):
    """Haal voor `aantal` spelers de marktwaarde op en zet het resultaat live.
    Wie dit aanroept, heeft het sync-slot al."""
    _sync_status.update(running=True, error=None)
    try:
        for stap in (["transfermarkt_profiles.py", "--marktwaarde", str(aantal)],
                     ["transfermarkt_dashboard.py", "--uitvoer", "data/dashboard_data.json"],
                     ["app/build_app_data.py"]):
            r = subprocess.run([sys.executable] + stap, timeout=6 * 3600, check=False)
            if r.returncode != 0:
                _sync_status["error"] = f"{stap[0]} stopte met code {r.returncode}"
                break
        else:
            zet_live()
    except Exception as e:
        _sync_status["error"] = str(e)
    finally:
        _sync_status["running"] = False
    return _sync_status["error"]


def nachtelijke_marktwaarde(aantal: int = 400):
    """Elke nacht de marktwaarde van een deel van de spelers verversen.

    Eén verzoek per speler; alle ~3000 kost uren. 's Nachts 400, vaakst gezien
    eerst, dus na een week zijn ze allemaal binnen en daarna ververst elke
    waarde zich ongeveer eens per vier maanden. Loopt er net een sync, dan
    wacht het tot de volgende nacht.
    """
    if huidige_bron() != "transfermarkt" or not _sync_slot.acquire(blocking=False):
        return
    try:
        _marktwaarde_ronde(aantal)
    finally:
        _sync_slot.release()


# ── In de buurt ──────────────────────────────────────────────────────────────
# buurt.py haalt de speelschema's op van de clubs in een rij competities en
# schrijft data/in_de_buurt.json. Dat duurt een kwartier (een pagina per club),
# dus het draait op de achtergrond: elke nacht, bij het starten als het
# overzicht ouder is dan anderhalve dag, en met de knop op het scherm.
_buurt = {"bezig": False, "fout": None, "klaar": None}
_buurt_slot = threading.Lock()


def haal_buurt() -> bool:
    """Ophalen, de app-data bouwen en live zetten. False als het al loopt."""
    if not _buurt_slot.acquire(blocking=False):
        return False
    _buurt.update(bezig=True, fout=None)
    try:
        r = subprocess.run([sys.executable, "buurt.py"], timeout=6 * 3600, check=False)
        if r.returncode != 0:
            _buurt["fout"] = "Ophalen lukte niet; het vorige overzicht blijft staan."
        # Bouwen en live zetten niet tegelijk met een sync, die doet hetzelfde.
        # Een sync die zich in die paar seconden meldt, wordt afgewezen en zet
        # alleen de vlag 'opnieuw'; die ronde start dan hier alsnog.
        with _sync_slot:
            subprocess.run([sys.executable, "app/build_app_data.py"], timeout=600, check=False)
            if r.returncode == 0:
                zet_live()
        if _sync_status.get("opnieuw"):
            threading.Thread(target=run_sync, daemon=True).start()
        _buurt["klaar"] = time.strftime("%d-%m %H:%M")
    except Exception as e:
        _buurt["fout"] = str(e)
    finally:
        _buurt["bezig"] = False
        _buurt_slot.release()
    return True


def buurt_verouderd(uren: float = 36) -> bool:
    """Is het overzicht er niet, of ouder dan `uren`? Dan stond de server
    vannacht uit, en haalt het starten het alsnog op."""
    import buurt
    opgehaald = buurt.lees_json(buurt.UITVOER, {}).get("opgehaald")
    try:
        import datetime
        return (datetime.datetime.now() - datetime.datetime.fromisoformat(opgehaald)
                ).total_seconds() > uren * 3600
    except (TypeError, ValueError):
        return True


# ── De proef voor Vakantie ──────────────────────────────────────────────────
# Eén keer zes speelplannen ophalen en de uitkomst live zetten (vakantie.py).
# Is hij gedraaid, dan doet dit niets meer.
def vakantie_proef():
    import vakantie
    if vakantie.gedaan() or huidige_bron() != "transfermarkt":
        return
    with _buurt_slot:      # niet tegelijk met In de buurt, en niet tijdens een herstart
        try:
            # Ook een mislukte proef gaat live: dan is te zien dat hij gedraaid
            # heeft en waarop hij vastliep.
            subprocess.run([sys.executable, "vakantie.py", "--proef"], timeout=1800, check=False)
            with _sync_slot:
                zet_live()
            if _sync_status.get("opnieuw"):
                threading.Thread(target=run_sync, daemon=True).start()
        except Exception as e:
            print(f"  ! de proef voor Vakantie lukte niet: {e}")


def marktwaarde_stand() -> dict:
    """Bij hoeveel spelers de marktwaarde (met de hoogste ooit en het verloop) vers binnen is."""
    import transfermarkt_profiles as tp
    if not tp.SPELERS.exists():
        return {"totaal": 0, "te_doen": 0}
    spelers = [s for s in json.loads(tp.SPELERS.read_text("utf-8"))
               if (tp.CACHE / f"{s['id']}.json").exists()]
    return {"totaal": len(spelers), "te_doen": len(tp.mv_te_doen(spelers))}


# De knop 'Nu ophalen' in Meer: alles in één keer in plaats van 400 per nacht.
_mv_alles = {"bezig": False, "fout": None, "klaar": None, "rondes": 0}
_mv_alles_slot = threading.Lock()
MV_PER_RONDE = 300


def start_marktwaarde_alles() -> bool:
    """Start de rondes op de achtergrond, tenzij ze al lopen."""
    with _mv_alles_slot:
        if _mv_alles["bezig"]:
            return False
        _mv_alles.update(bezig=True, fout=None, klaar=None, rondes=0)
    threading.Thread(target=marktwaarde_alles, daemon=True).start()
    return True


def marktwaarde_alles():
    """Haal de marktwaarde van alle spelers op, in rondes van MV_PER_RONDE.

    Na elke ronde gaat het resultaat live, dus wat binnen is staat er al,
    ook als de laptop halverwege dichtgaat. Daarna pakt de knop de rest op:
    wie al binnen is, slaat hij over. Tussen de rondes door krijgt een sync
    (na toevoegen) voorrang.
    """
    try:
        vorige = None
        while True:
            te_doen = marktwaarde_stand()["te_doen"]
            if te_doen == 0:
                _mv_alles["klaar"] = time.strftime("%d-%m %H:%M")
                break
            if te_doen == vorige:
                # Een hele ronde zonder één waarde erbij: Transfermarkt houdt
                # ons tegen. Niet blijven hameren.
                _mv_alles["fout"] = "Transfermarkt gaf niets terug. Probeer het later nog eens."
                break
            vorige = te_doen
            with _sync_slot:
                fout = _marktwaarde_ronde(MV_PER_RONDE)
            _mv_alles["rondes"] += 1
            if fout:
                _mv_alles["fout"] = fout
                break
    except Exception as e:
        _mv_alles["fout"] = str(e)
    finally:
        _mv_alles["bezig"] = False


def nog_op_te_halen() -> int:
    """Hoeveel gespeelde wedstrijden in de selectie nog niet zijn opgehaald.
    Wat nog gespeeld moet worden, telt niet: daar valt niets op te halen."""
    import transfermarkt_selectie as tsel
    if huidige_bron() != "transfermarkt":
        return 0
    selectie = tm_selectie() or []
    cache = {p.stem for p in Path("data/tm_match_cache").glob("*.json")}
    return sum(1 for s in selectie
               if str(s["match_id"]) not in cache and not tsel.nog_te_spelen(s))


def zet_live():
    """Zet dashboard_data.json op GitHub als er een sleutel is; noteer de uitkomst."""
    import publiceer
    if not publiceer.gekoppeld():
        _sync_status["live"] = {"ok": False, "gekoppeld": False}
        return _sync_status["live"]
    try:
        uit = publiceer.publiceer()
        _sync_status["live"] = {"ok": True, "gekoppeld": True, "status": uit["status"],
                                "tijd": time.strftime("%d-%m %H:%M")}
        print(f"  ✓ live gezet: {uit['status']}")
    except publiceer.Fout as e:
        _sync_status["live"] = {"ok": False, "gekoppeld": True, "fout": str(e)}
        print(f"  ✗ live zetten: {e}")
    return _sync_status["live"]

PORT = 4000
DATA_DIR = Path("data")
# Draait hij als add-on op Home Assistant (de Green)? Dat zet run.sh.
ADDON = bool(os.environ.get("GROUNDHOP_ADDON"))
COOKIES_FILE = Path("sofascore_cookies.txt")
BASE_SF = "https://www.sofascore.com/api/v1"

from curl_cffi import requests as cf_requests

_session = cf_requests.Session(impersonate="chrome124")

def load_cookies():
    if COOKIES_FILE.exists():
        return COOKIES_FILE.read_text(encoding="utf-8").strip()
    return None

def sf_get(url):
    cookies_str = load_cookies()
    cookie_dict = {}
    if cookies_str:
        for part in cookies_str.split(";"):
            part = part.strip()
            if "=" in part:
                k, v = part.split("=", 1)
                cookie_dict[k.strip()] = v.strip()
    return _session.get(url, cookies=cookie_dict, timeout=20)


# Alleen deze hosts mogen door de beeldproxy. Zonder die grens is /img/ext een
# open proxy: iedereen die het dashboard kan bereiken zou er willekeurige URL's
# mee kunnen ophalen vanaf deze machine.
BEELDHOSTS = {"api.sofascore.app", "tmssl.akamaized.net"}
BEELDDOMEIN = ".transfermarkt.technology"


def toegestane_afbeelding(url: str) -> str | None:
    """Geeft de URL terug als hij van een toegestane beeldhost komt, anders None."""
    if not url:
        return None
    u = urlparse(url)
    if u.scheme != "https":
        return None
    host = (u.hostname or "").lower()
    return url if (host in BEELDHOSTS or host.endswith(BEELDDOMEIN)) else None

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        path = args[0] if args else ''
        if not any(x in path for x in ['.js', '.css', '.png', '.ico', '.woff']):
            print(f"  {args[1] if len(args)>1 else ''} {path}")

    def end_headers(self):
        # De bestanden in app/ worden bij elke bouw opnieuw geschreven. Laat je
        # de browser ze cachen, dan toont de pagina oude data terwijl de bron al
        # klopt — en dat kost meer zoekwerk dan het verkeer bespaart.
        if self.path.startswith("/app/") or getattr(self, "_vers", False):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_cors()
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def lokaal(self) -> bool:
        """Komt het verzoek van het apparaat waar de server draait?"""
        return self.client_address[0] in ("127.0.0.1", "::1")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors()
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        body = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        path = urlparse(self.path).path

        # Koppelen en live zetten mag alleen vanaf deze computer zelf: de server
        # luistert op het hele netwerk. Alleen de marktwaardes ophalen mag op de
        # Green ook van je telefoon of laptop: daar zit niemand achter de Green.
        if path.startswith("/api/live/") and not self.lokaal() \
                and not (path == "/api/live/marktwaarde" and ADDON):
            self.send_json({"error": "Alleen op het apparaat waar GroundHop draait."}, 403)
            return

        if path == "/api/live/koppel":
            import publiceer
            try:
                self.send_json({"ok": True, "repo": publiceer.koppel(body.get("token", ""))})
            except publiceer.Fout as e:
                self.send_json({"ok": False, "error": str(e)})
            return

        if path == "/api/live/ontkoppel":
            import publiceer
            publiceer.ontkoppel()
            self.send_json({"ok": True})
            return

        if path == "/api/live/nu":
            self.send_json(zet_live())
            return

        if path == "/api/live/marktwaarde":
            if huidige_bron() != "transfermarkt":
                self.send_json({"ok": False, "error": "Alleen met Transfermarkt als bron."})
                return
            start_marktwaarde_alles()
            self.send_json({"ok": True})
            return

        if path == "/api/cookies/save":
            cookies_str = body.get("cookies", "").strip()
            if cookies_str:
                opslaan.schrijf(COOKIES_FILE, cookies_str)
                print(f"  ✓ Cookies opgeslagen in {COOKIES_FILE}")
                self.send_json({"ok": True})
            else:
                self.send_json({"ok": False, "error": "Lege cookies"})

        elif path == "/api/matches/save":
            DATA_DIR.mkdir(exist_ok=True)
            f = DATA_DIR / "selected_matches.json"
            existing = json.loads(f.read_text("utf-8")) if f.exists() else []
            existing_ids = {m["id"] for m in existing if isinstance(m, dict)}
            added = 0
            for match in (body if isinstance(body, list) else []):
                if match.get("id") not in existing_ids:
                    existing.append(match)
                    existing_ids.add(match["id"])
                    added += 1
            opslaan.schrijf(f, json.dumps(existing, ensure_ascii=False, indent=2))
            print(f"  + {added} wedstrijden opgeslagen (totaal: {len(existing)})")
            # Snelle export op de achtergrond (geen volledige download)
            threading.Thread(target=lambda: draai_keten("export"), daemon=True).start()
            self.send_json({"added": added, "total": len(existing)})

        elif path == "/api/tm/toevoegen":
            import transfermarkt_selectie as tsel

            # Zolang het dashboard nog uit Sofascore komt, hoort hier niets te
            # gebeuren. De Transfermarkt-keten schrijft dashboard_data.json, dus
            # doorgaan zou de Sofascore-export overschrijven zonder dat er ooit
            # vergeleken is — precies wat 'vergelijk eerst, vervang daarna'
            # moet voorkomen. Alleen aannemen is ook niets waard: de wedstrijd
            # zou in de selectie blijven staan en nooit opgehaald worden.
            if huidige_bron() != "transfermarkt":
                self.send_json({"added": 0, "already": 0, "total": 0,
                                "fetching": False,
                                "error": "Het dashboard leest nog uit Sofascore. "
                                         "Wissel eerst om met "
                                         "'python3 transfermarkt_vergelijk.py --vervang'."})
                return

            gevraagd = body if isinstance(body, list) else []
            selectie = tm_selectie()
            if selectie is None:
                self.send_json({"added": 0, "already": 0, "total": 0, "fetching": False,
                                "error": "Geen selectie en geen koppeling gevonden "
                                         "(data/tm_selectie.json, data/tm_match_map.json). "
                                         "Toevoegen zou je verzameling vervangen door "
                                         "alleen de nieuwe wedstrijden."})
                return
            toegevoegd, stond_er_al = [], []
            for m in gevraagd:
                try:
                    tm_id = int(m.get("match_id"))
                except (TypeError, ValueError):
                    continue
                selectie, nieuw = tsel.voeg_toe(
                    selectie, tm_id, m.get("label", ""), m.get("date", ""))
                (toegevoegd if nieuw else stond_er_al).append(tm_id)
            tsel.schrijf(selectie)
            print(f"  + {len(toegevoegd)} wedstrijden in {tsel.SELECTIE} "
                  f"(totaal: {len(selectie)})")

            # Ophalen én opnieuw exporteren, want een nieuwe wedstrijd bestaat
            # pas voor het dashboard als zijn rapport binnen is. Dat duurt
            # seconden per wedstrijd, dus het gaat naar de achtergrond en de
            # knop meldt zich via /api/sync-status.
            # Loopt er al een ronde, dan zet run_sync de vlag voor een vervolg.
            if toegevoegd:
                threading.Thread(target=run_sync, daemon=True).start()
            self.send_json({"added": len(toegevoegd),
                            "already": len(stond_er_al),
                            "total": len(selectie),
                            "fetching": bool(toegevoegd)})

        elif path == "/api/tm/verwijderen":
            import transfermarkt_selectie as tsel

            # Om dezelfde reden als bij toevoegen: de Sofascore-export hoort
            # niet door de Transfermarkt-keten overschreven te worden.
            if huidige_bron() != "transfermarkt":
                self.send_json({"removed": 0, "total": 0, "fetching": False,
                                "error": "Het dashboard leest nog uit Sofascore. "
                                         "Verwijderen kan pas na de omwisseling."})
                return
            selectie = tm_selectie()
            if selectie is None:
                self.send_json({"removed": 0, "total": 0, "fetching": False,
                                "error": "Geen selectie gevonden (data/tm_selectie.json)."})
                return
            weg = []
            for m in (body if isinstance(body, list) else []):
                try:
                    tm_id = int(m.get("match_id"))
                except (TypeError, ValueError, AttributeError):
                    continue
                selectie, gelukt = tsel.verwijder(selectie, tm_id)
                if gelukt:
                    weg.append(tm_id)
            # Een lege selectie leest als 'er is er geen', en dan bouwt de keten
            # hem opnieuw op uit de koppeling: alles zou terugkomen.
            if weg and not selectie:
                self.send_json({"removed": 0, "total": 0, "fetching": False,
                                "error": "Dan blijft er geen duel over. "
                                         "Voeg eerst een ander toe."})
                return
            if weg:
                tsel.schrijf(selectie)
                print(f"  − {len(weg)} wedstrijden uit {tsel.SELECTIE} "
                      f"(totaal: {len(selectie)})")
                # De sync en niet alleen de export: transfermarkt_sync.py schrijft
                # de wedstrijdlijst opnieuw uit de selectie, en pas dan valt het
                # duel uit spelers, stadions en tellers. Daarna gaat het live.
                threading.Thread(target=run_sync, daemon=True).start()
            self.send_json({"removed": len(weg), "total": len(selectie),
                            "fetching": bool(weg)})

        elif path == "/api/buurt/ververs":
            if not _buurt["bezig"]:
                threading.Thread(target=haal_buurt, daemon=True).start()
            self.send_json({"ok": True, "bezig": True})

        elif path == "/api/sync":
            if not _sync_status["running"]:
                threading.Thread(target=run_sync, daemon=True).start()
            self.send_json({"started": True, "already_running": _sync_status["running"]})

        elif path == "/api/sync-status":
            self.send_json(_sync_status)

        else:
            self.send_json({"error": "Not found"}, 404)

    def tm_route(self, rest):
        """/tm/zoek/<naam>, /tm/club/<id>/<seizoen>, /tm/seizoenen"""
        import transfermarkt_map as tmap

        delen = [d for d in rest.split("/") if d]
        if not delen:
            self.send_json({"error": "onbekende route"}, 404)
            return

        if delen[0] == "zoek" and len(delen) > 1:
            naam = unquote("/".join(delen[1:])).strip()
            if len(naam) < 2:
                self.send_json({"clubs": []})
                return
            clubs, zoekfout = tmap.zoek_club_met_status(naam)
            # Onbereikbaar is iets anders dan niets gevonden, en het paneel moet
            # dat verschil kunnen tonen.
            self.send_json({"clubs": clubs[:12], "error": zoekfout})

        elif delen[0] == "club" and len(delen) >= 3:
            club_id, saison = int(delen[1]), int(delen[2])
            wedstrijden, bron = tmap.speelschema_gecachet(club_id, saison)
            mislukt = "mislukt" in bron
            # De rij-tekst bevat de uitslag en de competitie in één string; het
            # dashboard toont hem zoals hij is. Hem hier uit elkaar peuteren zou
            # betekenen dat de parser op twee plaatsen moet kloppen.
            self.send_json({"matches": wedstrijden, "bron": bron,
                            "club_id": club_id, "saison": saison,
                            "error": "Transfermarkt onbereikbaar" if mislukt else None})

        elif delen[0] == "seizoenen":
            nu = tmap.huidig_seizoen()
            self.send_json({"huidig": nu,
                            "seizoenen": list(range(nu, nu - 25, -1))})

        else:
            self.send_json({"error": "onbekende route"}, 404)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # ─── Image proxy (speler, club, toernooi — werkt ook op mobiel) ────
        if path.startswith("/img/"):
            parts = path.split("/")  # ['', 'img', 'player'|'team'|'tournament'|'ext', ...]
            # Toernooien zitten bij Sofascore onder een ander pad dan de rest.
            SF_PAD = {"player": "player", "team": "team", "tournament": "unique-tournament"}
            img_url = None
            if len(parts) >= 4 and parts[2] in SF_PAD:
                # Ligt het bestand al in img/, dan serveren we dat: sneller, en
                # het scheelt een verzoek naar buiten bij elke paginaweergave.
                lokaal = Path("img") / parts[2] / parts[3]
                if lokaal.is_file():
                    body = lokaal.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", beeldtype(body))
                    self.send_header("Content-Length", len(body))
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self.send_cors()
                    self.end_headers()
                    self.wfile.write(body)
                    return
                img_url = f"https://api.sofascore.app/api/v1/{SF_PAD[parts[2]]}/{parts[3]}/image"
            elif parts[2:3] == ["ext"]:
                # Transfermarkt zet de foto-URL in de pagina zelf; die komt hier
                # binnen zodat het plaatje net als de rest via deze server gaat
                # en niet rechtstreeks uit de browser — dat laatste werkte op
                # mobiel niet, en daarvoor staat deze proxy er.
                img_url = toegestane_afbeelding(parse_qs(parsed.query).get("u", [""])[0])
            if img_url:
                try:
                    # Sofascore wil de cookies; een plaatje van Transfermarkt
                    # heeft daar niets mee te maken en krijgt ze dus ook niet.
                    resp = (sf_get(img_url) if "sofascore" in img_url
                            else _session.get(img_url, timeout=20))
                    ct = resp.headers.get("Content-Type", "image/png")
                    body = resp.content
                    self.send_response(200)
                    self.send_header("Content-Type", ct)
                    self.send_header("Content-Length", len(body))
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self.send_cors()
                    self.end_headers()
                    self.wfile.write(body)
                except Exception:
                    self.send_response(404)
                    self.end_headers()
            else:
                self.send_response(400)
                self.end_headers()

        # ─── Transfermarkt ─────────────────────────────────────────────────
        # Geen doorgeefluik zoals /sofascore/, maar drie afgebakende vragen.
        # Transfermarkt levert HTML, geen JSON: er valt niets door te sturen,
        # het moet hier geparst worden. Dat de route daarmee smal is, is winst —
        # er is geen pad waarlangs het dashboard een willekeurige URL kan laten
        # ophalen.
        elif path.startswith("/tm/"):
            try:
                self.tm_route(path[len("/tm/"):])
            except Exception as e:
                self.send_json({"error": f"{type(e).__name__}: {e}"}, 200)

        # ─── Sofascore proxy ───────────────────────────────────────────────
        elif path.startswith("/sofascore/"):
            sf_path = path[len("/sofascore"):]
            url = BASE_SF + sf_path
            try:
                time.sleep(random.uniform(0.3, 0.8))
                resp = sf_get(url)
                if resp.status_code == 403:
                    self.send_json({"error": "Sofascore 403 — probeer later opnieuw.", "code": 403}, 200)
                    return
                self.send_json(resp.json())
            except Exception as e:
                self.send_json({"error": str(e)}, 200)

        elif path == "/api/cookies":
            # POST endpoint: sla cookies op
            pass

        elif path == "/api/bron":
            self.send_json({"bron": huidige_bron()})

        elif path == "/api/live":
            # Nooit de sleutel zelf: alleen of hij er is.
            import publiceer
            self.send_json({"gekoppeld": publiceer.gekoppeld(), "repo": publiceer.repo(),
                            "laatst": _sync_status.get("live"),
                            "lokaal": self.lokaal(),
                            # Op de Green staat de sleutel in Home Assistant.
                            "addon": ADDON})

        elif path == "/api/marktwaarde":
            try:
                stand = marktwaarde_stand()
            except Exception as e:
                stand = {"totaal": 0, "te_doen": 0, "error": str(e)}
            self.send_json({**stand, **_mv_alles, "per_ronde": MV_PER_RONDE,
                            "bron": huidige_bron(),
                            "lokaal": self.lokaal(), "addon": ADDON})

        elif path == "/api/buurt":
            # Voor het scherm In de buurt: loopt het ophalen, en hoe ver is het.
            import buurt
            data = buurt.lees_json(buurt.UITVOER, {})
            self.send_json({**_buurt,
                            "voortgang": buurt.lees_json(buurt.VOORTGANG, None) if _buurt["bezig"] else None,
                            "opgehaald": data.get("opgehaald"),
                            "aantal": len(data.get("wedstrijden", []))})

        elif path == "/api/tm/selectie":
            # De selectie is het eerlijke antwoord op "heb ik deze al?": hij is
            # waar zodra je hem toevoegt, niet pas als het rapport binnen is.
            import transfermarkt_selectie as tsel
            self.send_json({"ids": tsel.ids(tm_selectie() or [])})

        elif path == "/api/cookie-status":
            has = COOKIES_FILE.exists()
            self.send_json({"has_cookies": has, "file": str(COOKIES_FILE)})

        # ─── Lokale data API ───────────────────────────────────────────────
        elif path == "/api/matches":
            f = DATA_DIR / "selected_matches.json"
            self.send_json(json.loads(f.read_text("utf-8")) if f.exists() else [])

        elif path == "/api/dashboard":
            f = DATA_DIR / "dashboard_data.json"
            self.send_json(json.loads(f.read_text("utf-8")) if f.exists() else None)

        elif path == "/api/sync-status":
            self.send_json(_sync_status)

        elif path == "/api/progress":
            f = DATA_DIR / "sync_progress.json"
            self.send_json(json.loads(f.read_text("utf-8")) if f.exists() else None)

        # ─── Statische bestanden ───────────────────────────────────────────
        else:
            # Het nieuwe ontwerp staat in app/ en hoort op het hoofdadres, net als
            # op Vercel (zie vercel.json). Het oude dashboard blijft op
            # /dashboard.html.
            if path == "/" or path == "":
                path = "/index.html"
            file_path = Path("." + unquote(path))
            if not file_path.is_file() and (Path("app") / unquote(path).lstrip("/")).is_file():
                file_path = Path("app") / unquote(path).lstrip("/")
                self._vers = True
            if file_path.exists() and file_path.is_file():
                ext = file_path.suffix.lower()
                ct = {".html":"text/html;charset=utf-8", ".js":"text/javascript",
                      ".css":"text/css", ".json":"application/json",
                      ".png":"image/png", ".ico":"image/x-icon",
                      ".svg":"image/svg+xml", ".webp":"image/webp",
                      ".jpg":"image/jpeg", ".webmanifest":"application/manifest+json"}.get(ext, "application/octet-stream")
                body = file_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ct)
                self.send_header("Content-Length", len(body))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()


# ── Zelf bijwerken (alleen op de Green) ─────────────────────────────────────
# Op de laptop haalt GroundHop.bat bij elke start de nieuwste versie op. De
# Green start bijna nooit opnieuw, dus kijkt de server daar zelf elk uur of er
# nieuwe code op GitHub staat (nieuwe data telt niet). Zo ja, en loopt er
# niets, dan stopt hij met code HERSTART en begint opstarten.py van voren af
# aan: bijwerken, app-data bouwen, server starten.
_verzoeken = {"bezig": 0}
_verzoeken_slot = threading.Lock()
_herstart = threading.Event()
BIJWERKEN_EERSTE = float(os.environ.get("GROUNDHOP_BIJWERKEN_EERSTE", 15 * 60))
BIJWERKEN_ELK = float(os.environ.get("GROUNDHOP_BIJWERKEN_ELK", 60 * 60))


def rond_middernacht(nu=None) -> bool:
    """Vlak voor 00:00 niet: de nachtronde zou net tussen kijken en stoppen in
    kunnen vallen, en dan sloeg hij een nacht over."""
    import datetime
    nu = nu or datetime.datetime.now()
    minuut = nu.hour * 60 + nu.minute
    return minuut >= 23 * 60 + 50 or minuut < 10


def klaar_om_te_stoppen() -> bool:
    """Loopt er niets: geen nachtronde, geen ophalen na het toevoegen, geen In
    de buurt, geen marktwaardes en geen verzoek? Dan blijven de sloten vast,
    zodat er na het kijken niets meer begint. Wat er daarna nog wordt
    toegevoegd, staat in de selectie en haalt de nieuwe server op."""
    vast = []
    for slot in (_sync_slot, _buurt_slot):
        if not slot.acquire(blocking=False):
            break
        vast.append(slot)
    else:
        if not (_nacht["bezig"] or _sync_status["running"] or _buurt["bezig"]
                or _mv_alles["bezig"] or _verzoeken["bezig"] or rond_middernacht()):
            _herstart.set()
            return True
    for slot in vast:
        slot.release()
    return False


def zelf_bijwerken(server):
    import opstarten
    time.sleep(BIJWERKEN_EERSTE)
    gemeld = None
    while True:
        wacht = BIJWERKEN_ELK
        try:
            doel = opstarten.nieuwe_code()
            head = opstarten.git("rev-parse", "HEAD").stdout.strip()
            # Elke keer dat GroundHop data live zet, staat er een andere commit
            # op GitHub; meld daarom per soort, niet per commit.
            if not doel:
                gemeld = None
            elif not opstarten.mag_herstarten(head):
                if gemeld != "mislukt":
                    print("  ! Er staat een nieuwe versie op GitHub, maar bijwerken lukte"
                          " daarnet niet. Morgen probeer ik het weer; een herstart van"
                          " GroundHop kan ook.")
                    gemeld = "mislukt"
            else:
                if klaar_om_te_stoppen():
                    print("\n  ↻ Nieuwe versie op GitHub — de server stopt en start opnieuw")
                    # Eerst noteren: na shutdown() is het proces zo weg.
                    opstarten.noteer_herstart(head, doel)
                    server.shutdown()
                    return
                if gemeld != "bezig":
                    print("  … Nieuwe versie op GitHub; GroundHop start opnieuw zodra"
                          " hij klaar is met wat hij nu doet")
                    gemeld = "bezig"
                wacht = min(5 * 60, BIJWERKEN_ELK)
        except Exception as e:
            print(f"  ! Kijken naar een nieuwe versie lukte niet: {e}")
        time.sleep(wacht)


class Server(ThreadingHTTPServer):
    def process_request_thread(self, request, client_address):
        """Telt de lopende verzoeken: zelf bijwerken wacht tot ze klaar zijn."""
        with _verzoeken_slot:
            _verzoeken["bezig"] += 1
        try:
            super().process_request_thread(request, client_address)
        finally:
            with _verzoeken_slot:
                _verzoeken["bezig"] -= 1

    def handle_error(self, request, client_address):
        """Een browser die de verbinding verbreekt voordat het antwoord er is
        (je wisselt van scherm terwijl live zetten nog loopt) is geen fout van
        de server. Op Windows gaf dat een hele traceback per verzoek."""
        if isinstance(sys.exc_info()[1], ConnectionError):
            return
        super().handle_error(request, client_address)


if __name__ == "__main__":
    DATA_DIR.mkdir(exist_ok=True)
    server = Server(("", PORT), Handler)
    print(f"\n  ⚽ GroundHop-server")
    print(f"  ─────────────────────────────────")
    # Op de Green zei opstarten.py al waar je de app opent, en daar is geen
    # venster om Ctrl+C in te drukken.
    if not os.environ.get("GROUNDHOP_ADDON"):
        print(f"  Open: http://localhost:{PORT}")
        print(f"  Ctrl+C om te stoppen")
    print()
    # Staat er nog iets in de selectie dat nooit is opgehaald (toegevoegd vlak
    # voor afsluiten, of tijdens een lopende ronde), dan nu alsnog.
    try:
        wachtend = nog_op_te_halen()
    except Exception:
        wachtend = 0
    if wachtend:
        print(f"  … {wachtend} wedstrijd(en) in je selectie nog niet opgehaald — nu ophalen\n")
        threading.Thread(target=run_sync, daemon=True).start()
    # Stond de server vannacht uit, dan het overzicht van In de buurt alsnog;
    # een minuut later, zodat het starten zelf er niet op wacht.
    try:
        if buurt_verouderd():
            print("  … wedstrijden in de buurt worden over een minuut opgehaald\n")
            klok = threading.Timer(60, haal_buurt)
            klok.daemon = True
            klok.start()
    except Exception:
        pass
    klok = threading.Timer(90, vakantie_proef)
    klok.daemon = True
    klok.start()
    if os.environ.get("GROUNDHOP_ADDON"):
        threading.Thread(target=zelf_bijwerken, args=(server,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server gestopt.")
    if _herstart.is_set():
        server.server_close()
        import opstarten
        sys.exit(opstarten.HERSTART)
