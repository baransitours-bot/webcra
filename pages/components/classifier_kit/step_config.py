import streamlit as st
import uuid
from datetime import datetime
from services.classification_types.manager import ClassificationTypeManager
from services.schema_templates.manager import SchemaTemplateManager
from shared.service_config import get_service_config
from shared.database import Database

def render_config_steps(step1_config):
    """
    Render Steps 2-4: Type, Bucket, LLM Configuration
    step1_config: dict containing selection_mode, skip_classified, batch_size, selected_pages
    """
    if not step1_config:
        st.warning("Please complete Step 1 first.")
        return

    # Unpack step 1 config
    selection_mode = step1_config.get('selection_mode')
    skip_classified = step1_config.get('skip_classified')
    batch_size = step1_config.get('batch_size')
    selected_pages = step1_config.get('selected_pages', [])

    # ============ STEP 2: CLASSIFICATION TYPE & TEMPLATE ============
    st.markdown("### 2️⃣ Classification Type & Template")
    
    try:
        db = Database()
        type_manager = ClassificationTypeManager()
        template_manager = SchemaTemplateManager()
        
        all_types = type_manager.get_all_types()
        all_templates = template_manager.get_all_templates()
        
        if not all_types:
            st.error("⚠️ No classification types available! Please create classification types first.")
            st.stop()
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Classification type selection
            type_options = {t.type_id: f"{t.icon or '📋'} {t.type_name}" for t in all_types}
            selected_type_id = st.selectbox(
                "Classification Type",
                options=list(type_options.keys()),
                format_func=lambda x: type_options[x],
                help="Select what kind of data to extract"
            )
            
            selected_type = next((t for t in all_types if t.type_id == selected_type_id), None)
            if selected_type:
                st.caption(f"📝 {selected_type.description}")
        
        with col2:
            # Schema template selection (filtered by type)
            type_templates = [t for t in all_templates if t.classification_type == selected_type_id]
            
            if type_templates:
                template_options = {t.template_id: f"{t.template_name} (v{t.version})" for t in type_templates}
                
                # Use default template if available
                default_template_id = selected_type.default_template_id if selected_type else None
                default_index = 0
                if default_template_id and default_template_id in template_options:
                    default_index = list(template_options.keys()).index(default_template_id)
                
                selected_template_id = st.selectbox(
                    "Schema Template",
                    options=list(template_options.keys()),
                    format_func=lambda x: template_options[x],
                    index=default_index,
                    help="Select the extraction schema template"
                )
                
                selected_template = next((t for t in type_templates if t.template_id == selected_template_id), None)
                if selected_template:
                    st.caption(f"📋 {selected_template.description}")
            else:
                st.error(f"⚠️ No templates available for '{selected_type.type_name}'. Please create a template first.")
                st.stop()
        
        # Show template preview
        if selected_template:
            with st.expander("🔍 Template Fields Preview"):
                if selected_template.schema_definition:
                    for field, config in selected_template.schema_definition.items():
                        if isinstance(config, dict):
                            field_type = config.get('type', 'string')
                            required = "🔴" if config.get('required') else "⚪"
                            desc = config.get('description', '')
                            st.write(f"{required} **{field}** ({field_type}): {desc}")
                        else:
                            st.write(f"⚪ **{field}**: {config}")
                else:
                    st.info("No fields defined in template")
    
    except Exception as e:
        st.error(f"Error loading classification types: {e}")
        st.stop()
    
    # ============ STEP 3: BUCKET CONFIGURATION ============
    st.markdown("### 3️⃣ Bucket Configuration")
    
    # Auto-generate bucket name only if not already set or if switching types (optional, strictly following original logic)
    # Original logic: if 'bucket_name_input' not in st.session_state: ...
    # But since we're refactoring, let's keep it close.
    if 'bucket_name_input' not in st.session_state:
        st.session_state.bucket_name_input = f"{selected_type.type_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    col1, col2 = st.columns(2)
    with col1:
        bucket_name = st.text_input(
            "Bucket Name",
            value=st.session_state.bucket_name_input,
            key="bucket_name_field",
            help="Name for this classification batch. Edit and press Enter to save."
        )
        # Update session state when user changes the name
        if bucket_name != st.session_state.bucket_name_input:
            st.session_state.bucket_name_input = bucket_name
    
    with col2:
        # Show bucket ID that will be generated
        # We need a new bucket ID every time or persist?
        # Original code: bucket_id = str(uuid.uuid4())[:8] inside render loop
        # This implies it changes on every rerun unless frozen.
        # But wait, original code was inside a tab render.
        bucket_id = str(uuid.uuid4())[:8]
        st.text_input(
            "Bucket ID (Auto-generated)",
            value=bucket_id,
            disabled=True,
            help="Unique identifier for this classification batch"
        )
    
    # ============ STEP 4: LLM CONFIGURATION ============
    st.markdown("### 4️⃣ LLM Configuration")
    
    # Load global defaults
    config_loader = get_service_config()
    global_llm_config = config_loader.get_classifier_config()['llm']
    
    col1, col2 = st.columns(2)
    
    with col1:
        llm_provider = st.selectbox(
            "LLM Provider",
            ["openrouter", "openai"],
            index=0 if global_llm_config.get('provider', 'openrouter') == 'openrouter' else 1,
            help="OpenRouter offers FREE models"
        )
    
    with col2:
        # Get predefined models
        if llm_provider == "openrouter":
            predefined_models = [
                "google/gemini-2.0-flash-001:free",
                "meta-llama/llama-3.2-3b-instruct:free",
                "anthropic/claude-3.5-sonnet",
                "openai/gpt-4o-mini"
            ]
        else:
            predefined_models = ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo"]
        
        # Get custom models from database
        custom_models = db.get_custom_llm_models(provider=llm_provider)
        custom_model_ids = [m['model_id'] for m in custom_models]
        
        # Combine predefined and custom models
        model_options = predefined_models + custom_model_ids
        
        # Try to use global default
        default_model = global_llm_config.get('model', model_options[0])
        default_index = 0
        if default_model in model_options:
            default_index = model_options.index(default_model)
        
        model = st.selectbox(
            "Model",
            model_options,
            index=default_index,
            help="Select LLM model for extraction"
        )
    
    # Custom model management
    st.markdown("**➕ Add Custom Model**")
    col1, col2, col3 = st.columns([3, 1, 1])
    
    with col1:
        new_model_id = st.text_input(
            "Model ID",
            placeholder=f"e.g., {'google/gemini-pro' if llm_provider == 'openrouter' else 'gpt-4-turbo-preview'}",
            help=f"Enter the full model ID for {llm_provider.upper()}",
            key="new_model_input"
        )
    
    with col2:
        if st.button("➕ Add Model", width="stretch"):
            if new_model_id and new_model_id.strip():
                try:
                    db.add_custom_llm_model(llm_provider, new_model_id.strip())
                    st.success(f"✅ Added: {new_model_id}")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Error: {e}")
            else:
                st.warning("⚠️ Please enter a model ID")
    
    with col3:
        if st.button("🗑️ Remove", width="stretch", disabled=model in predefined_models):
            if model not in predefined_models:
                try:
                    db.remove_custom_llm_model(llm_provider, model)
                    st.success(f"✅ Removed: {model}")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Error: {e}")
    
    if custom_model_ids:
        with st.expander(f"📋 Custom Models ({len(custom_model_ids)})"):
            for custom_model in custom_model_ids:
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.text(f"• {custom_model}")
                with col2:
                    if st.button("🗑️", key=f"remove_{custom_model}", help=f"Remove {custom_model}"):
                        db.remove_custom_llm_model(llm_provider, custom_model)
                        st.success(f"Removed {custom_model}")
                        st.rerun()
    
    # API Key (optional)
    api_key = st.text_input(
        f"{llm_provider.upper()} API Key (optional)",
        type="password",
        help="Leave empty to use .env file"
    )
    
    # Store configuration
    st.session_state['classification_config'] = {
        'selected_pages': selected_pages,
        'selection_mode': selection_mode,
        'skip_classified': skip_classified,
        'batch_size': batch_size,
        'classification_type': selected_type_id,
        'template_id': selected_template_id,
        'bucket_name': bucket_name,
        'bucket_id': bucket_id,
        'llm_provider': llm_provider,
        'model': model,
        'api_key': api_key
    }
    
    # ============ CONFIGURATION SUMMARY ============
    st.markdown("### 📋 Configuration Summary")
    
    config_summary = f"""
    **Data Source:** {len(selected_pages)} pages selected via {selection_mode}
    **Classification:** {selected_type.type_name} using template '{selected_template.template_name}'
    **Bucket:** {bucket_name} ({bucket_id})
    **LLM:** {llm_provider.upper()} - {model}
    **Options:** {'Skip classified' if skip_classified else 'Re-classify all'}, batch size {batch_size}
    """
    st.info(config_summary)
    
    if len(selected_pages) > 0:
        st.success("✅ Configuration complete! Go to **▶️ Run** tab to start classification.")
    else:
        st.warning("⚠️ Please select pages to classify first.")
