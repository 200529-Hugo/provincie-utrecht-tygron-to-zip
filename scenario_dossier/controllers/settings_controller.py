from ..i18n import CATALOGS
from ..models.api.requests.settings import TranslationsRequest
from ..models.api.responses.settings import MapConfigResponse, ManualResponse, TranslationsResponse
from ..services.file_service import FileService


class SettingsController:
    def __init__(self, config, root, basemap=None):
        self.config = config
        self.basemap = basemap
        self.files = FileService(config['EXPORT_DIR'], root / 'docs')

    def map_config(self) -> MapConfigResponse:
        style_url = self.config['MAP_STYLE_URL']
        if not style_url and self.basemap and self.basemap.available:
            style_url = '/basiskaart/style.json'
        return MapConfigResponse(style_url, self.config.get('FALLBACK_TILE_URL', ''),
                                 self.config.get('FALLBACK_TILE_ATTRIBUTION', ''))

    def manual(self, language='nl') -> ManualResponse:
        return ManualResponse(self.files.manual(language))

    def translations(self, payload: TranslationsRequest) -> TranslationsResponse:
        return TranslationsResponse(CATALOGS['nl'] | CATALOGS[payload.language])
