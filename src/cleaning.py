"""
Cleaning pipeline for Indian used-car listing datasets.

Two public Kaggle sources are mapped onto ONE harmonised schema so that the
same feature definitions are used in every later analysis:

  * City dataset   ("Used Cars Price Prediction")   -> has Location, no seller type
  * Seller dataset ("Vehicle dataset from CarDekho") -> has seller_type, no city

Design principles
-----------------
1. Never silently drop a row. Every exclusion is logged with a reason.
2. Remove only rows that are *impossible or unusable*. Rows that are merely
   *suspicious* are flagged, not dropped, so the analyst decides later.
3. Every judgement call (thresholds, brand tiers, reference year) lives in
   CONFIG or a named constant so it can be cited in the assumptions log.

All prices are ASKING (listing) prices in INR lakh, not transaction prices.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# Configuration: every threshold here is an analyst assumption (see A-log)
# --------------------------------------------------------------------------
CONFIG = {
    "km_min": 100,                # below this, odometer is likely a placeholder
    "km_max": 500_000,            # above this, almost certainly a data-entry error
    "km_per_year_flag": 60_000,   # flagged (not dropped): unusually heavy use
    "price_extreme_log_dev": 1.0, # flag if price is >~2.7x away from peer median
    "top_n_models": 20,           # 'liquid' models used for focused analysis
}

# Brands whose name is more than one word in the raw 'Name' field
MULTI_WORD_BRANDS = {
    "land rover": "Land Rover",
    "mini cooper": "Mini",        # raw data writes "Mini Cooper Countryman ..."
    "hindustan motors": "Hindustan Motors",
    "ashok leyland": "Ashok Leyland",
    "mercedes-benz": "Mercedes-Benz",
    "mercedes benz": "Mercedes-Benz",
}

BRAND_ALIASES = {
    "isuzu": "Isuzu", "bmw": "BMW", "mg": "MG", "opelcorsa": "Opel",
    "mini": "Mini", "land": "Land Rover",
}

# Models whose name spans several words; longest match is tried first.
# Extend this list if the model-count table shows split models.
MULTI_WORD_MODELS = [
    "range rover evoque", "range rover sport", "range rover velar",
    "range rover", "wagon r", "swift dzire", "grand i10", "alto k10",
    "alto 800", "innova crysta", "new safari", "redi go", "zen estilo",
    "a star", "s cross", "xcent prime", "e2o plus", "kuv 100", "tuv 300",
]

# Brand tiers for H1. Analyst assumption based on price positioning and
# service-network depth in India; document in the assumptions log.
BRAND_TIER = {
    # Mass market
    "Maruti": "mass", "Hyundai": "mass", "Tata": "mass", "Mahindra": "mass",
    "Renault": "mass", "Nissan": "mass", "Datsun": "mass", "Chevrolet": "mass",
    "Ford": "mass", "Fiat": "mass", "Force": "mass", "Hindustan Motors": "mass",
    "Ambassador": "mass", "Ashok Leyland": "mass", "Opel": "mass",
    "Daewoo": "mass",
    # Premium mass market
    "Honda": "premium_mass", "Toyota": "premium_mass",
    "Volkswagen": "premium_mass", "Skoda": "premium_mass",
    "Jeep": "premium_mass", "Kia": "premium_mass", "MG": "premium_mass",
    "Mitsubishi": "premium_mass", "Isuzu": "premium_mass",
    # Luxury
    "BMW": "luxury", "Audi": "luxury", "Mercedes-Benz": "luxury",
    "Jaguar": "luxury", "Land Rover": "luxury", "Volvo": "luxury",
    "Lexus": "luxury", "Porsche": "luxury", "Mini": "luxury",
    "Bentley": "luxury", "Lamborghini": "luxury", "Maserati": "luxury",
    "Smart": "luxury",
}

OWNER_MAP = {"first": 1, "second": 2, "third": 3, "fourth & above": 4}

AGE_BINS = [-1, 2, 5, 8, 11, 100]
AGE_LABELS = ["0-2", "3-5", "6-8", "9-11", "12+"]

HARMONISED_COLUMNS = [
    "source", "brand", "brand_tier", "model", "variant", "year", "age",
    "age_band", "km_driven", "log_km", "km_per_year", "fuel", "transmission",
    "owner_count", "seller_type", "is_dealer", "city", "engine_cc",
    "power_bhp", "fuel_eff_value", "fuel_eff_unit", "seats",
    "new_price_lakh", "price_lakh", "log_price",
    "is_top_model", "flag_high_km_per_year", "flag_price_extreme",
]


# --------------------------------------------------------------------------
# Exclusion log
# --------------------------------------------------------------------------
@dataclass
class ExclusionLog:
    """Records every row removed and why, so the cleaning is auditable.

    Each record shows the rows removed by one rule and the rows remaining
    afterwards, giving a step-by-step waterfall from raw to clean.
    """
    source: str
    records: list = field(default_factory=list)

    def start(self, df: pd.DataFrame) -> None:
        self.records.append({"source": self.source, "reason": "raw_rows",
                             "rows_removed": 0, "rows_remaining": len(df)})

    def drop(self, df: pd.DataFrame, mask: pd.Series, reason: str) -> pd.DataFrame:
        mask = mask.fillna(False).astype(bool)
        kept = df.loc[~mask].copy()
        self.records.append({"source": self.source, "reason": reason,
                             "rows_removed": int(mask.sum()), "rows_remaining": len(kept)})
        return kept

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.records,
                            columns=["source", "reason", "rows_removed", "rows_remaining"])


# --------------------------------------------------------------------------
# Field parsers (unit-tested in tests/test_cleaning.py)
# --------------------------------------------------------------------------
_NUM = re.compile(r"\d*\.?\d+")


def parse_number(x) -> float:
    """'1197 CC' -> 1197.0, '82 bhp' -> 82.0, 'null bhp' -> NaN."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return np.nan
    if isinstance(x, (int, float, np.integer, np.floating)):
        return float(x)
    m = _NUM.search(str(x).replace(",", ""))
    return float(m.group()) if m else np.nan


