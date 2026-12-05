# Used-car pricing and arbitrage in India

Take-home analysis: what drives used-car asking prices in India, and where
systematic price differences could support a profitable resale business.

## Repo map

| Path | Contents |
|---|---|
| `00_hypotheses.md` | Hypotheses and decision rules, committed before any data work |
| `data/README_data.md` | Sources, download steps, schema, cleaning rules, limitations |
| `assumptions_log.md` | Every judgement call and its sensitivity |
| `src/cleaning.py` | Parsers and harmonised cleaning pipeline |
| `run_cleaning.py` | Runs cleaning, writes processed data and quality report |
| `src/pricing_model.py` | Step 3: hedonic OLS, gradient boosting, CV, driver importance, H1 test |
| `run_pricing_model.py` | Runs Step 3, writes tables, charts and `outputs/step3/summary.md` |
| `src/inefficiency.py` | Step 4: controlled city gaps, Delhi triple difference, dealer premium, residual structure, liquidity, opportunity screen |
| `run_inefficiency.py` | Runs Step 4, writes tables, charts, `outputs/step4/summary.md` and `opportunity_screen.csv` |
| `config/` | Step 5 cost assumptions and state road-tax rates, each with low/base/high and a source |
| `src/unit_economics.py` | Step 5: retail deal and relocation P&L, break-even, tornado, Monte Carlo, calibration |
| `run_unit_economics.py` | Runs Step 5 (works without the Kaggle data; nets Step 4 spreads when present) |
| `run_all.sh` | Runs cleaning, Steps 3-4 and all tests in order |
| `tests/` | Unit tests (cleaning) and parameter-recovery tests on simulated data (Steps 3-4) |
| `notebooks/` | EDA, pricing model, inefficiency analysis, unit economics (next steps) |
| `outputs/` | Charts, model metrics, exclusion log, data quality report |

## Quick start

```
pip install -r requirements.txt
# download raw files into data/raw/  (see data/README_data.md)
bash run_all.sh
```
