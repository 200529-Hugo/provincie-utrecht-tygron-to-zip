"""De ingebouwde basiskaart uit de map basiskaart/ (Trello #120)."""

import gzip
import math
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scenario_dossier.config import ROOT
from scenario_dossier.web import create_app

BASEMAP = ROOT / 'basiskaart'


def tile_for(lon, lat, z):
    x = int((lon + 180) / 360 * 2 ** z)
    y = int((1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * 2 ** z)
    return x, y


@unittest.skipUnless((BASEMAP / 'tiles.mbtiles').is_file(), 'De basiskaart ontbreekt in deze checkout')
class BuiltInBasemapTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app({'TESTING': True, 'THUMBNAIL_CACHE_DIR': None, 'MAP_STYLE_URL': ''}).test_client()

    def test_map_config_points_to_the_built_in_basemap(self):
        self.assertEqual(self.client.get('/api/map-config').json['style_url'], '/basiskaart/style.json')

    def test_style_uses_own_addresses_only(self):
        style = self.client.get('/basiskaart/style.json').json
        self.assertEqual(style['sources'], {'openmaptiles': {'type': 'vector',
                                                             'url': 'http://localhost/basiskaart/tiles.json'}})
        self.assertEqual(style['glyphs'], 'http://localhost/basiskaart/fonts/{fontstack}/{range}.pbf')
        self.assertEqual(style['sprite'], 'http://localhost/basiskaart/sprite')
        self.assertNotIn('mbtiles://', str(style))
        tilejson = self.client.get('/basiskaart/tiles.json').json
        self.assertEqual(tilejson['tiles'], ['http://localhost/basiskaart/tiles/{z}/{x}/{y}.pbf'])
        self.assertEqual(len(tilejson['bounds']), 4)

    def test_tile_at_utrecht_centraal_is_served_with_gzip_in_xyz_order(self):
        x, y = tile_for(5.1072, 52.0853, 14)
        response = self.client.get(f'/basiskaart/tiles/14/{x}/{y}.pbf')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Content-Encoding'], 'gzip')
        with sqlite3.connect(BASEMAP / 'tiles.mbtiles') as db:
            stored = db.execute('SELECT tile_data FROM tiles WHERE zoom_level=14 AND tile_column=? AND tile_row=?',
                                (x, (1 << 14) - 1 - y)).fetchone()[0]
        self.assertEqual(gzip.decompress(response.data), gzip.decompress(stored))

    def test_missing_and_invalid_tiles_are_empty(self):
        self.assertEqual(self.client.get('/basiskaart/tiles/14/0/0.pbf').status_code, 204)
        self.assertEqual(self.client.get('/basiskaart/tiles/3/99/0.pbf').status_code, 204)

    def test_fontstacks_are_merged_and_unknown_ranges_are_empty(self):
        single = self.client.get('/basiskaart/fonts/Open%20Sans%20Regular/0-255.pbf').data
        merged = self.client.get('/basiskaart/fonts/Open%20Sans%20Regular,Noto%20Sans%20Regular/0-255.pbf').data
        self.assertTrue(single)
        self.assertGreater(len(merged), len(single))
        self.assertTrue(merged.startswith(single))
        missing = self.client.get('/basiskaart/fonts/Open%20Sans%20Regular/19968-20223.pbf')
        self.assertEqual((missing.status_code, missing.data), (200, b''))
        self.assertEqual(self.client.get('/basiskaart/fonts/Open%20Sans%20Regular/1-256.pbf').status_code, 404)
        self.assertEqual(self.client.get('/basiskaart/fonts/..%2F..%2Fconfig/0-255.pbf').status_code, 404)
        self.assertEqual(self.client.get('/basiskaart/fonts/..,config/0-255.pbf').data, b'')

    def test_sprites_are_served_and_other_files_are_not(self):
        for name in ('sprite.json', 'sprite.png', 'sprite@2x.json', 'sprite@2x.png'):
            with self.subTest(name=name), self.client.get(f'/basiskaart/{name}') as response:
                self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get('/basiskaart/tiles.mbtiles').status_code, 404)


class BasemapFallbackTests(unittest.TestCase):
    def test_without_map_files_the_public_basemap_is_used(self):
        with tempfile.TemporaryDirectory() as empty:
            app = create_app({'TESTING': True, 'THUMBNAIL_CACHE_DIR': None, 'MAP_STYLE_URL': '',
                              'BASEMAP_DIR': Path(empty)})
            client = app.test_client()
            self.assertEqual(client.get('/api/map-config').json['style_url'], '')
            self.assertEqual(client.get('/basiskaart/style.json').status_code, 404)

    def test_an_external_map_server_still_takes_precedence(self):
        app = create_app({'TESTING': True, 'THUMBNAIL_CACHE_DIR': None,
                          'MAP_STYLE_URL': 'https://kaart.example/style.json'})
        self.assertEqual(app.test_client().get('/api/map-config').json['style_url'], 'https://kaart.example/style.json')


if __name__ == '__main__':
    unittest.main()
