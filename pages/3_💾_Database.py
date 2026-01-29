"""
Database Viewer - Comprehensive database exploration
View all data with pagination, filtering, and export
"""

import streamlit as st
import pandas as pd
from shared.database import Database
from shared.config_manager import get_config
import json
from datetime import datetime, timedelta
from sqlalchemy import text

# Import managers for new tabs
from services.classification_types.manager import ClassificationTypeManager
from services.schema_templates.manager import SchemaTemplateManager
from services.classifier.repository import ClassifierRepository

st.set_page_config(
    page_title="Database Viewer",
    page_icon="💾",
    layout="wide",
)

st.title("💾 Database Viewer")
st.markdown("Comprehensive view of all data in the system")

# Initialize
db = Database()
config = get_config()
repo = ClassifierRepository()
type_manager = ClassificationTypeManager()
template_manager = SchemaTemplateManager()

# Helper for time formatting
def format_time_ago(dt):
    if not dt:
        return "N/A"
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
        except:
            return dt
            
    now = datetime.now()
    diff = now - dt
    
    if diff.days > 0:
        return f"{diff.days}d ago"
    hours = diff.seconds // 3600
    if hours > 0:
        return f"{hours}h ago"
    minutes = diff.seconds // 60
    return f"{minutes}m ago"

# Create tabs for different data types
tabs = st.tabs([
    "📊 Overview",
    "🕷️ Crawled Pages",
    "📦 Crawl Sessions",
    "✨ Classified Data",
    "🗂️ Classification Buckets",
    "🏷️ Types & Templates",
    "⚙️ Settings",
    "🗑️ Data Management"
])

# ============ TAB 1: Overview ============
with tabs[0]:
    st.markdown("### 📊 Database Statistics")

    # Use flexible stats if available, else fallback
    try:
        stats = db.get_flexible_stats()
    except:
        stats = db.get_stats()

    # Row 1: Crawler Stats
    st.markdown("#### 🕷️ Crawler Data")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Pages Crawled", stats.get('pages_crawled', 0))
    with col2:
        st.metric("Crawl Sessions", stats.get('crawl_sessions', 0))
    with col3:
        # Get country count
        try:
            with db.get_connection() as conn:
                result = conn.execute(text("SELECT COUNT(DISTINCT country) FROM crawled_pages"))
                countries_count = result.scalar() or 0
            st.metric("Countries", countries_count)
        except:
            st.metric("Countries", stats.get('countries', 0))
    with col4:
        # Get latest crawl session
        sessions = db.get_sessions(limit=1)
        if sessions:
            latest = sessions[0]['started_at']
            st.metric("Latest Crawl", format_time_ago(latest))
        else:
            st.metric("Latest Crawl", "N/A")

    st.markdown("---")

    # Row 2: Classification Stats
    st.markdown("#### ✨ Classification Data")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Classified Items", stats.get('total_classified_data', 0))
    with col2:
        st.metric("Buckets", stats.get('classification_buckets', 0))
    with col3:
        st.metric("Active Types", stats.get('classification_types', 0))
    with col4:
        st.metric("Active Templates", stats.get('schema_templates', 0))

    st.markdown("---")

    # Database file info
    import os
    db_path = "data/immigration.db"
    size_str = ""
    if os.path.exists(db_path):
        size = os.path.getsize(db_path)
        size_str = f" ({size/1024:.1f} KB)"
    
    st.markdown("### 🗄️ Database Information")
    col1, col2 = st.columns(2)
    with col1:
        st.info(f"""
        **Host:** `{db.host}`
        **Database:** `{db.database}`
        **Port:** `{db.port}`
        **Size:** {size_str or 'N/A'}
        """)
    with col2:
        # Get table list with counts
        try:
            with db.get_connection() as conn:
                result = conn.execute(text("SHOW TABLES"))
                tables = [row[0] for row in result.fetchall()]
            st.info(f"**Tables in Database:** {len(tables)}")
        except Exception as e:
            st.error(f"Error loading tables: {str(e)}")
            tables = []

    # Table details
    if tables:
        with st.expander("📋 Table Details"):
            table_stats = []
            for table in tables:
                try:
                    with db.get_connection() as conn:
                        result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                        count = result.scalar() or 0
                    table_stats.append({'Table': table, 'Rows': count})
                except:
                    table_stats.append({'Table': table, 'Rows': "Error"})

            df = pd.DataFrame(table_stats)
            st.dataframe(df, width="stretch", hide_index=True)

