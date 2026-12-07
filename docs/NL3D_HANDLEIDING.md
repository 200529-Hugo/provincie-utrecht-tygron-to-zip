# Een ScenarioDossier bekijken in NL3D

Trello #116. Aanleiding: Hans van den Bosch (coördinerend GIS-specialist) vroeg om een handleiding voor het openen en
gebruiken van een dossier in NL3D.

**Status: getest.** De stappen komen uit de officiële documentatie en uit proeven op 29 november en 7 december 2026.
Op 7 december is bevestigd dat de measures op de goede plek liggen en dat NL3D hun eigenschappen toont
(zie [Proef](#proef)).

## Wat is NL3D

NL3D is de 3D-viewer van Netherlands3D, een open-source digital twin. Partners zijn onder meer Gemeente Amsterdam,
Gemeente Utrecht, Provincie Flevoland en Provincie Utrecht. De viewer is de opvolger van 3D Amsterdam en 3D Utrecht.

- Viewer: <https://netherlands3d.eu/twin/> (het tabblad heet "NL3D")
- Handleiding van de viewer: <https://netherlands3d.eu/docs/handleiding/3D-viewer/>
- Broncode: <https://github.com/Netherlands3D>

Niet te verwarren met 3DNL (een commerciële viewer van Cyclomedia) of met het ondergrondmodel NL3D van TNO.

## Welke dossierbestanden passen

NL3D kan vanaf je computer .OBJ, .CSV, .JSON, .GEOJSON en .GLB inlezen
([Lagen toevoegen](https://netherlands3d.eu/docs/handleiding/lagen-toevoegen/)). Via een link kan het WFS, WMS, GeoJSON
en 3D Tiles laden.

| Dossierbestand                 | In NL3D?                 | Toelichting                                                                 |
|--------------------------------|--------------------------|-----------------------------------------------------------------------------|
| `gis/measures.geojson`         | Ja                       | Vlakken, lijnen en punten in WGS 84. Dat is het standaard-CRS van GeoJSON.  |
| `gis/alerts.geojson`           | Ja                       | Alleen alerts met een locatie staan in dit bestand.                         |
| `gis/scenario.gpkg`            | Nee                      | GeoPackage wordt niet ondersteund. Gebruik de GeoJSON-bestanden.            |
| `rasters/*.tif`                | Nee                      | GeoTIFF wordt niet ondersteund. Alleen via een WMS-server, zie hieronder.   |
| `tabellen/*.csv`               | Niet zinvol              | CSV in NL3D is bedoeld om gebouwen te kleuren op BAG-ID. De dossiertabellen hebben geen BAG-ID. |
| `rapport/dossierrapport.html`  | Nee                      | Open het rapport naast de viewer in een browser.                            |

De GeoJSON-bestanden in het dossier volgen RFC 7946 (lengtegraad, breedtegraad, zonder `crs`-veld). Volgens de
[GeoJSON-documentatie van Netherlands3D](https://netherlands3d.eu/docs/developers/features/geojson/) leest NL3D
Point, LineString en Polygon en hun Multi-varianten.

## Stappen

### 1. Dossier voorbereiden

1. Pak het ZIP-bestand uit.
2. Zoek in de map `gis/` de bestanden `measures.geojson` en `alerts.geojson`. Heeft het dossier geen
   `alerts.geojson`, dan hebben de alerts geen locatie.

### 2. Bestanden laden

1. Open <https://netherlands3d.eu/twin/> in een recente browser. Het laden van de 3D-wereld duurt even.
2. Sleep `measures.geojson` vanuit de Verkenner of Finder in het viewervenster. Doe dit **per bestand**: NL3D leest
   maar één bestand tegelijk.
3. Herhaal dit voor `alerts.geojson`.
4. Open het **Lagenpaneel** (tweede knop links). Elk bestand staat bovenaan als eigen laag, bijvoorbeeld
   `measures.geojson`.

Het kan ook zonder slepen: klik links op **Voeg toe** (plusteken) en kies in het paneel **Importeren** de optie
**Uploaden vanaf deze computer**. Deze optie is getest in versie 1.0.875; in versie 1.0.756 was ze niet te vinden.
Na het laden meldt NL3D rechtsboven dat het bestand is toegevoegd.

### 3. Naar het projectgebied gaan

1. Klik links op **Zoek een locatie** (vergrootglas).
2. Typ een adres, of vul de RD-coördinaten **X** en **Y** in. De RD-coördinaten van een object staan in de
   GeoPackage of zijn met QGIS af te lezen.
3. Let op: de invoervelden reageren soms pas na een tweede klik. Controleer of de waarde in het juiste veld staat.
4. De coördinaten zijn de positie van de camera, die schuin naar het noorden kijkt. Vul voor **Y** ongeveer 500 meter
   minder in dan de Y van het object; dan ligt het object midden in beeld.
5. Zet in het Lagenpaneel de laag **Gebouwen** uit (oogje) als gebouwen de objecten op het maaiveld verbergen.

![measures.geojson in NL3D bij het Merwedekanaal, met de laag Gebouwen uit](afbeeldingen/nl3d/nl3d-measures-ligging.jpg)

### Objectinformatie bekijken

Klik op een object in de 3D-wereld. Het object wordt blauw gemarkeerd en het paneel **Eigenschappen** toont onder
**Overige informatie** de velden uit het GeoJSON-bestand, zoals `id`, `name`, `status` en `cost`. Scroll in het paneel
om alle velden te zien.

![Eigenschappen van een geselecteerde maatregel in NL3D](afbeeldingen/nl3d/nl3d-objectinformatie.jpg)

### 4. Opmaak aanpassen

1. Klik in het Lagenpaneel op het instellingenicoon naast de laag. Het paneel **Eigenschappen** opent.
2. Kies het tabblad **Stijling**. NL3D legt GeoJSON op het maaiveld en geeft vlakken, lijnen en punten standaard een
   gele kleur.
3. Geef `measures` en `alerts` elk een eigen kleur, bijvoorbeeld rood voor measures en oranje voor alerts, zoals in
   ScenarioDossier.

### 5. Project opslaan

1. Kies linksboven in het hoofdmenu **Project opslaan > Bestand opslaan**. Je krijgt een `.nl3d`-bestand met de lagen,
   instellingen en locatie ([Project openen en opslaan](https://netherlands3d.eu/docs/handleiding/project-openen-opslaan/)).
2. Bewaar dat bestand **buiten** de dossiermap, anders klopt het manifest van het dossier niet meer.
3. Delen kan door het `.nl3d`-bestand door te sturen. Of de geïmporteerde GeoJSON-bestanden in het `.nl3d`-bestand
   zitten, is niet gedocumenteerd. Stuur de GeoJSON-bestanden voor de zekerheid mee.

## Overlays tonen

NL3D leest geen GeoTIFF. Een overlay kan alleen via een WMS-link: **Toevoegen vanaf link**, en dan de URL van een
WMS-laag. Daarvoor moet de organisatie het raster publiceren op een eigen kaartserver, zoals GeoServer. Dat valt
buiten ScenarioDossier. Zie [ONDERZOEK_RASTERS_GEOPACKAGE.md](ONDERZOEK_RASTERS_GEOPACKAGE.md) voor de rasters zelf.

Gebruik voor de meetwaarden van overlays en indicatoren het dossierrapport of QGIS
([QGIS_WERKINSTRUCTIE.md](QGIS_WERKINSTRUCTIE.md)).

## Proef

**29 november 2026, NL3D 1.0.756.** `measures.geojson` uit een demodossier (fictieve gegevens, zes objecten bij de
Croeselaan in Utrecht) is geladen door het slepen in de browser na te bootsen. De laag verscheen in het Lagenpaneel,
maar de objecten waren niet zichtbaar en de objectinformatie bleef leeg.

**7 december 2026, NL3D 1.0.875.** Hetzelfde bestand (demodossier in WGS 84, `gis/measures.geojson`) is geladen via
**Voeg toe > Uploaden vanaf deze computer**, met een echte bestandskeuze in Chrome.

- **Bevestigd:** de laag verschijnt in het Lagenpaneel en de objecten liggen op het maaiveld.
- **Bevestigd: ligging.** Met de camera op RD X 135657, Y 454600 liggen de vlakken *Parklint langs kanaal* en
  *Waterplein* tussen het Merwedekanaal en de Jaarbeurs, waar ze in ScenarioDossier en QGIS ook liggen. De Parklint
  sluit aan op het kanaal.
- **Bevestigd: objectinformatie.** Na een klik op de Parklint toont **Eigenschappen** `id` 31 en `name`
  *Parklint langs kanaal*, gelijk aan het bronbestand.
- De eerdere mislukking kwam waarschijnlijk door de nagebootste sleepactie en doordat de camera naar het noorden kijkt,
  zodat objecten onder de camerapositie buiten beeld vallen.

## Beperkingen

- `alerts.geojson` heeft hetzelfde formaat en is volgens dezelfde stappen te laden, maar is in deze proef niet apart
  geopend.
- De proef gebruikte demodata, geen dossier van een live Tygron-project.
- GeoPackage en GeoTIFF leest NL3D niet; zie de tabel bovenaan.
