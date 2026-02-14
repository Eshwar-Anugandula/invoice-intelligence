"""
Simple test script to verify Groq API is working.
Usage: python test_groq.py
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_groq_connection():
    """Test basic Groq API connectivity."""
    
    print("=" * 60)
    print("GROQ API CONNECTION TEST")
    print("=" * 60)
    
    # Check if API key is set
    api_key = os.environ.get('GROQ_API_KEY')
    if not api_key:
        print("❌ ERROR: GROQ_API_KEY environment variable is not set!")
        print("\nPlease set your Groq API key:")
        print("  - Create a .env file in the backend directory")
        print("  - Add: GROQ_API_KEY=your_api_key_here")
        return False
    
    print(f"✓ API Key found: {api_key[:10]}...{api_key[-4:]}")
    
    # Try importing groq
    try:
        from groq import Groq
        print("✓ Groq library imported successfully")
    except ImportError as e:
        print(f"❌ ERROR: Failed to import groq library: {e}")
        print("\nPlease install groq:")
        print("  pip install groq")
        return False
    
    # Initialize Groq client
    try:
        client = Groq(api_key=api_key.strip())
        print("✓ Groq client initialized")
    except Exception as e:
        print(f"❌ ERROR: Failed to initialize Groq client: {e}")
        return False
    
    # Test simple API call
    print("\nTesting Groq API with a simple request...")
    print("-" * 60)
    
    try:
        model = os.environ.get('GROQ_MODEL', 'llama-3.3-70b-versatile')
        print(f"Using model: {model}")
        
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant. Respond in JSON format."
                },
                {
                    "role": "user",
                    "content": "Say hello and confirm you're working. Return JSON with a 'status' field set to 'working' and a 'message' field."
                }
            ],
            temperature=0.1,
            max_tokens=100,
            response_format={"type": "json_object"}
        )
        
        response_text = response.choices[0].message.content
        print("\n✓ Groq API Response:")
        print(response_text)
        print("\n✅ SUCCESS: Groq API is working correctly!")
        print("=" * 60)
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: Groq API call failed!")
        print(f"Error details: {e}")
        print("\nPossible issues:")
        print("  - Invalid API key")
        print("  - Network connection issues")
        print("  - API quota exceeded")
        print("  - Model name incorrect")
        print("=" * 60)
        return False


if __name__ == "__main__":
    success = test_groq_connection()
    sys.exit(0 if success else 1)






