"""
Data Reviewer - Central hub for reviewing classified data and managing buckets
Now uses the flexible classification system as the primary data view

Tabs:
1. Classified Data - Browse all flexible classification results with filters
2. Buckets - Manage classification batches with metrics and status
3. Crawled Pages - Review raw crawled content
4. Legacy Data - Deprecated view for old visa/general_content tables
"""

import streamlit as st
import sys
from pathlib import Path
import json
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from shared.database import Database
from shared.models import CrawledPage, Visa, GeneralContent, ClassifiedData, ClassificationBucket, ClassificationType

st.set_page_config(
    page_title="Data Reviewer",
    page_icon="🔍",
    layout="wide",
)

st.title("🔍 Data Reviewer")
st.markdown("Central hub for reviewing classified data and managing classification buckets")

# Initialize database
db = Database()

# Initialize session state for pagination
if 'cd_page' not in st.session_state:
    st.session_state.cd_page = 0
if 'bucket_page' not in st.session_state:
    st.session_state.bucket_page = 0
if 'cp_page' not in st.session_state:
    st.session_state.cp_page = 0
if 'legacy_visa_page' not in st.session_state:
    st.session_state.legacy_visa_page = 0
if 'legacy_gc_page' not in st.session_state:
    st.session_state.legacy_gc_page = 0


# Helper function for pagination
def paginate_items(items, page_num, items_per_page=10):
    """Return items for specific page"""
    start_idx = page_num * items_per_page
    end_idx = start_idx + items_per_page
    return items[start_idx:end_idx], len(items)


# Helper function for search
def search_items(items, search_query, fields):
    """Filter items by search query in specified fields"""
    if not search_query:
        return items

    search_lower = search_query.lower()
    filtered = []

    for item in items:
        for field in fields:
            if isinstance(item, dict):
                value = item.get(field, '')
            else:
                value = getattr(item, field, '')
            if value and isinstance(value, str) and search_lower in value.lower():
                filtered.append(item)
                break

    return filtered


def format_datetime(dt):
    """Format datetime for display"""
    if hasattr(dt, 'strftime'):
        return dt.strftime('%Y-%m-%d %H:%M')
    elif isinstance(dt, str):
        return dt[:16].replace('T', ' ')
    return 'N/A'


def render_json_nicely(data, max_depth=2):
    """Render JSON data in a readable format"""
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except:
            return data
    
    if isinstance(data, dict):
        return data
    elif isinstance(data, list):
        return data
    return data


# Create main tabs
main_tabs = st.tabs([
    "📊 Classified Data",
    "📦 Buckets",
    "📄 Crawled Pages",
    "🗄️ Legacy Data (Deprecated)"
])

