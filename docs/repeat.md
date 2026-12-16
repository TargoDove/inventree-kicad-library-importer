# Repeat imports · 0.3.0

From 0.4.0, use [guided migration](guided.md) for existing legacy records.

Use this workflow for existing parts after rehearsing on a private copy. Start with the [installation guide](installation.md), install the verified wheel for your version (0.3.0 or later) on all processes and run migrations with plugin apps and URLs enabled. Check migration 0003_repeat_import. The released 0.2.0 wheel cannot open these reviews.

## Before the first comparison

1. Back up the whole instance. Keep other technical writers paused for these targets. Test on a restored copy first.
2. Use a profile manager with catalogue read access and view_sourcesnapshot. Add add_sourcelibrary for registration and add_sourcesnapshot for comparison. Accepting or deferring requires part change access and add_reviewevent. New links require add_cataloguelink, renames change_sourceentry, and legacy adoption add_acceptedfield. Parameter writes also check the host's related-object permissions. Limit these permissions to trusted reviewers. History includes earlier values and other reviewers' decisions.
3. Open **Review repeat imports** from the ordinary import page. Register one logical library. Its UUID survives file moves. Register independent forks separately. Use the original import screen for initial part creation. The ordinary importer blocks updates to linked parts.
4. Choose one mapping profile and upload the complete native library. For mixed libraries select up to 100 exact keys per comparison in advanced options. Repeat mode uses the chosen field mapping directly. Automatic classification, categories and exclusions from a profile set are separate. Check the selection and every proposed link.
5. Review manufacturer, full MPN and every footprint. Missing or ambiguous identities, reused names and disagreed shared fields require correction. Include all variants of an existing part. Missing keys are reported without deleting anything. Accept only after checking the file revision. The first decision links the symbol and records its history.

## Read a review

![Two footprints, one description conflict and a source voltage edit](images/repeat-review.png)

Compare the two previous values with the incoming and live values. For example, keep the project note in the catalogue and accept 25 V from KiCad. Give a reason, confirm the revision and identities, then accept the part. Repeating the same file now shows both fields as unchanged.

| State | Meaning |
| --- | --- |
| Initial review or mapping changed | Check the identity and establish a baseline explicitly. |
| Source changed | Only KiCad changed. Review a possible update. |
| Catalogue changed | The live value drifted. Keeping it records a deliberate difference. |
| Conflict | Both changed differently. Review the evidence before choosing. |
| Converged | Both arrived at the same text. No rewrite is needed. |
| Unchanged | Each side agrees with its own recorded value. |

Text comparisons are exact. Missing, blank and literal zero differ. There is no implicit unit conversion or clearing. Only description and mapped part parameters can be written. A catalogue-owned field can only be kept. Review technical mappings carefully. A parameter name alone cannot reliably communicate its business meaning. Inventory, orders, suppliers, relationships and CAD files are never written here.

**Defer** records a reason without advancing baselines. Reopen a review from the list or its URL. Previews expire for acceptance after 24 hours. After another acceptance in the same library, a mapping change or catalogue edits, recompare stale targets. An acceptance commits one part and its links, decisions and receipt atomically. After a timeout resume the review. A committed target returns its receipt status without repeating writes. Other pending parts remain individually reviewable.

## Advanced options

Enter JSON under **Renames, aliases and migration**. Omit unused keys.

```json
{
  "keys": ["C-blue", "C-jade"],
  "renames": {"C-jade": "C-green"},
  "catalogue_fields": ["description"]
}
```

Rename keys run from new to old. The old name must be absent. Historical keys remain reserved. Catalogue ownership persists on acceptance. Omit catalogue_fields to keep default shared description and technical parameter policy. Use parameter:Rated voltage to protect a mapped parameter.

For an initial link, `{"aliases":{"Example":["Example Components","Exact-MPN"]}}` proposes a specific primary manufacturer and MPN. Confirm the evidence and explain why. The alias belongs to this exact source entry and catalogue link. It grants no sourcing approval and cannot redirect a saved link. An existing conflicting exact identity blocks it.

An optional commit field holds a full lowercase Git hash as operator evidence. This upload workflow does not verify Git ancestry. A digest proves content only. A previously accepted non-current digest is comparison-only. Treat unseen commits and changed files as unordered. Never rely on timestamps for precedence.

## Legacy ownership and recovery

For an adoption report supply the legacy ownership objects in the legacy array. Use a library name matching library_id and optionally legacy_namespace when the symbol nickname differs. Provide only ownership data, never account or supplier configuration.

```json
{"legacy":[{"library_id":"Lab","source_id":"Lab:C-blue","manufacturer":"Example Components","mpn":"Exact-MPN","format":1,"part_fields":{"description":"100 nF"},"parameters":{"Rated voltage":"16 V"}}]}
```

Format 2 uses part_field_hashes and parameter_hashes containing SHA-256 of compact sorted UTF-8 JSON values. Prior text is unavailable when only a hash survives. Inspect drift, unknown fields, dirty revisions and missing sources. Only mapped fields participate. Adoption accepts the currently reviewed source and catalogue as separate baselines without technical writes. Unmapped legacy evidence stays in the review. Do not transfer supplier approvals.

**Export library history** creates sensitive plain JSON with keys, identities, footprints, previous values and audit records. **Check an exported history** compares identities on the destination without writing or trusting numeric IDs. A different database requires separate reviewed linking. This check does not restore a database. To preserve all UUIDs, restore the matched database, media, settings and plugin image together. Verify mappings and a no-change preview before switching writers. Retain backups securely. No automatic retention purge is provided.
