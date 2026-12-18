# What the manual illustration constrains

[DERIVED] E09 E12, X2–3. The sample states xG 3.10 and 1.00, total 4.10. These are model goal expectations in this illustration. No shot-level observations or proof of their source. Percentages reported to 0.1 point are treated as intervals ±0.05 point. Decimal model odds to ±0.005. The five total bins sum to 1.000. The 0–2 bins sum to .224, matching the under. The 3 and 4+ bins sum to .776. Home and non-home sum to 1.000. Home and under .131 plus home and over .657 equals .788. The odds are consistent with rounded 1/p on all nine lines using either printed or independent estimates.

## Identification by ratios

For independent goals M(i,j) = exp(−h−a) h^i a^j / (i! j!). Then M(3,1)/M(3,0) = a and 3M(3,1)/M(2,1) = h. Printed values imply a = 1, h = 3.075. Allowing rounding gives a in [0.9879,1.0123] and h in [3.037,3.114] (outward rounded). These include the displayed rates. Independently, −ln(P(total=0)) from the printed .017 is about 4.075, with range [4.045,4.105] allowing rounding. The 2–0 analogue of 2–1 ties it at a=1. Ordering among ties is unidentifiable.

For the combined event, sum the cells i > j with i+j ≥ 3. Equivalently subtract M(1,0) and M(2,0) from P(home). The estimate is .656787, displayed .657. Multiplication of rounded marginals gives .611488 and fails by 4.55 points. Independence of goal counts does not imply independence of win and total events. BTTS and over using the same grid gives .552269 against .552. Their marginal product is .468704.

## Sensitivity and limits

Standard Dixon–Coles multiplies the 00, 01, 10, 11 cells by (1−haρ, 1+hρ, 1+aρ, 1−ρ). At the displayed rates, the constraint P(00) ≥ .0165 alone implies ρ ≤ about .00142. Shared-component Poisson has P(00)=exp(−h−a+c), so c ≤ 4.1 + ln(.0175) ≈ .05445 from this single bin. Bounds are conditional, not population estimates. Rounding of xG, hidden transforms, recalibration, truncation and editorial assembly could change them. Candidate grids include 0–40 or 0–109 goals per side, fail if omitted mass exceeds 1e−9, then renormalize. No identification of the site's grid or rounding routine.

Constructive counterexample in tests/test_research.py transfers .001 in a checkerboard pattern over rows 5,6 and columns 1,2. All four cells remain nonnegative. Both entire marginal distributions and all 21 displayed probabilities are unchanged while independence fails. Thus even perfect agreement cannot uniquely determine the joint law. No reported 1X2 triplet, BTTS No, first-half line or full score grid exists in this example. Their consistency cannot be tested.
