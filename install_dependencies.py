"""
Script to install and verify all dependencies for the Legal Data Extraction Project
"""
import subprocess
import sys
import os
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"   Error: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    print("🐍 Checking Python version...")
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} is not compatible")
        print("   Required: Python 3.8 or higher")
        return False

def install_pip_packages():
    """Install required pip packages"""
    print("\n📦 Installing Python packages...")
    
    # Upgrade pip first
    if not run_command(f"{sys.executable} -m pip install --upgrade pip", "Upgrading pip"):
        return False
    
    # Install requirements
    if not run_command(f"{sys.executable} -m pip install -r requirements.txt", "Installing requirements"):
        return False
    
    return True

def setup_kaggle():
    """Setup Kaggle API"""
    print("\n🔑 Setting up Kaggle API...")
    
    kaggle_dir = Path.home() / ".kaggle"
    kaggle_json = kaggle_dir / "kaggle.json"
    
    if kaggle_json.exists():
        print("✅ Kaggle API credentials already exist")
        return True
    
    print("⚠️  Kaggle API credentials not found")
    print("   Please follow these steps:")
    print("   1. Go to https://www.kaggle.com/account")
    print("   2. Click 'Create New API Token'")
    print("   3. Download the kaggle.json file")
    print("   4. Place it in ~/.kaggle/kaggle.json")
    print("   5. Set permissions: chmod 600 ~/.kaggle/kaggle.json")
    
    return False

def setup_aws():
    """Setup AWS CLI (optional)"""
    print("\n☁️  Setting up AWS CLI...")
    
    try:
        result = subprocess.run(["aws", "--version"], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ AWS CLI is already installed")
            return True
    except FileNotFoundError:
        pass
    
    print("⚠️  AWS CLI not found")
    print("   For public datasets, AWS CLI is not required")
    print("   For private access, install AWS CLI:")
    print("   - Windows: https://aws.amazon.com/cli/")
    print("   - Linux/Mac: pip install awscli")
    
    return False

def create_directories():
    """Create necessary directories"""
    print("\n📁 Creating project directories...")
    
    directories = [
        "data",
        "data/indian_high_court",
        "data/supreme_court", 
        "data/metadata",
        "data/backup",
        "data/temp",
        "logs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    return True

def verify_installation():
    """Verify that all components are working"""
    print("\n🔍 Verifying installation...")
    
    try:
        # Test imports
        import boto3
        print("✅ boto3 imported successfully")
        
        import pandas
        print("✅ pandas imported successfully")
        
        import kaggle
        print("✅ kaggle imported successfully")
        
        import tqdm
        print("✅ tqdm imported successfully")
        
        # Test project modules
        from config import STORAGE_CONFIG
        print("✅ Project configuration loaded")
        
        from logger import get_logger
        logger = get_logger("test")
        print("✅ Logging system working")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Verification error: {e}")
        return False

def main():
    """Main installation function"""
    print("=" * 60)
    print("LEGAL DATA EXTRACTION PROJECT - INSTALLATION")
    print("=" * 60)
    
    success = True
    
    # Check Python version
    if not check_python_version():
        success = False
    
    # Install pip packages
    if success and not install_pip_packages():
        success = False
    
    # Setup Kaggle
    if success:
        setup_kaggle()
    
    # Setup AWS
    if success:
        setup_aws()
    
    # Create directories
    if success and not create_directories():
        success = False
    
    # Verify installation
    if success and not verify_installation():
        success = False
    
    print("\n" + "=" * 60)
    if success:
        print("✅ INSTALLATION COMPLETED SUCCESSFULLY!")
        print("\nNext steps:")
        print("1. Configure Kaggle API credentials if not done already")
        print("2. Run: python run_extraction.py")
        print("3. Or run: python main.py --help for more options")
    else:
        print("❌ INSTALLATION FAILED!")
        print("\nPlease check the errors above and try again.")
        sys.exit(1)
    
    print("=" * 60)

if __name__ == "__main__":
    main()
