"""QGIS-opmaak (QML) voor de lagen en rasters in een dossier."""

from __future__ import annotations

from typing import Any
from xml.sax.saxutils import quoteattr

STYLED_COMPONENTS = ("measures", "alerts")

# Dezelfde kleuren als de kaart in ScenarioDossier.
_VECTOR = {
    "measures": {
        "fill": ("236,0,0,56", "169,0,0,255"),
        "line": ("35,27,27,230", "1", "solid"),
        "marker": ("35,27,27,255", "2.4"),
    },
    "alerts": {
        "fill": ("246,190,0,97", "236,0,0,255"),
        "line": ("236,0,0,255", "1", "dash"),
        "marker": ("236,0,0,255", "2.8"),
    },
}
# Oplopende kleuren voor een overlay zonder eigen kleuren in de legenda.
_RAMP = ("255,255,204", "255,237,160", "254,217,118", "254,178,76", "253,141,60", "252,78,42", "227,26,28",
         "177,0,38")


def _option(name: str, value: str) -> str:
    return f'<Option name="{name}" type="QString" value={quoteattr(value)}/>'


def _symbol(kind: str, index: int, layer_class: str, options: dict[str, str]) -> str:
    body = "".join(_option(name, value) for name, value in options.items())
    return (f'<symbol type="{kind}" name="{index}" alpha="1" clip_to_extent="1" force_rhr="0">'
            f'<layer class="{layer_class}" enabled="1" locked="0" pass="0"><Option type="Map">{body}</Option>'
            '</layer></symbol>')


def vector_style(component: str) -> str:
    """Regelgebaseerde opmaak, zodat vlakken, lijnen en punten in één laag elk een eigen symbool krijgen."""
    colors = _VECTOR[component]
    fill_color, outline = colors["fill"]
    line_color, line_width, line_style = colors["line"]
    marker_color, marker_size = colors["marker"]
    symbols = [
        _symbol("fill", 0, "SimpleFill", {"color": fill_color, "outline_color": outline,
                                          "outline_width": "0.4", "outline_width_unit": "MM",
                                          "style": "solid"}),
        _symbol("line", 1, "SimpleLine", {"line_color": line_color, "line_width": line_width,
                                          "line_width_unit": "MM", "line_style": line_style}),
        _symbol("marker", 2, "SimpleMarker", {"color": marker_color, "name": "circle", "size": marker_size,
                                              "size_unit": "MM", "outline_color": "255,255,255,255",
                                              "outline_width": "0.5", "outline_width_unit": "MM"}),
    ]
    rules = [("Vlakken", "geometry_type($geometry) = 'Polygon'", 0),
             ("Lijnen", "geometry_type($geometry) = 'Line'", 1),
             ("Punten", "geometry_type($geometry) = 'Point'", 2)]
    rule_xml = "".join(
        f'<rule key="{{{component}-{index}}}" label={quoteattr(label)} filter={quoteattr(expression)} '
        f'symbol="{index}"/>'
        for label, expression, index in rules
    )
    return ('<!DOCTYPE qgis PUBLIC \'http://mrcc.com/qgis.dtd\' \'SYSTEM\'>'
            '<qgis version="3.44" styleCategories="Symbology">'
            '<renderer-v2 type="RuleRenderer" symbollevels="0" enableorderby="0" forceraster="0">'
            f'<rules key="{{{component}-root}}">{rule_xml}</rules>'
            f'<symbols>{"".join(symbols)}</symbols>'
            '</renderer-v2></qgis>')


def _legend_color(entry: dict[str, Any]) -> str | None:
    """Lees een kleur uit een legenda-item als die er is (#rrggbb, [r, g, b], {r, g, b} of een Tygron-getal).

    Tygron slaat een kleur op als één ARGB-geheel getal, bijvoorbeeld -16777216 voor zwart
    (https://support.tygron.com/wiki/Color). Alleen rood, groen en blauw worden gebruikt.
    """
    color = entry.get("color")
    if isinstance(color, int) and not isinstance(color, bool):
        value = color & 0xFFFFFF
        return f"{value >> 16 & 255},{value >> 8 & 255},{value & 255}"
    if isinstance(color, str) and len(color) in (7, 9) and color.startswith("#"):
        try:
            return ",".join(str(int(color[i:i + 2], 16)) for i in (1, 3, 5))
        except ValueError:
            return None
    if isinstance(color, (list, tuple)) and len(color) >= 3 and all(isinstance(v, (int, float)) for v in color[:3]):
        return ",".join(str(int(v)) for v in color[:3])
    if isinstance(color, dict) and all(isinstance(color.get(k), (int, float)) for k in "rgb"):
        return ",".join(str(int(color[k])) for k in "rgb")
    return None


def raster_style(overlay: dict[str, Any]) -> str | None:
    """Kleurenschaal voor een GeoTIFF van een overlay, op basis van de legenda of minimum en maximum.

    Geeft None terug als de overlay geen bruikbare waarden heeft.
    """
    legend = [entry for entry in overlay.get("legend") or []
              if isinstance(entry, dict) and isinstance(entry.get("value"), (int, float))]
    stops: list[tuple[float, str, str]] = []
    if legend:
        legend.sort(key=lambda entry: entry["value"])
        for index, entry in enumerate(legend):
            ramp = _RAMP[round(index * (len(_RAMP) - 1) / max(len(legend) - 1, 1))]
            label = entry.get("label") or entry.get("caption") or entry.get("name") or entry["value"]
            stops.append((float(entry["value"]), _legend_color(entry) or ramp, str(label)))
    else:
        low, high = overlay.get("minValue"), overlay.get("maxValue")
        if not all(isinstance(value, (int, float)) for value in (low, high)) or low >= high:
            return None
        steps = len(_RAMP) - 1
        stops = [(low + (high - low) * index / steps, color, f"{low + (high - low) * index / steps:.1f}")
                 for index, color in enumerate(_RAMP)]
    low = overlay.get("minValue") if isinstance(overlay.get("minValue"), (int, float)) else stops[0][0]
    high = overlay.get("maxValue") if isinstance(overlay.get("maxValue"), (int, float)) else stops[-1][0]
    unit = str(overlay.get("unit") or "")
    items = "".join(
        f'<item value="{value}" color="#{"".join(f"{int(c):02x}" for c in color.split(","))}" '
        f'alpha="255" label={quoteattr(f"{label} {unit}".strip())}/>'
        for value, color, label in stops
    )
    return ('<!DOCTYPE qgis PUBLIC \'http://mrcc.com/qgis.dtd\' \'SYSTEM\'>'
            '<qgis version="3.44" styleCategories="Symbology"><pipe>'
            f'<rasterrenderer type="singlebandpseudocolor" band="1" opacity="0.8" alphaBand="-1" '
            f'classificationMin="{low}" classificationMax="{high}">'
            f'<rastershader><colorrampshader colorRampType="INTERPOLATED" classificationMode="1" clip="0" '
            f'minimumValue="{low}" maximumValue="{high}">{items}</colorrampshader></rastershader>'
            '</rasterrenderer></pipe></qgis>')
