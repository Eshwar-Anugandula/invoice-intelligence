"""
Conflict resolution using Gemini Vision for final validation.
Compares results from all four extraction methods and produces verified output.
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
import google.generativeai as genai
from PIL import Image
from pdf2image import convert_from_path

logger = logging.getLogger(__name__)


class ConflictResolver:
    """
    Resolve conflicts between multiple extraction results using Gemini Vision.
    Analyzes the original invoice image and all extraction results to produce the most accurate final output.
    """
    
    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        """
        Initialize conflict resolver.
        
        Args:
            api_key: Google API key (defaults to GEMINI_API_KEY env var)
            model_name: Gemini model name (defaults to gemini-1.5-flash)
        """
        self.api_key = api_key or os.environ.get('GEMINI_API_KEY')
        self.model_name = model_name or os.environ.get('GEMINI_MODEL', 'gemini-1.5-flash')
        
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel(self.model_name)
                logger.info(f"Conflict resolver initialized with Gemini model: {self.model_name}")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini for conflict resolution: {e}")
                self.model = None
        else:
            self.model = None
            logger.warning("GEMINI_API_KEY not set, conflict resolver will use fallback logic")
    
    def is_available(self) -> bool:
        """Check if Gemini-based conflict resolution is available."""
        return self.model is not None
    
    def resolve(
        self,
        file_path: str,
        extraction_results: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Resolve conflicts between multiple extraction results.
        
        Args:
            file_path: Path to the original invoice file
            extraction_results: Dictionary mapping method names to their results
                Example: {
                    'regex': {...},
                    'gemini_vision': {...},
                    'ocr_groq': {...},
                    'pdf_text_groq': {...}
                }
        
        Returns:
            Dictionary with verified final results
        """
        if not extraction_results:
            logger.warning("No extraction results to resolve")
            return self._empty_result()
        
        try:
            if self.is_available():
                # Use Gemini Vision for intelligent conflict resolution
                return self._resolve_with_gemini(file_path, extraction_results)
            else:
                # Use fallback voting/confidence logic
                return self._resolve_with_fallback(extraction_results)
                
        except Exception as e:
            logger.error(f"Conflict resolution failed: {e}", exc_info=True)
            # Return best available result
            return self._resolve_with_fallback(extraction_results)
    
    def _resolve_with_gemini(
        self,
        file_path: str,
        extraction_results: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Use Gemini Vision to verify and resolve conflicts.
        
        Args:
            file_path: Path to invoice file
            extraction_results: All extraction results
        
        Returns:
            Verified final result
        """
        try:
            # Prepare invoice image
            image = self._prepare_image(file_path)
            if image is None:
                logger.warning("Could not prepare image, using fallback resolution")
                return self._resolve_with_fallback(extraction_results)
            
            # Build verification prompt
            prompt = self._build_verification_prompt(extraction_results)
            
            # Call Gemini Vision
            response = self.model.generate_content([prompt, image])
            
            # Parse response
            result = self._parse_response(response.text)
            result['resolution_method'] = 'gemini_vision'
            result['confidence'] = 0.95  # Highest confidence for verified result
            
            logger.info("Conflict resolved using Gemini Vision")
            return result
            
        except Exception as e:
            logger.error(f"Gemini verification failed: {e}")
            return self._resolve_with_fallback(extraction_results)
    
    def _resolve_with_fallback(self, extraction_results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        Fallback conflict resolution using voting and confidence scoring.
        
        Args:
            extraction_results: All extraction results
        
        Returns:
            Best result based on voting and confidence
        """
        logger.info("Using fallback conflict resolution")
        
        # Collect all values for each field
        fields = ['invoice_number', 'invoice_date', 'due_date', 'total_amount', 'currency']
        final_result = {}
        
        for field in fields:
            values = []
            for method, result in extraction_results.items():
                value = result.get(field)
                confidence = result.get('confidence', 0.5)
                # For total_amount, also accept numeric values
                if field == 'total_amount':
                    if value is not None and value != '' and str(value).strip():
                        values.append((value, confidence, method))
                elif value and value != '':
                    values.append((value, confidence, method))
            
            if values:
                # Sort by confidence (highest first)
                values.sort(key=lambda x: x[1], reverse=True)
                # Use highest confidence value
                final_result[field] = values[0][0]
            else:
                final_result[field] = '' if field != 'total_amount' else None
        
        final_result['resolution_method'] = 'fallback_voting'
        final_result['confidence'] = 0.8
        
        logger.info(f"Fallback resolution completed: {final_result}")
        return final_result
    
    def _prepare_image(self, file_path: str) -> Optional[Image.Image]:
        """Convert file to PIL Image for Gemini Vision."""
        try:
            file_lower = file_path.lower()
            
            if file_lower.endswith('.pdf'):
                poppler_path = os.environ.get('POPPLER_PATH', r'C:\Users\eshu5\Downloads\Release-25.07.0-0\poppler-25.07.0\Library\bin')
                images = convert_from_path(
                    file_path,
                    first_page=1,
                    last_page=1,
                    dpi=200,
                    fmt='jpeg',
                    poppler_path=poppler_path if os.path.exists(poppler_path) else None
                )
                return images[0] if images else None
            
            elif file_lower.endswith(('.png', '.jpg', '.jpeg', '.tiff', '.bmp')):
                return Image.open(file_path)
            
            else:
                logger.error(f"Unsupported file format: {file_path}")
                return None
                
        except Exception as e:
            logger.error(f"Image preparation failed: {e}")
            return None
    
    def _build_verification_prompt(self, extraction_results: Dict[str, Dict[str, Any]]) -> str:
        """Build prompt for Gemini Vision verification."""
        
        # Format extraction results for the prompt
        results_text = "**Extraction Results from Four Different Methods:**\n\n"
        
        for method, result in extraction_results.items():
            results_text += f"**Method: {method}**\n"
            results_text += f"- Invoice Number: {result.get('invoice_number', 'N/A')}\n"
            results_text += f"- Invoice Date: {result.get('invoice_date', 'N/A')}\n"
            results_text += f"- Due Date: {result.get('due_date', 'N/A')}\n"
            results_text += f"- Total Amount: {result.get('total_amount', 'N/A')}\n"
            results_text += f"- Currency: {result.get('currency', 'N/A')}\n"
            results_text += f"- Confidence: {result.get('confidence', 0.0)}\n\n"
        
        prompt = f"""You are an expert invoice verification system. You have received extraction results from four different methods for the same invoice. Your task is to analyze the original invoice image and determine the CORRECT values for each field.

{results_text}

**Your Task:**
1. Look at the original invoice image carefully
2. Compare all four extraction results
3. Determine the most accurate value for each field based on what you see in the image
4. For conflicts, trust what you see in the image over the extraction results
5. Pay attention to vertical text, complex layouts, and subtle details

**Fields to Verify:**
1. **invoice_number**: Must be at least 5 characters with at least one digit
2. **invoice_date**: Return in MM/DD/YYYY format
3. **due_date**: Can be MM/DD/YYYY OR relative terms like "within 30 days", "Net 30", etc.
4. **total_amount**: Numeric value only (no currency symbols). IMPORTANT: Look for "Total", "Amount Due", "Balance", etc. Extract the number!
5. **currency**: Currency code (USD, INR, EUR, etc.) or symbol - only if found

**Output Format:**
Return ONLY a JSON object with the verified values:
{{
    "invoice_number": "verified_value_or_empty",
    "invoice_date": "MM/DD/YYYY_or_empty",
    "due_date": "MM/DD/YYYY_or_relative_term_or_empty",
    "total_amount": "numeric_value_as_string_or_null",
    "currency": "currency_code_or_empty"
}}

Be precise and accurate. CRITICAL: For total_amount, extract the numeric value you see (e.g., "1234.56" not "$1,234.56"). If a field cannot be determined from the image, use empty string ("") for text fields or null for amounts.

Output ONLY the JSON, no additional text."""
        
        return prompt
    
    def _parse_response(self, response_text: str) -> Dict[str, Any]:
        """Parse JSON response from Gemini."""
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown or text
            try:
                if '```' in response_text:
                    parts = response_text.split('```')
                    for part in parts:
                        part = part.strip()
                        if part.startswith('json'):
                            part = part[4:].strip()
                        if part.startswith('{') and part.endswith('}'):
                            return json.loads(part)
                
                start = response_text.find('{')
                end = response_text.rfind('}')
                if start != -1 and end != -1 and end > start:
                    return json.loads(response_text[start:end+1])
            except Exception as e:
                logger.error(f"Failed to extract JSON from response: {e}")
        
        logger.warning("Could not parse Gemini verification response")
        return {}
    
    def _empty_result(self) -> Dict[str, Any]:
        """Return empty result structure."""
        return {
            'invoice_number': '',
            'invoice_date': '',
            'due_date': '',
            'total_amount': None,
            'currency': '',
            'resolution_method': 'none',
            'confidence': 0.0,
        }

