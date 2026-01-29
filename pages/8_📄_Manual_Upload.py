"""
Manual Upload Page - Upload and process documents
Extract text from PDFs, Word, Excel, Images, etc. with OCR support
"""

import streamlit as st
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from services.document_processor import DocumentProcessorController
from shared.database import Database
from shared.production_utils import handle_errors, format_number

st.set_page_config(
    page_title="Manual Upload - Data Pool",
    page_icon="📄",
    layout="wide",
)

st.title("📄 Manual Document Upload")
st.markdown("Upload and extract text from documents - **PDF, Word, Excel, PowerPoint, Images** with OCR support")

# Initialize
controller = DocumentProcessorController()
db = Database()

# ============ TABS ============
tab1, tab2, tab3 = st.tabs(["📤 Upload Files", "📊 Upload Statistics", "ℹ️ Supported Formats"])


# ============ TAB 1: UPLOAD FILES ============
with tab1:
    st.markdown("### Upload Documents")
    st.markdown("Upload immigration documents to extract text and add to the data pool")

    col1, col2 = st.columns([2, 1])

    with col1:
        # Country selection
        countries = db.get_countries(active_only=True)
        country_options = {c['name']: c['code'] for c in countries}

        selected_country_name = st.selectbox(
            "Country *",
            options=list(country_options.keys()),
            help="Select the country this document relates to"
        )
        selected_country = country_options[selected_country_name]

    with col2:
        # Processing option
        auto_classify = st.checkbox(
            "Auto-classify after upload",
            value=False,
            help="Automatically run AI classifier on extracted text"
        )

    st.markdown("---")

    # File uploader
    uploaded_files = st.file_uploader(
        "Choose files to upload",
        accept_multiple_files=True,
        type=['pdf', 'docx', 'doc', 'xlsx', 'xls', 'pptx', 'ppt',
              'png', 'jpg', 'jpeg', 'tiff', 'bmp', 'txt', 'csv'],
        help="Upload one or multiple files. Supported: PDF, Word, Excel, PowerPoint, Images, Text"
    )

    if uploaded_files:
        st.info(f"📁 {len(uploaded_files)} file(s) selected")

        # Show file details
        with st.expander("📋 File Details", expanded=True):
            for i, file in enumerate(uploaded_files, 1):
                file_size_mb = file.size / (1024 * 1024)
                st.text(f"{i}. {file.name} ({file_size_mb:.2f} MB)")

        # Process button
        if st.button("🚀 Upload and Process Files", type="primary", width="stretch"):
            # Progress indicators
            progress_bar = st.progress(0)
            status_text = st.empty()
            results_container = st.container()

            with st.spinner("Processing files..."):
                results = []
                total = len(uploaded_files)

                for i, uploaded_file in enumerate(uploaded_files):
                    status_text.text(f"Processing {i+1}/{total}: {uploaded_file.name}")

                    try:
                        # Reset file pointer to beginning and read bytes
                        uploaded_file.seek(0)  # Reset to beginning
                        file_bytes = uploaded_file.read()
                        
                        # Validate file bytes
                        if not file_bytes:
                            results.append({
                                "filename": uploaded_file.name,
                                "uploaded": False,
                                "error": "File is empty or could not be read"
                            })
                            continue

                        # Save and process file
                        result = controller.upload_and_process(
                            file_bytes=file_bytes,
                            filename=uploaded_file.name,
                            country=selected_country,
                            metadata={
                                "uploaded_via": "manual_upload_ui",
                                "original_name": uploaded_file.name,
                                "file_size": uploaded_file.size
                            },
                            auto_process=True
                        )

                        results.append({
                            "filename": uploaded_file.name,
                            **result
                        })

                    except Exception as e:
                        results.append({
                            "filename": uploaded_file.name,
                            "uploaded": False,
                            "error": str(e)
                        })

                    # Update progress
                    progress_bar.progress((i + 1) / total)

            # Clear progress indicators
            progress_bar.empty()
            status_text.empty()

            # Show results
            with results_container:
                st.markdown("---")
                st.subheader("📊 Processing Results")

                successful = sum(1 for r in results if r.get('uploaded', False) and r.get('processed', False))
                failed = sum(1 for r in results if not r.get('uploaded', False) or (r.get('result') and not r['result'].get('success', False)))

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Files", len(results))
                with col2:
                    st.metric("✅ Successful", successful)
                with col3:
                    st.metric("❌ Failed", failed)

                st.markdown("---")

                # Detailed results
                for result in results:
                    if result.get('uploaded') and result.get('processed'):
                        process_result = result.get('result', {})

                        if process_result.get('success'):
                            with st.expander(f"✅ {result['filename']}", expanded=False):
                                st.success("File uploaded and processed successfully!")

                                col1, col2 = st.columns(2)
                                with col1:
                                    st.markdown(f"**Page ID:** {process_result.get('page_id')}")
                                    st.markdown(f"**Text Length:** {format_number(process_result.get('text_length', 0))} characters")
                                with col2:
                                    file_info = process_result.get('file_info', {})
                                    st.markdown(f"**File Size:** {file_info.get('size_mb', 0):.2f} MB")
                                    st.markdown(f"**Format:** {file_info.get('extension', 'N/A')}")

                                # Show extraction metadata if available
                                metadata = process_result.get('metadata', {})
                                extraction_metadata = metadata.get('extraction_metadata', {})
                                if extraction_metadata:
                                    st.markdown("**Extraction Details:**")
                                    if extraction_metadata.get('used_ocr'):
                                        st.markdown("🔍 **OCR Used** - Text extracted from scanned document")
                                    if extraction_metadata.get('pages'):
                                        st.markdown(f"📄 **Pages:** {extraction_metadata.get('pages')}")
                                    if extraction_metadata.get('has_text') is False and extraction_metadata.get('used_ocr'):
                                        st.markdown("📄 **Method:** Scanned document processed with OCR")
                                    elif extraction_metadata.get('has_text'):
                                        st.markdown("📄 **Method:** Native text extraction")

                                # Show extracted text preview
                                extracted_text = process_result.get('extracted_text', '')
                                if extracted_text:
                                    st.markdown("---")
                                    st.markdown("**📝 Extracted Text Preview:**")
                                    
                                    # Show first 500 characters with option to see more
                                    preview_length = 500
                                    if len(extracted_text) > preview_length:
                                        preview_text = extracted_text[:preview_length] + "..."
                                        
                                        with st.expander("👁️ View Text Preview", expanded=True):
                                            st.text_area(
                                                "First 500 characters:",
                                                value=preview_text,
                                                height=150,
                                                disabled=True,
                                                key=f"preview_{result['filename']}"
                                            )
                                        
                                        with st.expander("📖 View Full Text", expanded=False):
                                            st.text_area(
                                                "Complete extracted text:",
                                                value=extracted_text,
                                                height=300,
                                                disabled=True,
                                                key=f"full_{result['filename']}"
                                            )
                                    else:
                                        st.text_area(
                                            "Extracted text:",
                                            value=extracted_text,
                                            height=200,
                                            disabled=True,
                                            key=f"text_{result['filename']}"
                                        )
                                        
                                    # Copy to clipboard button
                                    st.code(extracted_text, language=None)
                                else:
                                    st.warning("⚠️ No text was extracted from this file")

                                st.info("✓ Text extracted and saved to database. Go to **Classifier** page to structure this data.")
                        else:
                            with st.expander(f"❌ {result['filename']}", expanded=False):
                                st.error(f"Processing failed: {process_result.get('error', 'Unknown error')}")
                    else:
                        with st.expander(f"❌ {result['filename']}", expanded=False):
                            st.error(f"Upload failed: {result.get('error', 'Unknown error')}")

                # Next steps
                if successful > 0:
                    st.markdown("---")
                    st.success(f"✅ Successfully processed {successful} file(s)!")
                    st.info("""
                    **Next Steps:**
                    1. Go to **📊 Classifier** page to extract structured visa data
                    2. Or go to **💾 Database** page to view the raw extracted text
                    """)

                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("📊 Go to Classifier", width="stretch"):
                            st.switch_page("pages/2_📊_Classifier.py")
                    with col2:
                        if st.button("💾 Go to Database", width="stretch"):
                            st.switch_page("pages/3_💾_Database.py")

    else:
        st.info("👆 Select files using the file uploader above")

        # Quick stats
        st.markdown("---")
        st.markdown("### 📈 Quick Stats")

        try:
            stats = db.get_stats()
            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Pages in Database", format_number(stats.get('pages_crawled', 0)))
            with col2:
                st.metric("Structured Visas", format_number(stats.get('visas_total', 0)))
            with col3:
                manual_uploads = 0
                try:
                    with db.get_connection() as conn:
                        from sqlalchemy import text
                        result = conn.execute(text("""
                            SELECT COUNT(*) FROM crawled_pages
                            WHERE url LIKE 'manual_upload://%' AND is_latest = TRUE
                        """))
                        manual_uploads = result.scalar() or 0
                except:
                    pass

                st.metric("Manual Uploads", format_number(manual_uploads))
        except:
            st.warning("Could not load statistics")