# ============ TAB 1: CLASSIFIED DATA ============
with main_tabs[0]:
    st.markdown("### 📊 Classified Data - Flexible Classification System")
    st.info("✨ This is the **primary data view** using the new flexible classification system")
    
    # Get classification types for filtering
    try:
        all_types = db.get_classification_types()
        type_map = {t.type_id: t for t in all_types}
    except Exception as e:
        st.error(f"Could not load classification types: {e}")
        all_types = []
        type_map = {}
    
    # Get buckets for filtering
    try:
        all_buckets = db.get_classification_buckets()
        bucket_map = {b['bucket_id']: b for b in all_buckets} if all_buckets else {}
    except Exception as e:
        all_buckets = []
        bucket_map = {}
    
    # Filters row
    col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
    
    with col1:
        cd_search = st.text_input(
            "🔍 Search",
            placeholder="Search in extracted data...",
            key="cd_search"
        )
    
    with col2:
        type_options = {"all": "All Types"}
        for t in all_types:
            icon = t.icon or "📋"
            type_options[t.type_id] = f"{icon} {t.type_name}"
        selected_type = st.selectbox(
            "Classification Type",
            options=list(type_options.keys()),
            format_func=lambda x: type_options[x],
            key="cd_type_filter"
        )
    
    with col3:
        bucket_options = {"all": "All Buckets"}
        for b in all_buckets:
            bucket_options[b['bucket_id']] = f"📦 {b['bucket_name']}"
        selected_bucket = st.selectbox(
            "Bucket",
            options=list(bucket_options.keys()),
            format_func=lambda x: bucket_options[x],
            key="cd_bucket_filter"
        )
    
    with col4:
        cd_sort = st.selectbox(
            "Sort",
            ["Recent", "Oldest", "By Type"],
            key="cd_sort"
        )
    
    # Fetch classified data
    try:
        classified_data = db.get_classified_data()
    except Exception as e:
        st.error(f"Could not load classified data: {e}")
        classified_data = []
    
    if not classified_data:
        st.warning("⚠️ No classified data yet. Run classification on crawled pages to see results here.")
        st.markdown("""
        **How to get started:**
        1. Go to **🕷️ Crawler** to crawl immigration websites
        2. Go to **📊 Classifier** to run flexible classification
        3. Results will appear here grouped by type and bucket
        """)
    else:
        # Apply filters
        filtered_data = classified_data
        
        if selected_type != "all":
            filtered_data = [d for d in filtered_data if d.get('type_id') == selected_type]
        
        if selected_bucket != "all":
            filtered_data = [d for d in filtered_data if d.get('bucket_id') == selected_bucket]
        
        if cd_search:
            search_lower = cd_search.lower()
            filtered_data = [
                d for d in filtered_data 
                if search_lower in json.dumps(d.get('extracted_data', {})).lower()
                or search_lower in (d.get('source_url') or '').lower()
            ]
        
        # Apply sorting
        if cd_sort == "Recent":
            filtered_data = sorted(filtered_data, key=lambda x: x.get('created_at', ''), reverse=True)
        elif cd_sort == "Oldest":
            filtered_data = sorted(filtered_data, key=lambda x: x.get('created_at', ''))
        else:  # By Type
            filtered_data = sorted(filtered_data, key=lambda x: x.get('type_id', ''))
        
        # Pagination
        items_per_page = st.select_slider(
            "Items per page",
            options=[5, 10, 20, 50],
            value=10,
            key="cd_items_per_page"
        )
        
        current_items, total_items = paginate_items(filtered_data, st.session_state.cd_page, items_per_page)
        total_pages = max(1, (total_items + items_per_page - 1) // items_per_page)
        
        # Stats and pagination
        col1, col2, col3 = st.columns([2, 3, 2])
        
        with col1:
            st.write(f"**Showing:** {len(current_items)} of {total_items} items")
        
        with col2:
            if total_pages > 1:
                col_prev, col_page, col_next = st.columns([1, 2, 1])
                
                with col_prev:
                    if st.button("← Prev", disabled=st.session_state.cd_page == 0, key="cd_prev"):
                        st.session_state.cd_page -= 1
                        st.rerun()
                
                with col_page:
                    st.write(f"Page {st.session_state.cd_page + 1} of {total_pages}")
                
                with col_next:
                    if st.button("Next →", disabled=st.session_state.cd_page >= total_pages - 1, key="cd_next"):
                        st.session_state.cd_page += 1
                        st.rerun()
        
        with col3:
            if st.button("🔄 Reset Filters", key="cd_reset"):
                st.session_state.cd_page = 0
                st.rerun()
        
        st.markdown("---")
        
        # Display items
        for idx, item in enumerate(current_items):
            type_id = item.get('type_id', 'unknown')
            type_info = type_map.get(type_id)
            type_name = type_info.type_name if type_info else type_id
            type_icon = type_info.icon if type_info else "📋"
            
            bucket_id = item.get('bucket_id')
            bucket_info = bucket_map.get(bucket_id, {})
            bucket_name = bucket_info.get('bucket_name', 'Unknown Bucket')
            
            extracted_data = item.get('extracted_data', {})
            if isinstance(extracted_data, str):
                try:
                    extracted_data = json.loads(extracted_data)
                except:
                    extracted_data = {}
            
            # Get a summary for display
            summary_text = ""
            if isinstance(extracted_data, dict):
                # Try to find a good summary field
                for key in ['name', 'title', 'visa_type', 'summary', 'description']:
                    if key in extracted_data:
                        summary_text = str(extracted_data[key])[:60]
                        break
                if not summary_text and extracted_data:
                    first_key = list(extracted_data.keys())[0]
                    first_val = extracted_data[first_key]
                    if isinstance(first_val, str):
                        summary_text = f"{first_key}: {first_val[:40]}"
            
            confidence = item.get('confidence_score', 0)
            confidence_icon = "🟢" if confidence >= 0.8 else "🟡" if confidence >= 0.5 else "🔴"
            
            # Use unique keys with index
            data_id = item.get('data_id', f'unknown_{idx}')
            unique_key = f"cd_{st.session_state.cd_page}_{idx}"
            
            with st.expander(
                f"{type_icon} **{type_name}** | {summary_text or 'View Details'} | {confidence_icon} {confidence:.0%} | 📦 {bucket_name[:15]}...",
                expanded=False
            ):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**Classification Type:** {type_name}")
                    st.write(f"**Created:** {format_datetime(item.get('created_at'))}")
                    st.write(f"**Confidence:** {confidence:.0%}")
                    
                with col2:
                    st.write(f"**Bucket:** {bucket_name}")
                    if bucket_id:
                        st.caption(f"ID: `{bucket_id[:20]}`")
                    
                    # CRAWL LINEAGE: Show source page and session
                    source_page_id = item.get('source_page_id')
                    if source_page_id:
                        try:
                            source_page = db.get_page_by_id(source_page_id)
                            if source_page:
                                st.markdown(f"**🔗 Source Page:** [{source_page['title'][:40]}]({source_page['url']})")
                                session_id = source_page.get('session_id')
                                if session_id:
                                    st.markdown(f"**📦 Crawl Session:** `{session_id[:8]}`")
                                    # Link to sessions view if possible or just show short ID
                        except Exception as e:
                            st.caption(f"Lineage unavailable: {str(e)}")
                    elif item.get('source_url'):
                        st.write(f"**Source URL:** {item.get('source_url')}")
                        
                with col3:
                    st.write(f"**Validation Status:** {item.get('validation_status', 'pending').title()}")
                    if item.get('validation_errors'):
                        st.error(f"Validation Errors: {item.get('validation_errors')}")
                    
                st.markdown("---")
                
                # Show extracted data
                st.markdown("**Extracted Data:**")
                st.json(extracted_data)
                with col1:
                    st.markdown("**📍 Classification Info**")
                    st.caption(f"Type: {type_name}")
                    st.caption(f"Bucket: {bucket_name}")
                    st.caption(f"ID: {data_id}")
                
                with col2:
                    st.markdown("**📊 Quality**")
                    st.caption(f"Confidence: {confidence:.0%}")
                    st.caption(f"Source Page: {item.get('source_page_id', 'N/A')}")
                    st.caption(f"Created: {format_datetime(item.get('created_at'))}")
                
                with col3:
                    st.markdown("**🔗 Source**")
                    source_url = item.get('source_url', '')
                    if source_url:
                        url_display = source_url[:40] + '...' if len(source_url) > 40 else source_url
                        st.code(url_display, language=None)
                    else:
                        st.caption("No source URL")
                
                # Extracted data viewer
                st.markdown("**📋 Extracted Data:**")
                st.json(extracted_data)
                
                # Actions
                col_a, col_b = st.columns(2)
                with col_a:
                    st.download_button(
                        "📥 Export JSON",
                        data=json.dumps(extracted_data, indent=2, default=str),
                        file_name=f"classified_{data_id}.json",
                        mime="application/json",
                        key=f"cd_export_{unique_key}"
                    )


# ============ TAB 2: BUCKETS ============
with main_tabs[1]:
    st.markdown("### 📦 Classification Buckets")
    st.info("Buckets group classification results from each processing batch. Manage and review your classification runs here.")
    
    # Refresh button
    col1, col2 = st.columns([6, 1])
    with col2:
        if st.button("🔄 Refresh", key="bucket_refresh"):
            st.rerun()
    
    # Get buckets
    try:
        buckets = db.get_classification_buckets()
    except Exception as e:
        st.error(f"Could not load buckets: {e}")
        buckets = []
    
    if not buckets:
        st.warning("⚠️ No classification buckets yet. Run classification to create buckets.")
        st.markdown("""
        **Buckets are created automatically when you:**
        1. Run flexible classification on crawled pages
        2. Each classification run creates a new bucket
        3. Buckets track progress, errors, and results
        """)
    else:
        # Stats overview
        st.markdown("#### 📊 Overview")
        col1, col2, col3, col4 = st.columns(4)
        
        total_buckets = len(buckets)
        completed_buckets = len([b for b in buckets if b.get('status') == 'completed'])
        total_items = sum(b.get('items_extracted', 0) for b in buckets)
        total_errors = sum(b.get('errors', 0) for b in buckets)
        
        with col1:
            st.metric("Total Buckets", total_buckets)
        with col2:
            st.metric("Completed", completed_buckets)
        with col3:
            st.metric("Items Extracted", total_items)
        with col4:
            st.metric("Total Errors", total_errors)
        
        st.markdown("---")
        st.markdown("#### 📋 Bucket List")
        
        # Status filter
        status_options = ["All", "running", "completed", "failed", "paused"]
        selected_status = st.selectbox(
            "Filter by Status",
            options=status_options,
            key="bucket_status_filter"
        )
        
        filtered_buckets = buckets
        if selected_status != "All":
            filtered_buckets = [b for b in buckets if b.get('status') == selected_status]
        
        # Sort by most recent
        filtered_buckets = sorted(
            filtered_buckets, 
            key=lambda x: x.get('created_at', ''), 
            reverse=True
        )
        
        # Pagination
        items_per_page = 10
        current_buckets, total_items = paginate_items(filtered_buckets, st.session_state.bucket_page, items_per_page)
        total_pages = max(1, (total_items + items_per_page - 1) // items_per_page)
        
        if total_pages > 1:
            col1, col2, col3 = st.columns([1, 3, 1])
            with col1:
                if st.button("← Prev", disabled=st.session_state.bucket_page == 0, key="bucket_prev"):
                    st.session_state.bucket_page -= 1
                    st.rerun()
            with col2:
                st.write(f"Page {st.session_state.bucket_page + 1} of {total_pages}")
            with col3:
                if st.button("Next →", disabled=st.session_state.bucket_page >= total_pages - 1, key="bucket_next"):
                    st.session_state.bucket_page += 1
                    st.rerun()
        
        # Display buckets
        for bucket_idx, bucket in enumerate(current_buckets):
            status = bucket.get('status', 'unknown')
            status_colors = {
                'running': '🟡',
                'completed': '🟢',
                'failed': '🔴',
                'paused': '⚪'
            }
            status_icon = status_colors.get(status, '⚪')
            
            bucket_name = bucket.get('bucket_name', 'Unnamed Bucket')
            bucket_id = bucket.get('bucket_id', f'unknown_{bucket_idx}')
            items_count = bucket.get('items_extracted', 0)
            pages_count = bucket.get('pages_processed', 0)
            errors_count = bucket.get('errors', 0)
            
            # Create unique key prefix for this bucket
            bucket_key = f"bucket_{st.session_state.bucket_page}_{bucket_idx}"
            
            with st.expander(
                f"{status_icon} **{bucket_name}** | {status.upper()} | {items_count} items | {pages_count} pages",
                expanded=False
            ):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.markdown("**📍 Bucket Info**")
                    st.caption(f"ID: {bucket_id}")
                    st.caption(f"Name: {bucket_name}")
                    st.caption(f"Status: {status}")
                    
                    # LINAGE: Show source session if available
                    bucket_config = bucket.get('config')
                    if bucket_config:
                        if isinstance(bucket_config, str):
                            try:
                                bucket_config = json.loads(bucket_config)
                            except:
                                bucket_config = {}
                        
                        session_id = bucket_config.get('session_id')
                        if session_id:
                            st.caption(f"Source Session: `{session_id[:8]}`")
                
                with col2:
                    st.markdown("**📊 Metrics**")
                    st.caption(f"Pages Processed: {pages_count}")
                    st.caption(f"Items Extracted: {items_count}")
                    st.caption(f"Errors: {errors_count}")
                
                with col3:
                    st.markdown("**🕐 Timestamps**")
                    st.caption(f"Created: {format_datetime(bucket.get('created_at'))}")
                    st.caption(f"Updated: {format_datetime(bucket.get('updated_at'))}")
                
                # View items in this bucket
                st.markdown("---")
                if st.button(f"👁️ View Items in Bucket", key=f"view_{bucket_key}"):
                    st.session_state.cd_bucket_filter = bucket_id
                    st.session_state.cd_page = 0
                    # Switch to classified data tab (this is a limitation - we show a message instead)
                    st.success(f"Bucket filter applied! Go to **Classified Data** tab to view items from '{bucket_name}'")
                
                # Bucket actions
                col_a, col_b, col_c = st.columns(3)
                
                with col_a:
                    if status == 'running':
                        if st.button("⏸️ Pause", key=f"pause_{bucket_key}"):
                            try:
                                db.update_classification_bucket(bucket_id, status='paused')
                                st.success("Bucket paused")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Failed to pause: {e}")
                    elif status == 'paused':
                        if st.button("▶️ Resume", key=f"resume_{bucket_key}"):
                            try:
                                db.update_classification_bucket(bucket_id, status='running')
                                st.success("Bucket resumed")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Failed to resume: {e}")
                
                with col_b:
                    # Export bucket data
                    try:
                        bucket_data = [
                            d for d in db.get_classified_data() 
                            if d.get('bucket_id') == bucket_id
                        ]
                        if bucket_data:
                            st.download_button(
                                "📥 Export Bucket",
                                data=json.dumps(bucket_data, indent=2, default=str),
                                file_name=f"bucket_{bucket_id}.json",
                                mime="application/json",
                                key=f"export_{bucket_key}"
                            )
                    except:
                        pass


# ============ TAB 3: CRAWLED PAGES ============
with main_tabs[2]:
    st.markdown("### 📄 Crawled Pages - Raw Content")
    
    # Search and filters row
    col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
    
    with col1:
        cp_search = st.text_input(
            "🔍 Search",
            placeholder="Search by title, URL, or content...",
            key="cp_search"
        )
    
    with col2:
        pages = db.get_latest_pages()
        if pages:
            countries = sorted(list(set(p['country'] for p in pages)))
            selected_country = st.selectbox("Country", ["All"] + countries, key="cp_country")
        else:
            selected_country = "All"
    
    with col3:
        status_filter = st.selectbox(
            "Classification Status",
            ["All", "Classified", "Unclassified"],
            key="cp_status"
        )
    
    with col4:
        sort_by = st.selectbox(
            "Sort",
            ["Recent", "Oldest", "A-Z"],
            key="cp_sort"
        )
    
    if not pages:
        st.warning("⚠️ No pages crawled yet. Go to **🕷️ Crawler** to start crawling.")
    else:
        # Apply search
        if cp_search:
            pages = search_items(pages, cp_search, ['title', 'url', 'content'])
        
        # Apply country filter
        if selected_country != "All":
            pages = [p for p in pages if p['country'] == selected_country]
        
        # Check classification status using flexible system
        if status_filter != "All":
            try:
                classified_data = db.get_classified_data()
                classified_page_ids = set(d.get('source_page_id') for d in classified_data if d.get('source_page_id'))
                
                if status_filter == "Classified":
                    pages = [p for p in pages if p.get('id') in classified_page_ids]
                else:  # Unclassified
                    pages = [p for p in pages if p.get('id') not in classified_page_ids]
            except:
                pass
        
        # Apply sorting
        if sort_by == "Recent":
            pages = sorted(pages, key=lambda p: p.get('crawled_at', ''), reverse=True)
        elif sort_by == "Oldest":
            pages = sorted(pages, key=lambda p: p.get('crawled_at', ''))
        else:  # A-Z
            pages = sorted(pages, key=lambda p: p.get('title', ''))
        
        # Pagination
        items_per_page = st.select_slider(
            "Items per page",
            options=[5, 10, 20, 50],
            value=10,
            key="cp_items_per_page"
        )
        
        current_pages, total_items = paginate_items(pages, st.session_state.cp_page, items_per_page)
        total_pages = max(1, (total_items + items_per_page - 1) // items_per_page)
        
        # Stats and pagination
        col1, col2, col3 = st.columns([2, 3, 2])
        
        with col1:
            st.write(f"**Total:** {total_items} pages")
        
        with col2:
            if total_pages > 1:
                col_prev, col_page, col_next = st.columns([1, 2, 1])
                
                with col_prev:
                    if st.button("← Prev", disabled=st.session_state.cp_page == 0, key="cp_prev"):
                        st.session_state.cp_page -= 1
                        st.rerun()
                
                with col_page:
                    st.write(f"Page {st.session_state.cp_page + 1} of {total_pages}")
                
                with col_next:
                    if st.button("Next →", disabled=st.session_state.cp_page >= total_pages - 1, key="cp_next"):
                        st.session_state.cp_page += 1
                        st.rerun()
        
        with col3:
            if st.button("🔄 Reset", key="cp_reset"):
                st.session_state.cp_page = 0
                st.rerun()
        
        st.markdown("---")
        
        # Display pages
        if not current_pages:
            st.info("No pages match your filters")
        else:
            # Get classification status for all pages
            try:
                classified_data = db.get_classified_data()
                classified_page_ids = set(d.get('source_page_id') for d in classified_data if d.get('source_page_id'))
            except:
                classified_page_ids = set()
            
            for page_data in current_pages:
                page = CrawledPage.from_db_row(page_data)
                
                is_classified = page.id in classified_page_ids
                status_icon = "✅" if is_classified else "⏳"
                status_text = "Classified" if is_classified else "Unclassified"
                
                with st.expander(
                    f"{status_icon} [{page.country.upper()}] {page.title[:60]}{'...' if len(page.title) > 60 else ''} - {status_text}",
                    expanded=False
                ):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.markdown("**📍 Info**")
                        st.caption(f"Country: {page.country.upper()}")
                        st.caption(f"ID: {page.id}")
                        st.caption(f"Crawled: {format_datetime(page.crawled_at)}")
                    
                    with col2:
                        st.markdown("**📊 Stats**")
                        st.caption(f"Size: {len(page.content):,} chars")
                        st.caption(f"Words: ~{len(page.content.split())}")
                        links_count = len(page.links) if page.links else 0
                        st.caption(f"Links: {links_count}")
                    
                    with col3:
                        st.markdown("**🔗 URL**")
                        url_display = page.url[:50] + '...' if len(page.url) > 50 else page.url
                        st.code(url_display, language=None)
                    
                    # Show content preview
                    if st.checkbox("📄 Show Content", key=f"cp_content_{page.id}"):
                        preview = page.content[:2000]
                        st.text_area(
                            "Preview (first 2000 chars)",
                            preview,
                            height=200,
                            disabled=True,
                            key=f"cp_textarea_{page.id}"
                        )
                        
                        st.download_button(
                            "📥 Download Full Content",
                            data=page.content,
                            file_name=f"page_{page.id}.txt",
                            mime="text/plain",
                            key=f"cp_download_{page.id}"
                        )


# ============ TAB 4: LEGACY DATA ============
with main_tabs[3]:
    st.markdown("### 🗄️ Legacy Data (Deprecated)")
    st.warning("""
    ⚠️ **This section shows data from the OLD classification system.**
    
    The legacy `visas` and `general_content` tables are **deprecated**. 
    New data should be viewed in the **Classified Data** tab which uses the flexible classification system.
    
    This tab is kept for reference only and will be removed in a future update.
    """)
    
    legacy_tabs = st.tabs(["🎫 Legacy Visas", "📖 Legacy General Content"])
    
    # Legacy Visas Tab
    with legacy_tabs[0]:
        st.markdown("#### 🎫 Legacy Visas (Old System)")
        
        try:
            visas = db.get_latest_visas()
        except Exception as e:
            st.error(f"Could not load legacy visas: {e}")
            visas = []
        
        if not visas:
            st.info("No legacy visas found.")
        else:
            # Simple list with pagination
            items_per_page = 10
            current_visas, total_visas = paginate_items(visas, st.session_state.legacy_visa_page, items_per_page)
            total_pages = max(1, (total_visas + items_per_page - 1) // items_per_page)
            
            st.write(f"**Total:** {total_visas} legacy visas")
            
            if total_pages > 1:
                col1, col2, col3 = st.columns([1, 3, 1])
                with col1:
                    if st.button("← Prev", disabled=st.session_state.legacy_visa_page == 0, key="lv_prev"):
                        st.session_state.legacy_visa_page -= 1
                        st.rerun()
                with col2:
                    st.write(f"Page {st.session_state.legacy_visa_page + 1} of {total_pages}")
                with col3:
                    if st.button("Next →", disabled=st.session_state.legacy_visa_page >= total_pages - 1, key="lv_next"):
                        st.session_state.legacy_visa_page += 1
                        st.rerun()
            
            st.markdown("---")
            
            for visa_data in current_visas:
                visa = Visa.from_db_row(visa_data)
                
                category_icon = {
                    'work': '💼', 'study': '📚', 'family': '👨‍👩‍👧',
                    'business': '💰', 'tourist': '✈️', 'permanent': '🏡', 'temporary': '⏳'
                }.get(visa.category, '🎫')
                
                with st.expander(
                    f"{category_icon} [{visa.country.upper()}] {visa.visa_type[:60]} ({visa.category})",
                    expanded=False
                ):
                    st.json({
                        'visa_type': visa.visa_type,
                        'country': visa.country,
                        'category': visa.category,
                        'requirements': visa.requirements,
                        'fees': visa.fees,
                        'processing_time': visa.processing_time
                    })
    
    # Legacy General Content Tab
    with legacy_tabs[1]:
        st.markdown("#### 📖 Legacy General Content (Old System)")
        
        try:
            general_content = db.get_general_content()
        except Exception as e:
            st.error(f"Could not load legacy general content: {e}")
            general_content = []
        
        if not general_content:
            st.info("No legacy general content found.")
        else:
            items_per_page = 10
            current_gc, total_gc = paginate_items(general_content, st.session_state.legacy_gc_page, items_per_page)
            total_pages = max(1, (total_gc + items_per_page - 1) // items_per_page)
            
            st.write(f"**Total:** {total_gc} legacy content items")
            
            if total_pages > 1:
                col1, col2, col3 = st.columns([1, 3, 1])
                with col1:
                    if st.button("← Prev", disabled=st.session_state.legacy_gc_page == 0, key="lgc_prev"):
                        st.session_state.legacy_gc_page -= 1
                        st.rerun()
                with col2:
                    st.write(f"Page {st.session_state.legacy_gc_page + 1} of {total_pages}")
                with col3:
                    if st.button("Next →", disabled=st.session_state.legacy_gc_page >= total_pages - 1, key="lgc_next"):
                        st.session_state.legacy_gc_page += 1
                        st.rerun()
            
            st.markdown("---")
            
            for gc in current_gc:
                with st.expander(
                    f"📖 [{gc.country.upper()}] {gc.title[:60]}{'...' if len(gc.title) > 60 else ''}",
                    expanded=False
                ):
                    st.caption(f"Type: {gc.content_type}")
                    st.caption(f"Source: {gc.source_url}")
                    st.text_area("Summary", gc.summary, height=100, disabled=True, key=f"gc_summary_{gc.id}")


# Footer
st.markdown("---")
st.caption("Data Reviewer v2.0 - Flexible Classification System")
