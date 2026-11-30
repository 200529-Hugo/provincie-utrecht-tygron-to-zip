# Een ScenarioDossier openen en gebruiken in QGIS

Trello #115. Aanleiding: Hans van den Bosch (coördinerend GIS-specialist) vroeg om een uitgebreidere handleiding,
zodat gebruikers de gegevens sneller kunnen interpreteren.

Deze instructie is getest met QGIS 3.44 op 29 november 2026, met een demodossier in RD New (EPSG:28992). De
afbeeldingen zijn door QGIS zelf gemaakt van dat dossier. De schermen en menunamen van QGIS zijn niet als
schermafbeelding opgenomen. Menunamen staan in het Engels. In een Nederlandstalige QGIS kunnen ze iets anders heten.

## 1. Wat zit er in het dossier

Pak het ZIP-bestand uit naar een eigen map. Verander niets aan de mappen of bestandsnamen, want het SHA-256-manifest
controleert elk bestand.

| Map of bestand          | Wat het is                                                        | Gebruik in QGIS                     |
|-------------------------|-------------------------------------------------------------------|-------------------------------------|
| `gis/scenario.gpkg`     | Alle onderdelen in één GeoPackage, in het gekozen CRS              | **Begin hier**                      |
| `gis/*.geojson`         | Dezelfde ruimtelijke objecten, altijd in WGS 84                    | Alleen als je geen GeoPackage wilt  |
| `rasters/*.tif`         | Een overlay uit Tygron als raster, met de meetwaarden              | Als rasterlaag                      |
| `rasters/*.qml`         | De kleurenschaal bij het raster met dezelfde naam                  | Laadt automatisch                   |
| `tabellen/*.csv`        | Alle records als tabel                                             | Niet nodig, staat ook in de GeoPackage |
| `rapport/dossierrapport.html` | Leesbaar overzicht van het dossier                           | Open in een browser                 |
| `metadata/`             | Dossiergegevens, validatierapport en manifest                      | Ter controle                        |
| `README.txt`            | Korte uitleg, met het bron-CRS en het CRS van de GeoPackage        | Lees eerst                          |

## 2. Het project voorbereiden

1. Start QGIS en maak een nieuw, leeg project.
2. Kijk in `README.txt` welk CRS de GeoPackage heeft (regel **GeoPackage:**).
3. Zet het project-CRS gelijk. Klik rechtsonder op de CRS-knop en kies bijvoorbeeld **Amersfoort / RD New (EPSG:28992)**.
   QGIS rekent lagen in een ander CRS automatisch om, maar met hetzelfde CRS kloppen afstanden en oppervlaktes direct.

## 3. De GeoPackage openen

1. Open het paneel **Browser**. Ga naar de uitgepakte map en vouw `gis/scenario.gpkg` uit.
2. Sleep `measures` en `alerts` naar de kaart. Dit zijn altijd kaartlagen.
3. Sleep `overlays` en `indicators` er ook in als je ze wilt bekijken. Dit zijn tabellen zonder geometrie, ze staan
   alleen in het lagenpaneel.
4. Sleep `layer_styles` **niet** naar de kaart. Die tabel bevat de opmaak die QGIS zelf gebruikt.

Je kunt ook kiezen voor **Layer > Add Layer > Add Vector Layer** en `scenario.gpkg` selecteren. QGIS vraagt dan welke lagen je wilt toevoegen.

Bevat een laag vlakken, lijnen én punten, dan kan QGIS vragen welk type je wilt laden. Kies dan alle typen.

### De opmaak

De lagen openen direct met de kleuren van de kaart in ScenarioDossier:

| Laag       | Vlakken                   | Lijnen                  | Punten                 |
|------------|---------------------------|-------------------------|------------------------|
| `measures` | Lichtrood, rode rand      | Donkergrijs             | Donkergrijze stip      |
| `alerts`   | Geel, rode rand           | Rood, gestreept         | Rode stip, witte rand  |

![measures en alerts in QGIS met de standaardopmaak](afbeeldingen/qgis/qgis-measures-alerts.png)

Wil je een andere opmaak? Pas die aan in je eigen QGIS-project en sla het project op buiten de dossiermap. Kies
**niet** voor *Save Style > In Datasource Database*, want dan wijzig je de GeoPackage en klopt het manifest niet meer.

## 4. De attributen lezen

Klik met de rechtermuisknop op een laag en kies **Open Attribute Table**. Elke laag heeft
dezelfde vaste kolommen, gevolgd door de eigen eigenschappen uit Tygron.

