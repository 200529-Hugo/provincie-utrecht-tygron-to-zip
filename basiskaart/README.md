# Basiskaart van ScenarioDossier

Deze map bevat de basiskaart die ScenarioDossier zelf serveert onder `/basiskaart/` (Trello #120). Er is geen Docker,
OpenMapTiles-installatie of aparte kaartserver nodig.

| Bestand of map            | Inhoud                                                                 |
|---------------------------|------------------------------------------------------------------------|
| `tiles.mbtiles`           | Vectortegels volgens het OpenMapTiles-schema (SQLite, zoom 0 tot 14)    |
| `style.json`              | Kaartstijl "OSM OpenMapTiles". ScenarioDossier vervangt de adressen bij het serveren |
| `sprite*.json`, `sprite*.png` | Iconen van de stijl                                                |
| `fonts/`                  | Lettertypen (Open Sans en Noto Sans) als glyph-PBF                     |

## Dekking

De huidige tegels dekken 4,25 tot 5,26 °O en 52,02 tot 52,14 °N: een strook rond de stad Utrecht. Voor een project
daarbuiten meldt de kaart **Basiskaart dekt gebied niet**. De scenario-objecten blijven dan zichtbaar.

## Lettertypen

Alleen de tekenbereiken voor Latijns schrift en leestekens zitten erin: `0-255`, `256-511`, `512-767`, `768-1023`,
`8192-8447` en `8448-8703`. Dat scheelt ruim 100 MB. Voor andere bereiken stuurt ScenarioDossier een leeg bestand. Een
naam in bijvoorbeeld Chinees schrift wordt dan niet getoond. Voor Nederlandse kaarten is dat geen probleem.

## Herkomst en licenties

- Kaartgegevens: © OpenStreetMap-bijdragers (ODbL). Tegels gemaakt met OpenMapTiles.
- Kaartstijl, iconen en schema: © OpenMapTiles (CC-BY 4.0). Code van OpenMapTiles: BSD 3-Clause.
- Lettertypen: Open Sans en Noto Sans (SIL Open Font License / Apache 2.0).

De bronvermelding staat in de kaart. Haal die niet weg.

## Een tegelset vervangen

1. Maak een nieuw `tiles.mbtiles` (zie hieronder) of krijg er een aangeleverd volgens het OpenMapTiles-schema. Een
   raster-MBTiles-bestand werkt niet.
2. Vervang `basiskaart/tiles.mbtiles` door het nieuwe bestand.
3. Start ScenarioDossier opnieuw en open een project in het nieuwe gebied. Boven de kaart hoort
   **OpenMapTiles actief** te staan.

Let op de grootte: GitHub waarschuwt bij bestanden boven 50 MB en weigert bestanden boven 100 MB. Het huidige bestand is
61 MB. Is een nieuwe tegelset groter dan 100 MB, gebruik dan een lager maximaal zoomniveau of overleg over Git LFS.

## Een nieuwe tegelset maken

Dit is een eenmalige klus voor een ontwikkelaar, bijvoorbeeld om de hele provincie te dekken. Je gebruikt daarvoor
OpenMapTiles met Docker op je eigen computer. Het resultaat is één bestand, `tiles.mbtiles`, dat je in deze map zet.
Op de server is daarna niets extra's nodig.

### 1. Benodigdheden installeren

Installeer voordat je begint:

- **Docker Desktop** op macOS of Windows, of Docker Engine op Linux;
- **Docker Compose v2** (`docker compose`);
- **Git**, **Make** en **Bash**;
- minimaal ongeveer 15 GB vrije schijfruimte en bij voorkeur 8 GB werkgeheugen voor een kleine extract.

Start Docker Desktop en controleer in een terminal:

```bash
docker --version
docker compose version
docker info
git --version
make --version
```

Alle opdrachten moeten zonder foutmelding eindigen. Gebruik op Windows bij voorkeur WSL2 en bewaar OpenMapTiles in het
Linux-bestandssysteem, bijvoorbeeld onder `/home/<gebruiker>`, niet onder `/mnt/c`.

### 2. OpenMapTiles naast ScenarioDossier plaatsen

De commando's in deze handleiding gaan uit van twee naast elkaar gelegen mappen:

```text
INNO/
├── project/          ScenarioDossier
└── openmaptiles/     OpenMapTiles
```

Ga vanuit de projectmap één niveau omhoog en clone OpenMapTiles:

```bash
cd ..
git clone https://github.com/openmaptiles/openmaptiles.git
cd openmaptiles
```

Bestaat de map `openmaptiles` al, voer `git clone` dan niet opnieuw uit en ga direct naar die map.

### 3. Detailniveau instellen

Open `openmaptiles/.env` en controleer deze waarden:

```dotenv
MIN_ZOOM=0
MAX_ZOOM=14
MBTILES_FILE=tiles.mbtiles
```

Zoomniveau 14 is nodig om straten en gebouwen in een gebiedsontwikkeling goed te kunnen herkennen. Gebruik dit alleen
voor een kleine extract. Een volledige Nederlandse tegelset tot zoomniveau 14 vraagt veel meer verwerkingstijd en
opslag. Bouw desgewenst eerst met `MAX_ZOOM=12` als snelle proef.

### 4. Utrecht-data downloaden en tegels maken

De aanbevolen route voor de demo en Utrechtse projecten gebruikt de compacte Utrecht-extract van BBBike:

```bash
./quickstart.sh Utrecht bbbike
```

Dit proces downloadt Docker-images en OpenStreetMap-data, bouwt de database en schrijft uiteindelijk:

```text
openmaptiles/data/tiles.mbtiles
```

De eerste run kan lang duren. Laat de terminal open en voorkom dat de computer in slaapstand gaat. De voortgang en
eventuele foutmelding staan ook in `openmaptiles/quickstart.log`.

Let op: `quickstart.sh` ruimt binnen de OpenMapTiles-installatie een eerdere database en het bestaande bestand met de
naam uit `MBTILES_FILE` op. Kopieer een bestaande tegelset eerst naar een veilige locatie wanneer die bewaard moet
blijven.

Voor scenario's buiten de Utrecht-extract zijn er twee mogelijkheden:

- kies een eigen rechthoek of polygoon via de BBBike-extractservice en plaats het `.osm.pbf`-bestand in
  `openmaptiles/data/`;
- gebruik `./quickstart.sh netherlands geofabrik` voor Nederland en verhoog `MAX_ZOOM` in kleine stappen.

Welke Geofabrik-gebieden beschikbaar zijn, is op te vragen met:

```bash
make list-geofabrik
```

### 5. Bestaand MBTiles-bestand gebruiken

Is al een OpenMapTiles-compatibel MBTiles-bestand aangeleverd, dan hoeft stap 4 niet opnieuw. Plaats het bestand als:

```text
openmaptiles/data/tiles.mbtiles
```

De bestandsnaam moet overeenkomen met `MBTILES_FILE` in `.env` en met `/data/tiles.mbtiles` in `style/config.json`. Een
willekeurig raster-MBTiles-bestand werkt niet: de meegeleverde stijl verwacht vectortegels volgens het
OpenMapTiles-schema.

### 6. Het bestand in ScenarioDossier zetten

Kopieer het resultaat naar deze map:

```bash
cp ../openmaptiles/data/tiles.mbtiles basiskaart/tiles.mbtiles
```

Een TileServer GL starten is niet nodig. Gebruik je een andere OpenMapTiles-stijl, kopieer dan ook `style.json`, de
sprites uit `openmaptiles/build/style/` en de lettertypen uit `openmaptiles/data/fonts/`.
