"""
Run the cleaning pipeline.

Usage (from the repo root, after downloading the raw files into data/raw/):

    python run_cleaning.py
    python run_cleaning.py --city-file data/raw/train-data.csv \
                           --seller-file "data/raw/Car details v3.csv"

Outputs
    data/processed/listings_city.csv     harmonised city dataset
    data/processed/listings_seller.csv   harmonised seller-type dataset
    outputs/exclusion_log.csv            every removed row, by reason
    outputs/data_quality_report.md       summary for README / appendix
"""
import argparse
from pathlib import Path

import pandas as pd

from src.cleaning import clean_city_dataset, clean_seller_dataset, quality_report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--city-file", default="data/raw/train-data.csv")
    ap.add_argument("--seller-file", default="data/raw/Car details v3.csv")
    ap.add_argument("--out-dir", default="data/processed")
    ap.add_argument("--report-dir", default="outputs")
    args = ap.parse_args()

    out, rep = Path(args.out_dir), Path(args.report_dir)
    out.mkdir(parents=True, exist_ok=True)
    rep.mkdir(parents=True, exist_ok=True)

    city, city_log, city_ref = clean_city_dataset(pd.read_csv(args.city_file))
    seller, seller_log, seller_ref = clean_seller_dataset(pd.read_csv(args.seller_file))

    city.to_csv(out / "listings_city.csv", index=False)
    seller.to_csv(out / "listings_seller.csv", index=False)
    pd.concat([city_log, seller_log]).to_csv(rep / "exclusion_log.csv", index=False)

    report = "# Data quality report\n\n" + \
        quality_report(city, city_log, city_ref, "City dataset (Used Cars Price Prediction)") + "\n" + \
        quality_report(seller, seller_log, seller_ref, "Seller dataset (CarDekho Car details v3)")
    (rep / "data_quality_report.md").write_text(report, encoding="utf-8")

    print(f"City dataset:   {len(city):,} clean rows -> {out / 'listings_city.csv'}")
    print(f"Seller dataset: {len(seller):,} clean rows -> {out / 'listings_seller.csv'}")
    print(f"Report:         {rep / 'data_quality_report.md'}")


if __name__ == "__main__":
    main()
