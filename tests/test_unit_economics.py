"""
Tests for the Step 5 unit-economics model. No market data is used: inputs are
the sourced assumptions in config/ plus hand-checkable cases.

Run:  python -m pytest tests/      (or)      python tests/test_unit_economics.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import unit_economics as ue  # noqa: E402

A, TAX = ue.load_assumptions(), ue.load_state_tax()
P = ue.params(A)


def test_calibration_brackets_reported_cardekho_loss():
    c = ue.calibration_cardekho(A)
    lo, hi = c["reported_loss_range_inr"]
    # with GST the model is at or below the range, without GST at or above it
    assert c["model_net_inr"] <= hi and c["model_net_excl_gst_inr"] >= lo
    assert abs(c["model_net_inr"] - (lo + hi) / 2) < 7_500


def test_tax_fraction_matches_west_bengal_schedule():
    # WB published share of lifetime tax for other-state cars: 3-4y 80%, 5-6y 67%, 7-8y 54%
    for age, wb in [(3, 0.80), (5, 0.67), (7, 0.54)]:
        assert abs(ue.tax_fraction(age) - wb) < 0.03


def test_retention_matches_source_points():
    assert ue.retention(0) == 1.0
    assert abs(ue.retention(3) - 0.67) < 1e-9 and abs(ue.retention(5) - 0.59) < 1e-9
    assert ue.retention(8) < ue.retention(5)


def test_break_even_is_a_zero_crossing():
    be = ue.break_even(ue.retail_deal, buy_asking_lakh=5, age=5, tier="mass", p=P)
    assert abs(ue.retail_deal(5, be, 5, "mass", P)["Net margin"]) < 100


def test_same_state_moves_are_cheaper_than_inter_state():
    kw = dict(price_lakh=5, age=5, tier="mass", p=P, tax=TAX)
    same = ue.break_even(ue.relocation_increment, origin_city="Mumbai", dest_city="Pune", **kw)
    inter = ue.break_even(ue.relocation_increment, origin_city="Delhi", dest_city="Bangalore", **kw)
    assert same < 3 and inter > same + 10


def test_costs_move_margin_in_the_right_direction():
    base = ue.retail_deal(5, 15, 5, "mass", P)["Net margin"]
    assert ue.retail_deal(5, 15, 5, "mass", ue.params(A, refurb_inr=40000))["Net margin"] < base
    assert ue.retail_deal(5, 20, 5, "mass", P)["Net margin"] > base
    assert ue.retail_deal(5, 15, 5, "luxury", P)["Net margin"] < base   # higher refurb


def test_road_distances_are_plausible():
    assert 130 < ue.road_km("Mumbai", "Pune", 1.3) < 180
    assert 2000 < ue.road_km("Delhi", "Bangalore", 1.3) < 2400


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS  {t.__name__}")
