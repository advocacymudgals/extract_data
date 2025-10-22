"""
Storage Manager for organizing and managing extracted legal data
"""
import os
import shutil
import json
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import zipfile
import hashlib

from config import STORAGE_CONFIG, PERFORMANCE_CONFIG
from logger import get_logger

class StorageManager:
    """Manage local storage of extracted legal data with organized structure"""
    
    def __init__(self):
        self.logger = get_logger("storage_manager")
        self.storage_config = STORAGE_CONFIG
        self.performance_config = PERFORMANCE_CONFIG
        
        # Initialize storage directories
        self._initialize_storage_directories()
    
    def _initialize_storage_directories(self):
        """Create and initialize all storage directories"""
        try:
            for path_name, path in self.storage_config.items():
                path.mkdir(parents=True, exist_ok=True)
                self.logger.info(f"Initialized storage directory: {path}")
            
            # Create year-based subdirectories for better organization
            current_year = datetime.now().year
            for year in range(1950, current_year + 1):
                year_dir = self.storage_config["high_court_path"] / str(year)
                year_dir.mkdir(exist_ok=True)
                
                year_dir = self.storage_config["supreme_court_path"] / str(year)
                year_dir.mkdir(exist_ok=True)
            
            self.logger.info("Storage directories initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error initializing storage directories: {str(e)}")
            raise
    
    def organize_aws_data(self, source_dir: Path, target_dir: Path = None) -> bool:
        """Organize AWS S3 extracted data into proper structure"""
        try:
            if target_dir is None:
                target_dir = self.storage_config["high_court_path"]
            
            self.logger.info(f"Organizing AWS data from {source_dir} to {target_dir}")
            
            # Create organized structure
            organized_dirs = {
                'metadata': target_dir / 'metadata',
                'judgments': target_dir / 'judgments',
                'compressed': target_dir / 'compressed',
                'extracted': target_dir / 'extracted'
            }
            
            for dir_path in organized_dirs.values():
                dir_path.mkdir(parents=True, exist_ok=True)
            
            # Move files to appropriate directories
            moved_count = 0
            
            # Process metadata files
            for file_path in source_dir.rglob("*metadata*"):
                if file_path.is_file():
                    target_path = organized_dirs['metadata'] / file_path.name
                    self._move_file(file_path, target_path)
                    moved_count += 1
            
            # Process judgment files
            for file_path in source_dir.rglob("*.pdf"):
                if file_path.is_file():
                    # Try to extract year from filename or path
                    year = self._extract_year_from_path(file_path)
                    year_dir = organized_dirs['judgments'] / str(year)
                    year_dir.mkdir(exist_ok=True)
                    
                    target_path = year_dir / file_path.name
                    self._move_file(file_path, target_path)
                    moved_count += 1
            
            # Process compressed files
            for file_path in source_dir.rglob("*.zip"):
                if file_path.is_file():
                    target_path = organized_dirs['compressed'] / file_path.name
                    self._move_file(file_path, target_path)
                    moved_count += 1
            
            # Process extracted files
            for file_path in source_dir.rglob("*"):
                if file_path.is_file() and file_path.suffix.lower() in ['.json', '.csv', '.parquet']:
                    if 'metadata' not in file_path.name.lower():
                        year = self._extract_year_from_path(file_path)
                        year_dir = organized_dirs['extracted'] / str(year)
                        year_dir.mkdir(exist_ok=True)
                        
                        target_path = year_dir / file_path.name
                        self._move_file(file_path, target_path)
                        moved_count += 1
            
            self.logger.info(f"Organized {moved_count} files from AWS data")
            return True
            
        except Exception as e:
            self.logger.error(f"Error organizing AWS data: {str(e)}")
            return False
    
    def organize_kaggle_data(self, source_dir: Path, target_dir: Path = None) -> bool:
        """Organize Kaggle extracted data into proper structure"""
        try:
            if target_dir is None:
                target_dir = self.storage_config["supreme_court_path"]
            
            self.logger.info(f"Organizing Kaggle data from {source_dir} to {target_dir}")
            
            # Create organized structure
            organized_dirs = {
                'raw_data': target_dir / 'raw_data',
                'processed_data': target_dir / 'processed_data',
                'metadata': target_dir / 'metadata',
                'documents': target_dir / 'documents'
            }
            
            for dir_path in organized_dirs.values():
                dir_path.mkdir(parents=True, exist_ok=True)
            
            moved_count = 0
            
            # Process different file types
            for file_path in source_dir.rglob("*"):
                if file_path.is_file():
                    file_extension = file_path.suffix.lower()
                    
                    if file_extension in ['.csv', '.json', '.parquet', '.xlsx']:
                        # Check if it's metadata or data
                        if 'metadata' in file_path.name.lower():
                            target_path = organized_dirs['metadata'] / file_path.name
                        else:
                            target_path = organized_dirs['raw_data'] / file_path.name
                        
                        self._move_file(file_path, target_path)
                        moved_count += 1
                    
                    elif file_extension in ['.pdf', '.doc', '.docx', '.txt']:
                        target_path = organized_dirs['documents'] / file_path.name
                        self._move_file(file_path, target_path)
                        moved_count += 1
            
            self.logger.info(f"Organized {moved_count} files from Kaggle data")
            return True
            
        except Exception as e:
            self.logger.error(f"Error organizing Kaggle data: {str(e)}")
            return False
    
    def _move_file(self, source_path: Path, target_path: Path) -> bool:
        """Move file from source to target, handling conflicts"""
        try:
            # Create target directory if it doesn't exist
            target_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Handle file conflicts
            if target_path.exists():
                # Generate unique filename
                counter = 1
                stem = target_path.stem
                suffix = target_path.suffix
                parent = target_path.parent
                
                while target_path.exists():
                    target_path = parent / f"{stem}_{counter}{suffix}"
                    counter += 1
            
            # Move file
            shutil.move(str(source_path), str(target_path))
            self.logger.log_storage_operation("MOVE", str(target_path), "SUCCESS")
            return True
            
        except Exception as e:
            self.logger.error(f"Error moving file {source_path} to {target_path}: {str(e)}")
            return False
    
    def _extract_year_from_path(self, file_path: Path) -> int:
        """Extract year from file path or filename"""
        try:
            # Try to extract year from path
            path_str = str(file_path)
            
            # Look for year patterns in path
            import re
            year_patterns = [
                r'year=(\d{4})',
                r'/(\d{4})/',
                r'(\d{4})',
                r'(\d{2})'  # For 2-digit years
            ]
            
            for pattern in year_patterns:
                matches = re.findall(pattern, path_str)
                if matches:
                    year = int(matches[0])
                    # Convert 2-digit years to 4-digit
                    if year < 100:
                        year += 2000 if year < 50 else 1900
                    
                    # Validate year range
                    if 1950 <= year <= datetime.now().year:
                        return year
            
            # Default to current year if no year found
            return datetime.now().year
            
        except Exception:
            return datetime.now().year
    
    def create_backup(self, source_dir: Path, backup_name: str = None) -> bool:
        """Create backup of data directory"""
        try:
            if backup_name is None:
                backup_name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            backup_path = self.storage_config["backup_path"] / backup_name
            
            self.logger.info(f"Creating backup: {source_dir} -> {backup_path}")
            
            # Create backup directory
            backup_path.mkdir(parents=True, exist_ok=True)
            
            # Copy directory
            shutil.copytree(source_dir, backup_path, dirs_exist_ok=True)
            
            # Create backup metadata
            backup_metadata = {
                "backup_name": backup_name,
                "source_path": str(source_dir),
                "backup_path": str(backup_path),
                "created_at": datetime.now().isoformat(),
                "file_count": len(list(backup_path.rglob("*"))),
                "total_size_mb": sum(f.stat().st_size for f in backup_path.rglob("*") if f.is_file()) / (1024 * 1024)
            }
            
            metadata_file = backup_path / "backup_metadata.json"
            with open(metadata_file, 'w') as f:
                json.dump(backup_metadata, f, indent=2)
            
            self.logger.info(f"Backup created successfully: {backup_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating backup: {str(e)}")
            return False
    
    def restore_backup(self, backup_name: str, target_dir: Path) -> bool:
        """Restore data from backup"""
        try:
            backup_path = self.storage_config["backup_path"] / backup_name
            
            if not backup_path.exists():
                self.logger.error(f"Backup not found: {backup_path}")
                return False
            
            self.logger.info(f"Restoring backup: {backup_path} -> {target_dir}")
            
            # Create target directory
            target_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy backup to target
            shutil.copytree(backup_path, target_dir, dirs_exist_ok=True)
            
            self.logger.info(f"Backup restored successfully to: {target_dir}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error restoring backup: {str(e)}")
            return False
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics"""
        try:
            stats = {
                "timestamp": datetime.now().isoformat(),
                "directories": {},
                "total_files": 0,
                "total_size_mb": 0
            }
            
            for name, path in self.storage_config.items():
                if path.exists():
                    files = list(path.rglob("*"))
                    files = [f for f in files if f.is_file()]
                    
                    total_size = sum(f.stat().st_size for f in files)
                    
                    stats["directories"][name] = {
                        "path": str(path),
                        "file_count": len(files),
                        "size_mb": total_size / (1024 * 1024)
                    }
                    
                    stats["total_files"] += len(files)
                    stats["total_size_mb"] += total_size / (1024 * 1024)
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting storage stats: {str(e)}")
            return {}
    
    def cleanup_temp_files(self) -> int:
        """Clean up temporary files"""
        try:
            temp_dir = self.storage_config["temp_path"]
            if not temp_dir.exists():
                return 0
            
            removed_count = 0
            
            # Remove files older than 7 days
            cutoff_time = datetime.now().timestamp() - (7 * 24 * 60 * 60)
            
            for file_path in temp_dir.rglob("*"):
                if file_path.is_file() and file_path.stat().st_mtime < cutoff_time:
                    file_path.unlink()
                    removed_count += 1
            
            self.logger.info(f"Cleaned up {removed_count} temporary files")
            return removed_count
            
        except Exception as e:
            self.logger.error(f"Error cleaning up temp files: {str(e)}")
            return 0
    
    def compress_directory(self, source_dir: Path, output_path: Path = None) -> bool:
        """Compress a directory into a ZIP file"""
        try:
            if output_path is None:
                output_path = source_dir.parent / f"{source_dir.name}.zip"
            
            self.logger.info(f"Compressing directory: {source_dir} -> {output_path}")
            
            with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in source_dir.rglob("*"):
                    if file_path.is_file():
                        # Calculate relative path
                        arcname = file_path.relative_to(source_dir)
                        zipf.write(file_path, arcname)
            
            self.logger.info(f"Directory compressed successfully: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error compressing directory: {str(e)}")
            return False
    
    def create_data_index(self, data_dir: Path, index_file: Path = None) -> bool:
        """Create an index of all data files"""
        try:
            if index_file is None:
                index_file = data_dir / "data_index.json"
            
            self.logger.info(f"Creating data index: {index_file}")
            
            index_data = {
                "created_at": datetime.now().isoformat(),
                "data_directory": str(data_dir),
                "files": []
            }
            
            # Index all files
            for file_path in data_dir.rglob("*"):
                if file_path.is_file():
                    file_info = {
                        "name": file_path.name,
                        "path": str(file_path.relative_to(data_dir)),
                        "size_bytes": file_path.stat().st_size,
                        "size_mb": file_path.stat().st_size / (1024 * 1024),
                        "modified_at": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
                        "file_type": file_path.suffix.lower(),
                        "checksum": self._calculate_file_checksum(file_path)
                    }
                    index_data["files"].append(file_info)
            
            # Sort files by name
            index_data["files"].sort(key=lambda x: x["name"])
            index_data["total_files"] = len(index_data["files"])
            index_data["total_size_mb"] = sum(f["size_mb"] for f in index_data["files"])
            
            # Save index
            with open(index_file, 'w', encoding='utf-8') as f:
                json.dump(index_data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Data index created: {len(index_data['files'])} files indexed")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating data index: {str(e)}")
            return False
    
    def _calculate_file_checksum(self, file_path: Path) -> str:
        """Calculate MD5 checksum of a file"""
        try:
            hash_md5 = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            return ""
    
    def verify_data_integrity(self, data_dir: Path, index_file: Path = None) -> Dict[str, Any]:
        """Verify data integrity using checksums"""
        try:
            if index_file is None:
                index_file = data_dir / "data_index.json"
            
            if not index_file.exists():
                self.logger.error(f"Index file not found: {index_file}")
                return {"error": "Index file not found"}
            
            # Load index
            with open(index_file, 'r') as f:
                index_data = json.load(f)
            
            verification_result = {
                "timestamp": datetime.now().isoformat(),
                "total_files": len(index_data["files"]),
                "verified_files": 0,
                "corrupted_files": 0,
                "missing_files": 0,
                "issues": []
            }
            
            # Verify each file
            for file_info in index_data["files"]:
                file_path = data_dir / file_info["path"]
                
                if not file_path.exists():
                    verification_result["missing_files"] += 1
                    verification_result["issues"].append(f"Missing file: {file_info['path']}")
                    continue
                
                # Check file size
                actual_size = file_path.stat().st_size
                if actual_size != file_info["size_bytes"]:
                    verification_result["corrupted_files"] += 1
                    verification_result["issues"].append(f"Size mismatch: {file_info['path']}")
                    continue
                
                # Check checksum
                actual_checksum = self._calculate_file_checksum(file_path)
                if actual_checksum and file_info["checksum"] and actual_checksum != file_info["checksum"]:
                    verification_result["corrupted_files"] += 1
                    verification_result["issues"].append(f"Checksum mismatch: {file_info['path']}")
                    continue
                
                verification_result["verified_files"] += 1
            
            self.logger.info(f"Data integrity verification complete: {verification_result['verified_files']}/{verification_result['total_files']} files verified")
            return verification_result
            
        except Exception as e:
            self.logger.error(f"Error verifying data integrity: {str(e)}")
            return {"error": str(e)}
