from flask import g, session
from werkzeug.exceptions import HTTPException

from ..exporting.progress import ExportStepError
from ..i18n import translate, translate_message
from ..models.api.requests.workflow import InspectRequest
from ..models.api.responses.common import ErrorResponse
from ..tygron import TygronError
from .responses import model_response


def register_error_handlers(app):
    def error_response(message, status, code=''):
        return model_response(ErrorResponse(translate_message(message, g.language), code or f'SD-{status}'), status)

    @app.errorhandler(TygronError)
    def tygron_error(error):
        if error.status_code in (401, 403):
            payload = getattr(g, 'api_payload', None)
            if isinstance(payload, InspectRequest) and payload.source == 'tygron':
                return error_response('De actieve sessie is niet toegankelijk. Controleer de sessie-URL en het API-token.', 401,
                                      'SD-TYGRON-TOKEN')
            if g.account:
                app.extensions['auth'].logout(session.pop('account_id', None))
                message = 'Je sessie is verlopen. Log opnieuw in.'
            else:
                message = 'Inloggen mislukt. Controleer je gegevens. Neem bij tweestapsverificatie contact op met Tygron Support.'
            return error_response(message, 401, 'SD-TYGRON-AUTH')
        # Antwoorden van Tygron kunnen credentials bevatten en blijven intern.
        return error_response('Tygron is niet bereikbaar of gaf een onverwacht antwoord. Probeer opnieuw.', 502,
                              f'SD-TYGRON-{error.status_code or "NETWERK"}')

    @app.errorhandler(ValueError)
    @app.errorhandler(LookupError)
    def input_error(error):
        return error_response(str(error), 400, 'SD-INVOER')

    @app.errorhandler(ExportStepError)
    def export_error(error):
        app.logger.error('Export failed in step %s: %s', error.step, type(error.cause).__name__)
        step = translate(error.label, g.language)
        return error_response(translate('Dossier maken is mislukt bij de stap: {step}.', g.language, step=step),
                              500, error.code)

    @app.errorhandler(HTTPException)
    def http_error(error):
        messages = {
            400: 'Het verzoek is onvolledig of ongeldig. Vernieuw de pagina en probeer opnieuw.',
            401: 'Je sessie is verlopen. Log opnieuw in.',
            404: 'Niet gevonden.',
            405: 'Deze bewerking is hier niet toegestaan.',
            413: 'Het bestand is te groot. Het maximum is {size} MB.',
            415: 'Dit bestandstype wordt niet ondersteund.',
        }
        message = messages.get(error.code, 'Het verzoek kon niet worden verwerkt.')
        if error.code == 413:
            size = (app.config.get("MAX_CONTENT_LENGTH") or 0) // 1_000_000
            message = translate(message, g.language, size=size)
        return error_response(message, error.code, f'SD-HTTP-{error.code}')

    @app.errorhandler(Exception)
    def unexpected_error(error):
        app.logger.error('Request failed: %s', type(error).__name__)
        return error_response('De bewerking is onverwacht mislukt.', 500, f'SD-500-{type(error).__name__}')
