"""Shared fixtures for PrecisionCraft Manufacturing ETL test suite."""

import pytest
import pandas as pd

#code for fixtures providing sample configurations and dataframes for testing the ETL pipeline
@pytest.fixture
def pipeline_config(tmp_path):
    return {
        "pipeline": {"name": "test-pipeline", "version": "1.0.0"},
        "paths": {
            "raw_data": str(tmp_path / "raw-data.csv"),
            "processed_data": str(tmp_path / "processed-data.csv"),
            "baseline_stats": str(tmp_path / "baseline_stats.json"),
            "profiler_report": str(tmp_path / "profiler_report.json"),
            "log_file": str(tmp_path / "pipeline.log"),
        },
        "logging": {"level": "INFO"},
        "validation": {
            "drop_invalid": False,
            "max_efficiency_pct": 100.0,
            "min_efficiency_pct": 0.0,
            "min_actual_units": 0,
        },
        "transformation": {
            "fill_efficiency_nulls_strategy": "median",
            "fill_downtime_nulls_strategy": "median",
            "fill_quality_check_nulls": 0.0,
            "fill_primary_defect_type_nulls": "None",
            "fill_primary_severity_nulls": "None",
            "fill_days_since_maintenance_strategy": "equipment_type_median",
            "clip_efficiency_pct": {"lower": 0.0, "upper": 100.0},
            "derived_columns": {"defect_rate": True},
            "audit_columns": {"_pipeline_version": True, "_processed_at": True},
        },
    }


@pytest.fixture
def schema_config():
    return {
        "columns": [
            {"name": "run_id", "type": "integer", "required": True},
            {"name": "run_date", "type": "date", "required": True},
            {"name": "shift", "type": "string", "required": True},
            {"name": "operator", "type": "string", "required": True},
            {"name": "planned_units", "type": "integer", "required": True, "min": 1},
            {"name": "actual_units", "type": "integer", "required": True, "min": 0},
            {"name": "defective_units", "type": "integer", "required": True, "min": 0},
            {"name": "efficiency_pct", "type": "float", "required": False, "min": 0.0, "max": 100.0},
            {"name": "downtime_mins", "type": "float", "required": False, "min": 0.0},
            {"name": "yield_pct", "type": "float", "required": True, "min": 0.0, "max": 100.0},
            {"name": "plant_name", "type": "string", "required": True},
            {"name": "plant_city", "type": "string", "required": True},
            {"name": "plant_country", "type": "string", "required": True},
            {"name": "plant_type", "type": "string", "required": True},
            {"name": "plant_capacity", "type": "integer", "required": True, "min": 1},
            {"name": "employees_count", "type": "integer", "required": True, "min": 1},
            {"name": "product_code", "type": "string", "required": True},
            {"name": "product_name", "type": "string", "required": True},
            {"name": "product_category", "type": "string", "required": True},
            {"name": "unit_cost", "type": "float", "required": True, "min": 0.01},
            {"name": "target_price", "type": "float", "required": True, "min": 0.01},
            {"name": "lead_time_days", "type": "integer", "required": True, "min": 1},
            {"name": "total_checks", "type": "float", "required": False, "min": 0.0},
            {"name": "total_sampled", "type": "float", "required": False, "min": 0.0},
            {"name": "total_passed", "type": "float", "required": False, "min": 0.0},
            {"name": "total_failed", "type": "float", "required": False, "min": 0.0},
            {"name": "defect_rate_pct", "type": "float", "required": False, "min": 0.0, "max": 100.0},
            {"name": "primary_defect_type", "type": "string", "required": False},
            {"name": "primary_severity", "type": "string", "required": False},
            {"name": "equipment_name", "type": "string", "required": True},
            {"name": "equipment_type", "type": "string", "required": True},
            {"name": "equipment_status", "type": "string", "required": True},
            {"name": "equipment_efficiency_pct", "type": "float", "required": True, "min": 0.0, "max": 100.0},
            {"name": "days_since_maintenance", "type": "float", "required": False, "min": 0.0},
        ]
    }


