"""
Poppler Installation Guide for Windows

The OCR extraction is failing because Poppler is not properly installed.
Poppler is required to convert PDF files to images for OCR processing.

SOLUTION 1: Download and Install Poppler
=========================================

1. Download Poppler for Windows:
   https://github.com/oschwartz10612/poppler-windows/releases/

2. Extract the zip file to a folder like:
   C:\poppler\

3. Add Poppler to your system PATH:
   - Open System Properties > Environment Variables
   - Add C:\poppler\bin to your PATH
   - Restart your terminal/IDE

SOLUTION 2: Use the Local Poppler (if you have it)
==================================================

If you already have Poppler downloaded, set the environment variable:

1. Create a .env file in your backend directory:
   POPPLER_PATH=C:\path\to\your\poppler\bin

2. Or set it in your system environment variables

SOLUTION 3: Install via Conda (if you have Conda)
=================================================

conda install -c conda-forge poppler

SOLUTION 4: Use Alternative OCR (Fallback)
==========================================

If Poppler installation is difficult, the system will fall back to:
- Simple OCR extractor using pytesseract
- Text extraction without OCR

TESTING
=======

After installing Poppler, test with:
python test_ocr_groq.py

The OCR should now work properly!
"""

# Quick test to check if Poppler is available
import os
import subprocess

def test_poppler():
    """Test if Poppler is available."""
    try:
        # Try to find poppler executables
        poppler_paths = [
            os.environ.get('POPPLER_PATH'),
            r'C:\Users\eshu5\Downloads\Release-25.07.0-0\poppler-25.07.0\Library\bin',
            r'C:\Program Files\poppler\bin',
            r'C:\poppler\bin',
            r'C:\Program Files (x86)\poppler\bin',
        ]
        
        for path in poppler_paths:
            if path and os.path.exists(path):
                pdftoppm_path = os.path.join(path, 'pdftoppm.exe')
                if os.path.exists(pdftoppm_path):
                    print(f"✓ Poppler found at: {path}")
                    return True
        
        # Try system PATH
        try:
            subprocess.run(['pdftoppm', '-h'], capture_output=True, check=True)
            print("✓ Poppler found in system PATH")
            return True
        except:
            pass
        
        print("❌ Poppler not found")
        print("Please install Poppler following the guide above")
        return False
        
    except Exception as e:
        print(f"❌ Error checking Poppler: {e}")
        return False

if __name__ == "__main__":
    print("Testing Poppler installation...")
    test_poppler()





