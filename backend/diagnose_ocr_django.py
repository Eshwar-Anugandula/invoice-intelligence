"""
Diagnostic script to check OCR extractor in Django context.
This will help identify why OCR is not working in the main app.
"""

import os
import sys
import django
from dotenv import load_dotenv

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'invoice_project.settings')
django.setup()

load_dotenv()

def diagnose_ocr_in_django():
    """Diagnose OCR extractor in Django context."""
    
    print("=" * 60)
    print("OCR EXTRACTOR DIAGNOSTIC IN DJANGO CONTEXT")
    print("=" * 60)
    
    try:
        # Import the OCR extractor
        from invoices.extractors.ocr_groq_extractor import OCRGroqExtractor
        print("✓ OCRGroqExtractor imported successfully")
        
        # Initialize the extractor
        print("\nInitializing OCR extractor...")
        extractor = OCRGroqExtractor()
        print("✓ OCRGroqExtractor initialized")
        
        # Check availability
        is_available = extractor.is_available()
        print(f"✓ OCR extractor available: {is_available}")
        
        if not is_available:
            print("\n❌ OCR extractor is not available!")
            print("Checking individual components:")
            
            # Check Groq client
            if hasattr(extractor, 'groq_client') and extractor.groq_client:
                print("✓ Groq client: Available")
            else:
                print("❌ Groq client: Not available")
                print(f"  API Key: {'Set' if os.environ.get('GROQ_API_KEY') else 'Not set'}")
            
            # Check OCR
            if hasattr(extractor, 'ocr') and extractor.ocr:
                print("✓ PaddleOCR: Available")
            else:
                print("❌ PaddleOCR: Not available")
                print("  This is likely the issue!")
                
                # Try to initialize PaddleOCR manually
                print("\nTrying to initialize PaddleOCR manually...")
                try:
                    from paddleocr import PaddleOCR
                    test_ocr = PaddleOCR(use_textline_orientation=True, lang='en')
                    print("✓ PaddleOCR can be initialized manually")
                    
                    # Test OCR call
                    print("Testing OCR call...")
                    # We can't test with actual image without a file, but we can check if the method exists
                    if hasattr(test_ocr, 'ocr'):
                        print("✓ OCR method exists")
                    else:
                        print("❌ OCR method not found")
                        
                except Exception as e:
                    print(f"❌ PaddleOCR manual initialization failed: {e}")
        else:
            print("\n✅ OCR extractor is available!")
            
            # Test with sample text
            print("\nTesting Groq parsing with sample text...")
            sample_text = """
            INVOICE
            Invoice Number: INV-2024-001
            Date: 01/15/2024
            Due Date: 02/15/2024
            Total Amount: $1,250.00
            """
            
            try:
                result = extractor._parse_with_groq(sample_text)
                print(f"✓ Groq parsing result: {result}")
                
                if result and any(result.values()):
                    print("✅ Groq parsing is working!")
                else:
                    print("❌ Groq parsing returned empty results")
                    
            except Exception as e:
                print(f"❌ Groq parsing failed: {e}")
        
        # Check if the extractor is being used in views
        print("\n" + "-" * 40)
        print("CHECKING VIEWS INTEGRATION")
        print("-" * 40)
        
        try:
            from invoices.views import UploadInvoice
            view = UploadInvoice()
            
            if hasattr(view, 'ocr_groq_extractor'):
                print("✓ OCR extractor is initialized in views")
                view_available = view.ocr_groq_extractor.is_available()
                print(f"✓ OCR extractor available in views: {view_available}")
                
                if not view_available:
                    print("❌ OCR extractor not available in views!")
                    print("This explains why OCR is not working in the main app")
                else:
                    print("✅ OCR extractor should be working in views")
            else:
                print("❌ OCR extractor not found in views")
                
        except Exception as e:
            print(f"❌ Error checking views: {e}")
        
        return is_available
        
    except Exception as e:
        print(f"❌ Diagnostic failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("Starting OCR diagnostic in Django context...")
    
    success = diagnose_ocr_in_django()
    
    if success:
        print("\n🎉 OCR extractor should be working!")
        print("If it's still not working, check the Django logs for runtime errors.")
    else:
        print("\n❌ OCR extractor has issues that need fixing.")
        print("Check the error messages above for specific problems.")
    
    sys.exit(0 if success else 1)





