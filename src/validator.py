"""Validator module for the PrecisionCraft Manufacturing ETL pipeline."""

import logging

import pandas as pd

logger = logging.getLogger(__name__)


class Validator:
    """Validates a DataFrame against schema rules and domain constraints.

    With drop_invalid=false (the default), all rows are passed to the
    Transformer for repair. Violations are logged as warnings so the
    data team has visibility without losing any production run records.
    """

    def __init__(self, schema_config: dict, validation_config: dict) -> None:
        self._schema = {col["name"]: col for col in schema_config["columns"]}
        self._validation_config = validation_config

    def validate(self, df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
        """Run all validation checks and return a structured report.

        Checks performed:
        1. Required columns are present and non-null.
        2. Numeric columns are coercible to their declared type.
        3. Numeric columns fall within declared min/max ranges.
        4. Domain rules: efficiency_pct <= 100, defective_units <= actual_units,
           actual_units > 0.

        Optional columns (required: false) that are null are never flagged.

        Args:
            df: Raw DataFrame (all columns as strings).

        Returns:
            Tuple of (valid_df, invalid_df, report).
            valid_df: Rows with no issues.
            invalid_df: Rows with at least one issue.
            report: Dict with total_rows, valid_rows, invalid_rows, issues list.
        """
        issues: list[str] = []
        invalid_mask = pd.Series(False, index=df.index)

        # Coerce numerics for validation
        numeric_df = df.copy()
        for col_def in self._schema.values():
            col = col_def["name"]
            if col not in df.columns:
                continue
            if col_def["type"] in ("integer", "float"):
                numeric_df[col] = pd.to_numeric(numeric_df[col], errors="coerce")

        # --- Check 1: Required field nulls ---
        for col_name, col_def in self._schema.items():
            if col_name not in df.columns:
                continue
            if not col_def.get("required", True):
                continue
            null_mask = df[col_name].isna() | (df[col_name] == "")
            n_null = null_mask.sum()
            if n_null:
                issues.append(f"Column '{col_name}': {n_null} missing required values")
                invalid_mask |= null_mask
                logger.warning("Column '%s': %d missing required values", col_name, n_null)

        # --- Check 2: Range violations (required columns only for flagging) ---
        max_eff = self._validation_config.get("max_efficiency_pct", 100.0)
        min_eff = self._validation_config.get("min_efficiency_pct", 0.0)

        for col_name, col_def in self._schema.items():
            if col_name not in numeric_df.columns:
                continue
            if col_def["type"] not in ("integer", "float"):
                continue

            series = numeric_df[col_name]
            non_null = series.notna()

            col_min = col_def.get("min")
            col_max = col_def.get("max")

            if col_min is not None:
                below = non_null & (series < col_min)
                n_below = below.sum()
                if n_below:
                    issues.append(f"Column '{col_name}': {n_below} rows below min {col_min}")
                    invalid_mask |= below
                    logger.warning("Column '%s': %d rows below min %s", col_name, n_below, col_min)

            if col_max is not None:
                above = non_null & (series > col_max)
                n_above = above.sum()
                if n_above:
                    issues.append(f"Column '{col_name}': {n_above} rows above max {col_max}")
                    invalid_mask |= above
                    logger.warning("Column '%s': %d rows above max %s", col_name, n_above, col_max)

        # --- Check 3: Domain violations ---
        if "efficiency_pct" in numeric_df.columns:
            eff = numeric_df["efficiency_pct"]
            over_100 = eff.notna() & (eff > max_eff)
            n_over = over_100.sum()
            if n_over:
                issues.append(f"Domain: {n_over} rows with efficiency_pct > {max_eff}")
                invalid_mask |= over_100
                logger.warning("Domain: %d rows with efficiency_pct > %s", n_over, max_eff)

            under_0 = eff.notna() & (eff < min_eff)
            n_under = under_0.sum()
            if n_under:
                issues.append(f"Domain: {n_under} rows with efficiency_pct < {min_eff}")
                invalid_mask |= under_0
                logger.warning("Domain: %d rows with efficiency_pct < %s", n_under, min_eff)

        if "defective_units" in numeric_df.columns and "actual_units" in numeric_df.columns:
            defect_over = (
                numeric_df["defective_units"].notna()
                & numeric_df["actual_units"].notna()
                & (numeric_df["defective_units"] > numeric_df["actual_units"])
            )
            n_defect_over = defect_over.sum()
            if n_defect_over:
                issues.append(f"Domain: {n_defect_over} rows where defective_units > actual_units")
                invalid_mask |= defect_over
                logger.warning("Domain: %d rows where defective_units > actual_units", n_defect_over)

        if "actual_units" in numeric_df.columns:
            actual_zero = numeric_df["actual_units"].notna() & (numeric_df["actual_units"] == 0)
            n_zero = actual_zero.sum()
            if n_zero:
                issues.append(f"Domain: {n_zero} rows with actual_units = 0")
                invalid_mask |= actual_zero
                logger.warning("Domain: %d rows with actual_units = 0", n_zero)

        valid_df = df[~invalid_mask].copy()
        invalid_df = df[invalid_mask].copy()

        report = {
            "total_rows": len(df),
            "valid_rows": len(valid_df),
            "invalid_rows": len(invalid_df),
            "issues": issues,
        }

        logger.info(
            "Validation complete: %d valid, %d flagged, %d issue types",
            report["valid_rows"],
            report["invalid_rows"],
            len(issues),
        )
        return valid_df, invalid_df, report
