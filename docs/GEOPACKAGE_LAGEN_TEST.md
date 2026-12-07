# GeoPackage-lagen: onderzoek en controle van #111

Uitgevoerd op 7 december 2026 naar aanleiding van het testverslag van Hans van den Bosch,
coördinerend GIS-specialist. De code is aangepast en offline gecontroleerd. De live acceptatieproef staat open:
er is geen aangemelde Tygron-sessie beschikbaar en de gebruiker heeft aangegeven nu niet te kunnen inloggen.
Hans' oorspronkelijke dossier is hier niet beschikbaar. De oorzaak in zijn specifieke project is daarom niet bevestigd.

## Oorzaak in de exportketen

In de code vóór commit `d5d51cc` werden waarschuwingen omgezet naar alerts zonder de geometrie van het bronobject
mee te nemen. Panels werden alleen als JSON opgevraagd. De GeoPackage-schrijver registreerde een component alleen
als kaartlaag als er minstens één geometrie aanwezig was. Daardoor kon `alerts` wel als attributentabel aanwezig
zijn, terwijl QGIS alleen `measures` als kaartlaag herkende.

Commit `d5d51cc` had al drie verbeteringen: geometrie van GeoJSON-waarschuwingen behouden, panels eerst als GeoJSON
in EPSG:4326 opvragen en `alerts` altijd als featuretable registreren. Bij deze controle bleken twee resterende
gevallen: waarschuwingen met `geometry` rechtstreeks in een JSON-record verloren hun locatie, en een panel met
onbruikbare of ontbrekende primaire geometrie gebruikte een alternatieve geldige locatie niet altijd. Beide gevallen
zijn nu hersteld. Er wordt geen locatie verzonnen voor alerts zonder bruikbare WGS 84-geometrie.

