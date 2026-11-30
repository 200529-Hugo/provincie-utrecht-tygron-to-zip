from flask import current_app, g, session

from . import api
from ..http.contracts import api_endpoint
from ..models.api.requests.workflow import ExportProgressRequest, ExportRequest, InspectRequest
from ..models.api.responses.workflow import ExportProgressResponse, ExportResponse, InspectResponse

MAX_SESSION_EXPORTS = 20


@api_endpoint(api, '/inspect', InspectRequest, InspectResponse, method='POST')
def inspect(payload):
    return current_app.extensions['controllers']['workflow'].inspect(payload, g.account, g.language)


@api_endpoint(api, '/export', ExportRequest, ExportResponse, method='POST')
def export(payload):
    controllers = current_app.extensions['controllers']
    result = controllers['workflow'].export(payload, g.account, g.language)
    # Alleen deze browsersessie mag het dossier downloaden (Trello #119).
    session['exports'] = (session.get('exports', []) + [result.filename])[-MAX_SESSION_EXPORTS:]
    controllers['files'].cleanup()
    return result


@api_endpoint(api, '/export/progress', ExportProgressRequest, ExportProgressResponse)
def export_progress(payload):
    return current_app.extensions['controllers']['workflow'].progress(payload)
