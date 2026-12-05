"""
Parameter-recovery tests for Step 4.

SIMULATED listings with KNOWN effects: city premia, a Delhi near-limit diesel
discount, and a dealer premium. Validates the code only; never used in analysis.

Run:  python -m pytest tests/      (or)      python tests/test_inefficiency.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import inefficiency as ineff  # noqa: E402
from src import pricing_model as pm  # noqa: E402

CITY_EFFECT = {"Mumbai": 0.0, "Pune": -0.01, "Delhi": -0.03, "Bangalore": 0.08}
DDD = -0.12                       # extra discount: Delhi x diesel x age 7-10
DEALER, TRUSTMARK = 0.10, 0.15
MODELS = {"Maruti Swift": ("Maruti", "mass", 1.9), "Hyundai I20": ("Hyundai", "mass", 2.0),
          "Honda City": ("Honda", "premium_mass", 2.3), "Toyota Innova": ("Toyota", "premium_mass", 2.7),
          "BMW 3": ("BMW", "luxury", 3.6), "Maruti Baleno": ("Maruti", "mass", 2.0)}


def simulate(n=4000, kind="city", seed=0):
    rng = np.random.default_rng(seed)
    names = rng.choice(list(MODELS), n)
    age = rng.integers(0, 13, n).astype(float)
    km = np.exp(rng.normal(np.log(12000), 0.4, n)) * np.maximum(age, 0.5)
    fuel = rng.choice(["Petrol", "Diesel"], n)
    lp = (np.array([MODELS[m][2] for m in names]) - 0.10 * age - 0.08 * np.log(km)
          + 0.05 * (fuel == "Diesel") + rng.normal(0, 0.10, n))
    df = pd.DataFrame({
        "model": names, "brand": [MODELS[m][0] for m in names],
        "brand_tier": [MODELS[m][1] for m in names], "year": 2019 - age, "age": age,
        "age_band": pd.cut(age, [-1, 2, 5, 8, 11, 100], labels=["0-2", "3-5", "6-8", "9-11", "12+"]).astype(str),
        "km_driven": km, "log_km": np.log(km), "fuel": fuel, "transmission": "Manual",
        "owner_count": rng.choice([1.0, 2.0], n), "power_bhp": 90.0, "engine_cc": 1200.0, "seats": 5.0,
    })
    if kind == "city":
        df["city"] = rng.choice(list(CITY_EFFECT), n)
        lp = lp + df["city"].map(CITY_EFFECT).to_numpy()
        lp = lp + DDD * ((df["city"] == "Delhi") & (fuel == "Diesel") & (age >= 7) & (age <= 10)).to_numpy()
    else:
        df["seller_type"] = rng.choice(["Individual", "Dealer", "Trustmark Dealer"], n, p=[.6, .3, .1])
        lp = lp + DEALER * (df["seller_type"] == "Dealer").to_numpy() \
                + TRUSTMARK * (df["seller_type"] == "Trustmark Dealer").to_numpy()
    df["log_price"] = lp
    df["price_lakh"] = np.exp(lp)
    return df


def test_bh_qvalues():
    q = ineff.bh_qvalues([0.01, 0.04, 0.03, 0.20])
    assert np.allclose(q, [0.04, 0.16 / 3, 0.16 / 3, 0.20])


def test_recovers_city_delhi_and_dealer_effects():
    city, seller = simulate(kind="city"), simulate(kind="seller", seed=1)
    rc, rs = pm.run(city, "city"), pm.run(seller, "seller_type")
    r = ineff.run(city, seller, rc["oof"], rs["oof"])

    prem = r["city"]["premia"].set_index("city")["pct"]
    ref = r["city"]["summary"]["reference_city"]
    true_gap = (np.exp(CITY_EFFECT["Bangalore"] - CITY_EFFECT[ref]) - 1) * 100
    assert abs(prem["Bangalore"] - true_gap) < 2.0

    ddd = r["delhi"]["table"].set_index("term").loc["ddd", "pct"]
    assert abs(ddd - (np.exp(DDD) - 1) * 100) < 4.0
    assert r["delhi"]["verdict"].startswith("SUPPORTED")

    dealer = r["seller"]["overall"].set_index("seller_type").loc["Dealer", "pct"]
    assert abs(dealer - (np.exp(DEALER) - 1) * 100) < 2.0
    assert abs(r["seller"]["matched"]["median_premium_pct"] - (np.exp(DEALER) - 1) * 100) < 6.0

    # No segment mispricing was simulated, so share of significant segments ~ 5%
    assert r["resid_seller"]["share_segments_p05"] < 0.25
    assert len(r["screen"]) > 0


if __name__ == "__main__":
    for t in [test_bh_qvalues, test_recovers_city_delhi_and_dealer_effects]:
        t()
        print(f"PASS  {t.__name__}")
