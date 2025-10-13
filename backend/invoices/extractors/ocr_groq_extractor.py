"""
OCR + Groq LLM pipeline for invoice extraction.
Uses pytesseract for OCR, then Groq LLM to parse structured data.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from groq import Groq
import pytesseract
from PIL import Image
from pdf2image import convert_from_path

from .base_extractor import BaseExtractor

logger = logging.getLogger(__name__)


class OCRGroqExtractor(BaseExtractor):
    """
    Two-stage extraction: OCR + LLM parsing.
    Uses pytesseract for robust text extraction, then Groq LLM for intelligent parsing.
    """
    
    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        """
        Initialize OCR + Groq extractor.
        
        Args:
            api_key: Groq API key (defaults to GROQ_API_KEY env var)
            model_name: Groq model name (defaults to llama3-70b-8192)
        """
        self.api_key = api_key or os.environ.get('GROQ_API_KEY')
        self.model_name = model_name or os.environ.get('GROQ_MODEL', 'llama-3.3-70b-versatile')
        
        # Initialize Groq client
        if self.api_key:
            try:
                # Remove any trailing slashes or extra path from API key
                clean_api_key = self.api_key.strip()
                self.groq_client = Groq(api_key=clean_api_key)
                logger.info(f"Groq client initialized with model: {self.model_name}")
            except Exception as e:
                logger.error(f"Failed to initialize Groq: {e}")
                self.groq_client = None
        else:
            self.groq_client = None
            logger.warning("GROQ_API_KEY not set")
        
        # Initialize pytesseract
        try:
            # Set tesseract path if needed
            tesseract_paths = [
                r'C:\Program Files\Tesseract-OCR\tesseract.exe',  # Your installation
                r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
                r'C:\Users\eshu5\AppData\Local\Tesseract-OCR\tesseract.exe',
                'tesseract'  # Try system PATH
            ]
            
            tesseract_found = False
            for path in tesseract_paths:
                try:
                    if path == 'tesseract':
                        # Try system PATH
                        pytesseract.pytesseract.tesseract_cmd = 'tesseract'
                        pytesseract.get_tesseract_version()
                    else:
                        # Try specific path
                        pytesseract.pytesseract.tesseract_cmd = path
                        pytesseract.get_tesseract_version()
                    
                    logger.info(f"pytesseract initialized successfully with path: {path}")
                    self.ocr_available = True
                    self.use_pytesseract = True
                    tesseract_found = True
                    break
                except Exception:
                    continue
            
            if not tesseract_found:
                raise Exception("Tesseract not found in any expected location")
                
        except Exception as e:
            logger.warning(f"pytesseract not available: {e}")
            # Fallback to PaddleOCR
            try:
                from paddleocr import PaddleOCR
                self.ocr = PaddleOCR(use_textline_orientation=True, lang='en')
                logger.info("PaddleOCR initialized as fallback")
                self.ocr_available = True
                self.use_pytesseract = False
            except Exception as e2:
                logger.error(f"Failed to initialize both pytesseract and PaddleOCR: {e2}")
                self.ocr_available = False
    
    def is_available(self) -> bool:
        """Check if both OCR and Groq are available."""
        return self.ocr_available and self.groq_client is not None
    
    def extract(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """
        Extract invoice fields using OCR + Groq LLM.
        
        Args:
            file_path: Path to PDF or image file
            **kwargs: Optional parameters
        
        Returns:
            Dictionary with extracted fields
        """
        if not self.is_available():
            logger.warning("OCR + Groq extractor not fully available")
            return self._empty_result()
        
        try:
            # Step 1: Extract text using OCR
            ocr_text = self._extract_text_with_ocr(file_path)
            
            if not ocr_text or len(ocr_text) < 50:
                logger.warning(f"Insufficient OCR text from {file_path}")
                return self._empty_result()
            
            logger.info(f"OCR extracted {len(ocr_text)} characters")
            
            # Step 2: Parse with Groq LLM
            result = self._parse_with_groq(ocr_text)
            result['confidence'] = 0.85  # High confidence for OCR + LLM
            result['extraction_method'] = 'ocr_groq'
            
            logger.info(f"OCR + Groq extraction completed for {file_path}")
            return self._normalize_result(result)
            
        except Exception as e:
            logger.error(f"OCR + Groq extraction failed: {e}", exc_info=True)
            return self._empty_result()
    
    def _extract_text_with_ocr(self, file_path: str) -> str:
        """
        Extract text from file using pytesseract.
        Handles both PDFs and images.
        """
        try:
            file_lower = file_path.lower()
            
            # Convert PDF to image if needed
            if file_lower.endswith('.pdf'):
                # Try multiple poppler paths
                poppler_paths = [
                    os.environ.get('POPPLER_PATH'),
                    r'C:\Users\eshu5\Downloads\Release-25.07.0-0\poppler-25.07.0\Library\bin',
                    r'C:\Program Files\poppler\bin',
                    r'C:\poppler\bin',
                    r'C:\Program Files (x86)\poppler\bin',
                ]
                
                poppler_path = None
                for path in poppler_paths:
                    if path and os.path.exists(path):
                        poppler_path = path
                        logger.info(f"Using poppler path: {poppler_path}")
                        break
                
                if not poppler_path:
                    logger.warning("Poppler not found in any expected location")
                
                try:
                    images = convert_from_path(
                        file_path,
                        first_page=1,
                        last_page=3,  # Process up to 3 pages
                        dpi=300,  # Higher DPI for better OCR
                        poppler_path=poppler_path
                    )
                    
                    all_text = []
                    for idx, img in enumerate(images):
                        logger.info(f"Running OCR on page {idx + 1}")
                        
                        if self.use_pytesseract:
                            # Use pytesseract with better configuration for invoices
                            text = pytesseract.image_to_string(
                                img, 
                                config='--psm 3 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,-/$:()€ '
                            )
                            all_text.append(text)
                        else:
                            # Use PaddleOCR fallback
                            import numpy as np
                            img_array = np.array(img)
                            result = self.ocr.ocr(img_array)
                            page_text = self._parse_ocr_result(result)
                            all_text.append(page_text)
                    
                    return "\n\n".join(all_text)
                    
                except Exception as e:
                    logger.error(f"PDF to image conversion failed: {e}")
                    # Try without poppler path (system PATH)
                    try:
                        images = convert_from_path(file_path, first_page=1, last_page=3, dpi=300)
                        all_text = []
                        for idx, img in enumerate(images):
                            if self.use_pytesseract:
                                text = pytesseract.image_to_string(
                                    img, 
                                    config='--psm 3 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,-/$:()€ '
                                )
                                all_text.append(text)
                            else:
                                import numpy as np
                                img_array = np.array(img)
                                result = self.ocr.ocr(img_array)
                                page_text = self._parse_ocr_result(result)
                                all_text.append(page_text)
                        return "\n\n".join(all_text)
                    except Exception as e2:
                        logger.error(f"PDF conversion failed even without poppler path: {e2}")
                        return ""
            
            else:
                # Process image directly
                if self.use_pytesseract:
                    text = pytesseract.image_to_string(
                        Image.open(file_path), 
                        config='--psm 3 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,-/$:()€ '
                    )
                    return text
                else:
                    result = self.ocr.ocr(file_path)
                    return self._parse_ocr_result(result)
                
        except Exception as e:
            logger.error(f"OCR text extraction failed: {e}")
            return ""
    
    def _parse_ocr_result(self, ocr_result) -> str:
        """
        Parse pytesseract result to extract text.
        pytesseract returns text directly, so this is just a passthrough.
        """
        return ocr_result if ocr_result else ""
    
    def _parse_with_groq(self, ocr_text: str) -> Dict[str, Any]:
        """
        Parse OCR text using Groq LLM to extract structured fields.
        
        Args:
            ocr_text: Raw text from OCR
        
        Returns:
            Dictionary with extracted fields
        """
        try:
            prompt = self._build_groq_prompt(ocr_text)
            logger.info(f"Sending prompt to Groq (OCR text length: {len(ocr_text)})")
            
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
            logger.info(f"Groq raw response: {response_text}")
            
            parsed = self._parse_json_response(response_text)
            logger.info(f"Parsed Groq result: {parsed}")
            
            return parsed
            
        except Exception as e:
            logger.error(f"Groq parsing failed: {e}")
            return {}
    
    def _build_groq_prompt(self, ocr_text: str) -> str:
        """Build prompt for Groq LLM."""
        return f"""Extract invoice information from this OCR text. Look carefully for:

