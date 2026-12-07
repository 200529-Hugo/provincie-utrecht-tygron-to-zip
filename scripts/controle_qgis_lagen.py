"""Lees een uitgepakt dossier met echte QGIS-providers, zonder het dossier te wijzigen.

Start met de Python uit een QGIS-installatie. Dit script vereist geen GDAL/QGIS in de webapp.
"""

import argparse
from collections import Counter
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# GDAL mag tijdens het renderen geen statistiekbestanden aan het dossier toevoegen.
os.environ["GDAL_PAM_ENABLED"] = "NO"

from qgis.core import (  # noqa: E402
    Qgis, QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform,
    QgsJsonUtils, QgsMapRendererParallelJob, QgsMapSettings, QgsProject,
    QgsRasterLayer, QgsReferencedRectangle, QgsVectorLayer,
)
from qgis.PyQt.QtCore import QSize  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402


def check_layers(root: Path, output: Path) -> dict:
    metadata = json.loads((root / "metadata/dossier.json").read_text(encoding="utf-8"))
    project = QgsProject.instance()
    project.setCrs(QgsCoordinateReferenceSystem(metadata["crs"]))
    results = []
    map_layers = []
    for component in ("overlays", "indicators", "measures", "alerts"):
        source = json.loads((root / "bron" / f"{component}.json").read_text(encoding="utf-8"))
        layer = QgsVectorLayer(f"{root / 'gis/scenario.gpkg'}|layername={component}", component, "ogr")
        assert layer.isValid(), f"{component}: {layer.error().message()}"
        expected_ids = Counter(str(item.get("properties", item).get("id", "")) for item in source)
        features = list(layer.getFeatures())
        assert Counter(feature["item_id"] for feature in features) == expected_ids, component
        expected_geometries = [item["geometry"] for item in source if item.get("geometry")]
        spatial = [feature for feature in features if feature.hasGeometry()]
        assert len(spatial) == len(expected_geometries), f"{component}: ontbrekende geometrie"
        if component in ("measures", "alerts") or expected_geometries:
            assert layer.isSpatial(), f"{component}: geen kaartlaag"
            assert layer.crs().authid() == metadata["crs"], component
            transform = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"),
                                               layer.crs(), project)
            # Vergelijk ook ligging en geometrietype per geselecteerd bronrecord.
            for item, feature in zip(source, features):
                if not item.get("geometry"):
                    assert not feature.hasGeometry(), component
                    continue
                expected = QgsJsonUtils.geometryFromGeoJson(json.dumps(item["geometry"]))
                expected.transform(transform)
                actual = feature.geometry()
                assert not actual.isEmpty() and actual.isGeosValid(), component
                assert actual.wkbType() == expected.wkbType(), component
                tolerance = 0.1 if metadata["crs"] == "EPSG:28992" else 1e-8
                assert actual.hausdorffDistance(expected) <= tolerance, f"{component}: verkeerde ligging"
            if spatial:
                map_layers.append(layer)
        project.addMapLayer(layer)
        results.append({"layer": component, "valid": True, "records": len(features),
                        "geometries": len(spatial), "crs": layer.crs().authid()})

    for raster in sorted((root / "rasters").glob("*.tif")):
        layer = QgsRasterLayer(str(raster), raster.stem, "gdal")
        assert layer.isValid(), f"Raster niet leesbaar: {raster.name}"
        assert layer.crs().isValid(), f"Raster zonder CRS: {raster.name}"
        assert layer.width() > 0 and layer.height() > 0, raster.name
        project.addMapLayer(layer)
        map_layers.append(layer)
        results.append({"layer": raster.name, "valid": True, "crs": layer.crs().authid(),
                        "width": layer.width(), "height": layer.height()})

    output.mkdir(parents=True, exist_ok=True)
    if map_layers:
        settings = QgsMapSettings()
        settings.setLayers(map_layers)
        settings.setDestinationCrs(project.crs())
        settings.setOutputSize(QSize(1200, 800))
        settings.setBackgroundColor(QColor("white"))
        extent = settings.fullExtent()
        extent.scale(1.15)
        settings.setExtent(extent)
        job = QgsMapRendererParallelJob(settings)
        job.start()
        job.waitForFinished()
        assert not job.errors(), str(job.errors())
        assert job.renderedImage().save(str(output / "kaart.png")), "Kaart niet opgeslagen"
        project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(extent, project.crs()))
    project_file = output / "controle.qgz"
    assert project.write(str(project_file)), "QGIS-project niet opgeslagen"
    count = len(project.mapLayers())
    project.clear()
    assert project.read(str(project_file)), "QGIS-project niet opnieuw te openen"
    assert len(project.mapLayers()) == count and all(layer.isValid() for layer in project.mapLayers().values())
    project.clear()
    return {"qgis": Qgis.QGIS_VERSION, "source": metadata["source"], "project": metadata["project"],
            "crs": metadata["crs"], "status": "goedgekeurd", "layers": results,
            "project_reopened": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dossier", type=Path, help="Uitgepakt dossier")
    parser.add_argument("--output", type=Path, required=True, help="Map buiten het dossier voor bewijsbestanden")
    args = parser.parse_args()
    root, output = args.dossier.resolve(), args.output.resolve()
    if output == root or root in output.parents:
        parser.error("Bewaar het bewijs buiten het dossier, zodat het manifest geldig blijft.")
    app = QgsApplication([], False)
    app.initQgis()
    try:
        result = check_layers(root, output)
        text = json.dumps(result, ensure_ascii=False, indent=2)
        (output / "qgis-controle.json").write_text(text + "\n", encoding="utf-8")
        print(text)
    finally:
        QgsProject.instance().clear()
        app.exitQgis()


if __name__ == "__main__":
    main()
