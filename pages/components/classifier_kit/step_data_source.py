import streamlit as st
from shared.database import Database
from shared.models import load_pages_from_rows

def render_data_source_selection():
    """
    Render Step 1: Data Source Selection
    Returns a dictionary with configuration or None if incomplete/error
    """
    st.markdown("### 1️⃣ Data Source Selection")
    
    try:
        db = Database()
        all_pages_dict = db.get_latest_pages()
        all_pages = load_pages_from_rows(all_pages_dict)  # Convert to CrawledPage objects
        
        if not all_pages:
            st.error("⚠️ No crawled pages found! Please run the Crawler first.")
            return None
        
        # Group by country for better overview
        by_country = {}
        for page in all_pages:
            country = page.country  # Access attribute instead of dict key
            if country not in by_country:
                by_country[country] = []
            by_country[country].append(page)
        
        # Data source metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Pages", len(all_pages))
        with col2:
            st.metric("Countries", len(by_country))
        with col3:
            # Check how many are already classified in new system
            try:
                classified_data = db.get_classified_data()
                classified_page_ids = set(d.get('source_page_id') for d in classified_data if d.get('source_page_id'))
                unclassified_count = len([p for p in all_pages if p.id not in classified_page_ids])
                st.metric("Unclassified", unclassified_count)
            except:
                st.metric("Unclassified", "Unknown")
        
        st.markdown("**🔍 Select Pages to Classify:**")
        
        # Selection mode
        selection_mode = st.radio(
            "Selection Mode",
            ["All Pages", "By Country", "By URL Pattern", "Manual Selection"],
            horizontal=True,
            help="Choose how to select pages for classification"
        )
        
        selected_pages = []
        
        if selection_mode == "All Pages":
            selected_pages = all_pages
            st.info(f"✅ Selected all {len(selected_pages)} pages")
            
        elif selection_mode == "By Country":
            selected_countries = st.multiselect(
                "Select Countries",
                options=sorted(by_country.keys()),
                default=list(sorted(by_country.keys())[:3])  # Default to first 3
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
                    # Show sample
                    with st.expander("Preview matching pages"):
                        for page in selected_pages[:10]:
                            st.caption(f"• [{page.country.upper()}] {page.title[:60] if page.title else 'No title'}")
                        if len(selected_pages) > 10:
                            st.caption(f"... and {len(selected_pages) - 10} more")
                else:
                    st.warning(f"No pages match pattern '{url_pattern}'")
            else:
                st.info("Enter a URL pattern to filter pages")
                
        elif selection_mode == "Manual Selection":
            st.markdown("**Choose specific pages:**")
            
            # Country filter for manual selection
            manual_countries = st.multiselect(
                "Filter by Countries (optional)",
                options=sorted(by_country.keys()),
                default=[],
                key="manual_country_filter"
            )
            
            if manual_countries:
                filtered_pages = []
                for country in manual_countries:
                    filtered_pages.extend(by_country[country])
            else:
                filtered_pages = all_pages
            
            # Pagination for manual selection
            items_per_page = 15
            total_pages_count = (len(filtered_pages) + items_per_page - 1) // items_per_page
            
            if 'manual_page' not in st.session_state:
                st.session_state.manual_page = 0
            
            current_page = st.session_state.manual_page
            start_idx = current_page * items_per_page
            end_idx = min(start_idx + items_per_page, len(filtered_pages))
            current_items = filtered_pages[start_idx:end_idx]
            
            # Page navigation
            if total_pages_count > 1:
                col1, col2, col3 = st.columns([1, 3, 1])
                with col1:
                    if st.button("◀ Prev", disabled=current_page == 0, key="manual_prev"):
                        st.session_state.manual_page -= 1
                        st.rerun()
                with col2:
                    st.write(f"Page {current_page + 1} of {total_pages_count} ({len(filtered_pages)} total pages)")
                with col3:
                    if st.button("Next ▶", disabled=current_page >= total_pages_count - 1, key="manual_next"):
                        st.session_state.manual_page += 1
                        st.rerun()
            
            # Initialize selection state
            if 'manual_selected_ids' not in st.session_state:
                st.session_state.manual_selected_ids = set()
            
            # Display items with selection
            for page in current_items:
                page_id = page.id
                is_selected = page_id in st.session_state.manual_selected_ids
                
                col1, col2 = st.columns([1, 8])
                with col1:
                    if st.checkbox("✓", value=is_selected, key=f"select_{page_id}"):
                        st.session_state.manual_selected_ids.add(page_id)
                    else:
                        st.session_state.manual_selected_ids.discard(page_id)
                        
                with col2:
                    title = (page.title[:70] if page.title else 'No title')
                    country = page.country.upper()
                    st.caption(f"**[{country}]** {title}")
            
            # Selection summary
            selected_count = len(st.session_state.manual_selected_ids)
            col1, col2 = st.columns([1, 1])
            with col1:
                st.metric("Selected Pages", selected_count)
            with col2:
                if st.button("🗑️ Clear All", key="clear_selection"):
                    st.session_state.manual_selected_ids = set()
                    st.rerun()
            
            # Get selected pages
            if st.session_state.manual_selected_ids:
                selected_pages = [p for p in all_pages if p.id in st.session_state.manual_selected_ids]
                st.success(f"✅ Selected {len(selected_pages)} pages for classification")
            else:
                selected_pages = []
        
        # Apply skip classified setting
        st.markdown("**⚙️ Processing Options:**")
        col1, col2 = st.columns(2)
        
        with col1:
            skip_classified = st.checkbox(
                "Skip Already Classified Pages",
                value=True,
                help="Only process pages without existing classification data (saves time and LLM costs)"
            )
        
        with col2:
            batch_size = st.number_input(
                "Batch Size",
                min_value=1,
                max_value=20,
                value=5,
                help="Pages to process before saving (affects performance)"
            )
        
        # Filter out already classified if requested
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
            st.warning("⚠️ No pages available for classification with current settings.")
            return None
        
        # Store selected pages
        st.session_state['selected_pages'] = selected_pages
        
        return {
            'selected_pages': selected_pages,
            'selection_mode': selection_mode,
            'skip_classified': skip_classified,
            'batch_size': batch_size
        }
        
    except Exception as e:
        st.error(f"Error loading data source: {e}")
        return None