1. **invoice_number**: Invoice/Bill/Reference number (look for patterns like "Invoice No", "123100401", "WMACCESS", etc.)
2. **invoice_date**: Invoice/Billing/Issue date (look for dates like "01.02.2024", "1. Marz 2024", etc.)
3. **due_date**: Payment due date (look for "due", "payable", "payment terms", etc.)
4. **total_amount**: Total amount due (look for "Total", "Amount", "€", numbers with currency symbols)
5. **currency**: Currency code or symbol (€, $, EUR, USD, etc.)

OCR Text:
{ocr_text}

IMPORTANT: 
- Look for numbers that could be invoice numbers (like "123100401")
- Look for dates in DD.MM.YYYY or DD/MM/YYYY format
- Look for amounts with currency symbols (€, $, etc.)
- If you find partial information, extract what you can
- If the text mentions "WMACCESS" or similar, that might be an invoice reference

Return a JSON object with these exact fields:
{{
    "invoice_number": "string or empty",
    "invoice_date": "MM/DD/YYYY or empty",
    "due_date": "MM/DD/YYYY or relative term or empty",
    "total_amount": numeric_value_or_null,
    "currency": "currency_code or empty"
}}

Output ONLY valid JSON, no additional text."""
    
    def _parse_json_response(self, response_text: str) -> Dict[str, Any]:
        """Parse JSON response with fallback extraction."""
        try:
            # Clean the response text
            cleaned_text = response_text.strip()
            logger.info(f"Attempting to parse JSON: {cleaned_text}")
            
            # Try direct JSON parsing
            result = json.loads(cleaned_text)
            logger.info(f"Successfully parsed JSON: {result}")
            return result
            
        except json.JSONDecodeError as e:
            logger.warning(f"JSON decode error: {e}")
            
            # Try to extract JSON from text
            try:
                start = response_text.find('{')
                end = response_text.rfind('}')
                if start != -1 and end != -1 and end > start:
                    json_text = response_text[start:end+1]
                    logger.info(f"Extracted JSON text: {json_text}")
                    result = json.loads(json_text)
                    logger.info(f"Successfully parsed extracted JSON: {result}")
                    return result
            except Exception as extract_error:
                logger.warning(f"Failed to extract JSON: {extract_error}")
        
        # If all else fails, try to extract fields manually
        logger.warning("Attempting manual field extraction")
        return self._extract_fields_manually(response_text)
    
    def _extract_fields_manually(self, text: str) -> Dict[str, Any]:
        """Manually extract fields from text if JSON parsing fails."""
        import re
        
        result = {
            'invoice_number': '',
            'invoice_date': '',
            'due_date': '',
            'total_amount': None,
            'currency': ''
        }
        
        try:
            # Try to find invoice number
            invoice_match = re.search(r'(?:invoice|inv|bill|receipt).*?(?:number|no|#).*?([a-zA-Z0-9\-]{3,})', text, re.IGNORECASE)
            if invoice_match:
                result['invoice_number'] = invoice_match.group(1)
            
            # Try to find date
            date_match = re.search(r'(?:date|issued).*?(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})', text, re.IGNORECASE)
            if date_match:
                result['invoice_date'] = date_match.group(1)
            
            # Try to find amount
            amount_match = re.search(r'(?:total|amount|due).*?([₹$€£¥]?\s*[0-9]{1,3}(?:[,\s][0-9]{3})*(?:\.[0-9]{2})?)', text, re.IGNORECASE)
            if amount_match:
                amount_str = amount_match.group(1)
                clean_amount = re.sub(r'[₹$€£¥,\s]', '', amount_str)
                try:
                    result['total_amount'] = str(float(clean_amount))
                except:
                    pass
            
            logger.info(f"Manual extraction result: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Manual extraction failed: {e}")
            return result
    
    def _empty_result(self) -> Dict[str, Any]:
        """Return empty result structure."""
        return self._normalize_result({
            'invoice_number': '',
            'invoice_date': '',
            'due_date': '',
            'total_amount': None,
            'currency': '',
            'confidence': 0.0,
            'extraction_method': 'ocr_groq',
        })

