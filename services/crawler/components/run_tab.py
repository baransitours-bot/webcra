"""
Crawler Run Tab Component - Updated to use Crawler Service Client

Supports two modes:
1. Service Mode: Uses the crawler service API (recommended for browser crawling)
2. Direct Mode: Uses the crawler directly (legacy, for simple HTTP crawling)

Mode Selection Logic:
- Browser mode + service available = automatic service mode
- Browser mode + service unavailable = disabled (cannot start)
- Simple mode + service available = user choice (service or direct)
- Simple mode + service unavailable = direct mode only

**Feature: crawler-service-separation, crawler-ui-integration**
**Requirements: 1.1, 2.1, 2.2, 3.1, 3.2, 3.3**
"""

import time
import streamlit as st
from shared.components import ProgressDisplay, LogViewer
from services.crawler.interface import CrawlerController
from services.crawler.browser_engine import BrowserCrawlerError
from services.crawler.client import (
    CrawlerClient, 
    CrawlerClientError, 
    ConnectionFailedError,
    JobNotFoundError,
    JobStatus
)
from shared.service_config import get_service_config
from shared.logger import setup_logger


# Error type to user-friendly message mapping
BROWSER_ERROR_MESSAGES = {
    'threading': (
        "🔴 Threading Error",
        "The browser crawler encountered a threading issue. "
        "This is typically caused by incorrect Playwright usage. "
        "The system uses single-threaded processing to avoid this issue."
    ),
    'initialization': (
        "🔴 Browser Initialization Failed",
        "Failed to start the browser. Please ensure Playwright is installed correctly:\n"
        "1. Run: `pip install playwright`\n"
        "2. Run: `playwright install chromium`"
    ),
    'installation': (
        "🔴 Playwright Not Installed",
        "Playwright is not installed or not configured properly.\n"
        "Please run:\n"
        "1. `pip install playwright`\n"
        "2. `playwright install chromium`"
    ),
    'browser_launch': (
        "🔴 Browser Launch Failed",
        "Failed to launch the browser. This could be due to:\n"
        "- Missing browser binaries (run `playwright install chromium`)\n"
        "- Insufficient system resources\n"
        "- Permission issues"
    ),
    'not_initialized': (
        "🔴 Browser Not Ready",
        "The browser was not properly initialized before crawling. "
        "This is an internal error - please try again."
    ),
    'startup': (
        "🔴 Browser Startup Error",
        "An error occurred while starting the browser. "
        "Please check the logs for more details."
    ),
    'crawl': (
        "🔴 Crawling Error",
        "An error occurred during the crawling process. "
        "Please check the logs for more details."
    ),
    'unexpected': (
        "🔴 Unexpected Error",
        "An unexpected error occurred. Please check the logs for more details."
    ),
    'general': (
        "🔴 Browser Crawler Error",
        "An error occurred in the browser crawler. Please check the logs for more details."
    )
}


