# From a symbol library to reviewed parts

For existing legacy ownership start with [guided migration](guided.md) in 0.4.0. For later changes see [repeat imports, permissions and recovery](repeat.md).

For the 0.2.0 features see the [mixed library workshop](workshop.md). When overriding a profile or category in automatic mode, enter a reason before preview.

Use the [example prerequisites](../examples/README.md), [example_library.kicad_sym](../examples/example_library.kicad_sym) and [example_profiles.json](../examples/example_profiles.json). Nothing in the workflow requires a schematic.

## Open the importer

In Parts open **Capacitors** and click **Import KiCad Library**. The starting category is a convenient default for manual mapping.

![Category page with the import action at upper right](images/navigation.png)

For the first run, use an account with [shared profile management permission](installation.md). If a colleague has already imported the set, select **Automatic profile selection** and choose **Example passives** from **Profile set**. Skip the JSON import.

To install the example set, select **Automatic profile selection**. Open **Manage shared sets**, use **Import set JSON** and accept **Example passives**. This saves two shared profiles and their set immediately. Reuse that set on future visits. A conflicting same-name definition stops the entire import. Check the category paths and template names before trying again.

## Scan without writing parts

Choose the example library and press **Scan library**.

![Example file selected next to Scan library](images/scan.png)

Use a UTF-8 native S-expression `.kicad_sym` file up to 16 MiB. Legacy `.lib`, schematic and footprint files are unsupported. The server reads metadata, returns results and does not archive the file. The browser holds the scan until reload or replacement. Custom properties retain their names. A child inherits its base properties and can override them. Nested units and graphics do not create extra parts. Check errors for duplicate names, malformed properties, missing bases or circular inheritance. Invalid file structure can stop the whole scan.

## Inspect the mapping

Switch to **Manual or single profile** and choose **Demo Capacitors**. Check Manufacturer, MPN, Description and the default category. **Add mapping** connects a custom property to an existing parameter template. Each target can appear only once. Here Voltage supplies Rated voltage.

![Capacitor field selectors and Voltage mapped to Rated voltage](images/mapping.png)

To build your own profile, scan first, adjust the selectors and use **Manage shared profiles → Save as new**. **Save changes** replaces the shared mapping. Duplicate before experimenting, rename when conventions change and remove a profile from all sets before deleting it. Use **Export JSON** and **Import JSON** for individual profiles. **Make my default** saves only your preference. A default set replaces your single-profile default and vice versa.

## Test classification

Expand **Automatic matching rules**. The capacitor rule checks whether the symbol name starts with `C-`. Property keys are exact. Values compare without regard to case. Missing properties fail even negative tests. Use ALL for required combinations or ANY for alternatives. Priorities range from 0 to 9999 and the highest wins.

![Enabled priority 50 rule for names starting with C-](images/profile.png)

Use **Test rules against library** to inspect unsaved edits. Preview and apply are disabled during this test. End the test before importing. **Save rules for selected profile** affects everyone. For the walkthrough, return to **Automatic profile selection** and choose **Example passives** under **Profile set**. Check that the classification report matches the screenshot below before selecting rows. For other libraries you can also evaluate all profiles. Under **Manage shared sets** check members and save a new set or update its name and membership. Export set JSON for sharing. Deleting a set leaves its profiles available.

![Classification report with four matches, an unmatched base and one exclusion](images/classification.png)

Expand **Why this profile?** to inspect the rule results. Equal highest priorities produce a conflict. Resolve ties or unmatched symbols by choosing a profile per row or refining the rules. Override the category separately. Invalid mappings need correction. A net tie or recognized programming pad is excluded. An outside-BOM marker alone still allows import. Confirm that the symbol represents a purchasable component.

## Check a blocked row

Select only **C-blocked** and click **Preview selection**. A rule can classify a symbol even when its manufacturer does not exist. No approval is available for this row.

![Blocked preview requesting an exact, unique manufacturer](images/blocked.png)

Choose **Cancel** and **Clear selection**. The manufacturer must already exist under its exact name. Keep the complete MPN, including punctuation and suffixes. Multiple matching links, inactive or locked parts and unsafe name collisions require catalogue review. For footprint variants sharing one identity, select one canonical row. The importer does not merge variants.

## Select and review

Search by symbol or MPN, or filter by profile or status. **Select visible matches** fills the selection up to 100, skipping duplicates and manual overrides. Filtering can hide checked rows. Check the total or clear it before starting a different batch. For the example, check only **C-100n** and **C-220n**.

![Two capacitors checked in a mixed library](images/selection.png)

Click **Preview selection**. Read the identity and the Current and Proposed columns. The existing capacitor changes from 16 V to 25 V. The new one inherits 16 V.

![Review of the voltage correction and new capacitor](images/preview.png)

Eligible changes start checked. Each checkbox approves a whole row, including all proposed fields. Clear **Include this change** on one row to see the approval count decrease. **Cancel** discards the review without writing parts. Preview both again and click **Apply 2 reviewed changes**. Only included create and update rows are submitted. Each row commits separately.

![One updated and one created manufacturer identity](images/results.png)

Close results, uncheck **Hide completed rows**, and select both capacitors plus **R-10k**. Preview again. Both capacitors are unchanged and only the resistor needs approval. Apply it. Repeat with the same set to confirm all three are unchanged.

![Mixed preview with two unchanged capacitors and one new resistor](images/mixed.png)

## FAQ and recovery

**Which value is authoritative?** The preview compares the uploaded file with the current catalogue. If the file changes on disk, scan it again. If the reviewed catalogue data changes before you apply, the server rejects that row and asks you to review it again. There is no revision history or bidirectional conflict resolution. If an engineer corrected a voltage in InvenTree, skip that row. To import other changes, use single-profile mode, remove the voltage mapping locally and preview again. Choose **Keep existing** for Description when appropriate. Do not save these temporary changes to a shared profile. Verify the proposed category too.

**What gets written?** Creates use the symbol name, a purchasable part and a manufacturer link. A missing description falls back to the new name. Existing part names stay intact. Reviewed category, nonblank description and mapped nonblank parameters can change. Unmapped properties, stock, purchasing records and the source library are left alone. No supplier queries or automatic synchronization run.

**Why was a row rejected?** Permissions, record changes, validation and parameter conversions can block a write. Signed approvals expire after 30 minutes and belong to the reviewer. Reload stale profiles, resolve discrepancies and preview again. After an interrupted response, check the catalogue first. Successful rows remain saved. Repeat the preview and retry only outstanding changes. If the action is missing, check [activation and permissions](installation.md).
