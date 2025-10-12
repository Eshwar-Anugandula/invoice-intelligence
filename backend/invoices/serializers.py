"""
Enhanced serializers for multi-method invoice extraction.
Supports detailed extraction results and final verified output.
"""

from rest_framework import serializers
from .models import Invoice


class InvoiceSerializer(serializers.ModelSerializer):
    """
    Serializer for Invoice model with support for multiple extraction methods.
    Includes all extraction results and final verified data.
    """
    
    # Computed display fields
    amount_display = serializers.ReadOnlyField()
    is_complete = serializers.ReadOnlyField()
    
    # Extraction results (read-only for API responses)
    all_extraction_results = serializers.SerializerMethodField()
    final_result = serializers.SerializerMethodField()
    
    class Meta:
        model = Invoice
        fields = [
            # IDs and metadata
            'id',
            'file_name',
            'uploaded_at',
            
            # Final verified fields
            'invoice_number',
            'invoice_date',
            'due_date',
            'total_amount',
            'currency',
            'amount_display',
            
            # Extraction metadata
            'extraction_method',
            'resolution_method',
            'confidence_score',
            'processing_time_seconds',
            
            # Extraction results from all methods
            'regex_result',
            'gemini_vision_result',
            'ocr_groq_result',
            'pdf_text_groq_result',
            
            # Computed fields
            'is_complete',
            'all_extraction_results',
            'final_result',
        ]
        read_only_fields = [
            'id',
            'uploaded_at',
            'amount_display',
            'is_complete',
            'all_extraction_results',
            'final_result',
        ]
    
    def get_all_extraction_results(self, obj):
        """Get all extraction results in a structured format."""
        return obj.get_all_extraction_results()
    
    def get_final_result(self, obj):
        """Get the final verified extraction result."""
        return obj.get_final_result()
    
    def validate_total_amount(self, value):
        """Ensure amount is non-negative."""
        if value is not None and value < 0:
            raise serializers.ValidationError("Amount cannot be negative")
        return value
    
    def validate_invoice_number(self, value):
        """Validate invoice number format."""
        if value and value.lower() != 'none':
            if len(value) < 5:
                raise serializers.ValidationError("Invoice number must be at least 5 characters")
            if not any(c.isdigit() for c in value):
                raise serializers.ValidationError("Invoice number must contain at least one digit")
        return value


class InvoiceListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for invoice listing (without full extraction results).
    """
    
    amount_display = serializers.ReadOnlyField()
    is_complete = serializers.ReadOnlyField()
    
    class Meta:
        model = Invoice
        fields = [
            'id',
            'invoice_number',
            'invoice_date',
            'due_date',
            'total_amount',
            'currency',
            'amount_display',
            'file_name',
            'uploaded_at',
            'extraction_method',
            'confidence_score',
            'is_complete',
        ]
        read_only_fields = fields


class InvoiceUploadResponseSerializer(serializers.Serializer):
    """
    Serializer for invoice upload response.
    Returns final verified result and all extraction method results.
    """
    
    # Final verified result
    invoice_number = serializers.CharField(allow_blank=True)
    invoice_date = serializers.CharField(allow_blank=True)
    due_date = serializers.CharField(allow_blank=True)
    total_amount = serializers.DecimalField(
        max_digits=15,
        decimal_places=2,
        allow_null=True
    )
    currency = serializers.CharField(allow_blank=True)
    
    # Extraction metadata
    extraction_method = serializers.CharField()
    resolution_method = serializers.CharField()
    confidence = serializers.FloatField()
    processing_time_seconds = serializers.FloatField()
    
    # All extraction results
    extraction_results = serializers.DictField()
    
    # Database ID
    invoice_id = serializers.IntegerField()