def parse_new_price_lakh(x) -> float:
    """'8.61 Lakh' -> 8.61, '1.27 Cr' -> 127.0. Numeric input assumed lakh."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return np.nan
    if isinstance(x, (int, float, np.integer, np.floating)):
        return float(x)
    s = str(x).lower()
    val = parse_number(s)
    if np.isnan(val):
        return np.nan
    return val * 100 if "cr" in s else val


def parse_fuel_efficiency(x) -> tuple[float, str | None]:
    """'23.4 kmpl' -> (23.4, 'kmpl'); '26.6 km/kg' -> (26.6, 'km/kg').

    NOTE: 'Mileage' in these datasets means FUEL EFFICIENCY, not odometer.
    kmpl and km/kg are not comparable, so the unit is kept separately.
    Zero is treated as missing.
    """
    val = parse_number(x)
    if np.isnan(val) or val == 0:
        return np.nan, None
    s = str(x).lower()
    unit = "km/kg" if "kg" in s else "kmpl"
    return val, unit


def parse_owner(x) -> float:
    """'First' / 'First Owner' -> 1 ... 'Fourth & Above' -> 4; else NaN."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return np.nan
    s = str(x).lower().replace(" owner", "").strip()
    return float(OWNER_MAP.get(s, np.nan))


def split_name(name: str) -> tuple[str, str, str]:
    """'Maruti Swift Dzire VDI' -> ('Maruti', 'Swift Dzire', 'VDI')."""
    raw = " ".join(str(name).split())
    low = raw.lower()

    brand, rest = None, raw
    for key, canonical in MULTI_WORD_BRANDS.items():
        if low.startswith(key + " ") or low == key:
            brand, rest = canonical, raw[len(key):].strip()
            break
    if brand is None:
        first, _, rest = raw.partition(" ")
        brand = BRAND_ALIASES.get(first.lower(), first.capitalize())

    rest_low = rest.lower()
    for m in sorted(MULTI_WORD_MODELS, key=len, reverse=True):
        if rest_low.startswith(m + " ") or rest_low == m:
            model = rest[: len(m)].title()
            return brand, model, rest[len(m):].strip()
    model, _, variant = rest.partition(" ")
    return brand, model.title(), variant.strip()


# --------------------------------------------------------------------------
# Shared steps
# --------------------------------------------------------------------------
def _norm_cols(df: pd.DataFrame) -> pd.DataFrame:
    """Lower-case column names and drop index-like columns ('Unnamed: 0', 'S.No.')."""
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    drop = [c for c in df.columns if c.startswith("unnamed") or c in {"s.no.", "s.no"}]
    return df.drop(columns=drop)