# ============ TAB 2: Crawled Pages ============
with tabs[1]:
    st.markdown("### 🕷️ Crawled Pages")

    pages = db.get_latest_pages()

    if not pages:
        st.warning("⚠️ No pages crawled yet. Run the Crawler service first.")
    else:
        # Filters
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            countries = sorted(list(set(p['country'] for p in pages)))
            selected_country = st.selectbox("Country", ["All"] + countries)

        with col2:
            # Session filter
            sessions = db.get_sessions(limit=100)
            session_map = {
                f"{s['session_name']} ({(s.get('session_id') or '')[:8]})": s 
                for s in sessions
            }
            session_options = ["All"] + list(session_map.keys())
            
            # Check if there's a session filter in state
            default_session_idx = 0
            if 'filter_session_id' in st.session_state:
                f_sid = (st.session_state.get('filter_session_id') or '')[:8]
                for i, opt in enumerate(session_options):
                    if i > 0 and f_sid in opt:
                        default_session_idx = i
                        break
            
            selected_session_name = st.selectbox("Session", session_options, index=default_session_idx)

        with col3:
            # Date filter
            date_filter = st.selectbox(
                "Date Range",
                ["All Time", "Today", "Last 7 Days", "Last 30 Days"]
            )

        with col4:
            search = st.text_input("Search Title/URL")

        # Apply filters
        filtered = pages

        if selected_country != "All":
            filtered = [p for p in filtered if p['country'] == selected_country]

        if selected_session_name != "All":
            s_obj = session_map.get(selected_session_name)
            if s_obj:
                sid = s_obj['session_id']
                filtered = [p for p in filtered if p.get('session_id') == sid]

        if date_filter != "All Time":
            now = datetime.now()
            if date_filter == "Today":
                cutoff = now.replace(hour=0, minute=0, second=0)
            elif date_filter == "Last 7 Days":
                cutoff = now - timedelta(days=7)
            elif date_filter == "Last 30 Days":
                cutoff = now - timedelta(days=30)
            
            # Helper to convert to datetime for comparison
            def to_dt(val):
                if isinstance(val, datetime): return val
                if isinstance(val, str): 
                    try: return datetime.fromisoformat((val or '')[:19])
                    except: return None
                return None

            filtered = [p for p in filtered if (to_dt(p.get('crawled_at')) and to_dt(p['crawled_at']) >= cutoff)]

        if search:
            query = search.lower()
            filtered = [
                p for p in filtered 
                if query in p.get('title', '').lower() or query in p.get('url', '').lower()
            ]

        st.write(f"**Showing {len(filtered)} of {len(pages)} pages**")

        if filtered:
            # Pagination
            items_per_page = st.selectbox("Items per page", [20, 50, 100], index=0)
            
            if 'db_pages_page' not in st.session_state:
                st.session_state.db_pages_page = 0
            
            # Reset page if filters change
            # (Simple way: if search or filters change, reset page to 0)
            # For brevity, we'll just handle basic pagination
            
            total_pages = (len(filtered) - 1) // items_per_page + 1
            if st.session_state.db_pages_page >= total_pages:
                st.session_state.db_pages_page = total_pages - 1
            
            start_idx = st.session_state.db_pages_page * items_per_page
            end_idx = start_idx + items_per_page
            current_items = filtered[start_idx:end_idx]

            # Display as table
            df_data = []
            for p in current_items:
                crawled_at = p.get('crawled_at', 'N/A')
                if hasattr(crawled_at, 'strftime'):
                    crawled_str = crawled_at.strftime('%Y-%m-%d %H:%M')
                elif isinstance(crawled_at, str):
                    crawled_str = (crawled_at or 'N/A')[:16].replace('T', ' ')
                else:
                    crawled_str = 'N/A'

                df_data.append({
                    'Country': p['country'].upper(),
                    'Title': (p.get('title') or '')[:60] + '...' if len(p.get('title') or '') > 60 else (p.get('title') or ''),
                    'Session': (p.get('session_id') or 'N/A')[:8] if p.get('session_id') else 'N/A',
                    'URL': (p.get('url') or '')[:60] + '...' if len(p.get('url') or '') > 60 else (p.get('url') or ''),
                    'Crawled': crawled_str
                })

            df = pd.DataFrame(df_data)
            st.dataframe(df, width="stretch", hide_index=True)

            # Pagination controls
            p_col1, p_col2, p_col3 = st.columns([1, 2, 1])
            with p_col1:
                if st.button("◀ Previous", disabled=st.session_state.db_pages_page <= 0):
                    st.session_state.db_pages_page -= 1
                    st.rerun()
            with p_col2:
                st.write(f"Page {st.session_state.db_pages_page + 1} of {total_pages}")
            with p_col3:
                if st.button("Next ▶", disabled=st.session_state.db_pages_page >= total_pages - 1):
                    st.session_state.db_pages_page += 1
                    st.rerun()

            # Export
            st.markdown("---")
            col1, col2 = st.columns(2)
            with col1:
                st.download_button(
                    "📥 Download filtered as CSV",
                    data=df.to_csv(index=False),
                    file_name="crawled_pages_filtered.csv",
                    mime="text/csv"
                )
            with col2:
                st.download_button(
                    "📥 Download filtered as JSON",
                    data=json.dumps(filtered, indent=2, default=str),
                    file_name="crawled_pages_filtered.json",
                    mime="application/json"
                )