class RunTab:
    """Handles crawler execution UI with service client support"""

    # Default crawler service URL
    DEFAULT_SERVICE_URL = "http://localhost:8065"

    @staticmethod
    def render(config: dict, service_available: bool = False):
        """Render run tab"""
        st.subheader("▶️ Run Crawler")

        # Show current config
        st.markdown("#### 📋 Current Configuration")
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Countries", len(config['countries']))
        with col2:
            st.metric("Max Pages", config['max_pages'])
        with col3:
            st.metric("Max Depth", config['max_depth'])
        with col4:
            st.metric("Delay", f"{config['request_delay']}s")

        st.markdown("**Selected Countries:**")
        st.write(", ".join([c.title() for c in config['countries']]))
        
        # Show crawler mode with appropriate warning for browser mode
        crawler_mode = config.get('crawler_mode', 'simple')
        
        st.markdown("---")
        
        # Execution mode selection using the mode selection logic
        st.markdown("#### 🔧 Execution Mode")
        
        # Check if service is available
        # service_available = RunTab._check_service_available()
        
        # Apply mode selection logic
        # **Requirements: 3.1, 3.2, 3.3**
        execution_mode, can_start = RunTab.determine_execution_mode(
            crawler_mode=crawler_mode,
            service_available=service_available
        )
        
        # Display mode selection UI based on crawler mode
        if crawler_mode == 'browser':
            if service_available:
                # **Requirements: 3.1** - Browser mode + service available = automatic service mode
                st.success("✅ Crawler service is running. Using service mode for browser crawling.")
            else:
                # **Requirements: 3.2** - Browser mode + service unavailable = disabled
                st.error(
                    "🔴 **Crawler service not running.** Browser mode requires the crawler service.\n\n"
                    "Start the service with: `python services/crawler/run_service.py`\n\n"
                    "Or switch to Simple (HTTP) mode in the Configuration tab."
                )
        else:
            # **Requirements: 3.3** - Simple mode allows user choice
            if service_available:
                use_service = st.checkbox(
                    "Use Crawler Service",
                    value=False,
                    help="Use the crawler service API instead of direct crawling"
                )
                if use_service:
                    execution_mode = 'service'
                else:
                    execution_mode = 'direct'
            else:
                execution_mode = 'direct'
                st.info("🌐 Using direct crawling mode (crawler service not running)")

        st.markdown("---")

        # Run button - disabled when browser mode + service unavailable
        # **Requirements: 3.2** - Disable start button when browser mode + service unavailable
        if st.button(
            "▶️ Start Crawling", 
            type="primary", 
            width="stretch",
            disabled=not can_start
        ):
            if execution_mode == 'service':
                RunTab._execute_crawl_via_service(config)
            else:
                RunTab._execute_crawl_direct(config)
        
        # Show reason why button is disabled
        if not can_start:
            st.caption("⚠️ Start button is disabled because browser mode requires the crawler service to be running.")

    @staticmethod
    def determine_execution_mode(crawler_mode: str, service_available: bool) -> tuple:
        """
        Determine the execution mode based on crawler mode and service availability.
        
        Implements the mode selection logic:
        - Browser mode + service available = service mode, can start
        - Browser mode + service unavailable = disabled, cannot start
        - Simple mode + service available = user choice (default: direct), can start
        - Simple mode + service unavailable = direct mode, can start
        
        Args:
            crawler_mode: The crawler mode ('browser' or 'simple')
            service_available: Whether the crawler service is available
            
        Returns:
            Tuple of (execution_mode, can_start):
            - execution_mode: 'service', 'direct', or 'disabled'
            - can_start: Boolean indicating if crawling can be started
        
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.1, 3.2, 3.3**
        """
        if crawler_mode == 'browser':
            if service_available:
                # **Requirements: 3.1** - Browser + available = service mode
                return ('service', True)
            else:
                # **Requirements: 3.2** - Browser + unavailable = disabled
                return ('disabled', False)
        else:
            # Simple mode
            # **Requirements: 3.3** - Simple mode allows both service and direct
            if service_available:
                # Default to direct, but user can choose service via checkbox
                return ('direct', True)
            else:
                return ('direct', True)

    @staticmethod
    def _check_service_available() -> bool:
        """Check if the crawler service is available."""
        try:
            client = CrawlerClient(base_url=RunTab.DEFAULT_SERVICE_URL)
            return client.is_service_available()
        except Exception:
            return False

    @staticmethod
    def _execute_crawl_via_service(config: dict):
        """
        Execute crawling via the crawler service API.
        
        **Requirements: 1.1** - Send crawl request from Streamlit
        **Requirements: 2.1, 2.2** - Poll for status and display progress
        """
        progress = ProgressDisplay()
        logger = LogViewer(max_lines=30, expanded=True)
        ui_logger = setup_logger('crawler_ui')
        
        try:
            logger.add_info("Connecting to crawler service...")
            client = CrawlerClient(base_url=RunTab.DEFAULT_SERVICE_URL)
            
            # Verify service is available
            if not client.is_service_available():
                logger.add_error("Crawler service is not available")
                st.error(
                    "**Crawler service is not running.**\n\n"
                    "Start the service with: `python services/crawler/run_service.py`"
                )
                return
            
            logger.add_success("Connected to crawler service")
            
            # Load countries from centralized config
            config_loader = get_service_config()
            all_countries = config_loader.get_countries()
            
            # Prepare countries to crawl
            countries_to_crawl = []
            for country_code in config['countries']:
                if country_code in all_countries:
                    country_info = all_countries[country_code]
                    countries_to_crawl.append({
                        'name': country_info['name'],
                        'code': country_code,
                        'seed_urls': country_info['seed_urls']
                    })
            
            if not countries_to_crawl:
                logger.add_error("No valid countries found")
                st.error("No valid countries found in configuration")
                return
            
            logger.add_info(f"Starting crawl for {len(countries_to_crawl)} countries...")
            
            # SESSION TRACKING: Get session name from config
            session_name = config.get('session_name', 'Untitled Session')
            logger.add_info(f"📦 Session Name: {session_name}")
            
            # Track jobs
            job_ids = []
            total_countries = len(countries_to_crawl) 
            total_pages_saved = 0
            errors_encountered = []
            session_id = None
            
            # Start jobs for each country
            for i, country_data in enumerate(countries_to_crawl):
                country_name = country_data['name']
                seed_urls = country_data['seed_urls']
                
                logger.add_info(f"\n{'='*50}")
                logger.add_info(f"Starting crawl for {country_name}...")
                
                try:
                    job_id = client.start_crawl(
                        country=country_name,
                        seed_urls=seed_urls,
                        max_pages=config['max_pages'],
                        max_depth=config['max_depth'],
                        session_name=session_name,  # NEW: Pass session name
                        crawler_mode=config.get('crawler_mode', 'browser'),
                        delay=config.get('request_delay', 2.0),
                        timeout=config.get('page_timeout', 30000)
                    )
                    job_ids.append((country_name, job_id))
                    logger.add_success(f"Job started: {job_id}")
                    
                    # Store session ID from the first job (they all share the same session name)
                    # The service will assign the same session ID if the name matches a recently created one,
                    # or it will return the session ID in the response if we updated the API.
                    # For now, we'll get it from the job status later.
                    
                except CrawlerClientError as e:
                    logger.add_error(f"Failed to start job for {country_name}: {e.message}")
                    errors_encountered.append((country_name, str(e.message)))
                    continue
            
            if not job_ids:
                logger.add_error("No jobs were started successfully")
                st.error("Failed to start any crawl jobs")
                return
            
            # Poll for job completion
            logger.add_info(f"\nMonitoring {len(job_ids)} jobs...")
            
            completed_jobs = set()
            
            while len(completed_jobs) < len(job_ids):
                for country_name, job_id in job_ids:
                    if job_id in completed_jobs:
                        continue
                    
                    try:
                        status = client.get_status(job_id)
                        
                        # SESSION TRACKING: Capture and display session ID
                        if not session_id and status.session_id:
                            session_id = status.session_id
                            logger.add_info(f"🆔 Session ID: {session_id}")
                            st.info(f"📊 Tracking Session: **{session_name}** (`{session_id}`)")

                        # Update progress display
                        progress_msg = f"{country_name}: {status.status}"
                        if status.is_running:
                            progress_msg += f" ({status.pages_crawled} pages)"
                            if status.current_url:
                                logger.add_info(f"  Crawling: {status.current_url[:60]}...")
                        
                        progress.update(
                            len(completed_jobs),
                            len(job_ids),
                            progress_msg
                        )
                        
                        if status.is_finished:
                            completed_jobs.add(job_id)
                            
                            if status.is_completed:
                                total_pages_saved += status.pages_saved
                                logger.add_success(
                                    f"✓ {country_name}: {status.pages_saved} pages saved"
                                )
                            elif status.is_failed:
                                error_msg = status.error or "Unknown error"
                                logger.add_error(f"✗ {country_name}: {error_msg}")
                                errors_encountered.append((country_name, error_msg))
                            elif status.is_cancelled:
                                logger.add_warning(f"⚠ {country_name}: Job cancelled")
                    
                    except JobNotFoundError as e:
                        logger.add_error(f"Job lost for {country_name} (server restart?): {e.message}")
                        errors_encountered.append((country_name, "Job lost - server likely restarted"))
                        completed_jobs.add(job_id)

                    except CrawlerClientError as e:
                        logger.add_error(f"Error checking status for {country_name}: {e.message}")
                
                # Wait before next poll
                if len(completed_jobs) < len(job_ids):
                    time.sleep(2.0)
            
            # Final summary
            logger.add_info(f"\n{'='*50}")
            logger.add_success(f"✅ Crawling complete!")
            logger.add_info(f"Total pages saved: {total_pages_saved}")
            logger.add_info(f"Jobs completed: {len(completed_jobs)}")
            
            progress.complete(f"✅ Completed! {total_pages_saved} pages saved")
            
            # Show success or partial success message
            if errors_encountered:
                st.warning(
                    f"⚠️ Crawled {len(job_ids)} countries with {len(errors_encountered)} errors. "
                    f"Saved {total_pages_saved} pages total."
                )
                with st.expander("🔍 Error Summary"):
                    for country, error in errors_encountered:
                        st.markdown(f"**{country}**: {error[:200]}...")
            else:
                st.success(f"✅ Crawled {len(job_ids)} countries, saved {total_pages_saved} pages")
        
        except ConnectionFailedError as e:
            ui_logger.error(f"Connection to crawler service failed: {e.message}")
            logger.add_error(f"Connection failed: {e.message}")
            st.error(
                "**Failed to connect to crawler service.**\n\n"
                "Make sure the service is running: `python services/crawler/run_service.py`"
            )
        
        except Exception as e:
            error_str = str(e) if str(e) else f"{type(e).__name__}: {repr(e)}"
            ui_logger.error(f"Crawling failed: {error_str}")
            logger.add_error(f"Crawling failed: {error_str}")
            st.error(f"**Error**: {error_str}")

    @staticmethod
    def _format_browser_error(error: BrowserCrawlerError) -> tuple:
        """
        Format a BrowserCrawlerError into user-friendly display components.
        
        Args:
            error: The BrowserCrawlerError to format
            
        Returns:
            Tuple of (title, message, technical_details)
        """
        error_type = getattr(error, 'error_type', 'general')
        title, message = BROWSER_ERROR_MESSAGES.get(
            error_type, 
            BROWSER_ERROR_MESSAGES['general']
        )
        
        # Build technical details
        technical_details = f"Error Type: {error_type}\n"
        technical_details += f"Message: {error.message}\n"
        
        if error.original_error:
            technical_details += f"Original Error: {type(error.original_error).__name__}: {error.original_error}"
        
        return title, message, technical_details

    @staticmethod
    def _display_browser_error(error: BrowserCrawlerError, logger: LogViewer):
        """
        Display a browser crawler error with user-friendly formatting.
        
        Args:
            error: The BrowserCrawlerError to display
            logger: LogViewer instance for logging
        """
        title, message, technical_details = RunTab._format_browser_error(error)
        
        # Log the error
        logger.add_error(f"{title}")
        logger.add_error(f"  {error.message}")
        
        # Display user-friendly error in UI
        st.error(f"**{title}**\n\n{message}")
        
        # Show technical details in expander for debugging
        with st.expander("🔧 Technical Details (for debugging)"):
            st.code(technical_details, language="text")

    @staticmethod
    def _execute_crawl_direct(config: dict):
        """Execute the crawling process directly using Controller (legacy mode)"""
        progress = ProgressDisplay()
        logger = LogViewer(max_lines=30, expanded=True)
        ui_logger = setup_logger('crawler_ui')

        try:
            # Get crawler mode from config
            crawler_mode = config.get('crawler_mode', 'simple')

            logger.add_info("Initializing crawler controller...")
            logger.add_info(f"Crawler mode: {crawler_mode.upper()}")
            ui_logger.info(f"Starting crawl with mode: {crawler_mode}")

            # Initialize controller with mode
            try:
                controller = CrawlerController(mode=crawler_mode)
                logger.add_success("Controller initialized")
            except BrowserCrawlerError as e:
                ui_logger.error(f"Browser crawler initialization failed: {e.message}")
                RunTab._display_browser_error(e, logger)
                return
            except ValueError as e:
                logger.add_error(f"Invalid configuration: {str(e)}")
                st.error(f"Configuration Error: {str(e)}")
                return

            # Update config
            crawler_config = controller.get_config()
            crawler_config['crawling']['max_pages_per_country'] = config['max_pages']
            crawler_config['crawling']['max_depth'] = config['max_depth']
            crawler_config['crawling']['delay_between_requests'] = config['request_delay']

            logger.add_info(f"Max pages: {config['max_pages']}")
            logger.add_info(f"Max depth: {config['max_depth']}")
            logger.add_info(f"Request delay: {config['request_delay']}s")

            # SESSION TRACKING: Create session for direct crawl
            session_name = config.get('session_name', 'Untitled Direct Session')
            logger.add_info(f"📦 Session Name: {session_name}")
            
            from shared.database import Database
            db = Database()
            session_id = db.create_crawl_session(session_name)
            logger.add_info(f"🆔 Session ID: {session_id}")
            st.info(f"📊 Tracking Session: **{session_name}** (`{session_id}`)")

            # Load countries from centralized config
            config_loader = get_service_config()
            all_countries = config_loader.get_countries()

            # Prepare countries to crawl
            countries_to_crawl = []
            for country_code in config['countries']:
                if country_code in all_countries:
                    country_info = all_countries[country_code]
                    countries_to_crawl.append({
                        'name': country_info['name'],
                        'seed_urls': country_info['seed_urls']
                    })

            if not countries_to_crawl:
                logger.add_error("No valid countries found")
                st.error("No valid countries found in configuration")
                return

            logger.add_info(f"Crawling {len(countries_to_crawl)} countries...")

            # Tracking
            total_countries = len(countries_to_crawl)
            current_country_idx = [0]  # Use list for mutable closure
            total_pages = [0]
            errors_encountered = []

            # Define callbacks
            def on_start(country):
                current_country_idx[0] += 1
                logger.add_info(f"\n{'='*50}")
                logger.add_info(f"Crawling {country}...")
                progress.update(
                    current_country_idx[0] - 1,
                    total_countries,
                    f"Crawling {country}"
                )

            def on_complete(country, result):
                pages = result.get('pages_saved', 0)
                total_pages[0] += pages
                logger.add_success(f"✓ {country}: {pages} pages saved")
                progress.update(
                    current_country_idx[0],
                    total_countries,
                    f"Completed {country}"
                )
                
                # Log any errors from the result
                if result.get('errors'):
                    for err in result['errors']:
                        logger.add_warning(f"  Warning: {err[:100]}...")

            def on_error(country, error):
                """Handle errors with user-friendly messages"""
                errors_encountered.append((country, error))
                
                # Check if this is a browser-specific error message
                error_lower = str(error).lower()
                if 'thread' in error_lower or 'cannot switch' in error_lower:
                    logger.add_error(f"✗ {country}: Threading error in browser crawler")
                    logger.add_error(f"  The browser crawler uses single-threaded processing.")
                elif 'playwright' in error_lower:
                    logger.add_error(f"✗ {country}: Playwright error")
                    logger.add_error(f"  Ensure Playwright is installed: pip install playwright && playwright install chromium")
                elif 'initialization' in error_lower or 'not initialized' in error_lower:
                    logger.add_error(f"✗ {country}: Browser initialization failed")
                else:
                    logger.add_error(f"✗ {country}: {error}")

            # Crawl with progress
            results = controller.crawl_with_progress(
                countries_to_crawl,
                session_id=session_id,  # NEW: Pass session ID
                on_start=on_start,
                on_complete=on_complete,
                on_error=on_error
            )

            # Update session status when done
            db.update_crawl_session_status(session_id, "completed")

            # Final summary
            logger.add_info(f"\n{'='*50}")
            logger.add_success(f"✅ Crawling complete!")
            logger.add_info(f"Total pages saved: {total_pages[0]}")
            logger.add_info(f"Countries crawled: {len(results)}")
            
            # Show success or partial success message
            if errors_encountered:
                st.warning(f"⚠️ Crawled {len(results)} countries with {len(errors_encountered)} errors. "
                          f"Saved {total_pages[0]} pages total.")
                
                # Show error summary
                with st.expander("🔍 Error Summary"):
                    for country, error in errors_encountered:
                        st.markdown(f"**{country}**: {error[:200]}...")
            else:
                st.success(f"✅ Crawled {len(results)} countries, saved {total_pages[0]} pages")

        except BrowserCrawlerError as e:
            # Handle browser-specific errors with user-friendly display
            ui_logger.error(f"Browser crawler error: {e.message}")
            RunTab._display_browser_error(e, logger)
            if 'session_id' in locals():
                db.update_crawl_session_status(session_id, "failed")
            
        except Exception as e:
            # Handle unexpected errors
            error_str = str(e) if str(e) else f"{type(e).__name__}: {repr(e)}"
            ui_logger.error(f"Crawling failed with unexpected error: {error_str}")
            logger.add_error(f"Crawling failed: {error_str}")
            if 'session_id' in locals():
                db.update_crawl_session_status(session_id, "failed")
            
            # Check for threading-related errors in the message
            if 'thread' in error_str.lower() or 'cannot switch' in error_str.lower():
                st.error("**🔴 Threading Error**\n\n"
                        "A threading error occurred. The browser crawler uses single-threaded "
                        "processing to avoid this issue. Please try again.")
            else:
                st.error(f"**Error**: {error_str}")
