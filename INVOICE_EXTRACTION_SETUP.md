# Invoice Intelligence - Multi-Method Extraction Setup Guide

This guide explains how to set up and use the advanced invoice extraction system with four different extraction methods and conflict resolution.

---

## 📋 Overview

The system now supports **four different extraction methods** for invoice data:

1. **Regex Pattern Extraction** - Fast pattern matching on text
2. **Gemini Vision Model** - AI vision analysis (handles vertical text)
3. **OCR + Groq LLM** - PaddleOCR text extraction + AI parsing
4. **PDF Text + Groq LLM** - Direct PDF text extraction + AI parsing

After all methods run, **Gemini Vision performs conflict resolution** to verify and produce the final result.

---

## 🔑 Required API Keys

### 1. Groq API Key (Required for methods 3 & 4)

**Get your key:** https://console.groq.com/keys

- Sign up for a free Groq account
- Navigate to API Keys section
- Create a new API key
- Model used: `llama-3.3-70b-versatile`

### 2. Google Gemini API Key (Required for methods 2 and conflict resolution)

**Get your key:** https://aistudio.google.com/app/apikey

- Sign in with your Google account
- Click "Get API Key"
- Create API key for new or existing project
- Model used: `gemini-1.5-flash`

---

## 🛠️ Installation

### 1. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

**Key dependencies installed:**
- `google-generativeai` - Gemini Vision
- `groq` - Groq LLM client
- `paddlepaddle` - PaddleOCR engine
- `paddleocr` - OCR library
- `opencv-python` - Image processing
- `pdf2image` - PDF to image conversion
- `Pillow` - Image handling

### 2. Configure Environment Variables

Create a `.env` file in the `backend` directory:

```bash
# backend/.env

# Django Configuration
SECRET_KEY=your-secret-key-here
DEBUG=True

# Groq API Configuration (Required for PDF Text + Groq and OCR + Groq methods)
GROQ_API_KEY=your-groq-api-key-here
GROQ_MODEL=llama-3.3-70b-versatile

# Google Gemini API Configuration (Required for Gemini Vision and Conflict Resolution)
GEMINI_API_KEY=your-gemini-api-key-here
GEMINI_MODEL=gemini-1.5-flash

# Optional: PDF Processing Configuration
PDF_MAX_PAGES=20
PDF_MAX_CHARS=20000
```

### 3. Apply Database Migrations

```bash
python manage.py migrate
```

### 4. Start the Server

```bash
python manage.py runserver
```

---

## 📊 Extraction Methods Explained

### Method 1: Regex Pattern Extraction
- **How it works:** Uses pre-compiled regex patterns to find invoice fields in text
- **Pros:** Very fast, no API calls, works offline
- **Cons:** Limited accuracy, struggles with non-standard formats
- **Best for:** Standard, well-structured invoices
- **Confidence:** ~0.7

### Method 2: Gemini Vision Model
- **How it works:** Sends invoice image directly to Google's Gemini Vision AI
- **Pros:** Handles vertical text, complex layouts, scanned images
- **Cons:** Requires API key, uses API credits
- **Best for:** Non-standard invoices, rotated text, complex layouts
- **Confidence:** ~0.9

### Method 3: OCR + Groq LLM Pipeline
- **How it works:** 
  1. PaddleOCR extracts raw text from image
  2. Groq LLM parses text to extract structured fields
- **Pros:** Robust OCR, intelligent parsing
- **Cons:** Slower, requires API key
- **Best for:** Scanned invoices, image-based PDFs
- **Confidence:** ~0.85

### Method 4: PDF Text + Groq LLM
- **How it works:**
  1. PyPDF2 extracts text directly from PDF
  2. Groq LLM parses text to extract fields
- **Pros:** Fast for machine-readable PDFs, intelligent parsing
- **Cons:** Doesn't work for scanned PDFs, requires API key
- **Best for:** Digital/native PDFs with selectable text
- **Confidence:** ~0.85

### Conflict Resolution (Gemini Vision)
- **How it works:** 
  1. Collects results from all 4 methods
  2. Sends invoice image + all results to Gemini Vision
  3. Gemini analyzes and verifies the correct values
- **Fallback:** If Gemini unavailable, uses voting/confidence scoring
- **Final Confidence:** ~0.95

---

## 🔧 API Usage

### Upload Invoice Endpoint

**POST** `/api/invoices/upload/`

**Request:**
```bash
curl -X POST http://localhost:8000/api/invoices/upload/ \
  -F "pdf_file=@invoice.pdf"
```

