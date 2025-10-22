#!/bin/bash

echo "============================================================"
echo "LEGAL DATA EXTRACTION TOOL - LINUX/MAC SHELL SCRIPT"
echo "============================================================"
echo

echo "Checking if Python is installed..."
if ! command -v python3 &> /dev/null; then
    if ! command -v python &> /dev/null; then
        echo "ERROR: Python is not installed"
        echo "Please install Python 3.8 or higher"
        echo "Ubuntu/Debian: sudo apt install python3 python3-pip"
        echo "Mac: brew install python3"
        exit 1
    else
        PYTHON_CMD="python"
    fi
else
    PYTHON_CMD="python3"
fi

echo "Python is installed!"
echo

echo "Installing dependencies..."
$PYTHON_CMD install_dependencies.py
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install dependencies"
    exit 1
fi

echo
echo "Dependencies installed successfully!"
echo

echo "Starting data extraction..."
echo "This may take several minutes depending on your internet speed..."
echo

$PYTHON_CMD run_extraction.py

echo
echo "============================================================"
echo "EXTRACTION COMPLETE!"
echo "============================================================"
echo
echo "Your data has been saved to the 'data' folder"
echo "Check the 'logs' folder for detailed information"
echo
