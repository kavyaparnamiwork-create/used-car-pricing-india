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
| `run_all.sh` | Runs cleaning, Steps 3-5 and all tests in order |
| `tests/` | Unit tests (cleaning, unit economics) and parameter-recovery tests on simulated data (Steps 3-4) |
| `notebooks/` | EDA, pricing model, inefficiency analysis, unit economics (next steps) |
| `outputs/` | Generated tables, charts and summaries per step (`step5/` is already populated) |

## Quick start

```
pip install -r requirements.txt
# download raw files into data/raw/  (see data/README_data.md)
bash run_all.sh
```

Python 3.10+; tested with pandas 3.0, scikit-learn 1.9, matplotlib 3.11.

## Pipeline and status

| Step | Script | Needs Kaggle data? | Status |
|---|---|---|---|
| 1. Hypotheses | `00_hypotheses.md` | No | Done |
| 2. Cleaning | `run_cleaning.py` | Yes | Code tested on fixtures; run on real data |
| 3. Pricing model | `run_pricing_model.py` | Yes | Code validated by parameter recovery; run on real data |
| 4. Inefficiencies | `run_inefficiency.py` | Yes (plus Step 3 outputs) | Code validated by parameter recovery; run on real data |
| 5. Unit economics | `run_unit_economics.py` | No (uses Step 4 if present) | Run; results in `outputs/step5/` |

Each step writes a `summary.md` in its output folder. Every judgement call is in
`assumptions_log.md`; every cost input and its source is in `config/`.

## Starting your own repository

The zip includes a git history (five commits, hypotheses first). Either keep it:

```
git config user.name "Your Name" && git config user.email "you@example.com"
git remote add origin <your-repo-url> && git push -u origin main
```

or start fresh with `rm -rf .git && git init`. If you start fresh, commit
`00_hypotheses.md` on its own first so the order of work stays visible.
Raw Kaggle files are git-ignored (`data/raw/`); check each dataset's licence
before committing processed data.
# used-car-pricing-india