Overlays worden als JSON opgehaald. Zonder vectorgeometrie levert dat een attributentabel op. Rastergegevens worden
apart opgehaald via Tygrons [GeoTIFF-endpoint](https://support.tygron.com/wiki/Api_session_overlay).
De applicatie schrijft alleen vectortabellen en attributentabellen naar het GeoPackage en embedt geen rasters.
Dat verklaart waarom de losse overlayrasters niet in de lijst met GeoPackage-kaartlagen verschijnen.

## Keuze voor overlays

Een overlay met aangeleverde vectorgeometrie wordt al als featuretable geëxporteerd. Voor rasteroverlays blijft de
eerder vastgelegde keuze gelden: losse GeoTIFF met optionele QML-opmaak. Inbedden van meetwaarden als rasterlaag kan
technisch met GDAL, maar die afhankelijkheid is niet opgenomen in deze applicatie. Dit is een implementatiekeuze,
geen beperking van het GeoPackage-formaat. De installatie- en opslagafweging staat in
[ONDERZOEK_RASTERS_GEOPACKAGE.md](ONDERZOEK_RASTERS_GEOPACKAGE.md).

De verklaring staat nu ook in ieder nieuw dossier: per geselecteerde overlay zonder vectorgeometrie in
`metadata/exportlog.json` en `rapport/dossierrapport.html`, plus een algemene uitleg in `README.txt`. Overgeslagen
downloads door ontbrekende rasterondersteuning van de bron, uitgeschakelde rasterexport of ontbrekend ID worden
gemeld. Downloadfouten blijven expliciete waarschuwingen. Alleen geselecteerde overlays worden verwerkt.

## Uitgevoerde proeven

Python-tests: **119 geslaagd**. QGIS: **3.44.14-Solothurn**, geïnstalleerd op macOS. De QGIS-proeven hieronder gebruiken
de echte OGR- en GDAL-providers via PyQGIS, zonder grafische interface.

| Dossier | GeoPackage-CRS | Measures totaal / met geometrie | Alerts totaal / met geometrie | Pakketcontrole inclusief manifest |
|---|---|---|---|---|
| Demo Merwedekanaalzone | EPSG:4326 | 6 / 6 | 4 / 2 | 26/26 goedgekeurd |
| Demo Merwedekanaalzone | EPSG:28992 | 6 / 6 | 4 / 2 | 26/26 goedgekeurd |
| Gesimuleerde API met selectie | EPSG:4326 | 1 / 1 | 3 / 2 | 27/27 goedgekeurd |
| Gesimuleerde API met selectie | EPSG:28992 | 1 / 1 | 3 / 2 | 27/27 goedgekeurd |

De API-proef vervangt de netwerkantwoorden van `fetch_component` door expliciete testgegevens. Dit zijn geen live
projectgegevens. De selectie bevat twee overlays, waarvan één met vectorgeometrie. Een derde overlay en een vierde
alert zijn bewust niet geselecteerd en ontbreken in het dossier. Twee synthetische GeoTIFF-bestanden van 40 × 40
cellen in EPSG:28992 toetsen het openen van losse rasterlagen. Dit bewijst niets over echte Tygron-rasterdownloads.

PyQGIS controleerde laagvaliditeit, bron-ID's, aantallen, aanwezigheid en geldigheid van geometrie, geometrietype en
ligging na CRS-transformatie. De kaart is gerenderd zonder rendererfouten. Alle vier QGIS-projecten zijn opgeslagen
en opnieuw geopend; alle lagen bleven geldig. De opgeslagen projectbestanden en kaartafbeeldingen staan buiten de
dossiermap. De grafische QGIS-app is ook gestart, maar de automatische bediening kwam niet voorbij de
bestandskiezer. Er wordt daarom geen geslaagde proef via de QGIS-menu's geclaimd.

De eerste rasterproef liet zien dat GDAL tijdens het renderen een `.aux.xml`-statistiekbestand kan toevoegen.
Het controlescript zet daarom voor zijn eigen proces `GDAL_PAM_ENABLED=NO`. De controle is daarna herhaald en het
manifest van de uitgepakte dossiers opnieuw gevalideerd. Voor gewoon gebruik in QGIS blijft een werkkopie aanbevolen.

Negatieve regressietests verwijderen alertgeometrie, zetten de alertlaag om naar een attributentabel, verwijderen
GeoJSON of maken de FeatureCollection leeg. Alle vier worden afgekeurd. De pakketvalidator vergelijkt nu ook de
ruimtelijke aantallen met de bronrecords; alleen gelijke totale recordaantallen zijn niet meer voldoende.

Lokale bewijsbestanden staan in `output/geopackage-lagen/`: `tests.txt`, de vier ZIP-dossiers, de vier
`validatie*.json`-rapporten en de mappen `qgis-*` met `qgis-controle.json`, `controle.qgz` en `kaart.png`.
Deze uitvoermap staat buiten Git.

## Herhalen

Voer vanuit de projectmap de regressietests uit:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Maak een dossier via de demonstratie en pak de ZIP uit. Controleer het met de bestaande pakketvalidator en met de
Python uit QGIS. Voorbeeld op deze macOS-installatie:

```bash
.venv/bin/python -m scenario_dossier.validation output/geopackage-lagen/demo-28992
/Applications/QGIS.app/Contents/MacOS/python scripts/controle_qgis_lagen.py \
  output/geopackage-lagen/demo-28992 --output output/geopackage-lagen/qgis-herhaling
```

Het QGIS-script accepteert ook een later gemaakt live dossier. Bewaar `--output` buiten het dossier om het manifest
te behouden. De precieze coördinaattransformatie hangt af van de lokale PROJ-installatie. De vergelijking gebruikt
0,1 m tolerantie voor RD New en 0,00000001 graad voor WGS 84.

## Nog nodig voor volledige acceptatie

- Een live project met locatiegebonden alerts en geselecteerde overlays exporteren, inclusief de oorspronkelijke
  Tygron-aantallen en een controle van de daadwerkelijke rasterdownloads.
- Het dossier in de beheerde QGIS-interface openen, locaties inhoudelijk vergelijken met Tygron en de
  [acceptatiechecklist](ACCEPTATIETEST.md) laten aftekenen.

Dit werkitem kan dus nog niet volledig als geaccepteerd worden afgevinkt. Alerts zijn technisch verwerkt en getest;
de uitzondering voor rasteroverlays is vastgelegd, ook in het dossier zelf.
