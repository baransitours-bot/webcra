"""
Test Upload Page - Debug document processing
"""

import streamlit as st
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

st.set_page_config(
    page_title="Test Upload - Debug",
    page_icon="🧪",
    layout="wide",
)

st.title("🧪 Test Upload & Debug")
st.markdown("Simplified upload page to test and debug document processing")

# Check dependencies
st.markdown("### 📦 Dependencies Check")

deps_status = {}
required_deps = {
    'pdfplumber': 'PDF extraction',
    'pytesseract': 'OCR',
    'docx': 'Word docs',
    'openpyxl': 'Excel',
    'PIL': 'Images'
}

col1, col2 = st.columns(2)

with col1:
    for module, desc in required_deps.items():
        try:
            __import__(module)
            st.success(f"✓ {module} ({desc})")
            deps_status[module] = True
        except ImportError:
            st.error(f"✗ {module} ({desc}) - NOT INSTALLED")
            deps_status[module] = False

with col2:
    # Try importing document processor
    try:
        from services.document_processor import DocumentProcessorController
        from shared.database import Database
        st.success("✓ Document Processor")
        st.success("✓ Database")
        processor_ok = True
    except Exception as e:
        st.error(f"✗ Document Processor: {e}")
        processor_ok = False

if not all(deps_status.values()):
    st.warning("""
    **Missing dependencies!** Install with:
    ```bash
    pip install pdfplumber pdf2image pytesseract python-docx openpyxl python-pptx Pillow
    ```
    """)

if not processor_ok:
    st.stop()

# Initialize
controller = DocumentProcessorController()
db = Database()

st.markdown("---")

# Simple file upload
st.markdown("### 📤 Upload Test File")

uploaded_file = st.file_uploader(
    "Choose a file",
    type=['txt', 'pdf', 'docx', 'xlsx', 'png', 'jpg'],
    help="Upload a single file to test"
)

if uploaded_file:
    st.info(f"📁 Selected: {uploaded_file.name} ({uploaded_file.size / 1024:.1f} KB)")

    if st.button("🧪 Test Process", type="primary"):
        with st.spinner("Processing..."):
            try:
                # Show what we're doing
                st.write("**Step 1:** Reading file bytes...")
                file_bytes = uploaded_file.read()
                st.success(f"✓ Read {len(file_bytes):,} bytes")

                st.write("**Step 2:** Uploading and processing...")
                result = controller.upload_and_process(
                    file_bytes=file_bytes,
                    filename=uploaded_file.name,
                    country='TEST',
                    metadata={'test': True, 'source': 'debug_page'},
                    auto_process=True
                )

                st.write("**Step 3:** Checking result...")

                # Display full result
                st.json(result)

                st.markdown("---")

                # Parse result
                if result.get('uploaded'):
                    st.success(f"✓ File uploaded to: {result.get('file_path')}")

                    if result.get('processed'):
                        process_result = result.get('result', {})

                        if process_result.get('success'):
                            st.success("✓ Processing successful!")

                            st.markdown("#### Extracted Data")
                            col1, col2, col3 = st.columns(3)

                            with col1:
                                st.metric("Page ID", process_result.get('page_id', 'N/A'))
                            with col2:
                                st.metric("Text Length", f"{process_result.get('text_length', 0):,}")
                            with col3:
                                file_info = process_result.get('file_info', {})
                                st.metric("File Size", f"{file_info.get('size_mb', 0):.2f} MB")

                            # Show extracted text preview
                            if st.checkbox("Show extracted text preview"):
                                # Query the database to get the text
                                try:
                                    page_id = process_result.get('page_id')
                                    if page_id:
                                        with db.get_connection() as conn:
                                            from sqlalchemy import text
                                            result_query = conn.execute(
                                                text("SELECT content FROM crawled_pages WHERE id = :id"),
                                                {'id': page_id}
                                            )
                                            row = result_query.fetchone()
                                            if row:
                                                content = row[0]
                                                st.text_area(
                                                    "Extracted Text",
                                                    content[:1000] + ("..." if len(content) > 1000 else ""),
                                                    height=300
                                                )
                                except Exception as e:
                                    st.error(f"Error fetching text: {e}")

                            st.info("""
                            ✓ Text has been saved to the database!

                            **Next steps:**
                            1. Go to **💾 Database** page → "Crawled Pages" tab
                            2. Look for URL: `manual_upload://` + your filename
                            3. Go to **📊 Classifier** to extract structured visa data
                            """)

                        else:
                            st.error(f"✗ Processing failed: {process_result.get('error')}")
                    else:
                        st.warning("File uploaded but not processed")
                else:
                    st.error(f"✗ Upload failed: {result.get('error')}")

            except Exception as e:
                st.error(f"✗ Exception occurred: {str(e)}")

                with st.expander("🔍 Full Error Details"):
                    import traceback
                    st.code(traceback.format_exc())

st.markdown("---")

# Database check
st.markdown("### 💾 Recent Uploads in Database")

try:
    with db.get_connection() as conn:
        from sqlalchemy import text
        result = conn.execute(text("""
            SELECT id, url, title, country, crawled_at, LENGTH(content) as content_len
            FROM crawled_pages
            WHERE url LIKE 'manual_upload://%'
            ORDER BY id DESC
            LIMIT 10
        """))

        uploads = [dict(row._mapping) for row in result.fetchall()]

    if uploads:
        st.write(f"**Found {len(uploads)} uploaded documents:**")

        for upload in uploads:
            with st.expander(f"📄 {upload['title']} (ID: {upload['id']})"):
                st.write(f"**URL:** {upload['url']}")
                st.write(f"**Country:** {upload['country']}")
                st.write(f"**Uploaded:** {upload['crawled_at']}")
                st.write(f"**Text Length:** {upload.get('content_len', 0):,} characters")

                if st.button(f"🗑️ Delete", key=f"del_{upload['id']}"):
                    with db.get_connection() as conn:
                        conn.execute(
                            text("DELETE FROM crawled_pages WHERE id = :id"),
                            {'id': upload['id']}
                        )
                    st.success("Deleted!")
                    st.rerun()
    else:
        st.info("No uploaded documents found in database yet")

except Exception as e:
    st.error(f"Error querying database: {e}")

st.markdown("---")

st.markdown("""
### 📖 Troubleshooting Guide

**If upload fails:**
1. Check dependencies above are all green ✓
2. Install missing packages: `pip install -r requirements.txt`
3. For OCR: Install Tesseract (see docs/OCR_SETUP.md)

**If processing fails:**
1. Check file format is supported
2. Try with a simple .txt file first
3. Check error details in expander above

**Where to find uploaded data:**
1. **💾 Database** page → "Crawled Pages" tab
2. Look for `manual_upload://` in URL column
3. **📊 Classifier** page to structure the data
""")
