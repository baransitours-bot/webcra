# Manual Upload Testing Guide

## Quick Start - Test the Upload Feature

### Step 1: Create Test Files

Run this to create sample files:
```bash
python create_test_files.py
```

This creates 4 test files in `data/test_files/`:
- `immigration_guide.txt` - Plain text
- `visa_data.csv` - CSV data
- `visa_requirements.md` - Markdown
- `immigration_info.html` - HTML

### Step 2: Test Upload (Method 1 - Simple Debug Page)

1. **Start Admin UI**:
   ```bash
   streamlit run app.py
   ```

2. **Go to Test Upload Page**:
   - Open http://localhost:8501
   - Click **🧪 Test Upload** in sidebar

3. **Upload a Test File**:
   - Click "Choose a file"
   - Select `data/test_files/immigration_guide.txt`
   - Click "🧪 Test Process"

4. **Verify Results**:
   - Should see "✓ Processing successful!"
   - Should show Page ID, Text Length, File Size
   - Click "Show extracted text preview" to see the content

### Step 3: Test Upload (Method 2 - Main Upload Page)

1. **Go to Manual Upload Page**:
   - Click **📄 Manual Upload** in sidebar

2. **Select Country**: Choose any country (e.g., "Canada")

3. **Upload File(s)**:
   - Click file uploader
   - Select one or more files from `data/test_files/`
   - Click "🚀 Upload and Process Files"

4. **Check Results**:
   - Should see progress bar
   - Results section shows:
     - Total Files
     - ✅ Successful count
     - ❌ Failed count
   - Expand each file to see details

### Step 4: Verify in Database

1. **Go to Database Page**:
   - Click **💾 Database** in sidebar
   - Click **"Crawled Pages"** tab

2. **Look for Uploads**:
   - Filter by country if needed
   - Look for URLs starting with `manual_upload://`
   - Should see your uploaded filenames

3. **Check Content**:
   - Each page should show:
     - Country
     - Title (filename)
     - URL: `manual_upload://filename`
     - Content Size in characters

---

## Common Issues & Solutions

### Issue 1: "Can't see the data"

**Symptom**: Uploaded files but don't see them

**Solution**:
1. Check the **"Crawled Pages"** tab (not "Visas" tab)
2. Uploaded documents appear as **crawled_pages** first
3. You need to run the **Classifier** to convert them to structured visas

**Workflow**:
```
Upload → Crawled Pages → Classifier → Structured Visas
```

### Issue 2: "PDF extraction failed: No /Root object"

**Symptom**: Error when uploading PDF

**Cause**: Corrupted or invalid PDF file

**Solution**:
1. Try a different PDF file
2. Open PDF in Adobe Reader first to verify it's valid
3. Try converting PDF to text first, then upload the .txt file
4. Use test files created by `create_test_files.py`

### Issue 3: "Missing dependencies"

**Symptom**: Import errors or extraction fails

**Solution**:
```bash
pip install -r requirements.txt
```

For OCR (optional):
```bash
# Windows: Install from https://github.com/UB-Mannheim/tesseract/wiki
# Ubuntu: sudo apt install tesseract-ocr poppler-utils
# macOS: brew install tesseract poppler
```

### Issue 4: "Processing failed"

**Symptom**: Upload succeeds but processing fails

**Solutions**:
1. Check file format is supported (see list below)
2. Try with a simple .txt file first
3. Check **🧪 Test Upload** page for detailed error
4. Run `python test_upload.py` for full diagnostics

---

## Supported File Formats

### ✅ Working WITHOUT OCR
- `.txt` - Plain text files
- `.csv` - CSV files
- `.md` - Markdown files
- `.html` - HTML files (text extracted)

### ✅ Working WITH Dependencies
- `.docx` - Word documents (needs python-docx)
- `.xlsx` - Excel files (needs openpyxl)
- `.pptx` - PowerPoint (needs python-pptx)

### ✅ Working WITH OCR
- `.pdf` - PDF files (needs pdfplumber)
- `.png`, `.jpg`, `.jpeg` - Images (needs pytesseract + Tesseract)

**Check Dependencies**: Use **🧪 Test Upload** page

---

## Complete Workflow

### 1. Upload Documents
```
📄 Manual Upload page
→ Select country
→ Choose files
→ Click "Upload and Process"
→ See results
```

### 2. View Raw Extracted Text
```
💾 Database page
→ "Crawled Pages" tab
→ Find manual_upload:// entries
→ See extracted text
```

### 3. Structure the Data (Optional)
```
📊 Classifier page
→ Process the uploaded pages
→ Extract visa information
→ Data saved to "Visas" table
```

### 4. Access via API
```
Data API exposes all data:
GET /data/visas
GET /data/general-content
```

---

## Verification Checklist

Use this to verify everything works:

- [ ] **Dependencies installed**: Run `python test_upload.py`
- [ ] **Test files created**: Run `python create_test_files.py`
- [ ] **Upload works**: Use 🧪 Test Upload page with .txt file
- [ ] **Data in database**: Check 💾 Database → Crawled Pages
- [ ] **Multiple files**: Upload 3-4 test files at once
- [ ] **Different formats**: Try .txt, .csv, .html
- [ ] **Classification**: Use 📊 Classifier on uploaded data

---

## Manual Verification via Database

If you want to check the database directly:

### MySQL Query:
```sql
-- Show all uploaded documents
SELECT id, url, title, country, crawled_at, LENGTH(content) as text_length
FROM crawled_pages
WHERE url LIKE 'manual_upload://%'
  AND is_latest = TRUE
ORDER BY id DESC;
```

### Python Script:
```python
from shared.database import Database

db = Database()
pages = db.get_latest_pages()

manual_uploads = [p for p in pages if p['url'].startswith('manual_upload://')]
print(f"Found {len(manual_uploads)} uploaded documents:")

for page in manual_uploads:
    print(f"  - {page['title']} ({len(page.get('content', ''))} chars)")
```

---

## Next Steps After Upload

### View Extracted Text:
1. Database page → Crawled Pages tab
2. Find your file
3. See content size

### Structure the Data:
1. Classifier page
2. Select uploaded pages
3. Run classification
4. Data extracted to Visas or General Content tables

### Access via API:
1. Create API key (🔑 API Keys page)
2. Query data:
   ```bash
   curl -H "X-API-Key: your_key" http://localhost:8001/data/visas
   ```

---

## Getting Help

**Still having issues?**

1. Run full diagnostic:
   ```bash
   python test_upload.py
   ```

2. Check logs for errors

3. Use 🧪 Test Upload page - shows detailed errors

4. Try with simple .txt file first

5. Verify dependencies are installed

---

**Last Updated**: 2026-01-22
