# Data documentation

All prices in this project are **advertised listing (asking) prices**, not
actual transaction prices. Every conclusion about "price" should be read as
"asking price" unless stated otherwise.

## 1. Sources

| | City dataset | Seller dataset |
|---|---|---|
| Kaggle name | Used Cars Price Prediction | Vehicle dataset from CarDekho |
| URL | https://www.kaggle.com/datasets/avikasliwal/used-cars-price-prediction | https://www.kaggle.com/datasets/nehalbirla/vehicle-dataset-from-cardekho |
| File used | `train-data.csv` (the test file has no price column) | `Car details v3.csv` |
| Rows (as reported, verify on download) | ~6,000 train rows (~7,250 incl. test) | 8,128 |
| Original platform | CarDekho listings, via a 2019 hackathon (MachineHack / Imarticus) | CarDekho listings |
| Key field for us | `Location` (11 cities) | `seller_type` (Individual / Dealer / Trustmark Dealer) |
| Missing for us | Seller type | City |
| Hypotheses served | H1, H2, H3, H5, H6, H7 | H1, H4, H5, H6, H7 |
| Licence | *Record what the Kaggle page shows* | *Record what the Kaggle page shows* |
| Downloaded on | *YYYY-MM-DD* | *YYYY-MM-DD* |

**Provenance caveat (seller dataset):** the Kaggle description says the data was web-scraped and that CarDekho is one source, but other unnamed websites may also have been used. Treat its platform origin as partly unknown.

**Why two datasets rather than one:** no single public Indian dataset has both
city and seller type. Each dataset tests a different hypothesis, and they are
**never pooled** into one regression, because they come from different scrapes
with different time frames and field definitions. Shared findings (e.g. the
depreciation rate) are compared across the two as a robustness check.

**Optional robustness source:** "CarDekho Used Car Dataset" (Kaggle,
manishkr1754, ~15k rows). Check for overlap with the seller dataset before using
it; it may come from the same underlying scrape.

## 2. How to reproduce

1. Download both datasets from Kaggle (a free account is required).
2. Place the files in `data/raw/` with their original names.
3. From the repo root run:
   ```
   pip install -r requirements.txt
   python run_cleaning.py
   ```
4. Outputs: `data/processed/listings_city.csv`, `data/processed/listings_seller.csv`,
   `outputs/exclusion_log.csv`, `outputs/data_quality_report.md`.

If the licence does not permit redistribution, the raw files are not included
in the submission. These steps reproduce them exactly.

## 3. Collection date

Neither dataset states its scrape date. It is **inferred** from the newest model
year present (2019 for the city dataset, 2020 for the seller dataset). Vehicle
age is computed relative to that year, so age may be off by up to one year. This
shifts the regression intercept but not the depreciation slope.

**Implication:** both datasets predate the COVID-era used-car price spike, the
January 2025 GST change on used cars, the September 2025 GST 2.0 cuts on new
cars, and the 2025-26 Delhi end-of-life vehicle enforcement. Findings describe
the *structure* of pricing, not current price levels.

## 4. Harmonised schema

| Column | Meaning | Notes |
|---|---|---|
| `source` | `city_dataset` or `seller_dataset` | |
| `brand`, `model`, `variant` | Split from the raw name | `model` includes brand, e.g. "Maruti Swift" |
| `brand_tier` | mass / premium_mass / luxury | Analyst assumption (A5) |
| `year`, `age`, `age_band` | Model year; age vs reference year | Bands: 0-2, 3-5, 6-8, 9-11, 12+ |
| `km_driven`, `log_km`, `km_per_year` | Odometer reading | |
| `fuel`, `transmission` | | |
| `owner_count` | 1-4 (4 = fourth or more) | |
| `seller_type`, `is_dealer` | Seller dataset only | |
| `city` | City dataset only | Listing city, not registration state |
| `engine_cc`, `power_bhp`, `seats` | Parsed from text | |
| `fuel_eff_value`, `fuel_eff_unit` | Fuel efficiency | Raw column is called "Mileage" but means kmpl or km/kg, **not** distance driven |
| `new_price_lakh` | New-car price | City dataset only, mostly missing |
| `price_lakh`, `log_price` | Asking price, INR lakh | Target variable |
| `is_top_model` | Among the 20 most-listed models | Liquidity scope (H7) |
| `flag_high_km_per_year` | > 60,000 km/year | Flag only, kept |
| `flag_price_extreme` | > ~2.7x from the median for same model and age band | Flag only, kept |

## 5. Cleaning rules

Removed (logged in `outputs/exclusion_log.csv`):

| Rule | Rationale |
|---|---|
| Exact duplicate rows | Inflate sample size and leak between cross-validation folds |
| Missing or non-positive price | Unusable target |
| Missing or future model year | Cannot compute age |
| km < 100 or > 500,000 | Placeholders or data-entry errors |
| Electric fuel | Too few rows to estimate; would distort fuel effects |
| "Test Drive Car" owner type (seller dataset) | Not a normal used-car sale; tiny group |

Flagged but kept: unusually high annual km and extreme prices relative to
peers. These are reviewed manually and tested in sensitivity runs (with and
without), because a "suspicious" luxury car price may be legitimate.

Not parsed: `torque` (inconsistent units and highly collinear with power).

## 6. Known limitations and biases

1. **Asking, not transaction, prices.** Real sale prices are typically lower,
   and the gap may vary by seller type, which matters directly for H4.
2. **Single platform.** CarDekho listings over-represent urban, online,
   dealer-listed cars. Offline and informal sales are missing.
3. **Survivorship.** Cars that sell quickly are under-represented in a snapshot,
   and overpriced cars that linger are over-represented.
4. **No condition data.** Accident history, service records and cosmetic state
   are unobserved. These are the main omitted variables in every model (H6).
5. **City is the listing location.** "Delhi" excludes Gurgaon and Noida, so the
   NCR effect (H3) can only be tested partially.
6. **Uneven coverage.** Some cities, brands and fuel types have small samples.
   Estimates for these carry wide confidence intervals and are reported as such.
7. **Dated data.** See section 3.

## 7. Optional freshness check

To test whether key patterns still hold, a small manual sample can be
collected: for example 100-150 current listings of 3 liquid models across 3-4
cities, recorded by hand with date and URL. Check the platform's terms of use
first; automated scraping tools exist but may breach them. This sample is used
only to check the **direction** of effects (city premium, dealer premium), not
to retrain the model.
