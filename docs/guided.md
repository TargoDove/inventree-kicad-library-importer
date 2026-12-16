# Guided migration · 0.4.0

Use this one-time workflow to connect an existing catalogue to [repeat imports](repeat.md). The 0.3.0 release does not include this page. Try it on a private database copy first.

## Before starting

* Back up the database, application data and configuration. Pause edits by other writers. Review requires snapshot creation and permission to manage shared profiles and view snapshots, parts, companies and parameters. Saving also needs part change, snapshot creation, catalogue link, accepted field and review event permissions and library creation if needed.
* Use parts whose metadata contains the legacy `energitrack_importer_v1` record, with the original library ID, scoped source ID, exact manufacturer and orderable number, checkout state and v1 values or v2 hashes. No network connection to a Git provider is used.
* Choose an exact-name technical profile set. Each enabled profile must use ANY with Symbol name Equals rules for at most 100 names. Remove purchasing and drawing-specific mappings. The tool does not automatically assign new parts or approve aliases.
* In a clean, trusted checkout check `git status --porcelain` and `git rev-parse HEAD`. Compare the SHA-256 of the exact uploaded file using `Get-FileHash -Algorithm SHA256` or `sha256sum`. Account for filters and line endings. A typed commit alone cannot prove the file came from that commit.

## Review

Open **Guided migration** from Repeat imports. Supply the original library name, set, full commit and KiCad file. **Compare without saving** uploads the same file per profile and rolls back the review snapshots. Download the report for private review. It includes technical values and identities. Keep it out of public issues.

| Result | Meaning |
| --- | --- |
| Adopt history | Original clean file hash, identity and mapped history match. |
| New baseline | Old source had local changes. Verify a new clean file independently. The old record remains on the part. |
| Blocked | Resolve the indicated ownership, identity, rule or technical discrepancy separately. |
| Outside profile set | A legacy record has no exact rule. Check omissions individually. |
| Unowned | Drawing outside the set with no matching legacy record. |
| Already linked | A matching link exists. Check subsequent changes in repeat review. |

Expand each candidate to see the target, manufacturer, full number and matched fields. Catalogue-owned fields must match too. They remain catalogue-owned and cannot be overwritten. Select rows from one profile and route, give a reason and confirm the evidence. New baselines require an extra confirmation. Only select rows you have inspected. The server signs selections for one hour, checks them again on save and rolls the batch back if anything fails. Earlier successful batches remain committed. After a timeout, compare again before retrying.

A successful receipt records links, field baselines and review history. No part description, parameter, stock, sourcing or KiCad file is edited. Record the receipt IDs. Compare again to check links and run a normal repeat preview against the same file to verify unchanged fields. Keep the previous writer paused during the controlled handoff. A rollback requires the matching backup and a plan to preserve intervening work.

## Practice

1. Use an isolated database called `ikli_practice` (or `ikli_practice.sqlite3`) with the 0.4.0 plugin enabled and migrated. Complete the [mixed catalogue setup](../examples/README.md) first. Do not use a production copy for this exercise.
2. From the [examples directory](../examples/README.md), run the [practice setup](../examples/seed_guided.py) with your test installation’s Django shell. For example, run `python /path/to/manage.py shell -c "exec(open('seed_guided.py', encoding='utf8').read())"`. This creates four parts, their manufacturer links and parameters, one profile and one set. Keep the printed digest.
3. Open **Repeat imports → Guided migration**. Enter **Practice**, select **Practice migration**, enter the simulated commit `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa` and upload [Practice.kicad_sym](../examples/Practice.kicad_sym). Click **Compare without saving**. Compare the digest with the printed value. Only use this placeholder for the exercise.
4. Expand **P-clean**, select the row, enter a reason and confirm the simulated evidence. Record the batch. Check the receipt for one part and zero catalogue writes.
5. **P-recheck** requires additional consent because the original checkout had edits. Verify both values before accepting a new baseline. Compare again. Two rows should now be linked.
6. **P-conflict** retains its local description. **P-outside** has no rule. Neither can be selected. Download the report and discard the disposable database when finished.

![Practice comparison showing the four outcomes and matched technical values](images/guided.png)
