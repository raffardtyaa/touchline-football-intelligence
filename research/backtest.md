# Walk-forward results · Engine B

E13–E15 · Independent results, version results-v1.0. Lower loss is better. The 2022–23 validation winner is **Regression**. No reselection on the test set. Intervals resample calendar months, using 3,000 draws. Small group intervals are descriptive.

| Candidate | Validation loss | Test loss | Brier | Accuracy | BTTS loss | Goal MAE |
|---|---:|---:|---:|---:|---:|---:|
| Regression | 0.9885 | 0.9848 | 0.5868 | 52.3% | 0.6741 | 0.9697 |
| Elo | 0.9961 | 1.0049 | 0.5998 | 52.7% | 0.6773 | 0.9959 |
| Dixon-Coles | 0.9965 | 0.9843 | 0.5864 | 52.4% | 0.6708 | 0.9750 |
| Poisson | 0.9969 | 0.9856 | 0.5869 | 52.4% | 0.6710 | 0.9750 |
| Boosting | 0.9974 | 0.9907 | 0.5908 | 51.9% | 0.6748 | 0.9726 |
| Venue | 1.0558 | 1.0774 | 0.6530 | 42.5% | 0.6780 | 1.0522 |
| Frequency | 1.0573 | 1.0763 | 0.6520 | 42.5% | — | — |
| Neutral | 1.0769 | 1.0798 | 0.6547 | 42.0% | 0.6786 | 1.0664 |

## Validation winner by test group

| Group | Matches | Log loss | 95% interval | Brier | Top class | BTTS Brier | Team goal MAE |
|---|---:|---:|---|---:|---:|---:|---:|
| 2023-24 | 686 | 0.9616 | 0.9284–0.9928 | 0.5701 | 54.4% | 0.2379 | 0.9660 |
| 2024-25 | 685 | 1.0081 | 0.9740–1.0433 | 0.6035 | 50.2% | 0.2432 | 0.9734 |
| de.1 | 611 | 1.0057 | 0.9651–1.0477 | 0.6014 | 49.8% | 0.2379 | 0.9951 |
| de.1 / 2023-24 | 306 | 0.9827 | 0.9374–1.0287 | 0.5856 | 51.3% | 0.2346 | 0.9638 |
| de.1 / 2024-25 | 305 | 1.0288 | 0.9666–1.0931 | 0.6172 | 48.2% | 0.2413 | 1.0264 |
| en.1 | 760 | 0.9680 | 0.9353–0.9969 | 0.5751 | 54.3% | 0.2426 | 0.9493 |
| en.1 / 2023-24 | 380 | 0.9446 | 0.8986–0.9806 | 0.5577 | 56.8% | 0.2406 | 0.9677 |
| en.1 / 2024-25 | 380 | 0.9914 | 0.9500–1.0312 | 0.5925 | 51.8% | 0.2447 | 0.9309 |
| overall | 1371 | 0.9848 | 0.9583–1.0101 | 0.5868 | 52.3% | 0.2405 | 0.9697 |

en.1 is the English Premier League. de.1 is the German Bundesliga. A dash indicates the model only produces 1X2. Goal errors compare conditional means with actual team goals. No shot-level xG was used.

## Calibration

![Calibration for four outcomes](experiments/results-v1.0/reliability.svg)

Vertical bars are 95% Wilson intervals for observed rates. The diagonal represents perfect calibration. The smallest groups are especially uncertain.

### Home win · weighted absolute calibration gap 4.66 pp

| Forecast range | n | Mean forecast | Observed | Wilson 95% |
|---|---:|---:|---:|---:|
| 0%–10% | 2 | 9.4% | 0.0% | 0.0%–65.8% |
| 10%–20% | 72 | 16.1% | 9.7% | 4.8%–18.7% |
| 20%–30% | 181 | 25.6% | 17.7% | 12.8%–23.9% |
| 30%–40% | 240 | 35.5% | 34.6% | 28.9%–40.8% |
| 40%–50% | 337 | 44.7% | 39.2% | 34.1%–44.5% |
| 50%–60% | 242 | 54.7% | 51.7% | 45.4%–57.9% |
| 60%–70% | 164 | 64.5% | 57.9% | 50.3%–65.2% |
| 70%–80% | 98 | 74.6% | 77.6% | 68.3%–84.7% |
| 80%–90% | 33 | 82.5% | 90.9% | 76.4%–96.9% |
| 90%–100% | 2 | 90.5% | 100.0% | 34.2%–100.0% |

### Draw · weighted absolute calibration gap 2.24 pp

| Forecast range | n | Mean forecast | Observed | Wilson 95% |
|---|---:|---:|---:|---:|
| 0%–10% | 8 | 8.5% | 0.0% | 0.0%–32.4% |
| 10%–20% | 279 | 16.7% | 19.0% | 14.8%–24.0% |
| 20%–30% | 1084 | 23.7% | 25.8% | 23.3%–28.5% |

### Away win · weighted absolute calibration gap 2.74 pp

| Forecast range | n | Mean forecast | Observed | Wilson 95% |
|---|---:|---:|---:|---:|
| 0%–10% | 80 | 7.5% | 7.5% | 3.5%–15.4% |
| 10%–20% | 252 | 15.6% | 12.7% | 9.1%–17.4% |
| 20%–30% | 356 | 25.2% | 27.2% | 22.9%–32.1% |
| 30%–40% | 325 | 34.6% | 36.3% | 31.3%–41.7% |
| 40%–50% | 178 | 45.0% | 49.4% | 42.2%–56.7% |
| 50%–60% | 114 | 54.4% | 55.3% | 46.1%–64.1% |
| 60%–70% | 54 | 64.1% | 79.6% | 67.1%–88.2% |
| 70%–80% | 12 | 73.3% | 75.0% | 46.8%–91.1% |

### Both score · weighted absolute calibration gap 2.79 pp

| Forecast range | n | Mean forecast | Observed | Wilson 95% |
|---|---:|---:|---:|---:|
| 40%–50% | 33 | 48.7% | 63.6% | 46.6%–77.8% |
| 50%–60% | 1105 | 55.9% | 57.9% | 55.0%–60.8% |
| 60%–70% | 232 | 62.0% | 66.4% | 60.1%–72.1% |
| 70%–80% | 1 | 70.0% | 0.0% | 0.0%–79.3% |
