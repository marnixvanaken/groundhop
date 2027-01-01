#!/usr/bin/env python3
"""
Bouwt de data voor de hele demo uit data/dashboard_data.json.

Twee bestanden:
- app/app-data.js     alle wedstrijden, stadions, clubs en competities
- app/speler-data.js  alle spelers met per wedstrijd hun minuten en goals

Elk scherm leest hieruit en rekent zelf uit wat het nodig heeft: de tellers op
een wedstrijd, de ranglijst van een stadion, de duels van een speler. Daarmee
is elke wedstrijd, elk stadion en elke speler aan te klikken, in plaats van één
vooraf gekozen voorbeeld per scherm.

Spelers staan apart omdat ze het grootste deel zijn en alleen de schermen met
een opstelling of een speler ze nodig hebben.

Werkt op beide bronnen. Sofascore levert ratings, Transfermarkt niet; de
schermen tonen een kolom alleen als er iets in staat.

Gebruik:  python3 app/build_app_data.py
"""

import collections
from collections import defaultdict
from datetime import date, timedelta
import json
import re
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO = Path(__file__).resolve().parent
SOURCE = ROOT / "data" / "dashboard_data.json"

LOGO_URL = {}
# Het clublogo op Transfermarkt, voor een club die je nog nooit zag.
TM_WAPEN = "https://img.a.transfermarkt.technology/wappen/normquad/{}.png"


