"""GeoPackage-lagen, extra Tygron-attributen en QGIS-opmaak (Trello #111, #112 en #114)."""

import sqlite3
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import closing
from pathlib import Path

from scenario_dossier.exporting.geopackage import _attribute_columns, create_geopackage
from scenario_dossier.exporting.styles import raster_style, vector_style

DATA = {
    "overlays": [{"id": 11, "name": "Hitte", "type": "HEAT", "minValue": 28.4, "maxValue": 39.1, "visible": True,
                  "legend": [{"value": 30, "label": "koel"}, {"value": 38, "label": "warm"}]}],
    "indicators": [{"id": 21, "name": "Groen", "value": 84.2, "unit": "%", "target": 75}],
    "measures": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [5.11, 52.08]},
                  "properties": {"id": 31, "name": "Park", "cost": 3200000, "Function Type": "PARK"}}],
    "alerts": [{"id": 41, "name": "Zonder locatie", "severity": "hoog", "status": "open"}],
}


class GeoPackageLayerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "scenario.gpkg"
        create_geopackage(self.path, DATA)

    def query(self, sql):
        with closing(sqlite3.connect(self.path)) as con:
            return con.execute(sql).fetchall()

    def test_measures_and_alerts_are_map_layers_even_without_locations(self):
        self.assertEqual(self.query("SELECT table_name FROM gpkg_geometry_columns ORDER BY table_name"),
                         [("alerts",), ("measures",)])
        self.assertEqual(self.query("SELECT name, geom FROM alerts"), [("Zonder locatie", None)])

    def test_tygron_attributes_get_their_own_typed_columns(self):
        columns = {row[1]: row[2] for row in self.query('PRAGMA table_info("measures")')}
        self.assertEqual(columns["cost"], "REAL")
        self.assertEqual(columns["function_type"], "TEXT")
        self.assertEqual(self.query("SELECT cost, function_type FROM measures"), [(3200000.0, "PARK")])
        self.assertEqual(self.query("SELECT severity FROM alerts"), [("hoog",)])
        self.assertEqual(self.query("SELECT minvalue, visible FROM overlays"), [(28.4, 1)])
        self.assertIn('"value":30', self.query("SELECT legend FROM overlays")[0][0])

    def test_column_names_never_collide_with_fixed_columns(self):
        columns = _attribute_columns([{"Name ": "x", "geom": 1, "fid": 2, "cost": None, "a-b": "y", "a_b": "z"}])
        self.assertEqual([column for _, column, _ in columns], ["tygron_name", "tygron_geom", "tygron_fid", "cost",
                                                               "a_b", "tygron_a_b"])
        self.assertEqual(columns[3][2], "TEXT")

    def test_layer_styles_hold_a_default_qgis_style_per_map_layer(self):
        rows = self.query("SELECT f_table_name, f_geometry_column, useAsDefault, styleQML FROM layer_styles")
        self.assertEqual({row[0] for row in rows}, {"measures", "alerts"})
        for _, column, default, qml in rows:
            self.assertEqual((column, default), ("geom", 1))
            renderer = ET.fromstring(qml.split(">", 1)[1]).find("renderer-v2")
            self.assertEqual(renderer.get("type"), "RuleRenderer")
            self.assertEqual(len(renderer.find("rules")), 3)
        self.assertIn(("layer_styles", "attributes"), self.query("SELECT table_name, data_type FROM gpkg_contents"))


class StyleTests(unittest.TestCase):
    def test_vector_styles_use_the_map_colors(self):
        self.assertIn("236,0,0,56", vector_style("measures"))
        self.assertIn('value="dash"', vector_style("alerts"))

    def test_raster_style_uses_legend_values_and_colors(self):
        qml = raster_style({"unit": "°C", "minValue": 28, "maxValue": 39,
                            "legend": [{"value": 38, "label": "warm", "color": "#ff0000"},
                                       {"value": 30, "label": "koel", "color": [0, 0, 255]}]})
        items = ET.fromstring(qml.split(">", 1)[1]).findall(".//item")
        self.assertEqual([(item.get("value"), item.get("color"), item.get("label")) for item in items],
                         [("30.0", "#0000ff", "koel °C"), ("38.0", "#ff0000", "warm °C")])

    def test_raster_style_reads_tygron_integer_colors_and_captions(self):
        # Tygron codeert een kleur als ARGB-getal: -16777216 + r*65536 + g*256 + b.
        qml = raster_style({"legend": [{"value": 0, "caption": "droog", "color": -16777216 + 255 * 256},
                                       {"value": 10, "name": "nat", "color": -16777216 + 255}]})
        items = ET.fromstring(qml.split(">", 1)[1]).findall(".//item")
        self.assertEqual([(item.get("color"), item.get("label")) for item in items],
                         [("#00ff00", "droog"), ("#0000ff", "nat")])

    def test_raster_style_without_legend_uses_min_and_max_or_is_skipped(self):
        qml = raster_style({"minValue": 0, "maxValue": 70})
        self.assertEqual(len(ET.fromstring(qml.split(">", 1)[1]).findall(".//item")), 8)
        self.assertIsNone(raster_style({"name": "Zonder waarden"}))


if __name__ == "__main__":
    unittest.main()
