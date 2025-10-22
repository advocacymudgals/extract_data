"""
Configuration settings for Legal Data Extraction Project
"""
import os
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"
CONFIG_DIR = PROJECT_ROOT / "config"

# Create directories if they don't exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
CONFIG_DIR.mkdir(exist_ok=True)

# Data source configurations
AWS_CONFIG = {
    "bucket_name": "indian-high-court-judgments",
    "region": "ap-south-1",
    "no_sign_request": True,
    "max_retries": 3,
    "timeout": 300
}

KAGGLE_CONFIG = {
    "dataset_name": "adarshsingh0903/legal-dataset-sc-judgments-india-19502024",
    "download_path": DATA_DIR / "kaggle",
    "max_retries": 3,
    "timeout": 300
}

# Storage configurations
STORAGE_CONFIG = {
    "high_court_path": DATA_DIR / "indian_high_court",
    "supreme_court_path": DATA_DIR / "supreme_court",
    "metadata_path": DATA_DIR / "metadata",
    "backup_path": DATA_DIR / "backup",
    "temp_path": DATA_DIR / "temp"
}

# Logging configuration
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file_path": LOGS_DIR / "data_extraction.log",
    "max_file_size": 10 * 1024 * 1024,  # 10MB
    "backup_count": 5
}

# Data validation settings
VALIDATION_CONFIG = {
    "min_file_size": 1024,  # 1KB minimum
    "max_file_size": 100 * 1024 * 1024,  # 100MB maximum
    "required_columns": ["case_id", "judgment_date", "court", "case_title"],
    "date_format": "%Y-%m-%d",
    "supported_formats": [".json", ".parquet", ".csv", ".pdf"]
}

# Performance settings
PERFORMANCE_CONFIG = {
    "batch_size": 100,
    "max_concurrent_downloads": 5,
    "chunk_size": 8192,
    "memory_limit": 2 * 1024 * 1024 * 1024  # 2GB
}

# Create all storage directories
for path in STORAGE_CONFIG.values():
    path.mkdir(parents=True, exist_ok=True)
