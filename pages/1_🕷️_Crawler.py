"""
Crawler Service Page - Refactored with Components
Collect visa data from government websites

**Feature: crawler-ui-integration**
**Requirements: 1.1, 2.1, 4.2**
"""

import streamlit as st
import sys
from pathlib import Path
import time

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import crawler components
from services.crawler.components import ConfigTab, RunTab, ResultsTab, ServiceStatus, JobDashboard
from shared.config_manager import get_config

st.set_page_config(
    page_title="Crawler Service",
    page_icon="🕷️",
    layout="wide",
)

st.title("🕷️ Crawler Service")
st.markdown("Collect visa and immigration data from government websites")

# Cache service status check to avoid repeated API calls
@st.cache_data(ttl=10)  # Cache for 10 seconds
def get_service_status():
    return ServiceStatus.check_service_available()

# Service status indicator at top of page
# **Requirements: 1.1** - Display service status indicator prominently
st.markdown("---")
service_available = get_service_status()
ServiceStatus.render_status_display(service_available)
st.markdown("---")

# Create tabs - added Job Dashboard and Settings tabs
# **Requirements: 2.1** - Display job dashboard showing all jobs
tab1, tab2, tab3, tab4, tab5 = st.tabs(["⚙️ Configuration", "▶️ Run", "📋 Jobs", "📊 Results", "🔧 Settings"])

# Initialize session state for active tab to prevent unnecessary renders
if 'active_tab' not in st.session_state:
    st.session_state.active_tab = 0

# Render each tab using components with conditional loading
with tab1:
    config = ConfigTab.render()

with tab2:
    # Get config from session or use default
    if 'crawler_config' in st.session_state:
        config = st.session_state['crawler_config']
    else:
        config = {
            'countries': ['canada'],
            'max_pages': 50,
            'max_depth': 3,
            'request_delay': 2.0,
            'mode': 'default'
        }

    RunTab.render(config, service_available=service_available)

with tab3:
    # Job Dashboard tab - only render if service is available
    # **Requirements: 2.1** - Display job dashboard with all jobs and statuses
    # **Requirements: 4.2** - Display current URL, pages crawled, and progress bar
    if service_available:
        # Only render if this tab is being viewed to improve performance
        JobDashboard.render()
    else:
        st.warning("⚠️ Crawler service is not running. Start the service to view and manage jobs.")
        st.info("The Job Dashboard requires the crawler service to be running to display job information.")

with tab4:
    # Only render results if tab is active to improve performance
    ResultsTab.render()

with tab5:
    # Crawler Settings tab - service-specific configuration
    st.markdown("### Crawler Settings")
    st.markdown("Configure crawler behavior. Changes are saved to database.")

    cfg = get_config()

    # Basic Settings
    st.markdown("#### Basic Settings")
    col1, col2, col3 = st.columns(3)

    with col1:
        crawler_delay = st.number_input(
            "Request Delay (seconds)",
            min_value=0.5,
            max_value=10.0,
            value=float(cfg.get('crawler.delay', 2.0)),
            step=0.5,
            help="Delay between requests to avoid rate limiting",
            key="crawler_settings_delay"
        )

    with col2:
        crawler_max_pages = st.number_input(
            "Max Pages per Country",
            min_value=10,
            max_value=500,
            value=int(cfg.get('crawler.max_pages', 50)),
            step=10,
            help="Maximum pages to crawl per country",
            key="crawler_settings_max_pages"
        )

    with col3:
        crawler_max_depth = st.number_input(
            "Max Depth",
            min_value=1,
            max_value=5,
            value=int(cfg.get('crawler.max_depth', 3)),
            step=1,
            help="Maximum crawl depth from seed URLs",
            key="crawler_settings_max_depth"
        )

    st.markdown("---")

    # Mode Settings
    st.markdown("#### Crawl Mode")
    col1, col2 = st.columns(2)

    with col1:
        crawler_mode = st.selectbox(
            "Crawler Mode",
            options=["simple", "browser"],
            index=0 if cfg.get('crawler.mode', 'simple') == 'simple' else 1,
            help="Simple: HTTP requests only. Browser: Playwright automation for JS-heavy sites.",
            key="crawler_settings_mode"
        )

    with col2:
        crawler_timeout = st.number_input(
            "Request Timeout (seconds)",
            min_value=5,
            max_value=120,
            value=int(cfg.get('crawler.timeout', 30)),
            step=5,
            help="Timeout for each request",
            key="crawler_settings_timeout"
        )

    st.markdown("---")

    # Browser Mode Settings
    st.markdown("#### Browser Mode Settings")
    st.info("These settings only apply when Crawler Mode is set to 'browser'")

    col1, col2, col3 = st.columns(3)

    with col1:
        headless = st.checkbox(
            "Headless Mode",
            value=bool(cfg.get('crawler.headless', True)),
            help="Run browser without visible window",
            key="crawler_settings_headless"
        )

    with col2:
        block_resources = st.checkbox(
            "Block Resources",
            value=bool(cfg.get('crawler.block_resources', True)),
            help="Block images, fonts, media for faster crawling",
            key="crawler_settings_block_resources"
        )

    with col3:
        browser_type = st.selectbox(
            "Browser Type",
            options=["chromium", "firefox", "webkit"],
            index=["chromium", "firefox", "webkit"].index(
                cfg.get('crawler.browser_type', 'chromium')
            ),
            help="Browser engine to use",
            key="crawler_settings_browser_type"
        )

    col1, col2 = st.columns(2)

    with col1:
        page_load_wait = st.number_input(
            "Page Load Wait (ms)",
            min_value=500,
            max_value=10000,
            value=int(cfg.get('crawler.page_load_wait', 2000)),
            step=500,
            help="Wait time for dynamic content to load",
            key="crawler_settings_page_load_wait"
        )

    with col2:
        max_retries = st.number_input(
            "Max Retries",
            min_value=0,
            max_value=5,
            value=int(cfg.get('crawler.max_retries', 3)),
            step=1,
            help="Maximum retry attempts for failed pages",
            key="crawler_settings_max_retries"
        )

    st.markdown("---")

    # Save Button
    if st.button("💾 Save Crawler Settings", type="primary", key="save_crawler_settings"):
        # Save all settings
        cfg.set('crawler.delay', crawler_delay, scope='service', service_name='crawler')
        cfg.set('crawler.max_pages', crawler_max_pages, scope='service', service_name='crawler')
        cfg.set('crawler.max_depth', crawler_max_depth, scope='service', service_name='crawler')
        cfg.set('crawler.mode', crawler_mode, scope='service', service_name='crawler')
        cfg.set('crawler.timeout', crawler_timeout, scope='service', service_name='crawler')
        cfg.set('crawler.headless', headless, scope='service', service_name='crawler')
        cfg.set('crawler.block_resources', block_resources, scope='service', service_name='crawler')
        cfg.set('crawler.browser_type', browser_type, scope='service', service_name='crawler')
        cfg.set('crawler.page_load_wait', page_load_wait, scope='service', service_name='crawler')
        cfg.set('crawler.max_retries', max_retries, scope='service', service_name='crawler')

        st.success("✅ Crawler settings saved!")
        st.rerun()

    # Show current settings source
    st.markdown("---")
    with st.expander("📋 Settings Info"):
        st.markdown("**Configuration Priority:** `.env` > Database > YAML defaults")
        st.markdown("Settings saved here go to the **Database** and persist across restarts.")
        st.markdown("To use `.env` overrides, set environment variables like `CRAWLER_DELAY=3.0`")
