# Beheer van ScenarioDossier

Deze documentatie is voor de beheerder die ScenarioDossier op een server van de Provincie Utrecht installeert en
onderhoudt. Gebruikers openen ScenarioDossier via een link in de browser en hebben deze stappen niet nodig. Hun
werkinstructie staat in `docs/WERKINSTRUCTIE.md` en is in de applicatie te openen via **Werkinstructie**.

Voor installatie op een ontwikkelcomputer: zie de [README](../README.md).

## ScenarioDossier starten op de server

Installeer de afhankelijkheden in een virtuele omgeving, net als in de [README](../README.md). Start de server daarna
met Waitress (Trello #117):

```bash
SCENARIO_SECRET_KEY="<lange willekeurige sleutel>" SCENARIO_HTTPS=1 SCENARIO_PROXY_HOPS=1 \
  .venv/bin/python -m scenario_dossier.server
```

Op Windows (PowerShell):

```powershell
$env:SCENARIO_SECRET_KEY = "<lange willekeurige sleutel>"
$env:SCENARIO_HTTPS = "1"
$env:SCENARIO_PROXY_HOPS = "1"
.\.venv\Scripts\python.exe -m scenario_dossier.server
```

- Zonder `SCENARIO_SECRET_KEY` start de server niet. Maak een sleutel met
  `python -c "import secrets; print(secrets.token_hex(32))"` en bewaar hem als geheim.
- Waitress draait één proces met meerdere threads. Dat is nodig, want inlogsessies en de voortgang van exports staan
  in het geheugen van dat proces. Start dus geen tweede proces of tweede server naast de eerste.
- Waitress luistert standaard op `127.0.0.1:8080`. Zet er een reverse proxy met HTTPS voor (bijvoorbeeld IIS, nginx
  of de load balancer van de provincie) en laat alleen die proxy van buiten bereikbaar zijn.
- `python3 app.py` start de ontwikkelserver van Flask. Gebruik die alleen op een ontwikkelcomputer.

## Configuratie

ScenarioDossier leest deze omgevingsvariabelen bij het starten (`scenario_dossier/config.py` en
`scenario_dossier/server.py`):

| Variabele                         | Standaard                          | Wat het doet                                                    |
|-----------------------------------|------------------------------------|-----------------------------------------------------------------|
| `SCENARIO_SECRET_KEY`             | Geen (verplicht op de server)      | Sleutel voor sessiecookies. Vast houden, anders is iedereen na een herstart uitgelogd. |
| `SCENARIO_HTTPS`                  | Uit                                | Zet op `1` als de site via HTTPS draait. Cookies gaan dan alleen via HTTPS. |
| `SCENARIO_PROXY_HOPS`             | `0`                                | Aantal reverse proxy's voor de server. Bij `1` of hoger vertrouwt ScenarioDossier de X-Forwarded-headers. Laat op `0` zonder proxy. |
| `SCENARIO_HOST`                   | `127.0.0.1`                        | Adres waarop Waitress luistert.                                 |
| `SCENARIO_PORT`                   | `8080`                             | Poort waarop Waitress luistert.                                 |
| `SCENARIO_THREADS`                | `8`                                | Aantal gelijktijdige verzoeken.                                 |
| `SCENARIO_EXPORT_RETENTION_HOURS` | `24`                               | Na hoeveel uur een gemaakt dossier van de server wordt verwijderd. |
| `SCENARIO_BASEMAP_DIR`            | `basiskaart/` in de projectmap     | Map met de ingebouwde basiskaart. Zonder kaartbestanden wordt de openbare ondergrond gebruikt. |
| `OPENMAPTILES_STYLE_URL`          | Leeg                               | Alleen nodig voor een externe kaartserver. Gaat dan voor de ingebouwde basiskaart. |
| `FALLBACK_TILE_URL`               | BRT-Achtergrondkaart van PDOK      | Openbare XYZ-tegelbron als terugvaloptie. Leeg maken zet de terugvaloptie uit. |
| `FALLBACK_TILE_ATTRIBUTION`       | `Kaartgegevens © Kadaster, ...`    | Bronvermelding bij de openbare ondergrond.                      |

Vaste instellingen in `config.py`: uploads tot 200 MB (`MAX_CONTENT_LENGTH`), een app-sessie van 30 minuten
(`AUTH_SESSION_LIFETIME`) en de map `exports/` voor gemaakte dossiers (`EXPORT_DIR`).

## Gemaakte dossiers

- **Opruimen (Trello #118).** Bij het starten en na elke export verwijdert ScenarioDossier dossiers die ouder zijn dan
  `SCENARIO_EXPORT_RETENTION_HOURS`. Achtergebleven tijdelijke mappen van een mislukte export (`.scenario-dossier-*`)
  worden na minstens een uur ook verwijderd. Andere bestanden in `exports/` blijven staan.
- **Downloaden (Trello #119).** Een dossier kan alleen worden gedownload in de browsersessie waarin het is gemaakt.
  Een andere sessie krijgt "Niet gevonden". De bestandsnaam bevat een willekeurig deel en is niet te raden.
- Gebruikers moeten hun dossier dus direct downloaden en zelf op de afgesproken plek bewaren. ScenarioDossier is geen
  archief.

## Capaciteit

Reken op ongeveer 2 GB werkgeheugen en 10 GB opslag. De metingen en de onderbouwing staan in
`docs/ONDERZOEK_OPSLAG_GEHEUGEN.md` (Trello #121).

## Aandachtspunten voor de server

1. **Uploadlimiet.** Zet de limiet van de reverse proxy op minstens 200 MB, gelijk aan `MAX_CONTENT_LENGTH`.
2. **Time-out.** Een dossier van een groot project kan minuten duren. Zet de time-out van de proxy daarop.
3. **Netwerk.** De server moet Tygron (`engine.tygron.com` of de eigen Tygron-URL) kunnen bereiken. De browsers van
   gebruikers halen de kaarttegels bij ScenarioDossier zelf op. Alleen zonder basiskaart gaat dat naar PDOK.
4. **Herstart.** Na een herstart zijn alle gebruikers uitgelogd en kunnen ze eerder gemaakte dossiers niet meer
   downloaden. Plan een herstart buiten werktijd.
5. **Niet getest op een echte server.** De productiestart is op 29 november 2026 getest op een ontwikkelcomputer
   (macOS). Installatie op de server van de provincie en de proxy-instellingen zijn nog niet getest.

## Een dossier controleren op de server

Naast **Dossier controleren** in de applicatie kan de beheerder een uitgepakt dossier ook vanaf de opdrachtregel
controleren, vanuit de projectmap:

```bash
python3 -m scenario_dossier.validation /pad/naar/uitgepakt-dossier
```

## Basiskaart

De basiskaart zit in het project, in de map `basiskaart/`, en ScenarioDossier serveert die zelf (Trello #120). De
beheerder hoeft hier niets voor te doen: geen Docker, geen OpenMapTiles en geen aparte kaartserver.

- Ontbreekt de map of is die leeg, dan gebruikt de kaart de openbare BRT-Achtergrondkaart van PDOK.
- Een andere kaartmap instellen kan met `SCENARIO_BASEMAP_DIR`. Een externe kaartserver kan met
  `OPENMAPTILES_STYLE_URL`, maar dat is niet nodig.
- Een nieuwe tegelset maken, bijvoorbeeld voor de hele provincie, doet een ontwikkelaar eenmalig op de eigen computer.
  Zie `basiskaart/README.md`.
