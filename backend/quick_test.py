"""
Quick test to check OCR text extraction vs Groq parsing.
Run this to quickly identify the issue.
"""

import os
from dotenv import load_dotenv

load_dotenv()

def quick_test():
    """Quick test to identify the issue."""
    
    print("=" * 50)
    print("QUICK OCR TEST")
    print("=" * 50)
    
    try:
        from invoices.extractors.ocr_groq_extractor import OCRGroqExtractor
        extractor = OCRGroqExtractor()
        
        print(f"✓ OCR extractor available: {extractor.is_available()}")
        
        if not extractor.is_available():
            print("❌ OCR extractor not available - check PaddleOCR installation")
            return
        
        # Test 1: Check if we can extract text from a PDF
        print("\n1. Testing OCR text extraction...")
        
        # Look for any PDF file
        pdf_files = []
        for root, dirs, files in os.walk('.'):
            for file in files:
                if file.lower().endswith('.pdf'):
                    pdf_files.append(os.path.join(root, file))
                    break
            if pdf_files:
                break
        
        if pdf_files:
            test_file = pdf_files[0]
            print(f"Testing with: {test_file}")
            
            try:
                ocr_text = extractor._extract_text_with_ocr(test_file)
                print(f"✓ OCR extracted {len(ocr_text)} characters")
                
                if len(ocr_text) > 50:
                    print(f"Sample text: {ocr_text[:200]}...")
                    
                    # Test 2: Check Groq parsing
                    print("\n2. Testing Groq parsing...")
                    result = extractor._parse_with_groq(ocr_text)
                    print(f"✓ Groq result: {result}")
                    
                    if result and any(result.values()):
                        print("✅ Both OCR and Groq are working!")
                    else:
                        print("❌ Groq parsing returned empty results")
                        print("This suggests the issue is with Groq parsing, not OCR")
                else:
                    print("❌ OCR extracted insufficient text")
                    print("This suggests the issue is with OCR text extraction")
                    
            except Exception as e:
                print(f"❌ OCR extraction failed: {e}")
        else:
            print("No PDF files found for testing")
            print("Place a PDF file in the project to test OCR")
            
            # Test with sample text anyway
            print("\n2. Testing Groq parsing with sample text...")
            sample_text = "INVOICE #12345\nDate: 12/25/2023\nTotal: $500.00"
            result = extractor._parse_with_groq(sample_text)
            print(f"✓ Groq result with sample: {result}")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")


if __name__ == "__main__":
    quick_test()





