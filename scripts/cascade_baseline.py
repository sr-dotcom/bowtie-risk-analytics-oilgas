"""Logistic regression baseline for the cascading model, on the published folds.

Usage:
    python scripts/cascade_baseline.py

Scores XGBoost and a logistic regression with the same 18 features on the same
five folds, and prints both next to the scores saved with the model. Writes
nothing to the repo.

The folds come from a file. GroupKFold would not always give them again: it
orders reports with the same number of pairs differently on other library
versions and other processors.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Allow running as `python scripts/cascade_baseline.py` from project root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_FOLDS_PATH = Path("data/evaluation/cascade_published_folds.csv")
_METADATA_PATH = Path("data/models/artifacts/xgb_cascade_y_fail_metadata.json")


def score_on_published_folds() -> tuple[pd.DataFrame, dict[str, list[float]]]:
    """Return the training pairs (with their agency) and each model's AUC per fold."""
    from src.modeling.cascading.data_prep import _DEFAULT_CSV, prepare_cascading_dataset
    from src.modeling.cascading.pair_builder import (
        build_pair_dataset,
        make_xgb_pipeline,
    )

    with tempfile.TemporaryDirectory() as tmp:
        rows = prepare_cascading_dataset(
            parquet_path=Path(tmp) / "training.parquet", profile_path=Path(tmp) / "profile.md"
        )
    pairs, cat, num, features = build_pair_dataset(rows)
    agency = pd.read_csv(_DEFAULT_CSV).groupby("incident_id")["source_agency"].first()
    pairs["agency"] = pairs["incident_id"].map(agency)

    fold = pairs["incident_id"].map(pd.read_csv(_FOLDS_PATH, index_col="incident_id")["fold"])
    if fold.isna().any():
        raise ValueError(f"{_FOLDS_PATH} does not cover every training report")

    scores: dict[str, list[float]] = {"XGBoost": [], "Logistic regression": []}
    for k in range(1, 6):
        train, test = pairs[fold != k], pairs[fold == k]
        y = train["y_fail_target"]
        encode = ColumnTransformer(
            [("cat", OneHotEncoder(handle_unknown="ignore"), cat), ("num", StandardScaler(), num)]
        )
        models = {
            "XGBoost": make_xgb_pipeline(cat, num, scale_pos_weight=(1 - y.mean()) / y.mean()),
            "Logistic regression": make_pipeline(encode, LogisticRegression(max_iter=5000)),
        }
        for name, model in models.items():
            proba = model.fit(train[features], y).predict_proba(test[features])[:, 1]
            scores[name].append(float(roc_auc_score(test["y_fail_target"], proba)))
    return pairs, scores


def main() -> None:
    pairs, scores = score_on_published_folds()
    saved = json.loads(_METADATA_PATH.read_text(encoding="utf-8"))["cv_scores"]["per_fold"]

    reports = pairs.groupby("agency")["incident_id"].nunique()
    print(f"{len(pairs)} training pairs from {reports.sum()} reports: {reports.to_dict()}")
    print("AUC, mean ± standard deviation over the five published folds:")
    for name, folds in {"XGBoost, saved": saved, **scores}.items():
        print(f"  {name:20s} {np.mean(folds):.3f} ± {np.std(folds):.3f}   {'  '.join(f'{a:.3f}' for a in folds)}")


if __name__ == "__main__":
    main()
