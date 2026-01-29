"""
Data API Endpoints

Includes:
- visas: Legacy visa data endpoints
- reference: Reference data (countries, categories)
- sync: Synchronization and export
- classified_data: New flexible classification system
"""

from . import visas
from . import reference
from . import sync

# Import classified_data only if migration has been run
try:
    from . import classified_data
except Exception:
    pass
