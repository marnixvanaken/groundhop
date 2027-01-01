#!/usr/bin/env python3
"""
Maakt data.js en beeld/ voor de drie ontwerpvarianten in deze map, uit de
gewone gegevens van de app (app/app-data.js en app/speler-data.js).

    python3 app/build_app_data.py
    python3 design/2027/bouw.py

data.js, klein.js, kaart.js, beelden-*.js en beeld/ staan niet in git: ze zijn afgeleid, net als app/app-data.js.
"""
import base64
import io
import json
import math
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

HIER = Path(__file__).resolve().parent
APP = HIER.parent.parent / "app"


def lees(naam):
    return json.loads(re.sub(r"^window\.\w+\s*=\s*", "", (APP / naam).read_text(encoding="utf-8")).rstrip().rstrip(";"))


def haal(url, doel, maat):
    """Eén afbeelding ophalen en klein als webp bewaren. Lukt het niet: geen bestand."""
    if doel.exists():
        return True
    try:
        verzoek = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        im = Image.open(io.BytesIO(urllib.request.urlopen(verzoek, timeout=20).read())).convert("RGBA")
    except Exception as e:
        print("  niet gelukt:", url, e)
        return False
    im.thumbnail((maat, maat), Image.LANCZOS)
    doel.parent.mkdir(parents=True, exist_ok=True)
    im.save(doel, "WEBP", quality=84, method=6)
    return True


