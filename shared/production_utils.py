"""
Production Utilities - Error handling, logging, and monitoring
"""

import streamlit as st
import logging
import functools
from typing import Callable, Any
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def handle_errors(func: Callable) -> Callable:
    """
    Decorator for production error handling in Streamlit pages.
    Catches exceptions and displays user-friendly error messages.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {str(e)}", exc_info=True)
            st.error(f"⚠️ An error occurred: {str(e)}")

            with st.expander("🔍 Error Details (for debugging)"):
                st.code(f"""
Error Type: {type(e).__name__}
Error Message: {str(e)}
Function: {func.__name__}
Time: {datetime.now().isoformat()}
                """)

            return None
    return wrapper


def safe_db_operation(operation: Callable, error_message: str = "Database operation failed") -> Any:
    """
    Safe wrapper for database operations.
    Returns None on error and displays error message.
    """
    try:
        return operation()
    except Exception as e:
        logger.error(f"Database error: {str(e)}", exc_info=True)
        st.error(f"❌ {error_message}: {str(e)}")
        return None


def check_service_health(service_url: str, service_name: str, timeout: int = 2) -> bool:
    """
    Check if a service is healthy.
    Returns True if healthy, False otherwise.
    """
    try:
        import requests
        response = requests.get(f"{service_url}/health", timeout=timeout)
        return response.status_code == 200
    except Exception as e:
        logger.warning(f"{service_name} health check failed: {str(e)}")
        return False


def display_service_status(service_url: str, service_name: str, port: int):
    """
    Display service status in a Streamlit component.
    """
    is_healthy = check_service_health(service_url, service_name)

    if is_healthy:
        st.success(f"✅ **{service_name}** running on port {port}")
    else:
        st.error(f"❌ **{service_name}** not running")
        st.caption(f"Start with: `start-{service_name.lower().replace(' ', '-')}.bat`")


def require_service(service_url: str, service_name: str) -> bool:
    """
    Check if a required service is running.
    If not, display error and return False.
    """
    if not check_service_health(service_url, service_name):
        st.error(f"⚠️ {service_name} is required but not running")
        st.info(f"""
        **To start {service_name}:**

        ```bash
        # Windows
        start-{service_name.lower().replace(' ', '-')}.bat

        # Linux/Mac
        ./start-{service_name.lower().replace(' ', '-')}.sh
        ```
        """)
        return False
    return True


def require_api_key(config) -> bool:
    """
    Check if API key is configured.
    If not, display error and return False.
    """
    if not config.get_api_key():
        st.error("⚠️ LLM API Key is required for this feature")
        st.info("""
        **Configure API Key:**

        1. Go to ⚙️ Settings page (in sidebar)
        2. Navigate to "Environment (.env)" tab
        3. Add your API key and save

        **Get FREE OpenRouter key:** https://openrouter.ai/keys
        """)
        return False
    return True


def format_timestamp(dt) -> str:
    """Format datetime for display"""
    if dt is None:
        return "Never"
    if isinstance(dt, str):
        try:
            from dateutil import parser
            dt = parser.parse(dt)
        except:
            return dt
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_number(num: int) -> str:
    """Format large numbers with commas"""
    return f"{num:,}"


class ProgressTracker:
    """
    Production-ready progress tracker for long-running operations.
    """
    def __init__(self, total: int, description: str = "Processing"):
        self.total = total
        self.description = description
        self.progress_bar = st.progress(0)
        self.status_text = st.empty()
        self.current = 0

    def update(self, increment: int = 1, status: str = None):
        """Update progress"""
        self.current += increment
        progress = min(self.current / self.total, 1.0) if self.total > 0 else 0
        self.progress_bar.progress(progress)

        if status:
            self.status_text.text(f"{self.description}: {status} ({self.current}/{self.total})")
        else:
            self.status_text.text(f"{self.description}: {self.current}/{self.total}")

    def complete(self, message: str = "Completed"):
        """Mark as complete"""
        self.progress_bar.progress(1.0)
        self.status_text.success(f"✅ {message}")

    def error(self, message: str):
        """Mark as error"""
        self.status_text.error(f"❌ {message}")


def validate_mysql_connection(db) -> bool:
    """
    Validate MySQL connection and display status.
    """
    try:
        with db.get_connection() as conn:
            result = conn.execute(st.text("SELECT 1"))
            result.fetchone()
        st.success("✅ Database connection healthy")
        return True
    except Exception as e:
        st.error(f"❌ Database connection failed: {str(e)}")
        st.info("""
        **Check MySQL Configuration:**

        1. Ensure MySQL is running
        2. Verify credentials in .env file:
           - DB_HOST
           - DB_PORT
           - DB_USER
           - DB_PASSWORD
           - DB_NAME
        3. Ensure database exists
        """)
        return False


def create_backup_warning():
    """Display backup warning for destructive operations"""
    st.warning("""
    ⚠️ **Important: Backup Recommendation**

    Before performing destructive operations, consider backing up your database:

    ```bash
    mysqldump -u root -p immigration_data_pool > backup_$(date +%Y%m%d).sql
    ```
    """)
