"""
Crawler Service Components
UI components specific to the crawler service
"""

from .config_tab import ConfigTab
from .run_tab import RunTab
from .results_tab import ResultsTab
from .service_status import ServiceStatus
from .job_dashboard import JobDashboard

__all__ = ['ConfigTab', 'RunTab', 'ResultsTab', 'ServiceStatus', 'JobDashboard']
