"""Proef: opent een overlay met Tygron-legenda in QGIS met dezelfde kleuren en legenda?

Drie stappen, elk met de juiste Python (zie docs/SYMBOLOGIE_PROEF.md):

1. ``raster``   (Python uit QGIS)  maakt een GeoTIFF met een verloop van 20 tot 40 in RD New.
2. ``dossier``  (projectomgeving)  maakt een dossier met die overlay, een Tygron-legenda en de demo-measures en -alerts.
3. ``controle`` (Python uit QGIS)  opent het uitgepakte dossier met echte QGIS-providers en vergelijkt de opmaak
   met de legenda uit ``bron/overlays.json``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Tygron-kleuren zijn ARGB-getallen: -16777216 + r*65536 + g*256 + b (https://support.tygron.com/wiki/Color).
LEGEND = [
    {"value": 20, "caption": "Geen hittestress", "color": -16777216 + 49 * 65536 + 130 * 256 + 189},
    {"value": 30, "caption": "Matig", "color": -16777216 + 254 * 65536 + 224 * 256 + 139},
    {"value": 40, "caption": "Sterk", "color": -16777216 + 215 * 65536 + 48 * 256 + 39},
]
OVERLAY = {"id": 21, "name": "Hittestress proef", "unit": "°C", "minValue": 20, "maxValue": 40, "legend": LEGEND}


def expected_color(color) -> str:
    return "#" + "".join(f"{part:02x}" for part in ((color >> 16) & 255, (color >> 8) & 255, color & 255))


def make_raster(path: Path) -> None:
    # Buiten de QGIS-app vindt GDAL de PROJ-database niet vanzelf.
    proj = Path(sys.executable).resolve().parents[1] / "Resources/qgis/proj"
    if (proj / "proj.db").exists():
        os.environ.setdefault("PROJ_DATA", str(proj))
    from osgeo import gdal, osr

    gdal.UseExceptions()

    size, cell = 100, 10.0
    driver = gdal.GetDriverByName("GTiff")
    data = driver.Create(str(path), size, size, 1, gdal.GDT_Float32)
    data.SetGeoTransform((135000.0, cell, 0, 456000.0, 0, -cell))
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(28992)
    data.SetProjection(srs.ExportToWkt())
    band = data.GetRasterBand(1)
    # Van west naar oost oplopend van 20 tot 40, zodat alle legendakleuren zichtbaar worden.
    row = [20 + 20 * x / (size - 1) for x in range(size)]
    import struct
    band.WriteRaster(0, 0, size, size, struct.pack(f"{size * size}f", *(row * size)))
    band.FlushCache()
    data = None


def make_dossier(raster: Path, output: Path) -> Path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from scenario_dossier.exporter import build_archive, load_demo

    demo = load_demo()["projects"][0]["scenarios"][0]["data"]
    data = {"overlays": [OVERLAY], "indicators": [], "measures": demo["measures"], "alerts": demo["alerts"]}
    output.mkdir(parents=True, exist_ok=True)
    archive, _ = build_archive(output, "Symbologie-proef", "Tygron-legenda", data,
                               raster_fetcher=lambda overlay_id: raster.read_bytes(), export_crs="EPSG:28992")
    return archive


def check(root: Path, output: Path) -> dict:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["GDAL_PAM_ENABLED"] = "NO"
    from qgis.core import (Qgis, QgsApplication, QgsMapRendererParallelJob, QgsMapSettings, QgsProject,
                           QgsRasterLayer, QgsVectorLayer)
    from qgis.PyQt.QtCore import QSize
    from qgis.PyQt.QtGui import QColor

    app = QgsApplication([], False)
    app.initQgis()
    try:
        source = {str(item["id"]): item for item in json.loads((root / "bron/overlays.json").read_text("utf-8"))}
        project = QgsProject.instance()
        result = {"qgis": Qgis.QGIS_VERSION, "rasters": [], "vectors": []}
        layers = []
        for component in ("measures", "alerts"):
            layer = QgsVectorLayer(f"{root / 'gis/scenario.gpkg'}|layername={component}", component, "ogr")
            assert layer.isValid(), component
            renderer = layer.renderer()
            labels = [rule.label() for rule in renderer.rootRule().children()]
            assert renderer.type() == "RuleRenderer" and labels == ["Vlakken", "Lijnen", "Punten"], component
            layers.append(layer)
            result["vectors"].append({"layer": component, "renderer": renderer.type(), "legend": labels})
        for tif in sorted((root / "rasters").glob("*.tif")):
            overlay = source[tif.stem.split("_")[1]]
            layer = QgsRasterLayer(str(tif), tif.stem, "gdal")
            assert layer.isValid(), tif.name
            renderer = layer.renderer()
            assert renderer.type() == "singlebandpseudocolor", f"{tif.name}: opmaak niet geladen ({renderer.type()})"
            ramp = renderer.shader().rasterShaderFunction()
            items = [(item.value, item.color.name(), item.label) for item in ramp.colorRampItemList()]
            unit = overlay.get("unit", "")
            expected = [(float(entry["value"]), expected_color(entry["color"]), f"{entry['caption']} {unit}".strip())
                        for entry in sorted(overlay["legend"], key=lambda entry: entry["value"])]
            assert items == expected, f"{tif.name}: {items} != {expected}"
            legend = [label for label, _ in renderer.legendSymbologyItems()]
            assert legend == [label for _, _, label in expected], legend
            # In QgsMapSettings ligt de eerste laag bovenop. Het raster hoort onder de vectorlagen.
            layers.append(layer)
            result["rasters"].append({"layer": tif.name, "renderer": renderer.type(), "ramp": ramp.colorRampType(),
                                      "legend": [{"value": v, "color": c, "label": lbl} for v, c, lbl in items]})
        for layer in layers:
            project.addMapLayer(layer)
        settings = QgsMapSettings()
        settings.setLayers(layers)
        settings.setDestinationCrs(layers[-1].crs())
        settings.setOutputSize(QSize(900, 700))
        settings.setBackgroundColor(QColor("white"))
        settings.setExtent(layers[-1].extent())
        job = QgsMapRendererParallelJob(settings)
        job.start()
        job.waitForFinished()
        assert not job.errors(), str(job.errors())
        output.mkdir(parents=True, exist_ok=True)
        assert job.renderedImage().save(str(output / "kaart.png"))
        result["status"] = "goedgekeurd"
        (output / "symbologie-controle.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                                         encoding="utf-8")
        return result
    finally:
        QgsProject.instance().clear()
        app.exitQgis()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="step", required=True)
    sub.add_parser("raster").add_argument("tif", type=Path)
    dossier = sub.add_parser("dossier")
    dossier.add_argument("tif", type=Path)
    dossier.add_argument("output", type=Path)
    control = sub.add_parser("controle")
    control.add_argument("dossier", type=Path, help="Uitgepakt dossier")
    control.add_argument("--output", type=Path, required=True, help="Map buiten het dossier voor bewijs")
    args = parser.parse_args()
    if args.step == "raster":
        make_raster(args.tif)
    elif args.step == "dossier":
        print(make_dossier(args.tif.resolve(), args.output.resolve()))
    else:
        print(json.dumps(check(args.dossier.resolve(), args.output.resolve()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
