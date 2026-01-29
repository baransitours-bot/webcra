"""
Crawler Results Tab Component - Enhanced with Database View
"""

import streamlit as st
import json
import pandas as pd
from shared.database import Database

class ResultsTab:
    """Handles results display with database view"""

    @staticmethod
    def _render_sessions_view():
        """Render the sessions overview tab"""
        st.markdown("### 📦 Crawl Sessions")
        st.info("Sessions group crawl runs together, allowing you to track data lineage and select specific runs for classification.")

        db = Database()
        
        # Get all sessions
        sessions = db.get_sessions(limit=50)
        
        if not sessions:
            st.warning("No crawl sessions found. Run the crawler to create your first session.")
            return

        # Summary metrics across sessions
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Active Sessions", len(sessions))
        with col2:
            successful = len([s for s in sessions if s['status'] == 'completed'])
            st.metric("Successful Runs", successful)
        with col3:
            total_pages = sum(s['pages_count'] for s in sessions)
            st.metric("Total Pages in Sessions", total_pages)

        # Display sessions in a table or list
        st.markdown("---")
        
        # Format for dataframe
        session_data = []
        for s in sessions:
            # Handle started_at - could be datetime or string
            start_at = s.get('started_at', 'N/A')
            if hasattr(start_at, 'strftime'):
                start_str = start_at.strftime('%Y-%m-%d %H:%M')
            elif isinstance(start_at, str):
                start_str = start_at[:16].replace('T', ' ')
            else:
                start_str = 'N/A'
                
            status_icon = "✅" if s['status'] == 'completed' else "⏳" if s['status'] == 'running' else "❌"
            
            # Use columns as defined in crawl_sessions table: session_name, session_id, started_at
            session_data.append({
                'Status': f"{status_icon} {s['status'].title()}",
                'Name': s['session_name'],
                'Date': start_str,
                'Pages': s.get('pages_count', s.get('pages_crawled', 0)),
                'ID': s['session_id'][:8] + '...' if s.get('session_id') else 'N/A',
                'Raw ID': s.get('session_id', 'N/A')
            })

        df = pd.DataFrame(session_data)
        
        # Custom display with selection
        st.markdown("#### Recent Sessions")
        
        # Use a data editor or dataframe for overview
        st.dataframe(
            df[['Status', 'Name', 'Date', 'Pages', 'ID']], 
            width="stretch",
            hide_index=True
        )

        st.markdown("---")
        st.markdown("#### 🔍 Session Details")
        
        # Session selector for details
        session_options = {f"{s['session_name']} ({str(s.get('started_at', 'N/A'))[:10]})": s['session_id'] for s in sessions}
        selected_session_label = st.selectbox("Select a session to view pages:", options=list(session_options.keys()))
        selected_session_id = session_options[selected_session_label]
        
        if selected_session_id:
            session = next(s for s in sessions if s['session_id'] == selected_session_id)
            
            # Show session stats
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write(f"**Full ID:** `{session['session_id']}`")
                st.write(f"**Status:** {session['status'].upper()}")
            with col2:
                st.write(f"**Started:** {session['started_at']}")
                st.write(f"**Pages Count:** {session.get('pages_count', session.get('pages_crawled', 0))}")
            with col3:
                # Add a button to delete session (optional, but keep it for now)
                if st.button("🗑️ Delete Session Data", key=f"del_{session['session_id']}"):
                    st.warning("Session deletion not implemented yet in UI. Use SQL to clean up if needed.")

            # Show pages in this session
            pages = db.get_pages_by_session(selected_session_id)
            if pages:
                st.markdown(f"**Showing {len(pages)} pages in this session**")
                
                # Format pages for display
                page_data = []
                for p in pages:
                    page_data.append({
                        'Country': p['country'].title(),
                        'Title': p['title'][:50],
                        'URL': p['url'][:50] + '...',
                        'Size': f"{len(p.get('content', ''))} chars"
                    })
                st.dataframe(pd.DataFrame(page_data), width="stretch")
            else:
                st.info("No pages found for this session.")

    @staticmethod
    def render():
        """Render results tab with sub-tabs"""
        st.subheader("📊 Crawling Results")

        # Create sub-tabs for sessions, database view, and current run
        results_tab0, results_tab1, results_tab2 = st.tabs(["📦 Sessions", "💾 Database View", "🔄 Current Run"])

        # TAB 0: Sessions View
        with results_tab0:
            ResultsTab._render_sessions_view()

        # TAB 1: Database View (All Crawled Pages)
        with results_tab1:
            st.markdown("### All Crawled Pages in Database")

            db = Database()
            pages = db.get_latest_pages()

            if not pages:
                st.warning("⚠️ No pages crawled yet. Run the crawler first.")
            else:
                # Summary metrics
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Pages", len(pages))
                with col2:
                    countries = set(p['country'] for p in pages)
                    st.metric("Countries", len(countries))
                with col3:
                    total_content = sum(len(p.get('content', '')) for p in pages)
                    st.metric("Total Content", f"{total_content // 1000}K chars")
                with col4:
                    # Check how many are unclassified
                    unclassified = len(db.get_unclassified_pages())
                    st.metric("Unclassified", unclassified)

                st.markdown("---")

                # Filters
                col1, col2, col3 = st.columns(3)
                with col1:
                    country_filter = st.selectbox(
                        "Filter by Country",
                        ["All"] + sorted(list(countries)),
                        key="db_country_filter_crawler"
                    )
                with col2:
                    search_term = st.text_input("Search Title/URL", "", key="db_search_crawler")
                with col3:
                    classification_filter = st.selectbox(
                        "Classification Status",
                        ["All", "Classified", "Unclassified"],
                        key="classification_filter"
                    )

                # Apply filters
                filtered_pages = pages
                if country_filter != "All":
                    filtered_pages = [p for p in filtered_pages if p['country'] == country_filter]
                if search_term:
                    filtered_pages = [p for p in filtered_pages if
                                     search_term.lower() in p['title'].lower() or
                                     search_term.lower() in p['url'].lower()]

                # Classification filter
                if classification_filter == "Classified":
                    # Get URLs of classified pages
                    visas = db.get_visas()
                    classified_urls = set()
                    for visa in visas:
                        if visa.source_urls:
                            classified_urls.update(visa.source_urls)
                    filtered_pages = [p for p in filtered_pages if p['url'] in classified_urls]
                elif classification_filter == "Unclassified":
                    visas = db.get_visas()
                    classified_urls = set()
                    for visa in visas:
                        if visa.source_urls:
                            classified_urls.update(visa.source_urls)
                    filtered_pages = [p for p in filtered_pages if p['url'] not in classified_urls]

                st.markdown(f"**Showing {len(filtered_pages)} of {len(pages)} pages**")

                # Display options
                view_mode = st.radio("View Mode", ["Table", "Cards"], horizontal=True, key="db_view_mode_crawler")

                if view_mode == "Table":
                    # Create DataFrame for table view
                    table_data = []
                    for page in filtered_pages:
                        # Handle crawled_at - could be datetime object or string
                        crawled_at = page.get('crawled_at', 'N/A')
                        if hasattr(crawled_at, 'strftime'):
                            # It's a datetime object
                            crawled_str = crawled_at.strftime('%Y-%m-%d')
                        elif isinstance(crawled_at, str):
                            # It's a string, just take first 10 chars
                            crawled_str = crawled_at[:10]
                        else:
                            crawled_str = 'N/A'
                        
                        table_data.append({
                            'Country': page['country'].title(),
                            'Title': page['title'][:60] + '...' if len(page['title']) > 60 else page['title'],
                            'URL': page['url'][:50] + '...' if len(page['url']) > 50 else page['url'],
                            'Session': page.get('session_id', 'None')[:8] if page.get('session_id') else 'N/A',
                            'Content Size': f"{len(page.get('content', ''))} chars",
                            'Crawled': crawled_str,
                            'Version': page.get('version', 1)
                        })

                    if table_data:
                        df = pd.DataFrame(table_data)
                        st.dataframe(df, width="stretch", height=400)

                        # Export
                        csv = df.to_csv(index=False)
                        st.download_button(
                            "📥 Download Table as CSV",
                            data=csv,
                            file_name="crawled_pages.csv",
                            mime="text/csv"
                        )

                else:  # Cards view
                    # Card view with pagination
                    items_per_page = 10
                    total_pages_paginated = (len(filtered_pages) + items_per_page - 1) // items_per_page

                    page_num = st.number_input("Page", min_value=1, max_value=max(1, total_pages_paginated), value=1, key="db_page_crawler")
                    start_idx = (page_num - 1) * items_per_page
                    end_idx = start_idx + items_per_page
                    page_items = filtered_pages[start_idx:end_idx]

                    for page in page_items:
                        # Check if classified
                        visas = db.get_visas()
                        is_classified = False
                        for visa in visas:
                            if page['url'] in visa.source_urls:
                                is_classified = True
                                break

                        status_icon = "✅" if is_classified else "⏳"

                        with st.expander(f"{status_icon} {page['country'].title()} - {page['title'][:60]}"):
                            col1, col2 = st.columns(2)
                            with col1:
                                st.write(f"**URL:** {page['url']}")
                                st.write(f"**Crawled:** {page.get('crawled_at', 'N/A')[:10]}")
                                st.write(f"**Version:** {page.get('version', 1)}")
                            with col2:
                                st.write(f"**Content Size:** {len(page.get('content', ''))} chars")
                                st.write(f"**Status:** {'Classified' if is_classified else 'Unclassified'}")

                            # Show content preview
                            if st.checkbox(f"Show Content Preview", key=f"preview_{page.get('id', page['url'])}"):
                                content = page.get('content', '')
                                preview = content[:500] + "..." if len(content) > 500 else content
                                st.text_area("Content", preview, height=150, key=f"content_{page.get('id', page['url'])}")

                    st.caption(f"Page {page_num} of {total_pages_paginated}")

                # Export all filtered data
                st.markdown("---")
                export_data = json.dumps(filtered_pages, indent=2, default=str)
                st.download_button(
                    "📥 Download All Filtered Pages as JSON",
                    data=export_data,
                    file_name="crawled_pages_all.json",
                    mime="application/json",
                    key="db_export_json_crawler"
                )

        # TAB 2: Current Run Results
        with results_tab2:
            if 'crawler_results' not in st.session_state:
                st.info("ℹ️ No results yet. Run the crawler in the **Run** tab first.")
                return

            results = st.session_state['crawler_results']

            # Summary metrics
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Pages Crawled", results.get('pages_crawled', 0))

            with col2:
                st.metric("Countries", len(results.get('countries', [])))

            with col3:
                st.metric("Status", results.get('status', 'unknown').title())

            with col4:
                # Get database stats
                db = Database()
                stats = db.get_stats()
                st.metric("Total in DB", stats.get('pages_crawled', 0))

            st.markdown("---")

            # Countries processed
            st.markdown("### Countries Processed This Run")
            st.write(", ".join(results.get('countries', [])))

            st.markdown("---")

            # Export this run
            st.markdown("### 📥 Export This Run")

            export_data = json.dumps(results.get('results', []), indent=2)

            st.download_button(
                "📥 Download This Run as JSON",
                data=export_data,
                file_name="crawler_results_run.json",
                mime="application/json",
                key="run_export_json_crawler"
            )

            st.markdown("---")

            # Next steps
            st.info("""
            **💡 Tip:** Switch to the **Database View** tab to see ALL crawled pages, not just this run.

            **Next Steps:**
            1. Run **Classifier** to extract structured visa data
            2. View results in Classifier → Results → Database View
            """)
