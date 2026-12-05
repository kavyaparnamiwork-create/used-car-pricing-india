#!/usr/bin/env bash
# Runs the full pipeline. Requires the two raw Kaggle files in data/raw/.
set -euo pipefail
python run_cleaning.py
python run_pricing_model.py
python run_inefficiency.py
python run_unit_economics.py
for t in tests/test_*.py; do python "$t"; done
echo "All steps complete. Summaries: outputs/data_quality_report.md, outputs/step3/summary.md, outputs/step4/summary.md, outputs/step5/summary.md"
