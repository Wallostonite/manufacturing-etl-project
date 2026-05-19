"""Baseline statistics module for the PrecisionCraft Manufacturing ETL pipeline."""

import json
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


class BaselineCalculator:
    """Computes and saves baseline statistics for numeric columns."""

    def compute(self, df: pd.DataFrame) -> dict:
        """Compute mean, std, min, and max for all numeric columns.

        String, date, and audit columns are excluded automatically.

        Args:
            df: Transformed DataFrame.

        Returns:
            Dictionary of {column_name: {mean, std, min, max}}, rounded to 6dp.
        """
        numeric_cols = df.select_dtypes(include="number").columns.tolist()
        stats: dict = {}

        for col in numeric_cols:
            series = df[col].dropna()
            stats[col] = {
                "mean": round(float(series.mean()), 6),
                "std": round(float(series.std()), 6),
                "min": round(float(series.min()), 6),
                "max": round(float(series.max()), 6),
            }

        logger.info("Computed baseline stats for %d numeric columns", len(stats))
        return stats

    def save(self, stats: dict, path: str) -> None:
        """Save baseline statistics to a JSON file.

        Args:
            stats: Statistics dictionary from compute().
            path: Destination file path for the JSON output.
        """
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w") as f:
            json.dump(stats, f, indent=2)

        logger.info("Saved baseline stats to '%s'", path)
