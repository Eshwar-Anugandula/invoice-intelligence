"""
Fallback OCR extractor using pytesseract if PaddleOCR fails.
"""

import os
import logging
from typing import Dict, Any, Optional
import pytesseract
from PIL import Image
from pdf2image import convert_from_path

logger = logging.getLogger(__name__)


class FallbackOCRExtractor:
    """Fallback OCR using pytesseract if PaddleOCR fails."""
    
    def __init__(self):
        """Initialize fallback OCR."""
        self.available = self._check_availability()
    
    def _check_availability(self) -> bool:
        """Check if pytesseract is available."""
        try:
            # Test pytesseract
            pytesseract.get_tesseract_version()
            logger.info("Fallback OCR (pytesseract) is available")
            return True
        except Exception as e:
            logger.warning(f"Fallback OCR not available: {e}")
            return False
    
    def extract_text(self, file_path: str) -> str:
        """Extract text using pytesseract."""
        if not self.available:
            return ""
        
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
            logger.error(f"Fallback OCR failed: {e}")
            return ""


# Test function
def test_fallback_ocr():
    """Test fallback OCR functionality."""
    extractor = FallbackOCRExtractor()
    if extractor.available:
        print("✓ Fallback OCR (pytesseract) is available")
        return True
    else:
        print("❌ Fallback OCR not available")
        print("Install: pip install pytesseract")
        print("Also install Tesseract OCR engine from: https://github.com/UB-Mannheim/tesseract/wiki")
        return False


if __name__ == "__main__":
    test_fallback_ocr()





