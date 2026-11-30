"""Proef Trello #120: serveer een OpenMapTiles-basiskaart uit een MBTiles-bestand zonder Docker.

Doet wat TileServer GL doet: tegels uit SQLite, de stijl, lettertypen en sprites.

Uitvoeren vanaf de projectmap: .venv/bin/python scripts/proef_mbtiles_server.py ../openmaptiles 8092
Start ScenarioDossier daarna met OPENMAPTILES_STYLE_URL=http://127.0.0.1:8092/style.json
"""
import copy
import json
import sqlite3
import sys
from pathlib import Path

from flask import Flask, Response, abort, request, send_file

OMT = Path(sys.argv[1])
MBTILES = OMT / 'data/tiles.mbtiles'
STYLE = OMT / 'build/style/style.json'
FONTS = OMT / 'data/fonts'
SPRITES = OMT / 'build/style'
PORT = int(sys.argv[2])

app = Flask(__name__)
db = sqlite3.connect(f'file:{MBTILES}?mode=ro', uri=True, check_same_thread=False)
meta = dict(db.execute('SELECT name, value FROM metadata'))
style_doc = json.loads(STYLE.read_text())


@app.after_request
def cors(response):
    # Alleen nodig in de proef, omdat de kaart op een andere poort draait dan ScenarioDossier.
    response.headers['Access-Control-Allow-Origin'] = '*'
    return response


def base():
    return request.host_url.rstrip('/')


@app.get('/style.json')
def style():
    doc = copy.deepcopy(style_doc)
    doc['sources'] = {'openmaptiles': {'type': 'vector', 'url': base() + '/tiles.json'}}
    doc['glyphs'] = base() + '/fonts/{fontstack}/{range}.pbf'
    doc['sprite'] = base() + '/sprite'
    doc['layers'] = [layer for layer in doc['layers'] if layer.get('source') in (None, 'openmaptiles')]
    return doc


@app.get('/tiles.json')
def tilejson():
    return {
        'tilejson': '2.2.0', 'name': meta.get('name'), 'attribution': meta.get('attribution'),
        'minzoom': int(meta['minzoom']), 'maxzoom': int(meta['maxzoom']),
        'bounds': [float(v) for v in meta['bounds'].split(',')],
        'tiles': [base() + '/tiles/{z}/{x}/{y}.pbf'],
    }


@app.get('/tiles/<int:z>/<int:x>/<int:y>.pbf')
def tile(z, x, y):
    tms_y = (1 << z) - 1 - y  # MBTiles nummert rijen van onder naar boven (TMS)
    row = db.execute('SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?',
                     (z, x, tms_y)).fetchone()
    if not row:
        return Response(status=204)
    response = Response(row[0], mimetype='application/x-protobuf')
    if row[0][:2] == b'\x1f\x8b':
        response.headers['Content-Encoding'] = 'gzip'
    return response


@app.get('/fonts/<path:stack>/<int:start>-<int:end>.pbf')
def fonts(stack, start, end):
    # Een glyph-PBF is een herhaald protobuf-veld. Bestanden achter elkaar plakken voegt de lettertypen samen.
    parts = [FONTS / name.strip() / f'{start}-{end}.pbf' for name in stack.split(',')]
    data = b''.join(part.read_bytes() for part in parts if part.is_file())
    if not data:
        abort(404)
    return Response(data, mimetype='application/x-protobuf')


@app.get('/sprite<suffix>')
def sprite(suffix):
    if suffix not in ('.json', '.png', '@2x.json', '@2x.png'):
        abort(404)
    return send_file(SPRITES / f'sprite{suffix}')


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=PORT, threaded=True)
