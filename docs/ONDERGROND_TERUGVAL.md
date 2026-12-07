# Openbare ondergrond als terugvaloptie

Trello: *Topografische achtergrondkaart als terugvaloptie*. Aanleiding: Hans van den Bosch (coördinerend
GIS-specialist) kon zonder ondergrond niet controleren of het juiste projectgebied was geselecteerd.

## Keuze

De kaart in stap 3 gebruikt in deze volgorde:

1. de ingebouwde basiskaart in `basiskaart/` of een eigen kaartserver via `OPENMAPTILES_STYLE_URL`;
2. als die ontbreekt of niet bereikbaar is: de **BRT-Achtergrondkaart (standaard) van PDOK**, als XYZ-tegels in
   EPSG:3857 (`FALLBACK_TILE_URL`);
3. als ook de terugvaloptie uit staat: een neutrale achtergrond met de melding **Basiskaart niet actief**.

| Criterium                   | BRT-Achtergrondkaart (PDOK)                                   | OpenStreetMap-tegelserver                                            |
|-----------------------------|---------------------------------------------------------------|----------------------------------------------------------------------|
| Licentie                    | CC BY 4.0, naamsvermelding Kadaster                           | ODbL, naamsvermelding OpenStreetMap-bijdragers                       |
| Gebruiksvoorwaarden dienst  | Geen condities voor toegang en gebruik                        | Tile Usage Policy: best effort, geen zwaar gebruik, eigen User-Agent |
| Beheerder                   | Kadaster, Nederlandse overheid                                | OpenStreetMap Foundation, vrijwilligersinfrastructuur                |
| Inhoud voor de provincie    | Officiële Nederlandse topografie (BRT), Nederlandse namen     | Wereldwijd, wisselende kwaliteit per gebied                          |
| Kosten                      | Gratis via PDOK                                               | Gratis, maar niet bedoeld voor productieapplicaties                  |

PDOK past het best: het is een overheidsdienst zonder toegangscondities, de topografie is de officiële Nederlandse
basisregistratie en de licentie vraagt alleen naamsvermelding. De OSM-tegelserver is uitdrukkelijk geen dienst voor
applicaties met veel gebruikers.

## Gebruiksvoorwaarden en hoe de applicatie eraan voldoet

Bron: metadata van de dienst *BRT achtergrondkaart WMTS* in het
[Nationaal Georegister](https://www.nationaalgeoregister.nl/geonetwork/srv/api/records/6d23a02b-5a8a-447e-a481-ddb2a085c1fa),
geraadpleegd op 7 december 2026, en de [datasetpagina op data.overheid.nl](https://data.overheid.nl/dataset/48457-brt-achtergrondkaart).

| Voorwaarde                                                         | Invulling in ScenarioDossier                                                                                              |
|--------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------|
| Licentie [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.nl) | De bronvermelding op de kaart noemt de licentie en linkt ernaar.                                                     |
| Naamsvermelding verplicht, Kadaster                                | Standaardtekst `FALLBACK_TILE_ATTRIBUTION`: *Kaartgegevens © Kadaster, BRT-Achtergrondkaart via PDOK, CC BY 4.0*.        |
| Niet gebruiken bij een schaal groter dan 1:595 of kleiner dan 1:15.000.000 | De tegelbron vraagt maximaal zoomniveau 19 op (ongeveer 1:1.000). Verder inzoomen vergroot alleen die tegels.     |
| Geen condities voor toegang en gebruik                             | Geen sleutel of account nodig.                                                                                           |

Wie `FALLBACK_TILE_URL` naar een andere bron laat wijzen, past ook `FALLBACK_TILE_ATTRIBUTION` aan en controleert de
voorwaarden van die bron. Zie [BEHEER.md](BEHEER.md).

## Aansluiting op de eerdere MCDA

In MCDA 3 van het verantwoordingsdocument (`docs/hugo/verantwoordingsdocument.md`, §3.5) scoort een publieke
tegelservice lager op privacy en offline beschikbaarheid. Die afweging blijft staan: de eigen basiskaart heeft voorrang
en PDOK is alleen de terugvaloptie. Bij gebruik van PDOK ziet de dienst welk kaartgebied wordt bekeken, maar krijgt
geen projectgegevens (zie de README). Beheer kan de terugvaloptie uitzetten door `FALLBACK_TILE_URL` leeg te maken; de
dossierexport werkt dan nog steeds.

## Test

Met en zonder eigen basiskaart getest in de kaart van stap 3: zonder basiskaart verschijnt de BRT-Achtergrondkaart met
de melding **Openbare ondergrond actief** en de bronvermelding rechtsonder; met lege `FALLBACK_TILE_URL` verschijnt
**Basiskaart niet actief** en blijven measures en alerts zichtbaar.
