"""
OCR + Groq LLM pipeline for invoice extraction.
Uses PaddleOCR to extract text, then Groq LLM to parse structured data.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from groq import Groq
from paddleocr import PaddleOCR
from PIL import Image
from pdf2image import convert_from_path

from .base_extractor import BaseExtractor

logger = logging.getLogger(__name__)


class OCRGroqExtractor(BaseExtractor):
    """
    Two-stage extraction: OCR + LLM parsing.
    Uses PaddleOCR for robust text extraction, then Groq LLM for intelligent parsing.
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
        
        # Initialize PaddleOCR
        try:
            self.ocr = PaddleOCR(
                use_angle_cls=True,
                lang='en'
            )
            logger.info("PaddleOCR initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize PaddleOCR: {e}")
            self.ocr = None
    
    def is_available(self) -> bool:
        """Check if both OCR and Groq are available."""
        return self.ocr is not None and self.groq_client is not None
    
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
        Extract text from file using PaddleOCR.
        Handles both PDFs and images.
        """
        try:
            file_lower = file_path.lower()
            
            # Convert PDF to image if needed
            if file_lower.endswith('.pdf'):
                poppler_path = os.environ.get('POPPLER_PATH', r'C:\Users\eshu5\Downloads\Release-25.07.0-0\poppler-25.07.0\Library\bin')
                images = convert_from_path(
                    file_path,
                    first_page=1,
                    last_page=3,  # Process up to 3 pages
                    dpi=200,
                    poppler_path=poppler_path if os.path.exists(poppler_path) else None
                )
                
                all_text = []
                for idx, img in enumerate(images):
                    logger.info(f"Running OCR on page {idx + 1}")
                    result = self.ocr.ocr(img, cls=True)
                    
                    # Extract text from OCR result
                    page_text = self._parse_ocr_result(result)
                    all_text.append(page_text)
                
                return "\n\n".join(all_text)
            
            else:
                # Process image directly
                result = self.ocr.ocr(file_path, cls=True)
                return self._parse_ocr_result(result)
                
        except Exception as e:
            logger.error(f"OCR text extraction failed: {e}")
            return ""
    
    def _parse_ocr_result(self, ocr_result) -> str:
        """
        Parse PaddleOCR result to extract text.
        
        Args:
            ocr_result: Result from PaddleOCR
        
        Returns:
            Extracted text string
        """
        try:
            if not ocr_result or not ocr_result[0]:
                return ""
            
            text_lines = []
            for line in ocr_result[0]:
                if line and len(line) >= 2:
                    # line is typically: [bbox, (text, confidence)]
                    text = line[1][0] if isinstance(line[1], tuple) else line[1]
                    text_lines.append(str(text))
            
            return "\n".join(text_lines)
        except Exception as e:
            logger.error(f"Failed to parse OCR result: {e}")
            return ""
    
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
            return self._parse_json_response(response_text)
            
        except Exception as e:
            logger.error(f"Groq parsing failed: {e}")
            return {}
    
    def _build_groq_prompt(self, ocr_text: str) -> str:
        """Build prompt for Groq LLM."""
        return f"""Extract the following fields from this invoice OCR text:

1. **invoice_number**: Invoice/Bill/Account/Reference number (must be at least 5 characters with at least one digit)
2. **invoice_date**: Invoice/Billing/Issue date (return in MM/DD/YYYY format)
3. **due_date**: Payment due date (can be MM/DD/YYYY format OR relative like "within 30 days", "Net 30", etc.)
4. **total_amount**: Total amount due (numeric value only, no currency symbols)
5. **currency**: Currency code or symbol (USD, INR, EUR, $, ₹, etc.) - only if found

OCR Text:
{ocr_text}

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
            'extraction_method': 'ocr_groq',
        })

