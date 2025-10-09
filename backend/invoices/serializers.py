"""
Optimized serializer with proper field handling and validation.
"""

from rest_framework import serializers
from .models import Invoice
from decimal import Decimal


class InvoiceSerializer(serializers.ModelSerializer):
    """
    Serializer for Invoice model with computed fields and validation.
    """
    
    # Add computed display fields
    amount_display = serializers.ReadOnlyField()
    is_complete = serializers.ReadOnlyField()
    
    class Meta:
        model = Invoice
        fields = [
            'id',
            'billing_date',
            'invoice_number',
            'total_amount_due',
            'amount_display',  # Formatted amount
            'auto_pay',
            'file_name',
            'uploaded_at',
            'extraction_method',
            'is_complete',  # Completeness flag
        ]
        read_only_fields = ['id', 'uploaded_at', 'amount_display', 'is_complete']
    
    def validate_total_amount_due(self, value):
        """Ensure amount is non-negative."""
        if value is not None and value < 0:
            raise serializers.ValidationError("Amount cannot be negative")
        return value
    
    def validate_invoice_number(self, value):
        """Validate invoice number format."""
        if value and value != 'none':
            if len(value) < 5:
                raise serializers.ValidationError("Invoice number must be at least 5 characters")
            if not any(c.isdigit() for c in value):
                raise serializers.ValidationError("Invoice number must contain at least one digit")
        return value
