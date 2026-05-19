# PrecisionCraft Manufacturing ETL Pipeline

A production-grade ETL pipeline for ingesting and cleaning manufacturing production run, quality inspection, and equipment data at scale. Built for PrecisionCraft Industries — configuration-driven, idempotent, fully logged, profiled before cleaning, and tested.

---

## Overview

PrecisionCraft Industries receives a daily extract from plant control systems containing production run metrics, quality inspection results, and equipment telemetry across eight countries. Raw exports arrive with well-known quality issues: null efficiency and downtime readings, quality check columns absent for nearly half of runs, impossible efficiency values above 100% and below 0%, defective unit counts that exceed actual output, and a maintenance recency column that is entirely unpopulated.

This pipeline extracts the raw CSV, profiles it for a pre-cleaning quality snapshot, validates it against a declarative schema, repairs all data quality issues in the Transform step, enriches the dataset with a computed defect rate and pipeline audit trail, and writes clean output alongside baseline statistics for downstream drift detection.

---

## Architecture

```
raw-data.csv
     │
     ▼
 Extractor       reads CSV → DataFrame (all columns as strings)
     │
     ▼
 DataProfiler    pre-cleaning quality report: null counts, outlier counts,
                 domain violations → profiler_report.json
     │
     ▼
 Validator       schema checks (types, required fields, value ranges,
                 domain rules) — issues logged as warnings, all rows
                 passed to Transformer (drop_invalid: false)
     │
     ▼
 Transformer     fills nulls, clips impossible values, caps defective units,
                 adds derived column (defect_rate) and audit trail
     │
     ▼
 Loader          writes processed-data.csv (idempotent overwrite)
     │
     ▼
 BaselineCalc    mean/std/min/max per numeric column → baseline_stats.json
```

`drop_invalid: false` — the pipeline repairs qualifying records rather than discarding them. Validation issues are logged as warnings so the data team has full visibility.

---

## Project Structure

```
.
├── config/
│   ├── pipeline.yaml        # runtime settings: paths, thresholds, fill strategies, logging
│   └── schema.yaml          # column definitions: types, required flag, min/max ranges
├── data/
│   ├── raw/
│   │   └── raw-data.csv
│   ├── processed/
│   │   └── processed-data.csv
│   └── baseline/
│       ├── baseline_stats.json
│       └── profiler_report.json
├── logs/
│   └── pipeline.log
├── src/
│   ├── config_loader.py
│   ├── extractor.py
│   ├── profiler.py
│   ├── validator.py
│   ├── transformer.py
│   ├── loader.py
│   ├── baseline.py
│   └── pipeline.py
├── tests/
│   ├── conftest.py
│   ├── test_config_loader.py
│   ├── test_extractor.py
│   ├── test_profiler.py
│   ├── test_validator.py
│   ├── test_transformer.py
│   ├── test_loader.py
│   ├── test_baseline.py
│   └── test_pipeline.py
├── .github/
│   └── workflows/
│       └── ci.yml
├── main.py
├── run.py
├── requirements.txt
└── pyproject.toml
```

---

## Schema

The pipeline processes 34 source columns plus 3 columns added during transformation:

| Domain         | Columns                                                                                                                                                           |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Production Run | `run_id`, `run_date`, `shift`, `operator`, `planned_units`, `actual_units`, `defective_units`, `efficiency_pct`, `downtime_mins`, `yield_pct` |
| Plant          | `plant_name`, `plant_city`, `plant_country`, `plant_type`, `plant_capacity`, `employees_count`                                                        |
| Product        | `product_code`, `product_name`, `product_category`, `unit_cost`, `target_price`, `lead_time_days`                                                     |
| Quality        | `total_checks`, `total_sampled`, `total_passed`, `total_failed`, `defect_rate_pct`, `primary_defect_type`, `primary_severity`                       |
| Equipment      | `equipment_name`, `equipment_type`, `equipment_status`, `equipment_efficiency_pct`, `days_since_maintenance`                                            |
| Derived        | `defect_rate`                                                                                                                                                   |
| Audit          | `_pipeline_version`, `_processed_at`                                                                                                                          |

---

## Data Quality Rules

| Issue                                                           | Detection                          | Fix                                                        |
| --------------------------------------------------------------- | ---------------------------------- | ---------------------------------------------------------- |
| 1,910 null `efficiency_pct` values                            | Validator optional-null check      | Filled with column median (79.91)                          |
| 6 rows `efficiency_pct` out of range (4 above 100, 2 below 0) | Validator range check              | Clipped to [0.0, 100.0]                                    |
| 3,073 null `downtime_mins` values                             | Validator optional-null check      | Filled with column median (59.00)                          |
| 17,997 nulls across quality check columns (46.8% of runs)       | Validator optional-null check      | Filled with 0.0 (no check performed = zero activity)       |
| 20,732 null `primary_defect_type` values                      | Validator optional-null check      | Filled with `"None"`                                     |
| 25,068 null `primary_severity` values                         | Validator optional-null check      | Filled with `"None"`                                     |
| 38,430 null `days_since_maintenance` values (100% null)       | Profiler reports fully-null column | Filled with per-`equipment_type` median; fallback to 0.0 |
| 3 rows `defective_units > actual_units`                       | Validator domain check             | `defective_units` capped at `actual_units`             |
| 1 row `actual_units = 0`                                      | Validator domain check             | Flagged as warning; row retained and repaired              |

