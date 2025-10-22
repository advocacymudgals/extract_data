"""
Data Validation and Verification Module
"""
import os
import json
import pandas as pd
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import zipfile
import PyPDF2
import fitz  # PyMuPDF

from config import VALIDATION_CONFIG, STORAGE_CONFIG
from logger import get_logger

class DataValidator:
    """Validate and verify extracted data files"""
    
    def __init__(self):
        self.logger = get_logger("data_validator")
        self.validation_config = VALIDATION_CONFIG
        self.required_columns = self.validation_config["required_columns"]
        self.supported_formats = self.validation_config["supported_formats"]
        self.min_file_size = self.validation_config["min_file_size"]
        self.max_file_size = self.validation_config["max_file_size"]
    
    def validate_file(self, file_path: Path) -> Dict[str, Any]:
        """Validate a single file and return validation results"""
        try:
            self.logger.info(f"Validating file: {file_path}")
            
            validation_result = {
                "file_path": str(file_path),
                "file_name": file_path.name,
                "is_valid": False,
                "issues": [],
                "warnings": [],
                "file_size": 0,
                "file_type": "",
                "checksum": "",
                "validation_timestamp": datetime.now().isoformat()
            }
            
            # Check if file exists
            if not file_path.exists():
                validation_result["issues"].append("File does not exist")
                return validation_result
            
            # Get file size
            file_size = file_path.stat().st_size
            validation_result["file_size"] = file_size
            
            # Check file size constraints
            if file_size < self.min_file_size:
                validation_result["issues"].append(f"File too small: {file_size} bytes (min: {self.min_file_size})")
            elif file_size > self.max_file_size:
                validation_result["issues"].append(f"File too large: {file_size} bytes (max: {self.max_file_size})")
            
            # Check file extension
            file_extension = file_path.suffix.lower()
            validation_result["file_type"] = file_extension
            
            if file_extension not in self.supported_formats:
                validation_result["issues"].append(f"Unsupported file format: {file_extension}")
                return validation_result
            
            # Calculate checksum
            validation_result["checksum"] = self._calculate_checksum(file_path)
            
            # Validate based on file type
            if file_extension == '.json':
                self._validate_json_file(file_path, validation_result)
            elif file_extension == '.parquet':
                self._validate_parquet_file(file_path, validation_result)
            elif file_extension == '.csv':
                self._validate_csv_file(file_path, validation_result)
            elif file_extension == '.pdf':
                self._validate_pdf_file(file_path, validation_result)
            elif file_extension == '.zip':
                self._validate_zip_file(file_path, validation_result)
            
            # Determine overall validity
            validation_result["is_valid"] = len(validation_result["issues"]) == 0
            
            # Log validation result
            status = "VALID" if validation_result["is_valid"] else "INVALID"
            self.logger.log_validation_result(
                file_path.name, 
                validation_result["is_valid"], 
                validation_result["issues"]
            )
            
            return validation_result
            
        except Exception as e:
            self.logger.error(f"Error validating file {file_path}: {str(e)}")
            return {
                "file_path": str(file_path),
                "file_name": file_path.name,
                "is_valid": False,
                "issues": [f"Validation error: {str(e)}"],
                "warnings": [],
                "file_size": 0,
                "file_type": "",
                "checksum": "",
                "validation_timestamp": datetime.now().isoformat()
            }
    
    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate MD5 checksum of a file"""
        try:
            hash_md5 = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            self.logger.error(f"Error calculating checksum for {file_path}: {str(e)}")
            return ""
    
    def _validate_json_file(self, file_path: Path, validation_result: Dict):
        """Validate JSON file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Check if data is a list or dict
            if not isinstance(data, (list, dict)):
                validation_result["issues"].append("JSON file must contain a list or dictionary")
                return
            
            # If it's a list, check if it contains dictionaries
            if isinstance(data, list):
                if len(data) == 0:
                    validation_result["warnings"].append("JSON file is empty")
                else:
                    # Check if all items are dictionaries
                    for i, item in enumerate(data[:10]):  # Check first 10 items
                        if not isinstance(item, dict):
                            validation_result["issues"].append(f"Item {i} is not a dictionary")
                    
                    # Check for required columns in first item
                    if data and isinstance(data[0], dict):
                        missing_columns = [col for col in self.required_columns if col not in data[0]]
                        if missing_columns:
                            validation_result["warnings"].append(f"Missing columns: {missing_columns}")
            
            # If it's a dict, check for common legal document structure
            elif isinstance(data, dict):
                common_keys = ['case_id', 'judgment_date', 'court', 'case_title', 'judgment_text']
                found_keys = [key for key in common_keys if key in data]
                if len(found_keys) < 3:
                    validation_result["warnings"].append(f"Few common legal document keys found: {found_keys}")
            
        except json.JSONDecodeError as e:
            validation_result["issues"].append(f"Invalid JSON format: {str(e)}")
        except Exception as e:
            validation_result["issues"].append(f"Error reading JSON file: {str(e)}")
    
    def _validate_parquet_file(self, file_path: Path, validation_result: Dict):
        """Validate Parquet file"""
        try:
            df = pd.read_parquet(file_path)
            
            # Check if DataFrame is empty
            if df.empty:
                validation_result["issues"].append("Parquet file is empty")
                return
            
            # Check for required columns
            missing_columns = [col for col in self.required_columns if col not in df.columns]
            if missing_columns:
                validation_result["warnings"].append(f"Missing columns: {missing_columns}")
            
            # Check data types
            for col in df.columns:
                if df[col].dtype == 'object':
                    # Check for potential date columns
                    if 'date' in col.lower():
                        try:
                            pd.to_datetime(df[col].dropna().iloc[0])
                        except:
                            validation_result["warnings"].append(f"Column '{col}' might not be in proper date format")
            
            # Check for excessive missing values
            missing_percentages = (df.isnull().sum() / len(df)) * 100
            high_missing = missing_percentages[missing_percentages > 50]
            if not high_missing.empty:
                validation_result["warnings"].append(f"Columns with >50% missing values: {list(high_missing.index)}")
            
        except Exception as e:
            validation_result["issues"].append(f"Error reading Parquet file: {str(e)}")
    
    def _validate_csv_file(self, file_path: Path, validation_result: Dict):
        """Validate CSV file"""
        try:
            # Try to read CSV with different encodings
            encodings = ['utf-8', 'latin-1', 'cp1252']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                validation_result["issues"].append("Could not read CSV file with any supported encoding")
                return
            
            # Check if DataFrame is empty
            if df.empty:
                validation_result["issues"].append("CSV file is empty")
                return
            
            # Check for required columns
            missing_columns = [col for col in self.required_columns if col not in df.columns]
            if missing_columns:
                validation_result["warnings"].append(f"Missing columns: {missing_columns}")
            
            # Check for duplicate rows
            duplicate_count = df.duplicated().sum()
            if duplicate_count > 0:
                validation_result["warnings"].append(f"Found {duplicate_count} duplicate rows")
            
        except Exception as e:
            validation_result["issues"].append(f"Error reading CSV file: {str(e)}")
    
    def _validate_pdf_file(self, file_path: Path, validation_result: Dict):
        """Validate PDF file"""
        try:
            # Try with PyMuPDF first
            try:
                doc = fitz.open(file_path)
                if doc.page_count == 0:
                    validation_result["issues"].append("PDF file has no pages")
                else:
                    # Check if PDF is readable
                    first_page = doc[0]
                    text = first_page.get_text()
                    if len(text.strip()) < 10:
                        validation_result["warnings"].append("PDF appears to have very little text content")
                doc.close()
            except:
                # Fallback to PyPDF2
                try:
                    with open(file_path, 'rb') as f:
                        pdf_reader = PyPDF2.PdfReader(f)
                        if len(pdf_reader.pages) == 0:
                            validation_result["issues"].append("PDF file has no pages")
                        else:
                            # Check first page for text
                            first_page = pdf_reader.pages[0]
                            text = first_page.extract_text()
                            if len(text.strip()) < 10:
                                validation_result["warnings"].append("PDF appears to have very little text content")
                except Exception as e:
                    validation_result["issues"].append(f"Error reading PDF file: {str(e)}")
        
        except Exception as e:
            validation_result["issues"].append(f"Error validating PDF file: {str(e)}")
    
    def _validate_zip_file(self, file_path: Path, validation_result: Dict):
        """Validate ZIP file"""
        try:
            with zipfile.ZipFile(file_path, 'r') as zip_file:
                # Check if ZIP file is valid
                bad_file = zip_file.testzip()
                if bad_file:
                    validation_result["issues"].append(f"Corrupted file in ZIP: {bad_file}")
                
                # Get file list
                file_list = zip_file.namelist()
                if not file_list:
                    validation_result["issues"].append("ZIP file is empty")
                else:
                    # Check for common legal document files
                    legal_extensions = ['.pdf', '.doc', '.docx', '.txt', '.json', '.csv']
                    legal_files = [f for f in file_list if any(f.lower().endswith(ext) for ext in legal_extensions)]
                    if not legal_files:
                        validation_result["warnings"].append("No common legal document files found in ZIP")
        
        except zipfile.BadZipFile:
            validation_result["issues"].append("Invalid ZIP file format")
        except Exception as e:
            validation_result["issues"].append(f"Error validating ZIP file: {str(e)}")
    
    def validate_directory(self, directory_path: Path, recursive: bool = True) -> Dict[str, Any]:
        """Validate all files in a directory"""
        try:
            self.logger.info(f"Validating directory: {directory_path}")
            
            validation_summary = {
                "directory_path": str(directory_path),
                "total_files": 0,
                "valid_files": 0,
                "invalid_files": 0,
                "files_with_warnings": 0,
                "validation_results": [],
                "validation_timestamp": datetime.now().isoformat()
            }
            
            # Get all files
            if recursive:
                files = list(directory_path.rglob("*"))
            else:
                files = list(directory_path.glob("*"))
            
            files = [f for f in files if f.is_file()]
            validation_summary["total_files"] = len(files)
            
            # Validate each file
            for file_path in files:
                result = self.validate_file(file_path)
                validation_summary["validation_results"].append(result)
                
                if result["is_valid"]:
                    validation_summary["valid_files"] += 1
                else:
                    validation_summary["invalid_files"] += 1
                
                if result["warnings"]:
                    validation_summary["files_with_warnings"] += 1
            
            self.logger.info(f"Directory validation complete: {validation_summary['valid_files']}/{validation_summary['total_files']} valid files")
            return validation_summary
            
        except Exception as e:
            self.logger.error(f"Error validating directory {directory_path}: {str(e)}")
            return {
                "directory_path": str(directory_path),
                "total_files": 0,
                "valid_files": 0,
                "invalid_files": 0,
                "files_with_warnings": 0,
                "validation_results": [],
                "validation_timestamp": datetime.now().isoformat(),
                "error": str(e)
            }
    
    def generate_validation_report(self, validation_results: List[Dict], output_path: Path) -> bool:
        """Generate a comprehensive validation report"""
        try:
            self.logger.info(f"Generating validation report: {output_path}")
            
            report = {
                "report_timestamp": datetime.now().isoformat(),
                "total_files": len(validation_results),
                "valid_files": sum(1 for r in validation_results if r["is_valid"]),
                "invalid_files": sum(1 for r in validation_results if not r["is_valid"]),
                "files_with_warnings": sum(1 for r in validation_results if r["warnings"]),
                "summary": {
                    "file_types": {},
                    "common_issues": {},
                    "common_warnings": {}
                },
                "detailed_results": validation_results
            }
            
            # Analyze file types
            for result in validation_results:
                file_type = result["file_type"]
                if file_type not in report["summary"]["file_types"]:
                    report["summary"]["file_types"][file_type] = {"count": 0, "valid": 0, "invalid": 0}
                
                report["summary"]["file_types"][file_type]["count"] += 1
                if result["is_valid"]:
                    report["summary"]["file_types"][file_type]["valid"] += 1
                else:
                    report["summary"]["file_types"][file_type]["invalid"] += 1
            
            # Analyze common issues and warnings
            for result in validation_results:
                for issue in result["issues"]:
                    if issue not in report["summary"]["common_issues"]:
                        report["summary"]["common_issues"][issue] = 0
                    report["summary"]["common_issues"][issue] += 1
                
                for warning in result["warnings"]:
                    if warning not in report["summary"]["common_warnings"]:
                        report["summary"]["common_warnings"][warning] = 0
                    report["summary"]["common_warnings"][warning] += 1
            
            # Save report
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Validation report saved to: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error generating validation report: {str(e)}")
            return False
    
    def check_data_consistency(self, file_paths: List[Path]) -> Dict[str, Any]:
        """Check consistency across multiple data files"""
        try:
            self.logger.info(f"Checking data consistency across {len(file_paths)} files")
            
            consistency_report = {
                "files_checked": len(file_paths),
                "consistent_files": 0,
                "inconsistent_files": 0,
                "issues": [],
                "timestamp": datetime.now().isoformat()
            }
            
            # Load and compare data files
            data_frames = []
            for file_path in file_paths:
                if file_path.suffix.lower() in ['.csv', '.parquet']:
                    try:
                        if file_path.suffix.lower() == '.csv':
                            df = pd.read_csv(file_path)
                        else:
                            df = pd.read_parquet(file_path)
                        data_frames.append((file_path, df))
                    except Exception as e:
                        consistency_report["issues"].append(f"Could not load {file_path}: {str(e)}")
            
            if len(data_frames) < 2:
                consistency_report["issues"].append("Need at least 2 data files to check consistency")
                return consistency_report
            
            # Compare schemas
            first_df = data_frames[0][1]
            first_columns = set(first_df.columns)
            
            for file_path, df in data_frames[1:]:
                current_columns = set(df.columns)
                
                if first_columns != current_columns:
                    missing_in_current = first_columns - current_columns
                    extra_in_current = current_columns - first_columns
                    
                    if missing_in_current:
                        consistency_report["issues"].append(f"{file_path.name} missing columns: {missing_in_current}")
                    if extra_in_current:
                        consistency_report["issues"].append(f"{file_path.name} has extra columns: {extra_in_current}")
                    
                    consistency_report["inconsistent_files"] += 1
                else:
                    consistency_report["consistent_files"] += 1
            
            return consistency_report
            
        except Exception as e:
            self.logger.error(f"Error checking data consistency: {str(e)}")
            return {
                "files_checked": 0,
                "consistent_files": 0,
                "inconsistent_files": 0,
                "issues": [f"Error: {str(e)}"],
                "timestamp": datetime.now().isoformat()
            }