| Kolom          | Inhoud                                                                  |
|----------------|-------------------------------------------------------------------------|
| `item_id`      | ID in Tygron                                                            |
| `name`         | Naam                                                                    |
| `status`       | Status, of bij een alert de ernst als er geen status is                 |
| `value`, `unit`| Waarde en eenheid, vooral bij indicatoren                               |
| `description`  | Toelichting of waarschuwingstekst                                       |
| `source_json`  | Alle oorspronkelijke eigenschappen uit Tygron als tekst                 |
| overige        | Eén kolom per Tygron-eigenschap, bijvoorbeeld `cost`, `severity` of `target` |

Voorbeeld uit het demodossier, laag `measures`:

| item_id | name                  | status             | cost      |
|---------|-----------------------|--------------------|-----------|
| 31      | Parklint langs kanaal | voorkeursmaatregel | 3200000.0 |
| 32      | Doorfietsroute        | voorkeursmaatregel | 1450000.0 |

Getallen zoals `cost`, `minvalue` en `target` zijn echte getallen. Je kunt er dus op filteren, sorteren en mee
rekenen, bijvoorbeeld in de **Field Calculator** of het **Statistics Panel**.

Een alert zonder locatie staat wel in de attributentabel, maar niet op de kaart. Het veld `geom` is dan leeg.

## 5. De rasters openen

Rasters zitten alleen in een dossier van een live Tygron-project. Een demodossier heeft geen rasters.

1. Ga in het paneel **Browser** naar de map `rasters`.
2. Sleep een `.tif`-bestand naar de kaart, bijvoorbeeld `overlay_11_hittestress-gevoelstemperatuur.tif`.
3. QGIS leest het `.qml`-bestand met dezelfde naam automatisch. Het raster krijgt een kleurenschaal van licht (laag)
   naar donkerrood (hoog), met de waarden uit de Tygron-legenda.
4. Zet het raster in het lagenpaneel onder `measures` en `alerts`, zodat de objecten zichtbaar blijven.

![Een overlay als raster onder de measures en alerts](afbeeldingen/qgis/qgis-overlay-raster.png)

De meetwaarde op een plek lees je af met **Identify Features**: klik op het raster. De
eenheid staat in de laag `overlays`, kolom `unit`.

Elk raster houdt het CRS dat Tygron heeft geleverd. QGIS rekent het automatisch om naar het project-CRS.

## 6. Controleren of alles klopt

1. Vergelijk het aantal objecten per laag met `metadata/validatierapport.json` of met het dossierrapport. Klik met de
   rechtermuisknop op een laag en kies **Show Feature Count**.
2. Controleer of de objecten op de goede plek liggen. Voeg een achtergrondkaart toe, bijvoorbeeld de
   BRT-Achtergrondkaart van PDOK via **Layer > Add Layer > Add WMS/WMTS Layer**.
3. Controleer of het dossier ongewijzigd is via **Dossier controleren** in ScenarioDossier. Upload daarvoor het
   oorspronkelijke ZIP-bestand, niet de uitgepakte map.

## 7. Veelvoorkomende problemen

| Probleem                                      | Oorzaak                                                    | Oplossing                                                     |
|-----------------------------------------------|------------------------------------------------------------|---------------------------------------------------------------|
| Lagen hebben willekeurige kleuren             | De opmaak is niet geladen, bijvoorbeeld bij een oud dossier | Oude dossiers (van vóór Sprint 5) hebben geen `layer_styles`. Stel de opmaak zelf in. |
| Raster is grijs                               | Het `.qml`-bestand staat niet naast het `.tif`-bestand      | Zet beide bestanden in dezelfde map met dezelfde naam.         |
| Lagen liggen niet over elkaar                 | Een laag heeft geen of een verkeerd CRS                     | Controleer het CRS via **Properties > Source**. De GeoPackage heeft altijd een CRS. |
| `alerts` is leeg op de kaart                  | De alerts hebben geen locatie in Tygron                     | Bekijk ze in de attributentabel.                              |
| Manifestcontrole mislukt na werken in QGIS    | Er is iets in de dossiermap opgeslagen                      | Werk met een kopie, of pak het oorspronkelijke ZIP-bestand opnieuw uit. |

## Nog niet gedaan

- Iemand buiten het team heeft deze instructie nog niet zonder hulp gevolgd (Definition of Done van #115).
- Er zijn geen schermafbeeldingen van de QGIS-menu's opgenomen.
- De instructie is niet getest met een dossier van een live Tygron-project.
