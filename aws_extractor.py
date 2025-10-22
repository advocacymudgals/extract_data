"""
AWS S3 Data Extractor for Indian High Court Judgments
"""
import boto3
from botocore.config import Config as BotoConfig
from botocore import UNSIGNED
import os
import zipfile
import json
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from tqdm import tqdm
import time
from botocore.exceptions import ClientError, NoCredentialsError

from config import AWS_CONFIG, STORAGE_CONFIG, PERFORMANCE_CONFIG
from logger import get_logger

class AWSExtractor:
    """Extract data from AWS S3 bucket containing Indian High Court Judgments"""
    
    def __init__(self):
        self.logger = get_logger("aws_extractor")
        self.s3_client = None
        self.bucket_name = AWS_CONFIG["bucket_name"]
        self.region = AWS_CONFIG["region"]
        self.no_sign_request = AWS_CONFIG["no_sign_request"]
        self.max_retries = AWS_CONFIG["max_retries"]
        self.timeout = AWS_CONFIG["timeout"]
        
        # Initialize S3 client
        self._initialize_s3_client()
    
    def _initialize_s3_client(self):
        """Initialize S3 client with appropriate configuration"""
        try:
            if self.no_sign_request:
                # For public datasets, use unsigned requests
                self.s3_client = boto3.client(
                    's3',
                    region_name=self.region,
                    config=BotoConfig(signature_version=UNSIGNED)
                )
            else:
                # For authenticated access
                self.s3_client = boto3.client('s3', region_name=self.region)
            
            self.logger.info("S3 client initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize S3 client: {str(e)}")
            raise
    
    def list_bucket_contents(self, prefix: str = "") -> List[Dict]:
        """List all objects in the S3 bucket"""
        try:
            self.logger.info(f"Listing contents of bucket: {self.bucket_name}")
            
            objects = []
            paginator = self.s3_client.get_paginator('list_objects_v2')
            
            page_params = {
                'Bucket': self.bucket_name,
                'MaxKeys': 1000
            }
            
            if prefix:
                page_params['Prefix'] = prefix
            
            for page in paginator.paginate(**page_params):
                if 'Contents' in page:
                    for obj in page['Contents']:
                        objects.append({
                            'key': obj['Key'],
                            'size': obj['Size'],
                            'last_modified': obj['LastModified'],
                            'etag': obj['ETag']
                        })
            
            self.logger.info(f"Found {len(objects)} objects in bucket")
            return objects
            
        except ClientError as e:
            self.logger.error(f"Error listing bucket contents: {str(e)}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error listing bucket contents: {str(e)}")
            raise
    
    def get_file_metadata(self, key: str) -> Optional[Dict]:
        """Get metadata for a specific file"""
        try:
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            return {
                'key': key,
                'size': response['ContentLength'],
                'last_modified': response['LastModified'],
                'content_type': response.get('ContentType', ''),
                'etag': response['ETag']
            }
        except ClientError as e:
            self.logger.warning(f"Could not get metadata for {key}: {str(e)}")
            return None
    
    def download_file(self, key: str, local_path: Path, retry_count: int = 0) -> bool:
        """Download a single file from S3"""
        try:
            # Create parent directories if they don't exist
            local_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Download file
            self.s3_client.download_file(
                self.bucket_name,
                key,
                str(local_path)
            )
            
            # Verify download
            if local_path.exists() and local_path.stat().st_size > 0:
                self.logger.log_file_download(
                    key, 
                    local_path.stat().st_size, 
                    "SUCCESS"
                )
                return True
            else:
                self.logger.error(f"Downloaded file {key} is empty or doesn't exist")
                return False
                
        except ClientError as e:
            if retry_count < self.max_retries:
                self.logger.warning(f"Retrying download for {key} (attempt {retry_count + 1})")
                time.sleep(2 ** retry_count)  # Exponential backoff
                return self.download_file(key, local_path, retry_count + 1)
            else:
                self.logger.error(f"Failed to download {key} after {self.max_retries} retries: {str(e)}")
                return False
        except Exception as e:
            self.logger.error(f"Unexpected error downloading {key}: {str(e)}")
            return False
    
    def download_files_by_pattern(self, pattern: str, local_dir: Path) -> Tuple[int, int]:
        """Download files matching a specific pattern"""
        try:
            # List all objects
            objects = self.list_bucket_contents()
            
            # Filter objects by pattern
            matching_objects = [obj for obj in objects if pattern in obj['key']]
            
            if not matching_objects:
                self.logger.warning(f"No files found matching pattern: {pattern}")
                return 0, 0
            
            self.logger.log_extraction_start("AWS S3", len(matching_objects))
            
            success_count = 0
            error_count = 0
            
            # Download files with progress bar
            for i, obj in enumerate(tqdm(matching_objects, desc="Downloading files")):
                key = obj['key']
                filename = Path(key).name
                local_path = local_dir / filename
                
                # Skip if file already exists and has correct size
                if local_path.exists() and local_path.stat().st_size == obj['size']:
                    self.logger.info(f"Skipping {filename} - already exists")
                    success_count += 1
                    continue
                
                if self.download_file(key, local_path):
                    success_count += 1
                else:
                    error_count += 1
                
                # Log progress
                self.logger.log_extraction_progress("AWS S3", i + 1, len(matching_objects), filename)
                
                # Rate limiting
                time.sleep(0.1)
            
            self.logger.log_extraction_complete("AWS S3", len(matching_objects), success_count, error_count)
            return success_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error downloading files by pattern {pattern}: {str(e)}")
            raise
    
    def download_metadata_files(self, local_dir: Path) -> Tuple[int, int]:
        """Download metadata files (JSON and Parquet)"""
        try:
            self.logger.info("Downloading metadata files...")
            
            # Download JSON metadata
            json_success, json_errors = self.download_files_by_pattern(
                "metadata.json", 
                local_dir / "json"
            )
            
            # Download Parquet metadata
            parquet_success, parquet_errors = self.download_files_by_pattern(
                "metadata.parquet", 
                local_dir / "parquet"
            )
            
            total_success = json_success + parquet_success
            total_errors = json_errors + parquet_errors
            
            self.logger.info(f"Metadata download complete: {total_success} success, {total_errors} errors")
            return total_success, total_errors
            
        except Exception as e:
            self.logger.error(f"Error downloading metadata files: {str(e)}")
            raise
    
    def download_judgment_files(self, local_dir: Path, year: str = None) -> Tuple[int, int]:
        """Download judgment files (PDFs and compressed files)"""
        try:
            self.logger.info(f"Downloading judgment files for year: {year or 'all'}")
            
            # Build pattern based on year
            if year:
                pattern = f"year={year}"
            else:
                pattern = "year="
            
            # Download compressed files
            compressed_success, compressed_errors = self.download_files_by_pattern(
                f"data/zip/{pattern}", 
                local_dir / "compressed"
            )
            
            # Download PDF files
            pdf_success, pdf_errors = self.download_files_by_pattern(
                f"data/pdf/{pattern}", 
                local_dir / "pdfs"
            )
            
            total_success = compressed_success + pdf_success
            total_errors = compressed_errors + pdf_errors
            
            self.logger.info(f"Judgment files download complete: {total_success} success, {total_errors} errors")
            return total_success, total_errors
            
        except Exception as e:
            self.logger.error(f"Error downloading judgment files: {str(e)}")
            raise
    
    def extract_zip_files(self, zip_dir: Path, extract_dir: Path) -> int:
        """Extract all ZIP files in a directory"""
        try:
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
            raise
    
    def get_available_years(self) -> List[str]:
        """Get list of available years in the dataset"""
        try:
            objects = self.list_bucket_contents("data/zip/")
            years = set()
            
            for obj in objects:
                key = obj.get('key') or obj.get('Key')
                if key and "year=" in key:
                    year = key.split("year=")[1].split("/")[0]
                    years.add(year)
            
            return sorted(list(years))
            
        except Exception as e:
            self.logger.error(f"Error getting available years: {str(e)}")
            return []
    
    def get_dataset_info(self) -> Dict:
        """Get comprehensive information about the dataset"""
        try:
            self.logger.info("Gathering dataset information...")
            
            # Get all objects
            objects = self.list_bucket_contents()
            
            # Analyze by type
            metadata_files = [obj for obj in objects if "metadata" in obj['key']]
            judgment_files = [obj for obj in objects if "data/" in obj['key']]
            zip_files = [obj for obj in objects if obj['key'].endswith('.zip')]
            pdf_files = [obj for obj in objects if obj['key'].endswith('.pdf')]
            
            # Calculate total size
            total_size = sum(obj['size'] for obj in objects)
            
            # Get available years
            years = self.get_available_years()
            
            info = {
                "total_objects": len(objects),
                "total_size_mb": total_size / (1024 * 1024),
                "metadata_files": len(metadata_files),
                "judgment_files": len(judgment_files),
                "zip_files": len(zip_files),
                "pdf_files": len(pdf_files),
                "available_years": years,
                "last_updated": max(obj['last_modified'] for obj in objects) if objects else None
            }
            
            self.logger.info(f"Dataset info: {info}")
            return info
            
        except Exception as e:
            self.logger.error(f"Error getting dataset info: {str(e)}")
            return {}