**Response:**
```json
{
  "invoice_id": 123,
  
  "invoice_number": "INV-2024-001",
  "invoice_date": "01/15/2024",
  "due_date": "within 30 days",
  "total_amount": "1234.56",
  "currency": "USD",
  
  "extraction_method": "conflict_resolved",
  "resolution_method": "gemini_vision",
  "confidence": 0.95,
  "processing_time_seconds": 3.42,
  
  "extraction_results": {
    "regex": {
      "invoice_number": "INV-2024-001",
      "invoice_date": "01/15/2024",
      "due_date": "02/14/2024",
      "total_amount": "1234.56",
      "currency": "USD",
      "confidence": 0.7
    },
    "gemini_vision": {
      "invoice_number": "INV-2024-001",
      "invoice_date": "01/15/2024",
      "due_date": "within 30 days",
      "total_amount": "1234.56",
      "currency": "USD",
      "confidence": 0.9
    },
    "ocr_groq": { ... },
    "pdf_text_groq": { ... }
  },
  
  "status": "success",
  "is_complete": true
}
```

### List Invoices Endpoint

**GET** `/api/invoices/`

**Query Parameters:**
- `invoice_number` - Filter by invoice number
- `method` - Filter by extraction method
- `date_from` - Filter by upload date (from)
- `date_to` - Filter by upload date (to)

**Example:**
```bash
curl http://localhost:8000/api/invoices/?method=conflict_resolved
```

### Get Invoice Details

**GET** `/api/invoices/{id}/`

Returns full invoice details including all extraction method results.

---

## 📁 Project Structure

```
backend/
├── invoices/
│   ├── extractors/
│   │   ├── __init__.py
│   │   ├── base_extractor.py          # Base class for all extractors
│   │   ├── regex_extractor.py         # Method 1: Regex patterns
│   │   ├── gemini_vision_extractor.py # Method 2: Gemini Vision
│   │   ├── ocr_groq_extractor.py      # Method 3: OCR + Groq
│   │   ├── pdf_text_groq_extractor.py # Method 4: PDF Text + Groq
│   │   └── conflict_resolver.py       # Conflict resolution
│   ├── models.py                      # Invoice model with JSON fields
│   ├── views.py                       # Orchestrates all extraction methods
│   ├── serializers.py                 # Response serialization
│   └── urls.py
├── requirements.txt
└── manage.py
```

---

## 🎯 Extracted Fields

The system extracts these fields from invoices:

1. **invoice_number**: Invoice/Account/Bill number (min 5 chars, must have digit)
2. **invoice_date**: Invoice/Billing date (MM/DD/YYYY format)
3. **due_date**: Payment due date or terms (e.g., "within 30 days", "Net 30", or "MM/DD/YYYY")
4. **total_amount**: Total amount due (numeric value)
5. **currency**: Currency code or symbol (USD, INR, EUR, $, ₹, etc.) - only if found

---

## 🚀 Performance Tips

1. **Use smaller images/PDFs** - Faster processing and lower API costs
2. **Set environment variables** - `PDF_MAX_PAGES=20` to limit processing
3. **Cache results** - The system caches extraction results for 1 hour
4. **Monitor API usage** - Both Groq and Gemini have rate limits

---

## 🐛 Troubleshooting

### "Module not found" errors
```bash
cd backend
pip install -r requirements.txt
```

### "API key not set" warnings
- Check your `.env` file in the `backend` directory
- Ensure variable names are correct: `GROQ_API_KEY`, `GEMINI_API_KEY`

### Some extraction methods return empty results
- **Normal behavior** - Not all methods work for all invoice types
- The conflict resolver will use the best available results

### "Decimal is not JSON serializable" error
- This has been fixed in the latest code
- Make sure you're using the updated `base_extractor.py` and `views.py`

### OCR not working on Windows
- Install poppler: Download from https://github.com/oschwartz10612/poppler-windows/releases/
- Add poppler `bin` directory to PATH

---

## 📈 Monitoring & Logs

Check Django logs for detailed extraction information:

```bash
tail -f backend/logs/django.log
```

Log entries show:
- Which methods are running
- Extraction results for each method
- Conflict resolution decisions
- Processing times

---

## 🔒 Security Notes

1. **Never commit `.env` file** - Add to `.gitignore`
2. **API Keys** - Keep them secret, rotate regularly
3. **Rate Limits** - Monitor API usage to avoid unexpected costs
4. **File Size** - System limits uploads to 10MB by default

---

## 🤝 Support

For issues or questions:
1. Check the logs in `backend/logs/django.log`
2. Verify all API keys are set correctly
3. Ensure all dependencies are installed
4. Check that migrations are applied

---

## 📝 Example .env File

```bash
# Copy this to backend/.env and fill in your API keys

SECRET_KEY=django-insecure-your-secret-key-change-this-in-production
DEBUG=True

# Get from https://console.groq.com/keys
GROQ_API_KEY=gsk_yourkeyhere

# Get from https://aistudio.google.com/app/apikey
GEMINI_API_KEY=AIzaSy_yourkeyhere

# Optional configurations
GROQ_MODEL=llama-3.3-70b-versatile
GEMINI_MODEL=gemini-1.5-flash
PDF_MAX_PAGES=20
LLM_DIAGNOSTICS=false
```

---

**System is now ready to use!** Upload an invoice to test all four extraction methods. 🎉

