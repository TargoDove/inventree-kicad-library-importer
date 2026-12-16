# Development and release checks

Use Python 3.14, Node 24 and Docker with Linux containers. From a fresh checkout run the following in a POSIX shell. For Windows activate the environment with `.venv\Scripts\Activate.ps1` and adapt the Docker mount paths.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install build ruff twine
ruff check src tests
ruff format --check src tests
node tests/matching.cjs
python -m build
python tests/check_dist.py
python -m twine check --strict dist/*
docker run --rm --network none \
  -v "$PWD/tests:/checks:ro" -v "$PWD/dist:/wheels:ro" \
  inventree/inventree:1.7.6 sh /checks/container.sh
```

Start with an empty dist directory. The build creates a source distribution and builds the wheel from it. The archive check validates entry points, versions, required assets, notices and local documentation links. The container installs only the wheel and runs transactional tests after migrating a new SQLite database. Never point these helpers at an existing installation. The container needs no secret or host database. For parser-only checks install the wheel in the virtual environment and run `python -m unittest discover -s tests -p test_symbols.py`.

For a second, offline coexistence run, put the reviewed HTTP plugin wheel named `inventree_kicad_plugin-2.5.0-py2.py3-none-any.whl` in a separate directory. Add `-v "/absolute/path/to/that/directory:/http-plugin:ro"` to the Docker command before the image name. Check for **Both plugin registrations and independent schemas verified** in the output. The default CI run uses the importer alone.

## Repository layout

| Location | Purpose |
| --- | --- |
| `src/inventree_kicad_library_importer/` | Installable Python package, including `plugin.py`, models, migrations, templates and static assets |
| `tests/` and `tests/fixtures/` | Disposable integration harness, matching tests and parser inputs |
| `examples/` | User-facing library and profile set |
| `docs/` and `docs/images/` | Guides and screenshots |
| `.github/` | CI, issue forms and pull request template |
| `dist/`, `build/`, `*.egg-info/` and `.ruff_cache/` | Generated local output excluded from Git |

## Where to change behavior

- `pyproject.toml` owns the version and `inventree_plugins` entry point. `plugin.py` registers the app, route and primary action. The static JavaScript opens the importer with category context.
- `symbols.py` extracts direct symbol metadata with bounded nesting and inheritance. `profiles.py` validates shared JSON and revisions. The four models cover shared profiles, sets and the two personal preferences.
- `templates/` contains the page, matching, automatic mode and set management. Browser decisions are proposals. `library_import.py` validates permissions, identity and target state, signs reviewed rows and rechecks each under a transaction. The approval token carries signed data and is not encrypted. Keep it out of logs.
- Keep migrations under the importer app label. Run `python manage.py makemigrations inventree_kicad_library_importer --check --dry-run` in an activated test instance. Verify both standalone and coexistence with the released HTTP plugin using separately backed up disposable data.

## Manual acceptance

Use [installation](installation.md) with a fresh PostgreSQL database, Redis and worker. Run the [walkthrough](usage_guide.md) as a non-admin. Cancel once, uncheck one approval, preview again, apply and repeat. Check a denied user and an intervening catalogue edit. Exercise concurrent creates for the same manufacturer and MPN. Only one should succeed. After installing the HTTP plugin confirm its authenticated index returns categories and parts, the saved set still works and both apps have independent migration histories.

Capture new PNGs in a fresh browser profile at 1330 Ãƒâ€” 930 using only the [fictional catalogue](../examples/README.md). Capture the category action and the relevant form or result section at each step. Verify labels, example values, no sensitive data and legibility before replacing files under images. Reuse preview.png in the README.

## Release process

The testpypi-0.3.0 tag builds and tests one distribution pair for TestPyPI. Verify both SHA-256 digests independently against the CI output, download and test the wheel on clean and upgraded instances. Pin both verified hashes in the production workflow before tagging the approved release. It downloads those exact TestPyPI files, verifies hashes, publishes via trusted publishing and verifies PyPI before creating release assets. Never move a published tag.

## Rule format

An exported v1 profile keeps flat triplets, priority and ALL or ANY mode. A v2 profile adds rules.version 2, stable root and group IDs and an exclude string. Group objects contain id, mode and conditions. Leaf conditions remain triples of field, operator and comparison value. A maximum of 32 leaves and 32 groups, four levels including the root, applies per profile. A set containing any v2 rule exports version 2. Unsupported versions fail. There is no database migration. See [workshop](workshop.md) for precedence and examples.

Rule matching runs in the browser. It is a classification aid. The server checks the submitted fields, exact target identity, permissions, profile revisions supplied by the UI, and the signed preview against current records before writes. Manual API clients can still submit manually mapped rows. The ordinary route stores no ownership history and refuses updates to linked targets. The separate [repeat review](repeat.md) stores field ownership and auditable receipts.
