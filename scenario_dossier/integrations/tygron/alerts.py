"""Zet Tygron-waarschuwingen en panel-attenties om naar dossieralerts."""

from typing import Any

from ...coordinates import has_wgs84_coordinates

GEOMETRY_TYPES = {"Point", "MultiPoint", "LineString", "MultiLineString", "Polygon", "MultiPolygon",
                  "GeometryCollection"}


def _item_properties(item: dict[str, Any]) -> dict[str, Any]:
    if item.get("type") == "Feature":
        return item.get("properties", {})
    return item


def _geometry(value: Any) -> dict[str, Any] | None:
    """Geef alleen een bruikbare GeoJSON-geometrie in WGS 84 terug."""
    if not isinstance(value, dict) or value.get("type") not in GEOMETRY_TYPES:
        return None
    try:
        return value if has_wgs84_coordinates(value) else None
    except (KeyError, TypeError):
        return None


def _with_location(alert: dict[str, Any], geometry: Any) -> dict[str, Any]:
    if geometry := _geometry(geometry):
        return {"type": "Feature", "geometry": geometry, "properties": alert}
    return alert


def _warning_alert(component: str, item: dict[str, Any]) -> dict[str, Any] | None:
    props = _item_properties(item)
    warning = props.get("warnings") or props.get("warning") or props.get("failText")
    if not warning:
        return None
    alert = {
        "id": f"{component}-{props.get('id', 'onbekend')}",
        "name": f"Waarschuwing bij {props.get('name', component)}",
        "severity": "warning",
        "status": "open",
        "description": str(warning),
        "source": component,
    }
    # Een waarschuwing bij een maatregel krijgt de locatie van die maatregel.
    return _with_location(alert, item.get("geometry") if item.get("type") == "Feature" else None)


def _panel_alert(panel: dict[str, Any]) -> dict[str, Any] | None:
    props = _item_properties(panel)
    attention = (props.get("attributes") or {}).get("ATTENTION", [0])
    if not attention or float(attention[0]) <= 0:
        return None

    alert: dict[str, Any] = {
        "id": f"panel-{props.get('id', 'onbekend')}",
        "name": props.get("name") or "Tygron-attentie",
        "severity": "attention",
        "status": "open",
        "description": props.get("warnings") or props.get("text") or "Panel vraagt aandacht.",
        "source": "panels",
    }

    if panel.get("type") == "Feature":
        return _with_location(alert, panel.get("geometry"))
    return _with_location(alert, props.get("point") or props.get("polygons"))
