# Werkinstructie ScenarioDossier

```mermaid
flowchart LR
    A["1. Bron selecteren"] --> B["2. Scenario controleren"]
    B --> C["3. Dossier maken"]
    C --> D["Openen in QGIS of ArcGIS"]
    C --> E["Overdragen aan archief of DMS"]
```

## 1. Een dossier maken

Open ScenarioDossier in de browser via de link die je van de provincie hebt gekregen. Je hoeft niets te installeren.

### Inloggen en projecten

1. Vul je Tygron-gebruikersnaam en wachtwoord in en kies **Inloggen**. Je kunt ook een bestaande login key gebruiken. Neem bij tweestapsverificatie contact op met Tygron Support over API-toegang.
2. Onder **Verbindingsinstellingen** kun je de Tygron-URL en het domein aanpassen. Een leeg domein wordt uit het account gelezen.
3. Zoek je project op naam in **Projecten** en selecteer de rij.
4. Projectselectie opent direct **stap 3: Kaart en selectie**. Vervolg met stappen 4–8 hieronder. Na export verschijnt **stap 4: Succes** met de download. Alleen de actieve projectversie wordt geopend; de tijdelijke sessie sluit na controle en export.
5. Kies **Uitloggen** als je klaar bent. De app-sessie verloopt na 30 minuten en na een serverherstart moet je opnieuw inloggen.

**NL / EN** in de header wisselt de taal. De voorkeur blijft bewaard tijdens navigeren en vernieuwen. Wisselen van taal
behoudt formulierwaarden en je selectie.

### Demonstratie

1. Kies **Demonstratie openen** op de loginpagina. Stap 2 toont het projectenoverzicht.
2. Selecteer een projectrij; stap 3 opent met de kaart en inhoudselectie.
3. Kies indien gewenst een ander scenario in het scenarioveld boven de selectie.
4. Controleer aantallen en kaartpreview.
    - Gebruik **Maatregelen** en **Alerts** om de kaartlagen afzonderlijk te tonen of verbergen.
    - Klik een punt, lijn of vlak voor naam, status en toelichting.
    - Zoek in **Onderdelen in dossier** op naam, type of status.
    - Vink afzonderlijke overlays, indicatoren, maatregelen en alerts aan of uit. De teller toont hoeveel records in het dossier komen; uitgesloten ruimtelijke records verdwijnen direct van de kaart.
    - Klik op de naam van een ruimtelijk record om de kaart daarop te centreren. Een uitgevinkt object wordt daarbij automatisch geselecteerd. **Alles** en **Geen** passen de volledige selectie in één keer aan.
    - Rechtsboven de kaart staat welke ondergrond je ziet. **OpenMapTiles actief** of **Openbare ondergrond actief** betekent dat er een basiskaart is. Bij **Basiskaart niet actief** blijven de scenario-objecten zichtbaar op een neutrale achtergrond.
5. Noteer bij **Toelichting en gemaakte afwegingen** de inhoudelijke onderbouwing van de keuze.
6. Open **Dossierpaspoort** en controleer referentie, eigenaar, opsteller, besluitdatum, besluitstatus, alternatieven, classificatie en bewaartermijn.
7. Controleer de individuele selectie in **Onderdelen in dossier** en kies **Dossier maken**. Alleen de aangevinkte records worden naar JSON, CSV, GeoJSON, GeoPackage, rapport en eventuele rasterexport geschreven.
8. Download het ZIP-bestand direct en draag het over aan de aangewezen dossierlocatie. ScenarioDossier is geen archief:
   het dossier staat maximaal 24 uur op de server en alleen jij kunt het downloaden, in dezelfde browser.

### Actieve Tygron-sessie

1. Open het juiste project/scenario in de Tygron Editor en wacht tot berekeningen gereed zijn.
2. Open **Tools > API Overview** en kopieer het API-token.
3. Kies in de toepassing **Tygron-sessie**.
4. Vul sessie-URL, API-token, projectnaam en scenarionaam in.
5. Voer stappen 3–8 uit de demonstratieroute uit.
6. Verwijder het token van het klembord en sluit de Tygron-sessie wanneer die niet meer nodig is.

Let op: de toepassing kan niet zelfstandig vaststellen welke bestuurlijke variant een geopende sessie representeert.
Controleer project- en scenarionaam daarom met het projectteam.

### Project uit het Tygron-domein

1. Maak of verkrijg in Tygron een login key en behandel die als geheim.
2. Kies **Een login key gebruiken** op de loginpagina of het projectenoverzicht.
3. Vul Tygron-URL, gebruikersnaam en login key in. Het domein mag leeg blijven als het account dit teruggeeft.
4. Kies **Projecten laden**.
5. Selecteer een project. De toepassing toont de actieve projectversie die de Tygron start-API daadwerkelijk opent.
6. Kies **Verbinding controleren**, beoordeel de aantallen en maak het dossier.
7. De tijdelijke sessie wordt na controle of export automatisch gesloten. Wis de login key uit het formulier als de
   werkplek gedeeld wordt.

Gebruik de route met actieve sessie wanneer een specifieke, reeds geopende bestuurlijke variant moet worden vastgelegd.
De projectroute opent de actieve projectversie.

## 2. Openen in QGIS

De uitgebreide instructie met afbeeldingen staat in `docs/QGIS_WERKINSTRUCTIE.md` in de projectmap. Hieronder de korte versie.

Getest met QGIS 3.44 op 29 november 2026 (headless, met een demodossier in WGS 84 en RD New):

