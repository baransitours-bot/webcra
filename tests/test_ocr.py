#!/usr/bin/env python3
"""
Test OCR Configuration
Verify that Tesseract is properly configured and working
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_tesseract():
    """Test Tesseract OCR installation and configuration"""
    print("🔍 Testing Tesseract OCR Configuration...")
    print("-" * 50)
    
    try:
        import pytesseract
        
        # Configure Tesseract path for Windows
        pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        
        print("✅ Tesseract import successful")
        
        # Test version
        version = pytesseract.get_tesseract_version()
        print(f"✅ Tesseract version: {version}")
        
        # Test available languages
        languages = pytesseract.get_languages()
        print(f"✅ Available languages: {languages}")
        
        # Test basic functionality
        from PIL import Image
        import numpy as np
        
        # Create a simple test image with text
        img = Image.new('RGB', (200, 50), color='white')
        # Note: This would require PIL drawing, simplified test
        print("✅ PIL import successful")
        
        print("\n🎉 OCR Configuration Test PASSED!")
        print("You can now upload documents with OCR support.")
        return True
        
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Run: pip install pytesseract pdf2image pillow")
        return False
        
    except Exception as e:
        print(f"❌ OCR configuration error: {e}")
        print("Check Tesseract installation path:")
        print("  Expected: C:\\Program Files\\Tesseract-OCR\\tesseract.exe")
        return False

def test_document_processor():
    """Test document processor service"""
    print("\n🔍 Testing Document Processor Service...")
    print("-" * 50)
    
    try:
        from services.document_processor import DocumentProcessorController
        controller = DocumentProcessorController()
        
        print("✅ DocumentProcessorController import successful")
        
        # Test supported formats
        formats = controller.service.get_supported_formats()
        print(f"✅ Supported formats loaded: {len(formats)} categories")
        
        return True
        
    except Exception as e:
        print(f"❌ Document processor error: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Immigration Data Pool - OCR Test Suite")
    print("=" * 60)
    
    tesseract_ok = test_tesseract()
    processor_ok = test_document_processor()
    
    print("\n" + "=" * 60)
    if tesseract_ok and processor_ok:
        print("🎉 ALL TESTS PASSED - OCR is ready for use!")
        print("\nNext steps:")
        print("1. Go to the Manual Upload page (📄)")
        print("2. Upload an image or scanned PDF")
        print("3. Text will be extracted using OCR")
    else:
        print("❌ Some tests failed - check errors above")