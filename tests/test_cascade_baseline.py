"""The README's and the dashboard's numbers for the cascading model: training reports, baseline, split."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts.cascade_baseline import (
    _FOLDS_PATH,
    _METADATA_PATH,
    score_on_published_folds,
)

README = Path("README.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def baseline():
    return score_on_published_folds()


def test_readme_gives_the_training_reports(baseline):
    pairs, _ = baseline
    assert len(pairs) == 813
    assert pairs.groupby("agency")["incident_id"].nunique().to_dict() == {"BSEE": 81, "CSB": 35}
    assert "116 federal accident reports: 81 from BSEE and 35 from the CSB" in README


def test_dashboard_registry_gives_the_training_reports(baseline):
    """The dashboard reads the frontend copy of the registry, so the two copies must agree."""
    pairs, _ = baseline
    registry = json.loads(Path("configs/denominators.json").read_text(encoding="utf-8"))
    assert registry == json.loads(Path("frontend/lib/denominators.json").read_text(encoding="utf-8"))
    value = {d["key"]: d["value"] for d in registry["denominators"]}
    assert value["m003_cascade_training_pair_rows"] == len(pairs)
    assert value["m003_cascade_training_incidents"] == pairs["incident_id"].nunique()


def test_readme_gives_the_baseline_score(baseline):
    _, scores = baseline
    auc = scores["Logistic regression"]
    assert np.mean(auc) == pytest.approx(0.768, abs=0.001)
    assert np.std(auc) == pytest.approx(0.099, abs=0.001)
    assert "| Logistic regression (baseline) | 0.768 ± 0.099 |" in README


def test_folds_file_holds_the_published_folds(baseline):
    """XGBoost scores on these folds match the saved ones; library versions move them a little."""
    _, scores = baseline
    saved = json.loads(_METADATA_PATH.read_text(encoding="utf-8"))["cv_scores"]["per_fold"]
    assert scores["XGBoost"] == pytest.approx(saved, abs=0.04)


def test_safety_study_is_not_in_the_folds_of_the_accidents_it_retells(baseline):
    """The limit stated in the README: the split keeps reports apart, not accidents."""
    pairs, _ = baseline
    fold = pd.read_csv(_FOLDS_PATH, index_col="incident_id")["fold"]
    retold = [
        "intercontinental-terminals-company-itc-tank-fire",
        "kmco-llc-fatal-fire-and-explosion-",
        "philadelphia-energy-solutions-pes-refinery-fire-and-explosions-",
    ]
    study = "csb-safety-study-remote-isolation-of-process-equipment"
    assert fold[study] not in set(fold[retold])
    assert pairs["incident_id"].isin([study, *retold]).sum() == 45
    assert "These four reports give 45 of the 813 training pairs" in README
