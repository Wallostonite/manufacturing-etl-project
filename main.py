"""Entry point for the PrecisionCraft Manufacturing ETL pipeline."""

import argparse

from src.pipeline import Pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="PrecisionCraft Manufacturing ETL Pipeline")
    parser.add_argument(
        "--pipeline-config",
        default="config/pipeline.yaml",
        help="Path to pipeline.yaml (default: config/pipeline.yaml)",
    )
    parser.add_argument(
        "--schema-config",
        default="config/schema.yaml",
        help="Path to schema.yaml (default: config/schema.yaml)",
    )
    args = parser.parse_args()

    pipeline = Pipeline(
        pipeline_config_path=args.pipeline_config,
        schema_config_path=args.schema_config,
    )
    pipeline.run()


if __name__ == "__main__":
    main()
