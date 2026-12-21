# GroundHop op Home Assistant

De server van GroundHop draait hier dag en nacht. Om 00:00 doet hij de
nachtronde: nieuwe wedstrijden, 400 marktwaardes en In de buurt. Daarna zet hij
alles live. Je laptop hoeft niet meer aan te staan.

Home Assistant noemt add-ons sinds versie 2026.2 **apps**. GroundHop is zo'n app.

Doe de stappen hieronder in deze volgorde: eerst installeren, dan je data van de
laptop, en pas daarna de GitHub-sleutel. Met de sleutel zet de Green alles live.
Zonder jouw data zou dat een half opgehaalde versie kunnen zijn.

## 1. Vooraf

1. Werk Home Assistant bij naar 2026.12.2 of nieuwer. Staat er bovenaan in
   **Instellingen** een update, installeer die dan eerst. In 2026.12.2 zit een
   belangrijke beveiligingsupdate.
2. Zoek het IP-adres van de Green op: **Instellingen → Systeem → Netwerk**,
   bijvoorbeeld `192.168.1.20`. De naam `homeassistant.local` werkt niet op elk
   apparaat; het IP-adres wel. Hieronder staat steeds `192.168.1.20`: vul daar
   jouw IP-adres in.
3. Geef de Green in je router een vast IP-adres. Dat heet een DHCP-reservering
   en staat meestal onder "LAN" of "DHCP". Anders kan het adres na een herstart
   van de router veranderen, en dan werken je bladwijzers niet meer.

## 2. Installeren (nog zonder sleutel)

1. Ga naar **Instellingen → Apps → App installeren → ⋮ (rechtsboven) →
   Repositories**. Plak `https://github.com/marnixvanaken/groundhop` en klik
   **Toevoegen**.
2. Ververs de pagina, kies **GroundHop** en klik **Installeren**. Dat duurt een
   paar minuten.
3. Laat `github_token` in het tabblad **Configuratie** nog leeg.
4. Klik in het tabblad **Info** op **Starten**. Bij de eerste start haalt hij
   GroundHop op bij GitHub. In **Logboek** zie je wanneer de server draait.

Zonder jouw data begint hij alles opnieuw op te halen. Dat geeft niet: zonder
sleutel zet hij niets live, en zo meteen krijgt hij je data.

## 3. Je data van de laptop overzetten (eenmalig)

Wat de laptop al heeft opgehaald (wedstrijden, spelers, marktwaardes) staat
alleen op de laptop. Zonder die data begint de Green opnieuw, en dat kost uren.

1. Installeer de app **Samba share** (**Instellingen → Apps → App
   installeren**). Stel in het tabblad **Configuratie** een gebruikersnaam en
   wachtwoord in en start hem.
2. Sluit GroundHop op de laptop (het zwarte venster).
3. Open in Verkenner `\\192.168.1.20\app_configs`. Bestaat die niet, open dan
   `\\192.168.1.20\addon_configs`: zo heette hij eerder. Open daarin
   de map die op `_groundhop` eindigt. Die verschijnt pas na de eerste start
   van GroundHop.
4. Kopieer de hele map `C:\Users\marni\groundhop\data` naar die map.
5. Klik bij GroundHop in het tabblad **Info** op **Herstarten**. Hij neemt de
   data over; in **Logboek** staat dan `✓ Data overgenomen`. De map heet daarna
   `data-overgenomen-…`. Die mag je weggooien.

## 4. De GitHub-sleutel invullen

1. Open op de laptop `C:\Users\marni\.groundhop\github_token` met Kladblok en
   kopieer wat erin staat.
2. Plak het bij GroundHop in het tabblad **Configuratie** bij `github_token` en
   sla op.
3. Klik in het tabblad **Info** op **Herstarten**.

Vanaf nu zet hij na het toevoegen en na de nachtronde alles zelf live.

## 5. Daarna is de laptop geen server meer

- Start `GroundHop.bat` niet meer. Twee servers doen allebei een nachtronde en
  zetten allebei data live. Dan lopen ze uit de pas.
- Verwijder op de laptop `C:\Users\marni\.groundhop\github_token`. Start je toch
  een keer `GroundHop.bat`, dan kan de laptop niets meer op GitHub zetten.

## De app openen

- **Thuis (wifi), dag en nacht:** `http://192.168.1.20:4000`, met het IP-adres
  van de Green. Zet de pagina als bladwijzer of op je beginscherm.
  `http://homeassistant.local:4000` werkt ook, maar niet op elk apparaat.
  Hier voeg je ook wedstrijden toe: **Meer → Wedstrijd toevoegen**, of de **+**
  op Home. De Green haalt daarna uitslag en opstelling op en zet alles live.
  Een duel waar je nog heen gaat, plan je met **Ik ga** in **In de buurt**. Het
  staat dan op Home (Volgende duel) en bovenaan in Duels, en komt binnen zodra
  het gespeeld is.
- **Onderweg:** de live site werkt altijd, om te bladeren. Wil je onderweg ook
  wedstrijden toevoegen, gebruik dan Tailscale (zie hieronder).
- Zet poort 4000 nooit open in je router. De server heeft geen wachtwoord.

## Onderweg via Tailscale (optioneel)

1. Installeer de app **Tailscale** (**Instellingen → Apps → App installeren**),
   start hem en log in via **Web UI openen**.
2. Installeer de app Tailscale op je telefoon en log in met hetzelfde account.
3. Zet Tailscale aan op je telefoon en open `http://homeassistant:4000`. Werkt
   die naam niet, gebruik dan het 100.…-adres dat de Tailscale-app bij de Green
   laat zien.

## Goed om te weten

- **Bijwerken:** GroundHop werkt zichzelf bij. Elk uur kijkt hij of er een
  nieuwe versie op GitHub staat. Zo ja, dan start hij opnieuw met die versie,
  zodra hij klaar is met wat hij doet (de nachtronde, ophalen na het
  toevoegen). De app is dan een minuutje niet bereikbaar. Niet willen wachten:
  klik in het tabblad **Info** op **Herstarten**. Het vinkje **Automatisch
  bijwerken** gaat over de app in Home Assistant zelf, niet over GroundHop; dat
  mag aan of uit staan.
- In **Meer** zie je of GroundHop gekoppeld is met GitHub en wanneer hij
  laatst live zette. De sleutel vul je hier in, in het tabblad **Configuratie**.
  Iets nu live zetten kan vanaf je telefoon niet. Dat hoeft ook niet: na het
  toevoegen en na de nachtronde zet hij alles zelf live.
- Elke nacht haalt GroundHop 400 marktwaardes op (met de hoogste ooit), vaakst
  geziene spelers eerst. Niet willen wachten: in **Meer** staat de kaart
  **Marktwaarde** met de knop **Nu alles ophalen**. Die werkt ook vanaf je
  telefoon; de Green haalt door als je het scherm sluit, en na elke 300 spelers
  staat het live.
- Een back-up van Home Assistant neemt GroundHop mee.
