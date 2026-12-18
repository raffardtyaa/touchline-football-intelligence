# Team Analysis · F05

[DOCUMENTED] E07, E08, 96% for the claim. The administrator lists Analisis Tim. The official /harga walkthrough describes selecting home and away clubs and obtaining 1X2, both xG values, goal totals, BTTS, Asian Handicap, comparisons, form, H2H and reasons for the primary and mode picks. It names home/away form, 60 past games per team, H2H, tables, API Football, and lineup and injuries when available. A separate headline refers to three seasons of H2H. These windows need not coincide.

[OBSERVED] E01, E04, E09, 95%. The preview shows a manual comparison including clubs without a scheduled match. The linked guest route did not expose the editor. The static manual example names ranks, points, season, venue, attacking and defensive performance, key players, absences and data confidence. The source lists 35 scored and 7 conceded over 8 home games and 19 conceded over 8 away games. It provides 3.10 and 1.00 as expected goal counts.

[DERIVED] E09 E12, 99%. 35/8 is 4.375 and 19/8 is 2.375, consistent with 4.38 and 2.38 at two decimals. Neither explains both rates alone. The independent team summary uses its own prior-only competition records over 730 days. The window differs from the advertised one.

[INFERRED] H7, 30%. Form may influence rates or only supply an explanation. [HYPOTHESIS] Swapping roles changes the scoring rates asymmetrically. [UNKNOWN] Input validation, home effect, strength weighting, league priors, lineup sensitivity and missing-data fallback. Compare published mirrored pairs at a common cutoff, holding season and availability constant. Reject direct rate equality if changes exceed displayed precision.
