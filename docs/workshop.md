# Classify a mixed library

Use a disposable catalogue with the [example setup](../examples/README.md). Install version 0.2.0 or later. This exercise needs no writes to parts.

1. Select **Automatic profile selection**. In **Manage shared sets**, import [workshop.json](../examples/workshop.json) once. Choose **Workshop • mixed components**.
2. Scan [workshop.kicad_sym](../examples/workshop.kicad_sym). Expect nine symbols. Four match, two share a commercial identity, two are excluded and one is unmatched.
3. Expand **Why this profile?** on **New ceramic**. An MPN and capacitor reference are required. Either the footprint or description can identify this family. This symbol has no C- prefix.
4. Select **Workshop capacitors** in Mapping profile, open **Automatic matching rules** and try a symbol. Change ANY to ALL inside the subgroup. Select **Test rules against library** to see the impact without saving. End the test to discard edits.
5. Inspect **Duplicate**. Variant A and Variant B share one MPN. Select at most one after checking its footprint. Neither is selected in bulk. **Excluded** includes a training template and a net tie. A non-empty exclusion reason takes precedence over assignment rules in automatic mode. The original CAD exclusions remain active.
6. Select **Matched**, then **Select visible matches**. Preview the four rows and open the profile detail under each result. A fresh catalogue may show four creations. A seeded catalogue can show an update. The report counts existing target parts separately from source symbols.
7. Click **Download review JSON**, then **Cancel**. JSON preserves Unicode and avoids spreadsheet formula interpretation. It contains reviewed values and may be sensitive. Keep it private. It omits approval tokens and cannot authorise changes.
8. Try a different category on one row. Enter a reason. Overrides require individual selection. Saving a shared profile or changing set membership invalidates pending approvals that depend on those revisions.

**Download classification JSON** includes every symbol and groups duplicates separately. This can include proprietary symbol names and commercial identifiers. Use the selected review export when you need only a few rows.

## Workshop screenshots

![Nine symbols with four matches, two duplicates, two exclusions and one unmatched symbol](images/workshop-summary.png)

![Testing New ceramic with nested ALL and ANY conditions](images/workshop-rules.png)

## Building your own rules

Use **Add group** to combine ALL and ANY up to four levels. Missing fields fail comparisons, including negative comparisons. **Property exists** includes empty strings. **Property has a value** excludes blank strings. Property names are exact and comparison values ignore case. The highest priority assignment wins. An equal priority tie needs review. Use distinct categories and mappings for each profile and reuse profiles across sets. Regular expressions are deferred until evaluation time can be bounded.

Review changes against your authoritative source. For historical ownership and catalogue aliases, use [repeat review](repeat.md) on the 0.3.0 development build. Neither route writes back to CAD.
