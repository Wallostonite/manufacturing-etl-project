"""Tests for Validator."""

import pytest
import pandas as pd

from src.validator import Validator


@pytest.fixture
def validation_config():
    return {"max_efficiency_pct": 100.0, "min_efficiency_pct": 0.0, "min_actual_units": 0}


def test_validate_clean_df_no_issues(sample_df, schema_config, validation_config):
    valid_df, invalid_df, report = Validator(schema_config, validation_config).validate(sample_df)
    assert report["invalid_rows"] == 0
    assert len(invalid_df) == 0


def test_validate_efficiency_above_100_flagged(schema_config, validation_config):
    df = pd.DataFrame({
        "run_id": ["1"], "run_date": ["2024-01-01"], "shift": ["Morning"], "operator": ["Op"],
        "planned_units": ["500"], "actual_units": ["480"], "defective_units": ["5"],
        "efficiency_pct": ["115.0"],  # over 100
        "downtime_mins": ["30.0"], "yield_pct": ["98.0"],
        "plant_name": ["P"], "plant_city": ["C"], "plant_country": ["USA"],
        "plant_type": ["Auto"], "plant_capacity": ["50000"], "employees_count": ["500"],
        "product_code": ["X"], "product_name": ["Y"], "product_category": ["Z"],
        "unit_cost": ["100.0"], "target_price": ["200.0"], "lead_time_days": ["7"],
        "total_checks": [None], "total_sampled": [None], "total_passed": [None],
        "total_failed": [None], "defect_rate_pct": [None],
        "primary_defect_type": [None], "primary_severity": [None],
        "equipment_name": ["E"], "equipment_type": ["CNC Machine"],
        "equipment_status": ["Operational"], "equipment_efficiency_pct": ["88.0"],
        "days_since_maintenance": [None],
    })
    _, _, report = Validator(schema_config, validation_config).validate(df)
    assert report["invalid_rows"] >= 1
    assert any("efficiency_pct" in i for i in report["issues"])


def test_validate_efficiency_below_0_flagged(schema_config, validation_config):
    df = pd.DataFrame({
        "run_id": ["1"], "run_date": ["2024-01-01"], "shift": ["Morning"], "operator": ["Op"],
        "planned_units": ["500"], "actual_units": ["480"], "defective_units": ["5"],
        "efficiency_pct": ["-12.0"],  # below 0
        "downtime_mins": ["30.0"], "yield_pct": ["98.0"],
        "plant_name": ["P"], "plant_city": ["C"], "plant_country": ["USA"],
        "plant_type": ["Auto"], "plant_capacity": ["50000"], "employees_count": ["500"],
        "product_code": ["X"], "product_name": ["Y"], "product_category": ["Z"],
        "unit_cost": ["100.0"], "target_price": ["200.0"], "lead_time_days": ["7"],
        "total_checks": [None], "total_sampled": [None], "total_passed": [None],
        "total_failed": [None], "defect_rate_pct": [None],
        "primary_defect_type": [None], "primary_severity": [None],
        "equipment_name": ["E"], "equipment_type": ["CNC Machine"],
        "equipment_status": ["Operational"], "equipment_efficiency_pct": ["88.0"],
        "days_since_maintenance": [None],
    })
    _, _, report = Validator(schema_config, validation_config).validate(df)
    assert any("below" in i.lower() or "< 0" in i for i in report["issues"])


def test_validate_defective_exceeds_actual_flagged(schema_config, validation_config):
    df = pd.DataFrame({
        "run_id": ["1"], "run_date": ["2024-01-01"], "shift": ["Morning"], "operator": ["Op"],
        "planned_units": ["500"], "actual_units": ["100"], "defective_units": ["200"],  # defective > actual
        "efficiency_pct": ["90.0"], "downtime_mins": ["30.0"], "yield_pct": ["98.0"],
        "plant_name": ["P"], "plant_city": ["C"], "plant_country": ["USA"],
        "plant_type": ["Auto"], "plant_capacity": ["50000"], "employees_count": ["500"],
        "product_code": ["X"], "product_name": ["Y"], "product_category": ["Z"],
        "unit_cost": ["100.0"], "target_price": ["200.0"], "lead_time_days": ["7"],
        "total_checks": [None], "total_sampled": [None], "total_passed": [None],
        "total_failed": [None], "defect_rate_pct": [None],
        "primary_defect_type": [None], "primary_severity": [None],
        "equipment_name": ["E"], "equipment_type": ["CNC Machine"],
        "equipment_status": ["Operational"], "equipment_efficiency_pct": ["88.0"],
        "days_since_maintenance": [None],
    })
    _, _, report = Validator(schema_config, validation_config).validate(df)
    assert any("defective_units" in i for i in report["issues"])


def test_validate_actual_units_zero_flagged(schema_config, validation_config):
    df = pd.DataFrame({
        "run_id": ["1"], "run_date": ["2024-01-01"], "shift": ["Morning"], "operator": ["Op"],
        "planned_units": ["500"], "actual_units": ["0"], "defective_units": ["0"],
        "efficiency_pct": ["90.0"], "downtime_mins": ["30.0"], "yield_pct": ["0.0"],
        "plant_name": ["P"], "plant_city": ["C"], "plant_country": ["USA"],
        "plant_type": ["Auto"], "plant_capacity": ["50000"], "employees_count": ["500"],
        "product_code": ["X"], "product_name": ["Y"], "product_category": ["Z"],
        "unit_cost": ["100.0"], "target_price": ["200.0"], "lead_time_days": ["7"],
        "total_checks": [None], "total_sampled": [None], "total_passed": [None],
        "total_failed": [None], "defect_rate_pct": [None],
        "primary_defect_type": [None], "primary_severity": [None],
        "equipment_name": ["E"], "equipment_type": ["CNC Machine"],
        "equipment_status": ["Operational"], "equipment_efficiency_pct": ["88.0"],
        "days_since_maintenance": [None],
    })
    _, _, report = Validator(schema_config, validation_config).validate(df)
    assert any("actual_units" in i for i in report["issues"])


def test_validate_optional_nulls_not_flagged(sample_df, schema_config, validation_config):
    """Optional columns (required: false) with null values must not be flagged."""
    df = sample_df.copy()
    df.loc[0, "efficiency_pct"] = None
    df.loc[1, "primary_defect_type"] = None
    df.loc[2, "days_since_maintenance"] = None
    _, _, report = Validator(schema_config, validation_config).validate(df)
    assert report["invalid_rows"] == 0


def test_validate_report_structure(sample_df, schema_config, validation_config):
    _, _, report = Validator(schema_config, validation_config).validate(sample_df)
    assert "total_rows" in report
    assert "valid_rows" in report
    assert "invalid_rows" in report
    assert "issues" in report
    assert report["total_rows"] == report["valid_rows"] + report["invalid_rows"]
