#!/bin/bash
# GroundHop starten: dubbelklik dit bestand in Finder.
#
# Haalt de nieuwste versie op, installeert wat ontbreekt, start de server en
# opent de app in je browser. Laat het venster open zolang je GroundHop
# gebruikt; sluit het om te stoppen.

cd "$(dirname "$0")" || exit 1
echo ""
echo "  ⚽ GroundHop"
echo "  ─────────────────────────────"

# Draait hij al (bijvoorbeeld in een ander venster)? Dan alleen de app openen.
if curl -s -o /dev/null --max-time 2 http://localhost:4000/api/bron; then
  echo "  ✓ Draait al — de app gaat open."
  open http://localhost:4000
  exit 0
fi

# Nieuwste versie. --autostash zet je eigen, nog niet gepubliceerde data even
# opzij en daarna terug. Lukt het niet (je kopie wijkt af), dan start hij de
# versie die er staat en zegt hij dat.
#
# Verandert dit bestand zelf mee, dan start het opnieuw: bash leest het script
# dat al draait, niet de nieuwe versie op schijf, en zou anders de nieuwe
# stappen pas bij de volgende start doen.
if [ "$1" != "--bijgewerkt" ]; then
  voor=$(git hash-object "$0" 2>/dev/null)
  # publiceer.py zet data rechtstreeks op GitHub. Een bestand dat daar zo voor
  # het eerst verschijnt, staat hier nog als nieuw, en dan weigert git pull
  # ("would be overwritten"). Even opzij, en daarna de eigen versie terug:
  # die van deze laptop is de nieuwste.
  opzij=""
  for f in data/dashboard_data.json data/collecties_ids.json data/collecties_seizoen.json data/tm_selectie.json; do
    if [ -f "$f" ] && ! git ls-files --error-unmatch "$f" >/dev/null 2>&1; then
      mv "$f" "$f.lokaal" && opzij="$opzij $f"
    fi
  done
  git pull --ff-only --autostash -q 2>/tmp/groundhop-pull.log
  gelukt=$?
  for f in $opzij; do mv "$f.lokaal" "$f"; done
  if [ $gelukt -eq 0 ]; then
    echo "  ✓ Nieuwste versie"
    if [ "$(git hash-object "$0" 2>/dev/null)" != "$voor" ]; then
      echo "  ↻ het startbestand is bijgewerkt — opnieuw starten"
      exec bash "$0" --bijgewerkt
    fi
  else
    echo "  ! Bijwerken lukte niet; ik start de versie die er staat."
    sed 's/^/    /' /tmp/groundhop-pull.log
  fi
fi

if ! python3 -c "import curl_cffi, bs4, lxml, rich" 2>/dev/null; then
  echo "  … onderdelen installeren (eenmalig)"
  python3 -m pip install --user -q -r requirements.txt
fi

# De albums bijwerken (een nieuw seizoen op 1 januari en 1 juli, een nieuwe
# competitie bij drie gezien clubs), en wat daardoor veranderde meteen live
# zetten.
python3 collecties_vul.py
python3 publiceer.py --als-gekoppeld

python3 app/build_app_data.py >/dev/null 2>&1 && echo "  ✓ App-data bijgewerkt"

( sleep 2; open http://localhost:4000 ) &
echo "  ✓ Server start — laat dit venster open, sluit het om te stoppen."
echo ""
# Zolang de server draait, valt de Mac niet in slaap: anders slaat hij de
# nachtelijke ronde en het ophalen van de marktwaarde over. Het deksel dicht
# doet hem nog wel slapen.
if command -v caffeinate >/dev/null 2>&1; then
  exec caffeinate -i python3 server.py
fi
exec python3 server.py
