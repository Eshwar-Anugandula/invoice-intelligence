"""
Test pytesseract OCR extraction directly to see what text is being extracted.
This will help us understand why Groq is not parsing the invoice fields correctly.
"""

import os
import pytesseract
from pdf2image import convert_from_path
from PIL import Image

def test_pytesseract_directly():
    """Test pytesseract OCR extraction directly."""
    
    print("=" * 80)
    print("DIRECT PYTESSERACT OCR TEST")
    print("=" * 80)
    
    # Set tesseract path
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    
    # Test file
    pdf_file = r"E:\codes\INVOICE_INTELLIGENCE\sample-invoice.pdf"
    
    if not os.path.exists(pdf_file):
        print(f"❌ PDF file not found: {pdf_file}")
        return
    
    print(f"Testing with PDF: {pdf_file}")
    
    try:
        # Convert PDF to images
        print("\n1. Converting PDF to images...")
        poppler_path = r'C:\Users\eshu5\Downloads\Release-25.07.0-0\poppler-25.07.0\Library\bin'
        
        images = convert_from_path(
            pdf_file,
            first_page=1,
            last_page=3,
            dpi=300,
            poppler_path=poppler_path
        )
        
        print(f"✓ Converted PDF to {len(images)} images")
        
        # Test different OCR configurations
        configs = [
            '--psm 6',  # Uniform block of text
            '--psm 3',  # Fully automatic page segmentation
            '--psm 4',  # Assume a single column of text
            '--psm 6 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,-/$:() ',
            '--psm 3 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,-/$:() ',
        ]
        
        for page_idx, img in enumerate(images):
            print(f"\n{'='*60}")
            print(f"PAGE {page_idx + 1}")
            print(f"{'='*60}")
            
            for config_idx, config in enumerate(configs):
                print(f"\n--- CONFIG {config_idx + 1}: {config} ---")
                
                try:
                    text = pytesseract.image_to_string(img, config=config)
                    
                    print(f"Text length: {len(text)} characters")
                    print("First 500 characters:")
                    print("-" * 40)
                    print(text[:500])
                    print("-" * 40)
                    
                    # Look for invoice-related keywords
                    keywords = ['invoice', 'bill', 'date', 'amount', 'total', 'due', 'number', 'no', '#']
                    found_keywords = []
                    text_lower = text.lower()
                    
                    for keyword in keywords:
                        if keyword in text_lower:
                            found_keywords.append(keyword)
                    
                    print(f"Found keywords: {found_keywords}")
                    
                    # Look for patterns
                    import re
                    
                    # Look for invoice numbers
                    invoice_patterns = [
                        r'invoice\s*#?\s*:?\s*([a-zA-Z0-9\-]{3,})',
                        r'inv\s*#?\s*:?\s*([a-zA-Z0-9\-]{3,})',
                        r'bill\s*#?\s*:?\s*([a-zA-Z0-9\-]{3,})',
                        r'no\s*:?\s*([a-zA-Z0-9\-]{3,})',
                    ]
                    
                    invoice_numbers = []
                    for pattern in invoice_patterns:
                        matches = re.findall(pattern, text, re.IGNORECASE)
                        invoice_numbers.extend(matches)
                    
                    if invoice_numbers:
                        print(f"Possible invoice numbers: {invoice_numbers}")
                    
                    # Look for dates
                    date_patterns = [
                        r'\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}',
                        r'\d{1,2}\.\d{1,2}\.\d{2,4}',
                    ]
                    
                    dates = []
                    for pattern in date_patterns:
                        matches = re.findall(pattern, text)
                        dates.extend(matches)
                    
                    if dates:
                        print(f"Possible dates: {dates}")
                    
                    # Look for amounts
                    amount_patterns = [
                        r'[€$£¥₹]\s*[0-9]{1,3}(?:[,\s][0-9]{3})*(?:\.[0-9]{2})?',
                        r'[0-9]{1,3}(?:[,\s][0-9]{3})*(?:\.[0-9]{2})?\s*[€$£¥₹]',
                        r'total\s*:?\s*[€$£¥₹]?\s*[0-9]{1,3}(?:[,\s][0-9]{3})*(?:\.[0-9]{2})?',
                    ]
                    
                    amounts = []
                    for pattern in amount_patterns:
                        matches = re.findall(pattern, text, re.IGNORECASE)
                        amounts.extend(matches)
                    
                    if amounts:
                        print(f"Possible amounts: {amounts}")
                    
                    print("\n" + "="*60)
                    
                except Exception as e:
                    print(f"❌ Error with config {config_idx + 1}: {e}")
        
        # Test with different DPI settings
        print(f"\n{'='*80}")
        print("TESTING DIFFERENT DPI SETTINGS")
        print(f"{'='*80}")
        
        dpi_settings = [150, 200, 300, 400]
        
        for dpi in dpi_settings:
            print(f"\n--- DPI {dpi} ---")
            try:
                images_dpi = convert_from_path(
                    pdf_file,
                    first_page=1,
                    last_page=1,  # Only first page for DPI test
                    dpi=dpi,
                    poppler_path=poppler_path
                )
                
                text = pytesseract.image_to_string(images_dpi[0], config='--psm 6')
                print(f"Text length: {len(text)} characters")
                print("Sample text:")
                print(text[:200])
                print("-" * 40)
                
            except Exception as e:
                print(f"❌ Error with DPI {dpi}: {e}")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_pytesseract_directly()





