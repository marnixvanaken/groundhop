# Drie ontwerpvarianten (januari 2027)

Werkende prototypes naast de huidige app, met je echte gegevens. De app zelf
gebruikt hier niets van.

- `tifo.html`: een tribune vol kaartjes is het scherm (`tribune.js`, WebGL).
- `hop.html`: de app is één kaart; waar je was groeit gras.
- `kaartje.html`: elk duel is een toegangsbewijs dat je kunt scheuren.
- `index.html`: de drie naast de app zoals hij nu is.

Zelf bekijken:

    python3 app/build_app_data.py
    python3 design/2027/bouw.py
    node design/2027/kiekjes.mjs
    python3 -m http.server 8123 -d design/2027

Testen: `node --test design/2027/proef.test.mjs`. `bouw.py` en `kiekjes.mjs`
maken bestanden die niet in git staan. `landen.js` komt van `landen.mjs`
(Natural Earth, publiek domein).
