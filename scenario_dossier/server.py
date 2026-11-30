"""Start ScenarioDossier op een server van de provincie met Waitress (Trello #117).

Uitvoeren vanaf de projectmap: python -m scenario_dossier.server
"""

from __future__ import annotations

import os

from werkzeug.middleware.proxy_fix import ProxyFix

from .web import create_app


def _number(name: str, default: int, environ: dict[str, str] | None = None) -> int:
    environ = os.environ if environ is None else environ
    value = environ.get(name, '').strip()
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        raise SystemExit(f'{name} moet een geheel getal zijn.') from None


def production_app(environ: dict[str, str] | None = None):
    """Bouw de app voor productie. Zonder vaste geheime sleutel start de server niet."""
    environ = os.environ if environ is None else environ
    if not environ.get('SCENARIO_SECRET_KEY'):
        raise SystemExit('Stel SCENARIO_SECRET_KEY in. Zonder vaste sleutel is iedereen na een herstart uitgelogd.')
    app = create_app()
    hops = int(environ.get('SCENARIO_PROXY_HOPS') or 0)
    if hops:
        # De reverse proxy geeft het echte adres, protocol en de host door in X-Forwarded-headers.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=hops, x_host=hops, x_prefix=hops)
    return app


def serve_options(app, environ: dict[str, str] | None = None) -> dict:
    """Instellingen voor Waitress."""
    environ = os.environ if environ is None else environ
    options = {
        'host': environ.get('SCENARIO_HOST', '127.0.0.1'),
        'port': _number('SCENARIO_PORT', 8080, environ),
        'threads': _number('SCENARIO_THREADS', 8, environ),
        'max_request_body_size': app.config['MAX_CONTENT_LENGTH'] + 1_000_000,
        'ident': 'ScenarioDossier',
    }
    if int(environ.get('SCENARIO_PROXY_HOPS') or 0):
        # Waitress gooit X-Forwarded-headers standaard weg. Achter de reverse proxy leest ProxyFix ze uit.
        options['clear_untrusted_proxy_headers'] = False
    return options


def main() -> None:
    from waitress import serve

    app = production_app()
    # Eén proces met meerdere threads: inlogsessies en exportvoortgang staan in het geheugen van dit proces.
    serve(app, **serve_options(app))


if __name__ == '__main__':
    main()
