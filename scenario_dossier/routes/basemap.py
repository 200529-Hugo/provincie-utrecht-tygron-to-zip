"""Kaarttegels, stijl, lettertypen en sprites van de ingebouwde basiskaart (Trello #120).

Dit zijn geen API-contracten: MapLibre in de browser haalt deze bestanden zelf op.
"""

from flask import Blueprint, Response, abort, current_app, request, send_file

basemap = Blueprint('basemap', __name__, url_prefix='/basiskaart')
CACHE = 'public, max-age=86400'


def _service():
    service = current_app.extensions['basemap']
    if not service.available:
        abort(404)
    return service


def _base_url():
    return request.host_url.rstrip('/') + basemap.url_prefix


@basemap.get('/style.json')
def style():
    return _service().style(_base_url())


@basemap.get('/tiles.json')
def tilejson():
    return _service().tilejson(_base_url())


@basemap.get('/tiles/<int:z>/<int:x>/<int:y>.pbf')
def tile(z, x, y):
    found = _service().tile(z, x, y)
    if found is None:
        return Response(status=204, headers={'Cache-Control': CACHE})
    data, gzipped = found
    response = Response(data, mimetype='application/x-protobuf', headers={'Cache-Control': CACHE})
    if gzipped:
        response.headers['Content-Encoding'] = 'gzip'
    return response


@basemap.get('/fonts/<fontstack>/<int:start>-<int:end>.pbf')
def glyphs(fontstack, start, end):
    data = _service().glyphs(fontstack, start, end)
    if data is None:
        abort(404)
    return Response(data, mimetype='application/x-protobuf', headers={'Cache-Control': CACHE})


@basemap.get('/<name>')
def sprite(name):
    path = _service().sprite(name)
    if path is None:
        abort(404)
    response = send_file(path, max_age=86400)
    return response
