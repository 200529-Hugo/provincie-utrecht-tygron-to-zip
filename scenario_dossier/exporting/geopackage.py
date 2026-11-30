"""Binaire geometrie en GeoPackage-tabellen voor GIS-programma’s."""

from __future__ import annotations

import json
import re
import sqlite3
import struct
from contextlib import closing
from pathlib import Path
from typing import Any

from pyproj import CRS

from ..coordinates import EXPORT_CRS, WGS84, reproject_geometry
from .data import COMPONENTS, geometry, properties, _simple
from .styles import STYLED_COMPONENTS, vector_style

# Deze onderdelen zijn altijd een kaartlaag, ook als geen enkel record een locatie heeft.
SPATIAL_COMPONENTS = ("measures", "alerts")
BASE_COLUMNS = ("item_id", "name", "status", "value", "unit", "description", "source_json")
# Alleen sleutels die altijd in een vaste kolom staan. Terugvalsleutels zoals severity krijgen een eigen kolom.
MAPPED_KEYS = {"id", "name", "status", "value", "unit", "description", "geometry", "bbox", "crs"}
RESERVED_COLUMNS = {"fid", "geom", *BASE_COLUMNS}
MAX_ATTRIBUTE_COLUMNS = 60


def _wkb(geom: dict[str, Any]) -> bytes:
    """Schrijf de binaire geometrie volgens het WKB-bestandsformaat."""
    endian = b"\x01"
    kind = geom["type"]
    coords = geom.get("coordinates", [])

    if kind == "Point":
        return endian + struct.pack("<I2d", 1, coords[0], coords[1])


    if kind == "LineString":
        return endian + struct.pack("<II", 2, len(coords)) + b"".join(struct.pack("<2d", *p[:2]) for p in coords)


    if kind == "Polygon":
        rings = b""
        for ring in coords:
            rings += struct.pack("<I", len(ring)) + b"".join(struct.pack("<2d", *p[:2]) for p in ring)
        return endian + struct.pack("<II", 3, len(coords)) + rings


    if kind == "MultiPoint":
        return endian + struct.pack("<II", 4, len(coords)) + b"".join(
            _wkb({"type": "Point", "coordinates": p}) for p in coords
        )


    if kind == "MultiLineString":
        return endian + struct.pack("<II", 5, len(coords)) + b"".join(
            _wkb({"type": "LineString", "coordinates": p}) for p in coords
        )


    if kind == "MultiPolygon":
        return endian + struct.pack("<II", 6, len(coords)) + b"".join(
            _wkb({"type": "Polygon", "coordinates": p}) for p in coords
        )


    if kind == "GeometryCollection":
        geometries = geom.get("geometries", [])
        return endian + struct.pack("<II", 7, len(geometries)) + b"".join(_wkb(item) for item in geometries)


    raise ValueError(f"Niet-ondersteund geometrietype: {kind}")


def _gpkg_geometry(geom: dict[str, Any], srs_id: int = 4326) -> bytes:
    """Voeg de GeoPackage-header toe aan de binaire geometrie."""
    return b"GP" + bytes((0, 1)) + struct.pack("<i", srs_id) + _wkb(geom)


def create_geopackage(path: Path, data: dict[str, list[dict[str, Any]]], export_crs: str = WGS84) -> None:
    """Schrijf alle componenten naar een GIS-bestand met vaste tabellen."""
    with closing(sqlite3.connect(path)) as con, con:
        _write_geopackage(con, data, export_crs)


