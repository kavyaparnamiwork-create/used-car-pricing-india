"""
Step 3: fit the pricing models and write all outputs.

Usage (after run_cleaning.py):
    python run_pricing_model.py

Outputs, per dataset, in outputs/step3/<city|seller>/:
    metrics.csv              model comparison vs baselines (random + unseen-model CV)
    spec_ladder.csv          cumulative CV R^2 as feature groups are added
    driver_importance.csv    out-of-sample importance of each feature group
    ols_coefficients.csv     % effects with cluster-robust 95% CIs (model FE hidden)
    h1_depreciation.csv      annual depreciation by brand tier + verdict in summary
    oof_predictions.csv      out-of-fold predictions and residuals (input to Step 4)
    fig_*.png                charts for the deck
plus outputs/step3/summary.md
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src.pricing_model import H1_EVAL_AGE, run  # noqa: E402

DATASETS = {
    "city": ("data/processed/listings_city.csv", "city", "City dataset"),
    "seller": ("data/processed/listings_seller.csv", "seller_type", "Seller dataset"),
}


def _md(df: pd.DataFrame, fmt="{:.3f}") -> str:
    d = df.copy()
    for c in d.select_dtypes("number").columns:
        f = "{:,.0f}" if pd.api.types.is_integer_dtype(d[c]) else fmt
        d[c] = d[c].map(lambda v, f=f: "" if pd.isna(v) else f.format(v))
    head = "| " + " | ".join(map(str, d.columns)) + " |"
    sep = "|" + "---|" * len(d.columns)
    rows = ["| " + " | ".join(map(str, r)) + " |" for r in d.itertuples(index=False)]
    return "\n".join([head, sep, *rows])


def charts(r: dict, out: Path, label: str) -> None:
    # Driver importance
    imp = r["importance"].iloc[::-1]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    ax[0].barh(imp["group"], imp["ols_drop_group_r2_loss"], color="#2b6cb0")
    ax[0].set_title("OLS: R² lost when group removed")
    ax[1].barh(imp["group"], imp["gbm_permutation_r2_loss"], color="#c05621")
    ax[1].set_title("Gradient boosting: R² lost when shuffled")
    for a in ax:
        a.set_xlabel("Out-of-sample R² loss (log price)")
    fig.suptitle(f"{label}: what drives asking prices")
    fig.tight_layout()
    fig.savefig(out / "fig_driver_importance.png", dpi=160)
    plt.close(fig)

    # Specification ladder
    lad = r["ladder"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(lad["step"], lad["r2_log"], marker="o", color="#2b6cb0")
    ax.set_xticks(lad["step"], [f"+ {a}" for a in lad["adds"]], rotation=25, ha="right")
    ax.set_ylabel("Cross-validated R² (log price)")
    ax.set_ylim(0, 1)
    ax.set_title(f"{label}: explanatory power as feature groups are added")
    fig.tight_layout()
    fig.savefig(out / "fig_spec_ladder.png", dpi=160)
    plt.close(fig)

    # Depreciation curves by brand tier (value index, age 0 = 100)
    p = r["res"].params
    ages = np.arange(0, 16)
    fig, ax = plt.subplots(figsize=(7, 4))
    for tier in r["h1"]["rates"]["tier"]:
        b = p["age"] + p.get(f"age:brand_tier={tier}", 0.0)
        ax.plot(ages, 100 * np.exp(b * ages + p["age2"] * ages ** 2), label=tier)
    ax.set_xlabel("Vehicle age (years)")
    ax.set_ylabel("Asking-price index (age 0 = 100)")
    ax.set_title(f"{label}: depreciation by brand tier (model, km, fuel held constant)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "fig_depreciation_by_tier.png", dpi=160)
    plt.close(fig)

    # Predicted vs actual (out-of-fold)
    o = r["oof"]
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(o["pred_lakh_gbm"], o["price_lakh"], s=4, alpha=0.3)
    lim = [o["price_lakh"].min(), o["price_lakh"].max()]
    ax.plot(lim, lim, color="black", lw=1)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Predicted (out-of-fold), ₹ lakh")
    ax.set_ylabel("Asking price, ₹ lakh")
    ax.set_title(f"{label}: gradient boosting fit")
    fig.tight_layout()
    fig.savefig(out / "fig_pred_vs_actual.png", dpi=160)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="outputs/step3")
    ap.add_argument("--city-file", default=DATASETS["city"][0])
    ap.add_argument("--seller-file", default=DATASETS["seller"][0])
    args = ap.parse_args()
    paths = {"city": args.city_file, "seller": args.seller_file}

    root = Path(args.out_dir)
    summary = ["# Step 3: pricing model results", "",
               "All prices are asking prices. R² is on log price. "
               "'Unseen models' = GroupKFold by model.", ""]
    for key, (_, market, label) in DATASETS.items():
        df = pd.read_csv(paths[key])
        r = run(df, market)
        out = root / key
        out.mkdir(parents=True, exist_ok=True)
        r["metrics"].to_csv(out / "metrics.csv", index=False)
        r["ladder"].to_csv(out / "spec_ladder.csv", index=False)
        r["importance"].to_csv(out / "driver_importance.csv", index=False)
        r["coefficients"].to_csv(out / "ols_coefficients.csv", index=False)
        r["h1"]["rates"].to_csv(out / "h1_depreciation.csv", index=False)
        r["oof"].to_csv(out / "oof_predictions.csv", index=False)
        charts(r, out, label)

        coef = r["coefficients"]
        main_terms = coef[~coef["term"].str.contains(":") & (coef["term"] != "const")]
        summary += [
            f"## {label} (n = {r['n']:,}, market dimension = {market})", "",
            "### Model performance vs baselines", "", _md(r["metrics"]), "",
            "### Cumulative explanatory power (CV R²)", "",
            _md(r["ladder"][["step", "adds", "r2_log", "mdape_pct"]]), "",
            "### Driver importance (out-of-sample R² loss)", "", _md(r["importance"]), "",
            "### Key OLS effects (% change in asking price; cluster-robust 95% CI)", "",
            _md(main_terms[["term", "pct_effect", "ci_low_pct", "ci_high_pct", "p"]], "{:.2f}"), "",
            f"### H1: depreciation by brand tier (evaluated at age {H1_EVAL_AGE})", "",
            _md(r["h1"]["rates"], "{:.3f}"), "",
            f"**Verdict:** {r['h1']['verdict']}", "",
            f"{r['h1']['front_loading']}", "",
        ]
    summary += [
        "## Reading notes", "",
        "- Age and km effects are per unit: `age` with `age2` gives a curved depreciation path; "
        "`log_km` is the % price change for a 1% (x0.01) change in km, so a 10% increase in km "
        "changes price by about coef x 0.1.",
        "- Specs add little once model fixed effects are in, because power and engine size "
        "barely vary within a model. That is expected, not a sign specs don't matter.",
        "- Market coefficients (city / seller type) are the input to Step 4; they are "
        "*controlled* differences, not raw averages.",
        "- Permutation importance is understated for correlated groups (e.g. specs vs model).",
    ]
    (root / "summary.md").write_text("\n".join(summary), encoding="utf-8")
    print(f"Done. See {root / 'summary.md'}")


if __name__ == "__main__":
    main()
