"""
Test OCR with actual Django file upload simulation.
This will help identify the issue with real file processing.
"""

import os
import tempfile
from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from invoices.extractors.ocr_groq_extractor import OCRGroqExtractor

def test_with_sample_pdf():
    """Test OCR with a sample PDF file."""
    
    print("=" * 60)
    print("TESTING OCR WITH SAMPLE PDF")
    print("=" * 60)
    
    # Create a simple test PDF content (this is just text, not a real PDF)
    sample_text = """
    INVOICE
    Invoice Number: INV-2024-001
    Date: 01/15/2024
    Due Date: 02/15/2024
    Total Amount: $1,250.00
    Currency: USD
    
    Bill To:
    John Doe
    123 Main St
    City, State 12345
    
    Description: Web Development Services
    Amount: $1,250.00
    """
    
    # Create a temporary text file to simulate PDF content
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(sample_text)
        temp_file_path = f.name
    
    try:
        # Initialize OCR extractor
        extractor = OCRGroqExtractor()
        
        if not extractor.is_available():
            print("❌ OCR extractor not available")
            return False
        
        print(f"✓ Testing with file: {temp_file_path}")
        
        # Test OCR text extraction
        print("\n1. Testing OCR text extraction...")
        ocr_text = extractor._extract_text_with_ocr(temp_file_path)
        print(f"✓ OCR extracted {len(ocr_text)} characters")
        print(f"Sample text: {ocr_text[:200]}...")
        
        if len(ocr_text) > 50:
            # Test Groq parsing
            print("\n2. Testing Groq parsing...")
            result = extractor._parse_with_groq(ocr_text)
            print(f"✓ Groq result: {result}")
            
            if result and any(result.values()):
                print("✅ OCR + Groq pipeline is working!")
                return True
            else:
                print("❌ Groq parsing returned empty results")
                return False
        else:
            print("❌ OCR extracted insufficient text")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    finally:
        # Clean up
        if os.path.exists(temp_file_path):
            os.unlink(temp_file_path)


def test_django_upload_simulation():
    """Simulate Django file upload to test the full pipeline."""
    
    print("\n" + "=" * 60)
    print("TESTING DJANGO UPLOAD SIMULATION")
    print("=" * 60)
    
    try:
        # Import Django components
        from invoices.views import UploadInvoice
        from django.test import RequestFactory
        
        # Create a mock request
        factory = RequestFactory()
        
        # Create a simple text file to simulate PDF
        sample_content = b"""
        INVOICE
        Invoice Number: INV-2024-001
        Date: 01/15/2024
        Due Date: 02/15/2024
        Total Amount: $1,250.00
        Currency: USD
        """
        
        uploaded_file = SimpleUploadedFile(
            "test_invoice.txt",
            sample_content,
            content_type="text/plain"
        )
        
        # Create request
        request = factory.post('/upload/', {'pdf_file': uploaded_file})
        
        # Initialize view
        view = UploadInvoice()
        
        print("✓ Django components initialized")
        print("✓ Mock request created")
        
        # Test individual extractors
        print("\nTesting individual extractors:")
        
        # Test regex extractor
        regex_result = view.regex_extractor.extract("test_invoice.txt", pdf_text=sample_content.decode())
        print(f"✓ Regex result: {regex_result.get('invoice_number', 'N/A')}")
        
        # Test OCR extractor
        if view.ocr_groq_extractor.is_available():
            ocr_result = view.ocr_groq_extractor.extract("test_invoice.txt")
            print(f"✓ OCR result: {ocr_result.get('invoice_number', 'N/A')}")
        else:
            print("❌ OCR extractor not available")
        
        print("✅ Django upload simulation completed")
        return True
        
    except Exception as e:
        print(f"❌ Django simulation failed: {e}")
        return False


if __name__ == "__main__":
    print("Testing OCR with sample content...")
    
    # Test 1: Simple OCR test
    success1 = test_with_sample_pdf()
    
    # Test 2: Django simulation
    success2 = test_django_upload_simulation()
    
    if success1 and success2:
        print("\n🎉 All tests passed! OCR should be working.")
    else:
        print("\n❌ Some tests failed. Check the issues above.")





