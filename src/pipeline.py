"""Pipeline orchestrator for the PrecisionCraft Manufacturing ETL pipeline."""

import logging
import logging.handlers
from pathlib import Path

from src.baseline import BaselineCalculator
from src.config_loader import ConfigLoader
from src.extractor import Extractor
from src.loader import Loader
from src.profiler import DataProfiler
from src.transformer import Transformer
from src.validator import Validator

logger = logging.getLogger(__name__)


class Pipeline:
    """Orchestrates the full ETL pipeline: Extract → Profile → Validate → Transform → Load → Baseline."""

    def __init__(self, pipeline_config_path: str, schema_config_path: str) -> None:
        loader = ConfigLoader()
        self._pipeline_config = loader.load_pipeline_config(pipeline_config_path)
        self._schema_config = loader.load_schema_config(schema_config_path)
        self._setup_logging()

    def _setup_logging(self) -> None:
        """Configure root logger with StreamHandler and FileHandler."""
        log_config = self._pipeline_config.get("logging", {})
        level_name = log_config.get("level", "INFO")
        fmt = log_config.get(
            "format", "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        level = getattr(logging, level_name.upper(), logging.INFO)

        root_logger = logging.getLogger()
        root_logger.setLevel(level)

        formatter = logging.Formatter(fmt)

        if not any(
            isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
            for h in root_logger.handlers
        ):
            stream_handler = logging.StreamHandler()
            stream_handler.setLevel(level)
            stream_handler.setFormatter(formatter)
            root_logger.addHandler(stream_handler)

        log_file = self._pipeline_config.get("paths", {}).get("log_file", "logs/pipeline.log")
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(log_path, mode="a")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    def run(self) -> None:
        """Execute the full ETL pipeline."""
        pipeline_name = self._pipeline_config.get("pipeline", {}).get("name", "ETL Pipeline")
        logger.info("=" * 60)
        logger.info("Starting pipeline: %s", pipeline_name)
        logger.info("=" * 60)

        # --- EXTRACT ---
        logger.info("--- Step: EXTRACT ---")
        extractor = Extractor(self._pipeline_config)
        raw_df = extractor.extract()
        logger.info("Extract complete: %d rows, %d columns", len(raw_df), len(raw_df.columns))

        # --- PROFILE ---
        logger.info("--- Step: PROFILE ---")
        validation_config = self._pipeline_config.get("validation", {})
        profiler = DataProfiler(self._pipeline_config, validation_config)
        profile_report = profiler.profile(raw_df)
        profiler_path = self._pipeline_config["paths"]["profiler_report"]
        profiler.save(profile_report, profiler_path)
        logger.info(
            "Profile complete: %d columns with nulls, %d domain violations",
            len(profile_report["null_counts"]),
            sum(profile_report["domain_violations"].values()),
        )

        # --- VALIDATE ---
        logger.info("--- Step: VALIDATE ---")
        validator = Validator(self._schema_config, validation_config)
        valid_df, invalid_df, report = validator.validate(raw_df)

        logger.info(
            "Validation report: total=%d, valid=%d, flagged=%d, issue_types=%d",
            report["total_rows"],
            report["valid_rows"],
            report["invalid_rows"],
            len(report["issues"]),
        )

        drop_invalid = validation_config.get("drop_invalid", False)
        if report["invalid_rows"] > 0:
            for issue in report["issues"]:
                logger.warning("Validation issue: %s", issue)

        if drop_invalid:
            df_to_transform = valid_df
            logger.info("drop_invalid=true: passing %d valid rows to Transformer", len(df_to_transform))
        else:
            df_to_transform = raw_df
            logger.info(
                "drop_invalid=false: passing ALL %d rows to Transformer for repair",
                len(df_to_transform),
            )

        # --- TRANSFORM ---
        logger.info("--- Step: TRANSFORM ---")
        transformer = Transformer(self._pipeline_config)
        transformed_df = transformer.transform(df_to_transform)
        logger.info("Transform complete: %d rows, %d columns", len(transformed_df), len(transformed_df.columns))

        # --- LOAD ---
        logger.info("--- Step: LOAD ---")
        output_loader = Loader(self._pipeline_config)
        output_loader.load(transformed_df)
        logger.info(
            "Load complete: %d rows written to '%s'",
            len(transformed_df),
            self._pipeline_config["paths"]["processed_data"],
        )

        # --- BASELINE ---
        logger.info("--- Step: BASELINE ---")
        baseline = BaselineCalculator()
        stats = baseline.compute(transformed_df)
        baseline_path = self._pipeline_config["paths"]["baseline_stats"]
        baseline.save(stats, baseline_path)
        logger.info("Baseline complete: stats saved to '%s'", baseline_path)

        logger.info("=" * 60)
        logger.info("Pipeline '%s' finished successfully.", pipeline_name)
        logger.info("=" * 60)
