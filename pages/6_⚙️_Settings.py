"""
Unified System Settings Page
All system-wide configuration in one place:
- System Overview
- LLM Configuration
- Countries & Keywords
- API Keys Management
- Environment (.env)
- Audit Log

Uses ConfigManager for centralized configuration with priority:
.env > Database > YAML defaults
"""

import streamlit as st
import os
import json
import yaml
from pathlib import Path
from datetime import datetime
from shared.config_manager import get_config
from shared.database import Database

st.set_page_config(
    page_title="Settings - Immigration Platform",
    page_icon="⚙️",
    layout="wide",
)

st.title("⚙️ System Settings")
st.markdown("Unified configuration management for the Immigration Data Pool")

# Initialize
config = get_config()
db = Database()

# Create tabs - Unified structure
tabs = st.tabs([
    "📊 Overview",
    "🤖 LLM Config",
    "🌍 Countries & Keywords",
    "🔑 API Keys",
    "📝 Environment",
    "📜 Audit Log"
])

# ============ TAB 1: System Overview ============
with tabs[0]:
    st.markdown("### System Overview")

    # Status cards
    col1, col2, col3, col4 = st.columns(4)

    env_file = Path('.env')
    env_exists = env_file.exists()

    with col1:
        if env_exists:
            st.success("✅ .env configured")
        else:
            st.warning("⚠️ No .env file")

    with col2:
        api_key = config.get_api_key()
        if api_key:
            st.success(f"✅ API Key ({api_key[:8]}...)")
        else:
            st.error("❌ No API key")

    with col3:
        provider = config.get('llm.provider', 'openrouter')
        model = config.get('llm.model', 'unknown')
        st.info(f"🤖 {model.split('/')[-1][:15]}")

    with col4:
        countries = config.get_countries()
        st.metric("Countries", len(countries))

    st.markdown("---")

    # Configuration Priority
    st.markdown("### Configuration Priority")
    st.markdown("""
    | Priority | Source | Description |
    |----------|--------|-------------|
    | 1 (Highest) | `.env` file | API keys, secrets |
    | 2 | Database | User settings via UI |
    | 3 (Lowest) | YAML files | Bootstrap defaults |
    """)

    st.markdown("---")

    # Quick Stats
    st.markdown("### Quick Stats")

    col1, col2, col3, col4 = st.columns(4)

    keywords = config.get_list_config('keywords', [])
    visa_cats = config.get_list_config('visa_categories', [])

    with col1:
        st.metric("Countries", len(countries))
    with col2:
        total_seeds = sum(len(c.get('seed_urls', [])) for c in countries.values())
        st.metric("Seed URLs", total_seeds)
    with col3:
        st.metric("Keywords", len(keywords))
    with col4:
        st.metric("Visa Categories", len(visa_cats))

    st.markdown("---")

    # Settings by Category
    st.markdown("### Settings by Category")

    categories = {'llm': '🤖 LLM', 'crawler': '🕷️ Crawler', 'app': '📱 Application'}

    for category, title in categories.items():
        with st.expander(f"{title} Settings"):
            settings = config.get_all(category)
            if settings:
                data = []
                for key, value in settings.items():
                    source = config.get_setting_source(key)
                    source_icon = {'.env': '🌍', 'database': '💾', 'yaml': '📄'}.get(source, '❓')
                    data.append({
                        "Setting": key,
                        "Value": str(value)[:50],
                        "Source": f"{source_icon} {source}"
                    })
                st.dataframe(data, width="stretch", hide_index=True)
            else:
                st.info(f"No {category} settings found.")

