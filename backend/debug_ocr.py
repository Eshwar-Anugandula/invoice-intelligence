"""
Debug script to test OCR extraction pipeline step by step.
This will help identify where the extraction is failing.
"""

import os
import sys
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def debug_ocr_pipeline():
    """Debug the OCR extraction pipeline step by step."""
    
    print("=" * 60)
    print("OCR EXTRACTION PIPELINE DEBUG")
    print("=" * 60)
    
    # Test 1: Check if OCR extractor can be imported
    try:
        from invoices.extractors.ocr_groq_extractor import OCRGroqExtractor
        print("✓ OCRGroqExtractor imported successfully")
    except Exception as e:
        print(f"❌ ERROR: Failed to import OCRGroqExtractor: {e}")
        return False
    
    # Test 2: Initialize OCR extractor
    try:
        extractor = OCRGroqExtractor()
        print("✓ OCRGroqExtractor initialized")
    except Exception as e:
        print(f"❌ ERROR: Failed to initialize OCRGroqExtractor: {e}")
        return False
    
    # Test 3: Check availability
    is_available = extractor.is_available()
    print(f"✓ OCR extractor available: {is_available}")
    
    if not is_available:
        print("❌ OCR extractor not available - check PaddleOCR and Groq setup")
        return False
    
    # Test 4: Test with sample text (simulate OCR output)
    print("\n" + "-" * 40)
    print("TESTING GROQ PARSING WITH SAMPLE TEXT")
    print("-" * 40)
    
    sample_text = """
    INVOICE
    Invoice Number: INV-2024-001
    Date: 01/15/2024
    Due Date: 02/15/2024
    Total Amount: $1,250.00
    Currency: USD
    """
    
    try:
        # Test Groq parsing directly
        result = extractor._parse_with_groq(sample_text)
        print("✓ Groq parsing test:")
        print(json.dumps(result, indent=2))
        
        if result and any(result.values()):
            print("✅ Groq parsing is working!")
        else:
            print("❌ Groq parsing returned empty results")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: Groq parsing failed: {e}")
        return False
    
    # Test 5: Test OCR text extraction (if we have a test file)
    print("\n" + "-" * 40)
    print("TESTING OCR TEXT EXTRACTION")
    print("-" * 40)
    
    # Look for test PDF files
    test_files = []
    for root, dirs, files in os.walk('.'):
        for file in files:
            if file.lower().endswith('.pdf'):
                test_files.append(os.path.join(root, file))
                if len(test_files) >= 3:  # Limit to 3 files
                    break
    
    if test_files:
        print(f"Found {len(test_files)} PDF files for testing:")
        for i, file in enumerate(test_files):
            print(f"  {i+1}. {file}")
        
        # Test with first PDF
        test_file = test_files[0]
        print(f"\nTesting OCR extraction with: {test_file}")
        
        try:
            ocr_text = extractor._extract_text_with_ocr(test_file)
            print(f"✓ OCR extracted {len(ocr_text)} characters")
            print(f"First 200 chars: {ocr_text[:200]}...")
            
            if len(ocr_text) > 50:
                # Test full extraction
                result = extractor.extract(test_file)
                print("\n✓ Full extraction result:")
                print(json.dumps(result, indent=2))
                
                if result and result.get('invoice_number'):
                    print("✅ Full extraction is working!")
                else:
                    print("❌ Full extraction returned empty results")
                    print("This suggests the OCR text isn't being parsed correctly by Groq")
            else:
                print("❌ OCR extracted insufficient text")
                
        except Exception as e:
            print(f"❌ ERROR: OCR extraction failed: {e}")
            return False
    else:
        print("No PDF files found for testing OCR extraction")
        print("Place a PDF file in the project directory to test OCR")
    
    print("\n" + "=" * 60)
    print("DEBUG COMPLETE")
    print("=" * 60)
    return True


def test_groq_prompt():
    """Test the Groq prompt specifically."""
    
    print("\n" + "=" * 60)
    print("GROQ PROMPT TEST")
    print("=" * 60)
    
    try:
        from invoices.extractors.ocr_groq_extractor import OCRGroqExtractor
        extractor = OCRGroqExtractor()
        
        sample_text = """
        INVOICE #12345
        Date: 12/25/2023
        Due: 01/25/2024
        Total: $500.00
        """
        
        prompt = extractor._build_groq_prompt(sample_text)
        print("Generated prompt:")
        print("-" * 40)
        print(prompt)
        print("-" * 40)
        
        # Test the prompt with Groq
        result = extractor._parse_with_groq(sample_text)
        print("\nGroq response:")
        print(json.dumps(result, indent=2))
        
    except Exception as e:
        print(f"❌ ERROR: Prompt test failed: {e}")


if __name__ == "__main__":
    print("Starting OCR pipeline debug...")
    
    # We're already in the backend directory, no need to change
    # os.chdir('backend')  # Remove this line
    
    # Run debug
    success = debug_ocr_pipeline()
    
    # Test prompt
    test_groq_prompt()
    
    if success:
        print("\n🎉 Debug completed successfully!")
    else:
        print("\n❌ Debug found issues that need fixing.")
    
    sys.exit(0 if success else 1)
