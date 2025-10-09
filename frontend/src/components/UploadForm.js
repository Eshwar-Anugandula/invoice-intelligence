import React, { useState, useCallback, useMemo } from 'react';
import { uploadInvoice } from '../services/api';
import { supabase } from '../supabaseClient';

/**
 * Optimized UploadForm component with better state management and error handling.
 * Performance improvements: useCallback for memoization, better error messages.
 */
function UploadForm() {
  // State management
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadResult, setUploadResult] = useState(null);
  const [error, setError] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [saveStatus, setSaveStatus] = useState('');
  const [uploadProgress, setUploadProgress] = useState(0);

  // Memoized file validation
  const fileValidation = useMemo(() => {
    if (!selectedFile) return { valid: false, error: null };
    
    if (!selectedFile.name.toLowerCase().endsWith('.pdf')) {
      return { valid: false, error: 'File must be a PDF' };
    }
    
    if (selectedFile.size > 10 * 1024 * 1024) {
      return { valid: false, error: 'File size must be less than 10MB' };
    }
    
    return { valid: true, error: null };
  }, [selectedFile]);

  /**
   * Handle file selection with validation
   */
  const handleFileChange = useCallback(async (event) => {
    const file = event.target.files[0] || null;
    
    // Reset states
    setSelectedFile(file);
    setUploadResult(null);
    setError(null);
    setSaveStatus('');
    setUploadProgress(0);
    
    // Auto-upload if file is selected
    if (file) {
      await handleUpload(file);
    }
  }, []);

  /**
   * Handle drag and drop
   */
  const handleDrop = useCallback(async (event) => {
    event.preventDefault();
    event.stopPropagation();
    
    if (event.dataTransfer.files && event.dataTransfer.files[0]) {
      const file = event.dataTransfer.files[0];
      
      // Reset states
      setSelectedFile(file);
      setUploadResult(null);
      setError(null);
      setSaveStatus('');
      setUploadProgress(0);
      
      await handleUpload(file);
    }
  }, []);

  /**
   * Prevent default drag behavior
   */
  const handleDragOver = useCallback((event) => {
    event.preventDefault();
    event.stopPropagation();
  }, []);

  /**
   * Upload PDF to backend and optionally save to Supabase
   */
  const handleUpload = useCallback(async (fileParam) => {
    const fileToUpload = fileParam || selectedFile;
    
    if (!fileToUpload) {
      setError('Please select a file first.');
      return;
    }

    // Client-side validation
    if (!fileToUpload.name.toLowerCase().endsWith('.pdf')) {
      setError('Please select a PDF file.');
      return;
    }

    if (fileToUpload.size > 10 * 1024 * 1024) {
      setError('File size must be less than 10MB.');
      return;
    }

    try {
      setIsUploading(true);
      setError(null);
      setSaveStatus('Processing...');
      setUploadProgress(30);

      // Upload to backend
      const result = await uploadInvoice(fileToUpload, {
        maxRetries: 2,
      });
      
      setUploadProgress(70);
      setUploadResult(result);

      setUploadProgress(80);

      // Persist to Supabase if configured
      await saveToSupabase(result);
      
      setUploadProgress(100);
      
    } catch (err) {
      console.error('Upload error:', err);
      setUploadResult(null);
      setError(err.message || 'Failed to process invoice. Please try again.');
      setSaveStatus('');
      setUploadProgress(0);
    } finally {
      setIsUploading(false);
    }
  }, [selectedFile]);

  /**
   * Save extracted data to Supabase (if configured and user is authenticated)
   */
  const saveToSupabase = async (result) => {
    try {
      // Check if Supabase is configured
      if (!supabase) {
        console.log('Supabase not configured, skipping database save');
        return;
      }

      // Get current user session
      const { data: { session }, error: sessionError } = await supabase.auth.getSession();
      
      if (sessionError || !session) {
        console.log('User not authenticated, skipping database save');
        return;
      }

      // Prepare data for Supabase with user_id
      const dataToSave = {
        user_id: session.user.id,  // Required for RLS policy
        invoice_date: result['Invoice date'] || null,
        invoice_number: result['Invoice number'] || null,
        amount: result['Amount'] ? parseFloat(result['Amount']) : null,
        due_date: result['Due date'] || null,
        extraction_method: result.extraction_method || null,
      };

      console.log('Attempting to save to Supabase:', dataToSave);

      const { data, error: dbError } = await supabase
        .from('invoices_extracted')
        .insert(dataToSave);

      if (dbError) {
        console.error('Supabase insert error:', dbError);
        setSaveStatus(`Database error: ${dbError.message || 'Unknown error'}`);
      } else {
        console.log('Successfully saved to Supabase:', data);
        setSaveStatus('Saved to database');
      }
    } catch (dbErr) {
      console.error('Supabase exception:', dbErr);
      setSaveStatus(`Database error: ${dbErr.message || 'Connection failed'}`);
    }
  };

  /**
   * Format file size for display
   */
  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  };

  /**
   * Render extracted results in a clean table
   */
  const renderResults = () => {
    if (!uploadResult) return null;

    const rows = [
      { label: 'Invoice Date', value: uploadResult['Invoice date'] || 'Not found' },
      { label: 'Invoice Number', value: uploadResult['Invoice number'] || 'Not found' },
      { label: 'Amount Due', value: uploadResult['Amount'] ? `$${uploadResult['Amount']}` : 'Not found' },
      { label: 'Due Date', value: uploadResult['Due date'] || 'Not found' },
    ];

    return (
      <div className="card results-card">
        <div className="card-header">
          Extracted Details
        </div>
        <div className="card-body">
          {rows.map((r) => (
            <div className="row" key={r.label}>
              <div className="cell label">{r.label}</div>
              <div className="cell value">{r.value}</div>
            </div>
          ))}
          {uploadResult.cached && (
            <div style={{ marginTop: '10px', fontSize: '12px', color: '#6b7280' }}>
              ⚡ Result retrieved from cache
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="container">
      <header className="hero">
        <div className="brand">Invoice Intelligence</div>
        <h1>Upload and Extract Invoice Data</h1>
        <p className="subtitle">
          Secure, fast, and accurate extraction powered by AI for your finance workflows.
        </p>
      </header>

      <div className={`grid ${uploadResult ? '' : 'centered'}`}>
        <div className="card uploader-card">
          <div className="card-header">Invoice PDF</div>
          <div className="card-body">
            <label
              className="file-drop"
              onDragOver={handleDragOver}
              onDrop={handleDrop}
            >
              <input
                type="file"
                accept="application/pdf"
                onChange={handleFileChange}
                disabled={isUploading}
                hidden
              />
              <div className="file-drop-inner">
                <div className="file-icon">📄</div>
                <div>
                  <div className="file-title">
                    {isUploading ? 'Processing...' : 'Drag & drop your PDF here'}
                  </div>
                  <div className="file-sub">
                    {isUploading ? `${uploadProgress}% complete` : 'or click to browse'}
                  </div>
                </div>
              </div>
            </label>

            {selectedFile && (
              <div className="preview">
                <div className="preview-filename">
                  📎 {selectedFile.name}
                  <span style={{ marginLeft: '10px', color: '#6b7280', fontSize: '13px' }}>
                    ({formatFileSize(selectedFile.size)})
                  </span>
                </div>
                {fileValidation.error && (
                  <div className="error" style={{ marginTop: '5px', fontSize: '13px' }}>
                    {fileValidation.error}
                  </div>
                )}
              </div>
            )}

            <div className="actions">
              {uploadResult && (
                <button
                  className="btn btn-primary"
                  onClick={() => handleUpload()}
                  disabled={!selectedFile || isUploading || !fileValidation.valid}
                >
                  {isUploading ? 'Processing...' : 'Re-run Extraction'}
                </button>
              )}
              {error && <div className="error">❌ {error}</div>}
              {saveStatus && !error && (
                <div className="hint" style={{ color: '#10b981' }}>
                  ✓ {saveStatus}
                </div>
              )}
            </div>

            {/* Progress bar */}
            {isUploading && uploadProgress > 0 && (
              <div style={{ marginTop: '15px' }}>
                <div style={{
                  width: '100%',
                  height: '4px',
                  backgroundColor: '#e5e7eb',
                  borderRadius: '2px',
                  overflow: 'hidden'
                }}>
                  <div style={{
                    width: `${uploadProgress}%`,
                    height: '100%',
                    backgroundColor: '#3b82f6',
                    transition: 'width 0.3s ease'
                  }} />
                </div>
              </div>
            )}
          </div>
        </div>

        {renderResults()}
      </div>

      <footer className="footer">
        © {new Date().getFullYear()} Invoice Intelligence. All rights reserved.
      </footer>
    </div>
  );
}

export default UploadForm;
