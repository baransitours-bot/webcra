import streamlit as st
import pandas as pd
import json
import io
import sys
from pathlib import Path
from shared.database import Database

def render_results_tab():
    st.subheader("📊 Classification Results")
    
    # Migration Tool Section
    st.markdown("---")
    st.markdown("### 🔄 Legacy Data Migration")
    
    with st.expander("📦 Migrate Legacy Data to Flexible System", expanded=False):
        st.info("""
        **What this does:**
        - Migrates all data from legacy `visas` and `general_content` tables
        - Creates a bucket called **legacy_data_bucket**
        - Preserves all original data with legacy IDs
        - Creates classification types: `legacy_visa` and `legacy_general`
        - After successful migration, legacy tabs can be safely removed
        """)
        
        db = Database()

        # Check if legacy data exists (tables may have been dropped)
        try:
            legacy_visas = db.get_legacy_visa_count()
            legacy_general = db.get_legacy_general_content_count()
        except Exception:
            # Legacy tables don't exist or have been dropped
            legacy_visas = 0
            legacy_general = 0

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Legacy Visas", legacy_visas)
        with col2:
            st.metric("Legacy General Content", legacy_general)
        with col3:
            total_legacy = legacy_visas + legacy_general
            st.metric("Total to Migrate", total_legacy)
        
        # Check if already migrated
        try:
            existing_buckets = db.get_classification_buckets(limit=1000)
            legacy_bucket_exists = any(b.get('bucket_name') == 'legacy_data_bucket' for b in existing_buckets)
            
            if legacy_bucket_exists:
                st.warning("⚠️ **Legacy bucket already exists!** Migration may have already been completed.")
                
                # Show legacy bucket info
                for bucket in existing_buckets:
                    if bucket.get('bucket_name') == 'legacy_data_bucket':
                        st.info(f"**Bucket ID:** `{bucket['bucket_id']}`  \n"
                               f"**Items:** {bucket.get('items_extracted', 0)}  \n"
                               f"**Created:** {bucket.get('created_at', 'Unknown')}")
                        break
        except:
            legacy_bucket_exists = False
        
        st.markdown("---")
        
        if total_legacy == 0:
            st.success("✅ No legacy data to migrate!")
        else:
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("🚀 Start Migration", type="primary", width="stretch", disabled=legacy_bucket_exists):
                    with st.spinner("Migrating legacy data... This may take a few minutes..."):
                        try:
                            # Import and run migration
                            from scripts.migrate_legacy_data import run_migration
                            
                            # Create a log area
                            log_area = st.empty()
                            
                            # Capture output
                            old_stdout = sys.stdout
                            sys.stdout = buffer = io.StringIO()
                            
                            success = False
                            try:
                                success = run_migration()
                            finally:
                                output = buffer.getvalue()
                                sys.stdout = old_stdout
                            
                            # Show output
                            with st.expander("📋 Migration Log", expanded=True):
                                st.code(output)
                            
                            if success:
                                st.success("🎉 Migration completed successfully!")
                                st.balloons()
                                st.info("You can now view the migrated data in the **Flexible Data** tab by filtering for bucket: `legacy_data_bucket`")
                            else:
                                st.error("❌ Migration failed. Check the log above for details.")
                                
                        except Exception as e:
                            st.error(f"❌ Migration error: {e}")
                            import traceback
                            st.code(traceback.format_exc())
            
            with col2:
                if st.button("📖 View Migration Script", width="stretch"):
                    # Robust path finding
                    # Assuming this file is in pages/components/classifier/
                    # We need to go up to project root: ../../../
                    project_root = Path(__file__).parent.parent.parent.parent
                    script_path = project_root / "scripts" / "migrate_legacy_data.py"
                    
                    # Fallback if Path structure is different
                    if not script_path.exists():
                         # Try relative to current working directory
                         script_path = Path("scripts/migrate_legacy_data.py")
                         
                    if script_path.exists():
                        st.code(script_path.read_text(), language="python")
                    else:
                        st.error(f"Migration script not found at {script_path}")
    
    st.markdown("---")

    # Create sub-tabs for current run vs database view
    results_tab1, results_tab2 = st.tabs(["💾 Database View", "🔄 Current Run"])

    # TAB 3.1: Database View (All Classified Data)
    with results_tab1:
        st.markdown("### Classified Data Explorer")
        st.info("View data extracted using the flexible classification system. Legacy data migrated to this system is also visible here.")
        
        try:
            # Get classified data from database
            from services.classifier.repository import ClassifierRepository
            from services.classification_types.manager import ClassificationTypeManager
            
            classifier_repo = ClassifierRepository()
            type_manager = ClassificationTypeManager()
            
            # Get available types and buckets
            available_types = type_manager.get_all_types()
            type_options = ["All"] + [t.type_id for t in available_types]
            
            # Get available buckets
            all_buckets = classifier_repo.get_buckets(limit=100)
            bucket_options = ["All"] + [f"{b['bucket_name']} ({b['bucket_id'][:8]})" for b in all_buckets]
            bucket_id_map = {f"{b['bucket_name']} ({b['bucket_id'][:8]})": b['bucket_id'] for b in all_buckets}
            
            # Filters
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                selected_type_filter = st.selectbox(
                    "Filter by Type",
                    type_options,
                    key="flex_type_filter"
                )
            with col2:
                selected_bucket_filter = st.selectbox(
                    "Filter by Bucket",
                    bucket_options,
                    key="flex_bucket_filter"
                )
            with col3:
                country_filter_flex = st.text_input(
                    "Filter by Country",
                    placeholder="e.g., australia",
                    key="flex_country_filter"
                )
            with col4:
                limit_flex = st.number_input(
                    "Max Results",
                    min_value=10,
                    max_value=500,
                    value=100,
                    key="flex_limit"
                )
            
            # Fetch data
            classification_type_filter = None if selected_type_filter == "All" else selected_type_filter
            country_filter_value = country_filter_flex if country_filter_flex else None
            bucket_id_filter = None if selected_bucket_filter == "All" else bucket_id_map.get(selected_bucket_filter)
            
            classified_data = classifier_repo.get_classified_data(
                classification_type=classification_type_filter,
                country=country_filter_value,
                bucket_id=bucket_id_filter,
                limit=limit_flex
            )
            
            if not classified_data:
                st.warning("⚠️ No classified data found with current filters.")
            else:
                # Summary metrics
                mcol1, mcol2, mcol3, mcol4 = st.columns(4)
                with mcol1:
                    st.metric("Total Items", len(classified_data))
                with mcol2:
                    types_count = len(set(d.classification_type for d in classified_data))
                    st.metric("Types", types_count)
                with mcol3:
                    countries_flex = set(d.country for d in classified_data if d.country)
                    st.metric("Countries", len(countries_flex))
                with mcol4:
                    buckets_count = len(set(d.bucket_id for d in classified_data if d.bucket_id))
                    st.metric("Buckets", buckets_count)
                
                st.markdown("---")
                
                # Display data
                for item in classified_data:
                    # Create a descriptive title for the expander
                    bucket_display = f" [Bucket: {item.bucket_id[:8]}]" if item.bucket_id else ""
                    with st.expander(f"📄 {item.title[:60]}{bucket_display} ({item.classification_type})"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Type:** {item.classification_type}")
                            st.write(f"**Country:** {item.country or 'N/A'}")
                            st.write(f"**Template:** {item.schema_template_id}")
                            
                            # CRAWL LINEAGE: Show source page info
                            if item.source_page_id:
                                try:
                                    db = Database()
                                    source_page = db.get_page_by_id(item.source_page_id)
                                    if source_page:
                                        st.markdown(f"**🔗 Source Page:** [{source_page['title'][:40]}]({source_page['url']})")
                                        if source_page.get('session_id'):
                                            st.markdown(f"**📦 Crawl Session:** `{source_page['session_id'][:8]}`")
                                except:
                                    st.write(f"**Source Page ID:** {item.source_page_id}")
                        with col2:
                            st.write(f"**Bucket ID:** {item.bucket_id[:16] if item.bucket_id else 'N/A'}")
                            st.write(f"**Status:** {item.validation_status}")
                            st.write(f"**Version:** {item.version}")
                            if item.created_at:
                                st.write(f"**Created:** {item.created_at}")
                        
                        # Show data
                        st.markdown("**Extracted Data:**")
                        st.json(item.data)
                        
                        if item.validation_errors:
                            st.warning(f"**Validation Errors:** {item.validation_errors}")
                
                # Export
                st.markdown("---")
                export_data = json.dumps([
                    {
                        'id': d.id,
                        'title': d.title,
                        'classification_type': d.classification_type,
                        'country': d.country,
                        'data': d.data,
                        'validation_status': d.validation_status
                    }
                    for d in classified_data
                ], indent=2)
                st.download_button(
                    "📥 Download All Classified Data as JSON",
                    data=export_data,
                    file_name="classified_data_export.json",
                    mime="application/json",
                    key="flex_export_json_unified"
                )
                
        except Exception as e:
            st.error(f"Error loading classified data: {e}")
            import traceback
            st.code(traceback.format_exc())

    # TAB 3.2: Current Run Results
    with results_tab2:
        # NOTE: Using classification_results consistent with new tab_run.py
        # Also checking classifier_results for backward compat if any legacy code remains
        results = st.session_state.get('classification_results') or st.session_state.get('classifier_results')
        
        if results:
            # Summary metrics
            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                st.metric("Pages Processed", results['pages_processed'])
            with col2:
                items_count = results.get('items_extracted', 0)
                st.metric("Items Extracted", items_count)
            with col3:
                st.metric("Type", results.get('classification_type', 'N/A'))
            with col4:
                success_rate = (items_count / results['pages_processed'] * 100) if results['pages_processed'] > 0 else 0
                st.metric("Success Rate", f"{success_rate:.1f}%")
            with col5:
                st.metric("Model Used", results['model_used'].split('/')[-1][:15])

            st.markdown("---")

            # Show classification results
            st.markdown(f"### ✨ Classification Results (This Run)")
            st.info(f"**Type:** {results.get('classification_type')} | **Template:** {results.get('schema_template_id')} | **Bucket:** {results.get('bucket_id', 'N/A')}")
            
            flexible_data = results.get('flexible_data', [])
            
            if flexible_data:
                st.markdown(f"**Extracted {len(flexible_data)} items:**")
                
                for i, data in enumerate(flexible_data, 1):
                    title_val = data.get('title') or data.get('visa_type') or f'Item {i}'
                    # Handle case where title might be not string
                    title = str(title_val)[:80]
                    
                    with st.expander(f"{i}. {title}"):
                        st.json(data)
                
                # Export button
                st.markdown("---")
                export_data = json.dumps(flexible_data, indent=2)
                st.download_button(
                    "📥 Download Extracted Data as JSON",
                    data=export_data,
                    file_name=f"current_run_data_{results.get('classification_type', 'unknown')}.json",
                    mime="application/json",
                    key="run_export_json_flex_unified"
                )
            else:
                st.warning("⚠️ No data was extracted in this run.")

            st.markdown("---")
            st.info("""
            **💡 Tip:** Switch to the **Database View** tab to see ALL classified data, not just this run.
            """)

        else:
            st.info("ℹ️ No results yet. Run the classifier in the **Run** tab first.")
