"""Enable the importer in the disposable CI database only."""

import os

import django
from django.conf import settings

django.setup()
assert str(settings.DATABASES["default"]["NAME"]) == "/tmp/importer-ci.sqlite3"
from common.models import InvenTreeSetting  # noqa: E402
from plugin.models import PluginConfig  # noqa: E402

for key in ("ENABLE_PLUGINS_URL", "ENABLE_PLUGINS_APP", "ENABLE_PLUGINS_INTERFACE"):
    InvenTreeSetting.objects.update_or_create(key=key, defaults={"value": "True"})
assert PluginConfig.objects.filter(key="kicad-library-importer").update(active=True)
if os.environ.get("CHECK_HTTP_PLUGIN"):
    assert PluginConfig.objects.filter(key="kicad-library-plugin").update(active=True)
