# Engine B · results-v1.0

This research model estimates regulation-time football outcomes from earlier final scores. It targets probabilistic accuracy. It has no TAQTIQ inputs. It is a historical simulation, unsuitable for betting advice or current fixtures.

## Data and horizon
The OpenFootball archive contains 3,430 Premier League and Bundesliga fixtures from 2020–21 through 2024–25. Union Berlin v Bochum on 14 December 2024 was marked awarded and excluded everywhere. Raw source, retrieval time, license and SHA-256 are in ten .meta records. League-season-home-away keys reject duplicates even when rescheduled. The loader normalizes Unicode and whitespace and has explicit aliases. A cold-start club has average strength and zero Elo offset, with zero games reported. Unknown or incomplete full-time rows cause an error. No half-time value is required. Dates of completed matches take priority over nominal round order.

Times without offsets are interpreted as Europe/London and Europe/Berlin. Simulated forecast horizon is 24 hours before kickoff. The feature builder accepts only earlier same-league results with kickoff plus 48 hours strictly before the cutoff. Original publication times and subsequent data edits are unavailable. Chronology is enforced against the archive, with no guarantee about historical data vintages. Source checksums are audit metadata only.

## Model and controls
Use 730 days of prior league results, shrinking the last two seasons of team scoring and conceding ratios with 12 pseudo-goals on each side. Divide actual goals by expected goals under historical venue means, weighting by a 180-day half-life. Elo starts level within each window and uses K=20, 55 home points, standard 400-point scale and half credit on draws.

Two rows per training fixture, one per club, supply a home indicator, historical league mean for that role, own attack ratio, opponent concession ratio and signed rating difference divided by 400. A pooled log-link Poisson regression with L2 penalty .025 estimates both rates. Conditional independent scores generate the joint matrix and all markets. The rates describe future goal counts. They do not measure individual shot quality. The boosting control uses the same features and Poisson loss. Other controls include add-one historical 1X2 frequency, equal team rates, venue averages, multiplicative team strengths, the same with Dixon–Coles ρ=−.05 and venue means scaled by exp(±.55 × Elo gap / 400). No target data, odds, lineup, injury, post-match xG or future statistics enter these models.

## Evaluation
Use 2020–22 initially. Require 90 past league games per feature row. Refit each July 1 on eligible prior rows only (1,184, 1,870 and 2,556 matches). Validation on 686 matches in 2022–23 chose regression by 1X2 log loss before the test partitions were scored. Walk forward through 2023–24 and 2024–25. Prior held-out results become available to later forecasts under the same lag. No tuning on those scores. No ensemble justified by this single validation season.

On 1,371 held-out matches, 1X2 loss 0.9848 (month bootstrap 95% interval 0.9583–1.0101), Brier 0.5868 and most likely class correct in 52.3%. Relative to venue-only, mean paired log loss was −0.0926 (95% interval −0.1168 to −0.0697). Dixon–Coles slightly edged regression on held-out loss by 0.0005. The difference is too small to claim a reliable ranking. Season loss rose from 0.9616 to 1.0081 and Bundesliga results were weaker. The average absolute home calibration gap was 4.66 points across ten fixed bins. Large deviations in small bins are noisy. Evaluate future cohorts before changing the model.

See research/backtest.md and research/experiments/results-v1.0/summary.json for outcome reliability, model comparisons, sample sizes, groups and confidence intervals. Losses use natural logs with a 1e−15 floor. Multiclass Brier sums three squared errors per fixture. 1X2 ranked score averages two cumulative squared errors in home/draw/away order. Total-goal ranked score sums over integer thresholds. Goal MAE and Poisson deviance average both clubs, exact-score loss is negative log joint mass. Wilson intervals are descriptive binomial summaries. Month-block resampling preserves within-month pairing, but excludes model-selection uncertainty and long-range dependence. Two leagues and 20 holdout months limit generalization.

## Separate upcoming use

The frozen retrospective regression predictions above remain confined to the archive. The optional current route reuses the already evaluated Dixon-Coles control with new evidence and timing checks. See [current requirements](../../research/prediction_data_requirements.md). Its live-source performance is unknown.
