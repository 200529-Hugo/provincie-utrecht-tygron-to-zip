# Onderzoek: opslag en werkgeheugen bij grote projecten

Trello #121. Vraag van Hugo: hoeveel opslag en werkgeheugen heeft ScenarioDossier nodig, en hoe groeit dat met de
grootte van een Tygron-project? Dit is nodig om de server van de Provincie Utrecht goed in te richten.

**Kort antwoord:** reken op ongeveer **2 GB werkgeheugen** en **10 GB opslag** voor de applicatie met de basiskaart en
een dag aan exports. Een groot project kost bij een export ongeveer 300 MB geheugen en levert een dossier van 130 MB op.
De dossiercontrole van zo'n dossier kost het meeste geheugen: ruim 400 MB.

## Opzet van de metingen

Gemeten op 29 november 2026 op een ontwikkelcomputer (macOS, Python 3.13), met de code van Sprint 5. Elke export draaide
in een eigen Python-proces. Het piekgeheugen is de hoogste RSS van het proces (`ru_maxrss`), inclusief Python zelf
(ongeveer 40 MB).

De proefprojecten zijn kunstmatig, omdat er geen groot Tygron-project beschikbaar was:

| Project | Maatregelen | Alerts | Overlays (rasters)          | Indicatoren | Totaal objecten |
|---------|-------------|--------|-----------------------------|-------------|-----------------|
| Klein   | 6           | 4      | 5 (geen rasters)            | 6           | 21 (demo Merwedekanaalzone) |
| Middel  | 1.000       | 200    | 10 × 1000 × 1000 cellen     | 20          | 1.230           |
| Groot   | 10.000      | 2.000  | 20 × 2000 × 2000 cellen     | 50          | 12.070          |

Elk object is een vlak met 21 hoekpunten en zes eigenschappen. Een raster is een Float32-GeoTIFF met DEFLATE-compressie:
1,5 MB (1000 × 1000) of 6,0 MB (2000 × 2000), vergelijkbaar met een hitte-overlay op 2 m.

Het meetscript staat in [`scripts/meet_opslag_geheugen.py`](../scripts/meet_opslag_geheugen.py). Zo kan de meting
worden herhaald met een echt Tygron-project.

## Resultaten

### Export (Dossier maken)

| Project | Piekgeheugen | Duur   | ZIP     | Uitgepakt | Waarvan rasters | Waarvan GIS + bron |
|---------|--------------|--------|---------|-----------|-----------------|--------------------|
| Klein   | 46 MB        | 0,1 s  | 0,02 MB | 0,09 MB   | -               | 0,08 MB            |
| Middel  | 72 MB        | 1,1 s  | 16 MB   | 22 MB     | 15 MB           | 6 MB               |
| Groot   | 302 MB       | 9,2 s  | 130 MB  | 186 MB    | 121 MB          | 63 MB              |

Waar het geheugen bij het grote project heen gaat (toename van de piek per exportstap):

| Stap                                | Extra piek | Duur  |
|-------------------------------------|------------|-------|
| Projectgegevens in het geheugen     | 50 MB      | -     |
| Bronbestanden en tabellen schrijven | 104 MB     | 1,1 s |
| GeoPackage maken                    | 8 MB       | 0,7 s |
| Rapport schrijven                   | 5 MB       | 0,1 s |
| Dossier controleren (validatie)     | 97 MB      | 0,8 s |
| Manifest en ZIP maken               | 0 MB       | 5,0 s |

### Dossiercontrole (Dossier controleren)

| Dossier | ZIP    | Piekgeheugen (los proces) | Geheugen van de server na de controle | Duur  |
|---------|--------|---------------------------|---------------------------------------|-------|
| Middel  | 16 MB  | 75 MB                     | niet gemeten                          | 0,2 s |
| Groot   | 130 MB | 361 MB                    | 423 MB                                | 1,7 s |

### De server zelf (Waitress, één proces)

| Moment                                   | Geheugen |
|------------------------------------------|----------|
| Na het starten                           | 49 MB    |
| Na een paar pagina's                     | 50 MB    |
| Na vijf demo-exports met download        | 59 MB    |
| Na de controle van het grote dossier     | 423 MB   |

Python geeft geheugen na gebruik meestal niet terug aan het besturingssysteem. Het proces blijft dus op het hoogste
niveau staan tot een herstart. Dat is geen lek: het geheugen wordt hergebruikt bij het volgende verzoek.

### Opslag