def extensie(pad):
    """De bestanden in img/ hebben geen extensie; zonder extensie serveert een
    webserver ze als octet-stream en toont de browser niets."""
    kop = pad.read_bytes()[:12]
    if kop[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if kop[:4] == b"RIFF" and kop[8:12] == b"WEBP":
        return ".webp"
    if kop[:3] == b"\xff\xd8\xff":
        return ".jpg"
    return None


def kopieer(soort, ident, bronmap):
    if ident is None:
        return None
    bron = ROOT / "img" / bronmap / str(ident)
    if not bron.exists():
        return None
    ext = extensie(bron)
    if ext is None:
        return None
    doel = DEMO / soort
    doel.mkdir(exist_ok=True)
    shutil.copyfile(bron, doel / f"{ident}{ext}")
    return f"{soort}/{ident}{ext}"


BRON = {"naam": "sofascore"}


def crest(team_id):
    """Het clublogo.

    De bestanden in img/ zijn op Sofascore-id opgeslagen. Een Transfermarkt-id
    is een ander nummer, en kan toevallig het id van een andere Sofascore-club
    zijn: dan zou PSV het logo van een wildvreemde club krijgen. Die map geldt
    dus alleen voor een Sofascore-export.

    Sofascore zonder lokaal bestand: /img/team/<id>. Dat pad bedient server.py
    lokaal en api/img op Vercel. Transfermarkt: de URL uit de export zelf; hun
    beeldserver laat een <img> gewoon toe.
    """
    if BRON["naam"] == "sofascore":
        return kopieer("crests", team_id, "team") or f"/img/team/{team_id}"
    return LOGO_URL.get(team_id)


# Competitienamen die anders horen dan Transfermarkt ze levert. Op code, zodat
# het ook geldt voor duels die al in de cache van de sync staan: de oude sync
# knipte een naam uit de paginatitel af op het koppelteken ("Play-Offs" werd
# "Offs", "EK-kwalificatie U21" werd "kwalificatie U21"). De rest is hoe je ze
# zou noemen: Transfermarkt zegt "Premier League Opening Round" voor Malta, en
# de Tweede Divisie heette dat seizoen naar een sponsor (Jack's League).
NAAM_OP_CODE = {
    "PON2": "Play-offs promotie/degradatie",
    "U21Q": "EK-kwalificatie onder 21",
    "EURO": "EK",
    "MT1N": "Maltese Premier League",
    "NTD": "Tweede Divisie",
}


# Logo's met donkere inkt (donkerblauw, zwart) die op een donkere kaart
# wegvallen. In de donkere stand keert de app die om: donker wordt licht, een
# kleur blijft (het oranje van de Europa League, het groen van de Conference
# League). Met het oog gekozen, op de donkere kaartkleur: een meting van de
# helderheid zette de Youth League bij de lichte en Malta bij de donkere.
# Een competitie die hier niet staat, houdt in beide standen haar eigen logo.
DONKER_LOGO = {"CL", "CLQ", "EL", "ELQ", "UCOL", "19YL", "UNFI", "U21Q",
               "NL1", "NTD", "NLSC", "FS"}


def clubkleuren(clubs, gepland_):
    """{club-id: [kleur, tekstkleur]} uit data/clubkleuren.json (clubkleuren.py),
    voor de clubs in je duels en in wat je gepland hebt. Op Transfermarkt-nummer,
    dus bij een export van Sofascore blijft dit leeg."""
    if BRON["naam"] == "sofascore":
        return {}
    try:
        kleuren = json.loads((ROOT / "data" / "clubkleuren.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    ids = [*clubs, *(g[kant]["id"] for g in gepland_ for kant in ("h", "a"))]
    return {str(i): kleuren[str(i)] for i in ids if str(i) in kleuren}


def comp_logo(comp_id):
    """Het competitielogo.

    Sofascore: het bestand in img/tournament/, op Sofascore-id. Transfermarkt:
    hun beeldserver op de competitiecode die elk duel al draagt (NL1, CL, NLP,
    19YL, …). De vierkante maat van 150 pixels, zodat het logo als icoon in een
    lijst en groot boven het competitiescherm allebei scherp is. Onbekende code:
    een 404, en dan ruimt het scherm het plaatje op (compLogo in groundhop.js).
    """
    if BRON["naam"] == "sofascore":
        return kopieer("tournaments", comp_id, "tournament")
    code = str(comp_id or "")
    if re.fullmatch(r"[A-Za-z0-9]+", code):
        return f"https://img.a.transfermarkt.technology/logo/homepageWappen150x150/{code.lower()}.png"
    return None


def foto(speler):
    """Het portret; zelfde redenering als bij crest().

    De export van Transfermarkt wijst naar de kleinste maat (/portrait/small/),
    die op het spelersscherm (88 pixels, dubbel zo scherp op een telefoon)
    korrelig wordt. /portrait/big/ staat op hetzelfde adres. Het standaard-
    silhouet van Transfermarkt ('default') telt als geen foto: initialen
    zeggen meer dan een grijze schim.
    """
    if BRON["naam"] == "sofascore":
        return kopieer("players", speler["id"], "player") or f"/img/player/{speler['id']}"
    url = speler.get("photo_url") or ""
    if not url or "default" in url.rsplit("/", 1)[-1]:
        return None
    return url.replace("/portrait/small/", "/portrait/big/")


def seizoen(datum):
    """Een seizoen begint in juli; 2023 betekent 2023/24."""
    jaar, maand = int(datum[:4]), int(datum[5:7])
    return jaar if maand >= 7 else jaar - 1


def toonnaam(naam, coord=None):
    """Transfermarkt schrijft sommige stadions in kapitalen. Tussen gewone namen
    leest dat als schreeuwen, dus alleen dat geval wordt omgezet."""
    if coord and coord.get("display"):
        return coord["display"]
    letters = [c for c in naam if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        return naam.title()
    return naam


# Transfermarkt laat bij een paar landen de landcode leeg terwijl de naam er
# wel staat. Sint Maarten ontbreekt hier bewust: zijn ISO-code 'sx' is bij
# Transfermarkt al Schotland.
LANDCODE_OP_NAAM = {"Gibraltar": "gi"}


def landcode(speler):
    code = speler.get("nationality_alpha2") or LANDCODE_OP_NAAM.get(speler.get("nationality") or "")
    return code.lower() if code else None


def plat(tekst):
    """Alleen letters en cijfers, zonder accenten: 'Stadion "Galgenwaard"' en
    'Stadion Galgenwaard' zijn dan hetzelfde."""
    import unicodedata
    t = unicodedata.normalize("NFKD", str(tekst or "")).encode("ascii", "ignore").decode()
    return "".join(c for c in t.lower() if c.isalnum())


def stadion_zoeker(venues, coords):
    """Zoekt een stadion uit je verzameling op naam: geeft het stadion of None.

    Stadionnamen verschillen per bron en per sponsor, dus elke naam die een
    bezocht stadion draagt (ook de aliassen in venue_coords.json) doet mee, en
    een naam van minstens zes tekens mag in de andere voorkomen ('Stayen' in
    'Daio Wasabi Stayen Stadium').
    """
    bezocht = {}
    for v in venues:
        c = coords.get(v["key"]) or {}
        for naam in {v["key"], *v["namen"], c.get("display"), *c.get("aliases", [])}:
            if naam:
                bezocht[plat(naam)] = v

    def stadion_van(naam):
        k = plat(naam)
        if not k:
            return None
        if k in bezocht:
            return bezocht[k]
        if len(k) >= 6:
            for b, v in bezocht.items():
                if k in b or (len(b) >= 6 and b in k):
                    return v
        return None
    return stadion_van


LANDNAAM = {"nl": "Nederland", "be": "België", "de": "Duitsland", "fr": "Frankrijk",
            "es": "Spanje", "gb": "Engeland", "it": "Italië", "pt": "Portugal"}


def plekken_uit_de_buurt(pad):
    """{platte stadionnaam: plek} uit data/buurt_stadions.json.

    Daar staat een plek voor elk stadion van de competities in In de buurt
    (meestal van Wikidata). Zo krijgt een nieuw bezocht stadion meteen een
    plek op de kaart, ook zonder regel in venue_coords.json.
    """
    if not pad.exists():
        return {}
    uit = {}
    for c in json.loads(pad.read_text(encoding="utf-8")).get("clubs", {}).values():
        if c.get("stadion") and c.get("lat") is not None:
            uit.setdefault(plat(c["stadion"]), {
                "lat": c["lat"], "lon": c["lon"], "country": LANDNAAM.get(c.get("land"), ""),
                "status": "zeker" if c.get("bron") in ("wikidata", "handmatig", "venue_coords")
                else "controleren"})
    return uit


def albums(d, clubs, coords, venues):
    """De verzamelalbums uit data/collecties.json, met wat je al zag.

    Een club telt als je hem zag spelen, in welke competitie ook; gekoppeld op
    Transfermarkt-id, anders op naam. Een stadion telt als je er een wedstrijd
    zag (stadion_zoeker).
    """
    pad = ROOT / "data" / "collecties.json"
    if not pad.exists():
        return []
    ref = json.loads(pad.read_text(encoding="utf-8"))
    # Transfermarkt-nummers die je laptop heeft opgezocht voor clubs die je nog
    # nooit zag (collecties_vul.py); daarmee krijgen ook die een logo.
    ids_pad = ROOT / "data" / "collecties_ids.json"
    opgezocht = json.loads(ids_pad.read_text(encoding="utf-8")) if ids_pad.exists() else {}

    def wapen(tm_id):
        return f"https://img.a.transfermarkt.technology/wappen/normquad/{tm_id}.png" if tm_id else None

    def club_uit(c):
        """De club zoals het album hem toont: uit je data als je hem zag,
        anders met het logo van Transfermarkt (grijs in het album)."""
        tm = c.get("tm") or opgezocht.get(c["naam"])
        gezien = clubs.get(tm) or club_op_naam.get(plat(c["naam"]))
        if gezien:
            return {"naam": gezien["name"], "gezien": True, "n": gezien["count"],
                    "crest": gezien["crest"], "club": gezien["id"]}
        return {"naam": c["naam"], "gezien": False, "n": 0, "crest": wapen(tm), "club": None}

    club_op_naam = {plat(c["name"]): c for c in clubs.values()}
    stadion_van = stadion_zoeker(venues, coords)

    # De lijst van het lopende seizoen, als je laptop die heeft opgehaald
    # (collecties_vul.py); anders de terugvallijst uit collecties.json. Daarna
    # de competities die er vanzelf bij kwamen omdat je er drie clubs van zag.
    sz_pad = ROOT / "data" / "collecties_seizoen.json"
    seizoen = json.loads(sz_pad.read_text(encoding="utf-8")) if sz_pad.exists() else {}
    opgehaald = seizoen.get("competities") or {}
    eigen = {c["id"] for c in ref["competities"]}
    competities = ref["competities"] + [{"id": k, **v} for k, v in opgehaald.items()
                                        if isinstance(v, dict) and v.get("auto") and k not in eigen]

    uit = []
    for comp in competities:
        e = opgehaald.get(comp["id"])
        if isinstance(e, list):
            # De oude vorm: één seizoen voor alle lijsten, per competitie de clubs.
            j = seizoen["seizoen"]
            lijst, label = e, f"{j}/{(j + 1) % 100:02d}"
        elif e and e.get("clubs"):
            lijst, label = e["clubs"], e["seizoen"]
        else:
            lijst, label = comp["clubs"], comp["seizoen"]
        groep = f"{comp['naam']} {label}"
        items = [club_uit(c) for c in lijst]
        uit.append({"id": f"{comp['id']}-clubs", "soort": "clubs", "groep": groep,
                    "land": comp.get("land"), "titel": "Clubs", "items": items})

        stadions = {}
        for c in lijst:
            if not c.get("stadion"):
                continue
            s_ = stadions.setdefault(c["stadion"], {"naam": c["stadion"], "clubs": []})
            k = club_uit(c)
            s_["clubs"].append({"naam": k["naam"], "crest": k["crest"]})
        items = []
        for s_ in stadions.values():
            v = stadion_van(s_["naam"])
            items.append({"naam": s_["naam"], "sub": " / ".join(k["naam"] for k in s_["clubs"]),
                          "clubs": s_["clubs"],
                          "gezien": bool(v), "n": v["visits"] if v else 0,
                          "key": v["key"] if v else None})
        uit.append({"id": f"{comp['id']}-stadions", "soort": "stadions", "groep": groep,
                    "land": comp.get("land"), "titel": "Stadions", "items": items})

    landen = defaultdict(int)
    for p in d["players"]:
        if landcode(p):
            landen[landcode(p)] += 1
    for w in ref["werelddelen"]:
        uit.append({"id": f"landen-{w['id']}", "soort": "landen", "groep": "Spelers uit elk land",
                    "titel": w["naam"],
                    "items": [{"code": c, "gezien": landen[c] > 0, "n": landen[c]} for c in w["codes"]]})

    for a in uit:
        a["gezien"] = sum(1 for i in a["items"] if i["gezien"])
        a["totaal"] = len(a["items"])
    return uit


def buurt(d, venues, stadion_sleutel, stadion_van):
    """De wedstrijden in de buurt (data/in_de_buurt.json, van buurt.py op je
    laptop), met per stadion of je er al was. None als je laptop ze nog niet
    ophaalde.

    Al geweest: op naam (stadion_zoeker, met aliassen en sponsornamen), en
    anders op nummer. Transfermarkt geeft een stadion het nummer van de club
    die er thuis speelt; een duel in de buurt draagt dat van de thuisclub. Zo
    herkent hij De Koel ook als het stadion inmiddels anders heet.
    """
    pad = ROOT / "data" / "in_de_buurt.json"
    if not pad.exists():
        return None
    b = json.loads(pad.read_text(encoding="utf-8"))
    op_nummer = {}
    for m in d["matches"]:
        v = m.get("venue") or {}
        if v.get("id") is not None and v.get("name"):
            op_nummer.setdefault(str(v["id"]), stadion_sleutel(v["name"]))
    bezoeken = {v["key"]: v["visits"] for v in venues}
    for cid, st in b.get("stadions", {}).items():
        gevonden = stadion_van(st["naam"])
        key = gevonden["key"] if gevonden else op_nummer.get(cid)
        if key in bezoeken:
            st["key"], st["n"] = key, bezoeken[key]
    # De codes zijn van Transfermarkt, ook als je eigen data van Sofascore komt.
    for code, c in b.get("competities", {}).items():
        if re.fullmatch(r"[A-Za-z0-9]+", code):
            c["logo"] = f"https://img.a.transfermarkt.technology/logo/homepageWappen150x150/{code.lower()}.png"
        if code in DONKER_LOGO:
            c["donker"] = True
    return b


def gepland(d, clubs, venues, buurt_data, stadion_sleutel):
    """De duels in je selectie die nog gespeeld moeten worden, voor Home en Duels.

    De selectie kent alleen het nummer, de datum en een naam ('PSV - Ajax').
    In de buurt kent van de meeste ook het tijdstip, de clubs, de competitie en
    het stadion; anders komt het stadion uit je eigen duels (waar de thuisclub
    het vaakst speelde). Wat al gespeeld en opgehaald is, staat bij de
    wedstrijden en niet hier. De app laat een duel van gisteren zelf weg; hier
    blijven er een paar dagen bij, omdat de site niet elke dag opnieuw gebouwd
    wordt.
    """
    pad = ROOT / "data" / "tm_selectie.json"
    try:
        selectie = json.loads(pad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    b = buurt_data or {}
    gespeeld = {str(m["id"]) for m in d["matches"]}
    vanaf = (date.today() - timedelta(days=3)).isoformat()
    in_buurt = {str(w["id"]): w for w in b.get("wedstrijden", [])}
    op_naam = {plat(c["name"]): c for c in clubs.values()}
    venue = {v["key"]: v for v in venues}
    thuis = defaultdict(collections.Counter)
    for m in d["matches"]:
        naam = (m.get("venue") or {}).get("name")
        if naam:
            thuis[m["home_team"]["id"]][stadion_sleutel(naam)] += 1

    def kant(cid, naam):
        if cid is None:
            cid = (op_naam.get(plat(naam)) or {}).get("id")
        eigen = clubs.get(cid) or {}
        return {"id": cid,
                "naam": eigen.get("name") or b.get("clubs", {}).get(str(cid)) or naam or "?",
                "crest": eigen.get("crest") or (TM_WAPEN.format(cid) if cid else None)}

    uit = []
    for s in selectie if isinstance(selectie, list) else []:
        if not isinstance(s, dict) or not s.get("match_id") or not s.get("date"):
            continue
        if s["date"] < vanaf or str(s["match_id"]) in gespeeld:
            continue
        w = in_buurt.get(str(s["match_id"])) or {}
        thuisnaam, _, uitnaam = (s.get("label") or "").partition(" - ")
        h, a = kant(w.get("h"), thuisnaam.strip()), kant(w.get("a"), uitnaam.strip())
        g = {"id": s["match_id"], "date": s["date"], "t": w.get("t"), "h": h, "a": a}
        c = (b.get("competities") or {}).get(w.get("c")) if w.get("c") else None
        if c:
            g.update(comp=c["naam"], logo=c.get("logo"), donker=c.get("donker"))
        # Het stadion, en hoe vaak je er was (0: een nieuwe ground).
        st = (b.get("stadions") or {}).get(str(w["h"])) if w else None
        key = (st or {}).get("key") or (thuis[h["id"]].most_common(1)[0][0]
                                         if not st and thuis.get(h["id"]) else None)
        if key in venue:
            g.update(st=venue[key]["name"], key=key, n=venue[key]["visits"])
        elif st:
            g.update(st=st["naam"], n=0)
        uit.append(g)
    uit.sort(key=lambda g: (g["date"], g["t"] or ""))
    return uit


def main():
    d = json.loads(SOURCE.read_text(encoding="utf-8"))
    BRON["naam"] = d.get("source", "sofascore")
    LOGO_URL.update({c["id"]: c["logo_url"] for c in d.get("teams_visited", []) if c.get("logo_url")})

    coords = {}
    for v in json.loads((ROOT / "data" / "venue_coords.json").read_text(encoding="utf-8"))["venues"]:
        for naam in [v["name"], *v.get("aliases", [])]:
            coords[naam] = v

    def stadion_sleutel(naam):
        """De naam waaronder een stadion in de app staat: de hoofdnaam uit
        venue_coords.json als het een alias is, anders de naam zelf."""
        if not naam:
            return None
        return (coords.get(naam) or {}).get("name") or naam

    # ── Wedstrijden ─────────────────────────────────────────────────────────
    matches = sorted(d["matches"], key=lambda m: (m["date"], m.get("startTimestamp") or 0),
                     reverse=True)
    clubs = {}
    for m in matches:
        for kant in ("home_team", "away_team"):
            t = m[kant]
            clubs.setdefault(t["id"], {"id": t["id"], "name": t["name"], "count": 0})
            clubs[t["id"]]["count"] += 1
    for c in clubs.values():
        c["crest"] = crest(c["id"])

    # Een competitie wisselt van naam met de sponsor: 'Eredivisie' en
    # 'VriendenLoterij Eredivisie' zijn dezelfde, met hetzelfde id. Samenvoegen
    # op id, en alleen zonder id op de naam. Elke wedstrijd krijgt de naam die
    # in die groep het vaakst voorkomt, zodat de schermen op één naam groeperen.
    def sleutel(m):
        return m.get("tournament_id") or m["tournament"]

    namen = collections.defaultdict(collections.Counter)
    for m in matches:
        namen[sleutel(m)][m["tournament"]] += 1
    naam_van = {k: NAAM_OP_CODE.get(k) or c.most_common(1)[0][0] for k, c in namen.items()}

    comps = {}
    for m in matches:
        naam = naam_van[sleutel(m)]
        c = comps.setdefault(naam, {"name": naam, "id": m.get("tournament_id"), "count": 0})
        c["count"] += 1
    for c in comps.values():
        c["logo"] = comp_logo(c["id"])
        if c["logo"] and BRON["naam"] != "sofascore" and c["id"] in DONKER_LOGO:
            c["donker"] = True
    samengevoegd = {k: sorted(c) for k, c in namen.items() if len(c) > 1}

    def rondenaam(m):
        """'Achtste finale heenwedstrijden      2' → 'Achtste finale heenwedstrijden'.
        Transfermarkt plakt er soms een reeks spaties en een speeldag achter."""
        naam = re.split(r"\s{2,}", (m.get("round_name") or "").strip())[0]
        return naam or None

    # Hoeveel landen er per duel op het veld stonden: basisspelers en wie
    # minuten maakte. Wie pas in de blessuretijd invalt staat er met 0 minuten
    # in en telt dus niet mee; de bank ook niet.
    landen_op_veld = defaultdict(set)
    # En hoe oud elke basiself gemiddeld was, op de dag van het duel.
    basis = defaultdict(list)
    for p in d["players"]:
        for x in p.get("matches_detail") or []:
            if landcode(p) and (x.get("starter") or (x.get("minutes") or 0) > 0):
                landen_op_veld[x["match_id"]].add(landcode(p))
            if x.get("starter") and p.get("date_of_birth") and x.get("date"):
                try:
                    dagen = (date.fromisoformat(x["date"])
                             - date.fromisoformat(p["date_of_birth"][:10])).days
                except ValueError:
                    continue
                basis[(x["match_id"], x.get("team"))].append(dagen / 365.25)

    def basiself(m):
        """[[ploeg, gemiddelde leeftijd], ...]; alleen als van minstens tien
        basisspelers de geboortedatum bekend is."""
        uit = []
        for kant in ("home_team", "away_team"):
            ploeg = m[kant]["name"]
            leeftijden = basis.get((m["id"], ploeg), [])
            if len(leeftijden) >= 10:
                uit.append([ploeg, round(sum(leeftijden) / len(leeftijden), 2)])
        return uit

    def eerste_wissel(m):
        wissels = sorted((w for w in m.get("substitutions") or [] if w.get("minute") is not None),
                         key=lambda w: (w["minute"], w.get("added_time") or 0))
        if not wissels:
            return None
        w = wissels[0]
        return {"min": w["minute"], "add": w.get("added_time"), "in": w.get("player_in"),
                "uit": w.get("player_out"), "team": w.get("team")}

    # Twee keer geel heet bij Sofascore 'yellowRed', bij Transfermarkt
    # 'second_yellow'; in de app heet het geelrood.
    KAART = {"yellow": "geel", "red": "rood", "yellowRed": "geelrood", "second_yellow": "geelrood"}

    def wedstrijd(m):
        v = stadion_sleutel((m.get("venue") or {}).get("name"))
        ref = m.get("referee") or {}
        ht = m.get("half_time") or {}
        pen = m.get("penalty_shootout") or {}
        return {
            "id": m["id"],
            "date": m["date"],
            "season": seizoen(m["date"]),
            "hid": m["home_team"]["id"],
            "aid": m["away_team"]["id"],
            "hs": m.get("home_score"),
            "as": m.get("away_score"),
            # Transfermarkt laat de ruststand weg na verlenging; dan niets tonen.
            "ht": [ht["home"], ht["away"]] if ht.get("home") is not None
                  and ht.get("away") is not None else None,
            "t": naam_van[sleutel(m)],
            "round": m.get("round"),
            # 'Finale', 'Kwartfinale', 'Groep B': waaraan Duels een finale of
            # een knock-outduel herkent.
            "rn": rondenaam(m),
            "pen": [pen["home"], pen["away"]] if pen.get("home") is not None else None,
            "venue": v,
            "att": m.get("attendance"),
            "ref": ref.get("name"),
            "refc": ref.get("country"),
            # Voor Duels › Stats; 0 als er geen opstelling bekend is.
            "nat": len(landen_op_veld[m["id"]]),
            "goals": [
                {"min": g.get("minute"), "add": g.get("added_time"), "p": g.get("player"),
                 "pid": g.get("player_id"), "a": g.get("assist"), "team": g.get("team"),
                 "type": g.get("type")}
                for g in sorted(m.get("goals") or [],
                                key=lambda g: (g.get("minute") or 0, g.get("added_time") or 0))
            ],
            # Alle kaarten: geel, rood en geelrood (twee keer geel).
            "cards": [
                {"min": k.get("minute"), "p": k.get("player"), "team": k.get("team"),
                 "type": KAART[k.get("type")]}
                for k in sorted(m.get("cards") or [],
                                key=lambda k: (k.get("minute") or 0, k.get("added_time") or 0))
                if k.get("type") in KAART
            ],
            # Voor Duels › Stats › Spelers.
            "elf": basiself(m),
            "wis": eerste_wissel(m),
        }

    # ── Stadions ────────────────────────────────────────────────────────────
    # Gegroepeerd op naam, niet op het id uit de export. Bij interlands draagt
    # het stadion het id van het Nederlands elftal, waardoor De Kuip en de ArenA
    # samenvielen; en één stadion heet per sponsor anders (MySteel en GS
    # Staalwerken in Helmond). De aliassen in venue_coords.json brengen elke
    # naam terug tot één stadion.
    agg = {}
    for m in matches:
        ruw = (m.get("venue") or {}).get("name")
        if not ruw:
            continue
        k = stadion_sleutel(ruw)
        a_ = agg.setdefault(k, {"namen": set(), "data": [], "publiek": [], "stad": ""})
        a_["namen"].add(ruw)
        a_["data"].append(m["date"])
        if m.get("attendance"):
            a_["publiek"].append(m["attendance"])
        a_["stad"] = a_["stad"] or (m.get("venue") or {}).get("city") or ""
    venues = []
    zonder_coord = []
    uit_de_buurt = plekken_uit_de_buurt(ROOT / "data" / "buurt_stadions.json")
    for k, a_ in agg.items():
        c = coords.get(k) or next((uit_de_buurt[plat(n)] for n in sorted({k, *a_["namen"]})
                                   if plat(n) in uit_de_buurt), None)
        if c is None:
            zonder_coord.append(k)
        venues.append({
            "key": k,
            "name": toonnaam(k, c),
            "city": a_["stad"] or (c or {}).get("city") or "",
            "country": (c or {}).get("country") or "",
            "lat": (c or {}).get("lat"),
            "lon": (c or {}).get("lon"),
            "coord": (c or {}).get("status"),
            "visits": len(a_["data"]),
            "first": min(a_["data"]),
            "last": max(a_["data"]),
            "max_att": max(a_["publiek"]) if a_["publiek"] else None,
        })
    venues.sort(key=lambda v: (-v["visits"], v["name"]))

    met_namen = [dict(v, namen=agg[v["key"]]["namen"]) for v in venues]
    stadion_van = stadion_zoeker(met_namen, coords)

    alle_goals = sum(len(m.get("goals") or []) for m in matches)
    app = {
        "source": d.get("source", "sofascore"),
        "generated": d.get("generated_at"),
        "matches": [wedstrijd(m) for m in matches],
        "clubs": sorted(clubs.values(), key=lambda c: -c["count"]),
        "comps": sorted(comps.values(), key=lambda c: -c["count"]),
        "venues": venues,
        "records": d.get("records") or {},
        "albums": albums(d, clubs, coords, met_namen),
        "totals": {
            "matches": len(matches),
            "goals": d.get("total_goals_witnessed") or alle_goals,
            "venues": len(venues),
            "clubs": len(clubs),
            "countries": len({v["country"] for v in venues if v["country"]}),
            "players": len(d["players"]),
            # Bij hoeveel spelers met een hoogste waarde ook het verloop binnen
            # is; tot de laptop iedereen opnieuw heeft opgehaald, zegt Spelers
            # dat erbij.
            "verloop": sum(1 for p in d["players"] if p.get("matches_detail")
                           and p.get("max_market_value") and p.get("value_seen") is not None),
            "first": matches[-1]["date"] if matches else None,
            "last": matches[0]["date"] if matches else None,
        },
    }

    # ── Spelers ─────────────────────────────────────────────────────────────
    def leeftijd_gezien(a):
        """Jongste of oudste leeftijd waarop je hem zag spelen: [jaren, dagen, datum]."""
        return [a["age_years"], a["age_days"], a.get("date")] if a else None

    def waarde_toen(v):
        """Hoogste marktwaarde op een dag dat je hem zag spelen: [waarde, datum, duel]."""
        a = (v or {}).get("highest")
        return [a["value"], a["date"], a.get("match_id")] if a else None

    def vroeg_ontdekt(v):
        """Laagste marktwaarde op een dag dat je hem zag spelen, en de hoogste
        daarna: [waarde, datum, duel, piek, piekdatum]. Alleen als hij steeg."""
        a, top = (v or {}).get("lowest"), (v or {}).get("peak_after")
        return [a["value"], a["date"], a.get("match_id"), top["value"], top["date"]] \
            if a and top else None

    WEGLATEN = {"bas", "inv", "bank", "ge", "ro", "jo", "ou", "caps", "capg", "cm", "mt", "vo"}
    spelers = {}
    for p in d["players"]:
        md = p.get("matches_detail") or []
        if not md:
            continue
        sp = {
            "n": p.get("name"),
            "s": p.get("short_name") or p.get("name"),
            "c": landcode(p),
            "pos": p.get("position") or "",
            "img": foto(p),
            "dob": p.get("date_of_birth"),
            "seen": p.get("matches_seen") or len(md),
            "g": p.get("goals") or 0,
            "as": p.get("assists") or 0,
            # Minuten die je hem zag spelen, opgeteld over je wedstrijden.
            "min": p.get("minutes_played") or sum(x.get("minutes") or 0 for x in md),
            # In de basis, ingevallen, op de bank gebleven. De export telt dat
            # per rol; uit de minuten is het niet af te leiden, want wie in de
            # blessuretijd invalt staat er met 0 minuten in.
            "bas": p.get("starter_appearances") or 0,
            "inv": p.get("sub_appearances") or 0,
            "bank": p.get("bench_appearances") or 0,
            "ge": p.get("yellow_cards") or 0,
            "ro": p.get("red_cards") or 0,
            # Leeftijd de eerste en laatste keer dat je hem zag spelen (de bank
            # telt niet mee).
            "jo": leeftijd_gezien(p.get("youngest_age_seen")),
            "ou": leeftijd_gezien(p.get("oldest_age_seen")),
            # Van Transfermarkt, over zijn hele loopbaan: geen geschiedenis van jou.
            "caps": p.get("national_team_caps") or 0,
            "capg": p.get("national_team_goals") or 0,
            "cm": p.get("height_cm"),
            # Marktwaarde volgens Transfermarkt: nu (met datum) en de hoogste ooit.
            "mv": p.get("market_value"), "mvd": p.get("market_value_date"),
            "mx": p.get("max_market_value"), "mxd": p.get("max_market_value_date"),
            # En op de dagen dat je hem zag spelen (Toen, Vroeg ontdekt).
            "mt": waarde_toen(p.get("value_seen")), "vo": vroeg_ontdekt(p.get("value_seen")),
            "m": [[x["match_id"], x.get("team"), x.get("minutes"), x.get("goals") or 0,
                   x.get("assists") or 0, 1 if x.get("starter") else 0, x.get("rating")]
                  for x in md],
        }
        # Wat hier leeg is, blijft weg: de meeste spelers zag je nooit met een
        # kaart of op de bank, en drieduizend keer tien nullen tikt aan.
        spelers[p["id"]] = {k: v for k, v in sp.items() if v or k not in WEGLATEN}

    def schrijf(naam, var, data):
        # Eerst ernaast, dan in één keer erover: lukt het schrijven niet (een
        # volle schijf), dan blijft de vorige versie heel en werkt de app nog.
        pad = DEMO / naam
        tijdelijk = pad.with_name(pad.name + ".nieuw")
        try:
            tijdelijk.write_text(f"window.{var} = " + json.dumps(data, ensure_ascii=False,
                                                                 separators=(",", ":")) + ";\n",
                                 encoding="utf-8")
            for poging in range(10):
                try:
                    tijdelijk.replace(pad)
                    break
                except PermissionError:     # Windows: de server leest het net
                    if poging == 9:
                        raise
                    time.sleep(0.5)
        except OSError:
            tijdelijk.unlink(missing_ok=True)
            raise
        print(f"  {pad.relative_to(ROOT)}  {pad.stat().st_size / 1024:.0f} KB")

    print(f"bron: {app['source']} — {len(matches)} wedstrijden, {len(venues)} stadions, "
          f"{len(clubs)} clubs, {len(spelers)} spelers")
    in_de_buurt = buurt(d, venues, stadion_sleutel, stadion_van)
    app["gepland"] = gepland(d, clubs, venues, in_de_buurt, stadion_sleutel)
    app["kleuren"] = clubkleuren(clubs, app["gepland"])
    schrijf("app-data.js", "APP", app)
    schrijf("speler-data.js", "SPELERS", spelers)
    # Ook zonder data een bestand, zodat het scherm geen ontbrekend script laadt.
    schrijf("buurt-data.js", "BUURT", in_de_buurt)

    zonder_logo = sum(1 for c in clubs.values() if not c["crest"])
    zonder_foto = sum(1 for p in spelers.values() if not p["img"])
    print(f"  clublogo's: {len(clubs) - zonder_logo} van {len(clubs)}; spelersfoto's: "
          f"{len(spelers) - zonder_foto} van {len(spelers)} (rest: initialen)")
    vlagnaam = {"en": "gb-eng", "sx": "gb-sct", "wa": "gb-wls", "wl": "gb-wls", "nx": "gb-nir"}
    zonder_vlag = sorted({p["c"] for p in spelers.values() if p["c"]
                          and not (DEMO / "vlaggen" / f"{vlagnaam.get(p['c'], p['c'])}.svg").exists()})
    if zonder_vlag:
        print(f"  ! nationaliteiten zonder vlag in app/vlaggen/: {', '.join(zonder_vlag)}")
    for a in app["albums"]:
        print(f"  album {a['groep']} · {a['titel']}: {a['gezien']} van {a['totaal']}")
    for namen_ in samengevoegd.values():
        print(f"  één competitie: {' + '.join(namen_)}")
    if app["gepland"]:
        print(f"  gepland: {len(app['gepland'])} duels, het eerste op {app['gepland'][0]['date']}")
    if in_de_buurt:
        st = in_de_buurt["stadions"].values()
        print(f"  in de buurt: {len(in_de_buurt['wedstrijden'])} duels in {len(st)} stadions, "
              f"waarvan {sum(1 for s_ in st if s_.get('n'))} al bezocht")
    if zonder_coord:
        print(f"  zonder coordinaat ({len(zonder_coord)}): {', '.join(sorted(zonder_coord))}")


if __name__ == "__main__":
    main()
