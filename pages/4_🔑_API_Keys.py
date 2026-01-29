"""
API Keys Management Page
Create, view, and manage API keys for external system access
"""

import streamlit as st
import json
from datetime import datetime
from typing import Optional

from shared.database import Database
from services.data_api.auth import APIKeyManager, hash_api_key

st.set_page_config(
    page_title="API Keys - Data Pool",
    page_icon="🔑",
    layout="wide",
)

st.title("🔑 API Keys Management")
st.markdown("Manage authentication keys for Data API access")

# Initialize
db = Database()
key_manager = APIKeyManager()


# ============ HELPER FUNCTIONS ============
def get_all_keys():
    """Get all API keys from database"""
    try:
        return key_manager.list_keys()
    except Exception as e:
        st.error(f"Error loading keys: {e}")
        return []


def format_datetime(dt_value) -> str:
    """Format datetime for display"""
    if dt_value is None:
        return "Never"
    if isinstance(dt_value, str):
        try:
            dt_value = datetime.fromisoformat(dt_value)
        except:
            return dt_value
    return dt_value.strftime("%Y-%m-%d %H:%M")


def mask_key_hash(key_hash: str) -> str:
    """Show only first 8 chars of hash for identification"""
    return f"{key_hash[:8]}..."


# ============ TABS ============
tab1, tab2, tab3 = st.tabs(["📋 Active Keys", "➕ Create New Key", "📊 Usage Stats"])


# ============ TAB 1: ACTIVE KEYS ============
with tab1:
    st.markdown("### Active API Keys")

    # Refresh button
    if st.button("🔄 Refresh", key="refresh_keys"):
        st.rerun()

    keys = get_all_keys()

    if not keys:
        st.info("No API keys created yet. Go to 'Create New Key' tab to create one.")
    else:
        # Filter options
        col1, col2 = st.columns([1, 3])
        with col1:
            show_inactive = st.checkbox("Show revoked keys", value=False)

        # Filter keys
        if not show_inactive:
            keys = [k for k in keys if k.get('is_active', True)]

        if not keys:
            st.info("No active keys. Create a new key or show revoked keys.")
        else:
            # Display keys in a table-like format
            for key in keys:
                with st.container():
                    col1, col2, col3, col4 = st.columns([3, 2, 2, 1])

                    with col1:
                        status_icon = "✅" if key.get('is_active', True) else "❌"
                        st.markdown(f"**{status_icon} {key.get('name', 'Unnamed')}**")
                        st.caption(f"ID: {key.get('id')} | Hash: {mask_key_hash(key.get('key_hash', 'unknown'))}")

                    with col2:
                        st.markdown("**Created**")
                        st.caption(format_datetime(key.get('created_at')))

                    with col3:
                        st.markdown("**Last Used**")
                        st.caption(format_datetime(key.get('last_used')))

                    with col4:
                        if key.get('is_active', True):
                            # Revoke button with confirmation
                            if st.button("🗑️ Revoke", key=f"revoke_{key.get('id')}", type="secondary"):
                                st.session_state[f"confirm_revoke_{key.get('id')}"] = True

                    # Confirmation dialog
                    if st.session_state.get(f"confirm_revoke_{key.get('id')}", False):
                        st.warning(f"⚠️ Are you sure you want to revoke '{key.get('name')}'? This cannot be undone.")
                        col_yes, col_no = st.columns(2)
                        with col_yes:
                            if st.button("Yes, Revoke", key=f"confirm_yes_{key.get('id')}", type="primary"):
                                try:
                                    # Get key hash from the key info
                                    with db.get_connection() as conn:
                                        from sqlalchemy import text
                                        result = conn.execute(text(
                                            "SELECT key_hash FROM api_keys WHERE id = :id"
                                        ), {'id': key.get('id')})
                                        row = result.fetchone()
                                        if row:
                                            key_manager.revoke_key(row[0])
                                            st.success(f"✅ Key '{key.get('name')}' revoked")
                                            del st.session_state[f"confirm_revoke_{key.get('id')}"]
                                            st.rerun()
                                except Exception as e:
                                    st.error(f"Error revoking key: {e}")
                        with col_no:
                            if st.button("Cancel", key=f"confirm_no_{key.get('id')}"):
                                del st.session_state[f"confirm_revoke_{key.get('id')}"]
                                st.rerun()

                    # Show permissions
                    permissions = key.get('permissions')
                    if permissions:
                        if isinstance(permissions, str):
                            try:
                                permissions = json.loads(permissions)
                            except:
                                permissions = {}

                        if permissions:
                            perm_badges = []
                            for perm, enabled in permissions.items():
                                if enabled:
                                    perm_badges.append(f"`{perm}`")
                            if perm_badges:
                                st.caption(f"Permissions: {' '.join(perm_badges)}")

                    st.markdown("---")