# ============ TAB 2: LLM Settings ============
with tabs[1]:
    st.markdown("### LLM Configuration")
    st.markdown("Configure the Language Model for classification and extraction.")

    col1, col2 = st.columns(2)

    with col1:
        llm_provider = st.selectbox(
            "Provider",
            options=["openrouter", "openai"],
            index=0 if config.get('llm.provider', 'openrouter') == 'openrouter' else 1,
            key="llm_provider"
        )

        llm_temp = st.slider(
            "Temperature",
            min_value=0.0, max_value=1.0,
            value=float(config.get('llm.temperature', 0.3)),
            step=0.1,
            key="llm_temp"
        )

    with col2:
        if llm_provider == 'openrouter':
            model_options = [
                "google/gemini-2.0-flash-001:free",
                "meta-llama/llama-3.2-3b-instruct:free",
                "google/gemini-flash-1.5",
                "anthropic/claude-3.5-sonnet",
                "openai/gpt-4o-mini"
            ]
        else:
            model_options = ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"]

        current_model = config.get('llm.model', model_options[0])
        if current_model not in model_options:
            model_options.insert(0, current_model)

        llm_model = st.selectbox(
            "Model",
            options=model_options,
            index=model_options.index(current_model) if current_model in model_options else 0,
            key="llm_model"
        )

        llm_max_tokens = st.number_input(
            "Max Tokens",
            min_value=100, max_value=8000,
            value=int(config.get('llm.max_tokens', 2000)),
            step=100,
            key="llm_max_tokens"
        )

    if st.button("💾 Save LLM Settings", type="primary", key="save_llm"):
        config.set('llm.provider', llm_provider)
        config.set('llm.model', llm_model)
        config.set('llm.temperature', llm_temp)
        config.set('llm.max_tokens', llm_max_tokens)
        st.success("✅ LLM settings saved!")
        st.rerun()

# ============ TAB 3: Countries & Keywords ============
with tabs[2]:
    sub_tabs = st.tabs(["🌍 Countries", "🔑 Keywords", "🏷️ Categories"])

    # Countries sub-tab
    with sub_tabs[0]:
        st.markdown("### Manage Countries")

        with st.expander("➕ Add New Country", expanded=False):
            col1, col2, col3 = st.columns(3)
            with col1:
                new_key = st.text_input("Key (lowercase)", placeholder="japan", key="new_country_key")
                new_name = st.text_input("Name", placeholder="Japan", key="new_country_name")
            with col2:
                new_code = st.text_input("Code", placeholder="JP", key="new_country_code")
                new_base = st.text_input("Base URL", placeholder="https://...", key="new_base_url")
            with col3:
                new_seeds = st.text_area("Seed URLs (one per line)", height=100, key="new_seeds")

            if st.button("➕ Add Country", type="primary", key="add_country"):
                if new_key and new_name:
                    seed_list = [u.strip() for u in new_seeds.split('\n') if u.strip()]
                    if config.add_country(new_key, new_name, new_base, seed_list):
                        st.success(f"✅ Added {new_name}")
                        st.rerun()
                    else:
                        st.error("Failed to add country")

        st.markdown("---")
        countries = config.get_countries()

        if not countries:
            st.warning("No countries configured.")
        else:
            for key, data in countries.items():
                with st.expander(f"🌍 {data.get('name', key)} ({key})"):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        name = st.text_input("Name", value=data.get('name', ''), key=f"name_{key}")
                        base_url = st.text_input("Base URL", value=data.get('base_url', ''), key=f"base_{key}")
                        seeds = st.text_area("Seeds", value='\n'.join(data.get('seed_urls', [])), key=f"seeds_{key}")

                        if st.button("💾 Save", key=f"save_{key}"):
                            seed_list = [u.strip() for u in seeds.split('\n') if u.strip()]
                            if config.add_country(key, name, base_url, seed_list):
                                st.success("Updated!")
                                st.rerun()
                    with col2:
                        st.metric("Seeds", len(data.get('seed_urls', [])))
                        if st.button("🗑️ Delete", key=f"del_{key}"):
                            if config.remove_country(key):
                                st.rerun()

    # Keywords sub-tab
    with sub_tabs[1]:
        st.markdown("### Manage Keywords")
        current_keywords = config.get_list_config('keywords', [])

        keywords_text = st.text_area(
            "Keywords (one per line)",
            value='\n'.join(current_keywords),
            height=250,
            key="keywords_textarea"
        )

        if st.button("💾 Save Keywords", type="primary", key="save_keywords"):
            kw_list = [k.strip() for k in keywords_text.split('\n') if k.strip()]
            if config.set_list_config('keywords', kw_list):
                st.success(f"✅ Saved {len(kw_list)} keywords")
                st.rerun()

        st.markdown("### Suggested Keywords")
        suggested = ["visa", "immigration", "permit", "residence", "eligibility", "requirements", "work permit", "study permit"]
        cols = st.columns(4)
        for i, kw in enumerate(suggested):
            with cols[i % 4]:
                if st.button(f"➕ {kw}", key=f"add_kw_{i}"):
                    if kw not in current_keywords:
                        current_keywords.append(kw)
                        config.set_list_config('keywords', current_keywords)
                        st.rerun()

    # Categories sub-tab
    with sub_tabs[2]:
        st.markdown("### Visa Categories")
        current_cats = config.get_list_config('visa_categories', [])

        cats_text = st.text_area(
            "Categories (one per line)",
            value='\n'.join(current_cats),
            height=200,
            key="cats_textarea"
        )

        if st.button("💾 Save Categories", type="primary", key="save_cats"):
            cat_list = [c.strip() for c in cats_text.split('\n') if c.strip()]
            if config.set_list_config('visa_categories', cat_list):
                st.success(f"✅ Saved {len(cat_list)} categories")
                st.rerun()