# ============ TAB 2: UPLOAD STATISTICS ============
with tab2:
    st.markdown("### Upload Statistics")

    try:
        upload_stats = controller.service.get_stats()

        # Overview
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Files", format_number(upload_stats.get('total_files', 0)))
        with col2:
            st.metric("Total Size", f"{upload_stats.get('total_size_mb', 0):.2f} MB")
        with col3:
            countries_count = len(upload_stats.get('by_country', {}))
            st.metric("Countries", countries_count)

        st.markdown("---")

        # By Country
        if upload_stats.get('by_country'):
            st.markdown("#### 📍 Uploads by Country")
            country_data = []
            for country, stats in upload_stats['by_country'].items():
                country_data.append({
                    "Country": country.upper(),
                    "Files": stats['count'],
                    "Size (MB)": f"{stats['size_mb']:.2f}"
                })

            st.dataframe(country_data, width="stretch", hide_index=True)

        # By Format
        if upload_stats.get('by_format'):
            st.markdown("#### 📄 Uploads by Format")
            format_data = []
            for fmt, stats in upload_stats['by_format'].items():
                format_data.append({
                    "Format": fmt,
                    "Files": stats['count'],
                    "Size (MB)": f"{stats['size_mb']:.2f}"
                })

            st.dataframe(format_data, width="stretch", hide_index=True)

        # Cleanup option
        st.markdown("---")
        st.markdown("#### 🧹 Cleanup")

        col1, col2 = st.columns([2, 1])
        with col1:
            cleanup_days = st.number_input(
                "Delete files older than (days)",
                min_value=7,
                max_value=365,
                value=30,
                help="Remove uploaded files older than this many days"
            )
        with col2:
            st.markdown("")  # Spacing
            st.markdown("")
            if st.button("🗑️ Cleanup Old Files", type="secondary"):
                with st.spinner("Cleaning up..."):
                    deleted = controller.service.cleanup_old_files(cleanup_days)
                st.success(f"✅ Deleted {deleted} old file(s)")
                st.rerun()

    except Exception as e:
        st.error(f"Error loading statistics: {str(e)}")


