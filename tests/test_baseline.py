"""Tests for BaselineCalculator."""

import json
import pytest
import pandas as pd

from src.baseline import BaselineCalculator


@pytest.fixture
def numeric_df():
    return pd.DataFrame({
        "efficiency_pct": [80.0, 90.0, 85.0, 95.0],
        "downtime_mins": [30.0, 45.0, 20.0, 60.0],
        "defect_rate": [2.0, 4.0, 1.5, 3.0],
        "label": ["a", "b", "c", "d"],  # string column — must be excluded
    })


def test_compute_returns_dict(numeric_df):
    stats = BaselineCalculator().compute(numeric_df)
    assert isinstance(stats, dict)


def test_compute_excludes_string_columns(numeric_df):
    stats = BaselineCalculator().compute(numeric_df)
    assert "label" not in stats


def test_compute_includes_numeric_columns(numeric_df):
    stats = BaselineCalculator().compute(numeric_df)
    assert "efficiency_pct" in stats
    assert "downtime_mins" in stats
    assert "defect_rate" in stats


def test_compute_stat_keys(numeric_df):
    stats = BaselineCalculator().compute(numeric_df)
    for col_stats in stats.values():
        assert set(col_stats.keys()) == {"mean", "std", "min", "max"}


def test_compute_correct_values(numeric_df):
    stats = BaselineCalculator().compute(numeric_df)
    assert stats["efficiency_pct"]["min"] == 80.0
    assert stats["efficiency_pct"]["max"] == 95.0
    assert abs(stats["efficiency_pct"]["mean"] - 87.5) < 0.01


def test_save_creates_json(tmp_path, numeric_df):
    path = str(tmp_path / "baseline_stats.json")
    calc = BaselineCalculator()
    stats = calc.compute(numeric_df)
    calc.save(stats, path)
    with open(path) as f:
        loaded = json.load(f)
    assert "efficiency_pct" in loaded
