"""Tests for DataProfiler."""

import json
import pytest
import pandas as pd

from src.profiler import DataProfiler


@pytest.fixture
def validation_config():
    return {"max_efficiency_pct": 100.0, "min_efficiency_pct": 0.0}


def test_profile_returns_dict(sample_df, pipeline_config, validation_config):
    report = DataProfiler(pipeline_config, validation_config).profile(sample_df)
    assert isinstance(report, dict)
    assert "total_rows" in report
    assert "null_counts" in report
    assert "domain_violations" in report


def test_profile_total_rows(sample_df, pipeline_config, validation_config):
    report = DataProfiler(pipeline_config, validation_config).profile(sample_df)
    assert report["total_rows"] == 4


def test_profile_detects_efficiency_over_100(pipeline_config, validation_config):
    df = pd.DataFrame({
        "efficiency_pct": ["110.0", "95.0", "88.0"],
        "actual_units": ["100", "200", "150"],
        "defective_units": ["5", "10", "8"],
    })
    report = DataProfiler(pipeline_config, validation_config).profile(df)
    assert report["domain_violations"].get("efficiency_pct_exceeds_100", 0) == 1


def test_profile_detects_defective_exceeds_actual(pipeline_config, validation_config):
    df = pd.DataFrame({
        "efficiency_pct": ["90.0", "85.0"],
        "actual_units": ["100", "50"],
        "defective_units": ["5", "60"],  # row 2: defective > actual
    })
    report = DataProfiler(pipeline_config, validation_config).profile(df)
    assert report["domain_violations"].get("defective_units_exceeds_actual", 0) == 1


def test_profile_detects_null_columns(pipeline_config, validation_config):
    df = pd.DataFrame({
        "efficiency_pct": [None, "90.0"],
        "actual_units": ["100", "200"],
        "defective_units": ["5", "10"],
    })
    report = DataProfiler(pipeline_config, validation_config).profile(df)
    assert "efficiency_pct" in report["null_counts"]
    assert report["null_counts"]["efficiency_pct"] == 1


def test_profile_saves_json(tmp_path, sample_df, pipeline_config, validation_config):
    report_path = str(tmp_path / "profiler_report.json")
    profiler = DataProfiler(pipeline_config, validation_config)
    report = profiler.profile(sample_df)
    profiler.save(report, report_path)
    with open(report_path) as f:
        loaded = json.load(f)
    assert loaded["total_rows"] == 4
