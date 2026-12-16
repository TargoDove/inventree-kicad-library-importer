from importlib.metadata import version

from django.urls import path
from django.utils.translation import gettext_lazy as _
from plugin import InvenTreePlugin
from plugin.mixins import AppMixin, UrlsMixin, UserInterfaceMixin


class LibraryImporter(UrlsMixin, AppMixin, UserInterfaceMixin, InvenTreePlugin):
    AUTHOR = "TargoDove"
    NAME = "LibraryImporter"
    TITLE = "InvenTree KiCad Library Importer"
    SLUG = "kicad-library-importer"
    VERSION = version("inventree-kicad-library-importer")
    DESCRIPTION = _("Review and import parts from KiCad symbol libraries")
    WEBSITE = "https://github.com/TargoDove/inventree-kicad-library-importer"
    MIN_VERSION = "1.7.6"
    MAX_VERSION = "1.7.99"

    def setup_urls(self):
        from .guided import GuidedImport
        from .library_import import LibraryImport
        from .repeat import RepeatImport

        return [
            path("import/", LibraryImport.as_view(), name="ikli-import"),
            path("guided/", GuidedImport.as_view(), name="ikli-guided"),
            path("repeat/", RepeatImport.as_view(), name="ikli-repeat"),
        ]

    def get_ui_primary_actions(self, request, context, **kwargs):
        """Offer import on the Parts index and individual part categories."""
        if not context or context.get("target_model") != "partcategory":
            return []

        from .library_import import can_import

        if not can_import(request.user):
            return []

        return [
            {
                "key": "ikli-import",
                "title": _("Import KiCad Library"),
                "icon": "ti:file-import",
                "source": self.plugin_static_file("library_import.js:getFeature"),
                "context": {
                    "url": f"/{self.base_url}import/",
                    "category": context.get("target_id"),
                },
            }
        ]