---

## Derived Columns

| Column          | Formula                                                                                                     |
| --------------- | ----------------------------------------------------------------------------------------------------------- |
| `defect_rate` | `defective_units / actual_units × 100` — clipped 0–100, rounded to 4dp; 0.0 where `actual_units = 0` |

---

## Audit Trail

Every output row carries two pipeline audit columns:

| Column                | Value                                                             |
| --------------------- | ----------------------------------------------------------------- |
| `_pipeline_version` | Pipeline version string from `pipeline.yaml` (e.g. `"1.0.0"`) |
| `_processed_at`     | UTC timestamp of the pipeline run (ISO 8601)                      |

---

## Getting Started

**Requirements:** Python 3.11+

```bash
git clone <repo-url>
cd manufacturing-etl-project
pip install -r requirements.txt
```

Run the pipeline:

```bash
python run.py
# or
python main.py
```

Override config paths if needed:

```bash
python main.py --pipeline-config config/pipeline.yaml --schema-config config/schema.yaml
```

---

## Configuration

### `config/pipeline.yaml`

```yaml
pipeline:
  name: precisioncraft-manufacturing-etl
  version: "1.0.0"

validation:
  drop_invalid: false
  max_efficiency_pct: 100.0
  min_efficiency_pct: 0.0

transformation:
  fill_efficiency_nulls_strategy: median
  fill_downtime_nulls_strategy: median
  fill_quality_check_nulls: 0.0
  fill_primary_defect_type_nulls: "None"
  fill_primary_severity_nulls: "None"
  fill_days_since_maintenance_strategy: equipment_type_median
  clip_efficiency_pct:
    lower: 0.0
    upper: 100.0
  derived_columns:
    defect_rate: true
  audit_columns:
    _pipeline_version: true
    _processed_at: true
```

---

## Outputs

### `data/processed/processed-data.csv`

Clean, enriched production run records — 38,430 rows, 37 columns. The pipeline always overwrites this file on every run.

### `data/baseline/profiler_report.json`

Pre-cleaning quality snapshot: null counts per column, outlier counts, and domain violation counts on the raw extract. Captured before any repair occurs.

### `data/baseline/baseline_stats.json`

Summary statistics (mean, std, min, max) for all 19 numeric columns in the cleaned output. Used by downstream drift detection to compare future runs against this baseline.

---

## Logging

Structured log lines written to stdout and `logs/pipeline.log`:

```
2026-05-19 18:25:02 | INFO    | src.pipeline   | Starting pipeline: precisioncraft-manufacturing-etl
2026-05-19 18:25:02 | INFO    | src.extractor  | Extracted 38430 rows and 34 columns from 'data/raw/raw-data.csv'
2026-05-19 18:25:02 | INFO    | src.profiler   | Profiler: 10 columns have nulls (total null cells: 179198)
2026-05-19 18:25:02 | INFO    | src.profiler   | Profiler: 8 domain violations across 3 categories
2026-05-19 18:25:02 | WARNING | src.validator  | Column 'efficiency_pct': 4 rows above max 100.0
2026-05-19 18:25:02 | WARNING | src.validator  | Domain: 3 rows where defective_units > actual_units
2026-05-19 18:25:02 | INFO    | src.transformer| Step 3a: Filled 1910 null 'efficiency_pct' values with median (79.91)
2026-05-19 18:25:02 | INFO    | src.transformer| Step 3f: Filled 38430 null 'days_since_maintenance' values (per equipment_type median, fallback 0.0)
2026-05-19 18:25:02 | INFO    | src.transformer| Step 4a: Clipped 'efficiency_pct' to [0.0, 100.0] — 6 values adjusted
2026-05-19 18:25:02 | INFO    | src.transformer| Step 4b: Capped 'defective_units' at 'actual_units' for 3 rows
2026-05-19 18:25:02 | INFO    | src.loader     | Loaded 38430 rows to 'data/processed/processed-data.csv'
2026-05-19 18:25:02 | INFO    | src.baseline   | Computed baseline stats for 19 numeric columns
2026-05-19 18:25:02 | INFO    | src.pipeline   | Pipeline 'precisioncraft-manufacturing-etl' finished successfully.
```

---

## Tests

```bash
pytest tests/ -v
```

51 tests across 8 modules covering config loading, extraction, pre-cleaning profiling, validation edge cases, all transformation repairs, loader idempotency, baseline calculation, and end-to-end pipeline execution.

---

## CI

GitHub Actions runs the full test suite on every push and pull request. See [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

---

## License

MIT
