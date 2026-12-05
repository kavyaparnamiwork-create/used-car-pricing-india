"""
Step 4: where do asking prices diverge for COMPARABLE cars?

Raw averages are misleading (Bangalore may simply list more SUVs), so every
comparison here controls for model, age, km, owners, fuel, transmission and
specs, using the same hedonic specification as Step 3.

Analyses (hypothesis in brackets)
  1. City premia and all pairwise city gaps, flagged same-state vs
     inter-state [H2]. Same-state pairs need no re-registration, so if road
     tax drives city gaps, same-state gaps should be the smallest.
  2. Delhi triple difference: Delhi x diesel x near the 10-year limit [H3].
  3. Dealer vs individual premium: regression, by segment, and an exact-match
     comparison that also checks whether dealer cars have lower km [H4].
  4. Residual structure: are prediction errors systematic by segment (possible
     mispricing) or idiosyncratic (hidden condition)? [H6]
  5. Liquidity: do high-volume models have tighter pricing? [H7]
  6. Opportunity screen: every gross spread found, ranked, for Step 5 to net
     against costs.

Everything here is a GROSS spread in ASKING prices. Nothing is an opportunity
until Step 5 subtracts costs and a listing-to-transaction haircut.
"""
from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats

from src.pricing_model import design, fit_ols, prepare

CITY_STATE = {
    "Mumbai": "Maharashtra", "Pune": "Maharashtra", "Delhi": "Delhi",
    "Bangalore": "Karnataka", "Chennai": "Tamil Nadu", "Coimbatore": "Tamil Nadu",
    "Hyderabad": "Telangana", "Kochi": "Kerala", "Kolkata": "West Bengal",
    "Jaipur": "Rajasthan", "Ahmedabad": "Gujarat",
}
CONTROLS_NUM = ["age", "age2", "log_km", "owner_count", "log_power", "log_engine", "seats_imp"]
CONTROLS_CAT = ["model_grp", "fuel", "transmission"]
MIN_CELL = 30          # min listings per group in a segment regression (A16)
MIN_SEG = 10           # min listings for a segment residual mean (A17)
YOUNG, NEAR = (2, 5), (7, 10)   # H3 age windows; diesel limit in Delhi is 10 years
SEED = 42


