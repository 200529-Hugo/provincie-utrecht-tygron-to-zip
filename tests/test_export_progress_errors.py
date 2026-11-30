"""Voortgang van een export en foutmeldingen met foutcode (Trello #109 en #110)."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scenario_dossier.exporting.progress import STEPS, ExportStepError, ProgressRegistry, export_step
from scenario_dossier.web import create_app

JOB = 'a1b2c3d4e5f60718a1b2c3d4e5f60718'


class ProgressRegistryTests(unittest.TestCase):
    def test_registry_reports_the_active_step_and_ignores_invalid_ids(self):
        registry = ProgressRegistry()
        self.assertEqual(registry.get(JOB)['status'], 'unknown')
        registry.update(JOB, 'geopackage')
        state = registry.get(JOB)
        self.assertEqual((state['status'], state['step'], state['index']), ('running', 'geopackage', 5))
        registry.finish(JOB, 'done')
        self.assertEqual(registry.get(JOB)['status'], 'done')
        self.assertIsNone(registry.callback('NIET-HEX'))
        registry.update('kort', 'tables')
        self.assertEqual(registry.get('kort')['status'], 'unknown')

    def test_old_jobs_are_removed(self):
        registry = ProgressRegistry(lifetime=0)
        registry.update(JOB, 'tables')
        with patch('scenario_dossier.exporting.progress.time.monotonic', return_value=10 ** 9):
            self.assertEqual(registry.get(JOB)['status'], 'unknown')

    def test_export_step_names_the_step_but_keeps_input_errors(self):
        steps = []
        with self.assertRaises(ExportStepError) as caught:
            with export_step('geopackage', steps.append):
                raise OSError('schijf vol')
        self.assertEqual(steps, ['geopackage'])
        self.assertEqual(caught.exception.code, 'SD-EXPORT-GEOPACKAGE-OSError')
        self.assertEqual(caught.exception.label, 'GeoPackage maken')
        with self.assertRaises(ValueError):
            with export_step('tables'):
                raise ValueError('Het scenario bevat ongeldige WGS 84-coördinaten.')


class ErrorResponseTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.app = create_app({'TESTING': True, 'THUMBNAIL_CACHE_DIR': None, 'SECRET_KEY': 'test-secret',
                               'EXPORT_DIR': Path(self.directory.name)})
        self.client = self.app.test_client()
        project = self.client.get('/api/demo/projects').json[0]
        self.payload = {'source': 'demo', 'project_id': project['id'], 'scenario_id': project['scenarios'][0]['id']}

    def test_export_reports_every_step_and_finishes(self):
        response = self.client.post('/api/export', json=self.payload | {'job_id': JOB, 'rasters': False})
        self.assertEqual(response.status_code, 200)
        progress = self.client.get(f'/api/export/progress?job_id={JOB}').json
        self.assertEqual(progress['status'], 'done')
        self.assertEqual(progress['step'], 'package')
        self.assertEqual((progress['index'], progress['total']), (len(STEPS), len(STEPS)))

    def test_progress_rejects_an_invalid_job_id(self):
        response = self.client.get('/api/export/progress?job_id=../../etc')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json['code'], 'SD-INVOER')
        self.assertEqual(self.client.post('/api/export', json=self.payload | {'job_id': 'xyz'}).status_code, 400)

    def test_failed_step_is_named_with_a_code_and_progress_is_failed(self):
        with patch('scenario_dossier.exporting.archive.create_geopackage', side_effect=OSError('schijf vol')):
            response = self.client.post('/api/export', json=self.payload | {'job_id': JOB})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json['error'], 'Dossier maken is mislukt bij de stap: GeoPackage maken.')
        self.assertEqual(response.json['code'], 'SD-EXPORT-GEOPACKAGE-OSError')
        self.assertNotIn('schijf vol', response.json['error'])
        self.assertEqual(self.client.get(f'/api/export/progress?job_id={JOB}').json['status'], 'failed')
        self.client.set_cookie('language', 'en')
        with patch('scenario_dossier.exporting.archive.create_geopackage', side_effect=OSError('schijf vol')):
            english = self.client.post('/api/export', json=self.payload)
        self.assertEqual(english.json['error'], 'Creating the dossier failed at step: Building GeoPackage.')

    def test_http_errors_are_specific_and_carry_a_code(self):
        bad_json = self.client.post('/api/export', data='{', content_type='application/json')
        self.assertEqual(bad_json.status_code, 400)
        self.assertEqual(bad_json.json['code'], 'SD-HTTP-400')
        self.assertIn('onvolledig of ongeldig', bad_json.json['error'])
        self.app.config['MAX_CONTENT_LENGTH'] = 10
        too_large = self.client.post('/api/validate', data=b'x' * 100, content_type='application/zip')
        self.assertEqual(too_large.status_code, 413)
        self.assertEqual(too_large.json['code'], 'SD-HTTP-413')
        self.assertIn('te groot', too_large.json['error'])
        wrong_method = self.client.delete('/api/export')
        self.assertEqual(wrong_method.json['code'], 'SD-HTTP-405')

    def test_invalid_zip_keeps_its_own_message_and_gets_an_input_code(self):
        response = self.client.post('/api/validate', data=b'geen zip', content_type='application/zip')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json['code'], 'SD-INVOER')
        self.assertNotEqual(response.json['error'], 'Het verzoek kon niet worden verwerkt.')


class FallbackBasemapTests(unittest.TestCase):
    """Trello #108: een openbare ondergrond als de eigen kaartserver ontbreekt."""

    def test_map_config_offers_the_pdok_fallback_and_it_can_be_disabled(self):
        config = create_app({'TESTING': True, 'THUMBNAIL_CACHE_DIR': None}).test_client().get('/api/map-config').json
        self.assertTrue(config['fallback_tile_url'].startswith('https://service.pdok.nl/brt/achtergrondkaart/'))
        self.assertIn('{z}/{x}/{y}', config['fallback_tile_url'])
        self.assertIn('Kadaster', config['fallback_attribution'])
        disabled = create_app({'TESTING': True, 'THUMBNAIL_CACHE_DIR': None, 'FALLBACK_TILE_URL': ''})
        self.assertEqual(disabled.test_client().get('/api/map-config').json['fallback_tile_url'], '')


if __name__ == '__main__':
    unittest.main()
