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

st.set_page_config(
    page_title="Crawler Service",
    page_icon="🕷️",
    layout="wide"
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

# Create tabs - added Job Dashboard tab
# **Requirements: 2.1** - Display job dashboard showing all jobs
tab1, tab2, tab3, tab4 = st.tabs(["⚙️ Configuration", "▶️ Run", "📋 Jobs", "📊 Results"])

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

    RunTab.render(config)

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
