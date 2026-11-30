"""Meet opslag en piekgeheugen van een export en een dossiercontrole (Trello #121).

Export:   .venv/bin/python scripts/meet_opslag_geheugen.py . <map met overlay_1000.tif en overlay_2000.tif> groot export
Controle: .venv/bin/python scripts/meet_opslag_geheugen.py . <map> groot controle <pad naar dossier.zip>
Grootte is klein, middel of groot. Het piekgeheugen is gemeten op macOS, waar ru_maxrss in bytes is.
"""
import json, math, random, resource, sys, time, zipfile
from pathlib import Path

ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2]); size = sys.argv[3]; mode = sys.argv[4]
sys.path.insert(0, str(ROOT))

def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 / 1024  # macOS: bytes

def polygon(lon, lat, n=20, r=0.0008):
    ring = [[lon + r * math.cos(2 * math.pi * i / n), lat + r * math.sin(2 * math.pi * i / n)] for i in range(n)]
    return {'type': 'Polygon', 'coordinates': [ring + [ring[0]]]}

def project(measures, alerts, overlays, indicators):
    random.seed(1)
    def feature(i, kind):
        lon, lat = 5.05 + random.random() * 0.15, 52.03 + random.random() * 0.1
        props = {'id': i, 'name': f'{kind} {i}', 'status': 'gepland', 'cost': random.randint(10_000, 10_000_000),
                 'description': 'Proefobject voor de meting van opslag en geheugen.', 'planning': '2030-2035'}
        return {'type': 'Feature', 'geometry': polygon(lon, lat), 'properties': props}
    return {
        'measures': [feature(i, 'Maatregel') for i in range(measures)],
        'alerts': [feature(100000 + i, 'Alert') for i in range(alerts)],
        'overlays': [{'id': 500 + i, 'name': f'Overlay {i}', 'unit': '°C', 'minValue': 20, 'maxValue': 40,
                      'legend': [{'value': 25, 'label': 'laag'}, {'value': 35, 'label': 'hoog'}]} for i in range(overlays)],
        'indicators': [{'id': 900 + i, 'name': f'Indicator {i}', 'value': 50.0, 'unit': '%', 'target': 60}
                       for i in range(indicators)],
    }

SIZES = {
    'klein': (6, 4, 5, 6, None),
    'middel': (1000, 200, 10, 20, 1000),
    'groot': (10000, 2000, 20, 50, 2000),
}

if mode == 'export':
    from scenario_dossier.exporting.archive import build_archive
    measures, alerts, overlays, indicators, raster = SIZES[size]
    if size == 'klein':
        data = json.load(open(ROOT / 'data/demo.json'))['projects'][0]['scenarios'][0]['data']
    else:
        data = project(measures, alerts, overlays, indicators)
    tif = (OUT / f'overlay_{raster}.tif').read_bytes() if raster else None
    base = rss_mb()
    start = time.time()
    archive, meta = build_archive(OUT / f'exports_{size}', 'Meting', size, data,
                                  raster_fetcher=(lambda i: tif) if tif else None, export_crs='EPSG:28992')
    elapsed = time.time() - start
    with zipfile.ZipFile(archive) as z:
        parts = {}
        for info in z.infolist():
            key = info.filename.split('/')[0] if '/' in info.filename else 'overig'
            parts[key] = parts.get(key, 0) + info.file_size
        unpacked = sum(i.file_size for i in z.infolist())
    print(json.dumps({'size': size, 'mode': mode, 'objects': sum(len(v) for v in data.values()),
                      'rss_before_mb': round(base, 1), 'rss_peak_mb': round(rss_mb(), 1),
                      'seconds': round(elapsed, 2), 'zip_mb': round(archive.stat().st_size / 1e6, 2),
                      'unpacked_mb': round(unpacked / 1e6, 2), 'parts_mb': {k: round(v / 1e6, 2) for k, v in parts.items()},
                      'validation': meta['validation'], 'archive': str(archive)}))
elif mode == 'controle':
    from scenario_dossier.services.validation_service import ValidationService
    archive = Path(sys.argv[5])
    base = rss_mb()
    content = archive.read_bytes()  # zoals bij een upload: het hele bestand in het geheugen
    start = time.time()
    result = ValidationService().validate_bytes(content)
    print(json.dumps({'size': size, 'mode': mode, 'rss_before_mb': round(base, 1), 'rss_peak_mb': round(rss_mb(), 1),
                      'seconds': round(time.time() - start, 2), 'zip_mb': round(len(content) / 1e6, 2),
                      'status': result.status}))
