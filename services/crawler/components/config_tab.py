"""
Crawler Configuration Tab Component

Updated to remove parallel processing options for browser mode.
Browser mode uses single-threaded sequential processing only.
"""

import streamlit as st
import sys
from pathlib import Path

# Add parent directory to path to import shared modules
sys.path.append(str(Path(__file__).parent.parent.parent.parent))
from shared.config_manager import get_config

class ConfigTab:
    """Handles crawler configuration UI"""

    @staticmethod
    @st.cache_data(ttl=30)  # Cache countries data for 30 seconds
    def _get_available_countries():
        """Get available countries from config (cached)"""
        config_mgr = get_config()
        countries_data = config_mgr.get_countries()
        return list(countries_data.keys())

    @staticmethod
    def render():
        """Render configuration tab and return config dict"""
        st.subheader("⚙️ Crawler Configuration")

        # Load countries from config manager (cached)
        available_countries = ConfigTab._get_available_countries()

        # Config mode selection
        config_mode = st.radio(
            "Configuration Mode",
            ["Quick Start (Default)", "Custom Configuration"],
            help="Use default settings or customize"
        )

        if config_mode == "Custom Configuration":
            config = ConfigTab._render_custom_config(available_countries)
        else:
            config = ConfigTab._render_default_config(available_countries)

        # Save to session
        st.session_state['crawler_config'] = config

        return config

    @staticmethod
    def _render_crawler_mode_selector():
        """
        Render crawler mode selector with appropriate information.
        
        Browser mode uses single-threaded sequential processing only.
        No parallel processing options are shown for browser mode.
        
        Returns:
            str: Selected crawler mode ('simple' or 'browser')
        """
        st.markdown("### 🚀 Crawler Engine")
        crawler_mode = st.radio(
            "Select Crawler Mode",
            ["⚡ Simple (HTTP) - Fast but may be blocked", "🌐 Browser (Playwright) - Bypasses bot detection"],
            help="Simple mode: Fast HTTP requests, may get 403 errors.\n"
                 "Browser mode: Slower but works with sites that block bots (requires Playwright)."
        )

        # Extract mode value
        crawler_mode_value = 'browser' if 'Browser' in crawler_mode else 'simple'
        
        # Show browser mode information (no parallel processing options)
        if crawler_mode_value == 'browser':
            st.info("""
            **Browser Mode Information:**
            - Uses Playwright for browser automation
            - Single-threaded sequential processing (thread-safe)
            - Browser instance reused for performance
            - Expected rate: 3-5 pages/minute
            - Requires: `pip install playwright && playwright install chromium`
            """)
        
        return crawler_mode_value

    @staticmethod
    def _render_default_config(available_countries):
        """Render default configuration"""
        # Get config manager for defaults
        config_mgr = get_config()

        max_pages_default = config_mgr.get('crawler.max_pages', 50)
        max_depth_default = config_mgr.get('crawler.max_depth', 3)
        delay_default = config_mgr.get('crawler.delay', 2.0)

        # Crawler engine mode selector (no parallel options for browser mode)
        crawler_mode_value = ConfigTab._render_crawler_mode_selector()

        st.markdown("---")

        st.info(f"""
        **Default Settings (from Global Config):**
        - Max Pages: {max_pages_default} per country
        - Max Depth: {max_depth_default} levels
        - Delay: {delay_default} seconds between requests
        - Saves to database with versioning
        """)

        # Just select countries
        default_country = ['canada'] if 'canada' in available_countries else (
            [available_countries[0]] if available_countries else []
        )

        countries = st.multiselect(
            "Select Countries to Crawl",
            available_countries,
            default=default_country,
            help="Choose which countries to crawl"
        )

        st.markdown("### 📦 Session Information")
        
        # Auto-generate default session name
        from datetime import datetime
        if 'session_name_input' not in st.session_state:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            country_names = '_'.join(countries[:2]) if countries else "Global"
            st.session_state.session_name_input = f"{country_names}_Crawl_{timestamp}"
            
        session_name = st.text_input(
            "Session Name",
            value=st.session_state.session_name_input,
            help="Name for this crawl session (for tracking and data selection)",
            key="default_session_name"
        )
        
        # Update session state
        st.session_state.session_name_input = session_name
        st.caption("💡 This session name will be used to group all pages from this crawl run")

        return {
            'countries': countries,
            'max_pages': max_pages_default,
            'max_depth': max_depth_default,
            'request_delay': delay_default,
            'crawler_mode': crawler_mode_value,
            'session_name': session_name,
            'mode': 'default'
        }

    @staticmethod
    def _render_custom_config(available_countries):
        """Render custom configuration with session state for defaults"""

        # Initialize session state defaults if not present
        if 'custom_config_defaults' not in st.session_state:
            st.session_state.custom_config_defaults = {
                'countries': ['canada'],
                'max_pages': 50,
                'max_depth': 3,
                'request_delay': 2.0
            }

        defaults = st.session_state.custom_config_defaults

        # Crawler engine mode selector (no parallel options for browser mode)
        crawler_mode_value = ConfigTab._render_crawler_mode_selector()

        st.markdown("---")
        st.markdown("### ⚙️ Crawl Settings")

        col1, col2 = st.columns(2)

        with col1:
            countries = st.multiselect(
                "Select Countries",
                available_countries,
                default=defaults['countries'],
                help="Countries to crawl",
                key="custom_countries"
            )

            max_pages = st.number_input(
                "Max Pages per Country",
                min_value=10,
                max_value=500,
                value=defaults['max_pages'],
                step=10,
                help="Maximum number of pages to crawl per country",
                key="custom_max_pages"
            )

        with col2:
            max_depth = st.slider(
                "Max Crawl Depth",
                min_value=1,
                max_value=5,
                value=defaults['max_depth'],
                help="How deep to follow links (1 = seed URLs only)",
                key="custom_max_depth"
            )

            request_delay = st.number_input(
                "Request Delay (seconds)",
                min_value=0.5,
                max_value=10.0,
                value=defaults['request_delay'],
                step=0.5,
                help="Delay between requests to avoid rate limiting",
                key="custom_request_delay"
            )

        st.markdown("### 📦 Session Information")
        
        # Auto-generate default session name
        from datetime import datetime
        if 'session_name_input_custom' not in st.session_state:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            country_names = '_'.join(countries[:2]) if countries else "Global"
            st.session_state.session_name_input_custom = f"{country_names}_Crawl_{timestamp}"
            
        session_name = st.text_input(
            "Session Name",
            value=st.session_state.session_name_input_custom,
            help="Name for this crawl session (for tracking and data selection)",
            key="custom_session_name"
        )
        
        # Update session state
        st.session_state.session_name_input_custom = session_name
        st.caption("💡 This session name will be used to group all pages from this crawl run")

        # Update defaults in session state
        st.session_state.custom_config_defaults.update({
            'countries': countries,
            'max_pages': max_pages,
            'max_depth': max_depth,
            'request_delay': request_delay
        })

        return {
            'countries': countries,
            'max_pages': max_pages,
            'max_depth': max_depth,
            'request_delay': request_delay,
            'crawler_mode': crawler_mode_value,
            'session_name': session_name,
            'mode': 'custom'
        }
