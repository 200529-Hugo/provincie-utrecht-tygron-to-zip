"""De volgorde waarin dossierbestanden worden gemaakt en gecontroleerd."""

from __future__ import annotations

import secrets
import shutil
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..coordinates import EXPORT_CRS, WGS84, has_wgs84_coordinates
from ..validation import validate_dossier_directory
from .data import COMPONENTS, feature, geometry, properties, sha256_file, slug, _dossier_fields, _write_csv, _write_json
from .geopackage import create_geopackage
from .progress import ProgressCallback, export_step
from .styles import raster_style
from .report import _report_html


def build_archive(
        output_dir: Path,
        project: str,
        scenario: str,
        data: dict[str, list[dict[str, Any]]],
        notes: str = "",
        source: str = "demo",
        warnings: list[str] | None = None,
        raster_fetcher=None,
        dossier_fields: dict[str, Any] | None = None,
        *,
        export_crs: str = WGS84,
        source_crs: str | None = None,
        progress: ProgressCallback | None = None,
) -> tuple[Path, dict[str, Any]]:
    """Bouw het dossier, controleer het en verpak alle bestanden in een ZIP."""
    if export_crs not in EXPORT_CRS:
        raise ValueError("Kies WGS 84 of RD New als export-CRS.")
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%S.%fZ")
    # Het willekeurige deel maakt de naam niet te raden (Trello #119).
    archive_name = (f"{slug(project)}_{slug(scenario)}_{stamp}_epsg{EXPORT_CRS[export_crs]}_"
                    f"{secrets.token_hex(4)}.zip")
    output_dir.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=".scenario-dossier-", dir=output_dir))
    try:
        with export_step("prepare", progress):
            for folder in ("metadata", "bron", "gis", "tabellen", "rasters", "rapport"):
                (work / folder).mkdir()
            selected = {name: list(data.get(name, [])) for name in COMPONENTS}
            fields = _dossier_fields(dossier_fields)
            metadata = _metadata(project, scenario, now, source, source_crs, export_crs, selected, notes, fields)
            _write_json(work / "metadata" / "dossier.json", metadata)
            export_warnings = list(warnings or [])

        with export_step("tables", progress):
            for name, items in selected.items():
                _write_json(work / "bron" / f"{name}.json", items)
                _write_csv(work / "tabellen" / f"{name}.csv", items)
                spatial = []
                for item in items:
                    if geom := geometry(item):
                        if not has_wgs84_coordinates(geom):
                            raise ValueError("Het scenario bevat ongeldige WGS 84-coördinaten.")
                        spatial.append({key: value for key, value in feature(item).items() if key != "crs"})
                if spatial:
                    _write_json(work / "gis" / f"{name}.geojson", {"type": "FeatureCollection", "name": name,
                                                                   "features": spatial})

        with export_step("rasters", progress):
            for overlay in selected["overlays"]:
                p = properties(overlay)
                label = f"Overlay {p.get('id', 'zonder ID')} ({p.get('name', 'onbenoemd')})"
                if not geometry(overlay):
                    export_warnings.append(
                        f"{label}: alleen als tabelrecord in GeoPackage; de bron levert geen vectorgeometrie. "
                        "Rasterlagen worden niet in GeoPackage ingebed omdat deze export geen "
                        "GDAL-rasterondersteuning heeft. Beschikbare rasters staan afzonderlijk in rasters/."
                    )
                if not raster_fetcher:
                    export_warnings.append(f"{label}: geen GeoTIFF opgehaald; rasterexport is uitgeschakeld "
                                           "of deze bron biedt geen rasterdownload.")
                    continue
                if p.get("id") is None:
                    export_warnings.append(f"{label}: geen GeoTIFF opgehaald omdat het overlay-ID ontbreekt.")
                    continue
                try:
                    content = raster_fetcher(int(p["id"]))
                except Exception as exc:
                    export_warnings.append(f"GeoTIFF overlay {p['id']} niet opgehaald: {exc}")
                    continue
                stem = f"overlay_{p['id']}_{slug(str(p.get('name', 'overlay')))}"
                (work / "rasters" / f"{stem}.tif").write_bytes(content)
                # QGIS leest een .qml met dezelfde naam automatisch als opmaak van het raster.
                if style := raster_style(p):
                    (work / "rasters" / f"{stem}.qml").write_text(style, encoding="utf-8")

        with export_step("geopackage", progress):
            create_geopackage(work / "gis" / "scenario.gpkg", selected, export_crs)

        with export_step("report", progress):
            _write_json(
                work / "metadata" / "exportlog.json",
                {"status": "completed", "warnings": export_warnings}
            )
            (work / "rapport" / "dossierrapport.html").write_text(
                _report_html(metadata, selected, export_warnings),
                encoding="utf-8",
            )
            (work / "README.txt").write_text(_readme(project, scenario, now, source_crs, export_crs), encoding="utf-8")

        with export_step("validation", progress):
            validation = validate_dossier_directory(work, check_manifest=False)
            _write_json(work / "metadata" / "validatierapport.json", validation)
            if validation["status"] != "goedgekeurd":
                raise ValueError("Het dossier is niet door de automatische validatie gekomen.")

        with export_step("package", progress):
            manifest_lines = []
            for file in sorted(p for p in work.rglob("*") if p.is_file() and p.name != "manifest-sha256.txt"):
                manifest_lines.append(
                    f"{sha256_file(file)}  {file.relative_to(work).as_posix()}")
            (work / "metadata" / "manifest-sha256.txt").write_text("\n".join(manifest_lines) + "\n",
                                                                   encoding="utf-8")
            archive = output_dir / archive_name
            files = sorted(p for p in work.rglob("*") if p.is_file())
            staged_archive = work / archive_name
            with zipfile.ZipFile(staged_archive, "w", zipfile.ZIP_DEFLATED) as zf:
                for file in files:
                    zf.write(file, file.relative_to(work))
            staged_archive.replace(archive)
        return archive, metadata | {
            "warnings": export_warnings,
            "validation": validation["status"],
            "size": archive.stat().st_size,
        }
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _metadata(project, scenario, now, source, source_crs, export_crs, selected, notes, fields) -> dict[str, Any]:
    return {
        "schema": "nl.provincie-utrecht.scenariodossier/1.0",
        "project": project,
        "scenario": scenario,
        "exported_at": now.isoformat(),
        "source": source,
        "source_crs": source_crs,
        "crs": export_crs,
        "geojson_crs": WGS84,
        "components": {name: len(selected[name]) for name in COMPONENTS},
        "notes": notes,
        "record": {
            "reference": fields["reference"],
            "owner": fields["owner"],
            "author": fields["author"],
            "classification": fields["classification"],
            "retention_period": fields["retention_period"],
        },
        "decision": {
            "date": fields["decision_date"],
            "status": fields["decision_status"],
            "selected_scenario": scenario,
            "alternatives": fields["alternatives"],
            "rationale": notes,
        },
        "software": "ScenarioDossier 1.0.0",
        "token_archived": False,
    }