def _derive(df: pd.DataFrame, ref_year: int) -> pd.DataFrame:
    """Features shared by both sources."""
    df = df.copy()
    parts = df["name"].map(split_name)
    df["brand"] = parts.map(lambda t: t[0])
    df["model"] = df["brand"] + " " + parts.map(lambda t: t[1])
    df["variant"] = parts.map(lambda t: t[2])
    df["brand_tier"] = df["brand"].map(BRAND_TIER).fillna("unmapped")

    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["age"] = ref_year - df["year"]
    df["age_band"] = pd.cut(df["age"], AGE_BINS, labels=AGE_LABELS).astype(str)

    df["log_km"] = np.log(df["km_driven"])
    df["km_per_year"] = df["km_driven"] / df["age"].clip(lower=0.5)
    df["log_price"] = np.log(df["price_lakh"])

    df["fuel"] = df["fuel"].astype(str).str.strip().str.title().replace(
        {"Cng": "CNG", "Lpg": "LPG"})
    df["transmission"] = df["transmission"].astype(str).str.strip().str.title()
    return df


def _flags(df: pd.DataFrame) -> pd.DataFrame:
    """Suspicious-but-kept rows. Reviewed manually, never auto-dropped."""
    df = df.copy()
    df["flag_high_km_per_year"] = df["km_per_year"] > CONFIG["km_per_year_flag"]

    peer = df.groupby(["model", "age_band"])["log_price"].transform("median")
    peer_n = df.groupby(["model", "age_band"])["log_price"].transform("size")
    dev = (df["log_price"] - peer).abs()
    df["flag_price_extreme"] = (peer_n >= 5) & (dev > CONFIG["price_extreme_log_dev"])

    top = df["model"].value_counts().head(CONFIG["top_n_models"]).index
    df["is_top_model"] = df["model"].isin(top)
    return df


def _common_exclusions(df: pd.DataFrame, log: ExclusionLog, ref_year: int) -> pd.DataFrame:
    df = log.drop(df, df["price_lakh"].isna() | (df["price_lakh"] <= 0), "missing_or_nonpositive_price")
    df = log.drop(df, df["year"].isna() | (df["year"] > ref_year), "missing_or_future_year")
    df = log.drop(df, df["km_driven"].isna() | (df["km_driven"] < CONFIG["km_min"]), "km_below_min")
    df = log.drop(df, df["km_driven"] > CONFIG["km_max"], "km_above_max")
    # Electric: far too few rows to estimate anything; would distort fuel effects
    df = log.drop(df, df["fuel"].astype(str).str.lower().eq("electric"), "fuel_electric_too_few")
    return df


def _finalise(df: pd.DataFrame) -> pd.DataFrame:
    for col in HARMONISED_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    return df[HARMONISED_COLUMNS].reset_index(drop=True)


# --------------------------------------------------------------------------
# Source-specific loaders
# --------------------------------------------------------------------------
def clean_city_dataset(raw: pd.DataFrame, ref_year: int | None = None):
    """'Used Cars Price Prediction' (train file). Price already in lakh."""
    log = ExclusionLog("city_dataset")
    df = _norm_cols(raw)
    log.start(df)
    df = log.drop(df, df.duplicated(keep="first"), "exact_duplicate")

    df = df.rename(columns={
        "location": "city", "kilometers_driven": "km_driven", "fuel_type": "fuel",
        "owner_type": "owner_raw", "mileage": "mileage_raw", "price": "price_lakh",
    })
    ref_year = ref_year or int(pd.to_numeric(df["year"], errors="coerce").max())

    df["price_lakh"] = pd.to_numeric(df["price_lakh"], errors="coerce")
    df["km_driven"] = pd.to_numeric(df["km_driven"], errors="coerce")
    # 0 CC / 0 bhp is physically impossible; treat as missing (as with seats)
    # so it is imputed, not fed as log(0) = -inf into the hedonic model.
    df["engine_cc"] = df["engine"].map(parse_number).replace(0, np.nan)
    df["power_bhp"] = df["power"].map(parse_number).replace(0, np.nan)
    eff = df["mileage_raw"].map(parse_fuel_efficiency)
    df["fuel_eff_value"] = eff.map(lambda t: t[0])
    df["fuel_eff_unit"] = eff.map(lambda t: t[1])
    df["seats"] = pd.to_numeric(df["seats"], errors="coerce").replace(0, np.nan)
    df["owner_count"] = df["owner_raw"].map(parse_owner)
    new_col = "new_price" if "new_price" in df.columns else None
    df["new_price_lakh"] = df[new_col].map(parse_new_price_lakh) if new_col else np.nan
    df["city"] = df["city"].astype(str).str.strip().str.title()

    df = _common_exclusions(df, log, ref_year)
    df = _derive(df, ref_year)
    df = _flags(df)
    df["source"] = "city_dataset"
    return _finalise(df), log.to_frame(), ref_year


