# Mode experiment · F10–F12

[DOCUMENTED] E07 E08. Administrator lists all three modes. Official walkthrough explicitly associates them with per-choice ranges. [OBSERVED] E05, 98%. X1 held the browser session and ordered list fixed. Only the visible mode button was changed. The public table was captured after each change. See experiments/output_cases/compare0–3.json and matching screenshots. No forecast was requested.

|State|Panel|Card labels|Same ordered fixture rows|Published band|Example percentages from E09|
|---|---|---|---:|---|---|
|Initial|Seimbang|Seimbang|24|60–72%|65.7, 60.4, 60.3|
|Click Aman|Aman|Seimbang|24|72–90%|84.4, 81.5, 77.6|
|Click Berani|Berani|Seimbang|24|50–60%|59.9, 58.6, 55.2|
|Restore|Seimbang|Seimbang|24|60–72%|Same illustration|

[DERIVED] E05 E12. Every state had 24 locked card instances. The ordered table, including repeated band text, was unchanged. Nine of nine manual choices lie within the published bands and descend within each group. The percentages are from a separate illustration. They were never rendered as outputs of the clicks.

[INFERRED] Guest panel state can change without visible recalculation, 85%. An asynchronously updated, restricted or fixed preview would explain the same result. [HYPOTHESIS] An eligibility rule uses unrounded probability. [UNKNOWN] Inclusion of exactly 60% and 72%, picks below 50% or above 90%, market restrictions, expected returns, changes in selected count and ranking. Future tests require equal candidate pools with public outputs across modes, retained raw precision, boundary cases and rejected choices. Guest replay reproduces only the active label, constant locked label and band descriptions.
