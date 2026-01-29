"""
Crawler Service Status Component

Displays the crawler service status indicator and provides instructions
when the service is unavailable.

**Feature: crawler-ui-integration**
**Requirements: 1.1, 1.2**
"""

from typing import Dict, Any, Optional
import streamlit as st

from services.crawler.client import CrawlerClient, CrawlerClientError


class ServiceStatus:
    """
    Component for displaying crawler service status.
    
    Provides visual indication of whether the crawler service is running
    and instructions for starting it when unavailable.
    
    **Requirements: 1.1** - Display service status indicator
    **Requirements: 1.2** - Show start instructions when unavailable
    """
    
    DEFAULT_SERVICE_URL = "http://localhost:8065"
    
    @staticmethod
    def check_service(base_url: Optional[str] = None) -> Dict[str, Any]:
        """
        Check the crawler service health and return status info.
        
        Args:
            base_url: Optional base URL for the crawler service.
                     Defaults to DEFAULT_SERVICE_URL.
        
        Returns:
            Dictionary with status information:
            - available: bool - Whether service is running
            - status: str - Status string ("running" or "unavailable")
            - message: str - Human-readable status message
            - health: dict - Health response from service (if available)
        
        **Requirements: 1.1** - Check service availability
        """
        url = base_url or ServiceStatus.DEFAULT_SERVICE_URL
        
        try:
            client = CrawlerClient(base_url=url, retry_count=1, timeout=5)
            
            if client.is_service_available():
                # Get detailed health info
                try:
                    health = client.get_health()
                except CrawlerClientError:
                    health = {"status": "healthy"}
                
                return {
                    "available": True,
                    "status": "running",
                    "message": "Crawler service is running",
                    "health": health
                }
            else:
                return {
                    "available": False,
                    "status": "unavailable",
                    "message": "Crawler service is not responding",
                    "health": None
                }
        except Exception:
            return {
                "available": False,
                "status": "unavailable",
                "message": "Cannot connect to crawler service",
                "health": None
            }
    
    @staticmethod
    def check_service_available(base_url: Optional[str] = None) -> bool:
        """
        Quick check if service is available (for caching).
        
        Args:
            base_url: Optional base URL for the crawler service.
        
        Returns:
            True if service is available, False otherwise.
        """
        status_info = ServiceStatus.check_service(base_url)
        return status_info["available"]
    
    @staticmethod
    def render_status_display(is_available: bool) -> None:
        """
        Render status display using pre-checked availability.
        
        Args:
            is_available: Whether service is available (from cache).
        """
        if is_available:
            st.success("✅ **Crawler Service:** Running")
        else:
            st.warning("⚠️ **Crawler Service:** Not Running")
            
            with st.expander("📋 How to start the crawler service", expanded=False):
                st.markdown("""
**Option 1: Using the batch file (Windows)**
```
start-crawler-service.bat
```

**Option 2: Using the shell script (Linux/Mac)**
```bash
./start-crawler-service.sh
```

**Option 3: Using Python directly**
```bash
python services/crawler/run_service.py
```

The service will start on `http://localhost:8065` by default.

**Note:** Browser crawling requires the crawler service to be running.
Simple HTTP crawling can work without the service.
""")

    @staticmethod
    def render(base_url: Optional[str] = None) -> bool:
        """
        Render the service status indicator in Streamlit.
        
        Displays a status indicator showing whether the crawler service
        is running. When unavailable, shows instructions for starting it.
        
        Args:
            base_url: Optional base URL for the crawler service.
        
        Returns:
            True if service is available, False otherwise.
        
        **Requirements: 1.1** - Display status indicator
        **Requirements: 1.2** - Show start instructions when unavailable
        """
        status_info = ServiceStatus.check_service(base_url)
        
        if status_info["available"]:
            # Service is running - show success indicator
            st.success("✅ **Crawler Service:** Running")
            
            # Optionally show health details
            health = status_info.get("health", {})
            if health and health.get("active_jobs") is not None:
                active_jobs = health.get("active_jobs", 0)
                if active_jobs > 0:
                    st.caption(f"📊 {active_jobs} active job(s)")
        else:
            # Service is not running - show warning with instructions
            st.warning("⚠️ **Crawler Service:** Not Running")
            
            with st.expander("📋 How to start the crawler service", expanded=False):
                st.markdown("""
**Option 1: Using the batch file (Windows)**
```
start-crawler-service.bat
```

**Option 2: Using the shell script (Linux/Mac)**
```bash
./start-crawler-service.sh
```

**Option 3: Using Python directly**
```bash
python services/crawler/run_service.py
```

The service will start on `http://localhost:8065` by default.

**Note:** Browser crawling requires the crawler service to be running.
Simple HTTP crawling can work without the service.
""")
        
        return status_info["available"]
    
    @staticmethod
    def render_compact(base_url: Optional[str] = None) -> bool:
        """
        Render a compact version of the service status indicator.
        
        Shows just the status without the expandable instructions.
        Useful for embedding in other components.
        
        Args:
            base_url: Optional base URL for the crawler service.
        
        Returns:
            True if service is available, False otherwise.
        """
        status_info = ServiceStatus.check_service(base_url)
        
        if status_info["available"]:
            st.markdown("🟢 Service: **Running**")
        else:
            st.markdown("🔴 Service: **Not Running**")
        
        return status_info["available"]
