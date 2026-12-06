# Step 3: pricing model results

All prices are asking prices. R² is on log price. 'Unseen models' = GroupKFold by model.

## City dataset (n = 6,013, market dimension = city)

### Model performance vs baselines

| model | cv | r2_log | mae_lakh | mape_pct | mdape_pct |
|---|---|---|---|---|---|
| Baseline: global median | random 5-fold | -0.012 | 6.023 | 72.911 | 51.304 |
| Baseline: model median | random 5-fold | 0.775 | 2.918 | 35.541 | 21.860 |
| OLS hedonic (model FE) | random 5-fold | 0.951 | 1.339 | 14.034 | 9.705 |
| Gradient boosting | random 5-fold | 0.960 | 1.152 | 12.231 | 8.122 |
| Baseline: global median | unseen models | -0.038 | 6.100 | 74.907 | 53.243 |
| Baseline: model median | unseen models | 0.422 | 4.535 | 65.078 | 42.721 |
| OLS hedonic (brand FE) | unseen models | 0.915 | 1.912 | 20.520 | 15.637 |
| Gradient boosting | unseen models | 0.896 | 2.109 | 22.177 | 17.073 |

### Cumulative explanatory power (CV R²)

| step | adds | r2_log | mdape_pct |
|---|---|---|---|
| 1 | Age | 0.255 | 53.827 |
| 2 | Usage (km, owners) | 0.257 | 53.285 |
| 3 | Brand & model | 0.926 | 13.258 |
| 4 | Fuel & transmission | 0.930 | 12.851 |
| 5 | Specs (power, engine, seats) | 0.936 | 12.595 |
| 6 | Market (city) | 0.951 | 9.705 |

### Driver importance (out-of-sample R² loss)

| group | ols_drop_group_r2_loss | gbm_permutation_r2_loss |
|---|---|---|
| Age | 0.062 | 0.321 |
| Brand & model | 0.061 | 0.380 |
| Market (city) | 0.015 | 0.037 |
| Specs (power, engine, seats) | 0.005 | 0.298 |
| Fuel & transmission | 0.003 | 0.018 |
| Usage (km, owners) | 0.003 | 0.018 |

### Key OLS effects (% change in asking price; cluster-robust 95% CI)

| term | pct_effect | ci_low_pct | ci_high_pct | p |
|---|---|---|---|---|
| age | -8.17 | -9.59 | -6.73 | 0.00 |
| age2 | -0.10 | -0.18 | -0.01 | 0.02 |
| log_km | -7.74 | -9.04 | -6.42 | 0.00 |
| owner_count | -6.24 | -7.75 | -4.72 | 0.00 |
| log_power | 59.29 | 41.21 | 79.69 | 0.00 |
| log_engine | 4.45 | -10.50 | 21.91 | 0.58 |
| seats_imp | -0.32 | -3.90 | 3.40 | 0.86 |
| fuel=CNG/LPG | 13.42 | 5.15 | 22.35 | 0.00 |
| fuel=Diesel | 10.09 | 4.20 | 16.31 | 0.00 |
| transmission=Automatic | 11.97 | 9.78 | 14.22 | 0.00 |
| city=Ahmedabad | 7.39 | 3.95 | 10.93 | 0.00 |
| city=Bangalore | 25.74 | 22.32 | 29.26 | 0.00 |
| city=Chennai | 12.25 | 9.40 | 15.18 | 0.00 |
| city=Coimbatore | 21.61 | 17.84 | 25.50 | 0.00 |
| city=Delhi | -2.02 | -4.39 | 0.41 | 0.10 |
| city=Hyderabad | 22.35 | 19.33 | 25.46 | 0.00 |
| city=Jaipur | 4.44 | 1.56 | 7.40 | 0.00 |
| city=Kochi | 5.28 | 2.51 | 8.13 | 0.00 |
| city=Kolkata | -14.69 | -16.90 | -12.42 | 0.00 |
| city=Pune | 3.70 | 1.14 | 6.32 | 0.00 |

### H1: depreciation by brand tier (evaluated at age 5)

| tier | n | annual_depr_pct_at_age5 | interaction_vs_mass | p_vs_mass |
|---|---|---|---|---|
| luxury | 988 | 11.252 | -0.024 | 0.001 |
| mass | 3,476 | 9.057 |  |  |
| premium_mass | 1,549 | 10.902 | -0.020 | 0.002 |

**Verdict:** PARTLY: gap 2.2 pp/yr is significant (p=0.001) but below the 3.0 pp threshold