# ============ TAB 3: Crawl Sessions ============
with tabs[2]:
    st.markdown("### 📦 Crawl Sessions")

    sessions = db.get_sessions(limit=200)

    if not sessions:
        st.warning("⚠️ No crawl sessions yet. Run a crawler job first.")
    else:
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Sessions", len(sessions))
        with col2:
            completed = len([s for s in sessions if s['status'] == 'completed'])
            st.metric("Completed", completed)
        with col3:
            running = len([s for s in sessions if s['status'] == 'running'])
            st.metric("Running", running)
        with col4:
            total_pages = sum(s.get('pages_crawled', 0) for s in sessions)
            st.metric("Total Pages", total_pages)

        st.markdown("---")

        # Filters
        f_col1, f_col2, f_col3 = st.columns(3)
        with f_col1:
            status_filter = st.selectbox(
                "Filter by Status",
                ["All", "completed", "running", "pending", "failed", "cancelled"],
                key="session_status_filter"
            )
        with f_col2:
            countries = sorted(list(set(s.get('country', '') for s in sessions if s.get('country'))))
            country_filter = st.selectbox("Filter by Country", ["All"] + countries, key="session_country_filter")
        with f_col3:
            search = st.text_input("Search Session Name", key="session_search")

        # Apply filters
        filtered = sessions
        if status_filter != "All":
            filtered = [s for s in filtered if s['status'] == status_filter]
        if country_filter != "All":
            filtered = [s for s in filtered if s.get('country') == country_filter]
        if search:
            filtered = [s for s in filtered if search.lower() in (s.get('session_name') or '').lower()]

        st.write(f"**Showing {len(filtered)} of {len(sessions)} sessions**")

        # Display sessions
        for session in filtered:
            status_emoji = {
                'completed': '✅', 'running': '🔄', 'pending': '⏳',
                'failed': '❌', 'cancelled': '🚫'
            }.get(session.get('status'), '❓')

            with st.expander(
                f"{status_emoji} {session.get('session_name', 'Unnamed Session')} "
                f"({session.get('pages_crawled', 0)} pages) - {session.get('country', 'N/A').title()}"
            ):
                col1, col2 = st.columns(2)

                with col1:
                    st.write(f"**Session ID:** `{(session.get('session_id') or '')[:16]}...`")
                    st.write(f"**Country:** {session.get('country', 'N/A').title()}")
                    st.write(f"**Status:** {session.get('status', 'N/A').title()}")
                    st.write(f"**Pages:** {session.get('pages_crawled', 0)}")

                with col2:
                    st.write(f"**Started:** {session.get('started_at', 'N/A')}")
                    if session.get('completed_at'):
                        st.write(f"**Completed:** {session['completed_at']}")
                    
                    if session.get('config'):
                        with st.expander("📋 Configuration"):
                            st.json(session['config'])

                # Action buttons
                act_col1, act_col2, act_col3, act_col4 = st.columns(4)

                with act_col1:
                    if st.button("📄 View Pages", key=f"view_pages_{session['session_id']}"):
                        st.session_state['filter_session_id'] = session['session_id']
                        st.info("Switched filter on Crawled Pages tab. Please click 'Crawled Pages' tab to see results.")
                        # streamlit doesn't support easy programmatic tab switching easily in all versions, 
                        # but setting session state helps

                with act_col2:
                    if st.button("🎯 Classify", key=f"classify_s_{session['session_id']}"):
                        st.session_state['selected_session_for_classification'] = session['session_id']
                        st.success(f"Session {session['session_id'][:8]} selected for classification. Go to Classifier page.")

                with act_col3:
                    pages_data = db.get_pages_by_session(session['session_id'])
                    st.download_button(
                        "📥 Export JSON",
                        data=json.dumps(pages_data, indent=2, default=str),
                        file_name=f"session_{session['session_id'][:8]}.json",
                        mime="application/json",
                        key=f"dl_s_{session['session_id']}"
                    )

                with act_col4:
                    if st.button("🗑️ Delete Session", key=f"del_s_{session['session_id']}", type="secondary"):
                        if st.checkbox("Confirm Deletion", key=f"conf_del_s_{session['session_id']}"):
                            db.delete_crawl_session(session['session_id'])
                            st.success(f"Deleted session {session['session_name']}")
                            st.rerun()

