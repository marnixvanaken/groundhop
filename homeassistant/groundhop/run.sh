#!/usr/bin/env bash
# GroundHop op Home Assistant. Haalt bij elke start de nieuwste versie op en
# start de server, net als GroundHop.bat op de laptop. De nachtronde om 00:00
# zit in server.py zelf.
set -u

# /data blijft bewaard bij herstarten en updates en gaat mee in de back-ups van
# Home Assistant. /config is de map addon_configs/…_groundhop op de Samba-share.
# De GROUNDHOP_-variabelen zijn er alleen om dit script buiten de add-on te testen.
DATA="${GROUNDHOP_DATA:-/data}"
INBOX="${GROUNDHOP_INBOX:-/config}"
REPO="${GROUNDHOP_REPO:-https://github.com/marnixvanaken/groundhop.git}"
MAP="$DATA/groundhop"

# Zo komen ~/.groundhop en wat pip --user installeert in /data terecht.
export HOME="$DATA"
export GROUNDHOP_ADDON=1
export PYTHONUNBUFFERED=1

# De GitHub-sleutel uit het tabblad Configuratie; publiceer.py leest hem hier.
if [ -f "$DATA/options.json" ]; then
  TOKEN=$(python3 -c 'import json, sys
print((json.load(open(sys.argv[1])).get("github_token") or "").strip())' "$DATA/options.json" 2>/dev/null)
  if [ -n "$TOKEN" ]; then
    export GROUNDHOP_GITHUB_TOKEN="$TOKEN"
  fi
  unset TOKEN
fi

if [ ! -d "$MAP/.git" ]; then
  echo "  … GroundHop ophalen bij GitHub (eenmalig)"
  rm -rf "$MAP.nieuw"
  if ! git clone -q "$REPO" "$MAP.nieuw"; then
    echo "  ! Ophalen lukte niet. Is er internet? Start de add-on daarna opnieuw."
    exit 1
  fi
  mv "$MAP.nieuw" "$MAP"
fi
cd "$MAP" || exit 1
# Bijwerken zet je eigen data even opzij (git stash), en dat wil een naam.
git config user.name "GroundHop op Home Assistant"
git config user.email "groundhop@homeassistant.local"

# Eenmalig de data van de laptop: de map data in addon_configs/…_groundhop.
if [ -d "$INBOX/data" ]; then
  echo "  … data van de laptop overnemen"
  if cp -a "$INBOX/data/." "$MAP/data/"; then
    mv "$INBOX/data" "$INBOX/data-overgenomen-$(date +%Y%m%d-%H%M)"
    echo "  ✓ Data overgenomen"
  else
    echo "  ! Overnemen lukte niet; de map blijft staan voor de volgende start."
  fi
fi

exec python3 opstarten.py
