"""
Optimized LLM-based invoice extraction using Groq API.
Improvements: Connection pooling, text-based extraction, better error handling.
"""

import os
import json
import time
import logging
import re
from typing import Dict, Any, Optional
from decimal import Decimal, InvalidOperation

import PyPDF2
import requests

logger = logging.getLogger(__name__)


# Pre-compiled regex patterns for validation
DATE_PATTERN = re.compile(r'^\d{1,2}/\d{1,2}/\d{2,4}$')


class GroqLLMExtractor:
    """
    High-reliability invoice extractor powered by Groq-hosted models.
    Optimized with connection pooling and reusable session.
    """

    def __init__(self,
                 api_key: Optional[str] = None,
                 model_name: Optional[str] = None,
                 request_timeout_seconds: int = 30,
                 max_retries: int = 2):
        self.api_key = api_key or os.environ.get('GROQ_API_KEY')
        self.model_name = model_name or os.environ.get('GROQ_MODEL', 'llama-3.3-70b-versatile')
        self.request_timeout_seconds = request_timeout_seconds
        self.max_retries = max_retries
        self.base_url = os.environ.get('GROQ_BASE_URL', 'https://api.groq.com/openai/v1/chat/completions')
        
        # Connection pooling for better performance
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json'
        })
        
        # Log configuration (mask API key)
        try:
            masked_key = (
                self.api_key[:4] + '***' + self.api_key[-4:]
            ) if self.api_key and len(self.api_key) > 8 else ('set' if self.api_key else 'missing')
            logger.info(f"Groq LLM extractor initialized: model='{self.model_name}', api_key={masked_key}")
        except Exception:
            pass

    def is_available(self) -> bool:
        """Check if LLM extractor is available (API key set)."""
        return bool(self.api_key)

    def extract_from_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract fields from a PDF file using LLM.
        
        Args:
            pdf_path: Path to PDF file
        
        Returns:
            Dictionary with extracted invoice fields
        """
        text = self._extract_text_from_pdf(pdf_path)
        return self.extract_from_pdf_text(text)
    
    def extract_from_pdf_text(self, text: str) -> Dict[str, Any]:
        """
        Extract fields from already-extracted PDF text using LLM.
        This avoids duplicate PDF parsing when text is already available.
        
        Args:
            text: Extracted PDF text content
        
        Returns:
            Dictionary with extracted invoice fields
        """
        if not text or len(text) < 10:
            return self._empty_result('no_text')
        
        # Log diagnostics if enabled
        self._log_diagnostics('pdf_text', text[:1500])
        
        prompt = self._build_prompt(text)
        self._log_diagnostics('prompt', prompt[:2500])
        
        raw_response = self._call_llm(prompt)
        if not raw_response:
            return self._empty_result('llm_error')
        
        parsed = self._parse_llm_json(raw_response)
        normalized = self._normalize_fields(parsed)
        normalized['extraction_method'] = 'groq_llm'
        
        # Add diagnostics if enabled
        self._log_diagnostics('llm_response', raw_response[:2000])
        if self._diagnostics_enabled():
            normalized['llm_raw'] = raw_response
            normalized['llm_parsed'] = parsed
        
        return normalized

    def _extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF file with character limit."""
        try:
            with open(pdf_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                content = ''
                for page in reader.pages:
                    content += page.extract_text() or ''
            
            # Truncate to avoid excessive token usage
            max_chars = int(os.environ.get('GROQ_MAX_CHARS', '20000'))
            if len(content) > max_chars:
                logger.warning(f"PDF text truncated from {len(content)} to {max_chars} chars")
                content = content[:max_chars]
            
            return content
        except Exception as e:
            logger.error(f"LLM PDF text extraction failed: {e}")
            return ''

    def _build_prompt(self, text: str) -> str:
        """Build optimized prompt for LLM with clear instructions and schema."""
        schema = {
            "type": "object",
            "properties": {
                "billing_date": {"type": "string", "description": "Invoice date in MM/DD/YYYY format"},
                "invoice_number": {"type": "string", "description": "Invoice or account number"},
                "total_amount_due": {"type": ["string", "number", "null"], "description": "Total amount as number"},
                "auto_pay": {"type": "string", "description": "Due date (MM/DD/YYYY) or Yes/No for autopay"}
            },
            "required": ["billing_date", "invoice_number", "total_amount_due", "auto_pay"]
        }

        instructions = (
            "You are an expert invoice parser. Extract these FOUR fields from the invoice:\n\n"
            "1. billing_date: Look for 'Invoice Date', 'Billing Date', 'Statement Date', 'Issue Date', "
            "'Date of Issue', 'Bill Date'. Return in MM/DD/YYYY format.\n\n"
            "2. invoice_number: Look for 'Invoice Number', 'Invoice #', 'Invoice No', 'Account Number', "
            "'Account #', 'Statement Number', 'Reference', 'Ref No', 'Bill Number'. "
            "Must be >=5 characters and contain at least one digit.\n\n"
            "3. total_amount_due: Look for 'Total Amount Due', 'Amount Due', 'Total Due', 'Total', "
            "'Balance Due', 'Current Charges', 'Amount Payable'. Return as numeric value (e.g., 1234.56).\n\n"
            "4. auto_pay: Look for 'Due Date', 'Payment Due', 'Payment Due Date', 'Pay By', "
            "'Last Date', 'Last Date of Payment', 'Autopay', 'Auto Pay'. "
            "Return date in MM/DD/YYYY format OR 'Yes'/'No' for autopay status.\n\n"
            "Output ONLY valid JSON matching the schema. No code fences, no commentary. "
            "Use empty string \"\" for missing strings, null for missing amounts."
        )

        return (
            f"{instructions}\n\n"
            f"Schema: {json.dumps(schema, separators=(',', ':'))}\n\n"
            f"Invoice Text:\n{text}\n\n"
            f"JSON Output:"
        )

    def _call_llm(self, prompt: str) -> Optional[str]:
        """
        Call Groq LLM API with retry logic and connection pooling.
        Uses session for connection reuse across requests.
        """
        if not self.api_key:
            logger.warning('GROQ_API_KEY not set; skipping LLM call')
            return None

        # Update authorization header
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}'
        })
        
        payload = {
            'model': self.model_name,
            'messages': [
                {"role": "system", "content": "You are a precise JSON extraction function. Output only valid JSON."},
                {"role": "user", "content": prompt}
            ],
            'temperature': float(os.environ.get('GROQ_TEMPERATURE', '0.1')),
            'max_tokens': int(os.environ.get('GROQ_MAX_TOKENS', '512')),
            'response_format': {"type": "json_object"}
        }

        last_err = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = self.session.post(
                    self.base_url,
                    json=payload,
                    timeout=self.request_timeout_seconds,
                )
                
                if resp.status_code == 200:
                    data = resp.json()
                    content = data['choices'][0]['message']['content']
                    logger.info(f"LLM extraction successful on attempt {attempt + 1}")
                    return content
                else:
                    last_err = f"HTTP {resp.status_code}: {resp.text[:300]}"
                    logger.warning(f"LLM API error (attempt {attempt + 1}): {last_err}")
            
            except requests.exceptions.Timeout:
                last_err = f"Request timeout after {self.request_timeout_seconds}s"
                logger.warning(f"LLM timeout (attempt {attempt + 1})")
            
            except requests.exceptions.RequestException as e:
                last_err = f"Request error: {str(e)}"
                logger.warning(f"LLM request error (attempt {attempt + 1}): {e}")
            
            except Exception as e:
                last_err = f"Unexpected error: {str(e)}"
                logger.error(f"LLM unexpected error (attempt {attempt + 1}): {e}")
            
            # Exponential backoff
            if attempt < self.max_retries:
                sleep_time = 0.5 * (2 ** attempt)  # 0.5s, 1s, 2s...
                time.sleep(sleep_time)

        logger.error(f"Groq LLM call failed after {self.max_retries + 1} attempts: {last_err}")
        return None

    def _parse_llm_json(self, raw: str) -> Dict[str, Any]:
        """Parse JSON response from LLM with fallback extraction."""
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # Try to extract JSON from response
            try:
                start = raw.find('{')
                end = raw.rfind('}')
                if start != -1 and end != -1 and end > start:
                    return json.loads(raw[start:end+1])
            except Exception as e:
                logger.error(f"Failed to parse LLM JSON: {e}")
        
        logger.warning("LLM returned invalid JSON, using empty result")
        return {}

    def _normalize_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize and validate extracted fields."""
        billing_date = self._clean_date(str(data.get('billing_date', '') or ''))
        invoice_number = self._clean_invoice_number(str(data.get('invoice_number', '') or ''))
        amount = self._clean_amount(data.get('total_amount_due'))
        auto_pay = self._clean_auto_pay(str(data.get('auto_pay', '') or ''))

        return {
            'billing_date': billing_date,
            'account_number': invoice_number if invoice_number else 'none',
            'total_amount_due': amount,
            'auto_pay': auto_pay,
        }

    def _clean_date(self, val: str) -> str:
        """Validate date format."""
        val = (val or '').strip()
        return val if DATE_PATTERN.match(val) else ''

    def _clean_invoice_number(self, val: str) -> str:
        """Validate invoice number format."""
        val = (val or '').strip()
        if len(val) >= 5 and any(c.isdigit() for c in val):
            return val
        return ''

    def _clean_amount(self, val: Any) -> Optional[Decimal]:
        """Clean and validate amount value."""
        if val is None:
            return None
        
        try:
            if isinstance(val, (int, float, Decimal)):
                amount = Decimal(str(val))
                return amount if amount >= 0 else None
            
            if isinstance(val, str):
                cleaned = val.replace('$', '').replace(',', '').strip()
                if not cleaned:
                    return None
                amount = Decimal(cleaned)
                return amount if amount >= 0 else None
        
        except (InvalidOperation, ValueError) as e:
            logger.warning(f"Failed to parse amount '{val}': {e}")
        
        return None

    def _clean_auto_pay(self, val: str) -> str:
        """Clean autopay field (date or boolean)."""
        v = (val or '').strip().lower()
        
        if v in ('yes', 'true', '1'):
            return 'Yes'
        if v in ('no', 'false', '0'):
            return 'No'
        
        # Check if it's a date
        if DATE_PATTERN.match(v):
            return v
        
        return ''

    def _empty_result(self, reason: str) -> Dict[str, Any]:
        """Return empty result with failure reason."""
        logger.warning(f"LLM extraction failed: {reason}")
        return {
            'billing_date': '',
            'account_number': 'none',
            'total_amount_due': None,
            'auto_pay': '',
            'extraction_method': f'groq_llm_{reason}',
            'llm_failure_reason': reason,
        }
    
    def _diagnostics_enabled(self) -> bool:
        """Check if diagnostics logging is enabled."""
        debug = os.environ.get('DEBUG', 'True').lower() in ('1', 'true', 'yes')
        diag = os.environ.get('LLM_DIAGNOSTICS', '0').lower() in ('1', 'true', 'yes')
        return debug or diag
    
    def _log_diagnostics(self, label: str, content: str):
        """Log diagnostics if enabled."""
        if self._diagnostics_enabled() and content:
            snippet = content if isinstance(content, str) else str(content)
            logger.info(f"[DIAGNOSTICS] {label}: {snippet}")
    
    def __del__(self):
        """Close session on cleanup."""
        try:
            if hasattr(self, 'session'):
                self.session.close()
        except Exception:
            pass
