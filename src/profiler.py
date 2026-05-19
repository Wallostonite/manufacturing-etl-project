"""Data profiler for the PrecisionCraft Manufacturing ETL pipeline.

Generates a quality report on the raw DataFrame before any cleaning occurs.
The report captures null counts, outlier counts, and domain-rule violations
so the data team has a pre-cleaning snapshot for drift detection.
"""

import json
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

NUMERIC_COLUMNS = [
    "efficiency_pct", "downtime_mins", "planned_units", "actual_units",
    "defective_units", "yield_pct", "equipment_efficiency_pct",
    "total_checks", "total_sampled", "total_passed", "total_failed",
    "defect_rate_pct", "days_since_maintenance",
]


class DataProfiler:
    """Profiles a raw DataFrame and returns a quality report dictionary."""

    def __init__(self, pipeline_config: dict, validation_config: dict) -> None:
        self._pipeline_config = pipeline_config
        self._validation_config = validation_config

    def profile(self, df: pd.DataFrame) -> dict:
        """Generate a quality report for the raw DataFrame.

        Args:
            df: Raw DataFrame (all columns as strings from Extractor).

        Returns:
            Dictionary with null_counts, outlier_counts, and domain_violations.
        """
        report: dict = {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "null_counts": {},
            "outlier_counts": {},
            "domain_violations": {},
        }

        # Null counts per column
        for col in df.columns:
            null_n = df[col].isna().sum() + (df[col] == "").sum()
            if null_n > 0:
                report["null_counts"][col] = int(null_n)

        logger.info(
            "Profiler: %d columns have nulls (total null cells: %d)",
            len(report["null_counts"]),
            sum(report["null_counts"].values()),
        )

        # Coerce numerics for outlier/violation checks
        numeric_df = df.copy()
        for col in NUMERIC_COLUMNS:
            if col in numeric_df.columns:
                numeric_df[col] = pd.to_numeric(numeric_df[col], errors="coerce")

        # Outlier counts (values outside schema min/max)
        max_eff = self._validation_config.get("max_efficiency_pct", 100.0)
        min_eff = self._validation_config.get("min_efficiency_pct", 0.0)

        if "efficiency_pct" in numeric_df.columns:
            above = int((numeric_df["efficiency_pct"] > max_eff).sum())
            below = int((numeric_df["efficiency_pct"] < min_eff).sum())
            if above:
                report["outlier_counts"]["efficiency_pct_above_100"] = above
            if below:
                report["outlier_counts"]["efficiency_pct_below_0"] = below

        if "defect_rate_pct" in numeric_df.columns:
            above_100 = int((numeric_df["defect_rate_pct"] > 100).sum())
            if above_100:
                report["outlier_counts"]["defect_rate_pct_above_100"] = above_100

        # Domain violations
        if "efficiency_pct" in numeric_df.columns and "actual_units" in numeric_df.columns and "defective_units" in numeric_df.columns:
            eff_over = int((numeric_df["efficiency_pct"] > max_eff).sum())
            defect_over = int(
                (numeric_df["defective_units"] > numeric_df["actual_units"]).sum()
            )
            actual_zero = int((numeric_df["actual_units"] == 0).sum())

            if eff_over:
                report["domain_violations"]["efficiency_pct_exceeds_100"] = eff_over
            if defect_over:
                report["domain_violations"]["defective_units_exceeds_actual"] = defect_over
            if actual_zero:
                report["domain_violations"]["actual_units_is_zero"] = actual_zero

        total_violations = sum(report["domain_violations"].values())
        logger.info(
            "Profiler: %d domain violations across %d categories",
            total_violations,
            len(report["domain_violations"]),
        )

        return report

    def save(self, report: dict, path: str) -> None:
        """Save the profiler report to a JSON file.

        Args:
            report: Report dictionary from profile().
            path: Destination file path.
        """
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w") as f:
            json.dump(report, f, indent=2)

        logger.info("Profiler report saved to '%s'", path)
