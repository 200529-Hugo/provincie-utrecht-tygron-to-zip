"""Draaien op een server van de provincie (Trello #117, #118 en #119)."""

import os
import re
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from flask import request

from scenario_dossier.server import production_app, serve_options
from scenario_dossier.services.file_service import FileService
from scenario_dossier.web import create_app


class DownloadOwnershipTests(unittest.TestCase):
    """#119: alleen de browsersessie die het dossier maakte, kan het downloaden."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.app = create_app({'TESTING': True, 'THUMBNAIL_CACHE_DIR': None, 'SECRET_KEY': 'test',
                               'EXPORT_DIR': Path(directory.name)})
        self.maker = self.app.test_client()
        project = self.maker.get('/api/demo/projects').json[0]
        payload = {'source': 'demo', 'project_id': project['id'], 'scenario_id': project['scenarios'][0]['id'],
                   'rasters': False}
        self.exported = self.maker.post('/api/export', json=payload).json

    def test_the_maker_can_download_and_another_session_cannot(self):
        with self.maker.get(self.exported['download']) as own:
            self.assertEqual(own.status_code, 200)
        other = self.app.test_client().get(self.exported['download'])
        self.assertEqual(other.status_code, 404)
        self.assertEqual(other.json['error'], 'Niet gevonden.')

    def test_file_names_have_an_unguessable_part(self):
        self.assertRegex(self.exported['filename'], r'_epsg4326_[0-9a-f]{8}\.zip$')


class ExportCleanupTests(unittest.TestCase):
    """#118: dossiers verdwijnen na de bewaartermijn van de server."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.dir = Path(directory.name)

    def make(self, name, age, folder=False):
        path = self.dir / name
        path.mkdir() if folder else path.write_bytes(b'x')
        stamp = time.time() - age
        os.utime(path, (stamp, stamp))
        return path

    def test_only_old_dossiers_and_old_temporary_folders_are_removed(self):
        old = self.make('oud.zip', 25 * 3600)
        new = self.make('nieuw.zip', 60)
        other = self.make('notities.txt', 30 * 24 * 3600)
        old_temp = self.make('.scenario-dossier-abc', 25 * 3600, folder=True)
        running = self.make('.scenario-dossier-def', 10 * 60, folder=True)
        removed = FileService(self.dir, self.dir).cleanup(24 * 3600)
        self.assertEqual(sorted(removed), ['.scenario-dossier-abc', 'oud.zip'])
        self.assertFalse(old.exists() or old_temp.exists())
        self.assertTrue(new.exists() and other.exists() and running.exists())

    def test_running_exports_are_kept_even_with_a_short_retention(self):
        running = self.make('.scenario-dossier-def', 10 * 60, folder=True)
        FileService(self.dir, self.dir).cleanup(1)
        self.assertTrue(running.exists())

    def test_cleanup_runs_at_startup_with_the_configured_retention(self):
        old = self.make('oud.zip', 3 * 3600)
        create_app({'TESTING': True, 'THUMBNAIL_CACHE_DIR': None, 'EXPORT_DIR': self.dir, 'EXPORT_RETENTION': 3600})
        self.assertFalse(old.exists())

    def test_retention_is_read_from_the_environment(self):
        with patch.dict(os.environ, {'SCENARIO_EXPORT_RETENTION_HOURS': '2'}):
            app = create_app({'TESTING': True, 'THUMBNAIL_CACHE_DIR': None, 'EXPORT_DIR': self.dir})
        self.assertEqual(app.config['EXPORT_RETENTION'], 7200)


class ProductionServerTests(unittest.TestCase):
    """#117: productiestart met een vaste sleutel en ondersteuning voor een reverse proxy."""

    def test_refuses_to_start_without_a_fixed_secret_key(self):
        with self.assertRaises(SystemExit) as stopped:
            production_app({})
        self.assertIn('SCENARIO_SECRET_KEY', str(stopped.exception))

    def test_proxy_headers_are_trusted_only_when_configured(self):
        environ = {'SCENARIO_SECRET_KEY': 'vast', 'SCENARIO_PROXY_HOPS': '1'}
        with patch.dict(os.environ, environ):
            app = production_app(environ)
        app.add_url_rule('/_scheme', 'scheme', lambda: request.scheme + ' ' + request.host)
        headers = {'X-Forwarded-Proto': 'https', 'X-Forwarded-Host': 'scenariodossier.provincie-utrecht.nl'}
        self.assertEqual(app.test_client().get('/_scheme', headers=headers).text,
                         'https scenariodossier.provincie-utrecht.nl')
        with patch.dict(os.environ, {'SCENARIO_SECRET_KEY': 'vast'}):
            plain = production_app({'SCENARIO_SECRET_KEY': 'vast'})
        plain.add_url_rule('/_scheme', 'scheme', lambda: request.scheme)
        self.assertEqual(plain.test_client().get('/_scheme', headers=headers).text, 'http')

    def test_waitress_passes_proxy_headers_through_behind_a_proxy(self):
        environ = {'SCENARIO_SECRET_KEY': 'vast', 'SCENARIO_PROXY_HOPS': '1'}
        app = production_app(environ)
        self.assertIs(serve_options(app, environ)['clear_untrusted_proxy_headers'], False)
        self.assertNotIn('clear_untrusted_proxy_headers', serve_options(app, {'SCENARIO_SECRET_KEY': 'vast'}))

    def test_waitress_is_a_declared_dependency(self):
        requirements = (Path(__file__).parents[1] / 'requirements.txt').read_text()
        self.assertTrue(re.search(r'(?m)^waitress', requirements))


if __name__ == '__main__':
    unittest.main()