def clean_seller_dataset(raw: pd.DataFrame, ref_year: int | None = None):
    """'Vehicle dataset from CarDekho' (Car details v3). Price in INR -> lakh."""
    log = ExclusionLog("seller_dataset")
    df = _norm_cols(raw)
    log.start(df)
    # This file is known to contain many exact duplicates; they would inflate n
    # and leak between cross-validation folds.
    df = log.drop(df, df.duplicated(keep="first"), "exact_duplicate")

    df = df.rename(columns={"owner": "owner_raw", "mileage": "mileage_raw"})
    ref_year = ref_year or int(pd.to_numeric(df["year"], errors="coerce").max())

    df["price_lakh"] = pd.to_numeric(df["selling_price"], errors="coerce") / 1e5
    df["km_driven"] = pd.to_numeric(df["km_driven"], errors="coerce")
    # 0 CC / 0 bhp is physically impossible; treat as missing (as with seats)
    # so it is imputed, not fed as log(0) = -inf into the hedonic model.
    df["engine_cc"] = df["engine"].map(parse_number).replace(0, np.nan)
    df["power_bhp"] = df["max_power"].map(parse_number).replace(0, np.nan)
    eff = df["mileage_raw"].map(parse_fuel_efficiency)
    df["fuel_eff_value"] = eff.map(lambda t: t[0])
    df["fuel_eff_unit"] = eff.map(lambda t: t[1])
    df["seats"] = pd.to_numeric(df["seats"], errors="coerce").replace(0, np.nan)
    # 'torque' is deliberately not parsed: inconsistent formats (Nm / kgm, rpm
    # ranges) and it is highly collinear with power and engine size.

    is_test_drive = df["owner_raw"].astype(str).str.lower().str.contains("test drive")
    df = log.drop(df, is_test_drive, "test_drive_car")  # tiny group, not a used-car sale
    df["owner_count"] = df["owner_raw"].map(parse_owner)

    df["seller_type"] = df["seller_type"].astype(str).str.strip().str.title()
    df["is_dealer"] = df["seller_type"].isin(["Dealer", "Trustmark Dealer"])

    df = _common_exclusions(df, log, ref_year)
    df = _derive(df, ref_year)
    df = _flags(df)
    df["source"] = "seller_dataset"
    return _finalise(df), log.to_frame(), ref_year


# --------------------------------------------------------------------------
# Data-quality report
# --------------------------------------------------------------------------
def _md_table(df: pd.DataFrame, index: bool = True) -> str:
    """Minimal markdown table (avoids an extra 'tabulate' dependency)."""
    d = df.reset_index() if index else df
    cols = [str(c) for c in d.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in d.itertuples(index=False):
        out.append("| " + " | ".join(str(v) for v in row) + " |")
    return "\n".join(out)


def quality_report(clean: pd.DataFrame, log: pd.DataFrame, ref_year: int, title: str) -> str:
    """Markdown summary for the README / appendix."""
    raw_rows = int(log["rows_remaining"].iloc[0])
    excl = log[["reason", "rows_removed", "rows_remaining"]]
    lines = [
        f"## {title}",
        "",
        f"- Raw rows: **{raw_rows:,}**  ->  clean rows: **{len(clean):,}** "
        f"({len(clean) / raw_rows:.1%} retained)",
        f"- Model years: {int(clean['year'].min())}-{int(clean['year'].max())}; "
        f"reference year for age: {ref_year} (inferred, see assumptions log)",
        f"- Brands: {clean['brand'].nunique()}, models: {clean['model'].nunique()}; "
        f"top-{CONFIG['top_n_models']} models cover {clean['is_top_model'].mean():.1%} of rows",
        f"- Flagged (kept): high km/year = {int(clean['flag_high_km_per_year'].sum())}, "
        f"extreme price vs peers = {int(clean['flag_price_extreme'].sum())}",
        f"- Unmapped brand tiers: {sorted(clean.loc[clean['brand_tier'] == 'unmapped', 'brand'].unique())}",
        "",
        "### Exclusions",
        "",
        _md_table(excl, index=False),
        "",
        "### Missingness (% of clean rows)",
        "",
    ]
    miss = (clean.isna().mean() * 100).round(1)
    miss = miss[miss > 0].sort_values(ascending=False)
    lines.append(_md_table(miss.rename("pct_missing").to_frame()) if len(miss) else "None.")
    for col in ["city", "seller_type", "fuel", "transmission", "brand_tier", "age_band"]:
        if clean[col].notna().any():
            vc = clean[col].value_counts(dropna=False).rename("rows").to_frame()
            lines += ["", f"### Rows by {col}", "", _md_table(vc)]
    return "\n".join(lines) + "\n"
