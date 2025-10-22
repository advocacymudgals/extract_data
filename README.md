# Legal Data Extraction Project

A comprehensive Python tool for extracting legal judgment data from multiple sources including AWS S3 (Indian High Court Judgments) and Kaggle (Supreme Court Judgments).

## Features

- **Multi-Source Data Extraction**: Extract data from AWS S3 and Kaggle datasets
- **Automated Data Organization**: Organize extracted data into structured directories
- **Data Validation**: Comprehensive validation of extracted files
- **Backup Management**: Create and restore data backups
- **Progress Monitoring**: Real-time logging and status updates
- **Flexible Configuration**: Customizable settings for different use cases

## Data Sources

### 1. Indian High Court Judgments (AWS S3)
- **Source**: [Registry of Open Data on AWS](https://registry.opendata.aws/indian-high-court-judgments/)
- **Content**: Judgments from 25 Indian High Courts
- **Formats**: JSON metadata, Parquet files, PDF judgments, compressed archives
- **Update Frequency**: Quarterly

### 2. Supreme Court Judgments (Kaggle)
- **Source**: [Kaggle Dataset](https://www.kaggle.com/datasets/adarshsingh0903/legal-dataset-sc-judgments-india-19502024/data)
- **Content**: Supreme Court judgments from 1950-2024
- **Formats**: CSV, JSON, Parquet files
- **Update Frequency**: Bi-monthly

## Installation

### Prerequisites
- Python 3.8 or higher
- AWS CLI (for S3 access)
- Kaggle API credentials

### Setup

1. **Clone the repository**:
```bash
git clone <repository-url>
cd legal-data-extractor
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Configure Kaggle API** (for Kaggle data):
```bash
# Install kaggle package
pip install kaggle

# Create kaggle directory
mkdir ~/.kaggle

# Download your API credentials from Kaggle and place them in:
# ~/.kaggle/kaggle.json

# Set proper permissions
chmod 600 ~/.kaggle/kaggle.json
```

4. **Configure AWS CLI** (optional, for authenticated S3 access):
```bash
aws configure
```

## Usage

### Basic Usage

```bash
# Extract data from both sources
python main.py --source both

# Extract only AWS data
python main.py --source aws

# Extract only Kaggle data
python main.py --source kaggle

# Extract specific years from AWS
python main.py --source aws --years 2020 2021 2022

# Extract specific files from Kaggle
python main.py --source kaggle --files "judgments.csv" "metadata.json"

# Extract with validation and backup
python main.py --source both --validate --backup
```

### Advanced Usage

```bash
# Show current extraction status
python main.py --status

# Extract without organizing files
python main.py --source both --no-organize

# Extract without extracting ZIP files
python main.py --source aws --no-extract-zip
```

### Programmatic Usage

```python
from main import LegalDataExtractor

# Initialize extractor
extractor = LegalDataExtractor()

# Extract from AWS
aws_results = extractor.extract_aws_data(years=['2020', '2021'])

# Extract from Kaggle
kaggle_results = extractor.extract_kaggle_data()

# Validate data
validation_results = extractor.validate_extracted_data()

# Create backup
backup_success = extractor.create_data_backup()

# Get status
status = extractor.get_extraction_status()
```

## Project Structure

```
legal-data-extractor/
├── main.py                 # Main orchestrator
├── config.py              # Configuration settings
├── logger.py              # Logging utilities
├── aws_extractor.py       # AWS S3 data extractor
├── kaggle_extractor.py    # Kaggle data extractor
├── data_validator.py      # Data validation module
├── storage_manager.py     # Storage management
├── requirements.txt       # Python dependencies
├── setup.py              # Package setup
├── README.md             # This file
├── data/                 # Extracted data directory
│   ├── indian_high_court/    # High court judgments
│   ├── supreme_court/        # Supreme court judgments
│   ├── metadata/             # Metadata files
│   ├── backup/               # Data backups
│   └── temp/                 # Temporary files
└── logs/                 # Log files
    ├── data_extraction.log
    └── status_YYYYMMDD.log
```

## Configuration

The project uses `config.py` for all configuration settings. Key configurations include:

- **AWS Configuration**: S3 bucket settings, region, retry policies
- **Kaggle Configuration**: Dataset name, download settings
- **Storage Configuration**: Directory paths and organization
- **Validation Configuration**: File size limits, required columns
- **Performance Configuration**: Batch sizes, concurrency limits

## Data Organization

### High Court Data Structure
```
data/indian_high_court/
├── metadata/              # JSON and Parquet metadata
├── judgments/             # PDF judgments by year
│   ├── 2020/
│   ├── 2021/
│   └── ...
├── compressed/            # ZIP archives
└── extracted/             # Extracted files by year
```

### Supreme Court Data Structure
```
data/supreme_court/
├── raw_data/              # Original downloaded files
├── processed_data/        # Processed data files
├── metadata/              # Dataset metadata
└── documents/             # PDF and document files
```

## Validation

The system performs comprehensive validation including:

- **File Integrity**: Checksum verification, file size validation
- **Format Validation**: JSON, CSV, Parquet, PDF format checking
- **Content Validation**: Required columns, data types, missing values
- **Consistency Checks**: Cross-file validation, schema consistency

## Logging

The system provides detailed logging:

- **Console Output**: Real-time progress updates
- **File Logging**: Detailed logs in `logs/data_extraction.log`
- **Status Logging**: Daily status files in `logs/status_YYYYMMDD.log`
- **Validation Reports**: JSON reports in `data/metadata/`

## Error Handling

- **Retry Mechanisms**: Automatic retry for failed downloads
- **Graceful Degradation**: Continue processing even if some files fail
- **Comprehensive Error Logging**: Detailed error information
- **Recovery Options**: Resume interrupted extractions

## Performance

- **Concurrent Downloads**: Configurable parallel download limits
- **Memory Management**: Efficient handling of large datasets
- **Progress Tracking**: Real-time progress bars and status updates
- **Resource Optimization**: Configurable batch sizes and timeouts

## Troubleshooting

### Common Issues

1. **Kaggle API Authentication**:
   - Ensure `~/.kaggle/kaggle.json` exists and has correct permissions
   - Verify API credentials are valid

2. **AWS S3 Access**:
   - For public datasets, no authentication required
   - For private access, configure AWS CLI credentials

3. **Memory Issues**:
   - Reduce batch sizes in configuration
   - Process data in smaller chunks

4. **Network Issues**:
   - Increase timeout values in configuration
   - Check internet connectivity

### Getting Help

- Check log files in `logs/` directory
- Review validation reports in `data/metadata/`
- Use `--status` flag to check current state

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- [Registry of Open Data on AWS](https://registry.opendata.aws/) for providing the Indian High Court Judgments dataset
- [Kaggle](https://www.kaggle.com/) for hosting the Supreme Court Judgments dataset
- The legal data community for making these datasets available

## Changelog

### Version 1.0.0
- Initial release
- Support for AWS S3 and Kaggle data extraction
- Comprehensive data validation
- Automated data organization
- Backup and restore functionality
- Detailed logging and monitoring
