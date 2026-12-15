# InvenTree KiCad Library Importer

![Status: development](https://img.shields.io/badge/status-development-965800) ![Version 0.1.0.dev0](https://img.shields.io/badge/version-0.1.0.dev0-blue) ![InvenTree 1.7.6 tested](https://img.shields.io/badge/tested-InvenTree%201.7.6-006458) [![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Bring selected symbols from a native KiCad library into InvenTree, even if they have never appeared in a schematic. Review proposed changes side by side and choose which ones to apply.

![Live preview showing a 16 V to 25 V correction and a second capacitor ready for creation](docs/images/preview.png)

Use this when building a catalogue from a shared symbol library, filling gaps in existing parts or checking a changed rating before a repeat import. The independent [KiCad HTTP library plugin](https://github.com/afkiwers/inventree_kicad) serves InvenTree data to KiCad. This importer reads in the other direction and can run alone or alongside it.

## What you can do

- Scan inherited properties and multi-unit symbols once per library entry.
- Map custom properties to parameters. Share profiles and profile sets while keeping personal defaults.
- Classify mixed libraries with explainable rules, resolve ties and override individual categories.
- Match by exact manufacturer and full MPN, preview up to 100 rows, skip changes and retry failed rows.

## Guides

| Goal | Start here |
| --- | --- |
| Install, assign permissions or roll back | [Installation](docs/installation.md) |
| Try a complete example with fictional parts | [Sample catalogue and files](examples/README.md) |
| Configure profiles, resolve conflicts or repeat an import | [Illustrated usage guide](docs/usage_guide.md) |
| Build and test the plugin | [Development](docs/development.md) |

## Install a reviewed build

After building, copy the wheel from `dist/` into the directory mounted as `/wheels` below, or substitute its actual path. Use the local wheel in the InvenTree server and worker Python environments. This development package is unpublished. See [building from source](docs/development.md) and the [installation guide](docs/installation.md) for persistence, backup, permissions and rollback.

```sh
python -m pip install --no-index /wheels/inventree_kicad_library_importer-0.1.0.dev0-py3-none-any.whl
```

Enable plugins and the app, URL and UI integrations. Restart for discovery, activate **InvenTree KiCad Library Importer**, run `python manage.py migrate --noinput` and `python manage.py collectstatic --noinput` in the backend, then restart the server and workers.

## Five-minute example

Complete the [sample catalogue setup](examples/README.md) on a disposable instance first. Importing the shared set requires a profile manager. Other users can select the existing set.

1. Open **Parts → Capacitors → Import KiCad Library**. Choose **Automatic profile selection**.
2. Under **Manage shared sets**, import [example_profiles.json](examples/example_profiles.json) as **Example passives**.
3. Scan [example_library.kicad_sym](examples/example_library.kicad_sym). Select only **C-100n** and **C-220n**.
4. Preview the correction to 25 V and the new 16 V part. Both rows are checked by default. Confirm the proposed fields and apply both reviewed changes.
5. Close results and uncheck **Hide completed rows**. Preview both again with **R-10k**. The capacitors should be unchanged. Only the resistor needs approval.

The [illustrated guide](docs/usage_guide.md) also shows blocked rows, manual mapping and how to keep intentional catalogue corrections.

## Tested compatibility

| Component | Verified configuration |
| --- | --- |
| InvenTree | 1.7.6 Docker image, PostgreSQL, Redis and worker. SQLite integration tests |
| Python | 3.14.10 in the server image |
| KiCad | Native UTF-8 `.kicad_sym` synthetic format marker `20231120` |
| Existing HTTP plugin | Absent and installed at 2.5.0 |
| Browser | Microsoft Edge 159, non-admin account |

The plugin targets the 1.7 series from 1.7.6. Other host, Python, browser and KiCad versions are unverified. Format coverage does not establish compatibility with every KiCad editor release.

## Data and limits

Only upload files you are authorized to share with your InvenTree server. The importer reads up to 16 MiB per file and keeps no library archive. Saved mappings and rules are shared. Automatic classification never approves writes. There are no supplier calls, part deletions or writes to KiCad. A preview cannot tell which side changed since a previous import. Review every difference. Each approved row is transactional, so a batch can succeed partially.

## Participate

For ordinary bugs, [open an issue](https://github.com/TargoDove/inventree-kicad-library-importer/issues/new/choose) with a sanitized reproduction. See [contributing](CONTRIBUTING.md), [security reporting](SECURITY.md) and the [changelog](CHANGELOG.md).

Distributed under [MIT](LICENSE). Thanks to Andre Iwers and the InvenTree and KiCad integration contributors. See [source acknowledgements](THIRD_PARTY_NOTICES.md).
