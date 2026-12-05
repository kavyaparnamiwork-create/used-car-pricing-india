# Assumptions log

Every judgement call in the analysis, where it comes from, and how much the
results depend on it. "Sensitivity" is filled in once the analysis is run.

| ID | Assumption | Source / rationale | Used in | Sensitivity |
|---|---|---|---|---|
| A1 | Listing prices are a proxy for market value; transaction prices are lower by an unknown margin | No public transaction data | All | Discussed qualitatively; tested via haircut scenarios in unit economics |
| A2 | Collection year = newest model year in each dataset (2019, 2020) | Scrape date not published | `age` | Shifts intercept only; slopes unchanged |
| A3 | km < 100 or > 500,000 are errors | Placeholders / implausible odometer readings | Cleaning | Re-run with 50 / 1,000,000 |
| A4 | > 60,000 km/year is suspicious but possible (taxis, highway use) | Analyst judgement | Flag only | Re-run excluding flagged rows |
| A5 | Brand tiers: mass / premium-mass / luxury (see `BRAND_TIER` in code) | Price positioning and service-network depth in India | H1 | Re-run with alternative tiering |
| A6 | Top-20 most-listed models = "liquid" inventory | Listing count as a proxy for demand | H7, scope | Re-run with top-10 / top-30 |
| A7 | The two datasets are analysed separately, never pooled | Different scrapes, periods and fields | All | Compare shared coefficients across datasets |
| A8 | Electric cars excluded | Too few rows | Cleaning | n/a |
| A9 | Cost figures (road tax, logistics, refurbishment) are researched estimates, not observed data | Public sources, cited individually | Unit economics | Sensitivity table on each cost line |
| A10 | Price extremes are flagged at > ~2.7x the peer median (log deviation > 1.0) | Analyst judgement | Flag only | Re-run with 0.7 / 1.3 |
| A11 | Models with < 5 listings are pooled into "Other <brand>" (threshold raised if > 250 models remain) | Too few rows to estimate a model effect reliably | Step 3 | Re-run with threshold 3 / 10 |
| A12 | Missing power, engine and seats are imputed with the model median, then the global median (OLS only; GBM uses NaN) | Specs are near-constant within a model | Step 3 | Compare OLS on complete cases |
| A13 | Missing owner count set to 1 (first owner) | Most common value; very few missing | Step 3 | Re-run excluding missing |
| A14 | Reference levels: Petrol, Manual, mass tier, Individual seller, most common city | Interpretability: effects read relative to the typical car | Step 3 | None (reparametrisation only) |
| A15 | Tier depreciation rates compared at age 5 | Middle of the typical age range in the data | H1 | Report ages 3 and 8 |
| A16 | Segment-level regressions need >= 30 listings per city or seller group | Smaller cells give unstable estimates | Step 4 | Re-run with 20 / 50 |
| A17 | Segment residual means need >= 10 listings | Minimum for a usable t-test | Step 4 (H6) | Re-run with 20 |
| A18 | Cluster-robust SEs only when >= 10 clusters, else heteroskedasticity-robust (HC1) | Cluster SEs are biased downward with few clusters | Steps 3-4 | Note affected segments (e.g. luxury with few models) |
| A19 | H3 windows: "young" = 2-5 years, "near limit" = 7-10 years; age 6 excluded | Delhi diesel limit is 10 years; buyers discount cars with little legal life left | H3 | Re-run with 8-10 as near limit |
| A20 | Same-state city pairs face no re-registration cost; inter-state pairs do | State road tax applies on re-registration | H2 | n/a (structural) |
