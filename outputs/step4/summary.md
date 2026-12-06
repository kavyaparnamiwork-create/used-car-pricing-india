# Step 4: pricing inefficiencies

All figures are GROSS gaps in ASKING prices for comparable cars (model, age, km, owners, fuel, transmission, specs held constant). None is a profit until Step 5 nets off costs and the listing-to-sale haircut.

## H2: city gaps

- Reference city: **Mumbai**. 48 of 55 city pairs differ significantly (Benjamini-Hochberg q < 0.05).
- Median gap, same-state pairs: **6.2%**; inter-state pairs: **14.9%**.
- Reading: if inter-state gaps are clearly larger, re-registration cost is plausibly what keeps them open (efficient-market null). Large same-state gaps would point to other frictions (information, search costs) and are the cleanest arbitrage candidates.

### City premia (like-for-like)

| city | state | n | reference | pct | ci_low_pct | ci_high_pct | p |
|---|---|---|---|---|---|---|---|
| Kolkata | West Bengal | 534 | Mumbai | -14.98 | -17.10 | -12.79 | 0.00 |
| Delhi | Delhi | 554 | Mumbai | -2.16 | -4.49 | 0.22 | 0.08 |
| Mumbai | Maharashtra | 789 | Mumbai | 0.00 | 0.00 | 0.00 |  |
| Pune | Maharashtra | 622 | Mumbai | 3.92 | 1.37 | 6.54 | 0.00 |
| Jaipur | Rajasthan | 413 | Mumbai | 4.75 | 1.88 | 7.70 | 0.00 |
| Kochi | Kerala | 651 | Mumbai | 5.55 | 2.77 | 8.41 | 0.00 |
| Ahmedabad | Gujarat | 224 | Mumbai | 7.43 | 3.94 | 11.03 | 0.00 |
| Chennai | Tamil Nadu | 490 | Mumbai | 12.41 | 9.57 | 15.32 | 0.00 |
| Coimbatore | Tamil Nadu | 636 | Mumbai | 21.90 | 18.07 | 25.85 | 0.00 |
| Hyderabad | Telangana | 742 | Mumbai | 22.43 | 19.44 | 25.49 | 0.00 |
| Bangalore | Karnataka | 358 | Mumbai | 26.19 | 22.76 | 29.72 | 0.00 |

### Largest pairwise gaps

| buy_city | sell_city | same_state | gross_gap_pct | ci_low_pct | ci_high_pct | p | n_buy | n_sell | q_bh |
|---|---|---|---|---|---|---|---|---|---|
| Kolkata | Bangalore | False | 48.42 | 43.85 | 53.14 | 0.00 | 534 | 358 | 0.00 |
| Kolkata | Hyderabad | False | 43.99 | 39.98 | 48.11 | 0.00 | 534 | 742 | 0.00 |
| Kolkata | Coimbatore | False | 43.37 | 38.07 | 48.88 | 0.00 | 534 | 636 | 0.00 |
| Kolkata | Chennai | False | 32.21 | 28.77 | 35.74 | 0.00 | 534 | 490 | 0.00 |
| Delhi | Bangalore | False | 28.98 | 25.47 | 32.60 | 0.00 | 554 | 358 | 0.00 |
| Kolkata | Ahmedabad | False | 26.35 | 21.97 | 30.88 | 0.00 | 534 | 224 | 0.00 |
| Mumbai | Bangalore | False | 26.19 | 22.76 | 29.72 | 0.00 | 789 | 358 | 0.00 |
| Delhi | Hyderabad | False | 25.13 | 21.88 | 28.48 | 0.00 | 554 | 742 | 0.00 |
| Delhi | Coimbatore | False | 24.60 | 20.34 | 29.00 | 0.00 | 554 | 636 | 0.00 |
| Kolkata | Kochi | False | 24.14 | 19.83 | 28.61 | 0.00 | 534 | 651 | 0.00 |

## H3: Delhi regulatory discount

**NOT SUPPORTED: triple-difference effect -5.8% (95% CI -12.2 to 1.1; p=0.097; n=83)**

| term | pct | ci_low_pct | ci_high_pct | p |
|---|---|---|---|---|
| delhi_x_diesel | -2.97 | -6.40 | 0.58 | 0.10 |
| delhi_x_near | -5.15 | -10.03 | 0.00 | 0.05 |
| diesel_x_near | 0.15 | -4.79 | 5.35 | 0.95 |
| ddd | -5.81 | -12.24 | 1.09 | 0.10 |

Term guide: `ddd` = extra discount for diesel cars aged 7-10 in Delhi, beyond what Delhi, diesel and age explain separately. That is the regulation's fingerprint.

## H4: dealer vs individual

| seller_type | vs | n | pct | ci_low_pct | ci_high_pct | p |
|---|---|---|---|---|---|---|
| Dealer | Individual | 676 | 3.80 | 1.55 | 6.09 | 0.00 |
| Trustmark Dealer | Individual | 27 | 1.03 | -3.63 | 5.91 | 0.67 |

### By segment (Dealer and Trustmark Dealer pooled vs Individual)