1. Pak het ZIP-dossier uit zonder de interne mappenstructuur te wijzigen.
2. Open QGIS en kies **Laag > Laag toevoegen > Vectorlaag toevoegen**.
3. Selecteer `gis/scenario.gpkg`.
4. Voeg de gewenste lagen en tabellen toe. `measures` en `alerts` zijn altijd kaartlagen. `overlays` en `indicators`
   zijn tabellen zonder geometrie.
5. Open de attributentabel. Naast de vaste velden (naam, status, waarde, eenheid, toelichting) heeft elke Tygron-
   eigenschap een eigen kolom, zoals `cost` of `severity`. Het volledige origineel staat in `source_json`.
6. Voeg eventuele bestanden uit `rasters/` toe via **Laag > Laag toevoegen > Rasterlaag toevoegen**.
7. De opmaak laadt automatisch. `measures` en `alerts` krijgen de kleuren van de ScenarioDossier-kaart (opgeslagen in de
   tabel `layer_styles`). Een raster krijgt de kleurenschaal uit het `.qml`-bestand met dezelfde naam. Sla eigen
   opmaak op in een apart QGIS-project en wijzig de bestanden in het dossier niet.
8. Vergelijk bij een steekproef het aantal objecten met `metadata/validatierapport.json`.

Het GeoPackage gebruikt het CRS dat je bij **Dossiergegevens -> GIS-uitvoer** hebt gekozen. De losse bestanden uit
`gis/*.geojson` gebruiken WGS 84. Elk ontvangen GeoTIFF behoudt zijn eigen CRS.

## 3. Openen in ArcGIS Pro

1. Pak het ZIP-dossier uit.
2. Kies in het Catalog-paneel **Folders > Add Folder Connection** en selecteer de dossiermap.
3. Vouw `gis/scenario.gpkg` uit en sleep de feature classes en tabellen naar de kaart.
4. Voeg GeoTIFF-bestanden uit `rasters/` als rasterlaag toe.
5. Gebruik **Data > Export Features** alleen voor werkkopieën. Behoud het oorspronkelijke dossier ongewijzigd.

ArcGIS Online/Enterprise kan GeoJSON en CSV inlezen. Publiceer uitsluitend een gecontroleerde werkkopie en let op
eventuele gevoelige attributen.

Voor de 3D-viewer NL3D staat een concepthandleiding in `docs/NL3D_HANDLEIDING.md` in de projectmap. Daarin staat welke
dossierbestanden NL3D kan lezen.

## 4. Integriteit controleren

### Via ScenarioDossier

1. Kies **Dossier controleren** in de header.
2. Selecteer of sleep het oorspronkelijke ZIP-dossier naar het uploadvlak.
3. Kies **Dossier controleren**.
4. Controleer dat de uitkomst `Goedgekeurd` is en dat met name de controle `SHA-256-manifest` slaagt.

Het dossier wordt op de server alleen tijdelijk voor de controle uitgepakt en niet bewaard. Een uitkomst
`Afgekeurd` betekent dat de inhoud onvolledig, gewijzigd of technisch onleesbaar is.

### Handmatig

Op macOS/Linux, vanuit de uitgepakte dossiermap:

```bash
shasum -a 256 -c metadata/manifest-sha256.txt
```

Op Windows PowerShell kan per regel `Get-FileHash -Algorithm SHA256 <bestand>` worden gebruikt. Een verschil betekent
dat een bestand na export is gewijzigd of beschadigd. Het manifest controleert de inhoud van het dossier, behalve het
manifest zelf.

De automatische inhoudscontrole staat in `metadata/validatierapport.json`. Een dossier wordt alleen aangeboden wanneer
verplichte metadata, bronbestanden, CSV-bestanden, GeoJSON-bestanden en de vier GeoPackage-tabellen intern consistent
zijn. Wil je de controle later opnieuw doen, upload het ZIP-bestand dan via **Dossier controleren**.

## 5. Minimale dossiercontrole

Controleer vóór overdracht:

- project- en scenarionaam zijn eenduidig;
- dossierpaspoort, besluitstatus en bewaartermijn zijn ingevuld;
- exporttijd en bron staan in `metadata/dossier.json`;
- aantallen sluiten aan op de controlepagina;
- belangrijke afwegingen zijn vastgelegd;
- kaartlagen openen en staan op de verwachte locatie;
- rasterwaarschuwingen in `metadata/exportlog.json` zijn beoordeeld;
- `metadata/validatierapport.json` vermeldt `goedgekeurd`;
- het manifest valideert zonder fouten;
- `rapport/dossierrapport.html` opent in een browser en bevat de juiste afwegingen;
- bewaarlocatie, eigenaar en toegangsrechten zijn toegewezen.

## 6. Afbakening prototype

- Tygron-objectmodellen verschillen per overlay- en measuretype. De oorspronkelijke JSON blijft daarom altijd behouden
  naast de genormaliseerde velden.
- Alerts worden live afgeleid uit waarschuwingvelden en panel-attenties. Organisatiespecifieke alertbronnen kunnen als
  extra adapter worden toegevoegd.
- De 3D-scène en interactief gedrag worden niet gereconstrueerd. Het dossier archiveert resultaten, geometrie,
  indicatoren en context voor 2D-GIS.
- De ingebouwde validatie controleert technische structuur en aantallen. Een inhoudelijke steekproef in de actuele
  provinciale QGIS- en ArcGIS-omgeving blijft onderdeel van acceptatie.
- Duurzame bewaring is ook een organisatorisch proces. Dit prototype vervangt geen DMS/e-depot, selectielijst,
  autorisatiemodel of formeel informatiebeheer.
