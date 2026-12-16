# Changelog

## 0.4.0 · Unreleased

- Compare legacy KiCad ownership, technical profile rules and catalogue values before linking parts.
- Review one profile and route at a time. Keep matching catalogue-owned fields protected and require separate consent for new baselines.
- Export a private review, record zero-write receipts and resume after a partial migration. No additional database migration since 0.3.0.

## 0.3.0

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
