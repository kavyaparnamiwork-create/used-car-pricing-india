# Data quality report

## City dataset (Used Cars Price Prediction)

- Raw rows: **6,019**  ->  clean rows: **6,013** (99.9% retained)
- Model years: 1998-2019; reference year for age: 2019 (inferred, see assumptions log)
- Brands: 30, models: 225; top-20 models cover 46.0% of rows
- Flagged (kept): high km/year = 34, extreme price vs peers = 8
- Unmapped brand tiers: []

### Exclusions

| reason | rows_removed | rows_remaining |
|---|---|---|
| raw_rows | 0 | 6019 |
| exact_duplicate | 0 | 6019 |
| missing_or_nonpositive_price | 0 | 6019 |
| missing_or_future_year | 0 | 6019 |
| km_below_min | 0 | 6019 |
| km_above_max | 4 | 6015 |
| fuel_electric_too_few | 2 | 6013 |

### Missingness (% of clean rows)

| index | pct_missing |
|---|---|
| seller_type | 100.0 |
| is_dealer | 100.0 |
| new_price_lakh | 86.3 |
| power_bhp | 2.4 |
| fuel_eff_value | 1.1 |
| fuel_eff_unit | 1.1 |
| seats | 0.7 |
| engine_cc | 0.6 |

### Rows by city

| city | rows |
|---|---|
| Mumbai | 789 |
| Hyderabad | 742 |
| Kochi | 651 |
| Coimbatore | 636 |
| Pune | 622 |
| Delhi | 554 |
| Kolkata | 534 |
| Chennai | 490 |
| Jaipur | 413 |
| Bangalore | 358 |
| Ahmedabad | 224 |

### Rows by fuel

| fuel | rows |
|---|---|
| Diesel | 3202 |
| Petrol | 2745 |
| CNG | 56 |
| LPG | 10 |

### Rows by transmission

| transmission | rows |
|---|---|
| Manual | 4297 |
| Automatic | 1716 |

### Rows by brand_tier

| brand_tier | rows |
|---|---|
| mass | 3476 |
| premium_mass | 1549 |
| luxury | 988 |

### Rows by age_band

| age_band | rows |
|---|---|
| 3-5 | 2281 |
| 6-8 | 1692 |
| 0-2 | 986 |
| 9-11 | 713 |
| 12+ | 341 |

## Seller dataset (CarDekho Car details v3)

- Raw rows: **8,128**  ->  clean rows: **6,917** (85.1% retained)
- Model years: 1983-2020; reference year for age: 2020 (inferred, see assumptions log)
- Brands: 32, models: 215; top-20 models cover 51.6% of rows
- Flagged (kept): high km/year = 30, extreme price vs peers = 12
- Unmapped brand tiers: ['Peugeot']

### Exclusions

| reason | rows_removed | rows_remaining |
|---|---|---|
| raw_rows | 0 | 8128 |
| exact_duplicate | 1202 | 6926 |
| test_drive_car | 5 | 6921 |
| missing_or_nonpositive_price | 0 | 6921 |
| missing_or_future_year | 0 | 6921 |
| km_below_min | 1 | 6920 |
| km_above_max | 3 | 6917 |
| fuel_electric_too_few | 0 | 6917 |

### Missingness (% of clean rows)

| index | pct_missing |
|---|---|
| city | 100.0 |
| new_price_lakh | 100.0 |
| fuel_eff_value | 3.2 |
| fuel_eff_unit | 3.2 |
| engine_cc | 3.0 |
| power_bhp | 3.0 |
| seats | 3.0 |

### Rows by seller_type

| seller_type | rows |
|---|---|
| Individual | 6214 |
| Dealer | 676 |
| Trustmark Dealer | 27 |

### Rows by fuel

| fuel | rows |
|---|---|
| Diesel | 3753 |
| Petrol | 3071 |
| CNG | 55 |
| LPG | 38 |

### Rows by transmission

| transmission | rows |
|---|---|
| Manual | 6337 |
| Automatic | 580 |

### Rows by brand_tier

| brand_tier | rows |
|---|---|
| mass | 5768 |
| premium_mass | 1004 |
| luxury | 144 |
| unmapped | 1 |

### Rows by age_band

| age_band | rows |
|---|---|
| 3-5 | 2182 |
| 6-8 | 1746 |
| 9-11 | 1172 |
| 0-2 | 1013 |
| 12+ | 804 |