Front-loading (age^2 > 0): coef=-0.0010, p=0.024 -> not supported

## Seller dataset (n = 6,917, market dimension = seller_type)

### Model performance vs baselines

| model | cv | r2_log | mae_lakh | mape_pct | mdape_pct |
|---|---|---|---|---|---|
| Baseline: global median | random 5-fold | -0.003 | 2.753 | 79.523 | 42.857 |
| Baseline: model median | random 5-fold | 0.700 | 1.479 | 35.078 | 21.538 |
| OLS hedonic (model FE) | random 5-fold | 0.916 | 0.778 | 16.487 | 12.138 |
| Gradient boosting | random 5-fold | 0.924 | 0.702 | 15.414 | 11.022 |
| Baseline: global median | unseen models | -0.012 | 2.769 | 80.976 | 42.857 |
| Baseline: model median | unseen models | 0.057 | 2.748 | 80.234 | 45.909 |
| OLS hedonic (brand FE) | unseen models | 0.876 | 1.025 | 21.293 | 16.224 |
| Gradient boosting | unseen models | 0.855 | 1.049 | 22.948 | 16.781 |

### Cumulative explanatory power (CV R²)

| step | adds | r2_log | mdape_pct |
|---|---|---|---|
| 1 | Age | 0.516 | 30.200 |
| 2 | Usage (km, owners) | 0.530 | 28.807 |
| 3 | Brand & model | 0.905 | 12.631 |
| 4 | Fuel & transmission | 0.910 | 12.084 |
| 5 | Specs (power, engine, seats) | 0.916 | 12.126 |
| 6 | Market (seller_type) | 0.916 | 12.138 |

### Driver importance (out-of-sample R² loss)

| group | ols_drop_group_r2_loss | gbm_permutation_r2_loss |
|---|---|---|
| Age | 0.098 | 0.619 |
| Brand & model | 0.075 | 0.341 |
| Specs (power, engine, seats) | 0.006 | 0.172 |
| Fuel & transmission | 0.006 | 0.015 |
| Usage (km, owners) | 0.003 | 0.022 |
| Market (seller_type) | 0.000 | 0.000 |

### Key OLS effects (% change in asking price; cluster-robust 95% CI)

| term | pct_effect | ci_low_pct | ci_high_pct | p |
|---|---|---|---|---|
| age | -10.56 | -12.38 | -8.70 | 0.00 |
| age2 | 0.10 | -0.02 | 0.22 | 0.10 |
| log_km | -4.11 | -5.39 | -2.81 | 0.00 |
| owner_count | -5.33 | -6.50 | -4.15 | 0.00 |
| log_power | 79.25 | 52.22 | 111.09 | 0.00 |
| log_engine | -3.67 | -23.65 | 21.53 | 0.75 |
| seats_imp | -0.44 | -2.62 | 1.79 | 0.70 |
| fuel=CNG/LPG | 2.02 | -5.95 | 10.67 | 0.63 |
| fuel=Diesel | 22.89 | 16.04 | 30.14 | 0.00 |
| transmission=Automatic | 8.36 | 5.06 | 11.77 | 0.00 |
| seller_type=Dealer | 2.74 | 0.47 | 5.05 | 0.02 |
| seller_type=Trustmark Dealer | -0.30 | -4.54 | 4.13 | 0.89 |

### H1: depreciation by brand tier (evaluated at age 5)

| tier | n | annual_depr_pct_at_age5 | interaction_vs_mass | p_vs_mass |
|---|---|---|---|---|
| luxury | 144 | 12.725 | -0.035 | 0.000 |
| mass | 5,768 | 9.643 |  |  |
| premium_mass | 1,004 | 11.452 | -0.020 | 0.020 |
| unmapped | 1 | 11.748 | -0.024 | 0.001 |

**Verdict:** SUPPORTED: luxury depreciates 3.1 pp/yr faster than mass (p=0.000)

Front-loading (age^2 > 0): coef=0.0010, p=0.100 -> not supported

## Reading notes

- Age and km effects are per unit: `age` with `age2` gives a curved depreciation path; `log_km` is the % price change for a 1% (x0.01) change in km, so a 10% increase in km changes price by about coef x 0.1.
- Specs add little once model fixed effects are in, because power and engine size barely vary within a model. That is expected, not a sign specs don't matter.
- Market coefficients (city / seller type) are the input to Step 4; they are *controlled* differences, not raw averages.
- Permutation importance is understated for correlated groups (e.g. specs vs model).