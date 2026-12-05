"""
Step 3: what drives used-car asking prices?

Two complementary models, both on log(price):

1. Hedonic OLS regression (interpretable).
   Coefficients read as % effects, e.g. "one extra year of age is associated
   with X% lower asking price, holding model, km, fuel etc. constant".
   Standard errors are clustered by model, because listings of the same model
   share unobserved factors and are not independent.

2. Gradient-boosted trees (sklearn HistGradientBoostingRegressor).
   Captures non-linearities and interactions without specifying them. Used to
   check how much accuracy the linear model leaves on the table, and as a
   second, independent ranking of price drivers.

Validation
  * 5-fold random CV: how well do we price a listing of a model we have seen?
  * 5-fold GroupKFold by model: how well do we price a model never seen before?
    (harder; this is the honest test for a pricing engine facing new models)
  * Baselines: global median, and model-level median price.

Driver importance is measured two ways, both out-of-sample:
  * OLS drop-group: loss in CV R^2 when a feature group is removed.
  * GBM grouped permutation: loss in held-out R^2 when a group is shuffled.

Out-of-fold predictions are saved for Step 4 (residual analysis, H6).

Only numpy / pandas / scipy / scikit-learn are required.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold, KFold

SEED = 42
N_FOLDS = 5
RARE_MIN = 5           # models/brands with fewer listings are pooled (A11)
H1_EVAL_AGE = 5        # age at which tier depreciation rates are compared
H1_MIN_GAP_PP = 3.0    # decision rule from 00_hypotheses.md
REFS = {"brand_tier": "mass", "seller_type": "Individual", "fuel": "Petrol",
        "transmission": "Manual"}


# --------------------------------------------------------------------------
# Data preparation
# --------------------------------------------------------------------------
def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Model-ready features. Imputation choices are logged as assumptions."""
    d = df.copy().reset_index(drop=True)

    mc = d["model"].map(d["model"].value_counts())
    threshold = RARE_MIN
    d["model_grp"] = np.where(mc < threshold, "Other " + d["brand"].astype(str), d["model"])
    # The GBM accepts at most 255 categories per feature; pool more if needed
    while d["model_grp"].nunique() > 250:
        threshold += 5
        d["model_grp"] = np.where(mc < threshold, "Other " + d["brand"].astype(str), d["model"])
    bc = d["brand"].map(d["brand"].value_counts())
    d["brand_grp"] = np.where(bc < RARE_MIN, "Other", d["brand"])
    d["brand_tier"] = d["brand_tier"].fillna("unmapped")

    d["fuel"] = d["fuel"].replace({"CNG": "CNG/LPG", "LPG": "CNG/LPG"})
    d["age2"] = d["age"] ** 2
    d["owner_count"] = d["owner_count"].fillna(1)

    # Specs: impute within model first (specs are near-constant within a
    # model), then global median. GBM uses the raw columns with NaN instead.
    for c in ["power_bhp", "engine_cc", "seats"]:
        med = d.groupby("model_grp")[c].transform("median")
        d[c + "_imp"] = d[c].fillna(med).fillna(d[c].median())
    d["log_power"] = np.log(d["power_bhp_imp"])
    d["log_engine"] = np.log(d["engine_cc_imp"])
    return d


# --------------------------------------------------------------------------
# OLS with cluster-robust standard errors (no statsmodels dependency)
# --------------------------------------------------------------------------
@dataclass
class OLSResult:
    params: pd.Series
    se: pd.Series
    r2: float
    n: int
    vcov: pd.DataFrame | None = None

    def diff(self, a: str | None, b: str | None) -> tuple[float, float]:
        """Coefficient difference a - b and its SE (None = reference level, 0)."""
        va = self.params.get(a, 0.0) if a else 0.0
        vb = self.params.get(b, 0.0) if b else 0.0
        V = self.vcov
        var = 0.0
        if a: var += V.loc[a, a]
        if b: var += V.loc[b, b]
        if a and b: var -= 2 * V.loc[a, b]
        return va - vb, float(np.sqrt(max(var, 0.0)))

    def table(self, keep=None) -> pd.DataFrame:
        t = self.params / self.se
        df_resid = max(self.n - len(self.params), 1)
        p = 2 * stats.t.sf(np.abs(t), df_resid)
        out = pd.DataFrame({"coef": self.params, "se": self.se, "t": t, "p": p})
        out["pct_effect"] = (np.exp(out["coef"]) - 1) * 100
        out["ci_low_pct"] = (np.exp(out["coef"] - 1.96 * out["se"]) - 1) * 100
        out["ci_high_pct"] = (np.exp(out["coef"] + 1.96 * out["se"]) - 1) * 100
        if keep is not None:
            out = out.loc[[i for i in out.index if keep(i)]]
        return out


