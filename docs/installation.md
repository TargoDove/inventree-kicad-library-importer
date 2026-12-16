# Install and maintain the importer

For the stable 0.3.0 release see [repeat imports, permissions and recovery](repeat.md).

Use a disposable copy first. The tested deployment uses the InvenTree 1.7.6 Docker image, PostgreSQL, Redis, a worker and a static-file proxy. Keep the database, media, configuration, secret key and collected static files persistent. Back up these resources together before installation or upgrade and test the restore. Save the current image and wheel versions.

## Install from PyPI

Run this in the Python environment used by each server and worker. For containers, include it in a derived image or startup script.

```sh
python -m pip install inventree-kicad-library-importer==0.3.0
python -m pip show inventree-kicad-library-importer
```

Confirm version 0.3.0, then continue with **Configure InvenTree** below.

## Offline alternative

Download the wheel from the [GitHub release](https://github.com/TargoDove/inventree-kicad-library-importer/releases/tag/v0.3.0) and verify its SHA-256 digest or [build it](development.md). Use the Python environment that runs InvenTree on **every server and worker**. The importer uses the host's Django and REST framework. Do not install a second Django stack.

In the test stack the wheel directory was mounted read-only at `/wheels` (any accessible directory works). Run before starting each process, or include this installation in your derived image.

```sh
python -m pip install --no-index /wheels/inventree_kicad_library_importer-0.3.0-py3-none-any.whl
```

## Configure InvenTree

For container recreation keep the mount and startup install or rebuild the derived image. An interactive installation inside one running container can disappear. Set `INVENTREE_PLUGINS_ENABLED=True` in the server and worker environment. Finish the normal InvenTree database setup first. Restart for discovery.

## Activate and verify

1. As administrator, open the plugin settings. Enable plugin apps, URLs and user interface extensions (`ENABLE_PLUGINS_APP`, `ENABLE_PLUGINS_URL`, `ENABLE_PLUGINS_INTERFACE`). Activate **InvenTree KiCad Library Importer**. The slug is `kicad-library-importer`. The HTTP library plugin is optional.
2. During a maintenance window, run the following in the configured server environment from the directory containing `manage.py` (`/home/inventree/src/backend/InvenTree` in the tested image). Inspect pending changes first. The migration command may apply other pending migrations.

```sh
python manage.py showmigrations inventree_kicad_library_importer
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py showmigrations inventree_kicad_library_importer
```

3. Check for both `0001_import_profiles` and `0002_profile_sets` marked applied. Restart web processes and workers. Serve the collected static directory under the configured static URL. Reload the browser and check that Parts offers **Import KiCad Library**. Open `/plugin/kicad-library-importer/import/` while signed in. A missing action can indicate disabled UI extensions, insufficient rights or stale static files. A 404 suggests checking activation and URL support.
4. Run the [sample](../examples/README.md) with an ordinary account. The automated deployment check activated the plugin via its InvenTree configuration record. The interactive administrator settings sequence may differ by host version.

## Permissions

Grant view rights for parts, categories, companies, manufacturer parts, parameters and parameter templates. The Parts action additionally requires either change permission on parts or both add permissions listed below. For creation grant add on parts and manufacturer parts. For edits grant change on parts. For mapped parameters the importer asks InvenTree to check the related part permission for adding a missing value or changing an existing one. For the full demo grant both creation and editing. The server checks writes again at apply.

Only trusted editors need the Django permission `inventree_kicad_library_importer.manage_importprofile` (**Manage shared KiCad import profiles**). Grant it directly or via a group in Django administration. It controls shared profiles and sets. Catalogue importers can reuse saved mappings and choose their own defaults without managing everyone else's configuration.

## Moving profiles and upgrading

Export version 1 JSON from experimental builds before switching. Recreate matching category paths and template names, import the set or individual profiles, inspect rules and choose personal defaults again. IDs, revisions and preferences do not transfer. There is no automated migration from experimental tables. Never rename the original plugin's tables. Avoid running a modified experimental importer next to this one.

Before upgrading export profiles, take a fresh backup, pin the new wheel on all processes and repeat activation checks, migrations, static collection and the sample. There is no earlier standalone release to upgrade from yet.

To roll back a failed schema change, stop writes and restore the matching backup, image and assets together. Restoring the database reverses subsequent catalogue changes too. For removal export profiles, deactivate, remove the package from persistent deployment instructions and all Python environments, then restart. Disabling the plugin does not undo part imports. The plugin does not drop its tables on uninstall. Preserve them for reuse and avoid manual SQL cleanup.

## Test the 0.4.0 candidate on a copy

Use an isolated InvenTree environment with dependencies already installed. Keep the production index separate. Download the tested wheel and verify its digest against the publishing workflow before installing it.

```sh
python -m pip download --no-deps --only-binary=:all: --index-url https://test.pypi.org/simple/ inventree-kicad-library-importer==0.4.0
python -m pip install --no-index --no-deps inventree_kicad_library_importer-0.4.0-py3-none-any.whl
```

Apply the same version to every test process. Follow the configuration steps above. A 0.3.0 instance with migration 0003 already applied needs no further schema change. Verify the existing sets, open Repeat imports and follow [guided practice](guided.md#practice). Restore the matching pre-test backup and image to undo saved links.

## Upgrade from 0.2.0 to 0.3.0

Back up the database, media and configuration. Rehearse on a copy. Stop writers, install 0.3.0 on every process and run Django migrations with plugin apps enabled. Confirm 0003_repeat_import is applied, refresh static assets and restart. Verify existing sets and permissions before starting [repeat review](repeat.md). Migration creates empty history tables. To roll back, restore the matching backup and previous image together.

## Upgrade from 0.1.0 to 0.2.0

Back up the database and export v1 sets first. Install the verified 0.2.0 wheel in each server and worker environment using pip install --upgrade with the local wheel path. Restart processes, refresh static assets and reload the importer. Reopen an existing profile and compare a preview before saving changes. Existing profiles require no conversion. New grouped rules or exclusions require v2. To roll back, remove or restore any v2 definitions using the new UI before downgrading, or restore the pre-upgrade backup. Reopen the old UI only after restoring compatible data.
