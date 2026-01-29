"""
Property-Based Tests for Service Status Component

Uses Hypothesis to verify correctness properties defined in the design document.
These tests validate that the service status component correctly reports
service availability.

**Feature: crawler-ui-integration**
"""

import os
import sys
from unittest.mock import patch, MagicMock

import pytest
from hypothesis import given, settings, strategies as st, assume

sys.path.insert(0, os.path.abspath('.'))

from services.crawler.components.service_status import ServiceStatus
from services.crawler.client import CrawlerClient, CrawlerClientError, ConnectionFailedError


# Strategies for generating test data
url_strategy = st.sampled_from([
    "http://localhost:8001",
    "http://localhost:8080",
    "http://127.0.0.1:8001",
    "http://example.com:8001",
])

health_response_strategy = st.fixed_dictionaries({
    "status": st.just("healthy"),
    "active_jobs": st.integers(min_value=0, max_value=100),
})


class TestServiceStatusAccuracy:
    """
    **Feature: crawler-ui-integration, Property 1: Service Status Accuracy**
    **Validates: Requirements 1.1**
    
    Property: For any service state (running or not), the status check function 
    SHALL return the correct availability status.
    """

    @given(
        base_url=url_strategy,
        is_available=st.booleans()
    )
    @settings(max_examples=100, deadline=None)
    def test_check_service_returns_correct_availability(
        self, base_url: str, is_available: bool
    ):
        """
        **Feature: crawler-ui-integration, Property 1: Service Status Accuracy**
        **Validates: Requirements 1.1**
        
        Property: For any service state (running or not), check_service() returns
        a dictionary with 'available' field matching the actual service state.
        """
        with patch.object(CrawlerClient, 'is_service_available', return_value=is_available):
            if is_available:
                # Mock get_health to return valid health data
                with patch.object(CrawlerClient, 'get_health', return_value={"status": "healthy"}):
                    result = ServiceStatus.check_service(base_url)
            else:
                result = ServiceStatus.check_service(base_url)
        
        # Verify the result structure
        assert "available" in result, "Result should contain 'available' field"
        assert "status" in result, "Result should contain 'status' field"
        assert "message" in result, "Result should contain 'message' field"
        
        # Verify availability matches the mocked state
        assert result["available"] == is_available, \
            f"Expected available={is_available}, got {result['available']}"
        
        # Verify status string matches availability
        if is_available:
            assert result["status"] == "running", \
                f"Expected status='running' when available, got '{result['status']}'"
        else:
            assert result["status"] == "unavailable", \
                f"Expected status='unavailable' when not available, got '{result['status']}'"

    @given(
        base_url=url_strategy,
        health_data=health_response_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_check_service_includes_health_when_available(
        self, base_url: str, health_data: dict
    ):
        """
        **Feature: crawler-ui-integration, Property 1: Service Status Accuracy**
        **Validates: Requirements 1.1**
        
        Property: When service is available, check_service() includes health 
        information in the response.
        """
        with patch.object(CrawlerClient, 'is_service_available', return_value=True):
            with patch.object(CrawlerClient, 'get_health', return_value=health_data):
                result = ServiceStatus.check_service(base_url)
        
        assert result["available"] is True, "Service should be available"
        assert result["health"] is not None, "Health data should be included when available"
        assert result["health"]["status"] == health_data["status"], \
            "Health status should match"

    @given(base_url=url_strategy)
    @settings(max_examples=100, deadline=None)
    def test_check_service_handles_connection_errors(self, base_url: str):
        """
        **Feature: crawler-ui-integration, Property 1: Service Status Accuracy**
        **Validates: Requirements 1.1**
        
        Property: When connection fails, check_service() returns unavailable 
        status without raising exceptions.
        """
        with patch.object(
            CrawlerClient, 
            'is_service_available', 
            side_effect=ConnectionFailedError("Connection refused")
        ):
            # Should not raise an exception
            result = ServiceStatus.check_service(base_url)
        
        assert result["available"] is False, \
            "Service should be unavailable when connection fails"
        assert result["status"] == "unavailable", \
            "Status should be 'unavailable' when connection fails"
        assert result["health"] is None, \
            "Health should be None when connection fails"

    @given(base_url=url_strategy)
    @settings(max_examples=100, deadline=None)
    def test_check_service_handles_unexpected_exceptions(self, base_url: str):
        """
        **Feature: crawler-ui-integration, Property 1: Service Status Accuracy**
        **Validates: Requirements 1.1**
        
        Property: When unexpected exceptions occur, check_service() returns 
        unavailable status without propagating the exception.
        """
        with patch.object(
            CrawlerClient, 
            'is_service_available', 
            side_effect=Exception("Unexpected error")
        ):
            # Should not raise an exception
            result = ServiceStatus.check_service(base_url)
        
        assert result["available"] is False, \
            "Service should be unavailable when unexpected error occurs"
        assert result["status"] == "unavailable", \
            "Status should be 'unavailable' when unexpected error occurs"

    @given(
        is_available=st.booleans(),
        call_count=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=100, deadline=None)
    def test_check_service_consistent_results(
        self, is_available: bool, call_count: int
    ):
        """
        **Feature: crawler-ui-integration, Property 1: Service Status Accuracy**
        **Validates: Requirements 1.1**
        
        Property: For any fixed service state, multiple calls to check_service()
        return consistent results.
        """
        with patch.object(CrawlerClient, 'is_service_available', return_value=is_available):
            with patch.object(CrawlerClient, 'get_health', return_value={"status": "healthy"}):
                results = [ServiceStatus.check_service() for _ in range(call_count)]
        
        # All results should have the same availability
        availabilities = [r["available"] for r in results]
        assert all(a == is_available for a in availabilities), \
            "All calls should return consistent availability"
        
        # All results should have the same status string
        statuses = [r["status"] for r in results]
        expected_status = "running" if is_available else "unavailable"
        assert all(s == expected_status for s in statuses), \
            "All calls should return consistent status string"

    @given(base_url=url_strategy)
    @settings(max_examples=100, deadline=None)
    def test_check_service_uses_provided_url(self, base_url: str):
        """
        **Feature: crawler-ui-integration, Property 1: Service Status Accuracy**
        **Validates: Requirements 1.1**
        
        Property: check_service() uses the provided base_url when creating
        the CrawlerClient.
        """
        captured_url = []
        
        original_init = CrawlerClient.__init__
        
        def mock_init(self, base_url=None, **kwargs):
            captured_url.append(base_url)
            self.base_url = base_url
            self.timeout = kwargs.get('timeout', 30)
            self.retry_count = kwargs.get('retry_count', 3)
            self.retry_delay = kwargs.get('retry_delay', 1.0)
        
        with patch.object(CrawlerClient, '__init__', mock_init):
            with patch.object(CrawlerClient, 'is_service_available', return_value=True):
                with patch.object(CrawlerClient, 'get_health', return_value={"status": "healthy"}):
                    ServiceStatus.check_service(base_url)
        
        assert len(captured_url) > 0, "CrawlerClient should have been initialized"
        assert captured_url[0] == base_url, \
            f"CrawlerClient should use provided URL '{base_url}', got '{captured_url[0]}'"

    def test_check_service_uses_default_url_when_none_provided(self):
        """
        **Feature: crawler-ui-integration, Property 1: Service Status Accuracy**
        **Validates: Requirements 1.1**
        
        Property: check_service() uses the default URL when no URL is provided.
        """
        captured_url = []
        
        original_init = CrawlerClient.__init__
        
        def mock_init(self, base_url=None, **kwargs):
            captured_url.append(base_url)
            self.base_url = base_url
            self.timeout = kwargs.get('timeout', 30)
            self.retry_count = kwargs.get('retry_count', 3)
            self.retry_delay = kwargs.get('retry_delay', 1.0)
        
        with patch.object(CrawlerClient, '__init__', mock_init):
            with patch.object(CrawlerClient, 'is_service_available', return_value=True):
                with patch.object(CrawlerClient, 'get_health', return_value={"status": "healthy"}):
                    ServiceStatus.check_service()  # No URL provided
        
        assert len(captured_url) > 0, "CrawlerClient should have been initialized"
        assert captured_url[0] == ServiceStatus.DEFAULT_SERVICE_URL, \
            f"CrawlerClient should use default URL, got '{captured_url[0]}'"
