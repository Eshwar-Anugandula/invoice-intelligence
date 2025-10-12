"""
Base extractor class that defines the interface for all extraction methods.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from decimal import Decimal


class BaseExtractor(ABC):
    """
    Abstract base class for invoice extractors.
    All extractors must implement the extract() method.
    """
    
    @abstractmethod
    def extract(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """
        Extract invoice data from a file.
        
        Args:
            file_path: Path to the invoice file (PDF or image)
            **kwargs: Additional extractor-specific parameters
        
        Returns:
            Dictionary with extracted fields:
            {
                'invoice_number': str,
                'invoice_date': str,
                'due_date': str,
                'total_amount': Decimal or None,
                'currency': str (optional),
                'confidence': float (optional),
                'raw_data': dict (optional)
            }
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if this extractor is available (has required dependencies/API keys).
        
        Returns:
            True if extractor is ready to use, False otherwise
        """
        pass
    
    def _normalize_result(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize extraction result to standard format.
        
        Args:
            data: Raw extraction result
        
        Returns:
            Normalized dictionary with standard field names
        """
        amount = self._parse_amount(data.get('total_amount'))
        
        return {
            'invoice_number': str(data.get('invoice_number', '') or ''),
            'invoice_date': str(data.get('invoice_date', '') or ''),
            'due_date': str(data.get('due_date', '') or ''),
            'total_amount': str(amount) if amount is not None else None,  # Convert Decimal to string for JSON
            'currency': str(data.get('currency', '') or ''),
            'confidence': float(data.get('confidence', 0.0)),
            'raw_data': data.get('raw_data', {}),
        }
    
    def _parse_amount(self, amount: Any) -> Optional[Decimal]:
        """
        Parse amount to Decimal with error handling.
        
        Args:
            amount: Amount value (str, int, float, or Decimal)
        
        Returns:
            Decimal value or None if parsing fails
        """
        if amount is None or amount == '':
            return None
        
        try:
            if isinstance(amount, Decimal):
                return amount
            elif isinstance(amount, (int, float)):
                return Decimal(str(amount))
            elif isinstance(amount, str):
                # Remove currency symbols and commas
                clean_amount = amount.replace('$', '').replace('₹', '').replace('€', '').replace('£', '')
                clean_amount = clean_amount.replace(',', '').strip()
                if clean_amount:
                    return Decimal(clean_amount)
        except Exception:
            pass
        
        return None
