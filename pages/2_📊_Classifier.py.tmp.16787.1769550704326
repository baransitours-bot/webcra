"""
Classifier Service Page - With Flexible Classification Support
Extract structured data using LLM with dynamic templates
"""
import streamlit as st
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from shared.service_config import get_service_config
# Component imports
from pages.components.classifier_kit.step_config import render_config_steps
from pages.components.classifier_kit.tab_run import render_run_tab
from pages.components.classifier_kit.tab_results import render_results_tab
from pages.components.classifier_kit.tab_settings import render_settings_tab

st.set_page_config(page_title="Classifier Service", page_icon="📊", layout="wide")

st.title("📊 Classifier Service")
st.markdown("Extract structured data from crawled pages using LLM")

# Load defaults from Global Config
config_loader = get_service_config()
global_llm_config = config_loader.get_classifier_config()['llm']

st.markdown("---")

# Tabs - Added Settings tab
tab1, tab2, tab3, tab4 = st.tabs(["⚙️ Configuration", "▶️ Run", "📊 Results", "🔧 Settings"])

with tab1:
    st.subheader("📦 Classification Setup")
    st.info("🎯 **Quick Start:** Select data source → Choose type & template → Name bucket → Start classification")
    
    # Page Selection Options (as described in CLASSIFIER_IMPROVEMENTS_SUMMARY.md)
    with st.expander("🔍 Select Specific Pages (Optional)", expanded=True):
        from shared.database import Database
        from shared.models import load_pages_from_rows
        
        db = Database()
        all_pages_dict = db.get_latest_pages()
        all_pages = load_pages_from_rows(all_pages_dict)  # Convert to CrawledPage objects
        
        if not all_pages:
            st.error("⚠️ No crawled pages found! Please run the Crawler first.")
            step1_config = None
        else:
            # Group by country for better overview
            by_country = {}
            for page in all_pages:
                country = page.country
                if country not in by_country:
                    by_country[country] = []
                by_country[country].append(page)
            
            # Selection mode
            selection_mode = st.radio(
                "Selection Mode",
                ["All Pages", "By Crawl Session", "By Country", "By URL Pattern", "Manual Selection"],
                horizontal=True,
                help="Choose how to select pages for classification"
            )
            
            selected_pages = []
            
            if selection_mode == "All Pages":
                selected_pages = all_pages
                st.info(f"✅ Selected all {len(selected_pages)} pages")
                
            elif selection_mode == "By Crawl Session":
                sessions = db.get_sessions(limit=30)
                if not sessions:
                    st.warning("No crawl sessions found. Run the crawler first.")
                else:
                    session_options = {f"{s['session_name']} ({str(s.get('started_at', 'N/A'))[:10]}, {s.get('pages_count', 0)} pages)": s['session_id'] for s in sessions}
                    selected_session_label = st.selectbox("Select Crawl Session", options=list(session_options.keys()))
                    selected_session_id = session_options[selected_session_label]
                    
                    if selected_session_id:
                        selected_pages_dict = db.get_pages_by_session(selected_session_id)
                        selected_pages = load_pages_from_rows(selected_pages_dict)
                        st.info(f"✅ Selected {len(selected_pages)} pages from session: {selected_session_label}")

            elif selection_mode == "By Country":
                selected_countries = st.multiselect(
                    "Select Countries",
                    options=sorted(by_country.keys()),
                    default=list(sorted(by_country.keys())[:3]) if by_country else []
                )
                if selected_countries:
                    for country in selected_countries:
                        selected_pages.extend(by_country[country])
                    st.info(f"✅ Selected {len(selected_pages)} pages from {len(selected_countries)} countries")
                else:
                    st.warning("Please select at least one country")
                    
            elif selection_mode == "By URL Pattern":
                url_pattern = st.text_input(
                    "URL Pattern",
                    placeholder="e.g., 'work-visa', 'skilled-worker', '/immigration/'",
                    help="Pages containing this text in URL will be selected"
                )
                if url_pattern:
                    selected_pages = [p for p in all_pages if url_pattern.lower() in p.url.lower()]
                    if selected_pages:
                        st.info(f"✅ Found {len(selected_pages)} pages matching '{url_pattern}'")
                        with st.expander("Preview matching pages"):
                            for page in selected_pages[:10]:
                                st.caption(f"• [{page.country.upper()}] {page.title[:60] if page.title else 'No title'} ({page.url})")
                            if len(selected_pages) > 10:
                                st.caption(f"... and {len(selected_pages) - 10} more")
                    else:
                        st.warning(f"No pages match pattern '{url_pattern}'")
                else:
                    st.info("Enter a URL pattern to filter pages")
                    
            elif selection_mode == "Manual Selection":
                st.markdown("**Choose specific pages:**")
                manual_countries = st.multiselect(
                    "Filter by Countries (optional)",
                    options=sorted(by_country.keys()),
                    default=[],
                    key="manual_country_filter_page"
                )
                filtered_pages = []
                if manual_countries:
                    for country in manual_countries:
                        filtered_pages.extend(by_country[country])
                else:
                    filtered_pages = all_pages

                items_per_page = 20
                total_pages_count = (len(filtered_pages) + items_per_page - 1) // items_per_page
                if 'manual_page_idx' not in st.session_state:
                    st.session_state.manual_page_idx = 0
                
                current_page = st.session_state.manual_page_idx
                start_idx = current_page * items_per_page
                end_idx = min(start_idx + items_per_page, len(filtered_pages))
                current_items = filtered_pages[start_idx:end_idx]

                if total_pages_count > 1:
                    col1, col2, col3 = st.columns([1, 3, 1])
                    with col1:
                        if st.button("◀ Prev", disabled=current_page == 0, key="manual_prev_page"):
                            st.session_state.manual_page_idx -= 1
                            st.rerun()
                    with col2:
                        st.write(f"Page {current_page + 1} of {total_pages_count} ({len(filtered_pages)} total pages)")
                    with col3:
                        if st.button("Next ▶", disabled=current_page >= total_pages_count - 1, key="manual_next_page"):
                            st.session_state.manual_page_idx += 1
                            st.rerun()

                if 'manual_selected_ids_page' not in st.session_state:
                    st.session_state.manual_selected_ids_page = set()
                
                for page in current_items:
                    page_id = page.id
                    is_selected = page_id in st.session_state.manual_selected_ids_page
                    col1, col2 = st.columns([1, 8])
                    with col1:
                        if st.checkbox("✓", value=is_selected, key=f"select_page_{page_id}"):
                            st.session_state.manual_selected_ids_page.add(page_id)
                        else:
                            st.session_state.manual_selected_ids_page.discard(page_id)
                    with col2:
                        st.caption(f"**[{page.country.upper()}]** {page.title[:70] if page.title else 'No title'}")

                selected_count = len(st.session_state.manual_selected_ids_page)
                st.metric("Selected Pages", selected_count)
                if st.button("🗑️ Clear All Selection", key="clear_selection_page"):
                    st.session_state.manual_selected_ids_page = set()
                    st.rerun()
                
                selected_pages = [p for p in all_pages if p.id in st.session_state.manual_selected_ids_page]

            # Processing Options
            st.markdown("**⚙️ Processing Options:**")
            col1, col2 = st.columns(2)
            with col1:
                skip_classified = st.checkbox("Skip Already Classified Pages", value=True, key="skip_classified_page")
            with col2:
                batch_size = st.number_input("Batch Size", min_value=1, max_value=20, value=5, key="batch_size_page")

            if selected_pages and skip_classified:
                try:
                    classified_data = db.get_classified_data()
                    classified_page_ids = set(d.get('source_page_id') for d in classified_data if d.get('source_page_id'))
                    original_count = len(selected_pages)
                    selected_pages = [p for p in selected_pages if p.id not in classified_page_ids]
                    if original_count != len(selected_pages):
                        st.info(f"🔄 Filtered out {original_count - len(selected_pages)} already classified pages. {len(selected_pages)} remaining.")
                except Exception as e:
                    st.warning(f"Could not check classification status: {e}")

            if not selected_pages:
                st.warning("⚠️ No pages selected for classification.")
                step1_config = None
            else:
                st.success(f"✅ Ready to process {len(selected_pages)} pages")
                step1_config = {
                    'selected_pages': selected_pages,
                    'selection_mode': selection_mode,
                    'skip_classified': skip_classified,
                    'batch_size': batch_size
                }
    
    # Render Steps 2-4 using step 1 config
    if step1_config:
        render_config_steps(step1_config)

with tab2:
    render_run_tab()

with tab3:
    render_results_tab()

with tab4:
    render_settings_tab()