# ============ TAB 4: API Keys ============
with tabs[3]:
    st.markdown("### API Keys Management")
    st.markdown("Manage authentication keys for Data API access")

    try:
        from services.data_api.auth import APIKeyManager
        key_manager = APIKeyManager()

        api_sub_tabs = st.tabs(["📋 Active Keys", "➕ Create New"])

        with api_sub_tabs[0]:
            keys = key_manager.list_keys()
            if not keys:
                st.info("No API keys created yet.")
            else:
                for key in keys:
                    if key.get('is_active', True):
                        with st.container():
                            col1, col2, col3 = st.columns([3, 2, 1])
                            with col1:
                                st.markdown(f"**✅ {key.get('name', 'Unnamed')}**")
                                st.caption(f"ID: {key.get('id')} | Hash: {key.get('key_hash', '')[:8]}...")
                            with col2:
                                last_used = key.get('last_used', 'Never')
                                if last_used and last_used != 'Never':
                                    if isinstance(last_used, str):
                                        st.caption(f"Last used: {last_used[:16]}")
                                    else:
                                        st.caption(f"Last used: {last_used.strftime('%Y-%m-%d %H:%M')}")
                                else:
                                    st.caption("Last used: Never")
                            with col3:
                                if st.button("🗑️", key=f"revoke_{key.get('id')}"):
                                    from sqlalchemy import text
                                    with db.get_connection() as conn:
                                        result = conn.execute(text(
                                            "SELECT key_hash FROM api_keys WHERE id = :id"
                                        ), {'id': key.get('id')})
                                        row = result.fetchone()
                                        if row:
                                            key_manager.revoke_key(row[0])
                                            st.rerun()
                            st.markdown("---")

        with api_sub_tabs[1]:
            with st.form("create_key_form"):
                key_name = st.text_input("Key Name *", placeholder="e.g., Production Client")

                st.markdown("**Permissions:**")
                col1, col2 = st.columns(2)
                with col1:
                    perm_read = st.checkbox("Read Data", value=True)
                    perm_sync = st.checkbox("Sync/Export", value=True)
                with col2:
                    perm_search = st.checkbox("Search", value=True)

                rate_limit = st.number_input("Rate limit (req/hour)", 100, 100000, 1000, 100)

                if st.form_submit_button("🔑 Generate API Key", type="primary"):
                    if key_name:
                        permissions = {'read': perm_read, 'sync': perm_sync, 'search': perm_search}
                        api_key, key_id = key_manager.create_key(
                            name=key_name.strip(),
                            permissions=permissions,
                            rate_limit=rate_limit
                        )
                        st.success("✅ API Key created!")
                        st.warning("⚠️ Copy this key now - it won't be shown again!")
                        st.code(api_key)
                    else:
                        st.error("Key name required")

    except Exception as e:
        st.error(f"API Key manager not available: {e}")
        st.info("Make sure the Data API service is properly configured.")