def bh_qvalues(p) -> np.ndarray:
    """Benjamini-Hochberg false-discovery-rate q-values (many pairs are tested)."""
    p = np.asarray(p, float)
    n = len(p)
    if n == 0:
        return p
    order = np.argsort(p)
    ranked = p[order] * n / np.arange(1, n + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(q, 1)
    return out


def _pct(x):
    return (np.exp(x) - 1) * 100


def _effect_row(coef, se, df_resid=1000):
    p = 2 * stats.t.sf(abs(coef / se), df_resid) if se > 0 else np.nan
    return {"pct": _pct(coef), "ci_low_pct": _pct(coef - 1.96 * se),
            "ci_high_pct": _pct(coef + 1.96 * se), "p": p}


# --------------------------------------------------------------------------
# 1. City premia and pairwise gaps (H2)
# --------------------------------------------------------------------------
def city_analysis(d: pd.DataFrame) -> dict:
    X = design(d, CONTROLS_NUM, CONTROLS_CAT + ["city"])
    res = fit_ols(X, d["log_price"], clusters=d["model_grp"])
    cities = sorted(d["city"].unique())
    ref = next(c for c in cities if f"city={c}" not in res.params.index)
    term = lambda c: None if c == ref else f"city={c}"
    counts = d["city"].value_counts()

    premia = []
    for c in cities:
        coef, se = res.diff(term(c), None)
        row = {"city": c, "state": CITY_STATE.get(c, "?"), "n": int(counts[c]),
               "reference": ref, **_effect_row(coef, se)}
        if c == ref:
            row.update(pct=0.0, ci_low_pct=0.0, ci_high_pct=0.0, p=np.nan)
        premia.append(row)
    premia = pd.DataFrame(premia).sort_values("pct")

    pairs = []
    for a, b in combinations(cities, 2):
        coef, se = res.diff(term(a), term(b))
        buy, sell = (a, b) if coef < 0 else (b, a)       # buy in the cheaper city
        e = _effect_row(abs(coef), se)
        pairs.append({"buy_city": buy, "sell_city": sell,
                      "same_state": CITY_STATE.get(a) == CITY_STATE.get(b),
                      "gross_gap_pct": e["pct"], "ci_low_pct": e["ci_low_pct"],
                      "ci_high_pct": e["ci_high_pct"], "p": e["p"],
                      "n_buy": int(counts[buy]), "n_sell": int(counts[sell])})
    pairs = pd.DataFrame(pairs)
    pairs["q_bh"] = bh_qvalues(pairs["p"])
    pairs = pairs.sort_values("gross_gap_pct", ascending=False)

    same = pairs.loc[pairs["same_state"], "gross_gap_pct"]
    inter = pairs.loc[~pairs["same_state"], "gross_gap_pct"]
    summary = {
        "reference_city": ref,
        "median_gap_same_state": float(same.median()) if len(same) else np.nan,
        "median_gap_inter_state": float(inter.median()) if len(inter) else np.nan,
        "n_pairs_significant_q05": int((pairs["q_bh"] < 0.05).sum()),
        "n_pairs": len(pairs),
    }
    return {"premia": premia, "pairs": pairs, "summary": summary,
            "segments": city_by_segment(d, ref)}


def city_by_segment(d: pd.DataFrame, ref: str) -> pd.DataFrame:
    """City premia within brand tier, fuel and age band (cities with >= MIN_CELL rows)."""
    rows = []
    for col in ["brand_tier", "fuel", "age_band"]:
        for val, sub in d.groupby(col):
            keep = sub["city"].value_counts()
            sub = sub[sub["city"].isin(keep[keep >= MIN_CELL].index)]
            if ref not in set(sub["city"]) or sub["city"].nunique() < 2:
                continue
            res = fit_ols(design(sub, CONTROLS_NUM, CONTROLS_CAT + ["city"]),
                          sub["log_price"], clusters=sub["model_grp"])
            sub_ref = next(c for c in sub["city"].unique() if f"city={c}" not in res.params.index)
            if sub_ref != ref:      # reference changed; skip to keep comparability
                continue
            for c in sorted(sub["city"].unique()):
                if c == ref:
                    continue
                coef, se = res.diff(f"city={c}", None)
                rows.append({"segment": f"{col}={val}", "city": c, "reference": ref,
                             "n_city": int((sub["city"] == c).sum()), **_effect_row(coef, se)})
    out = pd.DataFrame(rows)
    if len(out):
        out["q_bh"] = bh_qvalues(out["p"])
    return out


# --------------------------------------------------------------------------
# 2. Delhi triple difference (H3)
# --------------------------------------------------------------------------
def delhi_ddd(d: pd.DataFrame) -> dict:
    s = d[d["fuel"].isin(["Petrol", "Diesel"])].copy()
    young = s["age"].between(*YOUNG)
    near = s["age"].between(*NEAR)
    s = s[young | near].copy()
    if "Delhi" not in set(s["city"]):
        return {"verdict": "not testable: no Delhi listings", "table": pd.DataFrame(), "cells": pd.DataFrame()}

    s["delhi"] = (s["city"] == "Delhi").astype(float)
    s["diesel"] = (s["fuel"] == "Diesel").astype(float)
    s["near"] = s["age"].between(*NEAR).astype(float)
    s["delhi_x_diesel"] = s["delhi"] * s["diesel"]
    s["delhi_x_near"] = s["delhi"] * s["near"]
    s["diesel_x_near"] = s["diesel"] * s["near"]
    s["ddd"] = s["delhi"] * s["diesel"] * s["near"]

    num = CONTROLS_NUM + ["near", "delhi_x_diesel", "delhi_x_near", "diesel_x_near", "ddd"]
    res = fit_ols(design(s, num, CONTROLS_CAT + ["city"]), s["log_price"], clusters=s["model_grp"])
    terms = ["delhi_x_diesel", "delhi_x_near", "diesel_x_near", "ddd"]
    table = pd.DataFrame([{"term": t, **_effect_row(*res.diff(t, None))} for t in terms])

    n_cell = int(s["ddd"].sum())
    ddd = table.set_index("term").loc["ddd"]
    if n_cell < 15:
        verdict = f"not testable: only {n_cell} near-limit Delhi diesel listings"
    elif ddd["pct"] < 0 and ddd["p"] < 0.05:
        verdict = (f"SUPPORTED: near-limit Delhi diesels carry an extra {ddd['pct']:.1f}% discount "
                   f"(95% CI {ddd['ci_low_pct']:.1f} to {ddd['ci_high_pct']:.1f}; p={ddd['p']:.3f}; n={n_cell})")
    else:
        verdict = (f"NOT SUPPORTED: triple-difference effect {ddd['pct']:.1f}% "
                   f"(95% CI {ddd['ci_low_pct']:.1f} to {ddd['ci_high_pct']:.1f}; p={ddd['p']:.3f}; n={n_cell})")
    return {"verdict": verdict, "table": table, "n_near_delhi_diesel": n_cell,
            "cells": delhi_gap_by_cell(d)}


def delhi_gap_by_cell(d: pd.DataFrame) -> pd.DataFrame:
    """Delhi vs all other cities, by fuel and age band (descriptive chart input)."""
    rows = []
    for (fuel, band), sub in d[d["fuel"].isin(["Petrol", "Diesel"])].groupby(["fuel", "age_band"]):
        n_delhi = int((sub["city"] == "Delhi").sum())
        if n_delhi < 15 or len(sub) - n_delhi < 30:
            continue
        sub = sub.assign(delhi=(sub["city"] == "Delhi").astype(float))
        num = [c for c in CONTROLS_NUM if c != "age2"] + ["delhi"]
        res = fit_ols(design(sub, num, ["model_grp", "transmission"]), sub["log_price"],
                      clusters=sub["model_grp"])
        rows.append({"fuel": fuel, "age_band": band, "n_delhi": n_delhi,
                     **_effect_row(*res.diff("delhi", None))})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 3. Dealer vs individual (H4)
# --------------------------------------------------------------------------
def seller_analysis(d: pd.DataFrame) -> dict:
    res = fit_ols(design(d, CONTROLS_NUM, CONTROLS_CAT + ["seller_type"]),
                  d["log_price"], clusters=d["model_grp"])
    overall = []
    for st in sorted(d["seller_type"].unique()):
        t = f"seller_type={st}"
        if t in res.params.index:
            overall.append({"seller_type": st, "vs": "Individual",
                            "n": int((d["seller_type"] == st).sum()), **_effect_row(*res.diff(t, None))})
    overall = pd.DataFrame(overall)

    d = d.assign(any_dealer=d["seller_type"].isin(["Dealer", "Trustmark Dealer"]).astype(float))
    seg = []
    for col in ["brand_tier", "age_band", "fuel"]:
        for val, sub in d.groupby(col):
            if min(sub["any_dealer"].sum(), (1 - sub["any_dealer"]).sum()) < MIN_CELL:
                continue
            r = fit_ols(design(sub, CONTROLS_NUM + ["any_dealer"], CONTROLS_CAT),
                        sub["log_price"], clusters=sub["model_grp"])
            seg.append({"segment": f"{col}={val}", "n_dealer": int(sub["any_dealer"].sum()),
                        "n_individual": int((1 - sub["any_dealer"]).sum()),
                        **_effect_row(*r.diff("any_dealer", None))})
    seg = pd.DataFrame(seg)
    if len(seg):
        seg["q_bh"] = bh_qvalues(seg["p"])
    return {"overall": overall, "segments": seg, "matched": matched_dealer(d)}


def matched_dealer(d: pd.DataFrame, n_boot: int = 1000) -> dict:
    """Exact match on model, year, fuel, transmission. Also compares km, because
    dealers may stock better cars (selection), which would inflate the premium."""
    keys = ["model_grp", "year", "fuel", "transmission"]
    g = d.groupby(keys + ["any_dealer"]).agg(lp=("log_price", "median"),
                                              km=("km_driven", "median"), n=("log_price", "size"))
    g = g.unstack("any_dealer").dropna()
    if g.empty:
        return {"n_cells": 0}
    diff = (g[("lp", 1.0)] - g[("lp", 0.0)]).to_numpy()
    km_ratio = (g[("km", 1.0)] / g[("km", 0.0)]).to_numpy()
    rng = np.random.default_rng(SEED)
    boots = [np.median(rng.choice(diff, len(diff))) for _ in range(n_boot)]
    return {"n_cells": len(diff),
            "n_listings": int(g[("n", 0.0)].sum() + g[("n", 1.0)].sum()),
            "median_premium_pct": _pct(np.median(diff)),
            "ci_low_pct": _pct(np.percentile(boots, 2.5)),
            "ci_high_pct": _pct(np.percentile(boots, 97.5)),
            "median_dealer_km_vs_individual_pct": (np.median(km_ratio) - 1) * 100}


# --------------------------------------------------------------------------
# 4. Residual structure (H6) and 5. liquidity (H7)
# --------------------------------------------------------------------------
def residual_analysis(oof: pd.DataFrame, market: str) -> dict:
    o = oof.copy()
    o["age_band"] = pd.cut(o["age"], [-1, 2, 5, 8, 11, 100], labels=["0-2", "3-5", "6-8", "9-11", "12+"]).astype(str)

    # (a) Systematic vs idiosyncratic: segment = model x market. OLS residuals
    # are used because the additive model leaves model-by-market interactions
    # in the residual, which is exactly the "cheap here" signal we look for.
    seg = (o.groupby(["model_grp", market])["resid_ols"]
             .agg(n="size", mean="mean", sd="std").reset_index())
    seg = seg[seg["n"] >= MIN_SEG].copy()
    seg["t"] = seg["mean"] / (seg["sd"] / np.sqrt(seg["n"]))
    seg["p"] = 2 * stats.t.sf(seg["t"].abs(), seg["n"] - 1)
    seg["q_bh"] = bh_qvalues(seg["p"])
    seg["mean_pct"] = _pct(seg["mean"])
    share_sig = float((seg["p"] < 0.05).mean()) if len(seg) else np.nan
    binom_p = (stats.binomtest(int((seg["p"] < 0.05).sum()), len(seg), 0.05, alternative="greater").pvalue
               if len(seg) else np.nan)

    # (b) Does uncertainty grow with age? Rising residual spread for older cars
    # means hidden condition matters more there, so "cheap" old cars are riskier.
    o["age_band"] = pd.Categorical(o["age_band"], ["0-2", "3-5", "6-8", "9-11", "12+"], ordered=True)
    disp_age = o.groupby("age_band", observed=True)["resid_gbm"].agg(n="size", sd="std").reset_index()
    disp_age["age_band"] = disp_age["age_band"].astype(str)
    o["km_q"] = pd.qcut(o["km_driven"], 5, labels=["Q1 low", "Q2", "Q3", "Q4", "Q5 high"]).astype(str)
    disp_km = o.groupby("km_q")["resid_gbm"].agg(n="size", sd="std").reset_index()

    # (c) Profile of the most "underpriced" decile vs the rest (descriptive)
    o["under"] = o["resid_gbm"] <= o["resid_gbm"].quantile(0.10)
    prof = []
    for col in ["age", "km_driven", "owner_count", "price_lakh"]:
        a, b = o.loc[o["under"], col].dropna(), o.loc[~o["under"], col].dropna()
        prof.append({"feature": col, "underpriced_decile_median": a.median(),
                     "rest_median": b.median(),
                     "mannwhitney_p": stats.mannwhitneyu(a, b).pvalue if len(a) and len(b) else np.nan})
    return {"segments": seg.sort_values("mean"), "share_segments_p05": share_sig,
            "binomial_p": binom_p, "dispersion_age": disp_age, "dispersion_km": disp_km,
            "underpriced_profile": pd.DataFrame(prof)}


def liquidity_analysis(oof: pd.DataFrame) -> dict:
    g = (oof.groupby("model_grp")
            .agg(n=("resid_gbm", "size"), resid_sd=("resid_gbm", "std"),
                 median_price_lakh=("price_lakh", "median")).reset_index())
    g = g[(g["n"] >= MIN_SEG) & ~g["model_grp"].str.startswith("Other ")]
    if len(g) < 5:
        return {"table": g, "verdict": "not testable: too few models"}
    rho, p = stats.spearmanr(np.log(g["n"]), g["resid_sd"])
    verdict = (f"SUPPORTED: more-listed models have tighter pricing (Spearman rho={rho:.2f}, p={p:.3f})"
               if rho < 0 and p < 0.05 else
               f"NOT SUPPORTED: Spearman rho={rho:.2f}, p={p:.3f}")
    return {"table": g.sort_values("n", ascending=False), "rho": rho, "p": p, "verdict": verdict}


# --------------------------------------------------------------------------
# 6. Opportunity screen (input to Step 5)
# --------------------------------------------------------------------------
def opportunity_screen(city: dict | None, seller: dict | None, resid_city: dict | None) -> pd.DataFrame:
    rows = []
    if city is not None:
        for r in city["pairs"].itertuples():
            if r.q_bh < 0.05:
                rows.append({"type": "Geographic" + (" (same state)" if r.same_state else " (inter-state)"),
                             "description": f"Buy in {r.buy_city}, sell in {r.sell_city}",
                             "buy_city": r.buy_city, "sell_city": r.sell_city,
                             "gross_spread_pct": r.gross_gap_pct, "ci_low_pct": r.ci_low_pct,
                             "ci_high_pct": r.ci_high_pct, "n": r.n_buy + r.n_sell, "q_bh": r.q_bh})
    if seller is not None:
        for r in seller["segments"].itertuples():
            if r.q_bh < 0.05 and r.pct > 0:
                rows.append({"type": "Channel", "description": f"Buy from individuals, retail as dealer: {r.segment}",
                             "gross_spread_pct": r.pct, "ci_low_pct": r.ci_low_pct,
                             "ci_high_pct": r.ci_high_pct, "n": r.n_dealer + r.n_individual, "q_bh": r.q_bh})
    if resid_city is not None:
        seg = resid_city["segments"]
        for r in seg[(seg["q_bh"] < 0.05) & (seg["mean"] < 0)].itertuples():
            rows.append({"type": "Segment mispricing",
                         "description": f"{r.model_grp} in {getattr(r, 'city', '')} listed below model value",
                         "gross_spread_pct": -r.mean_pct, "ci_low_pct": np.nan, "ci_high_pct": np.nan,
                         "n": r.n, "q_bh": r.q_bh})
    out = pd.DataFrame(rows, columns=["type", "description", "buy_city", "sell_city",
                                      "gross_spread_pct", "ci_low_pct", "ci_high_pct", "n", "q_bh"])
    return out.sort_values("gross_spread_pct", ascending=False).reset_index(drop=True)


def run(city_df: pd.DataFrame, seller_df: pd.DataFrame,
        oof_city: pd.DataFrame, oof_seller: pd.DataFrame) -> dict:
    dc, ds = prepare(city_df), prepare(seller_df)
    out = {"city": city_analysis(dc), "delhi": delhi_ddd(dc), "seller": seller_analysis(ds),
           "resid_city": residual_analysis(oof_city, "city"),
           "resid_seller": residual_analysis(oof_seller, "seller_type"),
           "liq_city": liquidity_analysis(oof_city), "liq_seller": liquidity_analysis(oof_seller)}
    out["screen"] = opportunity_screen(out["city"], out["seller"], out["resid_city"])
    return out