| Onderdeel                                   | Grootte        |
|---------------------------------------------|----------------|
| Code, sjablonen, vertalingen en demodata    | ca. 6 MB       |
| Virtuele omgeving (`.venv`)                 | 42 MB          |
| Eigen basiskaart: MBTiles, lettertypen, sprites | 175 MB voor een strook rond Utrecht (#120). Voor de hele provincie meer |
| Miniaturen van projecten (`.cache/`)        | Klein (KB's per project) |
| Gemaakte dossiers (`exports/`)              | Tot 130 MB per groot dossier, 24 uur bewaard (#118) |
| Tijdelijk tijdens een export                | Uitgepakte map + ZIP: ca. 320 MB voor een groot project |
| Tijdelijk tijdens een controle              | ZIP + uitgepakte map: ca. 320 MB voor een groot dossier |

`docs/school/` (52 MB) staat niet in Git en hoort niet op de server.

## Bevindingen

1. **Rasters bepalen de grootte van een dossier.** Bij het grote project is twee derde van het dossier raster. De
   grootte groeit ongeveer lineair met het aantal overlays en het aantal cellen.
2. **Het geheugen groeit met het aantal objecten**, niet met de rasters. Rasters worden één voor één weggeschreven.
3. **De dossiercontrole kost het meeste geheugen.** Het hele ZIP-bestand komt in het geheugen (`request.get_data()`),
   en daarna nog eens als bestand op schijf. De GeoJSON-bestanden worden in hun geheel ingelezen voor de controle.
4. **De uploadgrens kan te laag zijn.** De upload is begrensd op 200 MB. Een project met ongeveer 30 overlays van
   2000 × 2000 cellen levert een dossier boven die grens op. Zo'n dossier kan ScenarioDossier dan maken, maar niet meer
   controleren via de website.
5. **Gelijktijdig gebruik telt op.** Waitress verwerkt tot 8 verzoeken tegelijk. Twee gebruikers die tegelijk een groot
   dossier controleren, kosten samen ruim 700 MB.

### Al aangepast tijdens dit onderzoek

- Een overbodige verwijzing naar alle rasters tijdens de export is verwijderd. Die hield alle rasters tot het einde
  van de export in het geheugen. Dat zat er pas sinds #114 in.
- JSON wordt nu in stukken naar het bestand geschreven, in plaats van eerst als één tekst in het geheugen.
- SHA-256-hashes worden per megabyte berekend, bij de export en bij de controle.

De uitvoer is gelijk gebleven (gecontroleerd) en alle tests slagen. Het effect op deze metingen is klein: de piek van
het grote project ging van 306 naar 302 MB. Het hashen in stukken helpt vooral bij losse rasters van honderden MB's.

## Advies voor de server

| Onderdeel      | Advies                       | Onderbouwing                                                      |
|----------------|------------------------------|-------------------------------------------------------------------|
| Werkgeheugen   | 2 GB voor ScenarioDossier    | Rust 50 MB, groot project 300 tot 420 MB, ruimte voor 2 tot 3 gelijktijdige grote verzoeken |
| Opslag         | 10 GB                        | Installatie en basiskaart onder 1 GB. Ruimte voor ca. 30 grote dossiers per dag plus tijdelijke bestanden |
| Tijdelijke map | Op dezelfde schijf, met ruimte | Exports en controles pakken tijdelijk uit. Een volle schijf laat de export mislukken |
| Herstart       | Wekelijks buiten werktijd    | Zet het geheugen na grote controles terug naar ca. 50 MB           |

Pas het advies aan zodra er een echt groot Tygron-project is gemeten.

## Voorstellen (nog niet gebouwd)

1. **Upload naar schijf in plaats van naar het geheugen.** Lees de ZIP bij Dossier controleren in stukken naar een
   tijdelijk bestand. Dat scheelt de grootte van het dossier (130 MB bij het grote project) per controle.
2. **Uploadgrens afstemmen op de grootste dossiers.** Bepaal met de opdrachtgever hoeveel overlays een groot project
   heeft en stel `MAX_CONTENT_LENGTH` en de proxy daarop in.
3. **Gelijktijdige zware verzoeken begrenzen.** Bijvoorbeeld maximaal twee exports of controles tegelijk, met een
   melding "Even wachten" voor de derde.
4. **GeoJSON-controle per object.** Lees de GeoJSON bij de controle object voor object in plaats van in zijn geheel.
   Dat kost meer bouwwerk en levert minder op dan voorstel 1.

## Beperkingen

- De projecten zijn kunstmatig. Echte Tygron-objecten kunnen meer hoekpunten of eigenschappen hebben. Een echt groot
  project is nog niet gemeten.
- Gemeten op macOS. Op Linux of Windows Server kunnen de getallen iets anders zijn.
- Het ophalen bij Tygron is niet gemeten: daar staan de gegevens ook in het geheugen, en een GeoTIFF wordt in zijn
  geheel gedownload.
- Gelijktijdige verzoeken zijn berekend, niet gemeten.