# ============ TAB 4: Classified Data ============
with tabs[3]:
    st.markdown("### ✨ Classified Data")
    st.info("Unified view of all classified data (visas, general content, and custom types)")

    # Get filters
    all_types = type_manager.get_all_types()
    all_buckets = repo.get_buckets(limit=100)

    # Filters
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        type_options = ["All"] + [t.type_id for t in all_types]
        type_filter = st.selectbox("Type", type_options, key="cd_type_filter")

    with col2:
        # Create a mapping of display name to bucket object
        bucket_map = {
            f"{b['bucket_name']} ({(b.get('bucket_id') or '')[:8]})": b 
            for b in all_buckets
        }
        bucket_options = ["All"] + list(bucket_map.keys())
        
        default_bucket_idx = 0
        if 'filter_bucket_id' in st.session_state:
            search_id = st.session_state['filter_bucket_id'][:8]
            for i, opt in enumerate(bucket_options):
                if i > 0 and search_id in opt:
                    default_bucket_idx = i
                    break
                    
        bucket_filter_name = st.selectbox("Bucket", bucket_options, index=default_bucket_idx, key="cd_bucket_filter")
        
        # Get the full bucket ID from our map
        bucket_id = None
        if bucket_filter_name != "All":
            selected_bucket = bucket_map.get(bucket_filter_name)
            if selected_bucket:
                bucket_id = selected_bucket['bucket_id']

    with col3:
        country_filter = st.text_input("Country Search", placeholder="e.g., canada", key="cd_country_filter")

    with col4:
        limit = st.number_input("Max Results", 10, 500, 100, key="cd_limit")

    # Prepare filters
    classification_type = None if type_filter == "All" else type_filter
    country_query = country_filter if country_filter else None
    
    # Fetch data
    classified_data_raw = db.get_classified_data(
        classification_type=classification_type,
        bucket_id=bucket_id,
        country=country_query,
        limit=limit
    )

    if not classified_data_raw:
        st.warning("⚠️ No classified data found with current filters.")
    else:
        st.write(f"**Showing {len(classified_data_raw)} items**")

        for item in classified_data_raw:
            type_emoji = {
                'visa': '🎫',
                'general_content': '📖',
                'legacy_visa': '🎫',
                'legacy_general': '📖'
            }.get(item['classification_type'], '📄')

            title = (item.get('title') or 'Untitled')[:60]
            if not title: title = f"Item {item['id']}"
            
            bucket_part = f"[{(item.get('bucket_id') or '')[:8]}]" if item.get('bucket_id') else ""

            with st.expander(f"{type_emoji} {title} {bucket_part} ({item['classification_type']})"):
                col1, col2 = st.columns(2)

                with col1:
                    st.write(f"**Type:** {item['classification_type']}")
                    st.write(f"**Country:** {item.get('country', 'N/A').upper()}")
                    st.write(f"**Bucket:** `{(item.get('bucket_id') or 'N/A')[:16]}`")
                
                with col2:
                    status_emoji = {"valid": "✅", "invalid": "❌", "pending": "⏳"}
                    st.write(f"**Status:** {status_emoji.get(item.get('validation_status'), '❓')} {item.get('validation_status', 'N/A')}")
                    st.write(f"**Version:** {item.get('version', 1)}")
                    if item.get('created_at'):
                        st.write(f"**Created:** {item['created_at']}")

                st.markdown("**Data Content:**")
                st.json(item['data'])
                
                if item.get('validation_errors'):
                    st.error(f"**Validation Errors:** {item['validation_errors']}")

                # Actions
                a_col1, a_col2 = st.columns(2)
                with a_col1:
                    st.download_button(
                        "📥 Download Item JSON",
                        data=json.dumps(item['data'], indent=2, default=str),
                        file_name=f"item_{item['id']}.json",
                        mime="application/json",
                        key=f"dl_item_{item['id']}"
                    )

