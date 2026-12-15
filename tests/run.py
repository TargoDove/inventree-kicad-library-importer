"""Run transactional cases against the disposable migrated test database."""

import unittest

import django
from django.conf import settings

django.setup()
assert str(settings.DATABASES["default"]["NAME"]) == "/tmp/importer-ci.sqlite3"
suite = unittest.defaultTestLoader.discover("/checks")
result = unittest.TextTestRunner(verbosity=2).run(suite)
if not result.wasSuccessful() or result.skipped or result.testsRun < 18:
    raise SystemExit(1)
