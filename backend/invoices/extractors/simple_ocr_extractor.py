"""
Simple OCR extractor using pytesseract as fallback.
Use this if PaddleOCR fails to install or work.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
import pytesseract
from PIL import Image
from pdf2image import convert_from_path

from .base_extractor import BaseExtractor

logger = logging.getLogger(__name__)


class SimpleOCRExtractor(BaseExtractor):
    """
    Simple OCR extractor using pytesseract.
    Fallback when PaddleOCR is not available.
    """
    
    def __init__(self):
        """Initialize simple OCR extractor."""
        self.available = self._check_availability()
        if self.available:
            logger.info("Simple OCR (pytesseract) initialized")
        else:
            logger.warning("Simple OCR not available - install pytesseract")
    
    def _check_availability(self) -> bool:
        """Check if pytesseract is available."""
        try:
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False
    
    def is_available(self) -> bool:
        """Check if OCR is available."""
        return self.available
    
    def extract(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """
        Extract text using simple OCR.
        
        Args:
            file_path: Path to PDF or image file
            **kwargs: Optional parameters
        
        Returns:
            Dictionary with extracted text
        """
        if not self.is_available():
            logger.warning("Simple OCR not available")
            return self._empty_result()
        
        try:
            # Extract text using OCR
            ocr_text = self._extract_text_with_ocr(file_path)
            
            if not ocr_text or len(ocr_text) < 50:
                logger.warning(f"Insufficient OCR text from {file_path}")
                return self._empty_result()
            
            logger.info(f"OCR extracted {len(ocr_text)} characters")
            
            # Return raw text for now (you can add Groq parsing later)
            result = {
                'raw_text': ocr_text,
                'confidence': 0.6,  # Lower confidence for simple OCR
                'extraction_method': 'simple_ocr',
            }
            
            logger.info(f"Simple OCR extraction completed for {file_path}")
            return self._normalize_result(result)
            
        except Exception as e:
            logger.error(f"Simple OCR extraction failed: {e}", exc_info=True)
            return self._empty_result()
    
    def _extract_text_with_ocr(self, file_path: str) -> str:
        """Extract text from file using pytesseract."""
        try:
            file_lower = file_path.lower()
            
            if file_lower.endswith('.pdf'):
                # Convert PDF to image
                poppler_path = os.environ.get('POPPLER_PATH', r'C:\Users\eshu5\Downloads\Release-25.07.0-0\poppler-25.07.0\Library\bin')
                images = convert_from_path(
                    file_path,
                    first_page=1,
                    last_page=3,
                    dpi=200,
                    poppler_path=poppler_path if os.path.exists(poppler_path) else None
                )
                
                all_text = []
                for img in images:
                    text = pytesseract.image_to_string(img)
                    all_text.append(text)
                
                return "\n\n".join(all_text)
            else:
                # Process image directly
                return pytesseract.image_to_string(Image.open(file_path))
                
        except Exception as e:
            logger.error(f"OCR text extraction failed: {e}")
            return ""
    
    def _empty_result(self) -> Dict[str, Any]:
        """Return empty result structure."""
        return self._normalize_result({
            'raw_text': '',
            'confidence': 0.0,
            'extraction_method': 'simple_ocr',
        })