# ============ TAB 5: Environment (.env) ============
with tabs[4]:
    st.markdown("### .env File Management")

    env_file = Path('.env')

    if not env_file.exists():
        st.warning("⚠️ No `.env` file found")
        st.code("""# Create .env file with:
OPENROUTER_API_KEY=sk-or-your-key-here
# or
OPENAI_API_KEY=sk-your-key-here""", language="bash")

        if st.button("📋 Create .env file"):
            env_file.write_text("# Immigration Data Pool Environment\n\nOPENROUTER_API_KEY=\n")
            st.success("Created .env file!")
            st.rerun()
    else:
        st.success("✅ .env file exists")

        env_content = env_file.read_text()
        lines = env_content.split('\n')
        display_lines = []
        for line in lines:
            if '=' in line and not line.strip().startswith('#'):
                key, value = line.split('=', 1)
                if 'API_KEY' in key and value.strip():
                    display_lines.append(f"{key}=********")
                else:
                    display_lines.append(line)
            else:
                display_lines.append(line)

        st.code('\n'.join(display_lines), language='bash')

        with st.expander("✏️ Edit .env"):
            edited = st.text_area("Content", value=env_content, height=200, key="env_edit")
            if st.button("💾 Save .env", key="save_env"):
                env_file.write_text(edited)
                st.success("Saved! Restart app to apply.")

    st.markdown("---")
    st.markdown("### Quick API Key Setup")

    provider_choice = st.radio("Provider", ["OpenRouter (FREE)", "OpenAI"], horizontal=True)

    if "OpenRouter" in provider_choice:
        st.markdown("[Get OpenRouter API Key](https://openrouter.ai)")
        or_key = st.text_input("OpenRouter Key", type="password", key="or_key")
        if st.button("💾 Save", key="save_or"):
            if or_key:
                lines = env_file.read_text().split('\n') if env_file.exists() else []
                new_lines = [l for l in lines if not l.startswith('OPENROUTER_API_KEY=')]
                new_lines.append(f'OPENROUTER_API_KEY={or_key}')
                env_file.write_text('\n'.join(new_lines))
                st.success("Saved! Restart app to apply.")
    else:
        st.markdown("[Get OpenAI API Key](https://platform.openai.com)")
        openai_key = st.text_input("OpenAI Key", type="password", key="openai_key")
        if st.button("💾 Save", key="save_openai"):
            if openai_key:
                lines = env_file.read_text().split('\n') if env_file.exists() else []
                new_lines = [l for l in lines if not l.startswith('OPENAI_API_KEY=')]
                new_lines.append(f'OPENAI_API_KEY={openai_key}')
                env_file.write_text('\n'.join(new_lines))
                st.success("Saved! Restart app to apply.")

# ============ TAB 6: Audit Log ============
with tabs[5]:
    st.markdown("### Settings Audit Log")

    audit_entries = config.get_audit_log(limit=100)

    if audit_entries:
        filter_key = st.text_input("Filter by key", "", key="audit_filter")

        filtered = [e for e in audit_entries if not filter_key or filter_key.lower() in e.get('setting_key', '').lower()]

        if filtered:
            data = []
            for entry in filtered:
                data.append({
                    "Time": entry.get('changed_at', 'N/A'),
                    "Setting": entry.get('setting_key', 'N/A'),
                    "Old": str(entry.get('old_value', ''))[:25],
                    "New": str(entry.get('new_value', ''))[:25],
                    "By": entry.get('changed_by', 'N/A')
                })
            st.dataframe(data, width="stretch", hide_index=True)
        else:
            st.info("No matching entries.")
    else:
        st.info("No audit entries yet.")

    st.markdown("---")
    st.markdown("### Reset Settings")
    st.warning("⚠️ This deletes all database settings and resets to YAML defaults.")

    if st.button("🔄 Reset to Defaults", type="secondary", key="reset_all"):
        if config.reset_to_defaults():
            st.success("✅ Reset complete!")
            st.rerun()

# ============ Sidebar ============
with st.sidebar:
    st.markdown("### ⚙️ Settings Guide")
    st.markdown("""
    **Tabs:**
    - **Overview** - System status
    - **LLM Config** - AI model settings
    - **Countries** - Crawl targets
    - **API Keys** - Data API access
    - **Environment** - .env management
    - **Audit Log** - Change history

    **Service Settings:**
    - Crawler → Crawler page > Settings tab
    - Classifier → Classifier page > Settings tab
    """)
