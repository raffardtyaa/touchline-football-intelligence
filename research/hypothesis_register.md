# Initial hypotheses and tests

Scores express evidence for a mechanism across the product. See mathematical_analysis.md for conditional results on one illustration.

|ID, [HYPOTHESIS], confidence|Basis and evidence|Challenge and alternatives|Falsifier and status|
|---|---|---|---|
|H1 Independent Poisson at displayed xG, 35%|Product PMF with rates equal to reported goals. E08 E09.|One promotional card. Truncation, rounding or other coupling possible.|Test all observed cells within display precision before fitting. Open.|
|H2 Dixon–Coles low scores, 0%|Four-cell adjustment. E09 has aggregated totals only around low scores.|No documented correction. Independent model nested.|Repeatedly estimate signed 00/01/10/11 residuals. Unresolved.|
|H3 Shared Poisson component, 0%|Positive covariance changes totals at fixed means.|No covariance measurements. Point masses may be rounded.|Check multiple shared-rate values, low totals and BTTS. Unresolved.|
|H4 Bands gate eligibility, 45%|E05 E08 E09 show ordered ranges per choice.|Could be editorial categories or soft ranking. Endpoints overlap.|Look for displayed exceptions including rejects on the same slate. Open.|
|H5 Reciprocal model odds, 85%|E09 expressly describes 1/p.|Printed probabilities could hide precision or separate rounding.|Compare cents allowing latent p interval. Open.|
|H6 Highest probability always primary, 2%|Easy baseline for choice.|E09 describes balanced target despite higher safe probabilities.|Compare within and across groups. Contradicted on example.|
|H7 Recent data drives rates, 30%|E08 names 60 matches, venue form, table, H2H.|May only populate explanation text. No fitted weights.|Temporal ablations against independent observed xG. Open.|
|H8 Guest switching updates all cards, 0%|Synchronized state would update visible labels.|E05 fixed text despite panel changes. Possibly asynchronous.|Repeat on another day. Contradicted in session.|

After X2–3, H1 is consistent with all printed probabilities (E12, 99% for arithmetic). Confidence in a product-wide mechanism stays low. H2 and H3 at the fixed nonzero test settings fail the illustration, with near-zero adjustments still possible. H4 fits all nine rows inside the advertised intervals. H5 passes all nine within half a cent. H6 fails because the manual primary has lower probability than the safest choice. H8 fails E05. No live evaluation of H7.
