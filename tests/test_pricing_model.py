"""
Parameter-recovery test for the pricing model.

We SIMULATE listings with KNOWN effects (age, luxury depreciation, km, city
premium) and check that the pipeline recovers them. This validates the code,
not the market: simulated data is never used in any analysis or chart.

Run:  python -m pytest tests/      (or)      python tests/test_pricing_model.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.pricing_model import fit_ols, design, run  # noqa: E402

TRUE = {"age": -0.10, "lux_extra": -0.05, "log_km": -0.08,
        "city_Delhi": -0.06, "dealer": 0.08}


def simulate(n=3000, market="city", seed=0):
    rng = np.random.default_rng(seed)
    models = {  # model: (brand, tier, log base price)
        "Maruti Swift": ("Maruti", "mass", 1.9), "Hyundai I20": ("Hyundai", "mass", 2.0),
        "Honda City": ("Honda", "premium_mass", 2.3), "Toyota Innova": ("Toyota", "premium_mass", 2.7),
        "BMW 3": ("BMW", "luxury", 3.6), "Audi A4": ("Audi", "luxury", 3.5),
        "Maruti Baleno": ("Maruti", "mass", 2.0), "Tata Nexon": ("Tata", "mass", 2.1),
    }
    names = rng.choice(list(models), n)
    age = rng.integers(0, 14, n).astype(float)
    km = np.exp(rng.normal(np.log(12000), 0.4, n)) * np.maximum(age, 0.5)
    tier = np.array([models[m][1] for m in names])
    base = np.array([models[m][2] for m in names])
    lp = (base + TRUE["age"] * age + TRUE["lux_extra"] * age * (tier == "luxury")
          + TRUE["log_km"] * np.log(km) + rng.normal(0, 0.12, n))
    df = pd.DataFrame({
        "model": names, "brand": [models[m][0] for m in names], "brand_tier": tier,
        "age": age, "km_driven": km, "log_km": np.log(km),
        "fuel": rng.choice(["Petrol", "Diesel"], n), "transmission": "Manual",
        "owner_count": 1.0, "power_bhp": 90.0, "engine_cc": 1200.0, "seats": 5.0,
    })
    if market == "city":
        df["city"] = rng.choice(["Mumbai", "Delhi", "Pune"], n)
        lp = lp + TRUE["city_Delhi"] * (df["city"] == "Delhi")
    else:
        df["seller_type"] = rng.choice(["Individual", "Dealer"], n)
        lp = lp + TRUE["dealer"] * (df["seller_type"] == "Dealer")
    df["log_price"] = lp
    df["price_lakh"] = np.exp(lp)
    return df


def test_ols_recovers_known_coefficients():
    from src.pricing_model import prepare
    d = prepare(simulate())
    X = design(d, ["age", "log_km"], ["model_grp", "city"], [("age", "brand_tier")])
    res = fit_ols(X, d["log_price"], clusters=d["model_grp"])
    assert abs(res.params["age"] - TRUE["age"]) < 0.01
    assert abs(res.params["log_km"] - TRUE["log_km"]) < 0.02
    assert abs(res.params["city=Delhi"] - TRUE["city_Delhi"]) < 0.02
    assert abs(res.params["age:brand_tier=luxury"] - TRUE["lux_extra"]) < 0.01


def test_full_pipeline_runs_and_beats_baselines():
    for market in ["city", "seller_type"]:
        r = run(simulate(market="city" if market == "city" else "seller"), market)
        m = r["metrics"].set_index(["model", "cv"])["r2_log"]
        assert m[("Gradient boosting", "random 5-fold")] > m[("Baseline: global median", "random 5-fold")]
        assert m[("OLS hedonic (model FE)", "random 5-fold")] > 0.9
        assert "SUPPORTED" in r["h1"]["verdict"]          # true luxury gap is 5 pp
        assert len(r["oof"]) == r["n"]
        top = r["importance"].iloc[0]["group"]
        assert top in {"Brand & model", "Age"}


if __name__ == "__main__":
    for t in [test_ols_recovers_known_coefficients, test_full_pipeline_runs_and_beats_baselines]:
        t()
        print(f"PASS  {t.__name__}")
