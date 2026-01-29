"""
Immigration Data Pool - Admin Dashboard
Central control panel for data collection and API management
"""

import streamlit as st
import requests
import sys
import warnings
from datetime import datetime

from shared.config_manager import get_config
from shared.database import Database
from shared.production_utils import handle_errors, check_service_health, format_number

# Suppress asyncio deprecation warnings for Playwright compatibility on Windows Python 3.13+
if sys.platform == 'win32' and sys.version_info >= (3, 13):
    import asyncio
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=DeprecationWarning, message=".*asyncio.*")
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

st.set_page_config(
    page_title="Immigration Data Pool",
    page_icon="🗄️",
    layout="wide"
)

# ============ APP INITIALIZATION ============
@st.cache_resource
def init_app():
    """Initialize app - runs once at startup"""
    try:
        db = Database()
        config = get_config()
        return {"db": db, "config": config, "error": None}
    except Exception as e:
        return {"db": None, "config": None, "error": str(e)}

app_state = init_app()

# Check for initialization errors
if app_state["error"]:
    st.error(f"⚠️ **Application Initialization Failed**")
    st.error(f"Error: {app_state['error']}")
    st.info("""
    **Common Issues:**
    1. MySQL not running
    2. Invalid database credentials in .env
    3. Database does not exist

    **Check .env file:**
    ```
    DB_HOST=localhost
    DB_PORT=3306
    DB_NAME=immigration_data_pool
    DB_USER=root
    DB_PASSWORD=your_password
    ```
    """)
    st.stop()

config = app_state["config"]
db = app_state["db"]


# ============ HELPER FUNCTIONS ============
def check_data_api_service():
    """Check if data API service is running and return its status"""
    try:
        resp = requests.get("http://localhost:8001/health", timeout=2)
        if resp.status_code == 200:
            return resp.json()
        return None
    except:
        return None


# ============ HEADER ============
st.title("🗄️ Immigration Data Pool")
st.markdown("**Data Collection & API Management System**")

# ============ SERVICE STATUS BAR ============
st.markdown("---")

col1, col2, col3, col4 = st.columns(4)

# Crawler Service Status
crawler_running = check_service_health("http://localhost:8065", "Crawler Service")
with col1:
    if crawler_running:
        st.success("🕷️ **Crawler Service**\n\n✅ Running on :8065")
    else:
        st.error("🕷️ **Crawler Service**\n\n❌ Not Running")

# Data API Status
api_status = check_data_api_service()
with col2:
    if api_status:
        st.success("🔌 **Data API**\n\n✅ Running on :8001")
    else:
        st.error("🔌 **Data API**\n\n❌ Not Running")

# LLM Status
api_key_configured = config.get_api_key() is not None
with col3:
    if api_key_configured:
        provider = config.get('llm.provider', 'openrouter')
        st.success(f"🤖 **LLM**\n\n✅ {provider.title()}")
    else:
        st.warning("🤖 **LLM**\n\n⚠️ No API Key")

# Database Status
try:
    stats = db.get_stats()
    with col4:
        total_records = stats['visas_total'] + stats.get('general_content', 0)
        st.info(f"💾 **Database**\n\n{format_number(total_records)} records")
except Exception as e:
    with col4:
        st.error(f"💾 **Database**\n\n❌ Error: {str(e)}")

st.markdown("---")

# ============ QUICK ACTIONS ============
st.subheader("⚡ Quick Actions")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    if st.button("🕷️ Crawl Web", width="stretch", disabled=not crawler_running):
        st.switch_page("pages/1_🕷️_Crawler.py")

with col2:
    if st.button("📄 Upload Files", width="stretch"):
        st.switch_page("pages/8_📄_Manual_Upload.py")

with col3:
    if st.button("📊 Classify Data", width="stretch", disabled=not api_key_configured):
        st.switch_page("pages/2_📊_Classifier.py")

with col4:
    if st.button("🔑 API Keys", width="stretch"):
        st.switch_page("pages/4_🔑_API_Keys.py")

with col5:
    if st.button("📖 API Docs", width="stretch", disabled=not api_status):
        st.markdown("[Open Docs](http://localhost:8001/docs)")

# ============ DATA OVERVIEW ============
st.markdown("---")
st.subheader("📊 Data Overview")

