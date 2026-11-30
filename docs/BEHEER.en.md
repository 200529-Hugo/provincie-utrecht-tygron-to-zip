# ScenarioDossier administration

This guide is for the administrator who installs and maintains ScenarioDossier on a Provincie Utrecht server. Users
open ScenarioDossier through a link in their browser and do not need these steps. The full administration guide,
including all settings and open points for production, is in Dutch in `docs/BEHEER.md`.

## Start the server

```bash
SCENARIO_SECRET_KEY="<long random key>" SCENARIO_HTTPS=1 SCENARIO_PROXY_HOPS=1 .venv/bin/python -m scenario_dossier.server
```

The server refuses to start without a fixed secret key. It runs Waitress in a single process with several threads,
behind a reverse proxy with HTTPS.

## Basemap

The basemap is part of the project, in the `basiskaart/` folder, and ScenarioDossier serves it itself under
`/basiskaart/`. No Docker, OpenMapTiles installation or separate map server is needed. Without the map files, the map
falls back to the public BRT basemap from PDOK.

Creating a new tile set, for example for the whole province, is a one-time task for a developer. See
`basiskaart/README.md` (in Dutch).
