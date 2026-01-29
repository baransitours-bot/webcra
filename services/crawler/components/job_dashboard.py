"""
Crawler Job Dashboard Component

Displays all crawler jobs with their statuses, progress indicators,
and provides controls for managing jobs (e.g., cancel pending jobs).

**Feature: crawler-ui-integration**
**Requirements: 2.1, 2.2, 2.3, 4.1, 4.2, 4.3**
"""

import time
from typing import List, Optional, Dict, Any
import streamlit as st

from services.crawler.client import (
    CrawlerClient,
    CrawlerClientError,
    ConnectionFailedError,
    JobNotFoundError,
    JobCancellationError,
    JobStatus
)


# Session state keys for auto-refresh
_AUTO_REFRESH_KEY = "job_dashboard_auto_refresh"
_LAST_REFRESH_KEY = "job_dashboard_last_refresh"
_POLL_INTERVAL_KEY = "job_dashboard_poll_interval"

# Default polling interval in seconds
DEFAULT_POLL_INTERVAL = 2.0


class JobDashboard:
    """
    Component for displaying and managing crawler jobs.
    
    Provides a dashboard view of all jobs with status indicators,
    progress bars, and controls for job management.
    
    **Requirements: 2.1** - Display job dashboard with all jobs
    **Requirements: 2.2** - Provide cancel button for pending jobs
    **Requirements: 2.3** - Show pages crawled, saved, current URL, progress
    **Requirements: 4.1** - Poll for status updates every 2 seconds
    **Requirements: 4.2** - Display current URL, pages crawled, progress bar
    **Requirements: 4.3** - Show progress for each job
    """
    
    DEFAULT_SERVICE_URL = "http://localhost:8065"
    
    # Status display configuration
    STATUS_ICONS = {
        "pending": "⏳",
        "running": "🔄",
        "completed": "✅",
        "failed": "❌",
        "cancelled": "🚫"
    }
    
    STATUS_COLORS = {
        "pending": "orange",
        "running": "blue",
        "completed": "green",
        "failed": "red",
        "cancelled": "gray"
    }
    
    @staticmethod
    def has_active_jobs(jobs: List[JobStatus]) -> bool:
        """
        Check if there are any active (pending or running) jobs.
        
        Args:
            jobs: List of JobStatus objects.
        
        Returns:
            True if there are pending or running jobs, False otherwise.
        
        **Requirements: 4.1** - Determine when to poll for updates
        """
        return any(job.is_pending or job.is_running for job in jobs)
    
    @staticmethod
    def should_auto_refresh(jobs: List[JobStatus], poll_interval: float = DEFAULT_POLL_INTERVAL) -> bool:
        """
        Determine if auto-refresh should trigger based on active jobs and time elapsed.
        
        Args:
            jobs: List of JobStatus objects.
            poll_interval: Polling interval in seconds.
        
        Returns:
            True if auto-refresh should trigger, False otherwise.
        
        **Requirements: 4.1** - Poll for status updates every 2 seconds
        **Requirements: 4.3** - Stop polling when all jobs are finished
        """
        # Check if auto-refresh is enabled
        if not st.session_state.get(_AUTO_REFRESH_KEY, False):
            return False
        
        # Check if there are active jobs
        if not JobDashboard.has_active_jobs(jobs):
            # Disable auto-refresh when all jobs are finished
            st.session_state[_AUTO_REFRESH_KEY] = False
            return False
        
        # Check if enough time has passed since last refresh
        last_refresh = st.session_state.get(_LAST_REFRESH_KEY, 0)
        current_time = time.time()
        
        if current_time - last_refresh >= poll_interval:
            st.session_state[_LAST_REFRESH_KEY] = current_time
            return True
        
        return False
    
    @staticmethod
    def enable_auto_refresh(poll_interval: float = DEFAULT_POLL_INTERVAL) -> None:
        """
        Enable auto-refresh for the job dashboard.
        
        Args:
            poll_interval: Polling interval in seconds.
        
        **Requirements: 4.1** - Enable polling mechanism
        """
        st.session_state[_AUTO_REFRESH_KEY] = True
        st.session_state[_POLL_INTERVAL_KEY] = poll_interval
        st.session_state[_LAST_REFRESH_KEY] = time.time()
    
    @staticmethod
    def disable_auto_refresh() -> None:
        """
        Disable auto-refresh for the job dashboard.
        
        **Requirements: 4.3** - Stop polling when requested
        """
        st.session_state[_AUTO_REFRESH_KEY] = False
    
    @staticmethod
    def is_auto_refresh_enabled() -> bool:
        """
        Check if auto-refresh is currently enabled.
        
        Returns:
            True if auto-refresh is enabled, False otherwise.
        """
        return st.session_state.get(_AUTO_REFRESH_KEY, False)
    
    @staticmethod
    def get_jobs(base_url: Optional[str] = None) -> List[JobStatus]:
        """
        Fetch all jobs from the crawler service.
        
        Args:
            base_url: Optional base URL for the crawler service.
        
        Returns:
            List of JobStatus objects, empty list if service unavailable.
        
        **Requirements: 2.1** - Fetch all jobs for display
        """
        url = base_url or JobDashboard.DEFAULT_SERVICE_URL
        
        try:
            client = CrawlerClient(base_url=url, retry_count=1, timeout=5)
            return client.list_jobs()
        except (ConnectionFailedError, CrawlerClientError):
            return []
        except Exception:
            return []
    
    @staticmethod
    def cancel_job(job_id: str, base_url: Optional[str] = None) -> Dict[str, Any]:
        """
        Cancel a pending job.
        
        Args:
            job_id: ID of the job to cancel.
            base_url: Optional base URL for the crawler service.
        
        Returns:
            Dictionary with result:
            - success: bool - Whether cancellation succeeded
            - message: str - Human-readable result message
        
        **Requirements: 2.2** - Cancel pending jobs
        """
        url = base_url or JobDashboard.DEFAULT_SERVICE_URL
        
        try:
            client = CrawlerClient(base_url=url, retry_count=1, timeout=5)
            client.cancel_job(job_id)
            return {
                "success": True,
                "message": f"Job {job_id} cancelled successfully"
            }
        except JobNotFoundError:
            return {
                "success": False,
                "message": f"Job {job_id} not found"
            }
        except JobCancellationError as e:
            return {
                "success": False,
                "message": str(e.message)
            }
        except ConnectionFailedError:
            return {
                "success": False,
                "message": "Cannot connect to crawler service"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Error cancelling job: {str(e)}"
            }
    
    @staticmethod
    def render_job_card(job: JobStatus) -> Optional[str]:
        """
        Render a single job card with status and controls.
        
        Args:
            job: JobStatus object to render.
        
        Returns:
            Job ID if cancel was requested, None otherwise.
        
        **Requirements: 2.2** - Cancel button for pending jobs
        **Requirements: 2.3** - Show progress details
        """
        cancel_requested = None
        
        # Get status icon and color
        icon = JobDashboard.STATUS_ICONS.get(job.status, "❓")
        
        # Create card container
        with st.container():
            # Header row with status and country
            col1, col2, col3 = st.columns([3, 2, 1])
            
            with col1:
                st.markdown(f"**{icon} {job.country}**")
                st.caption(f"Job ID: `{job.job_id[:8]}...`")
            
            with col2:
                st.markdown(f"Status: **{job.status.upper()}**")
                if job.started_at:
                    st.caption(f"Started: {job.started_at[:19]}")
            
            with col3:
                # Cancel button for pending jobs only
                if job.is_pending:
                    if st.button("🚫 Cancel", key=f"cancel_{job.job_id}", type="secondary"):
                        cancel_requested = job.job_id
            
            # Progress section
            if job.is_running or job.is_completed or job.is_failed:
                # Progress bar
                progress_value = min(job.progress_percent / 100.0, 1.0)
                st.progress(progress_value, text=f"{job.progress_percent:.1f}%")
                
                # Stats row
                stat_col1, stat_col2, stat_col3 = st.columns(3)
                
                with stat_col1:
                    st.metric("Pages Crawled", job.pages_crawled)
                
                with stat_col2:
                    st.metric("Pages Saved", job.pages_saved)
                
                with stat_col3:
                    if job.is_running and job.current_url:
                        # Truncate long URLs
                        display_url = job.current_url
                        if len(display_url) > 40:
                            display_url = display_url[:37] + "..."
                        st.caption(f"Current: {display_url}")
                    elif job.completed_at:
                        st.caption(f"Completed: {job.completed_at[:19]}")
            
            # Error display for failed jobs
            if job.is_failed and job.error:
                st.error(f"Error: {job.error[:200]}")
            
            st.divider()
        
        return cancel_requested
    
    @staticmethod
    def render(base_url: Optional[str] = None) -> None:
        """
        Render the complete job dashboard.
        
        Displays all jobs with their statuses and provides
        controls for job management. Includes auto-refresh
        functionality for active jobs.
        
        Args:
            base_url: Optional base URL for the crawler service.
        
        **Requirements: 2.1** - Display job dashboard
        **Requirements: 2.2** - Cancel button for pending jobs
        **Requirements: 2.3** - Show job details
        **Requirements: 4.1** - Poll for status updates every 2 seconds
        **Requirements: 4.2** - Display current URL, pages crawled, progress bar
        **Requirements: 4.3** - Show progress for each job
        """
        st.subheader("📊 Job Dashboard")
        
        # Fetch jobs
        jobs = JobDashboard.get_jobs(base_url)
        
        if not jobs:
            st.info("No crawler jobs found. Start a crawl to see jobs here.")
            return
        
        # Summary stats
        total_jobs = len(jobs)
        pending_count = sum(1 for j in jobs if j.is_pending)
        running_count = sum(1 for j in jobs if j.is_running)
        completed_count = sum(1 for j in jobs if j.is_completed)
        failed_count = sum(1 for j in jobs if j.is_failed)
        
        # Stats row
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("Total Jobs", total_jobs)
        with col2:
            st.metric("⏳ Pending", pending_count)
        with col3:
            st.metric("🔄 Running", running_count)
        with col4:
            st.metric("✅ Completed", completed_count)
        with col5:
            st.metric("❌ Failed", failed_count)
        
        st.divider()
        
        # Filter and refresh controls
        filter_col1, filter_col2, filter_col3 = st.columns([2, 1, 1])
        
        with filter_col1:
            status_filter = st.multiselect(
                "Filter by status",
                options=["pending", "running", "completed", "failed", "cancelled"],
                default=["pending", "running"],
                key="job_status_filter"
            )
        
        with filter_col2:
            if st.button("🔄 Refresh", key="refresh_jobs"):
                st.rerun()
        
        with filter_col3:
            # Auto-refresh toggle
            # **Requirements: 4.1** - Poll for status updates every 2 seconds
            has_active = JobDashboard.has_active_jobs(jobs)
            auto_refresh_enabled = JobDashboard.is_auto_refresh_enabled()
            
            if has_active:
                # Show auto-refresh toggle when there are active jobs
                auto_refresh = st.toggle(
                    "🔄 Auto-refresh",
                    value=auto_refresh_enabled,
                    key="auto_refresh_toggle",
                    help="Automatically refresh every 2 seconds while jobs are running"
                )
                
                if auto_refresh and not auto_refresh_enabled:
                    JobDashboard.enable_auto_refresh()
                elif not auto_refresh and auto_refresh_enabled:
                    JobDashboard.disable_auto_refresh()
            else:
                # Disable auto-refresh when no active jobs
                if auto_refresh_enabled:
                    JobDashboard.disable_auto_refresh()
                st.caption("✓ All jobs finished")
        
        # Filter jobs
        if status_filter:
            filtered_jobs = [j for j in jobs if j.status in status_filter]
        else:
            filtered_jobs = jobs
        
        # Sort jobs: running first, then pending, then by start time
        def job_sort_key(job: JobStatus):
            status_order = {
                "running": 0,
                "pending": 1,
                "completed": 2,
                "failed": 3,
                "cancelled": 4
            }
            return (status_order.get(job.status, 5), job.started_at or "")
        
        filtered_jobs.sort(key=job_sort_key)
        
        # Display jobs
        if not filtered_jobs:
            st.info("No jobs match the selected filters.")
            return
        
        st.markdown(f"**Showing {len(filtered_jobs)} job(s)**")
        
        # Render each job card
        for job in filtered_jobs:
            cancel_requested = JobDashboard.render_job_card(job)
            
            if cancel_requested:
                result = JobDashboard.cancel_job(cancel_requested, base_url)
                if result["success"]:
                    st.success(result["message"])
                    st.rerun()
                else:
                    st.error(result["message"])
        
        # Auto-refresh logic
        # **Requirements: 4.1** - Poll for status updates every 2 seconds
        # **Requirements: 4.3** - Stop polling when all jobs are finished
        poll_interval = st.session_state.get(_POLL_INTERVAL_KEY, DEFAULT_POLL_INTERVAL)
        if JobDashboard.should_auto_refresh(jobs, poll_interval):
            # Use st.rerun() to refresh the page
            # This will re-fetch job statuses from the service
            time.sleep(poll_interval)
            st.rerun()
