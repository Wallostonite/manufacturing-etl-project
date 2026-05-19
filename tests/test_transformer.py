"""Tests for Transformer."""

import pytest
import pandas as pd

from src.transformer import Transformer


def test_run_date_parsed_to_datetime(sample_df, pipeline_config):
    result = Transformer(pipeline_config).transform(sample_df)
    assert pd.api.types.is_datetime64_any_dtype(result["run_date"])


def test_efficiency_pct_nulls_filled(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    assert result["efficiency_pct"].isna().sum() == 0


def test_efficiency_pct_clipped_at_100(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    assert result["efficiency_pct"].max() <= 100.0


def test_efficiency_pct_clipped_at_0(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    assert result["efficiency_pct"].min() >= 0.0


def test_downtime_mins_nulls_filled(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    assert result["downtime_mins"].isna().sum() == 0


def test_quality_check_nulls_filled_with_zero(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    for col in ["total_checks", "total_sampled", "total_passed", "total_failed", "defect_rate_pct"]:
        assert result[col].isna().sum() == 0
        assert (result[col] >= 0).all()


def test_primary_defect_type_nulls_filled(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    assert result["primary_defect_type"].isna().sum() == 0
    assert (result["primary_defect_type"] == "None").sum() > 0


def test_primary_severity_nulls_filled(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    assert result["primary_severity"].isna().sum() == 0


def test_days_since_maintenance_nulls_filled(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    assert result["days_since_maintenance"].isna().sum() == 0


def test_defective_units_capped_at_actual(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    over = result["defective_units"] > result["actual_units"]
    assert over.sum() == 0


def test_defect_rate_derived_column_added(sample_df, pipeline_config):
    result = Transformer(pipeline_config).transform(sample_df)
    assert "defect_rate" in result.columns
    assert result["defect_rate"].between(0.0, 100.0).all()


def test_defect_rate_correct_formula(sample_df, pipeline_config):
    result = Transformer(pipeline_config).transform(sample_df)
    expected = round(10 / 950 * 100, 4)
    assert abs(result.loc[0, "defect_rate"] - expected) < 0.001


def test_defect_rate_zero_when_actual_units_zero(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    zero_actual = result["actual_units"] == 0
    assert (result.loc[zero_actual, "defect_rate"] == 0.0).all()


def test_audit_columns_added(sample_df, pipeline_config):
    result = Transformer(pipeline_config).transform(sample_df)
    assert "_pipeline_version" in result.columns
    assert "_processed_at" in result.columns
    assert (result["_pipeline_version"] == "1.0.0").all()


def test_reset_index_after_transform(dirty_df, pipeline_config):
    result = Transformer(pipeline_config).transform(dirty_df)
    assert list(result.index) == list(range(len(result)))