@pytest.fixture
def sample_df():
    """Clean 4-row DataFrame representing valid production runs (all strings, as Extractor produces)."""
    return pd.DataFrame({
        "run_id": ["1001", "1002", "1003", "1004"],
        "run_date": ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04"],
        "shift": ["Morning", "Afternoon", "Night", "Morning"],
        "operator": ["Operator-01", "Operator-02", "Operator-03", "Operator-04"],
        "planned_units": ["1000", "900", "800", "1100"],
        "actual_units": ["950", "860", "780", "1050"],
        "defective_units": ["10", "20", "5", "15"],
        "efficiency_pct": ["95.0", "88.0", "92.0", "87.5"],
        "downtime_mins": ["30.0", "45.0", "20.0", "60.0"],
        "yield_pct": ["98.9", "97.7", "99.4", "98.6"],
        "plant_name": ["Detroit Auto Plant"] * 4,
        "plant_city": ["Detroit"] * 4,
        "plant_country": ["USA"] * 4,
        "plant_type": ["Automotive"] * 4,
        "plant_capacity": ["50000"] * 4,
        "employees_count": ["2500"] * 4,
        "product_code": ["MFG001", "MFG002", "MFG003", "MFG004"],
        "product_name": ["Component A", "Component B", "Component C", "Component D"],
        "product_category": ["Consumer Goods"] * 4,
        "unit_cost": ["500.00", "600.00", "550.00", "700.00"],
        "target_price": ["900.00", "1100.00", "1000.00", "1300.00"],
        "lead_time_days": ["14", "21", "10", "28"],
        "total_checks": ["5.0", "3.0", "4.0", "6.0"],
        "total_sampled": ["50.0", "30.0", "40.0", "60.0"],
        "total_passed": ["48.0", "28.0", "39.0", "57.0"],
        "total_failed": ["2.0", "2.0", "1.0", "3.0"],
        "defect_rate_pct": ["4.0", "6.7", "2.5", "5.0"],
        "primary_defect_type": ["Weight Out of Spec", "Electrical Fault", "Surface Defect", "Weight Out of Spec"],
        "primary_severity": ["Minor", "Major", "Minor", "Minor"],
        "equipment_name": ["CNC-001", "CNC-002", "Robot-001", "CNC-003"],
        "equipment_type": ["CNC Machine", "CNC Machine", "Welding Robot", "CNC Machine"],
        "equipment_status": ["Operational"] * 4,
        "equipment_efficiency_pct": ["90.0", "85.0", "88.0", "92.0"],
        "days_since_maintenance": ["30.0", "15.0", "45.0", "10.0"],
    })


@pytest.fixture
def dirty_df():
    """6-row DataFrame with known data quality issues for transformation tests."""
    return pd.DataFrame({
        "run_id": ["2001", "2002", "2003", "2004", "2005", "2006"],
        "run_date": ["2024-02-01", "2024-02-02", "2024-02-03", "2024-02-04", "2024-02-05", "2024-02-06"],
        "shift": ["Morning", "Night", "Afternoon", "Morning", "Night", "Afternoon"],
        "operator": ["Op-A", "Op-B", "Op-C", "Op-D", "Op-E", "Op-F"],
        "planned_units": ["500", "600", "700", "500", "600", "700"],
        "actual_units": ["480", "570", "0", "460", "550", "670"],  # row 2003: actual_units=0
        "defective_units": ["10", "600", "0", "8", "12", "15"],  # row 2002: defective > actual
        "efficiency_pct": [None, "115.0", "-12.0", "88.0", None, "75.0"],  # 2 nulls, 1 over 100, 1 below 0
        "downtime_mins": ["30.0", None, "20.0", "45.0", "60.0", None],  # 2 nulls
        "yield_pct": ["97.9", "98.5", "100.0", "98.3", "97.8", "97.8"],
        "plant_name": ["Plant A"] * 6,
        "plant_city": ["Detroit"] * 6,
        "plant_country": ["USA"] * 6,
        "plant_type": ["Automotive"] * 6,
        "plant_capacity": ["50000"] * 6,
        "employees_count": ["2500"] * 6,
        "product_code": ["MFG-X"] * 6,
        "product_name": ["Component X"] * 6,
        "product_category": ["Consumer Goods"] * 6,
        "unit_cost": ["500.0"] * 6,
        "target_price": ["900.0"] * 6,
        "lead_time_days": ["14"] * 6,
        "total_checks": [None, None, None, "5.0", "3.0", "4.0"],  # 3 nulls in quality cols
        "total_sampled": [None, None, None, "50.0", "30.0", "40.0"],
        "total_passed": [None, None, None, "48.0", "28.0", "39.0"],
        "total_failed": [None, None, None, "2.0", "2.0", "1.0"],
        "defect_rate_pct": [None, None, None, "4.0", "6.7", "2.5"],
        "primary_defect_type": [None, "Electrical Fault", None, "Weight Out of Spec", None, "Surface Defect"],
        "primary_severity": [None, "Major", None, "Minor", None, "Minor"],
        "equipment_name": ["CNC-A", "CNC-B", "Robot-A", "CNC-A", "Robot-B", "CNC-C"],
        "equipment_type": ["CNC Machine", "CNC Machine", "Welding Robot", "CNC Machine", "Welding Robot", "CNC Machine"],
        "equipment_status": ["Operational"] * 6,
        "equipment_efficiency_pct": ["88.0", "85.0", "90.0", "87.0", "91.0", "86.0"],
        "days_since_maintenance": [None, None, None, None, None, None],  # all null
    })