def design(d: pd.DataFrame, numeric=(), cats=(), inter=()) -> pd.DataFrame:
    """Build a design matrix. Reference level = REFS entry, else most common."""
    parts = [pd.Series(1.0, index=d.index, name="const")]
    # Constant columns carry no information and only destabilise the fit
    parts += [d[c].astype(float).rename(c) for c in numeric if d[c].astype(float).std() > 0]

    def dummies(col):
        s = d[col].astype(str)
        ref = REFS.get(col) if REFS.get(col) in set(s) else s.value_counts().idxmax()
        dm = pd.get_dummies(s, prefix=col, prefix_sep="=", dtype=float)
        return dm.drop(columns=f"{col}={ref}")

    for c in cats:
        parts.append(dummies(c))
    for num, cat in inter:
        dm = dummies(cat).mul(d[num].astype(float), axis=0)
        dm.columns = [f"{num}:{c}" for c in dm.columns]
        parts.append(dm)
    return pd.concat(parts, axis=1)


def fit_ols(X: pd.DataFrame, y: np.ndarray, clusters=None) -> OLSResult:
    Xv, yv = X.to_numpy(float), np.asarray(y, float)
    n, k = Xv.shape
    xtx_inv = np.linalg.pinv(Xv.T @ Xv)
    beta = xtx_inv @ Xv.T @ yv
    u = yv - Xv @ beta
    g = pd.factorize(np.asarray(clusters))[0] if clusters is not None else None
    G = g.max() + 1 if g is not None else 0
    if clusters is None or G < 10:  # HC1; cluster SEs are unreliable with < 10 clusters (A18)
        meat = (Xv * (u ** 2)[:, None]).T @ Xv
        scale = n / max(n - k, 1)
    else:                           # cluster-robust (CR1)
        scores = np.zeros((G, k))
        np.add.at(scores, g, Xv * u[:, None])
        meat = scores.T @ scores
        scale = G / max(G - 1, 1) * (n - 1) / max(n - k, 1)
    vcov = xtx_inv @ meat @ xtx_inv * scale
    r2 = 1 - (u @ u) / ((yv - yv.mean()) @ (yv - yv.mean()))
    return OLSResult(pd.Series(beta, X.columns),
                     pd.Series(np.sqrt(np.clip(np.diag(vcov), 0, None)), X.columns), r2, n,
                     pd.DataFrame(vcov, index=X.columns, columns=X.columns))


# --------------------------------------------------------------------------
# Feature groups and specifications
# --------------------------------------------------------------------------
def ols_groups(market: str, model_col: str = "model_grp") -> dict:
    """Ordered feature groups; order defines the cumulative 'ladder'."""
    return {
        "Age": (["age", "age2"], []),
        "Usage (km, owners)": (["log_km", "owner_count"], []),
        "Brand & model": ([], [model_col]),
        "Fuel & transmission": ([], ["fuel", "transmission"]),
        "Specs (power, engine, seats)": (["log_power", "log_engine", "seats_imp"], []),
        f"Market ({market})": ([], [market]),
    }


def gbm_groups(market: str) -> dict:
    return {
        "Age": ["age"],
        "Usage (km, owners)": ["log_km", "owner_count"],
        "Brand & model": ["brand_grp", "model_grp"],
        "Fuel & transmission": ["fuel", "transmission"],
        "Specs (power, engine, seats)": ["power_bhp", "engine_cc", "seats"],
        f"Market ({market})": [market],
    }


def _merge(groups: dict, names) -> tuple[list, list]:
    num, cat = [], []
    for g in names:
        num += groups[g][0]
        cat += groups[g][1]
    return num, cat


# --------------------------------------------------------------------------
# Metrics and cross-validation
# --------------------------------------------------------------------------
def metrics(y_log, pred_log) -> dict:
    y_log, pred_log = np.asarray(y_log), np.asarray(pred_log)
    r2 = 1 - np.sum((y_log - pred_log) ** 2) / np.sum((y_log - y_log.mean()) ** 2)
    p, q = np.exp(y_log), np.exp(pred_log)
    ape = np.abs(p - q) / p
    return {"r2_log": r2, "mae_lakh": np.mean(np.abs(p - q)),
            "mape_pct": 100 * ape.mean(), "mdape_pct": 100 * np.median(ape)}


def folds(d: pd.DataFrame, scheme: str):
    if scheme == "random":
        return list(KFold(N_FOLDS, shuffle=True, random_state=SEED).split(d))
    return list(GroupKFold(N_FOLDS).split(d, groups=d["model_grp"]))


