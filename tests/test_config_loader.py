"""Tests for ConfigLoader."""

import pytest
import yaml

from src.config_loader import ConfigLoader


def test_load_pipeline_config_success(tmp_path):
    cfg = {"pipeline": {"name": "test"}, "paths": {"raw_data": "data/raw/raw-data.csv"}}
    p = tmp_path / "pipeline.yaml"
    p.write_text(yaml.dump(cfg))
    result = ConfigLoader().load_pipeline_config(str(p))
    assert result["pipeline"]["name"] == "test"


def test_load_pipeline_config_file_not_found():
    with pytest.raises(FileNotFoundError):
        ConfigLoader().load_pipeline_config("nonexistent.yaml")


def test_load_pipeline_config_empty_file(tmp_path):
    p = tmp_path / "pipeline.yaml"
    p.write_text("")
    with pytest.raises(ValueError):
        ConfigLoader().load_pipeline_config(str(p))


def test_load_schema_config_success(tmp_path):
    cfg = {"columns": [{"name": "run_id", "type": "integer", "required": True}]}
    p = tmp_path / "schema.yaml"
    p.write_text(yaml.dump(cfg))
    result = ConfigLoader().load_schema_config(str(p))
    assert len(result["columns"]) == 1


def test_load_schema_config_missing_columns_key(tmp_path):
    p = tmp_path / "schema.yaml"
    p.write_text(yaml.dump({"other": "key"}))
    with pytest.raises(ValueError):
        ConfigLoader().load_schema_config(str(p))
