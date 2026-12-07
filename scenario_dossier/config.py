"""Instellingen staan hier zodat de opdrachtgever ze eenvoudig kan terugvinden."""

import os
import secrets
from pathlib import Path

ROOT = Path(__file__).parents[1]


def default_config():
    return {
        'SECRET_KEY': os.environ.get('SCENARIO_SECRET_KEY') or secrets.token_hex(32),
        'MAX_CONTENT_LENGTH': 200_000_000,
        'SESSION_COOKIE_HTTPONLY': True,
        'SESSION_COOKIE_SAMESITE': 'Lax',
        'SESSION_COOKIE_SECURE': os.environ.get('SCENARIO_HTTPS') == '1',
        'EXPORT_DIR': ROOT / 'exports',
        # Gemaakte dossiers worden na deze termijn van de server verwijderd (Trello #118).
        'EXPORT_RETENTION': float(os.environ.get('SCENARIO_EXPORT_RETENTION_HOURS') or 24) * 60 * 60,
        'AUTH_SESSION_LIFETIME': 30 * 60,
        'THUMBNAIL_CONCURRENCY': 3,
        'THUMBNAIL_LIFETIME': 24 * 60 * 60,
        'THUMBNAIL_FAILURE_LIFETIME': 120,
        'THUMBNAIL_CAPACITY': 128,
        'THUMBNAIL_CACHE_DIR': ROOT / '.cache' / 'thumbnails',
        # De basiskaart zit in de projectmap basiskaart/ en wordt door ScenarioDossier zelf geserveerd (Trello #120).
        'BASEMAP_DIR': Path(os.environ.get('SCENARIO_BASEMAP_DIR') or ROOT / 'basiskaart'),
        # Alleen invullen om een andere kaartserver te gebruiken dan de ingebouwde basiskaart.
        'MAP_STYLE_URL': os.environ.get('OPENMAPTILES_STYLE_URL', ''),
        # Openbare ondergrond als de eigen OpenMapTiles-server ontbreekt. Leeg maken schakelt hem uit.
        'FALLBACK_TILE_URL': os.environ.get(
            'FALLBACK_TILE_URL',
            'https://service.pdok.nl/brt/achtergrondkaart/wmts/v2_0/standaard/EPSG:3857/{z}/{x}/{y}.png'),
        'FALLBACK_TILE_ATTRIBUTION': os.environ.get(
            'FALLBACK_TILE_ATTRIBUTION',
            'Kaartgegevens © Kadaster, BRT-Achtergrondkaart via PDOK, '
            '<a href="https://creativecommons.org/licenses/by/4.0/deed.nl" target="_blank" rel="noopener">CC BY 4.0</a>'),
    }
