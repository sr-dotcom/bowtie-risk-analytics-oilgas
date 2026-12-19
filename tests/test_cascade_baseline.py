"""The README's numbers for the cascading model: training reports and baseline."""

import json
from pathlib import Path

import numpy as np
import pytest

from scripts.cascade_baseline import _METADATA_PATH, score_on_published_folds

README = Path("README.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def baseline():
    return score_on_published_folds()


def test_readme_gives_the_training_reports(baseline):
    pairs, _ = baseline
    assert len(pairs) == 813
    assert pairs.groupby("agency")["incident_id"].nunique().to_dict() == {"BSEE": 81, "CSB": 35}
    assert "116 federal accident reports: 81 from BSEE and 35 from the CSB" in README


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
