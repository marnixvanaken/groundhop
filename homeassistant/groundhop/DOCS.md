# GroundHop op Home Assistant

De server van GroundHop draait hier dag en nacht. Om 00:00 doet hij de
nachtronde: nieuwe wedstrijden, 400 marktwaardes en In de buurt. Daarna zet hij
alles live. Je laptop hoeft niet meer aan te staan.

## Installeren

1. Ga naar **Instellingen → Add-ons → Add-on Store → ⋮ (rechtsboven) →
   Repositories**. Plak `https://github.com/marnixvanaken/groundhop` en klik
   **Toevoegen**.
2. Ververs de pagina, kies **GroundHop** en klik **Installeren**. Dat duurt een
   paar minuten.
3. Plak in het tabblad **Configuratie** bij `github_token` je GitHub-sleutel en
   sla op. Op de laptop staat die in `C:\Users\marni\.groundhop\github_token`
   (open dat bestand met Kladblok).
4. Klik in het tabblad **Info** op **Starten**. Bij de eerste start haalt hij
   GroundHop op bij GitHub. In **Logboek** zie je wanneer de server draait.

## Je data van de laptop overzetten (eenmalig)

Wat de laptop al heeft opgehaald (wedstrijden, spelers, marktwaardes) staat
alleen op de laptop. Zonder die data begint de Green opnieuw, en dat kost uren.

1. Installeer en start de add-on **Samba share** uit de Add-on Store. Stel daar
   eerst een gebruikersnaam en wachtwoord in.
2. Sluit GroundHop op de laptop (het zwarte venster).
3. Open in Verkenner `\\homeassistant.local\addon_configs`. Open de map die op
   `_groundhop` eindigt. Die verschijnt pas na de eerste start van de add-on.
4. Kopieer de hele map `C:\Users\marni\groundhop\data` naar die map.
5. Herstart de add-on. Hij neemt de data over en hernoemt de map naar
   `data-overgenomen-…`. Die mag je daarna weggooien.

## Daarna is de laptop geen server meer

- Start `GroundHop.bat` niet meer. Twee servers doen allebei een nachtronde en
  zetten allebei data live. Dan lopen ze uit de pas.
- Verwijder op de laptop `C:\Users\marni\.groundhop\github_token`. Start je toch
  een keer `GroundHop.bat`, dan kan de laptop niets meer op GitHub zetten.

## De app openen

- **Thuis (wifi), dag en nacht:** `http://homeassistant.local:4000`. Werkt dat
  niet op je telefoon, gebruik dan het IP-adres van de Green (**Instellingen →
  Systeem → Netwerk**), bijvoorbeeld `http://192.168.1.20:4000`. Zet de pagina op
  je beginscherm.
- **Onderweg:** de live site werkt altijd, om te bladeren. Wil je onderweg ook
  wedstrijden toevoegen, gebruik dan Tailscale (zie hieronder).
- Zet poort 4000 nooit open in je router. De server heeft geen wachtwoord.

## Onderweg via Tailscale (optioneel)

1. Installeer de add-on **Tailscale** uit de Add-on Store, start hem en log in
   via **Web UI openen**.
2. Installeer de app Tailscale op je telefoon en log in met hetzelfde account.
3. Zet Tailscale aan op je telefoon en open `http://homeassistant:4000`. Werkt
   die naam niet, gebruik dan het 100.…-adres dat de Tailscale-app bij de Green
   laat zien.

## Goed om te weten

- **Bijwerken:** bij elke herstart van de add-on haalt hij de nieuwste versie
  van GroundHop op, net als `GroundHop.bat` op de laptop.
- In **Meer** werken de knoppen om de sleutel te koppelen, iets nu live te zetten
  of alle marktwaardes op te halen alleen op het apparaat waar de server draait.
  Vanaf je telefoon werken ze dus niet. Dat hoeft ook niet: na het toevoegen en
  na de nachtronde zet hij alles zelf live.
- Een back-up van Home Assistant neemt GroundHop mee.
