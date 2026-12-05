"""
Step 5: do the gross spreads survive real costs?

Two deal types are modelled, because they answer different questions:

1. RETAIL DEAL (the core business, H4)
   Buy a car from an individual, refurbish, retail it with assurance.
   Gross spread = dealer asking price premium over individual asking price.

2. RELOCATION INCREMENT (geographic arbitrage, H2/H3)
   Given we own a car, is it worth moving it from city A to city B instead of
   selling it locally? Incremental gain = price gap; incremental costs =
   transport, re-registration road tax (inter-state only), extra holding.
   Modelling it as an increment avoids double-counting the retail costs.

Every cost has a low / base / high value and a source in
config/cost_assumptions.csv. Road-tax rates are in config/state_road_tax.csv.

Key conversions (each is an assumption in the log)
  * Asking -> transaction: buy at (1 - buy_haircut) x seller's asking price,
    sell at (1 - sell_haircut) x our asking price.
  * Original ex-showroom price is backed out from the used price with an
    independent retention curve (Autocar India-Spinny 2026: 79% after 1 year,
    67% after 3, 59% after 5; extrapolated at -8%/yr beyond).
  * Road tax due on re-registration = state rate x ex-showroom x remaining
    fraction, remaining fraction = max(0, 1 - age/15). Checks well against
    West Bengal's published age schedule (80% at 3-4 yrs, 67% at 5-6, 54% at 7-8).
"""
from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"
LAKH = 100_000

TIER_REFURB_MULT = {"mass": 1.0, "premium_mass": 1.3, "luxury": 2.5, "unmapped": 1.3}  # A21
TIER_TYPICAL_PRICE_LAKH = {"mass": 5.0, "premium_mass": 8.0, "luxury": 15.0}  # A23
TIER_TRANSPORT_MULT = {"mass": 1.0, "premium_mass": 1.25, "luxury": 1.8, "unmapped": 1.25}  # A22

CITY_COORDS = {  # (lat, lon), city centres
    "Mumbai": (19.076, 72.878), "Pune": (18.520, 73.857), "Delhi": (28.614, 77.209),
    "Bangalore": (12.972, 77.595), "Chennai": (13.083, 80.270), "Coimbatore": (11.017, 76.956),
    "Hyderabad": (17.385, 78.487), "Kochi": (9.931, 76.267), "Kolkata": (22.573, 88.364),
    "Jaipur": (26.912, 75.787), "Ahmedabad": (23.023, 72.571),
}
CITY_STATE = {
    "Mumbai": "Maharashtra", "Pune": "Maharashtra", "Delhi": "Delhi", "Bangalore": "Karnataka",
    "Chennai": "Tamil Nadu", "Coimbatore": "Tamil Nadu", "Hyderabad": "Telangana",
    "Kochi": "Kerala", "Kolkata": "West Bengal", "Jaipur": "Rajasthan", "Ahmedabad": "Gujarat",
}
RETENTION_POINTS = {0: 1.00, 1: 0.79, 3: 0.67, 5: 0.59}   # Autocar India-Spinny 2026


# --------------------------------------------------------------------------
# Assumptions
# --------------------------------------------------------------------------
def load_assumptions(path: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(path or CONFIG_DIR / "cost_assumptions.csv").set_index("parameter")


def load_state_tax(path: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(path or CONFIG_DIR / "state_road_tax.csv").set_index("state")


def params(a: pd.DataFrame, scenario: str = "base", **override) -> dict:
    """Parameter dict for 'low', 'base' or 'high' column, with overrides."""
    p = a[scenario].astype(float).to_dict()
    p.update(override)
    return p


# --------------------------------------------------------------------------
# Building blocks
# --------------------------------------------------------------------------
def retention(age: float) -> float:
    """Used price / original ex-showroom price."""
    if age >= 5:
        return RETENTION_POINTS[5] * 0.92 ** (age - 5)
    xs, ys = zip(*sorted(RETENTION_POINTS.items()))
    return float(np.interp(age, xs, ys))


def tax_fraction(age: float) -> float:
    """Share of lifetime road tax due on re-registration at this age."""
    return max(0.0, 1 - age / 15)


def road_km(a: str, b: str, circuity: float) -> float:
    (la1, lo1), (la2, lo2) = CITY_COORDS[a], CITY_COORDS[b]
    la1, lo1, la2, lo2 = map(radians, (la1, lo1, la2, lo2))
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h)) * circuity


def transport_cost(km: float, tier: str, p: dict) -> float:
    return (p["transport_base_inr"] + p["transport_per_km_inr"] * km) * TIER_TRANSPORT_MULT.get(tier, 1.25)


