"""Extractor module for the PrecisionCraft Manufacturing ETL pipeline."""

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


class Extractor:
    """Reads raw CSV data into a DataFrame with all columns as strings."""

    def __init__(self, pipeline_config: dict) -> None:
        self._config = pipeline_config

    def extract(self) -> pd.DataFrame:
        """Read raw CSV from the configured path.

        All columns are loaded as strings to prevent silent pandas type
        inference. Type coercion is handled explicitly by the Transformer.

        Returns:
            Raw DataFrame with all columns as object dtype.

        Raises:
            FileNotFoundError: If the raw data file does not exist.
        """
        path = self._config["paths"]["raw_data"]
        file_path = Path(path)

        if not file_path.exists():
            raise FileNotFoundError(f"Raw data file not found: {path}")

        df = pd.read_csv(file_path, dtype=str)
        logger.info("Extracted %d rows and %d columns from '%s'", len(df), len(df.columns), path)
        return df
