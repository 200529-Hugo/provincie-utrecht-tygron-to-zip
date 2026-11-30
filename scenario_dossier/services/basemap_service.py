"""Lees de basiskaart uit de map basiskaart/ in het project, zonder Docker of aparte tileserver (Trello #120).

De map bevat een OpenMapTiles-MBTiles-bestand, de kaartstijl, sprites en lettertypen. Deze service doet wat
TileServer GL deed: tegels uit SQLite lezen, de stijl naar eigen adressen laten wijzen en lettertypen samenvoegen.
"""

from __future__ import annotations

import copy
import json
import sqlite3
from functools import cached_property
from pathlib import Path
from typing import Any

SPRITE_FILES = ('sprite.json', 'sprite.png', 'sprite@2x.json', 'sprite@2x.png')


class BasemapService:
    def __init__(self, directory: Path | None):
        self.directory = Path(directory) if directory else None

    @property
    def available(self) -> bool:
        return bool(self.directory) and (self.directory / 'tiles.mbtiles').is_file() \
            and (self.directory / 'style.json').is_file()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(f'file:{self.directory / "tiles.mbtiles"}?mode=ro', uri=True)

    @cached_property
    def metadata(self) -> dict[str, str]:
        with self._connect() as connection:
            return dict(connection.execute('SELECT name, value FROM metadata'))

    @cached_property
    def _style(self) -> dict[str, Any]:
        return json.loads((self.directory / 'style.json').read_text(encoding='utf-8'))

    @cached_property
    def _font_names(self) -> set[str]:
        fonts = self.directory / 'fonts'
        return {path.name for path in fonts.iterdir() if path.is_dir()} if fonts.is_dir() else set()

    def style(self, base_url: str) -> dict[str, Any]:
        """De stijl met eigen adressen voor tegels, lettertypen en sprites."""
        style = copy.deepcopy(self._style)
        vector = [name for name, source in style.get('sources', {}).items() if source.get('type') == 'vector']
        main = 'openmaptiles' if 'openmaptiles' in vector else (vector[0] if vector else 'openmaptiles')
        style['sources'] = {main: {'type': 'vector', 'url': f'{base_url}/tiles.json'}}
        style['glyphs'] = f'{base_url}/fonts/{{fontstack}}/{{range}}.pbf'
        style['sprite'] = f'{base_url}/sprite'
        style['layers'] = [layer for layer in style.get('layers', []) if layer.get('source') in (None, main)]
        return style

    def tilejson(self, base_url: str) -> dict[str, Any]:
        meta = self.metadata
        return {
            'tilejson': '2.2.0',
            'name': meta.get('name', 'Basiskaart'),
            'attribution': meta.get('attribution', ''),
            'minzoom': int(meta.get('minzoom', 0)),
            'maxzoom': int(meta.get('maxzoom', 14)),
            'bounds': [float(value) for value in meta.get('bounds', '-180,-85,180,85').split(',')],
            'tiles': [f'{base_url}/tiles/{{z}}/{{x}}/{{y}}.pbf'],
        }

    def tile(self, z: int, x: int, y: int) -> tuple[bytes, bool] | None:
        """Geef de tegel en of die met gzip is ingepakt. MBTiles nummert rijen van onder naar boven (TMS)."""
        if not 0 <= z <= 24 or not 0 <= x < (1 << z) or not 0 <= y < (1 << z):
            return None
        with self._connect() as connection:
            row = connection.execute(
                'SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?',
                (z, x, (1 << z) - 1 - y),
            ).fetchone()
        if not row:
            return None
        data = bytes(row[0])
        return data, data[:2] == b'\x1f\x8b'

    def glyphs(self, fontstack: str, start: int, end: int) -> bytes | None:
        """Voeg de lettertypen van een fontstack samen. Een ontbrekend tekenbereik geeft een lege, geldige PBF.

        Een glyph-PBF is een herhaald protobuf-veld. Bestanden achter elkaar zetten voegt ze daarom samen.
        Geeft None terug bij een ongeldig bereik.
        """
        if start % 256 or end != start + 255 or not 0 <= start < 65536:
            return None
        names = [name.strip() for name in fontstack.split(',')]
        parts = [self.directory / 'fonts' / name / f'{start}-{end}.pbf' for name in names if name in self._font_names]
        return b''.join(part.read_bytes() for part in parts if part.is_file())

    def sprite(self, name: str) -> Path | None:
        path = self.directory / name
        return path if name in SPRITE_FILES and path.is_file() else None