# ============ TAB 3: SUPPORTED FORMATS ============
with tab3:
    st.markdown("### Supported File Formats")

    supported = controller.service.get_supported_formats()

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 📄 Documents")
        st.markdown("""
        - **PDF** (.pdf) - Text extraction + OCR for scanned PDFs
        - **Word** (.docx, .doc) - Text and tables
        - **Text** (.txt) - Plain text files
        - **CSV** (.csv, .tsv) - Comma/tab separated values
        """)

        st.markdown("#### 📊 Spreadsheets")
        st.markdown("""
        - **Excel** (.xlsx, .xls) - All sheets and cells
        - Data extracted as formatted text
        """)

    with col2:
        st.markdown("#### 🖼️ Images (OCR)")
        st.markdown("""
        - **PNG** (.png)
        - **JPEG** (.jpg, .jpeg)
        - **TIFF** (.tiff)
        - **BMP** (.bmp)

        *Requires Tesseract OCR installed*
        """)

        st.markdown("#### 📽️ Presentations")
        st.markdown("""
        - **PowerPoint** (.pptx, .ppt)
        - Extracts text from all slides
        """)

    st.markdown("---")

    st.markdown("### 🔧 Features")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        **Text Extraction:**
        - Native text from documents
        - OCR for scanned documents
        - Table data preservation
        - Multi-page support
        """)

    with col2:
        st.markdown("""
        **Processing:**
        - Batch upload support
        - Auto-save to database
        - Version tracking
        - Format validation
        """)

    st.markdown("---")

    st.markdown("### 📚 Installation Requirements")

    st.code("""
# Python packages (in requirements.txt)
pip install pdfplumber pdf2image pytesseract
pip install python-docx openpyxl python-pptx
pip install Pillow

# System requirements
# For OCR support, install Tesseract:

# Ubuntu/Debian
sudo apt install tesseract-ocr

# macOS
brew install tesseract

# Windows
# Download from: https://github.com/UB-Mannheim/tesseract/wiki
    """, language='bash')

    st.markdown("---")

    st.markdown("### ⚠️ Limitations")

    st.warning("""
    - **OCR Accuracy**: Depends on image quality and document clarity
    - **File Size**: Maximum 50MB per file (configurable)
    - **Complex Layouts**: Tables and multi-column layouts may not preserve exact formatting
    - **Protected Files**: Password-protected documents cannot be processed
    - **Languages**: OCR currently supports English (configurable for other languages)
    """)


# ============ SIDEBAR ============
with st.sidebar:
    st.markdown("### 📄 Upload Guide")

    st.markdown("""
    **Workflow:**
    1. Select country
    2. Upload file(s)
    3. Process automatically
    4. Text saved to database
    5. Classify to structure data

    **Tips:**
    - Use clear, high-quality scans
    - PDF works best for documents
    - Batch upload multiple files
    - Check extraction quality
    """)

    st.markdown("---")

    st.markdown("### 🔗 Quick Links")

    if st.button("📊 Classifier", width="stretch"):
        st.switch_page("pages/2_📊_Classifier.py")

    if st.button("💾 Database", width="stretch"):
        st.switch_page("pages/3_💾_Database.py")

    if st.button("🕷️ Crawler", width="stretch"):
        st.switch_page("pages/1_🕷️_Crawler.py")
