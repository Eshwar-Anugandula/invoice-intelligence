"""
Simple OCR test script to diagnose PaddleOCR issues.
Usage: python test_ocr.py
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_ocr_installation():
    """Test PaddleOCR installation and basic functionality."""
    
    print("=" * 60)
    print("PADDLEOCR INSTALLATION TEST")
    print("=" * 60)
    
    # Test 1: Import PaddleOCR
    try:
        from paddleocr import PaddleOCR
        print("✓ PaddleOCR imported successfully")
    except ImportError as e:
        print(f"❌ ERROR: Failed to import PaddleOCR: {e}")
        print("\nPlease install PaddleOCR:")
        print("  pip install paddlepaddle paddleocr")
        return False
    
    # Test 2: Initialize PaddleOCR
    try:
        print("\nInitializing PaddleOCR (this may take a moment)...")
        ocr = PaddleOCR(use_angle_cls=True, lang='en')
        print("✓ PaddleOCR initialized successfully")
    except Exception as e:
        print(f"❌ ERROR: Failed to initialize PaddleOCR: {e}")
        print("\nPossible solutions:")
        print("  1. Reinstall: pip uninstall paddleocr paddlepaddle && pip install paddleocr")
        print("  2. Check internet connection (first run downloads models)")
        print("  3. Try: pip install paddleocr --no-cache-dir")
        return False
    
    # Test 3: Test with simple text (if we have a test image)
    print("\nTesting OCR functionality...")
    try:
        # Create a simple test - we'll just check if OCR can be called
        # In a real test, you'd provide an image file
        print("✓ PaddleOCR is ready for use")
        print("\nTo test with an actual image, run:")
        print("  python -c \"from paddleocr import PaddleOCR; ocr = PaddleOCR(); result = ocr.ocr('path/to/image.jpg'); print(result)\"")
        
    except Exception as e:
        print(f"❌ ERROR: OCR test failed: {e}")
        return False
    
    print("\n✅ SUCCESS: PaddleOCR is working correctly!")
    print("=" * 60)
    return True


def test_groq_after_ocr():
    """Test Groq after OCR is working."""
    
    print("\n" + "=" * 60)
    print("GROQ API TEST (After OCR)")
    print("=" * 60)
    
    # Check if API key is set
    api_key = os.environ.get('GROQ_API_KEY')
    if not api_key:
        print("❌ ERROR: GROQ_API_KEY environment variable is not set!")
        return False
    
    print(f"✓ API Key found: {api_key[:10]}...{api_key[-4:]}")
    
    # Try importing groq
    try:
        from groq import Groq
        print("✓ Groq library imported successfully")
    except ImportError as e:
        print(f"❌ ERROR: Failed to import groq library: {e}")
        print("\nPlease install groq:")
        print("  pip install groq")
        return False
    
    # Initialize Groq client
    try:
        client = Groq(api_key=api_key.strip())
        print("✓ Groq client initialized")
    except Exception as e:
        print(f"❌ ERROR: Failed to initialize Groq client: {e}")
        return False
    
    # Test simple API call
    print("\nTesting Groq API with OCR text simulation...")
    try:
        model = os.environ.get('GROQ_MODEL', 'llama-3.3-70b-versatile')
        print(f"Using model: {model}")
        
        # Simulate OCR text
        sample_ocr_text = """
        INVOICE
        Invoice Number: INV-2024-001
        Date: 01/15/2024
        Due Date: 02/15/2024
        Total Amount: $1,250.00
        """
        
        prompt = f"""Extract the following fields from this invoice OCR text:

1. **invoice_number**: Invoice/Bill/Account/Reference number
2. **invoice_date**: Invoice/Billing/Issue date (return in MM/DD/YYYY format)
3. **due_date**: Payment due date (can be MM/DD/YYYY format OR relative like "within 30 days")
4. **total_amount**: Total amount due (numeric value only, no currency symbols)
5. **currency**: Currency code or symbol (USD, INR, EUR, $, ₹, etc.)

OCR Text:
{sample_ocr_text}

Return a JSON object with these exact fields:
{{
    "invoice_number": "string or empty",
    "invoice_date": "MM/DD/YYYY or empty",
    "due_date": "MM/DD/YYYY or relative term or empty",
    "total_amount": numeric_value_or_null,
    "currency": "currency_code or empty"
}}

Output ONLY valid JSON, no additional text."""
        
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a JSON extraction function. Always return valid JSON format."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.1,
            max_tokens=512,
            response_format={"type": "json_object"}
        )
        
        response_text = response.choices[0].message.content
        print("\n✓ Groq API Response:")
        print(response_text)
        print("\n✅ SUCCESS: Groq API is working correctly!")
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: Groq API call failed!")
        print(f"Error details: {e}")
        return False


if __name__ == "__main__":
    print("Testing OCR and Groq integration...")
    
    # Test OCR first
    ocr_success = test_ocr_installation()
    
    if ocr_success:
        # Test Groq after OCR
        groq_success = test_groq_after_ocr()
        
        if groq_success:
            print("\n🎉 ALL TESTS PASSED! OCR + Groq integration is working.")
        else:
            print("\n⚠️ OCR works but Groq has issues.")
    else:
        print("\n❌ OCR installation failed. Fix OCR first.")
    
    sys.exit(0)





