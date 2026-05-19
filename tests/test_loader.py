"""Tests for Loader."""

import pytest
import pandas as pd

from src.loader import Loader


def test_loader_writes_csv(tmp_path, sample_df, pipeline_config):
    out = tmp_path / "processed-data.csv"
    config = {**pipeline_config, "paths": {**pipeline_config["paths"], "processed_data": str(out)}}
    df = sample_df.copy()
    Loader(config).load(df)
    assert out.exists()


def test_loader_row_count(tmp_path, sample_df, pipeline_config):
    out = tmp_path / "processed-data.csv"
    config = {**pipeline_config, "paths": {**pipeline_config["paths"], "processed_data": str(out)}}
    Loader(config).load(sample_df)
    result = pd.read_csv(out)
    assert len(result) == 4


def test_loader_is_idempotent(tmp_path, sample_df, pipeline_config):
    out = tmp_path / "processed-data.csv"
    config = {**pipeline_config, "paths": {**pipeline_config["paths"], "processed_data": str(out)}}
    Loader(config).load(sample_df)
    Loader(config).load(sample_df)  # second write must not append
    result = pd.read_csv(out)
    assert len(result) == 4


def test_loader_creates_parent_dirs(tmp_path, sample_df, pipeline_config):
    out = tmp_path / "deep" / "nested" / "processed-data.csv"
    config = {**pipeline_config, "paths": {**pipeline_config["paths"], "processed_data": str(out)}}
    Loader(config).load(sample_df)
    assert out.exists()
