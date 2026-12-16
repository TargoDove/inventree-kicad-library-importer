# A mixed library for a disposable catalogue

Use a fresh test instance. These names and order codes are fictional. Download both [the library](example_library.kicad_sym) and [the set](example_profiles.json) as raw files.

1. Create two non-structural, top-level part categories named **Capacitors** and **Resistors**. Create **Example Components** as a manufacturer. Leave **Unknown Example** absent.
2. Create a general or part parameter template named **Rated voltage**, with no units or conversion options. Use plain text including the space and V.
3. In Capacitors create a purchasable part **C-100n**, description **100 nF ceramic**. Add a manufacturer part for Example Components with MPN `C100N-25V/R`. Add Rated voltage with value `16 V`. Leave C-220n and R-10k absent.
4. Give the demonstrator [catalogue and shared profile permissions](../docs/installation.md). Follow the [walkthrough](../docs/usage_guide.md).

Expect four rule matches, one unmatched base and one excluded connection. One match lacks a valid manufacturer. The two capacitors should produce one update and one creation, then two unchanged rows. Include R-10k on the second pass to create a resistor. Subsequent previews of the three valid parts should be unchanged. Reuse the saved set. To start from scratch, restore a disposable snapshot from just before step 4.

## Guided migration (0.4.0)

Start with the [practice instructions](../docs/guided.md#practice) before creating the database. Keep [Practice.kicad_sym](Practice.kicad_sym) beside [seed_guided.py](seed_guided.py). The setup writes synthetic records only on a database named ikli_practice. No script is needed for the original mixed-library example.
