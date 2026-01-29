"""
Data API Endpoints

Includes:
- reference: Reference data (countries, categories, stats)
- sync: Synchronization and export
- classified_data: Flexible classification system (primary)
"""

from . import reference
from . import sync

# Import classified_data
try:
    from . import classified_data
except Exception:
    pass