def main():
    app, spelers, buurt = lees("app-data.js"), lees("speler-data.js"), lees("buurt-data.js")
    taken = {}

    def beeld(soort, nr, url, maat):
        if not url:
            return None
        pad = f"beeld/{soort}/{nr}.webp"
        taken[pad] = (url, maat)
        return pad

    clubs = {c["id"]: {"n": c["name"], "x": c["count"], "b": beeld("club", c["id"], c["crest"], 150),
                       "k": app["kleuren"].get(str(c["id"]), ["#3a4249", "#ffffff"])} for c in app["clubs"]}
    for g in app["gepland"]:
        for z in "ha":
            clubs.setdefault(g[z]["id"], {"n": g[z]["naam"], "x": 0, "b": beeld("club", g[z]["id"], g[z]["crest"], 150),
                                          "k": app["kleuren"].get(str(g[z]["id"]), ["#3a4249", "#ffffff"])})

    merc = lambda b: math.log(math.tan(math.pi / 4 + b * math.pi / 360))
    plek = lambda la, lo: [round((lo + 180) / 0.36, 3), round((merc(72) - merc(la)) * 1000 / (2 * math.pi), 3)]

    oud = sorted(app["matches"], key=lambda m: (m["date"], m["id"]))
    # De grounds op volgorde van je eerste bezoek: ground nr. 1, 2, 3.
    eerst = []
    for m in oud:
        if m["venue"] not in eerst:
            eerst.append(m["venue"])
    thuis = {}
    for m in oud:
        thuis.setdefault(m["venue"], {}).setdefault(m["hid"], 0)
        thuis[m["venue"]][m["hid"]] += 1
    # Van wie het stadion is, weten de albums; anders de club die er het vaakst thuis speelde.
    eigenaar = {it["key"]: int(m.group(1))
                for a in app["albums"] if a["soort"] == "stadions" for it in a["items"]
                if it.get("key") and it.get("clubs") and (m := re.search(r"/(\d+)\.png", it["clubs"][0].get("crest") or ""))}
    vn = {v["key"]: v for v in app["venues"]}
    grounds = [{"n": vn[k]["name"], "s": vn[k]["city"], "l": vn[k]["country"], "p": plek(vn[k]["lat"], vn[k]["lon"]),
                "x": vn[k]["visits"], "e": vn[k]["first"], "z": vn[k]["last"],
                "c": eigenaar[k] if eigenaar.get(k) in clubs else max(thuis[k], key=thuis[k].get)} for k in eerst]

    duels = []
    for i, m in enumerate(oud):
        h = clubs[m["hid"]]["n"]
        duels.append({"id": m["id"], "nr": i + 1, "d": m["date"], "h": m["hid"], "a": m["aid"], "hs": m["hs"], "as": m["as"],
                      "r": m["ht"], "t": m["t"], "ro": m["round"] or m["rn"], "v": eerst.index(m["venue"]), "att": m["att"],
                      "nat": m["nat"], "ref": m["ref"],
                      "g": [[g["min"], g["add"] or 0, 0 if g["team"] == h else 1, g["p"], g["type"], g["a"]] for g in m["goals"] if g["min"] is not None],
                      "k": [[c["min"], 0 if c["team"] == h else 1, c["type"]] for c in m["cards"] if c["min"] is not None]})

    top = sorted(spelers.items(), key=lambda kv: -kv[1]["seen"])
    def speler(pid, p, maat=300):
        club = next((c for c in clubs if p["m"] and clubs[c]["n"] == max({x[1] for x in p["m"]}, key=lambda n: sum(y[1] == n for y in p["m"]))), None)
        return {"id": int(pid), "n": p["n"], "l": p["c"], "pos": p["pos"], "x": p["seen"], "g": p["g"], "as": p["as"], "min": p["min"],
                "c": club, "b": beeld("speler", pid, p.get("img"), maat)}
    beste = [speler(i, p) for i, p in top[:18]]
    landen = {}
    for pid, p in top:
        l = landen.setdefault(p["c"], {"n": 0, "top": []})
        l["n"] += 1
        if len(l["top"]) < 3:
            l["top"].append(speler(pid, p, 300 if any(b["id"] == int(pid) for b in beste) else 120) if not l["top"]
                            else {"id": int(pid), "n": p["n"], "x": p["seen"]})

    stadions = {s["naam"]: s for s in buurt["stadions"].values()}
    albums = []
    for a in app["albums"]:
        vol = a["id"] in ("eredivisie-clubs", "eredivisie-stadions", "kkd-clubs", "pro-league-clubs")
        items = []
        for it in a["items"]:
            if a["soort"] == "clubs" and vol:
                cid = it.get("club") or int(re.search(r"/(\d+)\.png", it["crest"]).group(1))
                items.append({"n": it["naam"], "x": it["n"], "c": cid, "b": beeld("club", cid, it["crest"], 150),
                              "k": app["kleuren"].get(str(cid), ["#3a4249", "#ffffff"])})
            elif a["soort"] == "stadions":
                s = stadions.get(it["naam"])
                m = re.search(r"/(\d+)\.png", ((it.get("clubs") or [{}])[0].get("crest")) or "")
                cid = int(m.group(1)) if m and a["id"] in ("eredivisie-stadions", "kkd-stadions", "pro-league-stadions") else None
                items.append({"n": it["naam"], "x": it["n"], "sub": it.get("sub"), "p": plek(s["lat"], s["lon"]) if s else None,
                              "c": cid, "b": beeld("club", cid, it["clubs"][0]["crest"], 150) if cid else None,
                              "v": eerst.index(it["key"]) if it.get("key") in eerst else None})
        albums.append({"id": a["id"], "s": a["soort"], "g": a["groep"], "t": a["titel"], "l": a.get("land"),
                       "x": sum(i["gezien"] for i in a["items"]), "van": len(a["items"]), "i": items})

    straks = [{"d": g["date"], "t": g["t"], "h": g["h"]["id"], "a": g["a"]["id"], "st": g["st"], "c": g.get("comp"), "n": g["n"],
               "p": plek(s["lat"], s["lon"]) if (s := stadions.get(g["st"])) else None} for g in app["gepland"]]

    with ThreadPoolExecutor(8) as p:
        gelukt = dict(zip(taken, p.map(lambda kv: haal(kv[1][0], HIER / kv[0], kv[1][1]), taken.items())))

    def schoon(o):
        if isinstance(o, dict):
            return {k: (None if k == "b" and v and not gelukt.get(v) else schoon(v)) for k, v in o.items()}
        return [schoon(v) for v in o] if isinstance(o, list) else o

    uit = schoon({"op": app["generated"][:10], "totaal": {**app["totals"], "spelers": len(spelers)}, "clubs": clubs, "grounds": grounds,
                  "duels": duels, "spelers": beste, "landen": landen, "albums": albums, "straks": straks})
    (HIER / "data.js").write_text("window.GH=" + json.dumps(uit, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    # Voor de tribune van Tifo: dezelfde beelden heel klein, in een script. Een
    # canvas mag de pixels dan altijd lezen, waar de pagina ook staat.
    klein = {}
    for pad in taken:
        soort, naam = pad.split("/")[1:]
        nr = naam[:-5]
        if gelukt[pad] and (soort == "club" or any(b["id"] == int(nr) for b in beste)):
            im = Image.open(HIER / pad)
            im.thumbnail((48, 48) if soort == "club" else (72, 72), Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, "WEBP", quality=80, method=6)
            klein.setdefault(soort, {})[nr] = base64.b64encode(buf.getvalue()).decode()
    # En op ware grootte, in twee bundels: dat scheelt tweehonderd losse verzoeken.
    for soort in ("club", "speler"):
        bundel = {pad: base64.b64encode((HIER / pad).read_bytes()).decode() for pad in taken if gelukt[pad] and f"/{soort}/" in pad}
        (HIER / f"beelden-{soort}.js").write_text("Object.assign(window.BEELDEN??={}," + json.dumps(bundel) + ");\n", encoding="utf-8")
    (HIER / "klein.js").write_text("window.KLEIN=" + json.dumps(klein) + ";\n", encoding="utf-8")
    # De landsgrenzen zijn die van de app zelf.
    land = re.search(r"const KAARTLAND = '([^']+)'", (APP / "kaart.js").read_text(encoding="utf-8")).group(1)
    (HIER / "kaart.js").write_text(f"window.KAARTLAND='{land}';\n", encoding="utf-8")
    print(f"data.js {(HIER / 'data.js').stat().st_size // 1024} KB, {sum(gelukt.values())} van {len(taken)} beelden")


if __name__ == "__main__":
    main()
