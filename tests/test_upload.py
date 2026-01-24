"""
Test script to verify document upload functionality
"""

import sys
from pathlib import Path

# Test 1: Can we import the document processor?
print("=" * 60)
print("TEST 1: Importing Document Processor")
print("=" * 60)

try:
    from services.document_processor import DocumentProcessorController
    print("✓ Document Processor imported successfully")
except Exception as e:
    print(f"✗ Failed to import: {e}")
    sys.exit(1)

# Test 2: Can we get supported formats?
print("\n" + "=" * 60)
print("TEST 2: Supported Formats")
print("=" * 60)

try:
    controller = DocumentProcessorController()
    formats = controller.service.get_supported_formats()
    print(f"✓ Supported formats: {formats}")
except Exception as e:
    print(f"✗ Failed: {e}")
    sys.exit(1)

# Test 3: Check if extractors work
print("\n" + "=" * 60)
print("TEST 3: Testing Extractors")
print("=" * 60)

from services.document_processor.extractors import ExtractorFactory

# Test each extractor
test_results = {}

# PDF
try:
    from services.document_processor.extractors import PDFExtractor
    print("✓ PDFExtractor available")
    test_results['PDF'] = 'OK'
except Exception as e:
    print(f"✗ PDFExtractor failed: {e}")
    test_results['PDF'] = str(e)

# Word
try:
    from services.document_processor.extractors import WordExtractor
    print("✓ WordExtractor available")
    test_results['Word'] = 'OK'
except Exception as e:
    print(f"✗ WordExtractor failed: {e}")
    test_results['Word'] = str(e)

# Excel
try:
    from services.document_processor.extractors import ExcelExtractor
    print("✓ ExcelExtractor available")
    test_results['Excel'] = 'OK'
except Exception as e:
    print(f"✗ ExcelExtractor failed: {e}")
    test_results['Excel'] = str(e)

# Image/OCR
try:
    from services.document_processor.extractors import ImageExtractor
    print("✓ ImageExtractor available")
    test_results['Image'] = 'OK'
except Exception as e:
    print(f"✗ ImageExtractor failed: {e}")
    test_results['Image'] = str(e)

# Test 4: Check dependencies
print("\n" + "=" * 60)
print("TEST 4: Checking Dependencies")
print("=" * 60)

dependencies = {
    'pdfplumber': 'PDF text extraction',
    'pdf2image': 'PDF to image conversion',
    'pytesseract': 'OCR',
    'docx': 'Word documents (python-docx)',
    'openpyxl': 'Excel spreadsheets',
    'pptx': 'PowerPoint (python-pptx)',
    'PIL': 'Image processing (Pillow)'
}

missing = []
for module, description in dependencies.items():
    try:
        __import__(module)
        print(f"✓ {module:15} - {description}")
    except ImportError:
        print(f"✗ {module:15} - {description} (MISSING)")
        missing.append(module)

# Test 5: Create a test file and process it
print("\n" + "=" * 60)
print("TEST 5: Creating Test Text File")
print("=" * 60)

test_file = Path("data/test_upload.txt")
test_file.parent.mkdir(parents=True, exist_ok=True)

test_content = """
Immigration Test Document

This is a test document to verify the manual upload functionality.

Visa Information:
- Type: Work Visa
- Country: Canada
- Processing Time: 4-6 weeks
- Fee: $1,500

Requirements:
1. Valid passport
2. Job offer letter
3. Educational credentials
4. Language test results
"""

test_file.write_text(test_content)
print(f"✓ Created test file: {test_file}")

# Test 6: Try to process the test file
print("\n" + "=" * 60)
print("TEST 6: Processing Test File")
print("=" * 60)

try:
    result = controller.upload_and_process(
        file_bytes=test_file.read_bytes(),
        filename=test_file.name,
        country='CA',
        metadata={'test': True},
        auto_process=True
    )

    print("Result:")
    print(f"  Uploaded: {result.get('uploaded')}")
    print(f"  Processed: {result.get('processed')}")
    print(f"  File Path: {result.get('file_path')}")

    if result.get('result'):
        res = result['result']
        print(f"  Success: {res.get('success')}")
        print(f"  Text Length: {res.get('text_length')} chars")
        print(f"  Page ID: {res.get('page_id')}")
        if res.get('error'):
            print(f"  Error: {res.get('error')}")

    if result.get('error'):
        print(f"  Error: {result.get('error')}")

except Exception as e:
    print(f"✗ Processing failed: {e}")
    import traceback
    traceback.print_exc()

# Summary
print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)

if missing:
    print(f"\n⚠️  Missing dependencies: {', '.join(missing)}")
    print("\nInstall with:")
    print("  pip install " + " ".join(missing))
else:
    print("\n✓ All dependencies installed")

print("\nExtractor Status:")
for ext, status in test_results.items():
    icon = "✓" if status == "OK" else "✗"
    print(f"  {icon} {ext}: {status}")

# Cleanup
if test_file.exists():
    test_file.unlink()
    print(f"\n✓ Cleaned up test file")

print("\n" + "=" * 60)
print("Test completed!")
print("=" * 60)
