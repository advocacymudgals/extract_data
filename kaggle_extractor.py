"""
Kaggle API Data Extractor for Supreme Court Judgments
"""
import os
import zipfile
import json
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from tqdm import tqdm
import time
import kaggle
from kaggle.api.kaggle_api_extended import KaggleApi

from config import KAGGLE_CONFIG, STORAGE_CONFIG, PERFORMANCE_CONFIG
from logger import get_logger

class KaggleExtractor:
    """Extract data from Kaggle dataset containing Supreme Court Judgments"""
    
    def __init__(self):
        self.logger = get_logger("kaggle_extractor")
        self.api = None
        self.dataset_name = KAGGLE_CONFIG["dataset_name"]
        self.download_path = KAGGLE_CONFIG["download_path"]
        self.max_retries = KAGGLE_CONFIG["max_retries"]
        self.timeout = KAGGLE_CONFIG["timeout"]
        
        # Initialize Kaggle API
        self._initialize_kaggle_api()
    
    def _initialize_kaggle_api(self):
        """Initialize Kaggle API with authentication"""
        try:
            self.api = KaggleApi()
            self.api.authenticate()
            self.logger.info("Kaggle API initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Kaggle API: {str(e)}")
            self.logger.info("Please ensure you have:")
            self.logger.info("1. Installed kaggle package: pip install kaggle")
            self.logger.info("2. Created ~/.kaggle/kaggle.json with your API credentials")
            self.logger.info("3. Set proper permissions: chmod 600 ~/.kaggle/kaggle.json")
            raise
    
    def get_dataset_info(self) -> Dict:
        """Get information about the dataset"""
        try:
            self.logger.info(f"Getting dataset info for: {self.dataset_name}")
            
            # Get dataset metadata
            dataset = self.api.dataset_view(self.dataset_name)
            
            info = {
                "title": dataset.title,
                "description": dataset.description,
                "size": dataset.size,
                "last_updated": dataset.last_updated,
                "download_count": dataset.download_count,
                "vote_count": dataset.vote_count,
                "usability_rating": dataset.usability_rating,
                "tags": [tag.name for tag in dataset.tags] if dataset.tags else [],
                "files": []
            }
            
            # Get file list
            files = self.api.dataset_list_files(self.dataset_name)
            for file in files:
                info["files"].append({
                    "name": file.name,
                    "size": file.size,
                    "creation_date": file.creation_date
                })
            
            self.logger.info(f"Dataset info retrieved: {len(info['files'])} files, {info['size']} total size")
            return info
            
        except Exception as e:
            self.logger.error(f"Error getting dataset info: {str(e)}")
            return {}
    
    def list_dataset_files(self) -> List[Dict]:
        """List all files in the dataset"""
        try:
            self.logger.info(f"Listing files in dataset: {self.dataset_name}")
            
            files = self.api.dataset_list_files(self.dataset_name)
            file_list = []
            
            for file in files:
                file_info = {
                    "name": file.name,
                    "size": file.size,
                    "creation_date": file.creation_date,
                    "download_url": f"https://www.kaggle.com/datasets/{self.dataset_name}/download/{file.name}"
                }
                file_list.append(file_info)
            
            self.logger.info(f"Found {len(file_list)} files in dataset")
            return file_list
            
        except Exception as e:
            self.logger.error(f"Error listing dataset files: {str(e)}")
            return []
    
    def download_dataset(self, unzip: bool = True, force: bool = False) -> Tuple[int, int]:
        """Download the entire dataset"""
        try:
            self.logger.log_extraction_start("Kaggle", 1)
            
            # Create download directory
            self.download_path.mkdir(parents=True, exist_ok=True)
            
            # Check if dataset already exists
            if not force and self._is_dataset_downloaded():
                self.logger.info("Dataset already downloaded. Use force=True to re-download.")
                return 1, 0
            
            # Download dataset
            self.logger.info(f"Downloading dataset to: {self.download_path}")
            
            self.api.dataset_download_files(
                self.dataset_name,
                path=str(self.download_path),
                unzip=unzip,
                quiet=False
            )
            
            # Verify download
            if self._verify_download():
                self.logger.log_extraction_complete("Kaggle", 1, 1, 0)
                return 1, 0
            else:
                self.logger.error("Dataset download verification failed")
                return 0, 1
                
        except Exception as e:
            self.logger.error(f"Error downloading dataset: {str(e)}")
            return 0, 1
    
    def download_specific_files(self, file_names: List[str], force: bool = False) -> Tuple[int, int]:
        """Download specific files from the dataset"""
        try:
            self.logger.info(f"Downloading specific files: {file_names}")
            
            # Create download directory
            self.download_path.mkdir(parents=True, exist_ok=True)
            
            success_count = 0
            error_count = 0
            
            for file_name in file_names:
                try:
                    # Check if file already exists
                    local_file = self.download_path / file_name
                    if not force and local_file.exists():
                        self.logger.info(f"File {file_name} already exists. Skipping.")
                        success_count += 1
                        continue
                    
                    # Download specific file
                    self.api.dataset_download_file(
                        self.dataset_name,
                        file_name,
                        path=str(self.download_path),
                        unzip=True,
                        quiet=False
                    )
                    
                    # Verify download
                    if local_file.exists() and local_file.stat().st_size > 0:
                        self.logger.log_file_download(
                            file_name,
                            local_file.stat().st_size,
                            "SUCCESS"
                        )
                        success_count += 1
                    else:
                        self.logger.error(f"Downloaded file {file_name} is empty or doesn't exist")
                        error_count += 1
                        
                except Exception as e:
                    self.logger.error(f"Error downloading {file_name}: {str(e)}")
                    error_count += 1
            
            self.logger.log_extraction_complete("Kaggle", len(file_names), success_count, error_count)
            return success_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error downloading specific files: {str(e)}")
            return 0, len(file_names)
    
    def _is_dataset_downloaded(self) -> bool:
        """Check if dataset is already downloaded"""
        try:
            # Look for common dataset files
            common_files = [".csv", ".json", ".parquet", ".xlsx"]
            for file_type in common_files:
                if list(self.download_path.glob(f"*{file_type}")):
                    return True
            return False
        except Exception:
            return False
    
    def _verify_download(self) -> bool:
        """Verify that the download was successful"""
        try:
            # Check if download directory exists and has files
            if not self.download_path.exists():
                return False
            
            # Count files in download directory
            files = list(self.download_path.rglob("*"))
            files = [f for f in files if f.is_file()]
            
            if len(files) == 0:
                return False
            
            # Check for common data file extensions
            data_extensions = ['.csv', '.json', '.parquet', '.xlsx', '.txt']
            has_data_files = any(
                any(f.suffix.lower() == ext for ext in data_extensions)
                for f in files
            )
            
            return has_data_files
            
        except Exception as e:
            self.logger.error(f"Error verifying download: {str(e)}")
            return False
    
    def extract_zip_files(self, zip_dir: Path = None, extract_dir: Path = None) -> int:
        """Extract ZIP files in the download directory"""
        try:
            if zip_dir is None:
                zip_dir = self.download_path
            if extract_dir is None:
                extract_dir = self.download_path / "extracted"
            
            self.logger.info(f"Extracting ZIP files from {zip_dir} to {extract_dir}")
            
            extract_dir.mkdir(parents=True, exist_ok=True)
            extracted_count = 0
            
            zip_files = list(zip_dir.glob("*.zip"))
            
            for zip_file in tqdm(zip_files, desc="Extracting ZIP files"):
                try:
                    with zipfile.ZipFile(zip_file, 'r') as zip_ref:
                        # Extract to a subdirectory named after the zip file
                        extract_subdir = extract_dir / zip_file.stem
                        extract_subdir.mkdir(exist_ok=True)
                        zip_ref.extractall(extract_subdir)
                        extracted_count += 1
                        
                        self.logger.info(f"Extracted {zip_file.name} to {extract_subdir}")
                        
                except zipfile.BadZipFile:
                    self.logger.error(f"Bad ZIP file: {zip_file}")
                except Exception as e:
                    self.logger.error(f"Error extracting {zip_file}: {str(e)}")
            
            self.logger.info(f"Extracted {extracted_count} ZIP files")
            return extracted_count
            
        except Exception as e:
            self.logger.error(f"Error extracting ZIP files: {str(e)}")
            return 0
    
    def load_data_file(self, file_path: Path) -> Optional[pd.DataFrame]:
        """Load a data file and return as DataFrame"""
        try:
            self.logger.info(f"Loading data file: {file_path}")
            
            if not file_path.exists():
                self.logger.error(f"File does not exist: {file_path}")
                return None
            
            # Determine file type and load accordingly
            file_extension = file_path.suffix.lower()
            
            if file_extension == '.csv':
                df = pd.read_csv(file_path)
            elif file_extension == '.json':
                df = pd.read_json(file_path)
            elif file_extension == '.parquet':
                df = pd.read_parquet(file_path)
            elif file_extension == '.xlsx':
                df = pd.read_excel(file_path)
            else:
                self.logger.error(f"Unsupported file format: {file_extension}")
                return None
            
            self.logger.info(f"Loaded data file: {len(df)} rows, {len(df.columns)} columns")
            return df
            
        except Exception as e:
            self.logger.error(f"Error loading data file {file_path}: {str(e)}")
            return None
    
    def get_data_summary(self, file_path: Path) -> Dict:
        """Get summary statistics for a data file"""
        try:
            df = self.load_data_file(file_path)
            if df is None:
                return {}
            
            summary = {
                "file_name": file_path.name,
                "file_size_mb": file_path.stat().st_size / (1024 * 1024),
                "rows": len(df),
                "columns": len(df.columns),
                "column_names": list(df.columns),
                "data_types": df.dtypes.to_dict(),
                "missing_values": df.isnull().sum().to_dict(),
                "memory_usage_mb": df.memory_usage(deep=True).sum() / (1024 * 1024)
            }
            
            # Add basic statistics for numeric columns
            numeric_columns = df.select_dtypes(include=['number']).columns
            if len(numeric_columns) > 0:
                summary["numeric_summary"] = df[numeric_columns].describe().to_dict()
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Error getting data summary for {file_path}: {str(e)}")
            return {}
    
    def organize_downloaded_files(self, target_dir: Path) -> bool:
        """Organize downloaded files into proper directory structure"""
        try:
            self.logger.info(f"Organizing files to: {target_dir}")
            
            target_dir.mkdir(parents=True, exist_ok=True)
            
            # Create subdirectories
            subdirs = {
                'csv': target_dir / 'csv',
                'json': target_dir / 'json',
                'parquet': target_dir / 'parquet',
                'excel': target_dir / 'excel',
                'pdf': target_dir / 'pdf',
                'other': target_dir / 'other'
            }
            
            for subdir in subdirs.values():
                subdir.mkdir(exist_ok=True)
            
            # Move files to appropriate directories
            moved_count = 0
            for file_path in self.download_path.rglob("*"):
                if file_path.is_file():
                    file_extension = file_path.suffix.lower()
                    
                    if file_extension == '.csv':
                        target_path = subdirs['csv'] / file_path.name
                    elif file_extension == '.json':
                        target_path = subdirs['json'] / file_path.name
                    elif file_extension == '.parquet':
                        target_path = subdirs['parquet'] / file_path.name
                    elif file_extension in ['.xlsx', '.xls']:
                        target_path = subdirs['excel'] / file_path.name
                    elif file_extension == '.pdf':
                        target_path = subdirs['pdf'] / file_path.name
                    else:
                        target_path = subdirs['other'] / file_path.name
                    
                    # Move file
                    file_path.rename(target_path)
                    moved_count += 1
            
            self.logger.info(f"Organized {moved_count} files")
            return True
            
        except Exception as e:
            self.logger.error(f"Error organizing files: {str(e)}")
            return False
