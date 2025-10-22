"""
Logging configuration and utilities for the Legal Data Extraction Project
"""
import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
from config import LOGGING_CONFIG, LOGS_DIR

class DataExtractionLogger:
    """Custom logger for data extraction operations"""
    
    def __init__(self, name: str = "data_extraction"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, LOGGING_CONFIG["level"]))
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Create formatter
        formatter = logging.Formatter(LOGGING_CONFIG["format"])
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # File handler with rotation
        file_handler = logging.handlers.RotatingFileHandler(
            LOGGING_CONFIG["file_path"],
            maxBytes=LOGGING_CONFIG["max_file_size"],
            backupCount=LOGGING_CONFIG["backup_count"]
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
        
        # Create status log file
        self.status_logger = self._create_status_logger()
    
    def _create_status_logger(self):
        """Create a separate logger for status updates"""
        status_logger = logging.getLogger("status")
        status_logger.setLevel(logging.INFO)
        
        # Status file handler
        status_file = LOGS_DIR / f"status_{datetime.now().strftime('%Y%m%d')}.log"
        status_handler = logging.FileHandler(status_file)
        status_handler.setLevel(logging.INFO)
        
        # Simple formatter for status
        status_formatter = logging.Formatter("%(asctime)s - %(message)s")
        status_handler.setFormatter(status_formatter)
        status_logger.addHandler(status_handler)
        
        return status_logger
    
    def info(self, message: str):
        """Log info message"""
        self.logger.info(message)
        self.status_logger.info(f"INFO: {message}")
    
    def debug(self, message: str):
        """Log debug message"""
        self.logger.debug(message)
    
    def warning(self, message: str):
        """Log warning message"""
        self.logger.warning(message)
        self.status_logger.info(f"WARNING: {message}")
    
    def error(self, message: str):
        """Log error message"""
        self.logger.error(message)
        self.status_logger.info(f"ERROR: {message}")
    
    def critical(self, message: str):
        """Log critical message"""
        self.logger.critical(message)
        self.status_logger.info(f"CRITICAL: {message}")
    
    def log_extraction_start(self, source: str, total_files: int = None):
        """Log the start of data extraction"""
        message = f"Starting data extraction from {source}"
        if total_files:
            message += f" (Total files: {total_files})"
        self.info(message)
    
    def log_extraction_progress(self, source: str, current: int, total: int, filename: str = None):
        """Log extraction progress"""
        percentage = (current / total) * 100 if total > 0 else 0
        message = f"Progress {source}: {current}/{total} ({percentage:.1f}%)"
        if filename:
            message += f" - Processing: {filename}"
        self.info(message)
    
    def log_extraction_complete(self, source: str, total_files: int, success_count: int, error_count: int):
        """Log completion of data extraction"""
        self.info(f"Completed extraction from {source}")
        self.info(f"Total files: {total_files}, Success: {success_count}, Errors: {error_count}")
    
    def log_file_download(self, filename: str, size: int, status: str):
        """Log individual file download status"""
        size_mb = size / (1024 * 1024) if size > 0 else 0
        self.info(f"File {filename}: {status} ({size_mb:.2f} MB)")
    
    def log_validation_result(self, filename: str, is_valid: bool, issues: list = None):
        """Log data validation results"""
        status = "VALID" if is_valid else "INVALID"
        message = f"Validation {filename}: {status}"
        if issues:
            message += f" - Issues: {', '.join(issues)}"
        self.info(message)
    
    def log_storage_operation(self, operation: str, path: str, status: str):
        """Log storage operations"""
        self.info(f"Storage {operation}: {path} - {status}")

# Global logger instance
logger = DataExtractionLogger()

def get_logger(name: str = None):
    """Get logger instance"""
    if name:
        return DataExtractionLogger(name)
    return logger