def net_road_tax(price: float, age: float, origin: str, dest: str, p: dict,
                 tax: pd.DataFrame, scenario: str = "base") -> float:
    """Destination tax due minus the share of origin tax actually refunded."""
    if origin == dest:
        return 0.0
    ex_showroom = price / retention(age)
    frac = tax_fraction(age)
    due = tax.loc[dest, scenario] / 100 * ex_showroom * frac
    refund = tax.loc[origin, scenario] / 100 * ex_showroom * frac * p["refund_recovery_pct"] / 100
    return due - refund


def holding_cost(capital: float, days: float, p: dict) -> float:
    return capital * p["cost_of_capital_pct"] / 100 * days / 365 + p["parking_inr_per_month"] * days / 30


# --------------------------------------------------------------------------
# Deal models
# --------------------------------------------------------------------------
def retail_deal(buy_asking_lakh: float, spread_pct: float, age: float, tier: str, p: dict) -> dict:
    """Waterfall for one car bought from an individual and retailed."""
    ask = buy_asking_lakh * LAKH
    purchase = ask * (1 - p["buy_haircut_pct"] / 100)
    sale = ask * (1 + spread_pct / 100) * (1 - p["sell_haircut_pct"] / 100)
    g = p["gst_margin_pct"]
    w = {
        "Sale price": sale,
        "Ancillary revenue (finance, insurance)": p["ancillary_revenue_inr"],
        "Purchase price": -purchase,
        "Refurbishment": -p["refurb_inr"] * TIER_REFURB_MULT.get(tier, 1.3),
        "RTO ownership transfer": -p["rto_transfer_inr"],
        "Holding (capital + parking)": -holding_cost(purchase, p["holding_days"], p),
        "Sales staff, security": -p["manpower_sales_inr"],
        "Fuel, driver": -p["fuel_driver_inr"],
        "Marketing": -p["marketing_inr"],
        "Warranty provision": -p["warranty_inr"],
        "Overheads": -p["overhead_inr"],
        "GST on margin": -max(0.0, sale - purchase) * g / (100 + g),
    }
    w["Net margin"] = sum(w.values())
    w["Net margin % of purchase"] = 100 * w["Net margin"] / purchase
    return w


def relocation_increment(price_lakh: float, gap_pct: float, age: float, tier: str,
                         origin_city: str, dest_city: str, p: dict, tax: pd.DataFrame,
                         scenario: str = "base") -> dict:
    """Incremental P&L of selling in dest_city instead of origin_city."""
    price = price_lakh * LAKH
    km = road_km(origin_city, dest_city, p["road_circuity"])
    o, d = CITY_STATE[origin_city], CITY_STATE[dest_city]
    same_state = o == d
    extra_days = p["transit_extra_days"] if not same_state else min(p["transit_extra_days"], 7)
    g = p["gst_margin_pct"]
    gain = price * (1 - p["sell_haircut_pct"] / 100) * gap_pct / 100
    w = {
        "Extra sale value": gain,
        "Transport": -transport_cost(km, tier, p),
        "Net road tax (re-registration less refund)": -net_road_tax(price, age, o, d, p, tax, scenario),
        "Extra holding (transit, paperwork)": -holding_cost(price, extra_days, p),
        "GST on extra margin": -max(0.0, gain) * g / (100 + g),
    }
    w["Net increment"] = sum(w.values())
    w["Net increment % of price"] = 100 * w["Net increment"] / price
    w["road_km"] = km
    w["same_state"] = same_state
    return w


def break_even(fn, lo: float = -50, hi: float = 200, tol: float = 0.01, key: str | None = None, **kw) -> float:
    """Gross spread (%) at which the deal's net result is zero (bisection)."""
    key = key or ("Net margin" if fn is retail_deal else "Net increment")
    arg = "spread_pct" if fn is retail_deal else "gap_pct"
    f = lambda s: fn(**{arg: s}, **kw)[key]
    if f(hi) < 0:
        return np.nan
    if f(lo) > 0:
        return lo
    while hi - lo > tol:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    return (lo + hi) / 2


# --------------------------------------------------------------------------
# Sensitivity
# --------------------------------------------------------------------------
def tornado(a: pd.DataFrame, deal_kwargs: dict) -> pd.DataFrame:
    """Net margin when each parameter alone moves to its low and high value."""
    base = retail_deal(p=params(a), **deal_kwargs)["Net margin"]
    rows = []
    for name in a.index:
        if a.loc[name, "low"] == a.loc[name, "high"] or name in {"transport_base_inr", "transport_per_km_inr",
                                                                   "transit_extra_days", "refund_recovery_pct",
                                                                   "road_circuity"}:
            continue
        lo = retail_deal(p=params(a, **{name: a.loc[name, "low"]}), **deal_kwargs)["Net margin"]
        hi = retail_deal(p=params(a, **{name: a.loc[name, "high"]}), **deal_kwargs)["Net margin"]
        rows.append({"parameter": name, "net_at_low": lo, "net_at_high": hi,
                     "swing": abs(hi - lo), "base": base})
    return pd.DataFrame(rows).sort_values("swing", ascending=False)