# ============ TAB 2: CREATE NEW KEY ============
with tab2:
    st.markdown("### Create New API Key")
    st.markdown("Generate a new key for external system access. **Save the key immediately** - it cannot be retrieved later!")

    # Key creation form
    with st.form("create_key_form"):
        key_name = st.text_input(
            "Key Name *",
            placeholder="e.g., Production Client, Mobile App, Partner Integration",
            help="Descriptive name to identify this key"
        )

        st.markdown("#### Permissions")
        st.caption("Select what this key can access. Leave all unchecked for full access.")

        col1, col2 = st.columns(2)

        with col1:
            perm_read_visas = st.checkbox("Read Visas", value=True, help="Access visa data")
            perm_read_content = st.checkbox("Read General Content", value=True, help="Access general immigration content")
            perm_read_reference = st.checkbox("Read Reference Data", value=True, help="Access countries, categories, document types")

        with col2:
            perm_sync = st.checkbox("Sync/Export", value=True, help="Use delta sync and full export endpoints")
            perm_search = st.checkbox("Search", value=True, help="Use search functionality")

        st.markdown("#### Rate Limiting")
        rate_limit = st.number_input(
            "Requests per hour",
            min_value=100,
            max_value=100000,
            value=1000,
            step=100,
            help="Maximum API requests allowed per hour"
        )

        submitted = st.form_submit_button("🔑 Generate API Key", type="primary")

        if submitted:
            if not key_name or not key_name.strip():
                st.error("❌ Key name is required")
            else:
                # Build permissions dict
                permissions = {}
                if not (perm_read_visas and perm_read_content and perm_read_reference and perm_sync and perm_search):
                    # Only set specific permissions if not all are selected
                    permissions = {
                        'read_visas': perm_read_visas,
                        'read_content': perm_read_content,
                        'read_reference': perm_read_reference,
                        'sync': perm_sync,
                        'search': perm_search
                    }

                try:
                    api_key, key_id = key_manager.create_key(
                        name=key_name.strip(),
                        permissions=permissions if permissions else None,
                        rate_limit=rate_limit
                    )

                    st.success("✅ API Key created successfully!")

                    # Display the key prominently
                    st.markdown("---")
                    st.markdown("### 🔐 Your New API Key")
                    st.warning("⚠️ **IMPORTANT:** Copy this key now! It will NOT be shown again.")

                    # Large, copyable key display
                    st.code(api_key, language=None)

                    st.markdown("""
                    **Usage:**
                    ```bash
                    curl -H "X-API-Key: """ + api_key + """" http://localhost:8001/data/visas
                    ```
                    """)

                    st.info(f"Key ID: {key_id} | Name: {key_name}")

                except Exception as e:
                    st.error(f"❌ Error creating key: {e}")


# ============ TAB 3: USAGE STATS ============
with tab3:
    st.markdown("### API Usage Statistics")

    keys = get_all_keys()
    active_keys = [k for k in keys if k.get('is_active', True)]
    revoked_keys = [k for k in keys if not k.get('is_active', True)]

    # Overview metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Keys", len(keys))
    with col2:
        st.metric("Active Keys", len(active_keys))
    with col3:
        st.metric("Revoked Keys", len(revoked_keys))
    with col4:
        # Keys used in last 24 hours
        recent_used = sum(1 for k in active_keys if k.get('last_used') is not None)
        st.metric("Keys Used", recent_used)

    st.markdown("---")

    # Key activity table
    st.markdown("#### Key Activity")

    if not keys:
        st.info("No keys to display")
    else:
        # Prepare data for display
        table_data = []
        for key in keys:
            table_data.append({
                "Name": key.get('name', 'Unnamed'),
                "Status": "✅ Active" if key.get('is_active', True) else "❌ Revoked",
                "Rate Limit": f"{key.get('rate_limit', 1000):,}/hr",
                "Created": format_datetime(key.get('created_at')),
                "Last Used": format_datetime(key.get('last_used'))
            })

        st.dataframe(table_data, width="stretch", hide_index=True)

    st.markdown("---")

    # Security recommendations
    st.markdown("#### 🔒 Security Best Practices")

    st.markdown("""
    1. **Rotate keys regularly** - Create new keys and revoke old ones periodically
    2. **Use descriptive names** - Make it easy to identify which system uses each key
    3. **Principle of least privilege** - Only grant permissions that are needed
    4. **Monitor usage** - Check for unusual activity patterns
    5. **Revoke immediately** - If a key is compromised, revoke it right away
    6. **Never commit keys** - Store keys in environment variables, not code
    """)


# ============ SIDEBAR INFO ============
with st.sidebar:
    st.markdown("### 📖 API Key Guide")

    st.markdown("""
    **Key Format:** `dp_xxxx...`

    **Authentication:**
    Include the key in request headers:
    ```
    X-API-Key: dp_your_key_here
    ```

    **Endpoints:**
    - `/data/visas` - Visa data
    - `/data/countries` - Countries
    - `/data/categories` - Categories
    - `/data/changes` - Delta sync
    - `/data/export` - Full export

    **Docs:** [localhost:8001/docs](http://localhost:8001/docs)
    """)