# ============ TAB 5: Classification Buckets ============
with tabs[4]:
    st.markdown("### 🗂️ Classification Buckets")

    buckets = repo.get_buckets(limit=200)

    if not buckets:
        st.warning("⚠️ No classification buckets yet. Run classification first.")
    else:
        # Summary
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Buckets", len(buckets))
        with col2:
            completed_b = len([b for b in buckets if b['status'] == 'completed'])
            st.metric("Completed", completed_b)
        with col3:
            total_items = sum(b.get('items_extracted', 0) for b in buckets)
            st.metric("Items Extracted", total_items)
        with col4:
            avg_items = total_items // len(buckets) if buckets else 0
            st.metric("Avg Items/Bucket", avg_items)

        st.markdown("---")

        # Filters
        fb_col1, fb_col2 = st.columns(2)
        with fb_col1:
            b_type_filter = st.selectbox(
                "Filter by Type",
                ["All"] + sorted(list(set(b.get('classification_type', '') for b in buckets if b.get('classification_type')))),
                key="bucket_type_filter"
            )
        with fb_col2:
            b_status_filter = st.selectbox(
                "Filter by Status",
                ["All", "completed", "running", "pending", "failed"],
                key="bucket_status_filter"
            )

        # Apply filters
        filtered_b = buckets
        if b_type_filter != "All":
            filtered_b = [b for b in filtered_b if b.get('classification_type') == b_type_filter]
        if b_status_filter != "All":
            filtered_b = [b for b in filtered_b if b.get('status') == b_status_filter]

        st.write(f"**Showing {len(filtered_b)} of {len(buckets)} buckets**")

        # Display buckets
        for bucket in filtered_b:
            status_emoji = {
                'completed': '✅', 'running': '🔄', 'pending': '⏳', 'failed': '❌'
            }.get(bucket.get('status'), '❓')

            with st.expander(
                f"{status_emoji} {bucket.get('bucket_name', 'Unnamed Bucket')} "
                f"({bucket.get('items_extracted', 0)} items) - {bucket.get('classification_type', 'N/A')}"
            ):
                col1, col2 = st.columns(2)

                with col1:
                    st.write(f"**Bucket ID:** `{(bucket.get('bucket_id') or '')[:16]}...`")
                    st.write(f"**Type:** {bucket.get('classification_type', 'N/A')}")
                    st.write(f"**Template:** `{bucket.get('schema_template_id', 'N/A')}`")
                    st.write(f"**Status:** {bucket.get('status', 'N/A').title()}")

                with col2:
                    st.write(f"**Pages Processed:** {bucket.get('pages_processed', 0)}")
                    st.write(f"**Items Extracted:** {bucket.get('items_extracted', 0)}")
                    if bucket.get('pages_processed', 0) > 0:
                        success_rate = (bucket.get('items_extracted', 0) / bucket['pages_processed']) * 100
                        st.write(f"**Success Rate:** {success_rate:.1f}%")
                    st.write(f"**Created:** {bucket.get('created_at', 'N/A')}")

                # Source session
                if bucket.get('source_crawl_session_id'):
                    st.markdown(f"**Source Session:** `{(bucket.get('source_crawl_session_id') or '')[:16]}`")

                # Actions
                act_b1, act_b2, act_b3 = st.columns(3)
                with act_b1:
                    if st.button("📄 View Items", key=f"view_items_{bucket['bucket_id']}"):
                        st.session_state['filter_bucket_id'] = bucket['bucket_id']
                        st.info("Filter set for Classified Data tab.")

                with act_b2:
                    bucket_items = db.get_classified_data(bucket_id=bucket['bucket_id'])
                    st.download_button(
                        "📥 Export JSON",
                        data=json.dumps(bucket_items, indent=2, default=str),
                        file_name=f"bucket_{bucket['bucket_id'][:8]}.json",
                        mime="application/json",
                        key=f"dl_b_{bucket['bucket_id']}"
                    )

                with act_b3:
                    if st.button("🗑️ Delete Bucket", key=f"del_b_{bucket['bucket_id']}", type="secondary"):
                        if st.checkbox("Confirm Deletion", key=f"conf_del_b_{bucket['bucket_id']}"):
                            db.delete_classification_bucket(bucket['bucket_id'])
                            st.success(f"Deleted bucket {bucket['bucket_name']}")
                            st.rerun()

