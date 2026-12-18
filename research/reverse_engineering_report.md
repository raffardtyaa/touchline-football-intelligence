# TAQTIQ public investigation and Touchline technical report

**18 December 2026 UTC · Public evidence only · Engine B results-v1.0**

## Executive findings

1. **Public scope.** [OBSERVED] 98%, E01–E05. The [entry page](https://taqtiq.dev/mulai) and linked guest board exposed 24 listed matches in 14 featured competitions, mode controls and locked forecast text. No verified live numerical predictions were available. Four public mode states left the ordered fixture table unchanged. None of this verifies member behavior or full league coverage.
2. **Conditional reproduction.** [DERIVED] 99%, E08 E09 E12. A [manual illustration](https://taqtiq.dev/manual/kartu-manual-baru.webp) published on the pricing page prints Barcelona 3.10 and Real Sociedad 1.00 xG. At those rates independent Poisson reproduces all 21 displayed probability fields and all nine model odds within the stated rounding intervals. MAE 0.0241, RMSE 0.0262 and maximum deviation 0.0427 percentage points. Home win and over 2.5 jointly is 65.679% versus 65.7% printed. Multiplying the displayed marginals gives only 61.149%.
3. **Identification.** [INFERRED] 70% for a plausible explanation of this illustration only, E08 E09 E12. A score distribution and event sums can explain the numbers. Fixed nonzero alternatives tested miss several outputs. A dependent grid can also reproduce them exactly. The original implementation, production algorithm, exact rate inputs and live behavior remain [UNKNOWN].
4. **Independent forecasts.** [DERIVED] 98%, E13–E15. Validation selected regularized Poisson regression among eight candidates. On 1,371 later matches it achieved 0.9848 log loss versus 1.0774 for the venue baseline. Performance varied by season and league. Dixon–Coles gave 0.9843 without being the validation winner. The test data do not warrant changing the chosen model. These numbers evaluate our independent system only.

## Design and validation

The [public inventory](feature_inventory.md), [ledger](evidence_ledger.md) and [hypotheses](hypothesis_register.md) record observations, conflicting product offers and alternatives. Percent confidence expresses evidence strength for the stated finding. The 53-league administrator claim and two-week IDR 255,000 offer are separate from the observed board and 10/20/30-day packages. No transactions were attempted. All product-specific interpretation is limited by the public-only scope.

The [behavior report](behavioral_reconstruction.md) and [mathematical analysis](mathematical_analysis.md) document one demonstration, tolerances, score masks, alternative families and a constructive counterexample. A demo does not enter the live-pair scorer. No aggregate error over live forecasts is defined. A ratio of correct rounded fields is not a general similarity percentage.

The [independent model card](../docs/model_cards/independent_predictor.md) describes the results-only pipeline, temporal checks, exclusions, feature equations, annual refits and validation decision. The [backtest](backtest.md) reports calibration, subgroup uncertainty and model comparisons. Final public archives do not establish information vintages. Delaying result availability and excluding awards reduce leakage risk without proving a prospective track record.

The [architecture](../docs/architecture/README.md) separates evidence, conditional reconstruction, walk-forward predictions, mutable notes and observed final scores. [Reproduction instructions](../README.md) cover pinned dependencies, checks and local serving. Exact test results and remaining work appear in [PROGRESS.md](PROGRESS.md).

## Gate review

| Gate | Status and evidence |
|---|---|
|1 Access|Established for ordinary public use. All account and purchase flows out of scope.|
|2 Inventory|Recorded examined public routes, administrative claims and feature limitations.|
|3 Observation dataset|Partial. 24 fixture-only rows, four guest states, one static promotion and zero live pairs.|
|4 Consistency|Tested for the illustration. Full 1X2 triplet and complete score grid unavailable.|
|5 Candidate identification|Conditional comparisons complete for five fixed configurations. Live mechanism unresolved.|
|6 Implementation|Independent application built and tested. No invented member execution, commercial service or private model.|
|7 Differential testing|Illustration and guest controls verified. Live generalization blocked by absence of eligible public records.|
|8 Independent validation|Two-league historical walk-forward test completed under documented availability assumptions.|
|9 Reproducibility|Versioned reports and automated checks. See the [session log](PROGRESS.md) for verification details.|

Prioritize [new evidence](unresolved_questions.md) before refining the reconstructed model. Independent work can proceed on a prospectively frozen cohort and separate temporal calibration validation.
