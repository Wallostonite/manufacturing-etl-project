"""Tests for Extractor."""

import pytest
import pandas as pd

from src.extractor import Extractor


EXPECTED_COLS = {
    "run_id", "run_date", "shift", "operator", "planned_units", "actual_units",
    "defective_units", "efficiency_pct", "downtime_mins", "yield_pct",
    "plant_name", "plant_city", "plant_country", "plant_type", "plant_capacity",
    "employees_count", "product_code", "product_name", "product_category",
    "unit_cost", "target_price", "lead_time_days", "total_checks", "total_sampled",
    "total_passed", "total_failed", "defect_rate_pct", "primary_defect_type",
    "primary_severity", "equipment_name", "equipment_type", "equipment_status",
    "equipment_efficiency_pct", "days_since_maintenance",
}


def test_extract_returns_dataframe(tmp_path, sample_df, pipeline_config):
    csv_path = tmp_path / "raw-data.csv"
    sample_df.to_csv(csv_path, index=False)
    config = {**pipeline_config, "paths": {**pipeline_config["paths"], "raw_data": str(csv_path)}}
    result = Extractor(config).extract()
    assert isinstance(result, pd.DataFrame)
    assert len(result) == 4


def test_extract_all_columns_as_strings(tmp_path, sample_df, pipeline_config):
    csv_path = tmp_path / "raw-data.csv"
    sample_df.to_csv(csv_path, index=False)
    config = {**pipeline_config, "paths": {**pipeline_config["paths"], "raw_data": str(csv_path)}}
    result = Extractor(config).extract()
    for col in result.columns:
        assert pd.api.types.is_string_dtype(result[col])


def test_extract_expected_columns(tmp_path, sample_df, pipeline_config):
    csv_path = tmp_path / "raw-data.csv"
    sample_df.to_csv(csv_path, index=False)
    config = {**pipeline_config, "paths": {**pipeline_config["paths"], "raw_data": str(csv_path)}}
    result = Extractor(config).extract()
    assert set(result.columns) == EXPECTED_COLS


def test_extract_file_not_found(pipeline_config):
    config = {**pipeline_config, "paths": {**pipeline_config["paths"], "raw_data": "no/such/file.csv"}}
    with pytest.raises(FileNotFoundError):
        Extractor(config).extract()
