"""
Quick test to check OCR with actual PDF processing.
This will simulate exactly what happens in the Django app.
"""

import os
import tempfile
import django
from dotenv import load_dotenv

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'invoice_project.settings')
django.setup()

load_dotenv()

def test_ocr_with_real_pdf():
    """Test OCR with actual PDF processing like in Django."""
    
    print("=" * 60)
    print("TESTING OCR WITH REAL PDF PROCESSING")
    print("=" * 60)
    
    try:
        from invoices.extractors.ocr_groq_extractor import OCRGroqExtractor
        
        # Initialize extractor exactly like in Django
        extractor = OCRGroqExtractor()
        
        if not extractor.is_available():
            print("❌ OCR extractor not available")
            return False
        
        print("✓ OCR extractor available")
        
        # Use the actual PDF file
        pdf_file_path = r"E:\codes\INVOICE_INTELLIGENCE\sample-invoice.pdf"
        
        if not os.path.exists(pdf_file_path):
            print(f"❌ PDF file not found: {pdf_file_path}")
            return False
        
        print(f"Testing with actual PDF: {pdf_file_path}")
        
        # Test OCR text extraction
        print("\n1. Testing OCR text extraction...")
        ocr_text = extractor._extract_text_with_ocr(pdf_file_path)
        print(f"✓ OCR extracted {len(ocr_text)} characters")
        
        if len(ocr_text) > 50:
            print(f"Sample text: {ocr_text[:200]}...")
            
            # Test Groq parsing
            print("\n2. Testing Groq parsing...")
            result = extractor._parse_with_groq(ocr_text)
            print(f"✓ Groq result: {result}")
            
            if result and any(result.values()):
                print("✅ OCR + Groq pipeline is working!")
                
                # Test full extraction
                print("\n3. Testing full extraction...")
                full_result = extractor.extract(pdf_file_path)
                print(f"✓ Full result: {full_result}")
                
                return True
            else:
                print("❌ Groq parsing returned empty results")
                return False
        else:
            print("❌ OCR extracted insufficient text")
            print(f"Text: {ocr_text}")
            return False
                
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_django_views_integration():
    """Test the actual Django views integration."""
    
    print("\n" + "=" * 60)
    print("TESTING DJANGO VIEWS INTEGRATION")
    print("=" * 60)
    
    try:
        from invoices.views import UploadInvoice
        
        # Initialize view exactly like Django does
        view = UploadInvoice()
        
        print("✓ Django view initialized")
        
        # Check OCR extractor
        if hasattr(view, 'ocr_groq_extractor'):
            ocr_extractor = view.ocr_groq_extractor
            print("✓ OCR extractor found in view")
            
            is_available = ocr_extractor.is_available()
            print(f"✓ OCR extractor available: {is_available}")
            
            if is_available:
                # Test with sample text
                sample_text = """
                INVOICE
                Invoice Number: INV-2024-001
                Date: 01/15/2024
                Due Date: 02/15/2024
                Total Amount: $1,250.00
                """
                
                result = ocr_extractor._parse_with_groq(sample_text)
                print(f"✓ Groq parsing result: {result}")
                
                if result and any(result.values()):
                    print("✅ Django views integration is working!")
                    return True
                else:
                    print("❌ Groq parsing failed in Django views")
                    return False
            else:
                print("❌ OCR extractor not available in Django views")
                return False
        else:
            print("❌ OCR extractor not found in Django views")
            return False
            
    except Exception as e:
        print(f"❌ Django views test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("Testing OCR with real PDF processing...")
    
    # Test 1: OCR with real PDF
    success1 = test_ocr_with_real_pdf()
    
    # Test 2: Django views integration
    success2 = test_django_views_integration()
    
    if success1 and success2:
        print("\n🎉 All tests passed! OCR should be working in Django.")
        print("If it's still not working, there might be a runtime issue during actual file upload.")
    else:
        print("\n❌ Some tests failed. Check the issues above.")
    
    import sys
    sys.exit(0 if (success1 and success2) else 1)