def cv_ols(d, X, fold_list) -> np.ndarray:
    y = d["log_price"].to_numpy()
    Xv = X.to_numpy(float)
    oof = np.empty(len(d))
    for tr, te in fold_list:
        beta, *_ = np.linalg.lstsq(Xv[tr], y[tr], rcond=None)
        oof[te] = Xv[te] @ beta
    return oof


def cv_baselines(d, fold_list) -> dict:
    y = d["log_price"]
    glob, mod = np.empty(len(d)), np.empty(len(d))
    for tr, te in fold_list:
        t = d.iloc[tr]
        g = t["log_price"].median()
        glob[te] = g
        by_model = t.groupby("model_grp")["log_price"].median()
        by_brand = t.groupby("brand_grp")["log_price"].median()
        te_d = d.iloc[te]
        mod[te] = te_d["model_grp"].map(by_model).fillna(te_d["brand_grp"].map(by_brand)).fillna(g)
    return {"Baseline: global median": glob, "Baseline: model median": mod}


def gbm_matrix(d, cols, cat_cols):
    X = d[cols].copy()
    for c in cat_cols:
        X[c] = pd.factorize(X[c].astype(str))[0].astype(float)
    return X


def make_gbm(cols, cat_cols):
    return HistGradientBoostingRegressor(
        max_iter=500, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=20,
        l2_regularization=1.0, categorical_features=[c in cat_cols for c in cols],
        random_state=SEED)


def cv_gbm(d, cols, cat_cols, fold_list, perm_groups=None, n_repeats=3):
    """Out-of-fold GBM predictions; optional grouped permutation importance."""
    X = gbm_matrix(d, cols, cat_cols)
    y = d["log_price"].to_numpy()
    oof = np.empty(len(d))
    drops = {g: [] for g in (perm_groups or {})}
    rng = np.random.default_rng(SEED)
    for tr, te in fold_list:
        m = make_gbm(cols, cat_cols).fit(X.iloc[tr], y[tr])
        oof[te] = m.predict(X.iloc[te])
        if perm_groups:
            base = metrics(y[te], oof[te])["r2_log"]
            for g, gcols in perm_groups.items():
                for _ in range(n_repeats):
                    Xp = X.iloc[te].copy()
                    idx = rng.permutation(len(Xp))     # same shuffle for whole group
                    Xp[gcols] = Xp[gcols].to_numpy()[idx]
                    drops[g].append(base - metrics(y[te], m.predict(Xp))["r2_log"])
    imp = {g: float(np.mean(v)) for g, v in drops.items()}
    return oof, imp