try:
    col1, col2, col3, col4, col5, col6 = st.columns(6)

    with col1:
        # Manual uploads count
        manual_uploads = 0
        try:
            with db.get_connection() as conn:
                from sqlalchemy import text
                result = conn.execute(text("""
                    SELECT COUNT(*) FROM crawled_pages
                    WHERE url LIKE 'manual_upload://%' AND is_latest = TRUE
                """))
                manual_uploads = result.scalar() or 0
        except:
            pass
        st.metric("Uploaded Docs", format_number(manual_uploads))

    with col2:
        web_crawled = stats['pages_crawled'] - manual_uploads
        st.metric("Web Crawled", format_number(web_crawled))

    with col3:
        st.metric("Visa Programs", format_number(stats['visas_total']))

    with col4:
        st.metric("General Content", format_number(stats.get('general_content', 0)))

    with col5:
        st.metric("Countries", format_number(stats['countries']))

    with col6:
        # Get API key count
        try:
            api_key_count = stats.get('api_keys', 0)
        except:
            api_key_count = 0
        st.metric("API Keys", format_number(api_key_count))
except Exception as e:
    st.error(f"Error loading statistics: {str(e)}")

# ============ SYSTEM ARCHITECTURE ============
st.markdown("---")
st.subheader("🏗️ System Architecture")

st.markdown("""
```
┌─────────────────────────────────────────────────────────────────────────┐
│                        IMMIGRATION DATA POOL                            │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│   ┌─────────────┐     ┌─────────────┐     ┌─────────────────────────┐  │
│   │   Crawler   │────▶│             │     │     MySQL Database      │  │
│   │  (Websites) │     │             │     │  (Structured Data)      │  │
│   └─────────────┘     │             │     └───────────┬─────────────┘  │
│                       │ Classifier  │────▶            │                 │
│   ┌─────────────┐     │   Service   │                 │                 │
│   │   Manual    │────▶│             │                 │                 │
│   │ Upload+OCR  │     │             │                 │                 │
│   └─────────────┘     └─────────────┘                 ▼                 │
│                                           ┌─────────────────────────┐  │
│                                           │      Data API           │  │
│                                           │   (REST + Auth)         │  │
│                                           └───────────┬─────────────┘  │
│                                                       │                 │
└───────────────────────────────────────────────────────┼─────────────────┘
                                                        │
                                                        ▼
                                           ┌─────────────────────────┐
                                           │    External Systems     │
                                           │  (Client Apps, etc.)    │
                                           └─────────────────────────┘
```
""")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    #### 🔄 Data Flow
    1. **Collect**: Web crawler OR manual document upload (PDF, Word, etc.)
    2. **Extract**: OCR for scanned docs, text from native files
    3. **Classify**: AI extracts structured visa data
    4. **Store**: MySQL database with version control
    5. **Expose**: REST API for external systems
    """)

with col2:
    st.markdown("""
    #### 🔒 Security
    - API Key authentication required
    - Rate limiting per key
    - Permission-based access control
    - Audit logging for all requests
    """)

# ============ SERVICE COMMANDS ============
st.markdown("---")
st.subheader("🚀 Service Commands")

with st.expander("How to Start Services", expanded=False):
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        **Crawler Service (Port 8065)**
        ```bash
        # Windows
        start-crawler-service.bat

        # Linux/Mac
        ./start-crawler-service.sh
        ```
        """)

    with col2:
        st.markdown("""
        **Data API (Port 8001)**
        ```bash
        # Windows
        start-data-api.bat

        # Linux/Mac
        ./start-data-api.sh
        ```
        """)

    st.markdown("""
    **Admin UI (This Interface)**
    ```bash
    streamlit run app.py
    ```
    """)

# ============ API ENDPOINTS REFERENCE ============
st.markdown("---")
st.subheader("📡 API Endpoints")

with st.expander("Data API Reference", expanded=False):
    st.markdown("""
    | Endpoint | Method | Description |
    |----------|--------|-------------|
    | `/health` | GET | Health check (no auth) |
    | `/data/visas` | GET | List visa programs |
    | `/data/visas/{id}` | GET | Get visa details |
    | `/data/visas/search` | POST | Search visas |
    | `/data/countries` | GET | List countries |
    | `/data/categories` | GET | List categories |
    | `/data/general-content` | GET | List general content |
    | `/data/changes` | GET | Delta sync (since timestamp) |
    | `/data/export` | GET | Full data export |
    | `/data/stats` | GET | Database statistics |

    **Authentication:** Include `X-API-Key` header with all requests (except `/health`).

    **Example:**
    ```bash
    curl -H "X-API-Key: dp_your_key_here" http://localhost:8001/data/visas
    ```
    """)

# ============ FOOTER ============
st.markdown("---")
st.caption(f"Immigration Data Pool v1.0 | Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