# ============ TAB 6: Types & Templates ============
with tabs[5]:
    st.markdown("### 🏷️ Classification Types & Templates")

    subtab1, subtab2 = st.tabs(["📋 Types", "📄 Templates"])

    with subtab1:
        st.markdown("#### Registered Classification Types")
        types = type_manager.get_all_types()
        
        if types:
            type_data = []
            for t in types:
                type_data.append({
                    'ID': t.type_id,
                    'Name': t.type_name,
                    'Icon': t.icon,
                    'Default Template': t.default_template_id or "N/A",
                    'Status': "Active" if t.is_active else "Inactive",
                    'System': "Yes" if t.is_system else "No"
                })
            st.table(pd.DataFrame(type_data))
        else:
            st.info("No classification types registered.")
            
    with subtab2:
        st.markdown("#### Schema Templates")
        templates = template_manager.get_all_templates()
        
        if templates:
            selected_type = st.selectbox("Filter by Type", ["All"] + list(set(t.classification_type for t in templates)))
            
            display_templates = templates
            if selected_type != "All":
                display_templates = [t for t in templates if t.classification_type == selected_type]
            
            for t in display_templates:
                with st.expander(f"📄 {t.template_name} (v{t.version}) - {t.classification_type}"):
                    st.write(f"**ID:** `{t.template_id}`")
                    st.write(f"**Description:** {t.description}")
                    st.markdown("**Schema Definition:**")
                    st.json(t.schema_definition)
        else:
            st.info("No schema templates found.")