def _write_geopackage(con: sqlite3.Connection, data: dict, export_crs: str) -> None:
    srs_id = EXPORT_CRS[export_crs]
    con.executescript("""
        PRAGMA application_id=1196437808;
        PRAGMA user_version=10300;
        CREATE TABLE gpkg_spatial_ref_sys (srs_name TEXT NOT NULL, srs_id INTEGER NOT NULL PRIMARY KEY, organization TEXT NOT NULL, organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT);
        CREATE TABLE gpkg_contents (table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE, description TEXT DEFAULT '', last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')), min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER);
        CREATE TABLE gpkg_geometry_columns (table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL, PRIMARY KEY (table_name, column_name));
    """)


    con.executemany("INSERT INTO gpkg_spatial_ref_sys VALUES (?,?,?,?,?,?)", [
        ("Undefined Cartesian", -1, "NONE", -1, "undefined", None),
        ("Undefined Geographic", 0, "NONE", 0, "undefined", None),
        ("WGS 84", 4326, "EPSG", 4326,
         'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]]',
         "longitude/latitude coordinates in decimal degrees on WGS 84"),
    ])
    if export_crs != WGS84:
        crs = CRS.from_epsg(srs_id)
        con.execute("INSERT INTO gpkg_spatial_ref_sys VALUES (?,?,?,?,?,?)",
                    (crs.name, srs_id, "EPSG", srs_id, crs.to_wkt("WKT1_GDAL"), crs.name))


    for name in COMPONENTS:
        items = data.get(name, [])
        spatial = name in SPATIAL_COMPONENTS or any(geometry(i) for i in items)
        extra = _attribute_columns([properties(item) for item in items])

        columns = [
            "fid INTEGER PRIMARY KEY AUTOINCREMENT",
            "item_id TEXT",
            "name TEXT",
            "status TEXT",
            "value TEXT",
            "unit TEXT",
            "description TEXT",
            "source_json TEXT"
        ] + [f'"{column}" {sql_type}' for _, column, sql_type in extra]
        if spatial:
            columns.append("geom BLOB")
        con.execute(f'CREATE TABLE "{name}" ({", ".join(columns)})')
        con.execute(
            "INSERT INTO gpkg_contents(table_name,data_type,identifier,description,srs_id) VALUES (?,?,?,?,?)",
            (name, "features" if spatial else "attributes", name, f"Tygron {name}", srs_id if spatial else None)
        )
        if spatial:
            con.execute(
                "INSERT INTO gpkg_geometry_columns VALUES (?,?,?,?,?,?)",
                (name, "geom", "GEOMETRY", srs_id, 0, 0)
            )


        names = list(BASE_COLUMNS) + [f'"{column}"' for _, column, _ in extra]
        for item in items:
            p = properties(item)
            vals = (
                str(p.get("id", "")),
                str(p.get("name", p.get("shortName", ""))),
                str(p.get("status", p.get("severity", ""))),
                str(p.get("value", p.get("currentValue", ""))),
                str(p.get("unit", "")),
                str(p.get("description", p.get("warnings", ""))),
                json.dumps(p, ensure_ascii=False, separators=(",", ":"))
            ) + tuple(_column_value(p.get(key)) for key, _, _ in extra)
            row_names = names
            if spatial:
                geom = geometry(item)
                vals += (_gpkg_geometry(reproject_geometry(geom, WGS84, export_crs), srs_id) if geom else None,)
                row_names = names + ["geom"]
            con.execute(
                f'INSERT INTO "{name}"({",".join(row_names)}) VALUES ({",".join("?" * len(row_names))})', vals
            )

    _write_layer_styles(con)


def _attribute_columns(items: list[dict[str, Any]]) -> list[tuple[str, str, str]]:
    """Kies extra kolommen voor Tygron-eigenschappen die nog geen vaste kolom hebben.

    Geeft per eigenschap de bronsleutel, de kolomnaam en het SQLite-type terug.
    """
    keys: list[str] = []
    for item in items:
        keys.extend(key for key in item if key not in MAPPED_KEYS and key not in keys)
    used = set(RESERVED_COLUMNS)
    columns = []
    for key in keys[:MAX_ATTRIBUTE_COLUMNS]:
        column = re.sub(r"[^a-z0-9_]+", "_", key.lower()).strip("_") or "veld"
        if column in used:
            column = f"tygron_{column}"
        base, number = column, 2
        while column in used:
            column, number = f"{base}_{number}", number + 1
        used.add(column)
        values = [item[key] for item in items if item.get(key) is not None]
        if values and all(isinstance(value, bool) for value in values):
            sql_type = "INTEGER"
        elif values and all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in values):
            sql_type = "REAL"
        else:
            sql_type = "TEXT"
        columns.append((key, column, sql_type))
    return columns


def _column_value(value: Any) -> Any:
    if isinstance(value, bool):
        return int(value)
    return _simple(value)


def _write_layer_styles(con: sqlite3.Connection) -> None:
    """Sla een standaardopmaak op die QGIS automatisch gebruikt bij het openen van een laag."""
    con.execute("""
        CREATE TABLE layer_styles (
            id INTEGER PRIMARY KEY AUTOINCREMENT, f_table_catalog TEXT(256), f_table_schema TEXT(256),
            f_table_name TEXT(256), f_geometry_column TEXT(256), styleName TEXT(30), styleQML TEXT,
            styleSLD TEXT, useAsDefault BOOLEAN, description TEXT, owner TEXT(30), ui TEXT(30),
            update_time DATETIME DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')))
    """)
    con.execute(
        "INSERT INTO gpkg_contents(table_name,data_type,identifier,description) VALUES (?,?,?,?)",
        ("layer_styles", "attributes", "layer_styles", "Standaardopmaak voor QGIS")
    )
    for name in STYLED_COMPONENTS:
        con.execute(
            "INSERT INTO layer_styles(f_table_catalog,f_table_schema,f_table_name,f_geometry_column,styleName,"
            "styleQML,styleSLD,useAsDefault,description,owner,ui) VALUES ('','',?,'geom',?,?,'',1,?,'','')",
            (name, f"ScenarioDossier {name}", vector_style(name), "Kleuren zoals in de ScenarioDossier-kaart")
        )
