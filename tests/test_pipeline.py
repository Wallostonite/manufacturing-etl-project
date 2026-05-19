"""End-to-end tests for Pipeline."""

import json
import pytest
import yaml
import pandas as pd

from src.pipeline import Pipeline


def _write_configs(tmp_path, pipeline_cfg, schema_cfg):
    p = tmp_path / "pipeline.yaml"
    s = tmp_path / "schema.yaml"
    p.write_text(yaml.dump(pipeline_cfg))
    s.write_text(yaml.dump(schema_cfg))
    return str(p), str(s)


def test_pipeline_runs_end_to_end(tmp_path, sample_df, pipeline_config, schema_config):
    csv_path = tmp_path / "raw-data.csv"
    sample_df.to_csv(csv_path, index=False)

    cfg = {
        **pipeline_config,
        "paths": {
            **pipeline_config["paths"],
            "raw_data": str(csv_path),
            "processed_data": str(tmp_path / "processed-data.csv"),
            "baseline_stats": str(tmp_path / "baseline_stats.json"),
            "profiler_report": str(tmp_path / "profiler_report.json"),
            "log_file": str(tmp_path / "pipeline.log"),
        },
    }
    p_path, s_path = _write_configs(tmp_path, cfg, schema_config)
    Pipeline(p_path, s_path).run()

    assert (tmp_path / "processed-data.csv").exists()
    assert (tmp_path / "baseline_stats.json").exists()
    assert (tmp_path / "profiler_report.json").exists()


def test_pipeline_output_row_count(tmp_path, sample_df, pipeline_config, schema_config):
    csv_path = tmp_path / "raw-data.csv"
    sample_df.to_csv(csv_path, index=False)

    cfg = {
        **pipeline_config,
        "paths": {
            **pipeline_config["paths"],
            "raw_data": str(csv_path),
            "processed_data": str(tmp_path / "processed-data.csv"),
            "baseline_stats": str(tmp_path / "baseline_stats.json"),
            "profiler_report": str(tmp_path / "profiler_report.json"),
            "log_file": str(tmp_path / "pipeline.log"),
        },
    }
    p_path, s_path = _write_configs(tmp_path, cfg, schema_config)
    Pipeline(p_path, s_path).run()

    result = pd.read_csv(tmp_path / "processed-data.csv")
    assert len(result) == 4


def test_pipeline_audit_columns_present(tmp_path, sample_df, pipeline_config, schema_config):
    csv_path = tmp_path / "raw-data.csv"
    sample_df.to_csv(csv_path, index=False)

    cfg = {
        **pipeline_config,
        "paths": {
            **pipeline_config["paths"],
            "raw_data": str(csv_path),
            "processed_data": str(tmp_path / "processed-data.csv"),
            "baseline_stats": str(tmp_path / "baseline_stats.json"),
            "profiler_report": str(tmp_path / "profiler_report.json"),
            "log_file": str(tmp_path / "pipeline.log"),
        },
    }
    p_path, s_path = _write_configs(tmp_path, cfg, schema_config)
    Pipeline(p_path, s_path).run()

    result = pd.read_csv(tmp_path / "processed-data.csv")
    assert "_pipeline_version" in result.columns
    assert "_processed_at" in result.columns


def test_pipeline_baseline_has_numeric_cols(tmp_path, sample_df, pipeline_config, schema_config):
    csv_path = tmp_path / "raw-data.csv"
    sample_df.to_csv(csv_path, index=False)

    cfg = {
        **pipeline_config,
        "paths": {
            **pipeline_config["paths"],
            "raw_data": str(csv_path),
            "processed_data": str(tmp_path / "processed-data.csv"),
            "baseline_stats": str(tmp_path / "baseline_stats.json"),
            "profiler_report": str(tmp_path / "profiler_report.json"),
            "log_file": str(tmp_path / "pipeline.log"),
        },
    }
    p_path, s_path = _write_configs(tmp_path, cfg, schema_config)
    Pipeline(p_path, s_path).run()

    with open(tmp_path / "baseline_stats.json") as f:
        stats = json.load(f)
    assert "efficiency_pct" in stats
    assert "defect_rate" in stats
