"""Transformer module for the PrecisionCraft Manufacturing ETL pipeline."""

import logging
from datetime import datetime, timezone

import pandas as pd

logger = logging.getLogger(__name__)

DATE_COLUMNS = ["run_date"]

NUMERIC_COLUMNS = [
    "planned_units", "actual_units", "defective_units", "efficiency_pct",
    "downtime_mins", "yield_pct", "plant_capacity", "employees_count",
    "unit_cost", "target_price", "lead_time_days",
    "total_checks", "total_sampled", "total_passed", "total_failed",
    "defect_rate_pct", "equipment_efficiency_pct", "days_since_maintenance",
]

QUALITY_CHECK_COLUMNS = [
    "total_checks", "total_sampled", "total_passed", "total_failed", "defect_rate_pct",
]


class Transformer:
    """Applies all cleaning and enrichment steps to the raw DataFrame.

    Steps:
        1  Parse date columns to datetime.
        2  Coerce numeric columns with pd.to_numeric (errors='coerce').
        3a Fill efficiency_pct nulls with column median.
        3b Fill downtime_mins nulls with column median.
        3c Fill quality-check column nulls with 0.0 (no check = zero activity).
        3d Fill primary_defect_type nulls with 'None'.
        3e Fill primary_severity nulls with 'None'.
        3f Fill days_since_maintenance per equipment_type median; fallback to 0.0.
        4a Clip efficiency_pct to [0.0, 100.0].
        4b Cap defective_units at actual_units where defective_units > actual_units.
        5  Add derived column: defect_rate.
        6  Add audit columns: _pipeline_version, _processed_at.
        7  Reset index.
    """

    def __init__(self, pipeline_config: dict) -> None:
        self._config = pipeline_config

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        transform_cfg = self._config.get("transformation", {})
        pipeline_version = self._config.get("pipeline", {}).get("version", "1.0.0")
        clip_cfg = transform_cfg.get("clip_efficiency_pct", {})

        # Step 1: Parse date columns
        for col in DATE_COLUMNS:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")
        logger.info("Step 1: Parsed %d date column(s)", len([c for c in DATE_COLUMNS if c in df.columns]))

        # Step 2: Coerce numeric columns
        for col in NUMERIC_COLUMNS:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        logger.info("Step 2: Coerced %d numeric column(s)", len([c for c in NUMERIC_COLUMNS if c in df.columns]))

        # Step 3a: Fill efficiency_pct nulls with median
        if "efficiency_pct" in df.columns:
            median_eff = df["efficiency_pct"].median()
            n_null = df["efficiency_pct"].isna().sum()
            df["efficiency_pct"] = df["efficiency_pct"].fillna(median_eff)
            logger.info("Step 3a: Filled %d null 'efficiency_pct' values with median (%.2f)", n_null, median_eff)

        # Step 3b: Fill downtime_mins nulls with median
        if "downtime_mins" in df.columns:
            median_dt = df["downtime_mins"].median()
            n_null = df["downtime_mins"].isna().sum()
            df["downtime_mins"] = df["downtime_mins"].fillna(median_dt)
            logger.info("Step 3b: Filled %d null 'downtime_mins' values with median (%.2f)", n_null, median_dt)

        # Step 3c: Fill quality-check column nulls with 0.0
        fill_qc = transform_cfg.get("fill_quality_check_nulls", 0.0)
        for col in QUALITY_CHECK_COLUMNS:
            if col in df.columns:
                n_null = df[col].isna().sum()
                df[col] = df[col].fillna(fill_qc)
                if n_null:
                    logger.info("Step 3c: Filled %d null '%s' values with %.1f", n_null, col, fill_qc)

        # Step 3d: Fill primary_defect_type nulls
        fill_defect = transform_cfg.get("fill_primary_defect_type_nulls", "None")
        if "primary_defect_type" in df.columns:
            n_null = df["primary_defect_type"].isna().sum()
            df["primary_defect_type"] = df["primary_defect_type"].fillna(fill_defect)
            logger.info("Step 3d: Filled %d null 'primary_defect_type' values with '%s'", n_null, fill_defect)

        # Step 3e: Fill primary_severity nulls
        fill_sev = transform_cfg.get("fill_primary_severity_nulls", "None")
        if "primary_severity" in df.columns:
            n_null = df["primary_severity"].isna().sum()
            df["primary_severity"] = df["primary_severity"].fillna(fill_sev)
            logger.info("Step 3e: Filled %d null 'primary_severity' values with '%s'", n_null, fill_sev)

        # Step 3f: Fill days_since_maintenance per equipment_type median, fallback 0.0
        if "days_since_maintenance" in df.columns and "equipment_type" in df.columns:
            n_null_before = df["days_since_maintenance"].isna().sum()
            type_medians = df.groupby("equipment_type")["days_since_maintenance"].transform("median")
            df["days_since_maintenance"] = df["days_since_maintenance"].fillna(type_medians).fillna(0.0)
            n_null_after = df["days_since_maintenance"].isna().sum()
            filled = n_null_before - n_null_after
            logger.info(
                "Step 3f: Filled %d null 'days_since_maintenance' values (per equipment_type median, fallback 0.0)",
                filled,
            )

        # Step 4a: Clip efficiency_pct to [lower, upper]
        if "efficiency_pct" in df.columns:
            lower = clip_cfg.get("lower", 0.0)
            upper = clip_cfg.get("upper", 100.0)
            n_clipped = ((df["efficiency_pct"] < lower) | (df["efficiency_pct"] > upper)).sum()
            df["efficiency_pct"] = df["efficiency_pct"].clip(lower=lower, upper=upper)
            logger.info("Step 4a: Clipped 'efficiency_pct' to [%.1f, %.1f] — %d values adjusted", lower, upper, n_clipped)

        # Step 4b: Cap defective_units at actual_units
        if "defective_units" in df.columns and "actual_units" in df.columns:
            over_mask = df["defective_units"] > df["actual_units"]
            n_capped = over_mask.sum()
            df.loc[over_mask, "defective_units"] = df.loc[over_mask, "actual_units"]
            logger.info("Step 4b: Capped 'defective_units' at 'actual_units' for %d rows", n_capped)

        # Step 5: Derived column — defect_rate
        if transform_cfg.get("derived_columns", {}).get("defect_rate", True):
            if "defective_units" in df.columns and "actual_units" in df.columns:
                safe_actual = df["actual_units"].where(df["actual_units"] > 0)
                df["defect_rate"] = (
                    (df["defective_units"] / safe_actual * 100)
                    .clip(lower=0.0, upper=100.0)
                    .round(4)
                    .fillna(0.0)
                )
                logger.info("Step 5: Added derived column 'defect_rate'")

        # Step 6: Audit columns
        if transform_cfg.get("audit_columns", {}).get("_pipeline_version", True):
            df["_pipeline_version"] = pipeline_version
            logger.info("Step 6: Added audit column '_pipeline_version' = '%s'", pipeline_version)

        if transform_cfg.get("audit_columns", {}).get("_processed_at", True):
            df["_processed_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            logger.info("Step 6: Added audit column '_processed_at'")

        # Step 7: Reset index
        df = df.reset_index(drop=True)
        logger.info("Step 7: Reset index")

        return df
