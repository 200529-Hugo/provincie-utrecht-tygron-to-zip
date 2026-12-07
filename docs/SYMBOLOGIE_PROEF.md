# Symbologie en legenda uit Tygron in QGIS: proef

Trello: *Symbologie en legenda uit Tygron meeleveren*. Aanleiding: Hans van den Bosch (coördinerend GIS-specialist)
wil dat de opmaak uit Tygron niet verloren gaat in het dossier.

Uitgevoerd op 7 december 2026 met QGIS **3.44.14-Solothurn** op macOS, via PyQGIS met de echte GDAL- en
OGR-providers.

## Wat Tygron levert

Een Tygron-gridoverlay heeft een legenda: een lijst waarden met een bijschrift en een kleur. Een waarde tussen twee
legendawaarden krijgt een kleur die evenredig tussen beide kleuren ligt
([Grid Overlay, Legend](https://support.tygron.com/wiki/Grid_Overlay#Legend)). Tygron slaat een kleur op als één
ARGB-getal, bijvoorbeeld `-16777216` voor zwart ([Color](https://support.tygron.com/wiki/Color)). Measures en alerts
hebben in Tygron geen eigen legenda die via de API meekomt.

## Hoe het dossier dit meelevert

- **Overlays:** naast iedere GeoTIFF in `rasters/` staat een `.qml`-bestand met dezelfde naam. QGIS laadt dat
  automatisch. De kleurenschaal is `INTERPOLATED`, net als in Tygron, met per legendawaarde de Tygron-kleur en het
  bijschrift plus eenheid. Kleuren worden gelezen als Tygron-getal, `#rrggbb`, `[r, g, b]` of `{r, g, b}`; het
  bijschrift uit `label`, `caption` of `name`. Code: `scenario_dossier/exporting/styles.py`.
- **Measures en alerts:** de tabel `layer_styles` in `gis/scenario.gpkg` bevat een standaardopmaak die QGIS
  automatisch gebruikt, met aparte symbolen voor vlakken, lijnen en punten in de kleuren van de ScenarioDossier-kaart.

## Proef

Eén overlay *Hittestress proef* met een legenda in Tygron-kleurcodes (20 °C blauw, 30 °C geel, 40 °C rood) en een
GeoTIFF van 100 × 100 cellen in RD New met een verloop van 20 naar 40. Daarnaast de measures en alerts uit de demo.

| Controle                                       | Uitkomst                                                         |
|------------------------------------------------|------------------------------------------------------------------|
| Raster opent met de meegeleverde opmaak        | Ja, renderer `singlebandpseudocolor`, interpolerend               |
| Kleuren gelijk aan de Tygron-legenda           | Ja: `#3182bd`, `#fee08b`, `#d73027`                               |
| Legenda in QGIS gelijk aan de bijschriften     | Ja: *Geen hittestress °C*, *Matig °C*, *Sterk °C*                 |
| Measures en alerts openen met standaardopmaak  | Ja, regelgebaseerd met *Vlakken*, *Lijnen* en *Punten*            |
| Kaart rendert zonder fouten                    | Ja                                                               |
| Pakketvalidatie van het dossier                | Goedgekeurd, 26 van 26 controles                                 |

![Proef: overlay met Tygron-legenda onder de measures en alerts in QGIS](afbeeldingen/qgis/symbologie-proef.png)

## Wat wel en niet over te nemen is

| Opmaak                                                      | Overgenomen | Toelichting                                                                    |
|-------------------------------------------------------------|-------------|--------------------------------------------------------------------------------|
| Legendawaarden, kleuren en bijschriften van een gridoverlay | Ja          | Via de `.qml` naast de GeoTIFF                                                  |
| Interpolatie tussen legendawaarden                          | Ja          | Zelfde werking als in Tygron                                                   |
| Eenheid van de overlay                                      | Ja          | Achter ieder bijschrift                                                        |
| Doorzichtigheid (alfakanaal) van legendakleuren             | Nee         | De laag krijgt 80 % dekking, zodat de ondergrond zichtbaar blijft               |
| Overlay zonder legenda                                      | Deels       | Algemene kleurenschaal van minimum naar maximum                                |
| Stijlen `NEAREST`, `ARROW`, `COLOR` en `DIFFERENCE`         | Nee         | De `.qml` gebruikt altijd interpolatie; pijlen en verschillegenda's ontbreken    |
| Kleuren van measures en alerts uit Tygron                   | Nee         | Tygron levert die niet via de API; het dossier gebruikt de ScenarioDossier-kleuren |
| Legenda in een GeoPackage-raster                            | Nee         | Rasters zitten niet in het GeoPackage, zie [ONDERZOEK_RASTERS_GEOPACKAGE.md](ONDERZOEK_RASTERS_GEOPACKAGE.md) |

**Beperking:** de proef gebruikt een zelfgemaakte legenda in het Tygron-formaat, geen live Tygron-project. Of een live
overlay de legenda onder hetzelfde veld aanlevert, is niet met een echte sessie gecontroleerd. Ontbreekt de legenda,
dan valt de export terug op de algemene kleurenschaal en blijft het dossier geldig.

## Herhalen

Vanuit de projectmap, met de Python van QGIS voor stap 1 en 3 (voorbeeld voor macOS):

```bash
/Applications/QGIS.app/Contents/MacOS/python scripts/proef_symbologie.py raster output/symbologie/verloop.tif
.venv/bin/python scripts/proef_symbologie.py dossier output/symbologie/verloop.tif output/symbologie
unzip output/symbologie/symbologie-proef_*.zip -d output/symbologie/dossier
/Applications/QGIS.app/Contents/MacOS/python scripts/proef_symbologie.py controle output/symbologie/dossier --output output/symbologie/qgis
```

Stap 3 schrijft `symbologie-controle.json` en `kaart.png` naar `output/symbologie/qgis/`.