# ============ TAB 7: Settings ============
with tabs[6]:
    st.markdown("### System Settings")

    try:
        with db.get_connection() as conn:
            from sqlalchemy import text
            result = conn.execute(text("SELECT * FROM settings ORDER BY `key`"))
            settings = [dict(row._mapping) for row in result.fetchall()]

        if settings:
            # Group by category
            by_category = {}
            for setting in settings:
                category = setting.get('category', 'system')
                if category not in by_category:
                    by_category[category] = []
                by_category[category].append(setting)

            for category, category_settings in by_category.items():
                with st.expander(f"⚙️ {category.upper() if category else 'SYSTEM'}"):
                    for s in category_settings:
                        val_str = str(s.get('value') or '')
                        value = val_str[:100] if len(val_str) > 100 else val_str
                        st.write(f"**{s['key']}:** `{value}`")
        else:
            st.info("No settings in database")
    except Exception as e:
        st.error(f"Error loading settings: {str(e)}")

# ============ TAB 8: Data Management ============
with tabs[7]:
    st.markdown("### 🗑️ Data Management & Reset")

    st.warning("""
    ⚠️ **Warning: Data deletion is permanent and cannot be undone!**

    Use this page to delete data from the database. This is updated for the new architecture.
    """)

    st.markdown("---")

    # Get current stats
    try:
        stats = db.get_flexible_stats()
    except:
        stats = db.get_stats()

    # Section 1: Delete by Country
    st.markdown("### 🌍 Delete by Country")

    # Get list of countries
    try:
        with db.get_connection() as conn:
            from sqlalchemy import text
            result = conn.execute(text("SELECT DISTINCT country FROM crawled_pages WHERE is_latest = TRUE"))
            all_countries = sorted(list(set([row[0] for row in result.fetchall()] + ["canada", "australia", "uk", "us"])))
    except:
        all_countries = ["canada", "australia", "uk", "us"]

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Delete Crawled Pages by Country")
        country_pages = st.selectbox("Select Country", all_countries, key="del_country_pages")
        if st.button(f"🗑️ Delete Pages from {country_pages.title()}", type="secondary"):
            deleted = db.delete_crawled_pages(country=country_pages)
            st.success(f"✅ Deleted {deleted} crawled pages from {country_pages}")
            st.rerun()

    with col2:
        st.markdown("#### Delete Classified Data by Country")
        country_data = st.selectbox("Select Country", all_countries, key="del_country_data")
        if st.button(f"🗑️ Delete All Data from {country_data.title()}", type="secondary"):
            with db.get_connection() as conn:
                result = conn.execute(text("DELETE FROM classified_data WHERE country = :country"), {'country': country_data})
                deleted = result.rowcount
            st.success(f"✅ Deleted {deleted} classified items from {country_data}")
            st.rerun()

    st.markdown("---")

    # Section: Delete by Session/Bucket
    st.markdown("### 📦 Delete by Session or Bucket")
    col1, col2 = st.columns(2)
    
    with col1:
        sessions = db.get_sessions(limit=50)
        if sessions:
            sess_to_del = st.selectbox("Select Session to Delete", 
                                      [f"{s['session_name']} ({(s.get('session_id') or '')[:8]})" for s in sessions],
                                      key="del_sess_select")
            if st.button("🗑️ Delete Specific Session"):
                sid = sess_to_del.split('(')[1].split(')')[0]
                # Find full ID
                full_id = next(s['session_id'] for s in sessions if (s.get('session_id') or '').startswith(sid))
                db.delete_crawl_session(full_id)
                st.success(f"Deleted session {sid}")
                st.rerun()
        else:
            st.info("No sessions to delete")
            
    with col2:
        buckets = repo.get_buckets(limit=50)
        if buckets:
            buck_to_del = st.selectbox("Select Bucket to Delete",
                                      [f"{b['bucket_name']} ({(b.get('bucket_id') or '')[:8]})" for b in buckets],
                                      key="del_buck_select")
            if st.button("🗑️ Delete Specific Bucket"):
                bid = buck_to_del.split('(')[1].split(')')[0]
                # Find full ID
                full_id = next(b['bucket_id'] for b in buckets if (b.get('bucket_id') or '').startswith(bid))
                db.delete_classification_bucket(full_id)
                st.success(f"Deleted bucket {bid}")
                st.rerun()
        else:
            st.info("No buckets to delete")

    st.markdown("---")

    # Section 2: Delete Specific Data Types
    st.markdown("### 📊 Delete by Data Type")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("#### 🕷️ All Crawler Data")
        st.metric("Pages", stats.get('pages_crawled', 0))
        st.metric("Sessions", stats.get('crawl_sessions', 0))

        if st.button("🗑️ Delete All Crawler Data", type="secondary"):
            if st.checkbox("Confirm: Delete all pages AND sessions", key="conf_del_crawler"):
                deleted_p = db.delete_crawled_pages()
                with db.get_connection() as conn:
                    result = conn.execute(text("DELETE FROM crawl_sessions"))
                    deleted_s = result.rowcount
                st.success(f"✅ Deleted {deleted_p} pages and {deleted_s} sessions")
                st.rerun()

    with col2:
        st.markdown("#### ✨ All Classification Data")
        st.metric("Items", stats.get('total_classified_data', 0))
        st.metric("Buckets", stats.get('classification_buckets', 0))

        if st.button("🗑️ Delete All Classification Data", type="secondary"):
            if st.checkbox("Confirm: Delete all items AND buckets", key="conf_del_classifier"):
                with db.get_connection() as conn:
                    result = conn.execute(text("DELETE FROM classified_data"))
                    deleted_i = result.rowcount
                    result = conn.execute(text("DELETE FROM classification_buckets"))
                    deleted_b = result.rowcount
                st.success(f"✅ Deleted {deleted_i} items and {deleted_b} buckets")
                st.rerun()

    with col3:
        st.markdown("#### 🔍 legacy Data")
        st.metric("Visas (Legacy)", stats.get('visas_total', 0))

        if st.button("🗑️ Delete All Legacy Data", type="secondary"):
            if st.checkbox("Confirm: Delete legacy visas/content", key="conf_del_legacy"):
                dv = db.delete_visas()
                dc = db.delete_general_content()
                st.success(f"✅ Deleted {dv} legacy visas and {dc} general content")
                st.rerun()

    st.markdown("---")

    # Section 3: Nuclear Option
    st.markdown("### 💥 Nuclear Option")
    st.error("This will delete ALL data except settings and reference tables.")
    
    if st.button("💥 DELETE EVERYTHING", type="primary"):
        if st.checkbox("I AM ABSOLUTELY SURE", key="nuclear_confirm"):
            res = db.delete_all_data()
            with db.get_connection() as conn:
                conn.execute(text("DELETE FROM classified_data"))
                conn.execute(text("DELETE FROM classification_buckets"))
                conn.execute(text("DELETE FROM crawl_sessions"))
                conn.execute(text("DELETE FROM embeddings"))
            st.success("✅ Database wiped clean (except settings)")
            st.rerun()

    st.markdown("---")

    # Quick Export
    st.markdown("### 📥 Full Export")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Export All Pages (JSON)"):
            all_pages = db.get_latest_pages()
            st.download_button("Download Pages", data=json.dumps(all_pages, indent=2, default=str), file_name="all_pages.json")
    with col2:
        if st.button("Export All Classified Data (JSON)"):
            all_data = db.get_classified_data(limit=10000)
            st.download_button("Download Data", data=json.dumps(all_data, indent=2, default=str), file_name="all_data.json")
