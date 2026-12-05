"""
Step 4: pricing-inefficiency analysis.

Usage (after run_cleaning.py and run_pricing_model.py):
    python run_inefficiency.py

Writes outputs/step4/: CSV tables, fig_*.png charts, summary.md, and
opportunity_screen.csv (the input to Step 5's unit economics).
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src.inefficiency import run  # noqa: E402


def _md(df: pd.DataFrame, fmt="{:.2f}") -> str:
    if df is None or len(df) == 0:
        return "_No rows (insufficient data)._"
    d = df.copy()
    for c in d.select_dtypes("number").columns:
        f = "{:,.0f}" if pd.api.types.is_integer_dtype(d[c]) else fmt
        d[c] = d[c].map(lambda v, f=f: "" if pd.isna(v) else f.format(v))
    head = "| " + " | ".join(map(str, d.columns)) + " |"
    rows = ["| " + " | ".join(map(str, r)) + " |" for r in d.itertuples(index=False)]
    return "\n".join([head, "|" + "---|" * len(d.columns), *rows])


def _errbar(ax, labels, est, lo, hi, color="#2b6cb0"):
    y = np.arange(len(labels))
    ax.errorbar(est, y, xerr=[np.array(est) - np.array(lo), np.array(hi) - np.array(est)],
                fmt="o", color=color, ecolor="#999", capsize=3)
    ax.set_yticks(y, labels)
    ax.axvline(0, color="black", lw=0.8)


def charts(r: dict, out: Path) -> None:
    prem = r["city"]["premia"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    _errbar(ax, [f"{c} ({s})" for c, s in zip(prem["city"], prem["state"])],
            prem["pct"], prem["ci_low_pct"], prem["ci_high_pct"])
    ax.set_xlabel(f"Asking-price premium vs {r['city']['summary']['reference_city']} (%), like-for-like")
    ax.set_title("City premia after controlling for model, age, km, fuel, specs")
    fig.tight_layout(); fig.savefig(out / "fig_city_premia.png", dpi=160); plt.close(fig)

    pairs = r["city"]["pairs"]
    fig, ax = plt.subplots(figsize=(7, 3.5))
    for flag, color, lab in [(True, "#2f855a", "Same state (no re-registration)"),
                             (False, "#c05621", "Inter-state")]:
        v = pairs.loc[pairs["same_state"] == flag, "gross_gap_pct"]
        ax.scatter(v, np.full(len(v), 1 if flag else 0) + np.random.default_rng(0).uniform(-.15, .15, len(v)),
                   color=color, label=lab, alpha=0.7)
    ax.set_yticks([0, 1], ["Inter-state", "Same state"])
    ax.set_xlabel("Gross like-for-like gap between city pairs (%)")
    ax.set_title("Are same-state city gaps smaller than inter-state gaps?")
    fig.tight_layout(); fig.savefig(out / "fig_city_pair_gaps.png", dpi=160); plt.close(fig)

    cells = r["delhi"].get("cells", pd.DataFrame())
    if len(cells):
        order = ["0-2", "3-5", "6-8", "9-11", "12+"]
        fig, ax = plt.subplots(figsize=(7, 4))
        for fuel, color in [("Diesel", "#c05621"), ("Petrol", "#2b6cb0")]:
            c = cells[cells["fuel"] == fuel].set_index("age_band").reindex([o for o in order if o in set(cells["age_band"])]).dropna()
            ax.errorbar(c.index, c["pct"], yerr=[c["pct"] - c["ci_low_pct"], c["ci_high_pct"] - c["pct"]],
                        marker="o", capsize=3, label=fuel, color=color)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xlabel("Vehicle age band (years)")
        ax.set_ylabel("Delhi vs other cities (%)")
        ax.set_title("Delhi price gap by age and fuel (diesel limit = 10 years)")
        ax.legend(); fig.tight_layout(); fig.savefig(out / "fig_delhi_age_fuel.png", dpi=160); plt.close(fig)

    seg = r["seller"]["segments"]
    if len(seg):
        fig, ax = plt.subplots(figsize=(7, 0.45 * len(seg) + 1.5))
        _errbar(ax, seg["segment"], seg["pct"], seg["ci_low_pct"], seg["ci_high_pct"], "#2f855a")
        ax.set_xlabel("Dealer premium over individual sellers (%), like-for-like")
        ax.set_title("Channel spread by segment (asking prices)")
        fig.tight_layout(); fig.savefig(out / "fig_dealer_premium.png", dpi=160); plt.close(fig)

    disp = r["resid_city"]["dispersion_age"]
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.bar(disp["age_band"], disp["sd"], color="#718096")
    ax.set_xlabel("Vehicle age band"); ax.set_ylabel("SD of model error (log price)")
    ax.set_title("Pricing uncertainty by age: where hidden condition bites")
    fig.tight_layout(); fig.savefig(out / "fig_residual_dispersion_age.png", dpi=160); plt.close(fig)

    liq = r["liq_city"]["table"]
    if len(liq):
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.scatter(liq["n"], liq["resid_sd"], alpha=0.6)
        ax.set_xscale("log"); ax.set_xlabel("Listings per model (log scale)")
        ax.set_ylabel("SD of model error (log price)")
        ax.set_title("Liquidity vs pricing predictability (city dataset)")
        fig.tight_layout(); fig.savefig(out / "fig_liquidity.png", dpi=160); plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--city-file", default="data/processed/listings_city.csv")
    ap.add_argument("--seller-file", default="data/processed/listings_seller.csv")
    ap.add_argument("--oof-city", default="outputs/step3/city/oof_predictions.csv")
    ap.add_argument("--oof-seller", default="outputs/step3/seller/oof_predictions.csv")
    ap.add_argument("--out-dir", default="outputs/step4")
    a = ap.parse_args()
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)

    r = run(pd.read_csv(a.city_file), pd.read_csv(a.seller_file),
            pd.read_csv(a.oof_city), pd.read_csv(a.oof_seller))

    r["city"]["premia"].to_csv(out / "city_premia.csv", index=False)
    r["city"]["pairs"].to_csv(out / "city_pair_gaps.csv", index=False)
    r["city"]["segments"].to_csv(out / "city_premia_by_segment.csv", index=False)
    r["delhi"]["table"].to_csv(out / "delhi_triple_difference.csv", index=False)
    r["delhi"].get("cells", pd.DataFrame()).to_csv(out / "delhi_gap_by_age_fuel.csv", index=False)
    r["seller"]["overall"].to_csv(out / "dealer_premium_overall.csv", index=False)
    r["seller"]["segments"].to_csv(out / "dealer_premium_by_segment.csv", index=False)
    r["resid_city"]["segments"].to_csv(out / "segment_residuals_city.csv", index=False)
    r["resid_seller"]["segments"].to_csv(out / "segment_residuals_seller.csv", index=False)
    r["liq_city"]["table"].to_csv(out / "liquidity_city.csv", index=False)
    r["screen"].to_csv(out / "opportunity_screen.csv", index=False)
    charts(r, out)

    cs, m = r["city"]["summary"], r["seller"]["matched"]
    rc, rs = r["resid_city"], r["resid_seller"]
    s = [
        "# Step 4: pricing inefficiencies", "",
        "All figures are GROSS gaps in ASKING prices for comparable cars "
        "(model, age, km, owners, fuel, transmission, specs held constant). "
        "None is a profit until Step 5 nets off costs and the listing-to-sale haircut.", "",
        "## H2: city gaps", "",
        f"- Reference city: **{cs['reference_city']}**. "
        f"{cs['n_pairs_significant_q05']} of {cs['n_pairs']} city pairs differ significantly "
        "(Benjamini-Hochberg q < 0.05).",
        f"- Median gap, same-state pairs: **{cs['median_gap_same_state']:.1f}%**; "
        f"inter-state pairs: **{cs['median_gap_inter_state']:.1f}%**.",
        "- Reading: if inter-state gaps are clearly larger, re-registration cost is plausibly what "
        "keeps them open (efficient-market null). Large same-state gaps would point to other frictions "
        "(information, search costs) and are the cleanest arbitrage candidates.", "",
        "### City premia (like-for-like)", "", _md(r["city"]["premia"]), "",
        "### Largest pairwise gaps", "", _md(r["city"]["pairs"].head(10)), "",
        "## H3: Delhi regulatory discount", "", f"**{r['delhi']['verdict']}**", "",
        _md(r["delhi"]["table"]), "",
        "Term guide: `ddd` = extra discount for diesel cars aged 7-10 in Delhi, beyond what Delhi, "
        "diesel and age explain separately. That is the regulation's fingerprint.", "",
        "## H4: dealer vs individual", "", _md(r["seller"]["overall"]), "",
        "### By segment (Dealer and Trustmark Dealer pooled vs Individual)", "", _md(r["seller"]["segments"]), "",
        "### Exact-match check (same model, year, fuel, transmission)", "",
        (f"- {m['n_cells']} matched cells, {m.get('n_listings', 0):,} listings. Median dealer premium "
         f"**{m['median_premium_pct']:.1f}%** (bootstrap 95% CI {m['ci_low_pct']:.1f} to {m['ci_high_pct']:.1f}).\n"
         f"- Within matched cells, dealer cars have {abs(m['median_dealer_km_vs_individual_pct']):.1f}% "
         f"{'fewer' if m['median_dealer_km_vs_individual_pct'] < 0 else 'more'} km than individual cars (median). "
         "If dealers stock clearly lower-km cars, part of the premium is selection rather than margin; "
         "the regression controls for km, the exact match does not." if m.get("n_cells") else "- No matched cells."), "",
        "## H6: are 'cheap' listings bargains or lemons?", "",
        f"- City dataset: {rc['share_segments_p05']:.1%} of model-by-city segments have mean errors "
        f"significant at 5% (expected 5% by chance; binomial p={rc['binomial_p']:.3f}).",
        f"- Seller dataset: {rs['share_segments_p05']:.1%} of model-by-seller segments (binomial p={rs['binomial_p']:.3f}).",
        "- Reading: a share near 5% means pricing errors are mostly idiosyncratic, i.e. driven by things "
        "the data cannot see (condition), so individual 'cheap' listings are not reliable buy signals.", "",
        "### Model error spread by age (higher = more hidden-condition risk)", "",
        _md(rc["dispersion_age"], "{:.3f}"), "",
        "### Most underpriced decile vs the rest", "", _md(rc["underpriced_profile"], "{:.3f}"), "",
        "Limitation: condition is unobserved, so H6 cannot be confirmed with listing data alone. "
        "An inspection pilot is the real test.", "",
        "## H7: liquidity", "", f"- City dataset: **{r['liq_city']['verdict']}**",
        f"- Seller dataset: **{r['liq_seller']['verdict']}**", "",
        "## Opportunity screen (gross, for Step 5)", "", _md(r["screen"].head(15)), "",
    ]
    (out / "summary.md").write_text("\n".join(s), encoding="utf-8")
    print(f"Done. See {out / 'summary.md'}")


if __name__ == "__main__":
    main()
