# Changelog

## 0.3.0 · Unreleased

- Track source libraries, revisions, reviewed identities and variant footprints.
- Compare separate baselines and resolve one shared target at a time with retry-safe receipts.
- Review legacy ownership, inspect portable history and detect stale approvals. Requires migration 0003.


## 0.2.0

- Combine ALL and ANY groups, test a single example and exclude matches with a reason.
- Explain duplicate groups, record overrides and export review JSON without approval tokens.
- Recheck participating profile and set revisions at preview and apply. Existing v1 definitions remain supported.

## 0.1.0

### Added

- Import native KiCad symbols with inheritance and per-symbol diagnostics.
- Share mappings and rule sets, choose personal defaults and classify mixed libraries.
- Review exact manufacturer matches, skip individual changes and repeat imports safely.
- Install independently with dedicated migrations, routes and a Parts action.
