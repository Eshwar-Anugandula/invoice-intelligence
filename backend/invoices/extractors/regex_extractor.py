"""
Regex-based invoice field extraction.
Uses pattern matching on extracted text from PDF.
"""

import re
import logging
from typing import Dict, Any
from decimal import Decimal
import PyPDF2

from .base_extractor import BaseExtractor

logger = logging.getLogger(__name__)


class RegexExtractor(BaseExtractor):
    """
    Extract invoice fields using pre-compiled regex patterns.
    Fast and reliable for structured invoices with consistent formats.
    """
    
    # Pre-compiled patterns for better performance
    PATTERNS = {
        'invoice_number': re.compile(
            r'(?:invoice|account|statement|reference|ref|bill|receipt)\s*(?:number|no|#|id|code)\s*:?\s*([a-zA-Z0-9\-\/\.]{3,})',
            re.IGNORECASE
        ),
        'invoice_date': re.compile(
            r'(?:billing|invoice|bill|statement|issue|issued|date\s*of\s*issue|created|generated)\s*(?:date)?\s*:?\s*([01]?\d[\/\-\.][0-3]?\d[\/\-\.](?:\d{2}|\d{4}))',
            re.IGNORECASE
        ),
        'due_date': re.compile(
            r'(?:due\s*date|payment\s*due(?:\s*date)?|pay\s*by|last\s*date(?:\s*of\s*payment)?|expires?)\s*:?\s*([01]?\d[\/\-\.][0-3]?\d[\/\-\.](?:\d{2}|\d{4}))',
            re.IGNORECASE
        ),
        'total_amount': re.compile(
            r'(?:total\s*(?:amount)?\s*due|amount\s*due|balance\s*due|total\s*due|total|current\s*charges|amount\s*payable|grand\s*total|net\s*total|subtotal)\s*:?\s*([₹$€£¥]?\s*[0-9]{1,3}(?:[,\s][0-9]{3})*(?:\.[0-9]{2})?)',
            re.IGNORECASE
        ),
        'currency': re.compile(
            r'(?:currency|curr)\s*:?\s*([A-Z]{3})',
            re.IGNORECASE
        ),
        # Additional pattern to detect due date in words
        'due_date_words': re.compile(
            r'(?:due|payable|payment)(?:\s+(?:in|within|after))?\s+(\d+)\s+(days?|weeks?|months?)',
            re.IGNORECASE
        ),
        # More flexible patterns for common invoice formats
        'invoice_number_alt': re.compile(
            r'(?:inv|bill|receipt)\s*#?\s*([a-zA-Z0-9\-\/\.]{3,})',
            re.IGNORECASE
        ),
        'amount_alt': re.compile(
            r'([₹$€£¥]?\s*[0-9]{1,3}(?:[,\s][0-9]{3})*(?:\.[0-9]{2})?)\s*(?:total|due|payable)',
            re.IGNORECASE
        ),
        # Specific patterns for your invoice format
        'invoice_number_german': re.compile(
            r'(?:rechnung|invoice|rechnungsnummer)\s*(?:nr|no|#)?\s*:?\s*([a-zA-Z0-9\-]{6,})',
            re.IGNORECASE
        ),
        'date_german': re.compile(
            r'(\d{1,2}\.\d{1,2}\.\d{2,4})',
            re.IGNORECASE
        ),
        'amount_euro': re.compile(
            r'([0-9]{1,3}(?:[,\s][0-9]{3})*(?:\.[0-9]{2})?)\s*€',
            re.IGNORECASE
        ),
        # Look for any number that could be invoice number
        'any_number': re.compile(
            r'\b([0-9]{6,})\b',
            re.IGNORECASE
        ),
    }
    
    def __init__(self, max_pages: int = 20):
        """
        Initialize regex extractor.
        
        Args:
            max_pages: Maximum number of PDF pages to process
        """
        self.max_pages = max_pages
    
    def is_available(self) -> bool:
        """Regex extractor is always available."""
        return True
    
    def extract(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """
        Extract invoice fields using regex patterns.
        
        Args:
            file_path: Path to PDF file
            **kwargs: Optional parameters (pdf_text: pre-extracted text)
        
        Returns:
            Dictionary with extracted fields
        """
        try:
            # Check if text is already provided
            pdf_text = kwargs.get('pdf_text')
            if not pdf_text:
                pdf_text = self._extract_text_from_pdf(file_path)
            
            if not pdf_text or len(pdf_text) < 50:
                logger.warning(f"Insufficient text extracted from {file_path}")
                return self._empty_result()
            
            logger.debug(f"Regex processing {len(pdf_text)} chars of text")
            logger.debug(f"Text preview: {pdf_text[:300]}")
            
            # Extract fields using patterns
            result = {
                'invoice_number': self._extract_invoice_number(pdf_text),
                'invoice_date': self._extract_invoice_date(pdf_text),
                'due_date': self._extract_due_date(pdf_text),
                'total_amount': self._extract_total_amount(pdf_text),
                'currency': self._extract_currency(pdf_text),
                'confidence': 0.7,  # Medium confidence for regex
                'extraction_method': 'regex',
            }
            
            logger.info(f"Regex extraction completed for {file_path}")
            return self._normalize_result(result)
            
        except Exception as e:
            logger.error(f"Regex extraction failed: {e}", exc_info=True)
            return self._empty_result()
    
    def _extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF file."""
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                total_pages = len(reader.pages)
                pages_to_process = min(total_pages, self.max_pages)
                
                text_parts = [
                    page.extract_text() or ""
                    for page in reader.pages[:pages_to_process]
                ]
                return " ".join(text_parts)
        except Exception as e:
            logger.error(f"PDF text extraction failed: {e}")
            return ""
    
    def _extract_invoice_number(self, text: str) -> str:
        """Extract invoice number using multiple patterns."""
        # Try primary pattern first
        match = self.PATTERNS['invoice_number'].search(text)
        if match:
            number = match.group(1).strip()
            if len(number) >= 3 and any(c.isdigit() for c in number):
                return number
        
        # Try alternative pattern
        match = self.PATTERNS['invoice_number_alt'].search(text)
        if match:
            number = match.group(1).strip()
            if len(number) >= 3 and any(c.isdigit() for c in number):
                return number
        
        # Try German pattern
        match = self.PATTERNS['invoice_number_german'].search(text)
        if match:
            number = match.group(1).strip()
            if len(number) >= 6:
                return number
        
        # Try any number pattern as last resort
        match = self.PATTERNS['any_number'].search(text)
        if match:
            number = match.group(1).strip()
            if len(number) >= 6:
                return number
        
        return ''
    
    def _extract_invoice_date(self, text: str) -> str:
        """Extract invoice date."""
        # Try primary pattern first
        match = self.PATTERNS['invoice_date'].search(text)
        if match:
            date = match.group(1).strip()
            return date.replace('-', '/')
        
        # Try German date format
        match = self.PATTERNS['date_german'].search(text)
        if match:
            date = match.group(1).strip()
            # Convert DD.MM.YYYY to MM/DD/YYYY
            parts = date.split('.')
            if len(parts) == 3:
                day, month, year = parts
                return f"{month}/{day}/{year}"
        
        return ''
    
    def _extract_due_date(self, text: str) -> str:
        """Extract due date (can be date or words like 'within 30 days')."""
        # First try to find explicit date
        match = self.PATTERNS['due_date'].search(text)
        if match:
            date = match.group(1).strip()
            return date.replace('-', '/')
        
        # Try to find relative due date (e.g., "within 30 days")
        words_match = self.PATTERNS['due_date_words'].search(text)
        if words_match:
            number = words_match.group(1)
            unit = words_match.group(2).lower()
            # Normalize to singular
            if unit.endswith('s'):
                unit = unit[:-1]
            return f"within {number} {unit}{'s' if int(number) > 1 else ''}"
        
        return ''
    
    def _extract_total_amount(self, text: str) -> str:
        """Extract total amount and return as string."""
        # Try primary pattern first
        match = self.PATTERNS['total_amount'].search(text)
        if match:
            amount_str = match.group(1).strip()
            # Remove currency symbols and clean
            clean_amount = re.sub(r'[₹$€£¥,\s]', '', amount_str)
            try:
                # Validate it's a valid decimal, then return as string
                amount = Decimal(clean_amount)
                return str(amount)
            except Exception:
                pass
        
        # Try alternative pattern
        match = self.PATTERNS['amount_alt'].search(text)
        if match:
            amount_str = match.group(1).strip()
            clean_amount = re.sub(r'[₹$€£¥,\s]', '', amount_str)
            try:
                amount = Decimal(clean_amount)
                return str(amount)
            except Exception:
                pass
        
        # Try Euro amount pattern
        match = self.PATTERNS['amount_euro'].search(text)
        if match:
            amount_str = match.group(1).strip()
            clean_amount = re.sub(r'[,\s]', '', amount_str)
            try:
                amount = Decimal(clean_amount)
                return str(amount)
            except Exception:
                pass
        
        return None
    
    def _extract_currency(self, text: str) -> str:
        """Extract currency code or symbol."""
        # First try to find currency code (USD, EUR, INR, etc.)
        match = self.PATTERNS['currency'].search(text)
        if match:
            return match.group(1).upper()
        
        # Try to detect from amount currency symbol
        amount_match = self.PATTERNS['total_amount'].search(text)
        if amount_match:
            amount_str = amount_match.group(1)
            if '$' in amount_str:
                return 'USD'
            elif '₹' in amount_str:
                return 'INR'
            elif '€' in amount_str:
                return 'EUR'
            elif '£' in amount_str:
                return 'GBP'
            elif '¥' in amount_str:
                return 'JPY'
        
        return ''
    
    def _empty_result(self) -> Dict[str, Any]:
        """Return empty result structure."""
        return self._normalize_result({
            'invoice_number': '',
            'invoice_date': '',
            'due_date': '',
            'total_amount': None,
            'currency': '',
            'confidence': 0.0,
            'extraction_method': 'regex',
        })
