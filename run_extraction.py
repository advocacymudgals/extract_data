"""
Simple script to run the legal data extraction with predefined settings
"""
import sys
from pathlib import Path
from main import LegalDataExtractor

def run_simple_extraction():
    """Run a simple extraction with default settings"""
    print("=" * 60)
    print("LEGAL DATA EXTRACTION TOOL")
    print("=" * 60)
    print()
    
    try:
        # Initialize extractor
        print("Initializing data extractors...")
        extractor = LegalDataExtractor()
        
        # Show current status
        print("\nCurrent Status:")
        status = extractor.get_extraction_status()
        print(f"- AWS Extractor: {'Available' if status['extractors_available']['aws'] else 'Not Available'}")
        print(f"- Kaggle Extractor: {'Available' if status['extractors_available']['kaggle'] else 'Not Available'}")
        
        # Show storage stats
        storage_stats = status['storage_stats']
        if storage_stats:
            print(f"- Total Files: {storage_stats['total_files']}")
            print(f"- Total Size: {storage_stats['total_size_mb']:.2f} MB")
        
        print("\n" + "=" * 60)
        print("STARTING DATA EXTRACTION")
        print("=" * 60)
        
        # Run full extraction
        results = extractor.run_full_extraction()
        
        print("\n" + "=" * 60)
        print("EXTRACTION RESULTS")
        print("=" * 60)
        
        if results.get('overall_success'):
            print("✅ EXTRACTION COMPLETED SUCCESSFULLY!")
        else:
            print("❌ EXTRACTION COMPLETED WITH ISSUES")
        
        print(f"\nDuration: {results.get('duration_minutes', 0):.2f} minutes")
        
        # AWS Results
        if results.get('aws_extraction'):
            aws = results['aws_extraction']
            if 'error' in aws:
                print(f"\n❌ AWS Extraction: {aws['error']}")
            else:
                print(f"\n✅ AWS Extraction:")
                print(f"   - Metadata Files: {aws.get('metadata_files', {}).get('success', 0)} success, {aws.get('metadata_files', {}).get('errors', 0)} errors")
                print(f"   - Judgment Files: {aws.get('judgment_files', {}).get('success', 0)} success, {aws.get('judgment_files', {}).get('errors', 0)} errors")
                print(f"   - Extracted Files: {aws.get('extracted_files', 0)}")
                print(f"   - Organized Files: {aws.get('organized_files', 0)}")
        
        # Kaggle Results
        if results.get('kaggle_extraction'):
            kaggle = results['kaggle_extraction']
            if 'error' in kaggle:
                print(f"\n❌ Kaggle Extraction: {kaggle['error']}")
            else:
                print(f"\n✅ Kaggle Extraction:")
                print(f"   - Downloaded Files: {kaggle.get('downloaded_files', {}).get('success', 0)} success, {kaggle.get('downloaded_files', {}).get('errors', 0)} errors")
                print(f"   - Organized Files: {kaggle.get('organized_files', 0)}")
        
        # Validation Results
        if results.get('validation'):
            validation = results['validation']
            if 'error' in validation:
                print(f"\n❌ Validation: {validation['error']}")
            else:
                print(f"\n✅ Validation:")
                print(f"   - Total Files: {validation.get('total_files', 0)}")
                print(f"   - Valid Files: {validation.get('valid_files', 0)}")
                print(f"   - Invalid Files: {validation.get('invalid_files', 0)}")
                print(f"   - Files with Warnings: {validation.get('files_with_warnings', 0)}")
        
        # Backup Results
        if results.get('backup_created'):
            print(f"\n✅ Backup Created Successfully")
        else:
            print(f"\n❌ Backup Creation Failed")
        
        print("\n" + "=" * 60)
        print("EXTRACTION COMPLETE")
        print("=" * 60)
        
        # Show final status
        print("\nFinal Status:")
        final_status = extractor.get_extraction_status()
        final_storage = final_status['storage_stats']
        if final_storage:
            print(f"- Total Files: {final_storage['total_files']}")
            print(f"- Total Size: {final_storage['total_size_mb']:.2f} MB")
        
        print(f"\nData saved to: {Path.cwd() / 'data'}")
        print(f"Logs available in: {Path.cwd() / 'logs'}")
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        print("\nPlease check the logs for more details.")
        sys.exit(1)

if __name__ == "__main__":
    run_simple_extraction()