def monte_carlo(a: pd.DataFrame, deal_kwargs: dict, n: int = 10_000, seed: int = 42) -> pd.Series:
    """Net margin distribution with triangular(low, base, high) draws, independent."""
    rng = np.random.default_rng(seed)
    draws = {k: (rng.triangular(a.loc[k, "low"], a.loc[k, "base"], a.loc[k, "high"], n)
                 if a.loc[k, "low"] < a.loc[k, "high"] else np.full(n, a.loc[k, "base"]))
             for k in a.index}
    out = np.empty(n)
    for i in range(n):
        out[i] = retail_deal(p={k: v[i] for k, v in draws.items()}, **deal_kwargs)["Net margin"]
    return pd.Series(out, name="net_margin_inr")


# --------------------------------------------------------------------------
# Calibration against a public data point
# --------------------------------------------------------------------------
def calibration_cardekho(a: pd.DataFrame) -> dict:
    """Ex-CarDekho retail (Entrackr): bought at Rs 5 lakh, sold at Rs 5.5 lakh
    after ~3 months, reported loss Rs 30,000-35,000 per car. Re-create it with
    our cost model: no haircuts (prices are already transaction prices), 90-day
    hold, no ancillary income, marketing and warranty not in their list."""
    p = params(a, buy_haircut_pct=0, sell_haircut_pct=0, holding_days=90,
               ancillary_revenue_inr=0, marketing_inr=0, warranty_inr=0)
    w = retail_deal(5.0, 10.0, 5, "mass", p)
    return {"model_net_inr": w["Net margin"],
            "model_net_excl_gst_inr": w["Net margin"] - w["GST on margin"],
            "reported_loss_range_inr": (-35_000, -30_000)}


# --------------------------------------------------------------------------
# Applying Step 4's opportunity screen
# --------------------------------------------------------------------------
def evaluate_screen(screen: pd.DataFrame, a: pd.DataFrame, tax: pd.DataFrame,
                    price_lakh: float = 5.0, age: float = 5, tier: str = "mass",
                    retail_premium_pct: float | None = None) -> pd.DataFrame:
    """Net economics for each Step 4 opportunity at a representative car."""
    p = params(a)
    rows = []
    for r in screen.itertuples():
        t = r.type
        if t.startswith("Geographic") and isinstance(getattr(r, "buy_city", None), str):
            w = relocation_increment(price_lakh, r.gross_spread_pct, age, tier, r.buy_city, r.sell_city, p, tax)
            wl = relocation_increment(price_lakh, r.ci_low_pct, age, tier, r.buy_city, r.sell_city, p, tax)
            be = break_even(relocation_increment, price_lakh=price_lakh, age=age, tier=tier,
                            origin_city=r.buy_city, dest_city=r.sell_city, p=p, tax=tax)
            net, net_low = w["Net increment"], wl["Net increment"]
        elif t == "Channel":
            # Brand-tier segments are priced at a typical car for that tier (A23)
            tr, pr = tier, price_lakh
            for name, typical in TIER_TYPICAL_PRICE_LAKH.items():
                if f"brand_tier={name}" in r.description:
                    tr, pr = name, typical
            net = retail_deal(pr, r.gross_spread_pct, age, tr, p)["Net margin"]
            net_low = retail_deal(pr, r.ci_low_pct, age, tr, p)["Net margin"]
            be = break_even(retail_deal, buy_asking_lakh=pr, age=age, tier=tr, p=p)
        elif t == "Segment mispricing" and retail_premium_pct is not None:
            spread = retail_premium_pct + r.gross_spread_pct
            net = retail_deal(price_lakh, spread, age, tier, p)["Net margin"]
            net_low = np.nan
            be = break_even(retail_deal, buy_asking_lakh=price_lakh, age=age, tier=tier, p=p) - retail_premium_pct
        else:
            continue
        rows.append({**r._asdict(), "break_even_spread_pct": be, "net_inr_base": net,
                     "net_inr_at_ci_low": net_low,
                     "verdict": ("ROBUST" if (not np.isnan(net_low) and net_low > 0) else
                                 "MARGINAL" if net > 0 else "UNPROFITABLE")})
    return pd.DataFrame(rows).drop(columns=["Index"], errors="ignore")
