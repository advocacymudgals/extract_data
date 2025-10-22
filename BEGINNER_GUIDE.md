# 🐍 Python Beginner's Guide to Legal Data Extraction

Welcome! This guide will help you extract legal data even if you're new to Python.

## 📋 Prerequisites

Before we start, make sure you have:
- **Python 3.8 or higher** installed on your computer
- **Internet connection** for downloading data
- **Basic command line knowledge** (we'll guide you through this)

## 🚀 Step-by-Step Installation

### Step 1: Check if Python is Installed

Open your command prompt (Windows) or terminal (Mac/Linux) and type:
```bash
python --version
```

If Python is installed, you'll see something like `Python 3.9.7`. If not, download it from [python.org](https://www.python.org/downloads/).

### Step 2: Navigate to Your Project Folder

In your command prompt/terminal, navigate to the folder where you downloaded the project:
```bash
cd C:\Users\hp\Desktop\data
```

### Step 3: Install Dependencies (Automatic)

Run this command to automatically install everything you need:
```bash
python install_dependencies.py
```

This script will:
- ✅ Check your Python version
- ✅ Install all required packages
- ✅ Create necessary folders
- ✅ Set up the project structure

## 🔑 Setting Up Kaggle API (Required for Supreme Court Data)

### Step 1: Create Kaggle Account
1. Go to [kaggle.com](https://www.kaggle.com)
2. Sign up for a free account
3. Verify your email

### Step 2: Get API Credentials
1. Go to your Kaggle account settings: [kaggle.com/account](https://www.kaggle.com/account)
2. Scroll down to "API" section
3. Click "Create New API Token"
4. This downloads a file called `kaggle.json`

### Step 3: Place the File
1. Create a folder called `.kaggle` in your user directory:
   - **Windows**: `C:\Users\hp\.kaggle\`
   - **Mac/Linux**: `~/.kaggle/`
2. Move the `kaggle.json` file into this folder
3. Set file permissions (Mac/Linux only):
   ```bash
   chmod 600 ~/.kaggle/kaggle.json
   ```

## 🎯 How to Extract Data

### Option 1: Simple Extraction (Recommended for Beginners)

Run this single command to extract data from both sources:
```bash
python run_extraction.py
```

This will:
- ✅ Extract data from AWS (Indian High Court judgments)
- ✅ Extract data from Kaggle (Supreme Court judgments)
- ✅ Organize files automatically
- ✅ Validate the data
- ✅ Create backups
- ✅ Show progress in real-time

### Option 2: Advanced Extraction

If you want more control, use these commands:

#### Extract from AWS only (High Court judgments):
```bash
python main.py --source aws
```

#### Extract from Kaggle only (Supreme Court judgments):
```bash
python main.py --source kaggle
```

#### Extract specific years from AWS:
```bash
python main.py --source aws --years 2020 2021 2022
```

#### Extract with validation and backup:
```bash
python main.py --source both --validate --backup
```

## 📊 Understanding the Output

When you run the extraction, you'll see output like this:

```
============================================================
LEGAL DATA EXTRACTION TOOL
============================================================

Initializing data extractors...
✅ AWS extractor initialized successfully
✅ Kaggle extractor initialized successfully

Current Status:
- AWS Extractor: Available
- Kaggle Extractor: Available
- Total Files: 0
- Total Size: 0.00 MB

============================================================
STARTING DATA EXTRACTION
============================================================

🔄 Downloading metadata files...
✅ Downloaded metadata.json (2.5 MB)
🔄 Downloading judgment files...
✅ Downloaded judgments_2020.zip (150.2 MB)
✅ Downloaded judgments_2021.zip (180.5 MB)
...

============================================================
EXTRACTION RESULTS
============================================================
✅ EXTRACTION COMPLETED SUCCESSFULLY!

Duration: 15.32 minutes

✅ AWS Extraction:
   - Metadata Files: 5 success, 0 errors
   - Judgment Files: 25 success, 0 errors
   - Extracted Files: 25
   - Organized Files: 150

✅ Kaggle Extraction:
   - Downloaded Files: 3 success, 0 errors
   - Organized Files: 3

✅ Validation:
   - Total Files: 153
   - Valid Files: 153
   - Invalid Files: 0
   - Files with Warnings: 2

✅ Backup Created Successfully

============================================================
EXTRACTION COMPLETE
============================================================

Final Status:
- Total Files: 153
- Total Size: 2,450.75 MB

Data saved to: C:\Users\hp\Desktop\data\data
Logs available in: C:\Users\hp\Desktop\data\logs
```

## 📁 Where Your Data is Stored

After extraction, your data will be organized in these folders:

```
data/
├── indian_high_court/          # High Court judgments
│   ├── metadata/               # Information about the cases
│   ├── judgments/              # PDF files of judgments
│   │   ├── 2020/              # Judgments from 2020
│   │   ├── 2021/              # Judgments from 2021
│   │   └── ...
│   └── compressed/             # ZIP files
├── supreme_court/              # Supreme Court judgments
│   ├── raw_data/               # Original downloaded files
│   ├── processed_data/         # Cleaned and organized data
│   └── metadata/               # Information about the dataset
├── metadata/                   # Validation reports
├── backup/                     # Automatic backups
└── temp/                       # Temporary files (can be deleted)
```

## 🔍 Checking Your Data

### View File Count and Size:
```bash
python main.py --status
```

### Check Logs:
Look in the `logs/` folder for detailed information about what happened during extraction.

### View Validation Reports:
Check the `data/metadata/` folder for validation reports that show if your data is complete and correct.

## 🆘 Troubleshooting

### Problem: "Python is not recognized"
**Solution**: Python is not installed or not in your PATH. Download from [python.org](https://www.python.org/downloads/) and make sure to check "Add Python to PATH" during installation.

### Problem: "Kaggle API authentication failed"
**Solution**: 
1. Make sure you have a Kaggle account
2. Download the `kaggle.json` file from your account settings
3. Place it in the correct folder (see setup instructions above)

### Problem: "No space left on device"
**Solution**: The datasets are large (several GB). Make sure you have at least 5-10 GB of free space.

### Problem: "Network error" or "Connection timeout"
**Solution**: 
1. Check your internet connection
2. Try running the extraction again
3. The system will automatically retry failed downloads

### Problem: "Permission denied"
**Solution**: 
1. Make sure you're running the command from the correct folder
2. On Windows, try running Command Prompt as Administrator
3. On Mac/Linux, you might need to use `sudo` (but this is usually not necessary)

## 📞 Getting Help

If you encounter any issues:

1. **Check the logs**: Look in the `logs/` folder for error messages
2. **Run status check**: Use `python main.py --status` to see current state
3. **Try simple extraction**: Use `python run_extraction.py` for the easiest option
4. **Check file permissions**: Make sure you have write access to the project folder

## 🎉 Success!

Once the extraction is complete, you'll have:
- ✅ Legal judgment data from Indian High Courts (AWS)
- ✅ Legal judgment data from Supreme Court (Kaggle)
- ✅ Organized file structure
- ✅ Validated data integrity
- ✅ Automatic backups
- ✅ Detailed logs and reports

The data is now ready for analysis, research, or any other legal data processing you need!

## 🔄 Running Again

To extract new data or update existing data:
```bash
python run_extraction.py
```

The system will:
- Skip files that already exist
- Download only new or updated files
- Update your local data automatically
