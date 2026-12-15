# InvenTree KiCad Library Importer

Import selected components from a native KiCad `.kicad_sym` library into InvenTree. No schematic is required. Map symbol properties to part parameters, classify mixed libraries with shared profiles and compare proposed changes before approving each part.

This plugin runs inside InvenTree. It matches the exact manufacturer name and full manufacturer part number. It does not write back to KiCad or decide which side of a discrepancy is correct.

## Installation

Install the package in the Python environments used by the InvenTree server and workers. Enable the plugin, apply migrations and collect static assets. Follow the [installation and backup guide](https://github.com/TargoDove/inventree-kicad-library-importer/blob/main/docs/installation.md) before making changes to an existing installation.

Tested with InvenTree 1.7.6 and Python 3.14. The separate KiCad HTTP library plugin is optional.

- [Illustrated walkthrough](https://github.com/TargoDove/inventree-kicad-library-importer/blob/main/docs/usage_guide.md)
- [Sample library and profiles](https://github.com/TargoDove/inventree-kicad-library-importer/tree/main/examples)
- [Release history](https://github.com/TargoDove/inventree-kicad-library-importer/blob/main/CHANGELOG.md)