def _readme(project, scenario, now, source_crs, export_crs) -> str:
    return (
        f"SCENARIODOSSIER\n\nProject: {project}\nScenario: {scenario}\nExportmoment (UTC): {now.isoformat()}\n"
        f"Bron-CRS: {source_crs or 'onbekend'}\nGeoPackage: {export_crs}\n"
        f"GeoJSON en vectorgeometrie in bron/: {WGS84} (lengtegraad, breedtegraad)\n"
        "GeoTIFF: coördinatenstelsel van het ontvangen raster.\n"
        "Opmaak: measures en alerts openen in QGIS met de kleuren van de ScenarioDossier-kaart. "
        "Een .qml-bestand naast een GeoTIFF bevat de kleurenschaal van die overlay.\n\n"
        "WERKEN IN QGIS\n"
        "1. Pak het ZIP-bestand uit en wijzig niets in de map, anders klopt het manifest niet meer.\n"
        f"2. Zet het project-CRS op {export_crs}.\n"
        "3. Sleep measures en alerts uit gis/scenario.gpkg naar de kaart. De opmaak laadt automatisch.\n"
        "4. Overlays en indicators zonder vectorgeometrie zijn tabellen. Alle Tygron-eigenschappen staan in eigen kolommen.\n"
        "5. Sleep een .tif uit rasters/ naar de kaart. Het .qml-bestand met dezelfde naam geeft de kleurenschaal.\n"
        "6. Sla eigen opmaak op in een QGIS-project buiten deze map.\n\n"
        "OVERLAYS EN ALERTS\n"
        "Alerts met locatie staan als vectorgeometrie in de laag alerts; alerts zonder locatie blijven tabelrecords.\n"
        "Overlayrasters worden niet ingebed in het GeoPackage: deze export heeft geen GDAL-rasterondersteuning. "
        "Gebruik de losse GeoTIFF-lagen. Per geselecteerde overlay vermelden metadata/exportlog.json en het "
        "dossierrapport waarom een kaartlaag ontbreekt en of de rasterdownload is overgeslagen of mislukt.\n\n"
        "Open rapport/dossierrapport.html voor een leesbaar overzicht. "
        "Open gis/scenario.gpkg in QGIS of ArcGIS Pro. Zie de projectdocumentatie voor de volledige "
        "werkinstructie. Controleer metadata/manifest-sha256.txt om bestandsintegriteit vast te stellen.\n"
    )
