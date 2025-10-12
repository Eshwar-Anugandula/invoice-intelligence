"""
Enhanced Invoice model with multi-method extraction support.
Stores results from all extraction methods and final verified output.
"""

from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class Invoice(models.Model):
    """
    Invoice model with support for multiple extraction methods and conflict resolution.
    
    Stores:
    - Final verified extraction results
    - Raw results from all four extraction methods
    - Metadata about extraction process
    """
    
    # Final verified invoice fields
    invoice_number = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        help_text="Verified invoice number"
    )
    
    invoice_date = models.CharField(
        max_length=50,
        blank=True,
        db_index=True,
        help_text="Verified invoice date (MM/DD/YYYY or other format)"
    )
    
    due_date = models.CharField(
        max_length=100,
        blank=True,
        help_text="Payment due date (can be date or relative like 'within 30 days')"
    )
    
    total_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total amount due"
    )
    
    currency = models.CharField(
        max_length=10,
        blank=True,
        help_text="Currency code (USD, INR, EUR, etc.)"
    )
    
    # Extraction results from all methods (stored as JSON)
    regex_result = models.JSONField(
        blank=True,
        null=True,
        help_text="Results from regex extraction method"
    )
    
    gemini_vision_result = models.JSONField(
        blank=True,
        null=True,
        help_text="Results from Gemini Vision extraction method"
    )
    
    ocr_groq_result = models.JSONField(
        blank=True,
        null=True,
        help_text="Results from OCR + Groq LLM extraction method"
    )
    
    pdf_text_groq_result = models.JSONField(
        blank=True,
        null=True,
        help_text="Results from PDF Text + Groq LLM extraction method"
    )
    
    # Metadata fields
    file_name = models.CharField(
        max_length=255,
        blank=True,
        help_text="Original invoice filename"
    )
    
    uploaded_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="Timestamp when invoice was uploaded"
    )
    
    extraction_method = models.CharField(
        max_length=50,
        blank=True,
        choices=[
            ('regex', 'Regex Pattern Matching'),
            ('gemini_vision', 'Gemini Vision Model'),
            ('ocr_groq', 'OCR + Groq LLM'),
            ('pdf_text_groq', 'PDF Text + Groq LLM'),
            ('conflict_resolved', 'Conflict Resolved (Gemini Verification)'),
        ],
        help_text="Primary extraction method used for final result"
    )
    
    resolution_method = models.CharField(
        max_length=50,
        blank=True,
        help_text="Method used for conflict resolution (gemini_vision, fallback_voting, none)"
    )
    
    confidence_score = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0)],
        help_text="Confidence score of extraction (0.0 to 1.0)"
    )
    
    processing_time_seconds = models.FloatField(
        blank=True,
        null=True,
        help_text="Total processing time in seconds"
    )
    
    class Meta:
        ordering = ['-uploaded_at']
        
        indexes = [
            models.Index(fields=['invoice_date', '-uploaded_at'], name='inv_date_upload_idx'),
            models.Index(fields=['invoice_number', '-uploaded_at'], name='inv_num_upload_idx'),
            models.Index(fields=['total_amount', '-uploaded_at'], name='inv_amount_upload_idx'),
            models.Index(fields=['extraction_method', '-uploaded_at'], name='inv_method_upload_idx'),
        ]
        
        db_table = 'invoices'
        verbose_name = 'Invoice'
        verbose_name_plural = 'Invoices'
    
    def __str__(self):
        """String representation for admin and debugging."""
        return f"Invoice {self.invoice_number or f'#{self.id}'} - {self.invoice_date or 'No date'}"
    
    def __repr__(self):
        """Developer-friendly representation."""
        return (
            f"<Invoice id={self.id} "
            f"number={self.invoice_number!r} "
            f"date={self.invoice_date!r} "
            f"amount={self.total_amount} "
            f"method={self.extraction_method}>"
        )
    
    @property
    def amount_display(self) -> str:
        """Formatted amount for display with currency."""
        if self.total_amount is not None:
            currency_symbol = self._get_currency_symbol()
            return f"{currency_symbol}{self.total_amount:,.2f}"
        return "N/A"
    
    @property
    def is_complete(self) -> bool:
        """Check if all critical fields are populated."""
        return bool(
            self.invoice_number and
            self.invoice_number.lower() != 'none' and
            self.invoice_date and
            self.total_amount is not None
        )
    
    def _get_currency_symbol(self) -> str:
        """Get currency symbol from currency code."""
        currency_map = {
            'USD': '$',
            'INR': '₹',
            'EUR': '€',
            'GBP': '£',
            'JPY': '¥',
        }
        return currency_map.get(self.currency, self.currency or '$')
    
    def get_all_extraction_results(self) -> dict:
        """
        Get all extraction results in a structured format.
        
        Returns:
            Dictionary with all extraction results
        """
        return {
            'regex': self.regex_result or {},
            'gemini_vision': self.gemini_vision_result or {},
            'ocr_groq': self.ocr_groq_result or {},
            'pdf_text_groq': self.pdf_text_groq_result or {},
        }
    
    def get_final_result(self) -> dict:
        """
        Get the final verified extraction result.
        
        Returns:
            Dictionary with final invoice data
        """
        return {
            'invoice_number': self.invoice_number,
            'invoice_date': self.invoice_date,
            'due_date': self.due_date,
            'total_amount': str(self.total_amount) if self.total_amount else None,
            'currency': self.currency,
            'extraction_method': self.extraction_method,
            'resolution_method': self.resolution_method,
            'confidence': self.confidence_score,
        }
