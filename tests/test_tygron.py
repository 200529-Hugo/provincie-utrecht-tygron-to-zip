import json
import unittest
from unittest.mock import patch

from urllib.error import HTTPError

from scenario_dossier.integrations.tygron.alerts import _panel_alert, _warning_alert
from scenario_dossier.tygron import TygronClient, TygronRootClient


class FakeResponse:
    def __init__(self, value):
        self.body = value if isinstance(value, bytes) else json.dumps(value).encode()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return None

    def read(self):
        return self.body


class TygronClientTests(unittest.TestCase):
    @patch("scenario_dossier.tygron._open_authenticated")
    def test_fetches_spatial_measures_and_panel_alerts(self, urlopen):
        responses = {
            "overlays": [{"id": 1, "name": "Heat", "warnings": "Te warm"}],
            "indicators": [{"id": 2, "name": "Green"}],
            "measures": {
                "type": "FeatureCollection",
                "features": [{
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [5.1, 52.1]},
                    "properties": {"id": 3, "name": "Park"},
                }],
            },
            "panels": [{
                "id": 4,
                "name": "Aandacht",
                "text": "Controleer dit gebied",
                "point": {"type": "Point", "coordinates": [5.2, 52.2]},
                "attributes": {"ATTENTION": [1.0]},
            }],
        }

        def response(request, timeout=0):
            url = request.full_url
            for name, value in responses.items():
                if f"/{name}/" in url:
                    return FakeResponse(value)
            raise AssertionError(url)

        urlopen.side_effect = response
        data, warnings = TygronClient("https://engine.tygron.com", "token").fetch_all()

        self.assertEqual(len(data["measures"]), 1)
        self.assertEqual(data["measures"][0]["geometry"]["type"], "Point")
        self.assertEqual(len(data["alerts"]), 2)
        self.assertEqual(data["alerts"][1]["properties"]["source"], "panels")
        self.assertEqual(warnings, [])
        measure_url = next(
            call.args[0].full_url
            for call in urlopen.call_args_list
            if "/measures/" in call.args[0].full_url
        )
        self.assertIn("f=GEOJSON", measure_url)
        self.assertIn("crs=4326", measure_url)


class AlertLocationTests(unittest.TestCase):
    """Trello #107: alerts krijgen een locatie als Tygron die levert."""

    def test_warning_on_a_measure_uses_the_measure_location(self):
        measure = {"type": "Feature", "geometry": {"type": "MultiPolygon", "coordinates": [[[[5.1, 52.1], [5.2, 52.1], [5.2, 52.2], [5.1, 52.1]]]]},
                   "properties": {"id": 7, "name": "Park", "warnings": "Te duur"}}
        alert = _warning_alert("measures", measure)
        self.assertEqual(alert["geometry"]["type"], "MultiPolygon")
        self.assertEqual(alert["properties"]["source"], "measures")
        self.assertNotIn("geometry", _warning_alert("overlays", {"id": 1, "name": "Heat", "warnings": "Te warm"}))

    def test_panel_feature_geometry_is_used_and_unusable_geometry_is_dropped(self):
        panel = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [5.2, 52.2]},
                 "properties": {"id": 4, "name": "Aandacht", "attributes": {"ATTENTION": [1]}}}
        self.assertEqual(_panel_alert(panel)["geometry"]["coordinates"], [5.2, 52.2])
        rd_panel = {"id": 5, "attributes": {"ATTENTION": [1]}, "point": {"type": "Point", "coordinates": [135808.2, 455263.0]}}
        self.assertNotIn("geometry", _panel_alert(rd_panel))
        self.assertNotIn("geometry", _panel_alert({"id": 6, "attributes": {"ATTENTION": [1]}, "polygons": "POLYGON EMPTY"}))

    def test_warning_on_a_json_record_keeps_its_geometry(self):
        location = {"type": "Point", "coordinates": [5.1, 52.1]}
        alert = _warning_alert("overlays", {"id": 8, "warnings": "Controleer", "geometry": location})
        self.assertEqual(alert["geometry"], location)
        self.assertEqual(alert["properties"]["id"], "overlays-8")

    def test_panel_falls_back_to_a_usable_location(self):
        location = {"type": "Polygon", "coordinates": [[[5.1, 52.1], [5.2, 52.1],
                                                        [5.2, 52.2], [5.1, 52.1]]]}
        panel = {"type": "Feature", "geometry": None,
                 "properties": {"id": 8, "attributes": {"ATTENTION": [1]},
                                "point": {"type": "Point", "coordinates": [135808.2, 455263.0]},
                                "polygons": location}}
        self.assertEqual(_panel_alert(panel)["geometry"], location)

    @patch("scenario_dossier.tygron._open_authenticated")
    def test_panels_are_requested_as_geojson_with_a_json_fallback(self, urlopen):
        def response(request, timeout=0):
            url = request.full_url
            if "/panels/" in url and "f=GEOJSON" in url:
                raise HTTPError(url, 400, "Bad Request", {}, None)
            if "/measures/" in url:
                return FakeResponse({"type": "FeatureCollection", "features": []})
            if "/panels/" in url:
                return FakeResponse([{"id": 4, "attributes": {"ATTENTION": [1]}}])
            return FakeResponse([])

        urlopen.side_effect = response
        data, warnings = TygronClient("https://engine.tygron.com", "token").fetch_all()
        panel_urls = [call.args[0].full_url for call in urlopen.call_args_list if "/panels/" in call.args[0].full_url]
        self.assertIn("f=GEOJSON", panel_urls[0])
        self.assertEqual(len(data["alerts"]), 1)
        self.assertNotIn("Panel-attenties", " ".join(warnings))


class TygronRootClientTests(unittest.TestCase):
    @patch("scenario_dossier.tygron._open_authenticated")
    def test_lists_opens_joins_and_closes_project(self, urlopen):
        calls = []

        def response(request, timeout=0):
            path = request.full_url
            payload = json.loads(request.data or b"null")
            calls.append((path, payload, request.headers.get("Authorization")))
            if "get_domain_startable_projects" in path:
                return FakeResponse([{"fileName": "demo_project", "versions": ["Base"]}])
            if "/start/" in path:
                return FakeResponse(123)
            if "/join/" in path:
                return FakeResponse({
                    "apiToken": "api-token",
                    "client": {"clientToken": "client-token"},
                })
            if "/close/" in path:
                return FakeResponse(None)
            raise AssertionError(path)

        urlopen.side_effect = response
        root = TygronRootClient("https://engine.tygron.com", "user@example.com", "login-key")

        projects = root.list_projects("Provincie Utrecht")
        self.assertEqual(projects[0]["fileName"], "demo_project")
        with root.open_project("demo_project") as session:
            self.assertEqual(session.client.token, "api-token")

        self.assertEqual(calls[0][1], "Provincie Utrecht")
        self.assertEqual(calls[1][1], ["EDITOR", "demo_project"])
        self.assertEqual(calls[2][1], [123, "EDITOR", "ScenarioDossier"])
        self.assertEqual(calls[3][1], [123, "client-token", False])
        self.assertTrue(all(auth.startswith("Basic ") for _, _, auth in calls))


if __name__ == "__main__":
    unittest.main()
