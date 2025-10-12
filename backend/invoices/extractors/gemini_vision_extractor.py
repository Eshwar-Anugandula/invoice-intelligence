"""
Gemini Vision-based invoice extraction.
Sends invoice image/PDF directly to Google's Gemini Vision model.
Handles vertical text and complex layouts.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
import google.generativeai as genai
from PIL import Image
from pdf2image import convert_from_path

from .base_extractor import BaseExtractor

logger = logging.getLogger(__name__)


class GeminiVisionExtractor(BaseExtractor):
    """
    Extract invoice fields using Google Gemini Vision model.
    Best for invoices with complex layouts, vertical text, or poor OCR quality.
    """
    
    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        """
        Initialize Gemini Vision extractor.
        
        Args:
            api_key: Google API key (defaults to GEMINI_API_KEY env var)
            model_name: Gemini model name (defaults to GEMINI_MODEL env var or gemini-1.5-flash)
        """
        self.api_key = api_key or os.environ.get('GEMINI_API_KEY')
        self.model_name = model_name or os.environ.get('GEMINI_MODEL', 'gemini-1.5-flash')
        
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel(self.model_name)
                logger.info(f"Gemini Vision extractor initialized with model: {self.model_name}")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini: {e}")
                self.model = None
        else:
            self.model = None
            logger.warning("GEMINI_API_KEY not set, Gemini Vision extractor unavailable")
    
    def is_available(self) -> bool:
        """Check if Gemini Vision is available."""
        return self.model is not None
    
    def extract(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """
        Extract invoice fields using Gemini Vision.
        
        Args:
            file_path: Path to PDF or image file
            **kwargs: Optional parameters
        
        Returns:
            Dictionary with extracted fields
        """
        if not self.is_available():
            logger.warning("Gemini Vision not available")
            return self._empty_result()
        
        try:
            # Convert file to image if needed
            image = self._prepare_image(file_path)
            if image is None:
                return self._empty_result()
            
            # Build prompt
            prompt = self._build_extraction_prompt()
            
            # Call Gemini Vision API
            response = self.model.generate_content([prompt, image])
            
            # Parse response
            result = self._parse_response(response.text)
            result['confidence'] = 0.9  # High confidence for vision model
            result['extraction_method'] = 'gemini_vision'
            
            logger.info(f"Gemini Vision extraction completed for {file_path}")
            return self._normalize_result(result)
            
        except Exception as e:
            logger.error(f"Gemini Vision extraction failed: {e}", exc_info=True)
            return self._empty_result()
    
    def _prepare_image(self, file_path: str) -> Optional[Image.Image]:
        """
        Convert file to PIL Image.
        Handles both PDFs and image files.
        """
        try:
            file_lower = file_path.lower()
            
            if file_lower.endswith('.pdf'):
                # Convert first page of PDF to image
                poppler_path = os.environ.get('POPPLER_PATH', r'C:\Users\eshu5\Downloads\Release-25.07.0-0\poppler-25.07.0\Library\bin')
                images = convert_from_path(
                    file_path,
                    first_page=1,
                    last_page=1,
                    dpi=200,
                    fmt='jpeg',
                    poppler_path=poppler_path if os.path.exists(poppler_path) else None
                )
                if images:
                    return images[0]
                else:
                    logger.error("Failed to convert PDF to image")
                    return None
            
            elif file_lower.endswith(('.png', '.jpg', '.jpeg', '.tiff', '.bmp')):
                # Open image directly
                return Image.open(file_path)
            
            else:
                logger.error(f"Unsupported file format: {file_path}")
                return None
                
        except Exception as e:
            logger.error(f"Image preparation failed: {e}")
            return None
    
    def _build_extraction_prompt(self) -> str:
        """Build prompt for Gemini Vision."""
        return """You are an expert invoice data extraction system. Analyze this invoice image and extract the following fields:

1. **Invoice Number**: Look for labels like "Invoice Number", "Invoice #", "Invoice No", "Bill No", "Reference No", "Account Number". The invoice number may be horizontal or vertical.

2. **Invoice Date**: Look for "Invoice Date", "Billing Date", "Issue Date", "Date", "Bill Date". Return in MM/DD/YYYY format.

3. **Due Date**: Look for "Due Date", "Payment Due", "Pay By", "Payment Due Date". This can be:
   - An explicit date (return in MM/DD/YYYY format)
   - Relative terms like "within 30 days", "after 2 months", "Net 30", etc. (return as found)
   - If not found, return empty string

4. **Total Amount**: Look for "Total Amount Due", "Amount Due", "Total Due", "Balance Due", "Total", "Amount Payable". Return as numeric value only.

5. **Currency**: Detect currency from symbols ($, ₹, €, £) or codes (USD, INR, EUR, GBP). Only mention if explicitly found.

**Important Instructions:**
- Pay special attention to vertically oriented text
- If a field is not found, use empty string ("") for text fields or null for amount
- Be precise and extract exactly what you see
- For due date, capture relative expressions like "within 30 days" or "Net 30" as-is

Return the result as a JSON object with this exact structure:
{
    "invoice_number": "string or empty",
    "invoice_date": "MM/DD/YYYY or empty",
    "due_date": "MM/DD/YYYY or relative term or empty",
    "total_amount": numeric_value_or_null,
    "currency": "currency_code or empty"
}

Output ONLY the JSON, no additional text or formatting."""
    
    def _parse_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse JSON response from Gemini.
        
        Args:
            response_text: Raw response text from Gemini
        
        Returns:
            Parsed dictionary
        """
        try:
            # Try direct JSON parsing
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            try:
                # Look for JSON within ```json ... ``` or ``` ... ```
                if '```' in response_text:
                    parts = response_text.split('```')
                    for part in parts:
                        part = part.strip()
                        if part.startswith('json'):
                            part = part[4:].strip()
                        if part.startswith('{') and part.endswith('}'):
                            return json.loads(part)
                
                # Try to find JSON object in text
                start = response_text.find('{')
                end = response_text.rfind('}')
                if start != -1 and end != -1 and end > start:
                    return json.loads(response_text[start:end+1])
            except Exception as e:
                logger.error(f"Failed to extract JSON from response: {e}")
        
        logger.warning("Could not parse Gemini response as JSON")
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
            'extraction_method': 'gemini_vision',
        })

