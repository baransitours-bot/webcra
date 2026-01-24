# OCR & Document Processing Setup Guide

Complete guide for setting up document upload and OCR capabilities.

## Overview

The Document Processor service enables:
- **File Upload**: PDF, Word, Excel, PowerPoint, Images, Text
- **Text Extraction**: Native text from documents
- **OCR**: Optical Character Recognition for scanned documents and images
- **Batch Processing**: Handle multiple files at once
- **Auto-Save**: Extracted text saved as crawled pages in database

---

## System Requirements

### Python Packages

Already included in `requirements.txt`:

```bash
pdfplumber>=0.10.0      # PDF text extraction
pdf2image>=1.16.0       # Convert PDF pages to images
pytesseract>=0.3.10     # Python wrapper for Tesseract OCR
python-docx>=1.0.0      # Word document processing
openpyxl>=3.1.0         # Excel spreadsheet processing
python-pptx>=0.6.21     # PowerPoint presentation processing
Pillow>=10.0.0          # Image processing
```

Install:
```bash
pip install -r requirements.txt
```

### System Dependencies

**Tesseract OCR** - Required for OCR functionality

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install tesseract-ocr
sudo apt install libtesseract-dev

# Additional language packs (optional)
sudo apt install tesseract-ocr-spa  # Spanish
sudo apt install tesseract-ocr-fra  # French
sudo apt install tesseract-ocr-deu  # German
sudo apt install tesseract-ocr-ara  # Arabic
```

#### macOS
```bash
brew install tesseract

# Additional languages
brew install tesseract-lang
```

#### Windows

1. Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
2. Run installer (e.g., `tesseract-ocr-w64-setup-5.3.3.exe`)
3. Add Tesseract to PATH:
   - Default install location: `C:\Program Files\Tesseract-OCR`
   - Add to system PATH environment variable

4. Verify installation:
```bash
tesseract --version
```

**Poppler** - Required for `pdf2image` (PDF to image conversion)

#### Ubuntu/Debian
```bash
sudo apt install poppler-utils
```

#### macOS
```bash
brew install poppler
```

#### Windows
1. Download from: https://github.com/oschwartz10612/poppler-windows/releases
2. Extract to `C:\Program Files\poppler`
3. Add `C:\Program Files\poppler\Library\bin` to PATH

---

## Verification

### Test Tesseract OCR

```bash
# Check version
tesseract --version

# Should output something like:
# tesseract 5.3.3
#  leptonica-1.82.0
#  ...
```

### Test Python Integration

Create `test_ocr.py`:

```python
import pytesseract
from PIL import Image

try:
    # Test basic functionality
    print("Tesseract version:", pytesseract.get_tesseract_version())

    # Test with a simple image (create one or use existing)
    # img = Image.open('test_image.png')
    # text = pytesseract.image_to_string(img)
    # print("Extracted text:", text)

    print("✓ OCR is working!")

except Exception as e:
    print(f"✗ OCR test failed: {e}")
```

Run:
```bash
python test_ocr.py
```

### Test Document Processor

```bash
# From project root
python -c "from services.document_processor import DocumentProcessorService; print('✓ Document Processor ready')"
```

---

## Supported File Formats

### Documents
| Format | Extension | Features |
|--------|-----------|----------|
| PDF | `.pdf` | Text extraction + OCR for scanned PDFs |
| Word | `.docx`, `.doc` | Text, tables, formatting |
| Text | `.txt` | Plain text with encoding detection |

### Spreadsheets
| Format | Extension | Features |
|--------|-----------|----------|
| Excel | `.xlsx`, `.xls` | All sheets, formulas as values |
| CSV | `.csv`, `.tsv` | Delimiter-separated values |

### Images (OCR)
| Format | Extension | OCR Support |
|--------|-----------|-------------|
| PNG | `.png` | ✓ |
| JPEG | `.jpg`, `.jpeg` | ✓ |
| TIFF | `.tiff` | ✓ |
| BMP | `.bmp` | ✓ |

### Presentations
| Format | Extension | Features |
|--------|-----------|----------|
| PowerPoint | `.pptx`, `.ppt` | Text from all slides |

---

## Usage

### Via Admin UI

1. **Start Application**:
   ```bash
   streamlit run app.py
   ```

2. **Navigate to Manual Upload**:
   - Open http://localhost:8501
   - Click on **📄 Manual Upload** page in sidebar

3. **Upload Files**:
   - Select country
   - Choose file(s)
   - Click "Upload and Process"

4. **View Results**:
   - Extracted text saved to database
   - Go to **📊 Classifier** to structure the data
   - Or **💾 Database** to view raw text

### Programmatic Usage

```python
from services.document_processor import DocumentProcessorController

