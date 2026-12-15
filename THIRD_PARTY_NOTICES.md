# Sources and licences

The standalone importer is maintained by Targo Dove (TargoDove). The [MIT licence](LICENSE) covers the standalone contributions and retains the original upstream notice for reused material.

The importer was extracted from [the library import branch](https://github.com/TargoDove/inventree_kicad/tree/053d3ee20b4309afb49822d81a9424531416f641), including the initial import at 3ae411bca814b8dd2f9abc0d58b6af885b4b6fec and profiles at 053d3ee, relative to [upstream](https://github.com/afkiwers/inventree_kicad/tree/583f52e876d323d99d68a3de661e0f9bcbafd71e).

Adaptations include the primary action and URL in KiCadLibraryPlugin.py, models for profiles and preferences, migrations 0010 and 0011, library_import.py, profiles.py, symbols.py, static/library_import.js, import, automatic, sets and matching HTML, parser and import tests, matching.cjs and the synthetic library fixture. The standalone entry point is now `plugin.py`. The original copyright notice applies to upstream material. The fork added the importer and profile functionality.

No third-party scripts, fonts or icon files are bundled. InvenTree supplies Django and Django REST framework (BSD licences) and renders the action icon. Screenshots show the host application for illustration. This independent project has no official endorsement.
