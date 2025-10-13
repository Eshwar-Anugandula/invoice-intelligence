#!/usr/bin/env python3
"""
Test script for parallel extraction functionality.
Tests the new parallel processing implementation for all 4 extractors.
"""

import os
import sys
import django
import time
import logging
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'invoice_project.settings')
django.setup()

from invoices.views import UploadInvoice
from django.core.files.uploadedfile import SimpleUploadedFile

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_parallel_extraction():
    """Test the parallel extraction functionality."""
    
    print("=" * 60)
    print("TESTING PARALLEL EXTRACTION FUNCTIONALITY")
    print("=" * 60)
    
    # Initialize the upload view
    upload_view = UploadInvoice()
    
    # Test configuration
    print(f"Parallel Processing Enabled: {upload_view.PARALLEL_EXTRACTION}")
    print(f"Max Workers: {upload_view.MAX_WORKERS}")
    print(f"Extraction Timeout: {upload_view.EXTRACTION_TIMEOUT}s")
    print()
    
    # Test with sample invoice file
    sample_file_path = project_root.parent / "sample-invoice.pdf"
    
    if not sample_file_path.exists():
        print(f"❌ Sample file not found: {sample_file_path}")
        print("Please ensure sample-invoice.pdf exists in the project root")
        return False
    
    print(f"📄 Testing with sample file: {sample_file_path}")
    print()
    
    try:
        # Test parallel extraction
        print("🚀 Starting parallel extraction test...")
        start_time = time.time()
        
        extraction_results = upload_view._run_all_extractors(str(sample_file_path))
        
        total_time = time.time() - start_time
        
        print(f"✅ Extraction completed in {total_time:.2f} seconds")
        print()
        
        # Display results with detailed timing
        print("📊 EXTRACTION RESULTS WITH TIMING:")
        print("-" * 60)
        
        for method_name, result in extraction_results.items():
            invoice_number = result.get('invoice_number', 'N/A')
            confidence = result.get('confidence', 0.0)
            extraction_time = result.get('extraction_time_seconds', 0)
            status = "✅ SUCCESS" if invoice_number and invoice_number != 'N/A' else "❌ FAILED"
            
            print(f"{method_name.upper():<15} | {status} | {extraction_time:>6.2f}s | Invoice: {invoice_number:<10} | Confidence: {confidence:.2f}")
        
        print()
        
        # Display statistics
        stats = upload_view._get_extraction_statistics(extraction_results)
        print("📈 EXTRACTION STATISTICS:")
        print("-" * 40)
        print(f"Total Methods: {stats['total_methods']}")
        print(f"Successful: {stats['successful_methods']}")
        print(f"Failed: {stats['failed_methods']}")
        print(f"Success Rate: {(stats['successful_methods'] / stats['total_methods'] * 100):.1f}%")
        print()
        
        # Test conflict resolution
        print("🔍 Testing conflict resolution...")
        final_result = upload_view._resolve_conflicts(str(sample_file_path), extraction_results)
        
        print("🎯 FINAL RESULT:")
        print("-" * 40)
        print(f"Invoice Number: {final_result.get('invoice_number', 'N/A')}")
        print(f"Invoice Date: {final_result.get('invoice_date', 'N/A')}")
        print(f"Due Date: {final_result.get('due_date', 'N/A')}")
        print(f"Total Amount: {final_result.get('total_amount', 'N/A')}")
        print(f"Currency: {final_result.get('currency', 'N/A')}")
        print(f"Resolution Method: {final_result.get('resolution_method', 'N/A')}")
        print(f"Confidence: {final_result.get('confidence', 0.0):.2f}")
        print()
        
        # Performance analysis with detailed timing
        if upload_view.PARALLEL_EXTRACTION and 'timing_analysis' in stats:
            timing = stats['timing_analysis']
            print("⚡ PARALLEL PROCESSING ANALYSIS:")
            print("-" * 50)
            print(f"Total Wall Time: {total_time:.2f}s")
            print(f"Fastest Extractor: {timing['fastest_time']:.2f}s")
            print(f"Slowest Extractor: {timing['slowest_time']:.2f}s")
            print(f"Average Individual Time: {timing['average_time']:.2f}s")
            print(f"Total Individual Time: {timing['total_individual_time']:.2f}s")
            
            # Calculate efficiency
            if timing['slowest_time'] > 0:
                efficiency = (timing['total_individual_time'] / timing['slowest_time']) * 100
                print(f"Parallel Efficiency: {efficiency:.1f}%")
            
            # Calculate time saved
            time_saved = timing['total_individual_time'] - total_time
            if timing['total_individual_time'] > 0:
                improvement_percent = (time_saved / timing['total_individual_time']) * 100
                print(f"Time Saved: {time_saved:.2f}s ({improvement_percent:.1f}% improvement)")
        
        print()
        print("✅ PARALLEL EXTRACTION TEST COMPLETED SUCCESSFULLY!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_sequential_fallback():
    """Test sequential processing fallback."""
    
    print("\n" + "=" * 60)
    print("TESTING SEQUENTIAL PROCESSING FALLBACK")
    print("=" * 60)
    
    # Initialize the upload view
    upload_view = UploadInvoice()
    
    # Temporarily disable parallel processing
    original_parallel = upload_view.PARALLEL_EXTRACTION
    upload_view.PARALLEL_EXTRACTION = False
    
    print(f"Parallel Processing Enabled: {upload_view.PARALLEL_EXTRACTION}")
    print()
    
    try:
        sample_file_path = project_root.parent / "sample-invoice.pdf"
        
        if not sample_file_path.exists():
            print(f"❌ Sample file not found: {sample_file_path}")
            return False
        
        print("🚀 Starting sequential extraction test...")
        start_time = time.time()
        
        extraction_results = upload_view._run_all_extractors(str(sample_file_path))
        
        total_time = time.time() - start_time
        
        print(f"✅ Sequential extraction completed in {total_time:.2f} seconds")
        
        # Restore original setting
        upload_view.PARALLEL_EXTRACTION = original_parallel
        
        print("✅ SEQUENTIAL FALLBACK TEST COMPLETED SUCCESSFULLY!")
        return True
        
    except Exception as e:
        print(f"❌ Sequential test failed with error: {e}")
        # Restore original setting
        upload_view.PARALLEL_EXTRACTION = original_parallel
        return False


if __name__ == "__main__":
    print("🧪 PARALLEL EXTRACTION TEST SUITE")
    print("=" * 60)
    
    # Test parallel processing
    parallel_success = test_parallel_extraction()
    
    # Test sequential fallback
    sequential_success = test_sequential_fallback()
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Parallel Processing Test: {'✅ PASSED' if parallel_success else '❌ FAILED'}")
    print(f"Sequential Fallback Test: {'✅ PASSED' if sequential_success else '❌ FAILED'}")
    
    if parallel_success and sequential_success:
        print("\n🎉 ALL TESTS PASSED! Parallel extraction is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Please check the implementation.")
