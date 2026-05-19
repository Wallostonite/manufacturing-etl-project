"""Loader module for the PrecisionCraft Manufacturing ETL pipeline."""

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


class Loader:
    """Writes the transformed DataFrame to a CSV file.

    Always overwrites the output file, making every pipeline run idempotent.
    """

    def __init__(self, pipeline_config: dict) -> None:
        self._config = pipeline_config

    def load(self, df: pd.DataFrame) -> None:
        """Write DataFrame to the configured output path.

        Creates parent directories as needed.

        Args:
            df: Transformed DataFrame to write.
        """
        path = self._config["paths"]["processed_data"]
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        df.to_csv(output_path, index=False)
        logger.info("Loaded %d rows to '%s'", len(df), path)
