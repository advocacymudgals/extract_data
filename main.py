"""
Main orchestrator for Legal Data Extraction Project
"""
import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import json

from config import STORAGE_CONFIG, DATA_DIR
from logger import get_logger
from aws_extractor import AWSExtractor
import importlib
from data_validator import DataValidator
from storage_manager import StorageManager

class LegalDataExtractor:
    """Main orchestrator for legal data extraction from multiple sources"""
    
    def __init__(self, include_kaggle: bool = False):
        self.logger = get_logger("main_orchestrator")
        self.aws_extractor = None
        self.kaggle_extractor = None
        self.validator = DataValidator()
        self.storage_manager = StorageManager()
        self.include_kaggle = include_kaggle
        
        # Initialize extractors
        self._initialize_extractors()
    
    def _initialize_extractors(self):
        """Initialize data extractors"""
        try:
            self.logger.info("Initializing data extractors...")
            
            # Initialize AWS extractor
            try:
                self.aws_extractor = AWSExtractor()
                self.logger.info("AWS extractor initialized successfully")
            except Exception as e:
                self.logger.warning(f"Failed to initialize AWS extractor: {str(e)}")
                self.aws_extractor = None
            
            # Initialize Kaggle extractor only if requested
            if self.include_kaggle:
                try:
                    kaggle_module = importlib.import_module('kaggle_extractor')
                    KaggleExtractor = getattr(kaggle_module, 'KaggleExtractor')
                    self.kaggle_extractor = KaggleExtractor()
                    self.logger.info("Kaggle extractor initialized successfully")
                except Exception as e:
                    self.logger.warning(f"Kaggle not available: {str(e)}")
                    self.kaggle_extractor = None
            
            if not self.aws_extractor and not self.kaggle_extractor:
                raise Exception("No data extractors could be initialized")
            
        except Exception as e:
            self.logger.error(f"Error initializing extractors: {str(e)}")
            raise
    
    def extract_aws_data(self, years: List[str] = None, extract_zip: bool = True) -> Dict[str, any]:
        """Extract data from AWS S3 bucket"""
        try:
            if not self.aws_extractor:
                raise Exception("AWS extractor not initialized")
            
            self.logger.info("Starting AWS data extraction...")
            
            # Create temporary directory for downloads
            temp_dir = STORAGE_CONFIG["temp_path"] / "aws_downloads"
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            extraction_results = {
                "source": "AWS S3",
                "start_time": datetime.now().isoformat(),
                "metadata_files": {"success": 0, "errors": 0},
                "judgment_files": {"success": 0, "errors": 0},
                "extracted_files": 0,
                "organized_files": 0
            }
            
            # Download metadata files
            try:
                metadata_success, metadata_errors = self.aws_extractor.download_metadata_files(
                    temp_dir / "metadata"
                )
                extraction_results["metadata_files"]["success"] = metadata_success
                extraction_results["metadata_files"]["errors"] = metadata_errors
            except Exception as e:
                self.logger.error(f"Error downloading metadata: {str(e)}")
                extraction_results["metadata_files"]["errors"] = 1
            
            # Download judgment files
            try:
                if years:
                    for year in years:
                        judgment_success, judgment_errors = self.aws_extractor.download_judgment_files(
                            temp_dir / "judgments", year
                        )
                        extraction_results["judgment_files"]["success"] += judgment_success
                        extraction_results["judgment_files"]["errors"] += judgment_errors
                else:
                    judgment_success, judgment_errors = self.aws_extractor.download_judgment_files(
                        temp_dir / "judgments"
                    )
                    extraction_results["judgment_files"]["success"] = judgment_success
                    extraction_results["judgment_files"]["errors"] = judgment_errors
            except Exception as e:
                self.logger.error(f"Error downloading judgments: {str(e)}")
                extraction_results["judgment_files"]["errors"] = 1
            
            # Extract ZIP files if requested
            if extract_zip:
                try:
                    zip_dir = temp_dir / "judgments" / "compressed"
                    extract_dir = temp_dir / "extracted"
                    extracted_count = self.aws_extractor.extract_zip_files(zip_dir, extract_dir)
                    extraction_results["extracted_files"] = extracted_count
                except Exception as e:
                    self.logger.error(f"Error extracting ZIP files: {str(e)}")
            
            # Organize data
            try:
                organized = self.storage_manager.organize_aws_data(
                    temp_dir, STORAGE_CONFIG["high_court_path"]
                )
                if organized:
                    extraction_results["organized_files"] = len(list(temp_dir.rglob("*")))
            except Exception as e:
                self.logger.error(f"Error organizing AWS data: {str(e)}")
            
            extraction_results["end_time"] = datetime.now().isoformat()
            extraction_results["duration_minutes"] = (
                datetime.fromisoformat(extraction_results["end_time"]) - 
                datetime.fromisoformat(extraction_results["start_time"])
            ).total_seconds() / 60
            
            self.logger.info(f"AWS extraction completed in {extraction_results['duration_minutes']:.2f} minutes")
            return extraction_results
            
        except Exception as e:
            self.logger.error(f"Error in AWS data extraction: {str(e)}")
            return {"error": str(e), "source": "AWS S3"}
    
    def extract_kaggle_data(self, specific_files: List[str] = None, organize: bool = True) -> Dict[str, any]:
        """Extract data from Kaggle dataset"""
        try:
            if not self.kaggle_extractor:
                raise Exception("Kaggle extractor not initialized")
            
            self.logger.info("Starting Kaggle data extraction...")
            
            # Create temporary directory for downloads
            temp_dir = STORAGE_CONFIG["temp_path"] / "kaggle_downloads"
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            extraction_results = {
                "source": "Kaggle",
                "start_time": datetime.now().isoformat(),
                "downloaded_files": {"success": 0, "errors": 0},
                "organized_files": 0
            }
            
            # Download data
            try:
                if specific_files:
                    success, errors = self.kaggle_extractor.download_specific_files(
                        specific_files, force=False
                    )
                else:
                    success, errors = self.kaggle_extractor.download_dataset(
                        unzip=True, force=False
                    )
                
                extraction_results["downloaded_files"]["success"] = success
                extraction_results["downloaded_files"]["errors"] = errors
            except Exception as e:
                self.logger.error(f"Error downloading Kaggle data: {str(e)}")
                extraction_results["downloaded_files"]["errors"] = 1
            
            # Organize data if requested
            if organize and success > 0:
                try:
                    organized = self.storage_manager.organize_kaggle_data(
                        temp_dir, STORAGE_CONFIG["supreme_court_path"]
                    )
                    if organized:
                        extraction_results["organized_files"] = len(list(temp_dir.rglob("*")))
                except Exception as e:
                    self.logger.error(f"Error organizing Kaggle data: {str(e)}")
            
            extraction_results["end_time"] = datetime.now().isoformat()
            extraction_results["duration_minutes"] = (
                datetime.fromisoformat(extraction_results["end_time"]) - 
                datetime.fromisoformat(extraction_results["start_time"])
            ).total_seconds() / 60
            
            self.logger.info(f"Kaggle extraction completed in {extraction_results['duration_minutes']:.2f} minutes")
            return extraction_results
            
        except Exception as e:
            self.logger.error(f"Error in Kaggle data extraction: {str(e)}")
            return {"error": str(e), "source": "Kaggle"}
    
    def validate_extracted_data(self, data_dirs: List[Path] = None) -> Dict[str, any]:
        """Validate all extracted data"""
        try:
            if data_dirs is None:
                data_dirs = [
                    STORAGE_CONFIG["high_court_path"],
                    STORAGE_CONFIG["supreme_court_path"]
                ]
            
            self.logger.info("Starting data validation...")
            
            validation_results = {
                "start_time": datetime.now().isoformat(),
                "directories_validated": [],
                "total_files": 0,
                "valid_files": 0,
                "invalid_files": 0,
                "files_with_warnings": 0
            }
            
            for data_dir in data_dirs:
                if data_dir.exists():
                    self.logger.info(f"Validating directory: {data_dir}")
                    
                    dir_validation = self.validator.validate_directory(data_dir, recursive=True)
                    validation_results["directories_validated"].append(dir_validation)
                    
                    validation_results["total_files"] += dir_validation["total_files"]
                    validation_results["valid_files"] += dir_validation["valid_files"]
                    validation_results["invalid_files"] += dir_validation["invalid_files"]
                    validation_results["files_with_warnings"] += dir_validation["files_with_warnings"]
            
            # Generate validation report
            report_path = STORAGE_CONFIG["metadata_path"] / f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            all_results = []
            for dir_result in validation_results["directories_validated"]:
                all_results.extend(dir_result["validation_results"])
            
            self.validator.generate_validation_report(all_results, report_path)
            
            validation_results["end_time"] = datetime.now().isoformat()
            validation_results["report_path"] = str(report_path)
            
            self.logger.info(f"Data validation completed: {validation_results['valid_files']}/{validation_results['total_files']} files valid")
            return validation_results
            
        except Exception as e:
            self.logger.error(f"Error in data validation: {str(e)}")
            return {"error": str(e)}
    
    def create_data_backup(self, backup_name: str = None) -> bool:
        """Create backup of all extracted data"""
        try:
            if backup_name is None:
                backup_name = f"legal_data_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            self.logger.info(f"Creating data backup: {backup_name}")
            
            # Create backup of high court data
            high_court_backup = self.storage_manager.create_backup(
                STORAGE_CONFIG["high_court_path"], 
                f"{backup_name}_high_court"
            )
            
            # Create backup of supreme court data
            supreme_court_backup = self.storage_manager.create_backup(
                STORAGE_CONFIG["supreme_court_path"], 
                f"{backup_name}_supreme_court"
            )
            
            success = high_court_backup and supreme_court_backup
            
            if success:
                self.logger.info(f"Data backup created successfully: {backup_name}")
            else:
                self.logger.error("Failed to create complete data backup")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error creating data backup: {str(e)}")
            return False
    
    def get_extraction_status(self) -> Dict[str, any]:
        """Get current status of data extraction"""
        try:
            status = {
                "timestamp": datetime.now().isoformat(),
                "extractors_available": {
                    "aws": self.aws_extractor is not None,
                    "kaggle": self.kaggle_extractor is not None
                },
                "storage_stats": self.storage_manager.get_storage_stats(),
                "data_directories": {}
            }
            
            # Check data directories
            for name, path in STORAGE_CONFIG.items():
                if path.exists():
                    files = list(path.rglob("*"))
                    files = [f for f in files if f.is_file()]
                    total_size = sum(f.stat().st_size for f in files)
                    
                    status["data_directories"][name] = {
                        "path": str(path),
                        "exists": True,
                        "file_count": len(files),
                        "size_mb": total_size / (1024 * 1024)
                    }
                else:
                    status["data_directories"][name] = {
                        "path": str(path),
                        "exists": False,
                        "file_count": 0,
                        "size_mb": 0
                    }
            
            return status
            
        except Exception as e:
            self.logger.error(f"Error getting extraction status: {str(e)}")
            return {"error": str(e)}
    
    def run_full_extraction(self, aws_years: List[str] = None, kaggle_files: List[str] = None) -> Dict[str, any]:
        """Run complete data extraction from all sources"""
        try:
            self.logger.info("Starting full data extraction...")
            
            full_results = {
                "start_time": datetime.now().isoformat(),
                "aws_extraction": None,
                "kaggle_extraction": None,
                "validation": None,
                "backup_created": False,
                "overall_success": False
            }
            
            # Extract from AWS
            if self.aws_extractor:
                try:
                    full_results["aws_extraction"] = self.extract_aws_data(aws_years)
                except Exception as e:
                    self.logger.error(f"AWS extraction failed: {str(e)}")
                    full_results["aws_extraction"] = {"error": str(e)}
            
            # Extract from Kaggle
            if self.kaggle_extractor:
                try:
                    full_results["kaggle_extraction"] = self.extract_kaggle_data(kaggle_files)
                except Exception as e:
                    self.logger.error(f"Kaggle extraction failed: {str(e)}")
                    full_results["kaggle_extraction"] = {"error": str(e)}
            
            # Validate data
            try:
                full_results["validation"] = self.validate_extracted_data()
            except Exception as e:
                self.logger.error(f"Data validation failed: {str(e)}")
                full_results["validation"] = {"error": str(e)}
            
            # Create backup
            try:
                full_results["backup_created"] = self.create_data_backup()
            except Exception as e:
                self.logger.error(f"Backup creation failed: {str(e)}")
            
            # Determine overall success
            aws_success = full_results["aws_extraction"] and "error" not in full_results["aws_extraction"]
            kaggle_success = full_results["kaggle_extraction"] and "error" not in full_results["kaggle_extraction"]
            validation_success = full_results["validation"] and "error" not in full_results["validation"]
            
            full_results["overall_success"] = (aws_success or kaggle_success) and validation_success
            
            full_results["end_time"] = datetime.now().isoformat()
            full_results["duration_minutes"] = (
                datetime.fromisoformat(full_results["end_time"]) - 
                datetime.fromisoformat(full_results["start_time"])
            ).total_seconds() / 60
            
            # Save results
            results_file = STORAGE_CONFIG["metadata_path"] / f"extraction_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(results_file, 'w') as f:
                json.dump(full_results, f, indent=2, default=str)
            
            self.logger.info(f"Full extraction completed in {full_results['duration_minutes']:.2f} minutes")
            self.logger.info(f"Overall success: {full_results['overall_success']}")
            
            return full_results
            
        except Exception as e:
            self.logger.error(f"Error in full extraction: {str(e)}")
            return {"error": str(e), "overall_success": False}

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Legal Data Extraction Tool")
    parser.add_argument("--source", choices=["aws", "kaggle", "both"], default="both",
                       help="Data source to extract from")
    parser.add_argument("--years", nargs="+", help="Specific years to extract (for AWS)")
    parser.add_argument("--files", nargs="+", help="Specific files to extract (for Kaggle)")
    parser.add_argument("--validate", action="store_true", help="Validate extracted data")
    parser.add_argument("--backup", action="store_true", help="Create backup after extraction")
    parser.add_argument("--status", action="store_true", help="Show extraction status")
    parser.add_argument("--no-extract-zip", action="store_true", help="Skip ZIP extraction for AWS")
    parser.add_argument("--no-organize", action="store_true", help="Skip data organization")
    
    args = parser.parse_args()
    
    try:
        # Initialize extractor (enable Kaggle only when requested)
        extractor = LegalDataExtractor(include_kaggle=args.source in ["kaggle", "both"])
        
        # Show status if requested
        if args.status:
            status = extractor.get_extraction_status()
            print(json.dumps(status, indent=2, default=str))
            return
        
        # Run extraction based on source
        if args.source in ["aws", "both"]:
            if extractor.aws_extractor:
                print("Extracting AWS data...")
                aws_results = extractor.extract_aws_data(
                    years=args.years, 
                    extract_zip=not args.no_extract_zip
                )
                print(f"AWS extraction results: {json.dumps(aws_results, indent=2, default=str)}")
            else:
                print("AWS extractor not available")
        
        if args.source in ["kaggle", "both"]:
            if extractor.kaggle_extractor:
                print("Extracting Kaggle data...")
                kaggle_results = extractor.extract_kaggle_data(
                    specific_files=args.files,
                    organize=not args.no_organize
                )
                print(f"Kaggle extraction results: {json.dumps(kaggle_results, indent=2, default=str)}")
            else:
                print("Kaggle extractor not available")
        
        # Validate data if requested
        if args.validate:
            print("Validating extracted data...")
            validation_results = extractor.validate_extracted_data()
            print(f"Validation results: {json.dumps(validation_results, indent=2, default=str)}")
        
        # Create backup if requested
        if args.backup:
            print("Creating data backup...")
            backup_success = extractor.create_data_backup()
            print(f"Backup created: {backup_success}")
        
        print("Data extraction completed successfully!")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