| segment | n_dealer | n_individual | pct | ci_low_pct | ci_high_pct | p | q_bh |
|---|---|---|---|---|---|---|---|
| brand_tier=luxury | 67 | 77 | -4.33 | -14.00 | 6.44 | 0.42 | 0.62 |
| brand_tier=mass | 455 | 5,313 | 3.31 | 1.15 | 5.53 | 0.00 | 0.01 |
| brand_tier=premium_mass | 181 | 823 | 1.77 | -4.52 | 8.48 | 0.59 | 0.76 |
| age_band=0-2 | 162 | 851 | 4.15 | 1.06 | 7.34 | 0.01 | 0.03 |
| age_band=3-5 | 297 | 1,885 | -2.44 | -5.07 | 0.26 | 0.08 | 0.17 |
| age_band=6-8 | 168 | 1,578 | 1.95 | -2.01 | 6.06 | 0.34 | 0.61 |
| age_band=9-11 | 58 | 1,114 | -1.28 | -8.14 | 6.09 | 0.73 | 0.82 |
| fuel=Diesel | 408 | 3,345 | 0.20 | -2.09 | 2.54 | 0.87 | 0.87 |
| fuel=Petrol | 293 | 2,778 | 7.49 | 3.54 | 11.60 | 0.00 | 0.00 |

### Exact-match check (same model, year, fuel, transmission)

- 360 matched cells, 3,156 listings. Median dealer premium **2.2%** (bootstrap 95% CI 0.0 to 4.4).
- Within matched cells, dealer cars have 12.6% fewer km than individual cars (median). If dealers stock clearly lower-km cars, part of the premium is selection rather than margin; the regression controls for km, the exact match does not.

## H6: are 'cheap' listings bargains or lemons?

- City dataset: 19.3% of model-by-city segments have mean errors significant at 5% (expected 5% by chance; binomial p=0.000).
- Seller dataset: 3.4% of model-by-seller segments (binomial p=0.837).
- Reading: a share near 5% means pricing errors are mostly idiosyncratic, i.e. driven by things the data cannot see (condition), so individual 'cheap' listings are not reliable buy signals.

### Model error spread by age (higher = more hidden-condition risk)

| age_band | n | sd |
|---|---|---|
| 0-2 | 986 | 0.185 |
| 3-5 | 2,281 | 0.133 |
| 6-8 | 1,692 | 0.169 |
| 9-11 | 713 | 0.213 |
| 12+ | 341 | 0.288 |

### Most underpriced decile vs the rest

| feature | underpriced_decile_median | rest_median | mannwhitney_p |
|---|---|---|---|
| age | 7.000 | 5.000 | 0.000 |
| km_driven | 60000.000 | 52237.000 | 0.000 |
| owner_count | 1.000 | 1.000 | 0.000 |
| price_lakh | 3.995 | 5.750 | 0.000 |

Limitation: condition is unobserved, so H6 cannot be confirmed with listing data alone. An inspection pilot is the real test.

## H7: liquidity

- City dataset: **SUPPORTED: more-listed models have tighter pricing (Spearman rho=-0.44, p=0.000)**
- Seller dataset: **SUPPORTED: more-listed models have tighter pricing (Spearman rho=-0.29, p=0.003)**

## Opportunity screen (gross, for Step 5)

| type | description | buy_city | sell_city | gross_spread_pct | ci_low_pct | ci_high_pct | n | q_bh |
|---|---|---|---|---|---|---|---|---|
| Geographic (inter-state) | Buy in Kolkata, sell in Bangalore | Kolkata | Bangalore | 48.42 | 43.85 | 53.14 | 892 | 0.00 |
| Geographic (inter-state) | Buy in Kolkata, sell in Hyderabad | Kolkata | Hyderabad | 43.99 | 39.98 | 48.11 | 1,276 | 0.00 |
| Geographic (inter-state) | Buy in Kolkata, sell in Coimbatore | Kolkata | Coimbatore | 43.37 | 38.07 | 48.88 | 1,170 | 0.00 |
| Geographic (inter-state) | Buy in Kolkata, sell in Chennai | Kolkata | Chennai | 32.21 | 28.77 | 35.74 | 1,024 | 0.00 |
| Geographic (inter-state) | Buy in Delhi, sell in Bangalore | Delhi | Bangalore | 28.98 | 25.47 | 32.60 | 912 | 0.00 |
| Geographic (inter-state) | Buy in Kolkata, sell in Ahmedabad | Kolkata | Ahmedabad | 26.35 | 21.97 | 30.88 | 758 | 0.00 |
| Geographic (inter-state) | Buy in Mumbai, sell in Bangalore | Mumbai | Bangalore | 26.19 | 22.76 | 29.72 | 1,147 | 0.00 |
| Geographic (inter-state) | Buy in Delhi, sell in Hyderabad | Delhi | Hyderabad | 25.13 | 21.88 | 28.48 | 1,296 | 0.00 |
| Geographic (inter-state) | Buy in Delhi, sell in Coimbatore | Delhi | Coimbatore | 24.60 | 20.34 | 29.00 | 1,190 | 0.00 |
| Geographic (inter-state) | Buy in Kolkata, sell in Kochi | Kolkata | Kochi | 24.14 | 19.83 | 28.61 | 1,185 | 0.00 |
| Geographic (inter-state) | Buy in Kolkata, sell in Jaipur | Kolkata | Jaipur | 23.20 | 19.43 | 27.08 | 947 | 0.00 |
| Geographic (inter-state) | Buy in Mumbai, sell in Hyderabad | Mumbai | Hyderabad | 22.43 | 19.44 | 25.49 | 1,531 | 0.00 |
| Geographic (inter-state) | Buy in Kolkata, sell in Pune | Kolkata | Pune | 22.22 | 19.02 | 25.51 | 1,156 | 0.00 |
| Geographic (inter-state) | Buy in Mumbai, sell in Coimbatore | Mumbai | Coimbatore | 21.90 | 18.07 | 25.85 | 1,425 | 0.00 |
| Geographic (inter-state) | Buy in Pune, sell in Bangalore | Pune | Bangalore | 21.43 | 18.01 | 24.96 | 980 | 0.00 |
