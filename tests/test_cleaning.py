"""
Unit tests for the cleaning pipeline.

The small DataFrames below are SYNTHETIC TEST FIXTURES written to exercise
parsing edge cases. They are not market data and are never used in analysis.

Run:  python -m pytest tests/      (or)      python tests/test_cleaning.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.cleaning import (  # noqa: E402
    clean_city_dataset, clean_seller_dataset, parse_fuel_efficiency,
    parse_new_price_lakh, parse_number, parse_owner, split_name,
)


def test_parse_number():
    assert parse_number("1197 CC") == 1197.0
    assert parse_number("82 bhp") == 82.0
    assert parse_number("74.02 bhp") == 74.02
    assert np.isnan(parse_number("null bhp"))
    assert np.isnan(parse_number(np.nan))


def test_parse_new_price():
    assert parse_new_price_lakh("8.61 Lakh") == 8.61
    assert parse_new_price_lakh("1.27 Cr") == 127.0
    assert np.isnan(parse_new_price_lakh(np.nan))


def test_parse_fuel_efficiency_keeps_units_apart():
    assert parse_fuel_efficiency("23.4 kmpl") == (23.4, "kmpl")
    assert parse_fuel_efficiency("26.6 km/kg") == (26.6, "km/kg")
    v, u = parse_fuel_efficiency("0.0 kmpl")
    assert np.isnan(v) and u is None


def test_parse_owner():
    assert parse_owner("First") == 1
    assert parse_owner("Second Owner") == 2
    assert parse_owner("Fourth & Above Owner") == 4
    assert np.isnan(parse_owner("Test Drive Car"))


def test_split_name():
    assert split_name("Maruti Swift Dzire VDI") == ("Maruti", "Swift Dzire", "VDI")
    assert split_name("Maruti Swift VDI") == ("Maruti", "Swift", "VDI")
    assert split_name("Land Rover Range Rover Evoque 2.2L") == (
        "Land Rover", "Range Rover Evoque", "2.2L")
    assert split_name("Mini Cooper Countryman Cooper S")[0] == "Mini"
    assert split_name("ISUZU D-MAX V-Cross")[0] == "Isuzu"
    assert split_name("Hyundai Grand i10 Sportz")[1] == "Grand I10"


def _city_fixture():
    return pd.DataFrame({
        "Unnamed: 0": range(6),
        "Name": ["Maruti Swift VDI", "Maruti Swift VDI", "Honda City 1.5 V MT",
                 "BMW 3 Series 320d", "Hyundai i20 Asta", "Toyota Innova 2.5 G"],
        "Location": ["Mumbai", "Mumbai", "Pune", "Delhi", "Kochi", "Delhi"],
        "Year": [2015, 2015, 2014, 2012, 2017, 2019],
        "Kilometers_Driven": [50000, 50000, 60000, 6500000, 30000, 40],
        "Fuel_Type": ["Diesel", "Diesel", "Petrol", "Diesel", "Petrol", "Diesel"],
        "Transmission": ["Manual"] * 3 + ["Automatic", "Manual", "Manual"],
        "Owner_Type": ["First", "First", "Second", "First", "First", "First"],
        "Mileage": ["25.2 kmpl"] * 2 + ["17.4 kmpl", "18.9 kmpl", "0.0 kmpl", "12.8 kmpl"],
        "Engine": ["1248 CC"] * 2 + ["1497 CC", "1995 CC", "1197 CC", "2494 CC"],
        "Power": ["74 bhp"] * 2 + ["117.3 bhp", "181 bhp", "null bhp", "102 bhp"],
        "Seats": [5, 5, 5, 5, 0, 7],
        "New_Price": [np.nan, np.nan, "13.58 Lakh", "1.27 Cr", np.nan, np.nan],
        "Price": [5.5, 5.5, 6.0, 12.0, 6.2, 18.0],
    })


def test_city_pipeline_logs_every_exclusion():
    clean, log, ref = clean_city_dataset(_city_fixture())
    removed = dict(zip(log["reason"], log["rows_removed"]))
    assert ref == 2019
    assert removed["exact_duplicate"] == 1   # identical Swift row
    assert removed["km_above_max"] == 1      # 6.5 million km
    assert removed["km_below_min"] == 1      # 40 km
    assert len(clean) == 3
    assert clean.loc[clean["model"] == "Honda City", "new_price_lakh"].iloc[0] == 13.58
    assert clean["seats"].isna().sum() == 1  # 0 seats -> NaN
    assert set(clean["brand_tier"]) <= {"mass", "premium_mass", "luxury"}


def test_seller_pipeline_converts_price_and_drops_test_drive():
    raw = pd.DataFrame({
        "name": ["Maruti Swift Dzire VDI", "Hyundai i20 Sportz", "Honda City V",
                 "Honda City V"],
        "year": [2014, 2016, 2020, 2020],
        "selling_price": [450000, 525000, 1200000, 1200000],
        "km_driven": [145500, 40000, 500, 500],
        "fuel": ["Diesel", "Petrol", "Petrol", "Petrol"],
        "seller_type": ["Individual", "Dealer", "Dealer", "Dealer"],
        "transmission": ["Manual"] * 4,
        "owner": ["First Owner", "Second Owner", "Test Drive Car", "Test Drive Car"],
        "mileage": ["23.4 kmpl", "18.6 kmpl", "17.8 kmpl", "17.8 kmpl"],
        "engine": ["1248 CC", "1197 CC", "1497 CC", "1497 CC"],
        "max_power": ["74 bhp", "81.86 bhp", "117.6 bhp", "117.6 bhp"],
        "torque": ["190Nm@ 2000rpm"] * 4,
        "seats": [5, 5, 5, 5],
    })
    clean, log, _ = clean_seller_dataset(raw)
    removed = dict(zip(log["reason"], log["rows_removed"]))
    assert removed["exact_duplicate"] == 1
    assert removed["test_drive_car"] == 1
    assert len(clean) == 2
    assert clean["price_lakh"].tolist() == [4.5, 5.25]
    assert clean["is_dealer"].tolist() == [False, True]
    assert clean["model"].iloc[0] == "Maruti Swift Dzire"


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS  {t.__name__}")
    print(f"\n{len(tests)} tests passed")