# --------------------------------------------------------------------------
# Full analysis for one dataset
# --------------------------------------------------------------------------
def run(df: pd.DataFrame, market: str) -> dict:
    d = prepare(df)
    y = d["log_price"].to_numpy()
    groups = ols_groups(market)
    names = list(groups)
    out = {"n": len(d), "market": market}

    f_rand, f_group = folds(d, "random"), folds(d, "group")

    # 1. Specification ladder (cumulative CV R^2)
    ladder = []
    for i in range(1, len(names) + 1):
        num, cat = _merge(groups, names[:i])
        oof = cv_ols(d, design(d, num, cat), f_rand)
        ladder.append({"step": i, "adds": names[i - 1], **metrics(y, oof)})
    out["ladder"] = pd.DataFrame(ladder)

    # 2. Model comparison: random CV and unseen-model CV
    num_all, cat_all = _merge(groups, names)
    X_full = design(d, num_all, cat_all)
    g_brand = ols_groups(market, model_col="brand_grp")       # unseen models: brand FE
    X_brand = design(d, *_merge(g_brand, list(g_brand)))

    gcols = sum(gbm_groups(market).values(), [])
    gcats = ["brand_grp", "model_grp", "fuel", "transmission", market]
    gcols_nomodel = [c for c in gcols if c != "model_grp"]
    gcats_nomodel = [c for c in gcats if c != "model_grp"]

    oof_ols = cv_ols(d, X_full, f_rand)
    oof_gbm, gbm_imp = cv_gbm(d, gcols, gcats, f_rand, perm_groups=gbm_groups(market))
    rows = []
    for name, p in cv_baselines(d, f_rand).items():
        rows.append({"model": name, "cv": "random 5-fold", **metrics(y, p)})
    rows.append({"model": "OLS hedonic (model FE)", "cv": "random 5-fold", **metrics(y, oof_ols)})
    rows.append({"model": "Gradient boosting", "cv": "random 5-fold", **metrics(y, oof_gbm)})
    for name, p in cv_baselines(d, f_group).items():
        rows.append({"model": name, "cv": "unseen models", **metrics(y, p)})
    rows.append({"model": "OLS hedonic (brand FE)", "cv": "unseen models",
                 **metrics(y, cv_ols(d, X_brand, f_group))})
    oof_gbm_g, _ = cv_gbm(d, gcols_nomodel, gcats_nomodel, f_group)
    rows.append({"model": "Gradient boosting", "cv": "unseen models", **metrics(y, oof_gbm_g)})
    out["metrics"] = pd.DataFrame(rows)

    # 3. Driver importance
    full_r2 = metrics(y, oof_ols)["r2_log"]
    imp = []
    for g in names:
        num, cat = _merge(groups, [n for n in names if n != g])
        r2 = metrics(y, cv_ols(d, design(d, num, cat), f_rand))["r2_log"]
        imp.append({"group": g, "ols_drop_group_r2_loss": full_r2 - r2,
                    "gbm_permutation_r2_loss": gbm_imp[g]})
    out["importance"] = pd.DataFrame(imp).sort_values("ols_drop_group_r2_loss", ascending=False)

    # 4. Full-sample OLS with interactions (coefficients, H1, H5)
    inter = [("age", "brand_tier"), ("age", "fuel")]
    X_int = design(d, num_all, cat_all, inter)
    res = fit_ols(X_int, y, clusters=d["model_grp"])
    keep = lambda c: not c.startswith("model_grp=")     # hide model fixed effects
    out["coefficients"] = res.table(keep).reset_index(names="term")
    out["in_sample_r2"] = res.r2
    out["h1"] = h1_test(res, d)

    out["oof"] = pd.DataFrame({
        "model": d["model"], "model_grp": d["model_grp"], "brand_tier": d["brand_tier"],
        market: d[market], "age": d["age"], "km_driven": d["km_driven"],
        "owner_count": d["owner_count"], "fuel": d["fuel"],
        "price_lakh": d["price_lakh"], "log_price": y,
        "pred_log_ols": oof_ols, "pred_log_gbm": oof_gbm,
        "resid_ols": y - oof_ols, "resid_gbm": y - oof_gbm,
    })
    out["oof"]["pred_lakh_gbm"] = np.exp(oof_gbm)
    out["res"] = res
    return out


def h1_test(res: OLSResult, d: pd.DataFrame) -> dict:
    """Annual depreciation by brand tier at H1_EVAL_AGE, and verdict."""
    tab = res.table()
    b_age, b_age2 = res.params["age"], res.params["age2"]
    tiers = sorted(d["brand_tier"].unique())
    rows = []
    for t in tiers:
        term = f"age:brand_tier={t}"
        b_int = res.params.get(term, 0.0)
        slope = b_age + 2 * b_age2 * H1_EVAL_AGE + b_int
        rows.append({"tier": t, "n": int((d["brand_tier"] == t).sum()),
                     "annual_depr_pct_at_age5": (1 - np.exp(slope)) * 100,
                     "interaction_vs_mass": b_int if t != "mass" else np.nan,
                     "p_vs_mass": tab.loc[term, "p"] if term in tab.index else np.nan})
    rates = pd.DataFrame(rows)
    verdict = "inconclusive (no luxury or mass rows)"
    if {"luxury", "mass"} <= set(rates["tier"]):
        lux = rates.set_index("tier").loc["luxury"]
        mass = rates.set_index("tier").loc["mass"]
        gap = lux["annual_depr_pct_at_age5"] - mass["annual_depr_pct_at_age5"]
        if gap >= H1_MIN_GAP_PP and lux["p_vs_mass"] < 0.05:
            verdict = f"SUPPORTED: luxury depreciates {gap:.1f} pp/yr faster than mass (p={lux['p_vs_mass']:.3f})"
        elif lux["p_vs_mass"] < 0.05:
            verdict = f"PARTLY: gap {gap:.1f} pp/yr is significant (p={lux['p_vs_mass']:.3f}) but below the {H1_MIN_GAP_PP} pp threshold"
        else:
            verdict = f"NOT SUPPORTED: gap {gap:.1f} pp/yr, p={lux['p_vs_mass']:.3f}"
    front = tab.loc["age2"]
    front_loaded = (f"Front-loading (age^2 > 0): coef={front['coef']:.4f}, p={front['p']:.3f} -> "
                    + ("supported" if front["coef"] > 0 and front["p"] < 0.05 else "not supported"))
    return {"rates": rates, "verdict": verdict, "front_loading": front_loaded}
