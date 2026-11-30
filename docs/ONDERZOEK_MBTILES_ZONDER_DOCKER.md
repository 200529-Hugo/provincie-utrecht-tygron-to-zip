# Onderzoek: de MBTiles-basiskaart gebruiken zonder Docker

Trello #120. Vraag van Hugo: kan ScenarioDossier het hele MBTiles-bestand inladen zonder dat OpenMapTiles
(TileServer GL) in Docker draait? Aanleiding: ScenarioDossier komt op een server van de Provincie Utrecht, waar Docker
mogelijk niet beschikbaar of gewenst is.

**Uitgevoerd op 29 november 2026.** Na overleg met Hans van den Bosch ("niet te complex maken") zit de basiskaart nu
in het project, in de map `basiskaart/`, en serveert ScenarioDossier die zelf. Zie `basiskaart/README.md`. Dit is
optie C hieronder, met kleinere lettertypen (3 MB in plaats van 111 MB).

**Antwoord: ja.** In een proef op 29 november 2026 toonde ScenarioDossier de volledige basiskaart, met straatnamen en
iconen, uit hetzelfde MBTiles-bestand zonder Docker. Er was geen extra software nodig, alleen Python en Flask.

## Wat TileServer GL nu doet

In de huidige opzet (zie `docs/BEHEER.md`) draait `maptiler/tileserver-gl` in Docker op poort 8081. De browser haalt
daar vier soorten bestanden op:

| Onderdeel   | Bron op schijf (map `openmaptiles/`)       | Grootte | Wat TileServer GL ermee doet                         |
|-------------|--------------------------------------------|---------|------------------------------------------------------|
| Tegels      | `data/tiles.mbtiles` (SQLite)              | 61 MB   | Leest per verzoek één tegel uit de tabel `tiles`      |
| Stijl       | `build/style/style.json`                   | 0,3 MB  | Vervangt `mbtiles://`-adressen door eigen URL's      |
| Lettertypen | `data/fonts/` (10 lettertypen, PBF)        | 111 MB  | Voegt lettertypen samen per `text-font`-combinatie   |
| Sprites     | `build/style/sprite*.json` en `.png`       | 1,3 MB  | Geeft de bestanden ongewijzigd door                  |

Bijzonderheden van het MBTiles-bestand:

- De tegels zijn met gzip ingepakte vectortegels (`format: pbf`). De browser moet de header `Content-Encoding: gzip`
  krijgen.
- Rijen zijn genummerd van onder naar boven (TMS). Een webkaart nummert van boven naar onder (XYZ). Omrekenen:
  `tms_y = 2^z - 1 - y`.
