import streamlit as st
import time
import os
import traceback
from datetime import datetime
from shared.database import Database
from shared.config_manager import get_config
from shared.service_config import get_service_config
from services.classifier.repository import ClassifierRepository
from services.classifier.engine import ClassifierEngine

def render_run_tab():
    st.subheader("▶️ Start Classification")

    # Check if configuration is ready
    if 'classification_config' not in st.session_state:
        st.warning("⚠️ Please configure classification settings in the **Configuration** tab first.")
        return # Use return instead of stop to allow outer loop to continue if needed, but here it stops rendering this tab content
    
    config = st.session_state['classification_config']
    
    # Validate configuration
    required_fields = ['selected_pages', 'classification_type', 'template_id', 'bucket_name']
    missing_fields = [field for field in required_fields if not config.get(field)]
    
    if missing_fields:
        st.error(f"❌ Missing configuration: {', '.join(missing_fields)}. Please complete configuration first.")
        return
    
    # Show configuration summary
    st.markdown("#### 📋 Ready to Start")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Pages Selected", len(config['selected_pages']))
    with col2:
        st.metric("Classification Type", config['classification_type'])
    with col3:
        st.metric("Bucket", config['bucket_name'])
    
    # Show detailed summary
    with st.expander("📊 Detailed Configuration", expanded=False):
        st.write(f"**Bucket ID:** {config['bucket_id']}")
        st.write(f"**Template:** {config['template_id']}")
        st.write(f"**LLM:** {config['llm_provider'].upper()} - {config['model']}")
        st.write(f"**Batch Size:** {config['batch_size']}")
        st.write(f"**Skip Classified:** {'Yes' if config['skip_classified'] else 'No'}")
        st.write(f"**Selection Mode:** {config['selection_mode']}")
    
    final_pages = []
    # Check data validity
    try:
        db = Database()
        
        # Verify pages still exist
        # Handle both object and dict representation if necessary
        page_ids = [p.id if hasattr(p, 'id') else p.get('id') for p in config['selected_pages']]
        existing_pages_dict = db.get_latest_pages()
        existing_ids = set(p['id'] for p in existing_pages_dict)
        
        valid_pages = [p for p in config['selected_pages'] if (p.id if hasattr(p, 'id') else p.get('id')) in existing_ids]
        
        if not valid_pages:
            st.error("❌ No valid pages found. Please reconfigure data source.")
            return
            
        if len(valid_pages) != len(config['selected_pages']):
            removed_count = len(config['selected_pages']) - len(valid_pages)
            st.warning(f"⚠️ {removed_count} pages no longer exist. Proceeding with {len(valid_pages)} pages.")
            config['selected_pages'] = valid_pages # Update config with valid pages
    
        # Final check for classified pages if skip is enabled
        if config['skip_classified']:
            try:
                classified_data = db.get_classified_data()
                classified_page_ids = set(d.get('source_page_id') for d in classified_data if d.get('source_page_id'))
                
                unclassified_pages = [p for p in valid_pages if (p.id if hasattr(p, 'id') else p.get('id')) not in classified_page_ids]
                
                if not unclassified_pages:
                    st.warning("⚠️ All selected pages are already classified. Change 'Skip Classified' setting or select different pages.")
                    return
                
                if len(unclassified_pages) != len(valid_pages):
                    classified_count = len(valid_pages) - len(unclassified_pages)
                    st.info(f"ℹ️ Skipping {classified_count} already classified pages. Processing {len(unclassified_pages)} unclassified pages.")
                    final_pages = unclassified_pages
                else:
                    final_pages = valid_pages
            except Exception as e:
                st.warning(f"Could not check classification status: {e}. Proceeding with all selected pages.")
                final_pages = valid_pages
        else:
            final_pages = valid_pages

    except Exception as e:
        st.error(f"❌ Error validating data: {e}")
        return
    
    st.success(f"✅ Ready to classify {len(final_pages)} pages into bucket '{config['bucket_name']}'")
    
    # Start classification button
    st.markdown("---")
    
    if st.button("🚀 Start Classification", type="primary", width="stretch"):
        
        # Progress container
        progress_container = st.container()
        
        with progress_container:
            st.markdown("### 🔄 Classification in Progress...")
            
            # Progress tracking
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Live stats
            stats_container = st.container()
            with stats_container:
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    processed_metric = st.empty()
                with col2:
                    extracted_metric = st.empty()
                with col3:
                    errors_metric = st.empty()
                with col4:
                    success_rate_metric = st.empty()
            
            # Logs
            log_container = st.expander("📋 Live Logs", expanded=True)
            with log_container:
                log_area = st.empty()
            
            # Initialize tracking
            logs = []
            extracted_items = []
            error_count = [0]  # Use list to allow modification in nested functions
            pages_processed = [0]  # Use list to allow modification in nested functions
            
            try:
                # Set API key if provided
                if config['api_key']:
                    if config['llm_provider'] == 'openrouter':
                        os.environ['OPENROUTER_API_KEY'] = config['api_key']
                    else:
                        os.environ['OPENAI_API_KEY'] = config['api_key']
                
                # Override ConfigManager settings
                cfg_manager = get_config()
                cfg_manager.set('llm.provider', config['llm_provider'])
                cfg_manager.set('llm.model', config['model'])
                
                # Initialize classification engine
                service_config = get_service_config()
                classifier_config = service_config.get_classifier_config()
                repository = ClassifierRepository()
                
                # IMPORTANT: engine initialization might need checks
                engine = ClassifierEngine(classifier_config, repository)
                
                logs.append(f"[INFO] Starting classification at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                logs.append(f"[INFO] Bucket: {config['bucket_name']} ({config['bucket_id']})")
                logs.append(f"[INFO] Type: {config['classification_type']}")
                logs.append(f"[INFO] Template: {config['template_id']}")
                logs.append(f"[INFO] LLM: {config['llm_provider']} - {config['model']}")
                logs.append(f"[INFO] Pages to process: {len(final_pages)}")
                log_area.code('\\n'.join(logs))
                
                # Define callbacks
                def on_progress(current, total, page_title):
                    pages_processed[0] = current
                    
                    logs.append(f"[{current}/{total}] Processing: {page_title[:50]}...")
                    log_area.code('\\n'.join(logs[-20:]))  # Show last 20 logs
                    
                    # Update progress
                    progress = current / total if total > 0 else 0
                    progress_bar.progress(max(0.05, progress))
                    status_text.text(f"Processing page {current} of {total}...")
                    
                    # Update metrics
                    processed_metric.metric("Pages Processed", current)
                    extracted_metric.metric("Items Extracted", len(extracted_items))
                    errors_metric.metric("Errors", error_count[0])
                    if current > 0:
                        success_rate = (len(extracted_items) / current) * 100
                        success_rate_metric.metric("Success Rate", f"{success_rate:.1f}%")
                
                def on_item_extracted(data):
                    extracted_items.append(data)
                    
                    # Get a good title for the item
                    title = "Unknown"
                    if isinstance(data, dict):
                        for key in ['name', 'title', 'visa_type', 'summary']:
                            if key in data and data[key]:
                                title = str(data[key])[:40]
                                break
                    
                    logs.append(f"[SUCCESS] ✅ Extracted: {title}")
                    log_area.code('\\n'.join(logs[-20:]))
                    
                    # Update metrics
                    extracted_metric.metric("Items Extracted", len(extracted_items))
                    if pages_processed[0] > 0:
                        success_rate = (len(extracted_items) / pages_processed[0]) * 100
                        success_rate_metric.metric("Success Rate", f"{success_rate:.1f}%")
                
                # Run flexible classification
                result = engine.classify_pages_flexible(
                    pages=final_pages,
                    classification_type=config['classification_type'],
                    schema_template_id=config['template_id'],
                    bucket_name=config['bucket_name'],
                    on_progress=on_progress,
                    on_item_extracted=on_item_extracted,
                    use_parallel=True
                )
                
                # Completion
                progress_bar.progress(1.0)
                status_text.text("✅ Classification completed!")
                
                logs.append("\\n" + "="*50)
                logs.append("[COMPLETED] Classification finished!")
                logs.append(f"[STATS] Pages processed: {result['pages_processed']}")
                logs.append(f"[STATS] Items extracted: {result['items_extracted']}")
                logs.append(f"[STATS] Errors: {result['errors']}")
                logs.append(f"[STATS] Bucket ID: {result.get('bucket_id', 'Unknown')}")
                
                if result['pages_processed'] > 0:
                    success_rate = (result['items_extracted'] / result['pages_processed']) * 100
                    logs.append(f"[STATS] Success rate: {success_rate:.1f}%")
                
                log_area.code('\\n'.join(logs))
                
                # Final metrics update
                processed_metric.metric("Pages Processed", result['pages_processed'])
                extracted_metric.metric("Items Extracted", result['items_extracted'])
                errors_metric.metric("Errors", result['errors'])
                if result['pages_processed'] > 0:
                    success_rate = (result['items_extracted'] / result['pages_processed']) * 100
                    success_rate_metric.metric("Success Rate", f"{success_rate:.1f}%")
                
                # Success message
                st.success(f"🎉 Classification completed! Extracted {result['items_extracted']} items from {result['pages_processed']} pages into bucket '{config['bucket_name']}'")
                
                # Store results for Results tab
                st.session_state['classification_results'] = {
                    'status': 'completed',
                    'bucket_id': result.get('bucket_id'),
                    'bucket_name': config['bucket_name'],
                    'classification_type': config['classification_type'],
                    'template_id': config['template_id'],
                    'pages_processed': result['pages_processed'],
                    'items_extracted': result['items_extracted'],
                    'errors': result['errors'],
                    'success_rate': success_rate if result['pages_processed'] > 0 else 0,
                    'model_used': config['model'],
                    'completed_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'mode': 'flexible', # Explicitly set mode
                    'flexible_data': extracted_items # Store data for immediate display if needed, though usually results only stores summary. But Tab 3 uses it.
                }
                # Check line 1403: flexible_data = results.get('flexible_data', [])
                
                # Action buttons
                st.markdown("### 🎯 Next Steps")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button("📊 View Results", width="stretch"):
                        st.info("Go to the **📊 Results** tab to see detailed results.")
                
                with col2:
                    if st.button("🔍 Review in Data Viewer", width="stretch"):
                        st.info("Go to **🔍 Data Reviewer** → **📦 Buckets** tab to review this classification batch.")
                
                with col3:
                    if st.button("🔄 Run Another Classification", width="stretch"):
                        # Clear current config to start fresh
                        if 'classification_config' in st.session_state:
                            del st.session_state['classification_config']
                        if 'selected_pages' in st.session_state:
                            del st.session_state['selected_pages']
                        st.success("Configuration cleared. Go to **Configuration** tab to set up a new classification.")
                
            except Exception as e:
                st.error(f"❌ Classification failed: {str(e)}")
                logs.append(f"[FATAL] Classification failed: {str(e)}")
                log_area.code('\\n'.join(logs))
                
                # Store error in results
                st.session_state['classification_results'] = {
                    'status': 'failed',
                    'error': str(e),
                    'pages_processed': pages_processed[0],
                    'items_extracted': len(extracted_items),
                    'errors': error_count[0] + 1,
                    'completed_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
                
                # Show detailed error in debug mode
                st.code(traceback.format_exc())
