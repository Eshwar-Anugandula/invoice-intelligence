#!/usr/bin/env python3
"""
Test improved regex patterns with sample invoice text
"""

import os
import sys
import logging

# Add the backend directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_regex_patterns():
    """Test the improved regex patterns with sample text."""
    
    print("=" * 60)
    print("TESTING IMPROVED REGEX PATTERNS")
    print("=" * 60)
    
    try:
        from invoices.extractors.regex_extractor import RegexExtractor
        
        # Initialize extractor
        extractor = RegexExtractor()
        print("✓ RegexExtractor initialized successfully")
        
        # Sample text from your invoice (based on OCR output)
        sample_text = """
        CPBSOFTWARE(GERMANY)GMBH
        ImBruch3,63897Miltenberg
        Telefon:49937197860
        germanyGcpb-software.com
        www.cpb-software.com
        CPBSoftware(Germany)GmbH-ImBruch3-63897Miltenberg/Main
        MusterkundeAG
        Mr.JohnDoe
        JohnDoe@example.com
        Rechnungsnummer:123100401
        Rechnungsdatum:01.03.2024
        Zahlungsziel:Sofortzahlung
        Betrag:1.234,56€
        """
        
        print("\n" + "=" * 40)
        print("TESTING WITH SAMPLE INVOICE TEXT")
        print("=" * 40)
        print(f"Sample text:\n{sample_text}")
        
        # Test individual extractions
        print("\n" + "-" * 30)
        print("INDIVIDUAL FIELD EXTRACTIONS")
        print("-" * 30)
        
        invoice_number = extractor._extract_invoice_number(sample_text)
        print(f"Invoice Number: '{invoice_number}'")
        
        invoice_date = extractor._extract_invoice_date(sample_text)
        print(f"Invoice Date: '{invoice_date}'")
        
        due_date = extractor._extract_due_date(sample_text)
        print(f"Due Date: '{due_date}'")
        
        total_amount = extractor._extract_total_amount(sample_text)
        print(f"Total Amount: '{total_amount}'")
        
        currency = extractor._extract_currency(sample_text)
        print(f"Currency: '{currency}'")
        
        # Test full extraction
        print("\n" + "-" * 30)
        print("FULL EXTRACTION TEST")
        print("-" * 30)
        
        result = extractor.extract("dummy_path")  # We'll override the text extraction
        
        # Override the text extraction for testing
        original_extract_text = extractor._extract_text_from_pdf
        extractor._extract_text_from_pdf = lambda path: sample_text
        
        result = extractor.extract("dummy_path")
        
        print(f"Full Result: {result}")
        
        # Test with different patterns
        print("\n" + "-" * 30)
        print("TESTING DIFFERENT PATTERNS")
        print("-" * 30)
        
        # Test German patterns
        german_text = "Rechnungsnummer: 123100401\nRechnungsdatum: 01.03.2024\nBetrag: 1.234,56€"
        
        print(f"German text: {german_text}")
        print(f"German Invoice Number: '{extractor._extract_invoice_number(german_text)}'")
        print(f"German Date: '{extractor._extract_invoice_date(german_text)}'")
        print(f"German Amount: '{extractor._extract_total_amount(german_text)}'")
        
        # Test any number pattern
        number_text = "Invoice 123100401 Date 01.03.2024 Amount 1234.56"
        print(f"\nNumber text: {number_text}")
        print(f"Any Number: '{extractor._extract_invoice_number(number_text)}'")
        
        print("\n✅ Regex pattern testing completed!")
        
    except Exception as e:
        print(f"❌ Error testing regex patterns: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_regex_patterns()





