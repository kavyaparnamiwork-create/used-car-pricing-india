"""
Step 5: unit economics.

Usage:
    python run_unit_economics.py

The cost side uses only researched assumptions (config/), so it runs without
the Kaggle data. If Step 4 outputs exist, observed spreads are netted against
these costs as well.

Writes outputs/step5/: tables (CSV), fig_*.png and summary.md.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src import unit_economics as ue  # noqa: E402

REP = {"buy_asking_lakh": 5.0, "age": 5, "tier": "mass"}   # representative car (A23)
SPREAD_GRID = [5, 10, 15, 20, 25]


def _md(df, fmt="{:,.0f}"):
    if df is None or len(df) == 0:
        return "_No rows._"
    d = df.copy()
    for c in d.select_dtypes("number").columns:
        d[c] = d[c].map(lambda v: "" if pd.isna(v) else fmt.format(v))
    head = "| " + " | ".join(map(str, d.columns)) + " |"
    rows = ["| " + " | ".join(map(str, r)) + " |" for r in d.itertuples(index=False)]
    return "\n".join([head, "|" + "---|" * len(d.columns), *rows])


def waterfall_chart(w: dict, title: str, path: Path, net_key: str):
    items = [(k, v) for k, v in w.items() if isinstance(v, (int, float)) and "%" not in k
             and k not in {net_key, "road_km"} and not isinstance(v, bool)]
    # Collapse sale and purchase into one gross-margin bar so costs are visible
    if "Sale price" in w and "Purchase price" in w:
        items = [("Gross margin (sale - purchase)", w["Sale price"] + w["Purchase price"])] + \
                [(k, v) for k, v in items if k not in {"Sale price", "Purchase price"}]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    run = 0
    for i, (k, v) in enumerate(items):
        ax.bar(i, v, bottom=run if v >= 0 else run + v, color="#2f855a" if v >= 0 else "#c53030")
        run += v
    ax.bar(len(items), w[net_key], color="#2b6cb0")
    ax.set_xticks(range(len(items) + 1), [k for k, _ in items] + [net_key], rotation=35, ha="right", fontsize=8)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_ylabel("INR")
    ax.set_title(title)
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--step4-dir", default="outputs/step4")
    ap.add_argument("--out-dir", default="outputs/step5")
    args = ap.parse_args()
    out = Path(args.out_dir); out.mkdir(parents=True, exist_ok=True)
    s4 = Path(args.step4_dir)

    a, tax = ue.load_assumptions(), ue.load_state_tax()
    p = ue.params(a)

    # Observed dealer premium from Step 4, if available
    dealer_prem = None
    if (s4 / "dealer_premium_overall.csv").exists():
        d = pd.read_csv(s4 / "dealer_premium_overall.csv")
        if "Dealer" in set(d["seller_type"]):
            dealer_prem = float(d.set_index("seller_type").loc["Dealer", "pct"])

    # 1. Calibration
    cal = ue.calibration_cardekho(a)

    # 2. Retail deal: break-even and waterfall
    be_base = ue.break_even(ue.retail_deal, p=p, **REP)
    worst = {k: (a.loc[k, "high"] if a.loc[k, "bad_direction"] == "high" else a.loc[k, "low"]) for k in a.index}
    best = {k: (a.loc[k, "low"] if a.loc[k, "bad_direction"] == "high" else a.loc[k, "high"]) for k in a.index}
    be_best = ue.break_even(ue.retail_deal, p=best, **REP)
    be_worst = ue.break_even(ue.retail_deal, p=worst, **REP)
    spread_used = dealer_prem if dealer_prem is not None else 15.0
    w_retail = ue.retail_deal(spread_pct=spread_used, p=p, **REP)
    pd.Series(w_retail).to_csv(out / "retail_waterfall.csv", header=["inr"])
    waterfall_chart(w_retail, f"Retail deal, Rs 5 lakh car, age 5, at {spread_used:.1f}% gross asking spread",
                    out / "fig_retail_waterfall.png", "Net margin")

    grid = pd.DataFrame([{"gross_spread_pct": s,
                          "net_margin_inr": ue.retail_deal(spread_pct=s, p=p, **REP)["Net margin"],
                          "net_margin_pct": ue.retail_deal(spread_pct=s, p=p, **REP)["Net margin % of purchase"]}
                         for s in SPREAD_GRID])
    grid.to_csv(out / "retail_spread_grid.csv", index=False)

    # Retail costs are fixed per car, so the break-even spread depends on price and
    # tier, not age (refurbishment is assumed age-independent; see A24).
    be_table = pd.DataFrame([
        {"price_lakh": price, "tier": tier,
         "break_even_base_pct": ue.break_even(ue.retail_deal, buy_asking_lakh=price, age=5, tier=tier, p=p),
         "break_even_unfavourable_pct": ue.break_even(ue.retail_deal, buy_asking_lakh=price, age=5, tier=tier, p=worst)}
        for price, tier in [(3, "mass"), (5, "mass"), (8, "mass"), (8, "premium_mass"), (15, "luxury"), (25, "luxury")]])
    be_table.to_csv(out / "retail_break_even_by_price.csv", index=False)

    fig, ax = plt.subplots(figsize=(7, 4))
    prices = np.linspace(2, 30, 40)
    for tier, color in [("mass", "#2b6cb0"), ("premium_mass", "#2f855a"), ("luxury", "#c05621")]:
        ax.plot(prices, [ue.break_even(ue.retail_deal, buy_asking_lakh=x, age=5, tier=tier, p=p) for x in prices],
                label=tier, color=color)
    if dealer_prem is not None:
        ax.axhline(dealer_prem, ls="--", color="black", label=f"Observed dealer premium ({dealer_prem:.1f}%)")
    ax.set_xlabel("Car's asking price (Rs lakh)"); ax.set_ylabel("Break-even gross spread (%)")
    ax.set_title("Retail model: spread needed to break even (age 5, base costs)")
    ax.legend(); fig.tight_layout(); fig.savefig(out / "fig_retail_break_even_by_price.png", dpi=160); plt.close(fig)

    # 3. Tornado and Monte Carlo at the spread used
    deal = {**REP, "spread_pct": spread_used}
    tor = ue.tornado(a, deal)
    tor.to_csv(out / "retail_tornado.csv", index=False)
    t = tor.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for i, r in enumerate(t.itertuples()):
        ax.barh(i, r.net_at_high - r.base, left=r.base, color="#c05621")
        ax.barh(i, r.net_at_low - r.base, left=r.base, color="#2b6cb0")
    ax.set_yticks(range(len(t)), t["parameter"]); ax.axvline(t["base"].iloc[0], color="black", lw=0.8)
    ax.set_xlabel("Net margin per car (INR): blue = low value, orange = high value")
    ax.set_title(f"What moves retail profit most (at {spread_used:.1f}% spread)")
    fig.tight_layout(); fig.savefig(out / "fig_retail_tornado.png", dpi=160); plt.close(fig)

    mc = ue.monte_carlo(a, deal, n=5000)
    mc.describe(percentiles=[.05, .25, .5, .75, .95]).to_csv(out / "retail_monte_carlo.csv")
    p_profit = float((mc > 0).mean())
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.hist(mc, bins=60, color="#718096"); ax.axvline(0, color="#c53030")
    ax.set_xlabel("Net margin per car (INR)")
    ax.set_title(f"Uncertainty in retail margin: P(profit) = {p_profit:.0%} at {spread_used:.1f}% spread")
    fig.tight_layout(); fig.savefig(out / "fig_retail_monte_carlo.png", dpi=160); plt.close(fig)

    # 4. Relocation: break-even matrix and examples
    cities = list(ue.CITY_COORDS)
    mat = pd.DataFrame(index=cities, columns=cities, dtype=float)
    for o in cities:
        for d in cities:
            if o != d:
                mat.loc[o, d] = ue.break_even(ue.relocation_increment, price_lakh=5, age=5, tier="mass",
                                              origin_city=o, dest_city=d, p=p, tax=tax)
    mat.to_csv(out / "relocation_break_even_matrix.csv")
    fig, ax = plt.subplots(figsize=(8, 6.5))
    im = ax.imshow(mat.to_numpy(float), cmap="RdYlGn_r", vmin=0, vmax=30)
    ax.set_xticks(range(len(cities)), cities, rotation=45, ha="right"); ax.set_yticks(range(len(cities)), cities)
    for i in range(len(cities)):
        for j in range(len(cities)):
            v = mat.iloc[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7)
    ax.set_xlabel("Sell in"); ax.set_ylabel("Buy in")
    ax.set_title("Minimum price gap (%) to make moving a Rs 5 lakh, 5-year-old car worthwhile")
    fig.colorbar(im, ax=ax, shrink=0.8); fig.tight_layout()
    fig.savefig(out / "fig_relocation_break_even_matrix.png", dpi=160); plt.close(fig)

    examples = []
    for o, d, age, label in [("Mumbai", "Pune", 5, "Same state, short haul"),
                             ("Chennai", "Coimbatore", 5, "Same state, medium haul"),
                             ("Delhi", "Jaipur", 8, "Delhi near-limit car to Rajasthan"),
                             ("Delhi", "Bangalore", 5, "Low-tax to high-tax state, long haul")]:
        w = ue.relocation_increment(5, 0, age, "mass", o, d, p, tax)
        be = ue.break_even(ue.relocation_increment, price_lakh=5, age=age, tier="mass",
                           origin_city=o, dest_city=d, p=p, tax=tax)
        examples.append({"route": f"{o} -> {d}", "case": label, "age": age, "road_km": w["road_km"],
                         "transport_inr": -w["Transport"],
                         "net_road_tax_inr": -w["Net road tax (re-registration less refund)"],
                         "extra_holding_inr": -w["Extra holding (transit, paperwork)"],
                         "break_even_gap_pct": be})
    examples = pd.DataFrame(examples)
    examples.to_csv(out / "relocation_examples.csv", index=False)

    # 5. Observed opportunities from Step 4
    screen_eval = pd.DataFrame()
    if (s4 / "opportunity_screen.csv").exists():
        screen = pd.read_csv(s4 / "opportunity_screen.csv")
        screen_eval = ue.evaluate_screen(screen, a, tax, retail_premium_pct=dealer_prem)
        screen_eval.to_csv(out / "opportunities_net.csv", index=False)

    # Summary
    s = [
        "# Step 5: unit economics", "",
        "Costs come from public sources and labelled assumptions (`config/`). "
        "Spreads are gross gaps in ASKING prices from Step 4, converted to transaction prices with "
        "buy/sell haircuts. Representative car: Rs 5 lakh asking price, 5 years old, mass market.", "",
        "## Calibration against a public data point", "",
        f"An ex-CarDekho retail executive reported buying at Rs 5 lakh, selling at Rs 5.5 lakh after "
        f"about 3 months, and losing Rs 30,000-35,000 per car (Entrackr). Our cost model, given the same "
        f"inputs, gives **Rs {cal['model_net_inr']:,.0f}** including GST on margin and "
        f"**Rs {cal['model_net_excl_gst_inr']:,.0f}** excluding it, bracketing the reported range.", "",
        "## Retail deal (core business)", "",
        f"- Break-even gross asking spread: **{be_base:.1f}%** with base costs; "
        f"Bounds: {be_best:.1f}% if every assumption is favourable at once, {be_worst:.1f}% if every one is "
        "unfavourable at once (extreme cases; the Monte Carlo gives realistic odds).",
        (f"- Observed dealer premium from Step 4: **{dealer_prem:.1f}%**." if dealer_prem is not None else
         "- Observed dealer premium: not yet available (run Steps 2-4 on the Kaggle data). "
         "The waterfall below uses an illustrative 15% spread."),
        f"- Probability of profit per car at {spread_used:.1f}% spread, all cost inputs uncertain: **{p_profit:.0%}** "
        f"(Monte Carlo, 5,000 draws, independent triangular distributions).", "",
        "### Waterfall", "", _md(pd.Series(w_retail).rename("inr").reset_index().rename(columns={"index": "line"})), "",
        "### Net margin by gross spread", "", _md(grid, "{:,.1f}"), "",
        "### Break-even spread (%) by price point", "", _md(be_table, "{:.1f}"), "",
        "### Biggest profit levers (tornado)", "",
        _md(tor[["parameter", "net_at_low", "net_at_high", "swing"]].head(8)), "",
        "## Relocation (geographic arbitrage)", "",
        "Minimum like-for-like price gap needed before moving a car between cities is worth it:", "",
        _md(examples, "{:,.1f}"), "",
        "Full 11x11 matrix: `relocation_break_even_matrix.csv` and `fig_relocation_break_even_matrix.png`.", "",
        "## Observed opportunities, net of costs", "",
        _md(screen_eval[["type", "description", "gross_spread_pct", "ci_low_pct", "break_even_spread_pct",
                         "net_inr_base", "net_inr_at_ci_low", "verdict"]], "{:,.1f}")
        if len(screen_eval) else "_Run Steps 2-4 on the Kaggle data to populate this section._", "",
        "## Caveats", "",
        "- Haircuts convert asking to transaction prices but are themselves assumptions; they sit near the "
        "top of the tornado, which is why transaction data is the first validation priority.",
        "- Ancillary revenue (finance and insurance commissions) is unsourced and material; confirm it "
        "with lenders before relying on it.",
        "- Road tax uses indicative state rates for a Rs 5-10 lakh petrol car and an approximate age "
        "schedule; actual dues depend on state tables, fuel and engine size.",
        "- Costs per car (overheads, refurbishment) fall with scale and specialisation; the base case "
        "reflects a sub-scale operator.",
        "- Refurbishment is assumed independent of age. In practice it rises with age and km, and Step 4 "
        "shows pricing uncertainty also rises with age, so older cars need a wider spread than shown.",
    ]
    (out / "summary.md").write_text("\n".join(s), encoding="utf-8")
    print(f"Done. See {out / 'summary.md'}")


if __name__ == "__main__":
    main()
