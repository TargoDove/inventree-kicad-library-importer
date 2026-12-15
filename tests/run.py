"""Run transactional cases against the disposable migrated test database."""

import os
import unittest

import django
from django.conf import settings

django.setup()
assert str(settings.DATABASES["default"]["NAME"]) == "/tmp/importer-ci.sqlite3"
if os.environ.get("CHECK_HTTP_PLUGIN"):
    from django.db import connection
    from django.db.migrations.recorder import MigrationRecorder
    from inventree_kicad.models import SelectedCategory
    from plugin.models import PluginConfig

    from inventree_kicad_library_importer.models import ImportProfile

    applied = MigrationRecorder(connection).applied_migrations()
    for model, label, slug in (
        (ImportProfile, "inventree_kicad_library_importer", "kicad-library-importer"),
        (SelectedCategory, "inventree_kicad", "kicad-library-plugin"),
    ):
        assert model._meta.app_label == label
        assert model._meta.db_table in connection.introspection.table_names()
        assert any(app == label for app, migration in applied)
        assert PluginConfig.objects.get(key=slug).active
    print("Both plugin registrations and independent schemas verified")
suite = unittest.defaultTestLoader.discover("/checks")
result = unittest.TextTestRunner(verbosity=2).run(suite)
if not result.wasSuccessful() or result.skipped or result.testsRun < 18:
    raise SystemExit(1)
