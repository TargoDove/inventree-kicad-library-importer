#!/bin/sh
# Run only inside an ephemeral InvenTree container with no persistent data.
set -eu
export INVENTREE_DB_ENGINE=sqlite3 INVENTREE_DB_NAME=/tmp/importer-ci.sqlite3
export INVENTREE_PLUGINS_ENABLED=True INVENTREE_AUTO_UPDATE=False
export INVENTREE_SITE_URL=http://localhost INVENTREE_SENTRY_ENABLED=False
test ! -e "$INVENTREE_DB_NAME"
if [ -d /http-plugin ]; then
    pip install --no-index /http-plugin/inventree_kicad_plugin-2.5.0-py2.py3-none-any.whl
    export CHECK_HTTP_PLUGIN=1
fi
pip install --no-index /wheels/inventree_kicad_library_importer-*.whl
cd /home/inventree/src/backend/InvenTree
python manage.py migrate --noinput
export DJANGO_SETTINGS_MODULE=InvenTree.settings PYTHONPATH="$PWD"
python /checks/enable.py
python manage.py migrate --noinput
python manage.py makemigrations inventree_kicad_library_importer --dry-run --check
python /checks/run.py