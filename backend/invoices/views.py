"""
Enhanced invoice upload view with four extraction methods and conflict resolution.
Orchestrates all extraction methods and produces verified final output.
"""

import os
import tempfile
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError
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
    
    Features:
    - Parallel processing for all 4 extractors (configurable)
    - Timeout handling for each extractor
    - Fallback mechanisms for failed extractors
    - Comprehensive logging and performance metrics
    
    Returns final verified result with all method results for transparency.
    """
    
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    PARALLEL_EXTRACTION = True  # Enable/disable parallel processing
    EXTRACTION_TIMEOUT = 60  # Timeout per extractor in seconds
    MAX_WORKERS = 4  # Maximum number of parallel workers
    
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
            
            # Calculate processing time and extraction statistics
            processing_time = time.time() - start_time
            extraction_stats = self._get_extraction_statistics(extraction_results)
            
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
                
                # Performance and statistics
                'extraction_statistics': extraction_stats,
                'parallel_processing_enabled': self.PARALLEL_EXTRACTION,
                'extraction_timeout_seconds': self.EXTRACTION_TIMEOUT,
                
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
        Run all four extraction methods in parallel using ThreadPoolExecutor.
        
        Args:
            file_path: Path to the invoice file
        
        Returns:
            Dictionary mapping method names to their extraction results
        """
        results = {}
        
        # Define extraction tasks with their respective extractors
        extraction_tasks = [
            ('regex', self.regex_extractor),
            ('gemini_vision', self.gemini_vision_extractor),
            ('ocr_groq', self.ocr_groq_extractor),
            ('pdf_text_groq', self.pdf_text_groq_extractor)
        ]
        
        logger.info(f"Starting {'parallel' if self.PARALLEL_EXTRACTION else 'sequential'} extraction with all 4 methods...")
        start_time = time.time()
        
        if self.PARALLEL_EXTRACTION:
            # Use ThreadPoolExecutor for parallel execution
            with ThreadPoolExecutor(max_workers=self.MAX_WORKERS, thread_name_prefix="extractor") as executor:
                # Submit all extraction tasks
                future_to_method = {}
                
                for method_name, extractor in extraction_tasks:
                    if extractor.is_available():
                        future = executor.submit(self._run_single_extractor, method_name, extractor, file_path)
                        future_to_method[future] = method_name
                        logger.info(f"Submitted {method_name} extraction task")
                    else:
                        logger.warning(f"{method_name} extractor not available, skipping")
                        results[method_name] = self._empty_result(method_name)
                
                # Collect results as they complete (with timeout)
                timeout_seconds = self.EXTRACTION_TIMEOUT
                completed_count = 0
                
                for future in as_completed(future_to_method, timeout=timeout_seconds):
                    method_name = future_to_method[future]
                    completed_count += 1
                    
                    try:
                        result = future.result(timeout=timeout_seconds)
                        results[method_name] = result
                        
                        # Display detailed timing information
                        extraction_time = result.get('extraction_time_seconds', 0)
                        invoice_number = result.get('invoice_number', 'N/A')
                        confidence = result.get('confidence', 0.0)
                        
                        logger.info(f"📊 {method_name.upper()} COMPLETED:")
                        logger.info(f"   ⏱️  Time: {extraction_time:.2f}s")
                        logger.info(f"   📄 Invoice: {invoice_number}")
                        logger.info(f"   🎯 Confidence: {confidence:.2f}")
                        
                    except TimeoutError:
                        logger.error(f"⏰ {method_name} extraction timed out after {timeout_seconds}s")
                        timeout_result = self._empty_result(method_name)
                        timeout_result['extraction_time_seconds'] = timeout_seconds
                        timeout_result['extractor_name'] = method_name
                        timeout_result['error'] = 'timeout'
                        results[method_name] = timeout_result
                        
                    except Exception as e:
                        logger.error(f"❌ {method_name} extraction failed: {e}")
                        error_result = self._empty_result(method_name)
                        error_result['extractor_name'] = method_name
                        error_result['error'] = str(e)
                        results[method_name] = error_result
                    
                    logger.info(f"🔄 Progress: {completed_count}/{len(future_to_method)} extractors completed")
        else:
            # Sequential processing fallback
            logger.info("Using sequential processing mode")
            for method_name, extractor in extraction_tasks:
                if extractor.is_available():
                    results[method_name] = self._run_single_extractor(method_name, extractor, file_path)
                else:
                    logger.warning(f"{method_name} extractor not available, skipping")
                    results[method_name] = self._empty_result(method_name)
        
        # Handle OCR fallback if needed
        if 'ocr_groq' in results and results['ocr_groq'].get('invoice_number') == '':
            logger.info("OCR + Groq failed, trying fallback OCR...")
            try:
                if self.simple_ocr_extractor.is_available():
                    fallback_result = self.simple_ocr_extractor.extract(file_path)
                    if fallback_result.get('invoice_number'):
                        results['ocr_groq'] = fallback_result
                        logger.info("Fallback OCR extraction successful")
            except Exception as e:
                logger.error(f"Fallback OCR extraction failed: {e}")
        
        total_time = time.time() - start_time
        successful_extractions = sum(1 for result in results.values() if result.get('invoice_number'))
        
        logger.info(f"{'Parallel' if self.PARALLEL_EXTRACTION else 'Sequential'} extraction completed in {total_time:.2f} seconds")
        logger.info(f"Successful extractions: {successful_extractions}/{len(results)}")
        
        # Log detailed timing summary
        logger.info("=" * 60)
        logger.info("📈 DETAILED TIMING SUMMARY")
        logger.info("=" * 60)
        
        for method_name, result in results.items():
            extraction_time = result.get('extraction_time_seconds', 0)
            invoice_number = result.get('invoice_number', 'N/A')
            confidence = result.get('confidence', 0.0)
            status = "✅ SUCCESS" if invoice_number and invoice_number != 'N/A' else "❌ FAILED"
            
            logger.info(f"{method_name.upper():<15} | {status} | {extraction_time:>6.2f}s | Invoice: {invoice_number:<10} | Confidence: {confidence:.2f}")
        
        logger.info("=" * 60)
        
        # Log performance metrics
        if self.PARALLEL_EXTRACTION:
            individual_times = [result.get('extraction_time_seconds', 0) for result in results.values()]
            max_time = max(individual_times) if individual_times else 0
            min_time = min(individual_times) if individual_times else 0
            avg_time = sum(individual_times) / len(individual_times) if individual_times else 0
            
            logger.info(f"⚡ PARALLEL PROCESSING ANALYSIS:")
            logger.info(f"   Total Wall Time: {total_time:.2f}s")
            logger.info(f"   Fastest Extractor: {min_time:.2f}s")
            logger.info(f"   Slowest Extractor: {max_time:.2f}s")
            logger.info(f"   Average Individual Time: {avg_time:.2f}s")
            
            # Calculate efficiency
            if max_time > 0:
                efficiency = (sum(individual_times) / max_time) * 100
                logger.info(f"   Parallel Efficiency: {efficiency:.1f}%")
            
            # Estimate sequential time
            estimated_sequential_time = sum(individual_times)
            time_saved = estimated_sequential_time - total_time
            if estimated_sequential_time > 0:
                improvement_percent = (time_saved / estimated_sequential_time) * 100
                logger.info(f"   Estimated Sequential Time: {estimated_sequential_time:.2f}s")
                logger.info(f"   Time Saved: {time_saved:.2f}s ({improvement_percent:.1f}% improvement)")
        
        logger.info("=" * 60)
        
        return results
    
    def _run_single_extractor(self, method_name: str, extractor, file_path: str) -> Dict[str, Any]:
        """
        Run a single extractor with error handling and timing.
        
        Args:
            method_name: Name of the extraction method
            extractor: Extractor instance
            file_path: Path to the invoice file
        
        Returns:
            Extraction result dictionary with timing information
        """
        start_time = time.time()
        try:
            logger.info(f"🚀 Starting {method_name} extraction...")
            result = extractor.extract(file_path)
            
            end_time = time.time()
            extraction_time = end_time - start_time
            
            logger.info(f"✅ {method_name} extraction completed successfully in {extraction_time:.2f}s")
            
            # Add timing information to result
            result['extraction_time_seconds'] = round(extraction_time, 2)
            result['extractor_name'] = method_name
            
            return result
            
        except Exception as e:
            end_time = time.time()
            extraction_time = end_time - start_time
            
            logger.error(f"❌ {method_name} extraction failed after {extraction_time:.2f}s: {e}")
            
            error_result = self._empty_result(method_name)
            error_result['extraction_time_seconds'] = round(extraction_time, 2)
            error_result['extractor_name'] = method_name
            error_result['error'] = str(e)
            
            return error_result
    
    def _get_extraction_statistics(self, extraction_results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate extraction statistics for performance monitoring.
        
        Args:
            extraction_results: Results from all extraction methods
        
        Returns:
            Dictionary with extraction statistics
        """
        stats = {
            'total_methods': len(extraction_results),
            'successful_methods': 0,
            'failed_methods': 0,
            'methods_with_data': {},
            'confidence_scores': {},
            'extraction_times': {},
            'timing_analysis': {}
        }
        
        for method_name, result in extraction_results.items():
            has_invoice_number = bool(result.get('invoice_number'))
            confidence = result.get('confidence', 0.0)
            
            if has_invoice_number:
                stats['successful_methods'] += 1
            else:
                stats['failed_methods'] += 1
            
            stats['methods_with_data'][method_name] = {
                'has_invoice_number': has_invoice_number,
                'has_invoice_date': bool(result.get('invoice_date')),
                'has_due_date': bool(result.get('due_date')),
                'has_total_amount': bool(result.get('total_amount')),
                'has_currency': bool(result.get('currency'))
            }
            
            stats['confidence_scores'][method_name] = confidence
            
            # Add timing information
            extraction_time = result.get('extraction_time_seconds', 0)
            stats['extraction_times'][method_name] = extraction_time
        
        # Calculate timing analysis
        individual_times = list(stats['extraction_times'].values())
        if individual_times:
            stats['timing_analysis'] = {
                'fastest_time': min(individual_times),
                'slowest_time': max(individual_times),
                'average_time': sum(individual_times) / len(individual_times),
                'total_individual_time': sum(individual_times)
            }
        
        return stats
    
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