# Initialize
controller = DocumentProcessorController()

# Upload and process a file
with open('immigration_guide.pdf', 'rb') as f:
    result = controller.upload_and_process(
        file_bytes=f.read(),
        filename='immigration_guide.pdf',
        country='CA',
        metadata={'source': 'government_website'},
        auto_process=True
    )

if result['processed']:
    print(f"✓ Processed: {result['result']['text_length']} chars")
    print(f"✓ Page ID: {result['result']['page_id']}")
else:
    print(f"✗ Error: {result.get('error')}")
```

### Batch Processing

```python
from services.document_processor import DocumentProcessorController

controller = DocumentProcessorController()

files = [
    {'path': 'doc1.pdf', 'country': 'CA', 'metadata': {}},
    {'path': 'doc2.docx', 'country': 'AU', 'metadata': {}},
    {'path': 'scan.jpg', 'country': 'UK', 'metadata': {}},
]

summary = controller.process_with_progress(
    files=files,
    on_file_complete=lambda filename, success, result:
        print(f"{'✓' if success else '✗'} {filename}")
)

print(f"\nProcessed: {summary['processed']}/{summary['total']}")
```

---

## Configuration

Edit `services/document_processor/config.yaml`:

```yaml
# Upload settings
upload_dir: "data/uploads"
max_file_size_mb: 50
cleanup_after_days: 30

# OCR settings
ocr:
  language: "eng"  # Change for other languages
  dpi: 300         # Higher = better quality, slower
  enabled: true

# Processing options
processing:
  auto_classify: false
  save_original: true
  extract_tables: true
```

### Multi-Language OCR

To support languages other than English:

1. **Install language packs**:
   ```bash
   # Ubuntu
   sudo apt install tesseract-ocr-spa  # Spanish
   sudo apt install tesseract-ocr-fra  # French

   # macOS
   brew install tesseract-lang
   ```

2. **Update config**:
   ```yaml
   ocr:
     language: "eng+spa"  # English + Spanish
     # or
     language: "fra"      # French only
   ```

3. **List available languages**:
   ```bash
   tesseract --list-langs
   ```

---

## Troubleshooting

### OCR Not Working

**Error**: `TesseractNotFoundError`

**Solution**:
```bash
# Verify Tesseract is installed
tesseract --version

# If not found, reinstall
# Ubuntu: sudo apt install tesseract-ocr
# macOS: brew install tesseract
# Windows: Download and install from GitHub

# Check PATH
echo $PATH  # Should include Tesseract location
```

**For Windows specifically**:
```python
# Add to your Python script before using pytesseract
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

### PDF to Image Conversion Fails

**Error**: `PDFInfoNotInstalledError` or `PDFPageCountError`

**Solution**:
```bash
# Install poppler
# Ubuntu: sudo apt install poppler-utils
# macOS: brew install poppler
# Windows: Download from GitHub and add to PATH
```

### Poor OCR Quality

**Issues**: Garbled text, missing words, incorrect characters

**Solutions**:

1. **Increase DPI** (config.yaml):
   ```yaml
   ocr:
     dpi: 400  # Higher quality, slower
   ```

2. **Preprocess Images**:
   ```python
   from PIL import Image, ImageEnhance

   # Increase contrast
   img = Image.open('scan.jpg')
   enhancer = ImageEnhance.Contrast(img)
   img = enhancer.enhance(2)

   # Convert to grayscale
   img = img.convert('L')

   # Save and process
   img.save('improved.jpg')
   ```

3. **Use better source**:
   - Higher resolution scans (300 DPI minimum)
   - Clear, high-contrast documents
   - Avoid handwritten text

### File Too Large

**Error**: File upload fails or times out

**Solutions**:

1. **Increase max file size** (config.yaml):
   ```yaml
   max_file_size_mb: 100
   ```

2. **Split large PDFs**:
   ```bash
   # Using pdftk
   pdftk large.pdf burst output page_%02d.pdf

   # Or PyPDF2
   python
   from PyPDF2 import PdfReader, PdfWriter
   reader = PdfReader('large.pdf')
   for i, page in enumerate(reader.pages):
       writer = PdfWriter()
       writer.add_page(page)
       with open(f'page_{i}.pdf', 'wb') as f:
           writer.write(f)
   ```

3. **Compress PDF before upload**:
   ```bash
   # Using Ghostscript
   gs -sDEVICE=pdfwrite -dCompatibilityLevel=1.4 \
      -dPDFSETTINGS=/ebook -dNOPAUSE -dQUIET -dBATCH \
      -sOutputFile=compressed.pdf input.pdf
   ```

