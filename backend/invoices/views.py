"""
Enhanced invoice upload view with four extraction methods and conflict resolution.
Orchestrates all extraction methods and produces verified final output.
"""

import os
import tempfile
import logging
import time
from django.shortcuts import render
from django.core.cache import cache
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, viewsets
from typing import Dict, Any, Optional
from decimal import Decimal

from .models import Invoice
from .serializers import InvoiceSerializer, InvoiceListSerializer
from .extractors import (
    RegexExtractor,
    GeminiVisionExtractor,
    OCRGroqExtractor,
    PDFTextGroqExtractor,
    ConflictResolver
)
from .extractors.simple_ocr_extractor import SimpleOCRExtractor

logger = logging.getLogger(__name__)


class UploadInvoice(APIView):
    """
    Advanced invoice upload handler with four extraction methods and conflict resolution.
    
    Extraction Pipeline:
    1. Regex Pattern Extraction
    2. Gemini Vision Model
    3. OCR + Groq LLM
    4. PDF Text + Groq LLM
    5. Conflict Resolution (Gemini Vision verification)
    
    Returns final verified result with all method results for transparency.
    """
    
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Initialize all extractors (singleton pattern for efficiency)
        self.regex_extractor = RegexExtractor()
        self.gemini_vision_extractor = GeminiVisionExtractor()
        self.ocr_groq_extractor = OCRGroqExtractor()
        self.pdf_text_groq_extractor = PDFTextGroqExtractor()
        self.simple_ocr_extractor = SimpleOCRExtractor()  # Fallback OCR
        self.conflict_resolver = ConflictResolver()
        
        logger.info("Invoice extraction pipeline initialized")
    
    def post(self, request, *args, **kwargs):
        """
        Handle invoice upload and extraction.
        
        Process:
        1. Validate uploaded file
        2. Run all four extraction methods in parallel (where possible)
        3. Resolve conflicts using Gemini Vision
        4. Save to database
        5. Return comprehensive results
        """
        start_time = time.time()
        
        # Validate file input
        if 'pdf_file' not in request.FILES:
            return Response(
                {'error': 'No PDF file provided.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        pdf_file = request.FILES['pdf_file']
        
        # Validate file type
        if not pdf_file.name.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg')):
            return Response(
                {'error': 'Uploaded file must be PDF or image (PNG, JPG, JPEG).'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate file size
        if pdf_file.size > self.MAX_FILE_SIZE:
            return Response(
                {'error': f'File size exceeds {self.MAX_FILE_SIZE / (1024*1024):.0f}MB limit.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        temp_file_path = None
        try:
            # Save to temporary file
            temp_file_path = self._save_temp_file(pdf_file)
            logger.info(f"Processing invoice: {pdf_file.name}")
            
            # Run all extraction methods
            extraction_results = self._run_all_extractors(temp_file_path)
            
            # Resolve conflicts and get final result
            final_result = self._resolve_conflicts(temp_file_path, extraction_results)
            
            # Calculate processing time
            processing_time = time.time() - start_time
            
            # Save to database
            invoice = self._save_invoice(
                pdf_file.name,
                extraction_results,
                final_result,
                processing_time
            )
            
            # Prepare response (using frontend-compatible field names)
            response_data = {
                'invoice_id': invoice.id,
                
                # Final verified result (OLD field names for frontend compatibility)
                'Invoice number': invoice.invoice_number,
                'Invoice date': invoice.invoice_date,
                'Due date': invoice.due_date,
                'Amount': str(invoice.total_amount) if invoice.total_amount else None,
                
                # Also include new field names for flexibility
                'invoice_number': invoice.invoice_number,
                'invoice_date': invoice.invoice_date,
                'due_date': invoice.due_date,
                'total_amount': str(invoice.total_amount) if invoice.total_amount else None,
                'currency': invoice.currency,
                
                # Metadata
                'extraction_method': invoice.extraction_method,
                'resolution_method': invoice.resolution_method,
                'confidence': invoice.confidence_score,
                'processing_time_seconds': round(processing_time, 2),
                
                # All extraction results (for transparency)
                'extraction_results': {
                    'regex': extraction_results.get('regex', {}),
                    'gemini_vision': extraction_results.get('gemini_vision', {}),
                    'ocr_groq': extraction_results.get('ocr_groq', {}),
                    'pdf_text_groq': extraction_results.get('pdf_text_groq', {}),
                },
                
                # Status
                'status': 'success',
                'is_complete': invoice.is_complete,
            }
            
            logger.info(
                f"Invoice extraction completed: {invoice.id} "
                f"(method: {invoice.extraction_method}, "
                f"time: {processing_time:.2f}s)"
            )
            
            return Response(response_data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            logger.error(f"Invoice processing failed: {str(e)}", exc_info=True)
            return Response(
                {
                    'error': f'Failed to process invoice: {str(e)}',
                    'status': 'error'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        finally:
            # Clean up temporary file
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    os.unlink(temp_file_path)
                except Exception as e:
                    logger.warning(f"Failed to clean up temp file: {e}")
    
    def _save_temp_file(self, uploaded_file) -> str:
        """Save uploaded file to temporary location."""
        suffix = os.path.splitext(uploaded_file.name)[1]
        temp_fd, temp_path = tempfile.mkstemp(suffix=suffix)
        
        try:
            with os.fdopen(temp_fd, 'wb') as temp_file:
                for chunk in uploaded_file.chunks(chunk_size=8192):
                    temp_file.write(chunk)
            return temp_path
        except Exception:
            os.close(temp_fd)
            raise
    
    def _run_all_extractors(self, file_path: str) -> Dict[str, Dict[str, Any]]:
        """
        Run all four extraction methods.
        
        Args:
            file_path: Path to the invoice file
        
        Returns:
            Dictionary mapping method names to their extraction results
        """
        results = {}
        
        # Method 1: Regex extraction
        logger.info("Running regex extraction...")
        try:
            if self.regex_extractor.is_available():
                results['regex'] = self.regex_extractor.extract(file_path)
                logger.info(f"Regex extraction completed: {results['regex'].get('invoice_number', 'N/A')}")
            else:
                results['regex'] = self._empty_result('regex')
                logger.warning("Regex extractor not available")
        except Exception as e:
            logger.error(f"Regex extraction failed: {e}")
            results['regex'] = self._empty_result('regex')
        
        # Method 2: Gemini Vision extraction
        logger.info("Running Gemini Vision extraction...")
        try:
            if self.gemini_vision_extractor.is_available():
                results['gemini_vision'] = self.gemini_vision_extractor.extract(file_path)
                logger.info(f"Gemini Vision extraction completed: {results['gemini_vision'].get('invoice_number', 'N/A')}")
            else:
                results['gemini_vision'] = self._empty_result('gemini_vision')
                logger.warning("Gemini Vision extractor not available (API key not set)")
        except Exception as e:
            logger.error(f"Gemini Vision extraction failed: {e}")
            results['gemini_vision'] = self._empty_result('gemini_vision')
        
        # Method 3: OCR + Groq extraction
        logger.info("Running OCR + Groq extraction...")
        try:
            if self.ocr_groq_extractor.is_available():
                results['ocr_groq'] = self.ocr_groq_extractor.extract(file_path)
                logger.info(f"OCR + Groq extraction completed: {results['ocr_groq'].get('invoice_number', 'N/A')}")
            else:
                # Try fallback OCR
                logger.warning("OCR + Groq extractor not available, trying fallback OCR...")
                if self.simple_ocr_extractor.is_available():
                    results['ocr_groq'] = self.simple_ocr_extractor.extract(file_path)
                    logger.info("Fallback OCR extraction completed")
                else:
                    results['ocr_groq'] = self._empty_result('ocr_groq')
                    logger.warning("Both OCR extractors not available")
        except Exception as e:
            logger.error(f"OCR + Groq extraction failed: {e}")
            results['ocr_groq'] = self._empty_result('ocr_groq')
        
        # Method 4: PDF Text + Groq extraction
        logger.info("Running PDF Text + Groq extraction...")
        try:
            if self.pdf_text_groq_extractor.is_available():
                results['pdf_text_groq'] = self.pdf_text_groq_extractor.extract(file_path)
                logger.info(f"PDF Text + Groq extraction completed: {results['pdf_text_groq'].get('invoice_number', 'N/A')}")
            else:
                results['pdf_text_groq'] = self._empty_result('pdf_text_groq')
                logger.warning("PDF Text + Groq extractor not available (API key not set)")
        except Exception as e:
            logger.error(f"PDF Text + Groq extraction failed: {e}")
            results['pdf_text_groq'] = self._empty_result('pdf_text_groq')
        
        return results
    
    def _resolve_conflicts(
        self,
        file_path: str,
        extraction_results: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Resolve conflicts between extraction results using Gemini Vision.
        
        Args:
            file_path: Path to invoice file
            extraction_results: Results from all extraction methods
        
        Returns:
            Final verified result
        """
        logger.info("Resolving conflicts...")
        
        try:
            final_result = self.conflict_resolver.resolve(file_path, extraction_results)
            
            # Determine which method to credit
            if final_result.get('resolution_method') == 'gemini_vision':
                final_result['extraction_method'] = 'conflict_resolved'
            else:
                # Use the method with highest confidence
                best_method = self._get_best_method(extraction_results)
                final_result['extraction_method'] = best_method
            
            logger.info(
                f"Conflict resolution completed: "
                f"method={final_result.get('extraction_method')}, "
                f"confidence={final_result.get('confidence', 0.0)}"
            )
            
            return final_result
            
        except Exception as e:
            logger.error(f"Conflict resolution failed: {e}")
            # Fallback: use best available result
            return self._get_best_result(extraction_results)
    
    def _get_best_method(self, extraction_results: Dict[str, Dict[str, Any]]) -> str:
        """Get the extraction method with highest confidence."""
        best_method = 'regex'
        best_confidence = 0.0
        
        for method, result in extraction_results.items():
            confidence = result.get('confidence', 0.0)
            if confidence > best_confidence:
                best_confidence = confidence
                best_method = method
        
        return best_method
    
    def _get_best_result(self, extraction_results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Get the best extraction result based on confidence and completeness."""
        best_result = None
        best_score = -1
        
        for method, result in extraction_results.items():
            # Calculate score based on confidence and field completeness
            confidence = result.get('confidence', 0.0)
            completeness = sum([
                bool(result.get('invoice_number')),
                bool(result.get('invoice_date')),
                bool(result.get('due_date')),
                bool(result.get('total_amount')),
            ]) / 4.0
            
            score = (confidence * 0.7) + (completeness * 0.3)
            
            if score > best_score:
                best_score = score
                best_result = result.copy()
                best_result['extraction_method'] = method
        
        return best_result or self._empty_result('none')
    
    def _save_invoice(
        self,
        file_name: str,
        extraction_results: Dict[str, Dict[str, Any]],
        final_result: Dict[str, Any],
        processing_time: float
    ) -> Invoice:
        """
        Save invoice to database with all extraction results.
        
        Args:
            file_name: Original filename
            extraction_results: All extraction results
            final_result: Final verified result
            processing_time: Processing time in seconds
        
        Returns:
            Saved Invoice instance
        """
        # Parse final result
        invoice_number = final_result.get('invoice_number', '')
        invoice_date = final_result.get('invoice_date', '')
        due_date = final_result.get('due_date', '')
        total_amount = final_result.get('total_amount')
        currency = final_result.get('currency', '')
        
        # Parse amount if it's a string
        if isinstance(total_amount, str):
            try:
                total_amount = Decimal(total_amount.replace(',', ''))
            except Exception:
                total_amount = None
        elif isinstance(total_amount, Decimal):
            # Already a Decimal, keep it
            pass
        
        # Sanitize extraction results for JSON storage (convert Decimal to string)
        sanitized_results = {}
        for method, result in extraction_results.items():
            sanitized_results[method] = self._sanitize_for_json(result)
        
        # Create invoice record
        invoice = Invoice.objects.create(
            # Final verified fields
            invoice_number=invoice_number or '',
            invoice_date=invoice_date or '',
            due_date=due_date or '',
            total_amount=total_amount,
            currency=currency or '',
            
            # All extraction results (sanitized)
            regex_result=sanitized_results.get('regex', {}),
            gemini_vision_result=sanitized_results.get('gemini_vision', {}),
            ocr_groq_result=sanitized_results.get('ocr_groq', {}),
            pdf_text_groq_result=sanitized_results.get('pdf_text_groq', {}),
            
            # Metadata
            file_name=file_name,
            extraction_method=final_result.get('extraction_method', 'unknown'),
            resolution_method=final_result.get('resolution_method', 'none'),
            confidence_score=final_result.get('confidence', 0.0),
            processing_time_seconds=processing_time,
        )
        
        logger.info(f"Invoice saved to database: ID={invoice.id}")
        return invoice
    
    def _sanitize_for_json(self, data: Any) -> Any:
        """
        Recursively sanitize data for JSON serialization.
        Converts Decimal objects to strings.
        
        Args:
            data: Data to sanitize
        
        Returns:
            JSON-serializable data
        """
        if isinstance(data, Decimal):
            return str(data)
        elif isinstance(data, dict):
            return {key: self._sanitize_for_json(value) for key, value in data.items()}
        elif isinstance(data, (list, tuple)):
            return [self._sanitize_for_json(item) for item in data]
        else:
            return data
    
    def _empty_result(self, method: str) -> Dict[str, Any]:
        """Return empty result structure."""
        return {
            'invoice_number': '',
            'invoice_date': '',
            'due_date': '',
            'total_amount': None,
            'currency': '',
            'confidence': 0.0,
            'extraction_method': method,
        }


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only API for listing and retrieving invoices.
    Supports filtering, searching, and pagination.
    """
    
    queryset = Invoice.objects.all().order_by('-uploaded_at')
    
    def get_serializer_class(self):
        """Use lightweight serializer for list, full serializer for detail."""
        if self.action == 'list':
            return InvoiceListSerializer
        return InvoiceSerializer
    
    def get_queryset(self):
        """
        Optionally filter invoices by query parameters.
        Supports: invoice_number, date_from, date_to, method
        """
        queryset = Invoice.objects.all().order_by('-uploaded_at')
        
        # Filter by invoice number
        invoice_number = self.request.query_params.get('invoice_number')
        if invoice_number:
            queryset = queryset.filter(invoice_number__icontains=invoice_number)
        
        # Filter by extraction method
        method = self.request.query_params.get('method')
        if method:
            queryset = queryset.filter(extraction_method=method)
        
        # Filter by date range
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(uploaded_at__gte=date_from)
        if date_to:
            queryset = queryset.filter(uploaded_at__lte=date_to)
        
        return queryset
