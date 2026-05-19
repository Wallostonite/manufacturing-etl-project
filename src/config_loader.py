"""Configuration loader for the PrecisionCraft Manufacturing ETL pipeline."""

import logging
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)


class ConfigLoader:
    """Loads and validates YAML configuration files."""

    def load_pipeline_config(self, path: str) -> dict:
        """Load pipeline.yaml.

        Args:
            path: Path to pipeline.yaml.

        Returns:
            Parsed configuration dictionary.

        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If the file is empty or not valid YAML.
        """
        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(f"Pipeline config not found: {path}")

        with config_path.open() as f:
            config = yaml.safe_load(f)

        if not config:
            raise ValueError(f"Pipeline config is empty: {path}")

        logger.debug("Loaded pipeline config from '%s'", path)
        return config

    def load_schema_config(self, path: str) -> dict:
        """Load schema.yaml.

        Args:
            path: Path to schema.yaml.

        Returns:
            Parsed schema dictionary.

        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If the file is empty or missing 'columns' key.
        """
        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(f"Schema config not found: {path}")

        with config_path.open() as f:
            config = yaml.safe_load(f)

        if not config or "columns" not in config:
            raise ValueError(f"Schema config missing 'columns' key: {path}")

        logger.debug("Loaded schema config from '%s' (%d columns)", path, len(config["columns"]))
        return config