### Memory Issues

**Error**: Out of memory during batch processing

**Solutions**:

1. **Process files one at a time** instead of batch
2. **Increase system RAM**
3. **Close other applications**
4. **Reduce OCR DPI** in config

---

## Performance Tips

### Optimize for Speed

```yaml
# config.yaml
ocr:
  dpi: 200  # Lower DPI = faster (but less accurate)

processing:
  extract_tables: false  # Skip if not needed
  extract_images: false  # Skip if not needed
```

### Optimize for Quality

```yaml
# config.yaml
ocr:
  dpi: 400  # Higher DPI = better quality (but slower)
  language: "eng"  # Single language is faster

processing:
  extract_tables: true
```

### Batch Processing Best Practices

1. **Group by type**: Process PDFs together, then images, etc.
2. **Monitor memory**: Watch RAM usage for large batches
3. **Use queue**: For hundreds of files, implement a processing queue
4. **Parallelize carefully**: OCR is CPU-intensive, don't over-parallelize

---

## Advanced Usage

### Custom Extractors

Create custom extractor for unsupported formats:

```python
# services/document_processor/extractors.py

class CustomExtractor(BaseExtractor):
    def extract(self, file_path: str) -> Dict:
        # Your custom extraction logic
        return {
            "text": extracted_text,
            "metadata": {...},
            "error": None
        }

# Register in ExtractorFactory
ExtractorFactory.EXTRACTORS['.custom'] = CustomExtractor
```

### Pre-processing Hook

```python
from services.document_processor import DocumentProcessorEngine

class CustomEngine(DocumentProcessorEngine):
    def process_file(self, file_path, country, metadata=None):
        # Pre-process file
        enhanced_path = self.enhance_image(file_path)

        # Call parent
        return super().process_file(enhanced_path, country, metadata)

    def enhance_image(self, file_path):
        # Custom image enhancement
        pass
```

---

## Security Considerations

1. **File Validation**: Only accept known formats
2. **Size Limits**: Enforce max file size (DoS prevention)
3. **Virus Scanning**: Consider integrating antivirus
4. **Storage Cleanup**: Regularly delete old uploads
5. **Access Control**: Only authenticated users can upload

---

## Integration with Classifier

After uploading documents:

1. **Text is saved** as a crawled_page with `url = manual_upload://filename`
2. **Go to Classifier page** to extract structured visa data
3. **Classifier treats it** like any other crawled page
4. **Structured data** is saved to `visas` or `general_content` tables

---

## Monitoring & Maintenance

### Check Upload Statistics

```python
from services.document_processor import DocumentProcessorService

service = DocumentProcessorService()
stats = service.get_stats()

print(f"Total files: {stats['total_files']}")
print(f"Total size: {stats['total_size_mb']:.2f} MB")
print(f"By country: {stats['by_country']}")
print(f"By format: {stats['by_format']}")
```

### Cleanup Old Files

```python
# Delete files older than 30 days
deleted = service.cleanup_old_files(days=30)
print(f"Deleted {deleted} old files")
```

### Automated Cleanup (Cron)

```bash
# Add to crontab (daily cleanup)
0 3 * * * cd /path/to/project && python -c "from services.document_processor import DocumentProcessorService; DocumentProcessorService().cleanup_old_files(30)"
```

---

## FAQ

**Q: Can I process password-protected PDFs?**
A: No, password-protected files cannot be processed. Remove password first.

**Q: Does OCR work on handwritten text?**
A: OCR is optimized for printed text. Handwriting recognition is limited and unreliable.

**Q: What's the maximum file size?**
A: Default is 50MB, configurable in `config.yaml`. System RAM is the practical limit.

**Q: Can I process files in languages other than English?**
A: Yes, install Tesseract language packs and update `config.yaml`.

**Q: How accurate is the OCR?**
A: Depends on source quality. Clean scans at 300+ DPI: 95%+ accuracy. Poor quality: 60-80%.

**Q: Can I process scanned images in bulk?**
A: Yes, use the batch upload feature. Limit batch size based on available RAM.

**Q: Where are uploaded files stored?**
A: `data/uploads/{country}/{timestamp}_{hash}_{filename}`

**Q: Are uploaded files kept forever?**
A: No, use cleanup feature to delete old files (default: 30 days).

---

## Support

- **Installation Issues**: Check system dependencies (Tesseract, Poppler)
- **OCR Quality**: Adjust DPI, enhance images, check language packs
- **Performance**: Reduce DPI, process smaller batches, check RAM
- **Errors**: Check logs, verify file formats, test with sample files

---

**Last Updated:** 2026-01-22
**Version:** 1.0
