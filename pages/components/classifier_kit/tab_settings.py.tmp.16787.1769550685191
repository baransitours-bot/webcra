"""
Classifier Settings Tab Component
Consolidated settings for classifier: schema presets, prompts, types, and advanced settings
"""
import streamlit as st
import json
from shared.config_manager import ConfigManager
from shared.database import Database
import shared.extraction_schema as extraction_schema


def render_settings_tab():
    """Render the classifier settings tab with sub-tabs"""

    sub_tabs = st.tabs([
        "📋 Schema Presets",
        "📐 Types & Templates",
        "📝 Prompts",
        "🔧 Advanced"
    ])

    with sub_tabs[0]:
        render_schema_presets()

    with sub_tabs[1]:
        render_classification_types()

    with sub_tabs[2]:
        render_prompt_templates()

    with sub_tabs[3]:
        render_advanced_settings()


def render_schema_presets():
    """Render schema presets configuration"""
    st.markdown("### Extraction Schema Presets")

    st.info("""
    **What are schema presets?**
    Schema presets define what fields the LLM should extract from visa pages. Choose based on your needs:
    - **Basic**: Essential info only (fast, low cost)
    - **Standard**: Balanced extraction (recommended)
    - **Comprehensive**: Extract all available info (slower, higher cost)
    """)

    # Show available presets
    for preset_name, preset_data in extraction_schema.SCHEMA_PRESETS.items():
        with st.expander(f"📦 {preset_data['name']} Preset", expanded=(preset_name == "standard")):
            st.markdown(f"**Description:** {preset_data['description']}")

            fields = preset_data['fields']
            enabled_fields = []

            for field_name, field_config in fields.items():
                if field_config.get('enabled', False):
                    if 'subfields' in field_config:
                        subfields = [sf for sf, enabled in field_config['subfields'].items() if enabled]
                        enabled_fields.append(f"  - **{field_name}**: {', '.join(subfields)}")
                    else:
                        enabled_fields.append(f"  - **{field_name}**")

            if enabled_fields:
                st.markdown("**Enabled Fields:**")
                for field in enabled_fields:
                    st.markdown(field)

            if st.checkbox(f"Show Full Schema JSON", key=f"show_json_{preset_name}"):
                st.json(preset_data)

    st.markdown("---")

    # Current default and change option
    config_mgr = ConfigManager()
    current_default = extraction_schema.get_default_schema()
    st.success(f"**Current Default:** {extraction_schema.SCHEMA_PRESETS[current_default]['name']} preset")

    preset_options = list(extraction_schema.SCHEMA_PRESETS.keys())
    try:
        default_idx = preset_options.index(current_default)
    except ValueError:
        default_idx = 0

    selected_new_default = st.selectbox(
        "Select New Default Preset",
        options=preset_options,
        format_func=lambda x: extraction_schema.SCHEMA_PRESETS[x]['name'],
        index=default_idx,
        key="settings_default_preset"
    )

    if st.button("💾 Save Default Preset", key="save_default_preset"):
        config_mgr.set('classifier.default_preset', selected_new_default)
        st.success(f"Default preset updated to: **{extraction_schema.SCHEMA_PRESETS[selected_new_default]['name']}**")
        st.rerun()


def render_classification_types():
    """Render classification types and templates management"""
    st.markdown("### Classification Types & Templates")

    try:
        from services.classification_types.manager import ClassificationTypeManager
        from services.schema_templates.manager import SchemaTemplateManager

        type_manager = ClassificationTypeManager()
        template_manager = SchemaTemplateManager()
    except Exception as e:
        st.error(f"Error loading managers: {e}")
        st.info("Run migration: `python scripts/migrate_to_flexible_classification.py`")
        return

    type_tabs = st.tabs(["📊 Types", "📐 Templates", "➕ Create"])

    # Types tab
    with type_tabs[0]:
        try:
            types = type_manager.get_all_types(active_only=False)
            if not types:
                st.info("No classification types found. Run the migration script.")
            else:
                for t in types:
                    with st.expander(f"{t.icon} {t.type_name} ({t.type_id})", expanded=False):
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.markdown(f"**Description:** {t.description or 'No description'}")
                            st.markdown(f"**Default Template:** `{t.default_template_id or 'None'}`")
                            st.markdown(f"**Status:** {'✅ Active' if t.is_active else '❌ Inactive'}")
                        with col2:
                            if not t.is_system and t.is_active:
                                if st.button("Deactivate", key=f"deact_type_{t.type_id}"):
                                    type_manager.update_type(t.type_id, is_active=False)
                                    st.rerun()
        except Exception as e:
            st.error(f"Error loading types: {e}")

    # Templates tab
    with type_tabs[1]:
        try:
            templates = template_manager.get_all_templates(active_only=False)
            if not templates:
                st.info("No schema templates found.")
            else:
                for tmpl in templates:
                    with st.expander(f"📐 {tmpl.template_name} (v{tmpl.version})", expanded=False):
                        st.markdown(f"**ID:** `{tmpl.template_id}`")
                        st.markdown(f"**Type:** {tmpl.classification_type}")
                        st.markdown(f"**Status:** {'✅ Active' if tmpl.is_active else '❌ Inactive'}")
                        st.json(tmpl.schema_definition)
        except Exception as e:
            st.error(f"Error loading templates: {e}")

    # Create tab
    with type_tabs[2]:
        st.markdown("#### Create New Type")
        with st.form("create_type_settings"):
            type_id = st.text_input("Type ID", placeholder="e.g., job_posting")
            type_name = st.text_input("Type Name", placeholder="e.g., Job Postings")
            type_desc = st.text_area("Description")
            col1, col2 = st.columns(2)
            with col1:
                type_icon = st.text_input("Icon", value="📄")
            with col2:
                type_color = st.color_picker("Color", value="#808080")

            if st.form_submit_button("Create Type"):
                if type_id and type_name:
                    try:
                        type_manager.create_type(
                            type_id=type_id.lower().replace(" ", "_"),
                            type_name=type_name,
                            description=type_desc,
                            icon=type_icon,
                            color=type_color
                        )
                        st.success(f"Created: {type_name}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")
                else:
                    st.error("ID and Name required")


