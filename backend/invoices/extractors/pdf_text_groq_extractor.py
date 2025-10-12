"""
Direct PDF text extraction + Groq LLM pipeline.
Extracts text from readable PDFs and sends to Groq for parsing.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from groq import Groq
import PyPDF2

from .base_extractor import BaseExtractor

logger = logging.getLogger(__name__)


class PDFTextGroqExtractor(BaseExtractor):
    """
    Extract text directly from PDF (without OCR) and parse with Groq LLM.
    Best for machine-readable PDFs with selectable text.
    """
    
    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        """
        Initialize PDF Text + Groq extractor.
        
        Args:
            api_key: Groq API key (defaults to GROQ_API_KEY env var)
            model_name: Groq model name (defaults to llama3-70b-8192)
        """
        self.api_key = api_key or os.environ.get('GROQ_API_KEY')
        self.model_name = model_name or os.environ.get('GROQ_MODEL', 'llama-3.3-70b-versatile')
        self.max_pages = int(os.environ.get('PDF_MAX_PAGES', '20'))
        self.max_chars = int(os.environ.get('PDF_MAX_CHARS', '20000'))
        
        # Initialize Groq client
        if self.api_key:
            try:
                # Remove any trailing slashes or extra path from API key
                clean_api_key = self.api_key.strip()
                self.groq_client = Groq(api_key=clean_api_key)
                logger.info(f"PDF Text + Groq extractor initialized with model: {self.model_name}")
            except Exception as e:
                logger.error(f"Failed to initialize Groq: {e}")
                self.groq_client = None
        else:
            self.groq_client = None
            logger.warning("GROQ_API_KEY not set")
    
    def is_available(self) -> bool:
        """Check if Groq is available."""
        return self.groq_client is not None
    
    def extract(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """
        Extract invoice fields using PDF text + Groq LLM.
        
        Args:
            file_path: Path to PDF file
            **kwargs: Optional parameters (pdf_text: pre-extracted text)
        
        Returns:
            Dictionary with extracted fields
        """
        if not self.is_available():
            logger.warning("PDF Text + Groq extractor not available")
            return self._empty_result()
        
        try:
            # Check if text is already provided
            pdf_text = kwargs.get('pdf_text')
            if not pdf_text:
                pdf_text = self._extract_text_from_pdf(file_path)
            
            if not pdf_text or len(pdf_text) < 50:
                logger.warning(f"Insufficient text extracted from {file_path}")
                return self._empty_result()
            
            logger.info(f"PDF text extracted: {len(pdf_text)} characters")
            logger.debug(f"PDF text preview: {pdf_text[:500]}")
            
            # Parse with Groq LLM
            result = self._parse_with_groq(pdf_text)
            result['confidence'] = 0.85  # High confidence
            result['extraction_method'] = 'pdf_text_groq'
            
            logger.info(f"PDF Text + Groq extraction completed for {file_path}")
            return self._normalize_result(result)
            
        except Exception as e:
            logger.error(f"PDF Text + Groq extraction failed: {e}", exc_info=True)
            return self._empty_result()
    
    def _extract_text_from_pdf(self, pdf_path: str) -> str:
        """
        Extract text from PDF using PyPDF2.
        
        Args:
            pdf_path: Path to PDF file
        
        Returns:
            Extracted text
        """
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                total_pages = len(reader.pages)
                pages_to_process = min(total_pages, self.max_pages)
                
                # Extract text from pages
                text_parts = [
                    page.extract_text() or ""
                    for page in reader.pages[:pages_to_process]
                ]
                text = " ".join(text_parts)
                
                # Truncate if too long
                if len(text) > self.max_chars:
                    logger.warning(f"PDF text truncated from {len(text)} to {self.max_chars} chars")
                    text = text[:self.max_chars]
                
                return text
        except Exception as e:
            logger.error(f"PDF text extraction failed: {e}")
            return ""
    
    def _parse_with_groq(self, pdf_text: str) -> Dict[str, Any]:
        """
        Parse PDF text using Groq LLM to extract structured fields.
        
        Args:
            pdf_text: Extracted PDF text
        
        Returns:
            Dictionary with extracted fields
        """
        try:
            prompt = self._build_groq_prompt(pdf_text)
            
            # Call Groq API
            response = self.groq_client.chat.completions.create(
                model=self.model_name,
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
            
            # Parse response
            response_text = response.choices[0].message.content
            logger.info(f"Groq response: {response_text}")
            parsed = self._parse_json_response(response_text)
            logger.info(f"Parsed result: {parsed}")
            return parsed
            
        except Exception as e:
            logger.error(f"Groq parsing failed: {e}")
            return {}
    
    def _build_groq_prompt(self, pdf_text: str) -> str:
        """Build prompt for Groq LLM."""
        return f"""Extract the following fields from this invoice text:

**Required Fields:**

1. **invoice_number**: Look for "Invoice Number", "Invoice #", "Invoice No", "Account Number", "Bill Number", "Reference", "Ref No". Must be at least 5 characters with at least one digit.

2. **invoice_date**: Look for "Invoice Date", "Billing Date", "Statement Date", "Issue Date", "Date of Issue", "Bill Date". Return in MM/DD/YYYY format.

3. **due_date**: Look for "Due Date", "Payment Due", "Payment Due Date", "Pay By", "Last Date of Payment". This can be:
   - An explicit date (return in MM/DD/YYYY format)
   - Relative terms like "within 30 days", "after 2 months", "Net 30", "Net 45", etc.
   - If not found, return empty string

4. **total_amount**: Look for "Total Amount Due", "Amount Due", "Total Due", "Balance Due", "Total", "Current Charges", "Amount Payable". Return as numeric value only (no currency symbols).

5. **currency**: Detect currency from symbols ($, ₹, €, £, ¥) or codes (USD, INR, EUR, GBP, JPY). Only mention if explicitly found in the invoice.

**Invoice Text:**
{pdf_text}

**Output Format:**
Return a JSON object with these exact fields:
{{
    "invoice_number": "string or empty",
    "invoice_date": "MM/DD/YYYY or empty",
    "due_date": "MM/DD/YYYY or relative term or empty",
    "total_amount": numeric_value_or_null,
    "currency": "currency_code or empty"
}}

**Important:** Output ONLY valid JSON, no additional text or formatting."""
    
    def _parse_json_response(self, response_text: str) -> Dict[str, Any]:
        """Parse JSON response with fallback extraction."""
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON
            try:
                start = response_text.find('{')
                end = response_text.rfind('}')
                if start != -1 and end != -1 and end > start:
                    return json.loads(response_text[start:end+1])
            except Exception:
                pass
        
        logger.warning("Could not parse Groq response as JSON")
        return {}
    
    def _empty_result(self) -> Dict[str, Any]:
        """Return empty result structure."""
        return self._normalize_result({
            'invoice_number': '',
            'invoice_date': '',
            'due_date': '',
            'total_amount': None,
            'currency': '',
            'confidence': 0.0,
            'extraction_method': 'pdf_text_groq',
        })

