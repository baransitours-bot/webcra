"""
Property-Based Tests for Mode Selection Logic

Uses Hypothesis to verify correctness properties defined in the design document.
These tests validate that the mode selection logic correctly determines
execution mode based on crawler mode and service availability.

**Feature: crawler-ui-integration**
"""

import os
import sys

import pytest
from hypothesis import given, settings, strategies as st

sys.path.insert(0, os.path.abspath('.'))

from services.crawler.components.run_tab import RunTab


# Strategies for generating test data
crawler_mode_strategy = st.sampled_from(["browser", "simple"])
service_available_strategy = st.booleans()


class TestModeSelectionLogic:
    """
    **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
    **Validates: Requirements 3.1, 3.2, 3.3**
    
    Property: For any combination of crawler mode (browser/simple) and service 
    availability, the system SHALL select the correct execution mode according 
    to the rules:
    - browser + available = service mode, can start
    - browser + unavailable = disabled, cannot start
    - simple + available = user choice (default: direct), can start
    - simple + unavailable = direct mode, can start
    """

    @given(
        crawler_mode=crawler_mode_strategy,
        service_available=service_available_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_mode_selection_returns_valid_tuple(
        self, crawler_mode: str, service_available: bool
    ):
        """
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.1, 3.2, 3.3**
        
        Property: For any combination of inputs, determine_execution_mode() 
        returns a valid tuple of (execution_mode, can_start).
        """
        result = RunTab.determine_execution_mode(crawler_mode, service_available)
        
        # Verify result is a tuple with 2 elements
        assert isinstance(result, tuple), \
            f"Result should be a tuple, got {type(result)}"
        assert len(result) == 2, \
            f"Result should have 2 elements, got {len(result)}"
        
        execution_mode, can_start = result
        
        # Verify execution_mode is a valid string
        assert execution_mode in ('service', 'direct', 'disabled'), \
            f"execution_mode should be 'service', 'direct', or 'disabled', got '{execution_mode}'"
        
        # Verify can_start is a boolean
        assert isinstance(can_start, bool), \
            f"can_start should be a boolean, got {type(can_start)}"

    @given(service_available=st.just(True))
    @settings(max_examples=100, deadline=None)
    def test_browser_mode_with_service_available_uses_service(
        self, service_available: bool
    ):
        """
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.1**
        
        Property: When browser mode is selected and service is available,
        the system SHALL use service mode automatically.
        """
        execution_mode, can_start = RunTab.determine_execution_mode(
            crawler_mode='browser',
            service_available=True
        )
        
        assert execution_mode == 'service', \
            f"Browser mode + service available should use 'service' mode, got '{execution_mode}'"
        assert can_start is True, \
            "Browser mode + service available should allow starting"

    @given(service_available=st.just(False))
    @settings(max_examples=100, deadline=None)
    def test_browser_mode_with_service_unavailable_is_disabled(
        self, service_available: bool
    ):
        """
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.2**
        
        Property: When browser mode is selected and service is unavailable,
        the system SHALL display a warning and disable the start button.
        """
        execution_mode, can_start = RunTab.determine_execution_mode(
            crawler_mode='browser',
            service_available=False
        )
        
        assert execution_mode == 'disabled', \
            f"Browser mode + service unavailable should be 'disabled', got '{execution_mode}'"
        assert can_start is False, \
            "Browser mode + service unavailable should NOT allow starting"

    @given(service_available=service_available_strategy)
    @settings(max_examples=100, deadline=None)
    def test_simple_mode_always_allows_starting(
        self, service_available: bool
    ):
        """
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.3**
        
        Property: When simple mode is selected, the system SHALL allow 
        starting regardless of service availability.
        """
        execution_mode, can_start = RunTab.determine_execution_mode(
            crawler_mode='simple',
            service_available=service_available
        )
        
        assert can_start is True, \
            f"Simple mode should always allow starting, got can_start={can_start}"
        assert execution_mode in ('service', 'direct'), \
            f"Simple mode should use 'service' or 'direct', got '{execution_mode}'"

    @given(service_available=st.just(True))
    @settings(max_examples=100, deadline=None)
    def test_simple_mode_with_service_available_defaults_to_direct(
        self, service_available: bool
    ):
        """
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.3**
        
        Property: When simple mode is selected and service is available,
        the default execution mode is 'direct' (user can choose service via UI).
        """
        execution_mode, can_start = RunTab.determine_execution_mode(
            crawler_mode='simple',
            service_available=True
        )
        
        # Default should be direct (user can override via checkbox in UI)
        assert execution_mode == 'direct', \
            f"Simple mode + service available should default to 'direct', got '{execution_mode}'"
        assert can_start is True, \
            "Simple mode + service available should allow starting"

    @given(service_available=st.just(False))
    @settings(max_examples=100, deadline=None)
    def test_simple_mode_with_service_unavailable_uses_direct(
        self, service_available: bool
    ):
        """
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.3**
        
        Property: When simple mode is selected and service is unavailable,
        the system SHALL use direct mode.
        """
        execution_mode, can_start = RunTab.determine_execution_mode(
            crawler_mode='simple',
            service_available=False
        )
        
        assert execution_mode == 'direct', \
            f"Simple mode + service unavailable should use 'direct', got '{execution_mode}'"
        assert can_start is True, \
            "Simple mode + service unavailable should allow starting"

    @given(
        crawler_mode=crawler_mode_strategy,
        service_available=service_available_strategy,
        call_count=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=100, deadline=None)
    def test_mode_selection_is_deterministic(
        self, crawler_mode: str, service_available: bool, call_count: int
    ):
        """
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.1, 3.2, 3.3**
        
        Property: For any fixed inputs, multiple calls to determine_execution_mode()
        return consistent results.
        """
        results = [
            RunTab.determine_execution_mode(crawler_mode, service_available)
            for _ in range(call_count)
        ]
        
        # All results should be identical
        first_result = results[0]
        for i, result in enumerate(results[1:], start=2):
            assert result == first_result, \
                f"Call {i} returned {result}, expected {first_result}"

    @given(
        crawler_mode=crawler_mode_strategy,
        service_available=service_available_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_disabled_mode_implies_cannot_start(
        self, crawler_mode: str, service_available: bool
    ):
        """
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.2**
        
        Property: If execution_mode is 'disabled', then can_start must be False.
        """
        execution_mode, can_start = RunTab.determine_execution_mode(
            crawler_mode, service_available
        )
        
        if execution_mode == 'disabled':
            assert can_start is False, \
                "When execution_mode is 'disabled', can_start must be False"

    @given(
        crawler_mode=crawler_mode_strategy,
        service_available=service_available_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_service_or_direct_mode_implies_can_start(
        self, crawler_mode: str, service_available: bool
    ):
        """
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.1, 3.3**
        
        Property: If execution_mode is 'service' or 'direct', then can_start must be True.
        """
        execution_mode, can_start = RunTab.determine_execution_mode(
            crawler_mode, service_available
        )
        
        if execution_mode in ('service', 'direct'):
            assert can_start is True, \
                f"When execution_mode is '{execution_mode}', can_start must be True"

    def test_all_mode_combinations_covered(self):
        """
        **Feature: crawler-ui-integration, Property 3: Mode Selection Logic**
        **Validates: Requirements 3.1, 3.2, 3.3**
        
        Exhaustive test: Verify all 4 combinations of (crawler_mode, service_available)
        produce the expected results according to the specification.
        """
        # Define expected results for all combinations
        expected_results = {
            ('browser', True): ('service', True),    # Req 3.1
            ('browser', False): ('disabled', False), # Req 3.2
            ('simple', True): ('direct', True),      # Req 3.3 (default)
            ('simple', False): ('direct', True),     # Req 3.3
        }
        
        for (crawler_mode, service_available), expected in expected_results.items():
            result = RunTab.determine_execution_mode(crawler_mode, service_available)
            assert result == expected, \
                f"For ({crawler_mode}, {service_available}): expected {expected}, got {result}"