- Het bestand bevat 681 tegels (zoom 0 tot 14) voor het gebied 4,25 tot 5,26 °O en 52,02 tot 52,14 °N. **Dat is niet
  de hele provincie.** Zie [Dekking](#dekking).

Docker is dus niet nodig voor de gegevens zelf. Alles staat al als gewone bestanden op schijf.

## Opties

| Optie | Hoe | Voordelen | Nadelen |
|-------|-----|-----------|---------|
| A. TileServer GL in Docker (nu) | `make start-tileserver` | Werkt al, onderhouden door MapTiler | Docker nodig op de server. Tweede dienst en tweede poort. Stijl-URL moet voor gebruikers bereikbaar zijn |
| B. TileServer GL zonder Docker | npm-pakket `tileserver-gl-light` met Node.js | Zelfde software als nu | Node.js nodig op de server. Niet getest |
| C. ScenarioDossier serveert zelf | Vier eenvoudige routes in Flask, met `sqlite3` uit Python | Geen extra software of dienst. Zelfde adres als de app, dus geen CORS en geen tweede poort. Getest | Het team onderhoudt de code. Lettertypen (111 MB) moeten mee op de server |
| D. PMTiles | MBTiles omzetten naar één `.pmtiles`-bestand. De browser leest het met de JavaScript-bibliotheek `pmtiles` | Eén statisch bestand, werkt via elke webserver | Extra omzetstap en JavaScript-bibliotheek. Niet getest |
| E. Alleen de openbare ondergrond | BRT-Achtergrondkaart van PDOK (zit er al in, #108) | Geen beheer | Afhankelijk van PDOK, rasterkaart, minder scherp |

## Proef met optie C

Script: [`scripts/proef_mbtiles_server.py`](../scripts/proef_mbtiles_server.py), 90 regels. Het doet hetzelfde als
TileServer GL:

- `/style.json`: de bestaande stijl, met eigen adressen voor tegels, lettertypen en sprites.
- `/tiles.json`: TileJSON met de `bounds` uit het MBTiles-bestand. ScenarioDossier gebruikt die om te melden of de
  kaart het projectgebied dekt.
- `/tiles/{z}/{x}/{y}.pbf`: één tegel uit SQLite, met de omrekening van TMS naar XYZ en `Content-Encoding: gzip`.
- `/fonts/{fontstack}/{range}.pbf`: de bestanden van elk lettertype achter elkaar geplakt. Een glyph-PBF is een
  herhaald protobuf-veld, dus samenvoegen kan door de bestanden achter elkaar te zetten.
- `/sprite.json`, `/sprite.png` en de `@2x`-varianten.

### Uitvoering en resultaten

1. Proefserver gestart op poort 8092 met de bestaande map `openmaptiles/`.
2. ScenarioDossier gestart met `OPENMAPTILES_STYLE_URL=http://127.0.0.1:8092/style.json` en zonder PDOK-terugvaloptie.
3. Het demoproject Merwedekanaalzone geopend in Chrome.

| Controle                                         | Resultaat                                                   |
|--------------------------------------------------|-------------------------------------------------------------|
| Status boven de kaart                            | **OpenMapTiles actief**                                     |
| Basiskaart met straatnamen en iconen             | Ja, onder meer "Utrecht Centraal", "CS Jaarbeursplein" en "Graadt van Roggenweg" |
| Tegel 14/8424/5405 vergeleken met TileServer GL  | Na uitpakken byte-voor-byte gelijk (387 kB)                 |
| Antwoordtijd van die tegel                       | 3 ms                                                        |
| Verzoeken naar Docker (poort 8081) of PDOK       | Geen                                                        |

## Dekking

Het huidige `tiles.mbtiles` dekt een smalle strook van 52,02 tot 52,14 °N. De provincie Utrecht loopt ongeveer van
51,85 tot 52,30 °N en van 4,8 tot 5,65 °O. De drie demoprojecten liggen binnen de strook. Voor projecten daarbuiten, zoals in
Amersfoort (ongeveer 52,16 °N en 5,39 °O) of Rhenen (ongeveer 51,96 °N), meldt ScenarioDossier
**Basiskaart dekt gebied niet**. Dat staat los van Docker. Voor de hele provincie moet een nieuw
MBTiles-bestand worden gemaakt (stappen in `docs/BEHEER.md`). Reken dan op een groter bestand dan 61 MB.

## Advies

Kies **optie C**: laat ScenarioDossier de basiskaart zelf serveren als er een MBTiles-bestand is ingesteld.

- Er is geen Docker en geen extra dienst nodig op de server van de provincie.
- De kaart komt van hetzelfde adres als de applicatie. Het probleem uit `docs/BEHEER.md`, dat `127.0.0.1:8081` alleen
  op de server zelf werkt, verdwijnt.
- De code is klein en de proef laat zien dat het werkt.

Voorstel voor de uitwerking (nieuw ticket):

1. Een instelling `SCENARIO_MBTILES_DIR` die naar een map met `tiles.mbtiles`, `style.json`, `sprite*` en `fonts/` wijst.
2. De vier routes uit de proef in ScenarioDossier, onder `/basiskaart/`, met tests.
3. Als de instelling leeg is, blijft alles werken zoals nu: `OPENMAPTILES_STYLE_URL`, anders de PDOK-ondergrond.
4. Een nieuw MBTiles-bestand voor de hele provincie.
5. Alleen de lettertypen meeleveren die de stijl gebruikt. Dat zijn ze nu allemaal (10), maar een eenvoudigere stijl
   kan de 111 MB flink verkleinen.

## Beperkingen van de proef

- Getest op een ontwikkelcomputer (macOS) met de Flask-ontwikkelserver, niet op de server van de provincie of onder
  Waitress.
- Niet getest met veel gelijktijdige gebruikers. Elke kaartbeweging vraagt tientallen tegels op.
- De proef heeft een CORS-header nodig, omdat de kaart op een andere poort draaide. In ScenarioDossier zelf is die
  header niet nodig.
- Opties B en D zijn niet getest.
