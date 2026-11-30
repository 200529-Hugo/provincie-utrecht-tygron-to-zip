# Onderzoek: overlays als rasterlaag in het GeoPackage

Trello #113. Aanleiding: het testverslag van Hans van den Bosch (coördinerend GIS-specialist). Hij verwacht de
Tygron-overlays als rasterlaag in `gis/scenario.gpkg`, met legenda, in plaats van als losse GeoTIFF-bestanden.

## Vraag

Kan ScenarioDossier een overlay als rasterlaag in het GeoPackage opnemen, wat kost dat aan bestandsgrootte, en is het
verstandig om dat in te voeren?

## Hoe kan het

Een GeoPackage kent twee manieren om rasters op te slaan:

| Manier                                         | Wat er wordt opgeslagen                         | Geschikt voor analyse              |
|------------------------------------------------|-------------------------------------------------|------------------------------------|
| Tiles (`gpkg_tile_matrix`, PNG of JPEG)        | Een plaatje met kleuren                         | Nee, de meetwaarden gaan verloren  |
| 2D Gridded Coverage-extensie (TIFF-tiles)      | De meetwaarden zelf, bijvoorbeeld 36,29 °C      | Ja                                 |

Hans wil analyseren in QGIS, dus alleen de tweede manier past. Die extensie schrijven we niet zelf: GDAL doet dat
met `gdal_translate -of GPKG ... -co APPEND_SUBDATASET=YES -co RASTER_TABLE=overlay_<id>`.

## Proef

Uitgevoerd op 29 november 2026 met GDAL 3.13.3 en QGIS 3.44.14 uit de QGIS-installatie op macOS.

1. Een demodossier geëxporteerd in RD New (EPSG:28992), met een test-GeoTIFF als overlay `overlay_11`.
2. Twee synthetische Float32-rasters in RD New toegevoegd aan een kopie van `gis/scenario.gpkg`: 40 × 40 cellen en
   1000 × 1000 cellen van 2 m (2 × 2 km).
3. In headless QGIS het raster uit het GeoPackage en de GeoTIFF op vier punten vergeleken.
4. Het dossier met het uitgebreide GeoPackage opnieuw door de pakketvalidator gehaald.

### Resultaten

| Raster      | GeoTIFF (DEFLATE) | GeoPackage zonder raster | GeoPackage met raster | Toename GeoPackage |
|-------------|-------------------|--------------------------|-----------------------|--------------------|
| 40 × 40     | 6,8 kB            | 61,4 kB                  | 127,0 kB              | +65,5 kB           |
| 1000 × 1000 | 3,41 MB           | 61,4 kB                  | 4,36 MB               | +4,30 MB           |

- QGIS opent de rasterlaag `overlay_11` uit het GeoPackage in EPSG:28992, 1000 × 1000 cellen.
- De waarden zijn gelijk aan de GeoTIFF op alle vier gecontroleerde punten (0 afwijkingen).
- De pakketvalidator keurt het dossier goed: 21 van 21 controles. De nieuwe tabel heeft het type
  `2d-gridded-coverage` en stoort de controles op de vectorlagen niet.
- Een raster in het GeoPackage is ongeveer 26 % groter dan dezelfde GeoTIFF met DEFLATE-compressie. Bij een klein
  raster is de extra ruimte relatief veel groter, door de vaste tilegrootte van 256 × 256 cellen.

## Afweging

- **Voor:** één bestand voor alle GIS-gegevens. Dat vroeg Hans.
- **Tegen: een nieuwe afhankelijkheid.** ScenarioDossier gebruikt nu alleen Flask, Jinja2 en pyproj. GDAL is
  zwaar en lastig te installeren met pip, vooral op Windows. Dat botst met het installatiehandboek (#83).
- **Tegen: dubbele opslag.** Als we de GeoTIFF ook houden, staat elke overlay twee keer in het dossier. Dat is precies
  de les uit Hackathon 6 (zie `docs/HACKATHON6_TOEPASSING.md`).
- **Al opgelost via #114:** naast elke GeoTIFF staat nu een `.qml`-bestand. QGIS opent de overlay daardoor direct
  met een kleurenschaal en legenda. Het belangrijkste ongemak van losse rasters is daarmee kleiner.

## Advies

Nu **niet** invoeren in de applicatie. De losse GeoTIFF met `.qml`-opmaak blijft de standaard.

Wel invoeren als de opdrachtgever één GIS-bestand belangrijker vindt dan een lichte installatie. Doe het dan zo:

1. Het raster alleen in het GeoPackage, niet ook als GeoTIFF, om dubbele opslag te voorkomen.
2. GDAL als optionele afhankelijkheid: zonder GDAL valt de export terug op GeoTIFF met `.qml`.
3. Eerst een echte Tygron-overlay gebruiken in plaats van een synthetisch raster. Deze proef gebruikte geen echte
   Tygron-GeoTIFF.

Vraag voor de opdrachtgever en Hans: is één bestand belangrijk genoeg om GDAL als afhankelijkheid toe te voegen?

## Beperkingen van de proef

- De rasters waren synthetisch. Echte Tygron-overlays kunnen een ander gegevenstype, nodata-waarde of CRS hebben.
- De proef draaide alleen op macOS. Het installeren van GDAL op Windows is niet getest.
- De legenda in een GeoPackage-raster (opmaak in `layer_styles`) is niet getest. De `.qml`-oplossing uit #114 wel.
