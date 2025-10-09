/**
 * Optimized API service with error handling, retry logic, and caching.
 */

const API_BASE_URL = (process.env.REACT_APP_API_BASE || 'http://127.0.0.1:8000') + '/api/invoices/';

// Request timeout in milliseconds
const REQUEST_TIMEOUT = 60000; // 60 seconds for LLM processing

/**
 * Create abort controller with timeout
 */
const createTimeoutController = (timeoutMs = REQUEST_TIMEOUT) => {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
  return { controller, timeoutId };
};

/**
 * Upload a PDF file and return normalized extraction JSON from the backend.
 * Includes retry logic and better error handling.
 * 
 * @param {File} file - PDF file to upload
 * @param {Object} options - Upload options
 * @param {number} options.maxRetries - Maximum retry attempts (default: 2)
 * @param {Function} options.onProgress - Progress callback (not implemented yet)
 * @returns {Promise<Object>} Extracted invoice data
 * @throws {Error} Upload or extraction error
 */
export const uploadInvoice = async (file, options = {}) => {
  const { maxRetries = 2 } = options;
  
  // Validate file
  if (!file) {
    throw new Error('No file provided');
  }
  
  if (!file.name.toLowerCase().endsWith('.pdf')) {
    throw new Error('File must be a PDF');
  }
  
  if (file.size > 10 * 1024 * 1024) {
    throw new Error('File size must be less than 10MB');
  }
  
  const formData = new FormData();
  formData.append('pdf_file', file);
  
  let lastError = null;
  
  // Retry logic
  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      const { controller, timeoutId } = createTimeoutController();
      
      const response = await fetch(`${API_BASE_URL}upload/`, {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      });
      
      clearTimeout(timeoutId);
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.error || `Server error: ${response.status}`);
      }
      
      const data = await response.json();
      
      // Validate response structure
      if (!data || typeof data !== 'object') {
        throw new Error('Invalid response format from server');
      }
      
      return data;
      
    } catch (error) {
      lastError = error;
      
      // Don't retry on certain errors
      if (error.name === 'AbortError') {
        throw new Error('Request timeout - file may be too large or server is slow');
      }
      
      if (error.message.includes('File must be') || error.message.includes('No file')) {
        throw error; // Don't retry validation errors
      }
      
      // Log retry attempt
      if (attempt < maxRetries) {
        console.warn(`Upload attempt ${attempt + 1} failed, retrying...`, error.message);
        // Wait before retry (exponential backoff)
        await new Promise(resolve => setTimeout(resolve, 1000 * (attempt + 1)));
      }
    }
  }
  
  // All retries failed
  throw new Error(
    lastError?.message || 'Upload failed after multiple attempts. Please try again.'
  );
};

/**
 * Fetch list of invoices with pagination support.
 * 
 * @param {Object} params - Query parameters
 * @param {number} params.page - Page number (default: 1)
 * @param {number} params.pageSize - Items per page (default: 20)
 * @returns {Promise<Object>} Paginated invoice list
 */
export const fetchInvoices = async (params = {}) => {
  const { page = 1, pageSize = 20 } = params;
  
  try {
    const queryParams = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });
    
    const { controller, timeoutId } = createTimeoutController(10000); // 10s timeout for list
    
    const response = await fetch(`${API_BASE_URL}?${queryParams}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: controller.signal,
    });
    
    clearTimeout(timeoutId);
    
    if (!response.ok) {
      throw new Error(`Failed to fetch invoices: ${response.status}`);
    }
    
    return await response.json();
    
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new Error('Request timeout while fetching invoices');
    }
    throw error;
  }
};

/**
 * Get invoice by ID.
 * 
 * @param {number} id - Invoice ID
 * @returns {Promise<Object>} Invoice data
 */
export const getInvoice = async (id) => {
  try {
    const { controller, timeoutId } = createTimeoutController(5000);
    
    const response = await fetch(`${API_BASE_URL}${id}/`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: controller.signal,
    });
    
    clearTimeout(timeoutId);
    
    if (!response.ok) {
      throw new Error(`Failed to fetch invoice: ${response.status}`);
    }
    
    return await response.json();
    
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new Error('Request timeout while fetching invoice');
    }
    throw error;
  }
};

export default {
  uploadInvoice,
  fetchInvoices,
  getInvoice,
};
