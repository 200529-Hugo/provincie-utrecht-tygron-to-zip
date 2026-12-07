import hashlib
import json
import sqlite3
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

from scenario_dossier.exporter import build_archive, load_demo, slug
from scenario_dossier.models import ScenarioData
from scenario_dossier.services.scenario_service import ScenarioService
from scenario_dossier.tygron import TygronClient
from scenario_dossier.validation import validate_archive, validate_dossier_directory


class ExporterTests(unittest.TestCase):
    def setUp(self):
        demo = load_demo()
        self.scenario = demo["projects"][0]["scenarios"][0]

    def test_slug_is_safe(self):
        self.assertEqual(slug("Groen & Gezond 2040!"), "groen-gezond-2040")
        self.assertEqual(slug(""), "scenario")

    def test_report_templates_escape_user_and_tygron_text(self):
        data = {'indicators': [{'id': 1, 'name': '<b>Indicator</b>', 'description': '<script>bron()</script>'}]}
        with tempfile.TemporaryDirectory() as temporary:
            archive, _ = build_archive(Path(temporary), '<script>project()</script>', 'Scenario', data,
                                       notes='<img src=x onerror=alert(1)>',
                                       dossier_fields={'owner': '<b>Eigenaar</b>'})
            with zipfile.ZipFile(archive) as package:
                report = package.read('rapport/dossierrapport.html').decode()
            self.assertNotIn('<script>', report)
            self.assertNotIn('<img src=x', report)
            self.assertIn('&lt;script&gt;project()', report)
            self.assertIn('&lt;b&gt;Indicator&lt;/b&gt;', report)
            self.assertIn('&lt;b&gt;Eigenaar&lt;/b&gt;', report)
            self.assertIn('Niet vastgelegd', report)

    def test_archive_is_complete_and_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, metadata = build_archive(
                Path(tmp),
                "Testproject",
                "Variant A",
                self.scenario["data"],
                "Besluittekst",
                dossier_fields={
                    "reference": "PU-2026-0142",
                    "owner": "Team Gezonde Leefomgeving",
                    "author": "Testopsteller",
                    "decision_date": "2026-09-01",
                    "decision_status": "Vastgesteld",
                    "alternatives": "Variant B",
                    "classification": "Intern",
                    "retention_period": "20 jaar",
                },
            )
            self.assertTrue(archive.exists())
            expected_measures = len(self.scenario["data"]["measures"])
            self.assertEqual(metadata["components"]["measures"], expected_measures)
            extract = Path(tmp) / "unpacked"
            with zipfile.ZipFile(archive) as zf:
                zf.extractall(extract)
            dossier = json.loads((extract / "metadata/dossier.json").read_text())
            self.assertEqual(dossier["notes"], "Besluittekst")
            self.assertEqual(dossier["record"]["reference"], "PU-2026-0142")
            self.assertEqual(dossier["decision"]["status"], "Vastgesteld")
            self.assertFalse(dossier["token_archived"])
            report_html = (extract / "rapport/dossierrapport.html").read_text()
            self.assertIn("Team Gezonde Leefomgeving", report_html)
            self.assertIn("Variant B", report_html)
            report = json.loads((extract / "metadata/validatierapport.json").read_text())
            self.assertEqual(report["status"], "goedgekeurd")
            self.assertEqual(report["checks_failed"], 0)
            self.assertEqual(validate_dossier_directory(extract)["status"], "goedgekeurd")
            with closing(sqlite3.connect(extract / "gis/scenario.gpkg")) as con:
                tables = {r[0] for r in con.execute("SELECT table_name FROM gpkg_contents")}
                self.assertEqual(tables, {"overlays", "indicators", "measures", "alerts", "layer_styles"})
                styled = {r[0] for r in con.execute("SELECT f_table_name FROM layer_styles WHERE useAsDefault=1")}
                self.assertEqual(styled, {"measures", "alerts"})
                spatial = {r[0] for r in con.execute("SELECT table_name FROM gpkg_geometry_columns")}
                self.assertEqual(spatial, {"measures", "alerts"})
                self.assertEqual(con.execute("SELECT count(*) FROM measures").fetchone()[0], expected_measures)
                self.assertEqual(con.execute("SELECT count(geom) FROM measures").fetchone()[0], expected_measures)
            for line in (extract / "metadata/manifest-sha256.txt").read_text().splitlines():
                digest, rel = line.split("  ", 1)
                self.assertEqual(hashlib.sha256((extract / rel).read_bytes()).hexdigest(), digest)
            archive_report = validate_archive(archive)
            self.assertEqual(archive_report["status"], "goedgekeurd")
            self.assertEqual(archive_report["project"], "Testproject")

    def test_changed_archive_fails_manifest_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive, _ = build_archive(root, "P", "S", self.scenario["data"])
            unpacked = root / "changed"
            with zipfile.ZipFile(archive) as package:
                package.extractall(unpacked)
            (unpacked / "bron/alerts.json").write_text("[]", encoding="utf-8")
            changed = root / "changed.zip"
            with zipfile.ZipFile(changed, "w", zipfile.ZIP_DEFLATED) as package:
                for file in unpacked.rglob("*"):
                    if file.is_file():
                        package.write(file, file.relative_to(unpacked))
            report = validate_archive(changed)
            self.assertEqual(report["status"], "afgekeurd")
            manifest = next(item for item in report["checks"] if item["check"] == "SHA-256-manifest")
            self.assertEqual(manifest["status"], "fout")

    def test_archive_rejects_unsafe_member_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "unsafe.zip"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("../outside.txt", "unsafe")
            with self.assertRaisesRegex(ValueError, "onveilig bestandspad"):
                validate_archive(archive)

    def test_validator_checks_vector_crs_and_accepts_legacy_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, _ = build_archive(root, "Demo", "CRS", self.scenario["data"])
            extracted = root / "dossier"
            with zipfile.ZipFile(archive) as package:
                package.extractall(extracted)
            metadata_path = extracted / "metadata" / "dossier.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            metadata.pop("source_crs")
            metadata.pop("geojson_crs")
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            self.assertEqual(validate_dossier_directory(extracted, check_manifest=False)["status"], "goedgekeurd")

            metadata_path.write_text(json.dumps(metadata | {"crs": "EPSG:28992"}), encoding="utf-8")
            checks = validate_dossier_directory(extracted, check_manifest=False)["checks"]
            self.assertIn("GeoPackage-CRS", [check["check"] for check in checks if check["status"] == "fout"])

            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            geojson_path = extracted / "gis" / "measures.geojson"
            geojson = json.loads(geojson_path.read_text(encoding="utf-8"))
            point = next(item for item in geojson["features"] if item["geometry"]["type"] == "Point")
            point["geometry"]["coordinates"] = [135808.245, 455263.000]
            geojson_path.write_text(json.dumps(geojson), encoding="utf-8")
            checks = validate_dossier_directory(extracted, check_manifest=False)["checks"]
            self.assertIn("gis/measures.geojson", [check["check"] for check in checks if check["status"] == "fout"])

    def test_empty_components_still_create_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, _ = build_archive(Path(tmp), "P", "S", {k: [] for k in ("overlays", "indicators", "measures", "alerts")})
            self.assertGreater(archive.stat().st_size, 0)

    def test_selected_api_alerts_and_overlay_geometry_reach_the_geopackage(self):
        """Gesimuleerde API-data: ophalen -> selectie -> pakket -> leesbare GIS-lagen."""
        point = {"type": "Point", "coordinates": [5.1, 52.1]}
        components = {
            "overlays": [{"id": 1, "name": "Vlak", "geometry": point}, {"id": 2, "name": "Raster"}],
            "indicators": [],
            "measures": [{"type": "Feature", "geometry": point,
                          "properties": {"id": 3, "name": "Park", "warnings": "Controleer park"}}],
            "panels": [{"type": "Feature", "geometry": point,
                        "properties": {"id": 4, "attributes": {"ATTENTION": [1]}}},
                       {"id": 5, "attributes": {"ATTENTION": [1]}}],
        }
        with patch.object(TygronClient, "fetch_component", side_effect=lambda name, *args: components[name]):
            data, warnings = TygronClient("https://engine.tygron.com", "test-token").fetch_all()
        selected = ScenarioService().select(ScenarioData.from_dict(data), selected_items={
            "overlays": ["id:1"], "alerts": ["id:measures-3", "id:panel-5"],
        }).to_dict()
        for crs, srs in (("EPSG:4326", 4326), ("EPSG:28992", 28992)):
            with self.subTest(crs=crs), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                archive, _ = build_archive(root, "API-test", "Selectie", selected,
                                           source="tygron", warnings=warnings, export_crs=crs)
                with zipfile.ZipFile(archive) as package:
                    package.extractall(root / "dossier")
                with closing(sqlite3.connect(root / "dossier/gis/scenario.gpkg")) as con:
                    alerts = con.execute("SELECT item_id, geom IS NOT NULL FROM alerts ORDER BY item_id").fetchall()
                    self.assertEqual(alerts, [("measures-3", 1), ("panel-5", 0)])
                    self.assertEqual(con.execute("SELECT item_id FROM overlays").fetchall(), [("1",)])
                    self.assertEqual(con.execute("SELECT srs_id FROM gpkg_geometry_columns WHERE table_name='alerts'")
                                     .fetchone(), (srs,))
                self.assertEqual(validate_archive(archive)["status"], "goedgekeurd")

    def test_each_nonspatial_overlay_has_an_explanation_in_the_dossier(self):
        cases = ((None, "rasterexport is uitgeschakeld"),
                 (Mock(side_effect=RuntimeError("niet beschikbaar")), "niet opgehaald"),
                 (Mock(return_value=b"test-raster"), "rasters/"))
        for fetcher, expected in cases:
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as tmp:
                data = {"overlays": [{"id": 11, "name": "Hitte", "minValue": 0, "maxValue": 40}]}
                archive, _ = build_archive(Path(tmp), "P", "S", data, raster_fetcher=fetcher)
                with zipfile.ZipFile(archive) as package:
                    messages = json.loads(package.read("metadata/exportlog.json"))["warnings"]
                    self.assertIn("Overlay 11 (Hitte): alleen als tabelrecord", messages[0])
                    self.assertIn("GDAL-rasterondersteuning", messages[0])
                    self.assertTrue(any(expected in message for message in messages))
                    self.assertIn("GDAL-rasterondersteuning", package.read("rapport/dossierrapport.html").decode())
                    if fetcher and not fetcher.side_effect:
                        self.assertIn("rasters/overlay_11_hitte.tif", package.namelist())
                        self.assertIn("rasters/overlay_11_hitte.qml", package.namelist())
                self.assertEqual(validate_archive(archive)["status"], "goedgekeurd")

    def test_validator_rejects_lost_alert_geometry_and_missing_geojson(self):
        for defect in ("null_geometry", "attribute_table", "missing_geojson", "empty_geojson"):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                archive, _ = build_archive(root, "P", "S", self.scenario["data"])
                with zipfile.ZipFile(archive) as package:
                    package.extractall(root / "dossier")
                dossier = root / "dossier"
                if defect in ("null_geometry", "attribute_table"):
                    with closing(sqlite3.connect(dossier / "gis/scenario.gpkg")) as con, con:
                        if defect == "null_geometry":
                            con.execute("UPDATE alerts SET geom=NULL")
                        else:
                            con.execute("DELETE FROM gpkg_geometry_columns WHERE table_name='alerts'")
                            con.execute("UPDATE gpkg_contents SET data_type='attributes', srs_id=NULL "
                                        "WHERE table_name='alerts'")
                    expected = "GeoPackage-alerts-geometrie"
                else:
                    geojson = dossier / "gis/alerts.geojson"
                    if defect == "missing_geojson":
                        geojson.unlink()
                    else:
                        geojson.write_text('{"type":"FeatureCollection","features":[]}', encoding="utf-8")
                    expected = "gis/alerts.geojson"
                result = validate_dossier_directory(dossier, check_manifest=False)
                self.assertEqual(result["status"], "afgekeurd")
                self.assertIn(expected, [check["check"] for check in result["checks"] if check["status"] == "fout"])

    def test_every_demo_scenario_can_be_archived(self):
        demo = load_demo()
        with tempfile.TemporaryDirectory() as tmp:
            for project in demo["projects"]:
                for scenario in project["scenarios"]:
                    with self.subTest(project=project["id"], scenario=scenario["id"]):
                        archive, summary = build_archive(
                            Path(tmp),
                            project["name"],
                            scenario["name"],
                            scenario["data"],
                        )
                        self.assertEqual(validate_archive(archive)["status"], "goedgekeurd")
                        self.assertEqual(
                            sum(summary["components"].values()),
                            sum(len(items) for items in scenario["data"].values()),
                        )

    def test_geometry_collection_is_written(self):
        data = {k: [] for k in ("overlays", "indicators", "measures", "alerts")}
        data["measures"] = [{
            "type": "Feature",
            "geometry": {
                "type": "GeometryCollection",
                "geometries": [
                    {"type": "Point", "coordinates": [5.1, 52.1]},
                    {"type": "LineString", "coordinates": [[5.1, 52.1], [5.2, 52.2]]},
                ],
            },
            "properties": {"id": 1, "name": "Combinatiemaatregel"},
        }]
        with tempfile.TemporaryDirectory() as tmp:
            archive, _ = build_archive(Path(tmp), "P", "S", data)
            with zipfile.ZipFile(archive) as zf:
                gpkg = Path(tmp) / "scenario.gpkg"
                gpkg.write_bytes(zf.read("gis/scenario.gpkg"))
            with closing(sqlite3.connect(gpkg)) as con:
                blob = con.execute("SELECT geom FROM measures").fetchone()[0]
            self.assertIsNotNone(blob)


if __name__ == "__main__":
    unittest.main()