def render_prompt_templates():
    """Render prompt template configuration"""
    st.markdown("### Prompt Templates")

    st.info("""
    **Prompt templates** control how the classifier asks the LLM to extract data.
    Customize prompts to improve extraction accuracy.
    """)

    prompt_type = st.selectbox(
        "Select Prompt to View",
        ["Dual Extraction (Recommended)", "Visa Only", "General Content"],
        key="settings_prompt_type"
    )

    sample_text = "Sample immigration page content..."
    sample_country = "canada"
    sample_schema = extraction_schema.SCHEMA_PRESETS['standard']

    if prompt_type == "Dual Extraction (Recommended)":
        st.markdown("**Dual Extraction Prompt** - Extracts BOTH visa data AND general content")
        current_prompt = extraction_schema.build_dual_extraction_prompt(sample_text, sample_country, sample_schema)
    elif prompt_type == "Visa Only":
        st.markdown("**Visa-Only Prompt** - Extracts only visa/program data")
        current_prompt = extraction_schema.build_extraction_prompt(sample_schema, sample_text, sample_country)
    else:
        st.markdown("**General Content Prompt** - Extracts general immigration information")
        current_prompt = extraction_schema.build_general_content_prompt(sample_text, sample_country)

    st.text_area("Current Prompt Template", current_prompt, height=300, disabled=True, key="prompt_preview")

    st.markdown("---")
    st.markdown("### Customization Tips")

    with st.expander("📚 Best Practices"):
        st.markdown("""
        **1. Be Specific** - Instead of "extract fees", say "extract fees in original currency"

        **2. Provide Examples** - Show the LLM what good output looks like

        **3. Handle Edge Cases** - "If age is a range, use format: {'min': 18, 'max': 45}"

        **4. Set Clear Rules** - "Return null for missing data, never guess"

        **5. Test Iteratively** - Make one change at a time
        """)

    st.caption("To modify prompts, edit `shared/extraction_schema.py`")


def render_advanced_settings():
    """Render advanced classifier settings"""
    st.markdown("### Advanced Classifier Settings")

    st.warning("Only modify these if you understand the implications.")

    config_mgr = ConfigManager()

    # LLM Parameters
    st.markdown("#### LLM Parameters")
    col1, col2 = st.columns(2)

    with col1:
        db_max_tokens = int(config_mgr.get('classifier.max_tokens', 4000))
        new_max_tokens = st.number_input(
            "Max Output Tokens",
            min_value=500,
            max_value=16000,
            value=db_max_tokens,
            step=500,
            key="settings_max_tokens"
        )

    with col2:
        db_temperature = float(config_mgr.get('classifier.temperature', 0.3))
        new_temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=1.0,
            value=db_temperature,
            step=0.1,
            key="settings_temperature"
        )

    if st.button("💾 Save LLM Settings", key="save_llm_settings"):
        config_mgr.set('classifier.max_tokens', new_max_tokens)
        config_mgr.set('classifier.temperature', new_temperature)
        st.success("LLM settings saved!")
        st.rerun()

    st.markdown("---")

    # Statistics
    st.markdown("#### Classification Statistics")

    try:
        db = Database()
        stats = db.get_flexible_stats()

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Classification Types", stats.get('classification_types', 0))
        with col2:
            st.metric("Schema Templates", stats.get('schema_templates', 0))
        with col3:
            st.metric("Total Classified Data", stats.get('total_classified_data', 0))

        by_type = stats.get('classified_data_by_type', {})
        if by_type:
            st.markdown("**By Type:**")
            for type_name, count in by_type.items():
                st.markdown(f"- {type_name}: {count}")
    except Exception as e:
        st.warning(f"Could not load statistics: {e}")

    st.markdown("---")

    # Migration status
    st.markdown("#### Migration Status")
    try:
        from sqlalchemy import text
        db = Database()
        with db.get_connection() as conn:
            result = conn.execute(text("""
                SELECT COUNT(*) FROM information_schema.tables
                WHERE table_schema = DATABASE()
                AND table_name = 'classified_data'
            """))
            exists = result.fetchone()[0] > 0

        if exists:
            st.success("✅ Flexible classification migration complete")
        else:
            st.warning("⚠️ Migration needed")
            st.code("python scripts/migrate_to_flexible_classification.py")
    except Exception as e:
        st.error(f"Could not check: {e}")
