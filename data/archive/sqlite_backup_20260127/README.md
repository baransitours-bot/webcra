# SQLite Database Backup

**Date:** 2026-01-27  
**Reason:** Migration to MySQL  
**Original Path:** data/immigration.db

This database has been archived as part of the SQLite to MySQL migration.
The system now uses MySQL exclusively.

## Migration Details

- **From:** SQLite (data/immigration.db)
- **To:** MySQL (immigration_data_pool database)
- **Strategy:** Fresh start - no data migration
- **Status:** Complete

## Rollback (NOT RECOMMENDED)

If you absolutely need to rollback:

1. Stop all services
2. Copy immigration.db back to data/ directory
3. Revert shared/config_manager.py from git:
   ```bash
   git checkout HEAD~1 -- shared/config_manager.py
   ```
4. Restart services

**Warning:** Rolling back will lose any MySQL-based configurations.

## What's Different

### Old (SQLite)
- Configuration stored in local file
- Single-user access
- Limited concurrency
- File-based backups

### New (MySQL)
- Configuration stored in MySQL database
- Multi-user capable
- Full ACID transactions
- Database-level backups
- Network accessible
- Production-ready

## Files Removed

As part of the migration, these SQLite-specific files were removed:

- `shared/database_migrations.py` (533 lines)
- `scripts/add_settings_table.py`
- `scripts/check_db_stats.py`

## Configuration Changes

### ConfigManager (shared/config_manager.py)

**Before:**
```python
import sqlite3
def __init__(self, db_path: str = "data/immigration.db"):
    self.db_path = Path(db_path)
    conn = sqlite3.connect(self.db_path)
```

**After:**
```python
from shared.database import Database
def __init__(self):
    self._db = Database()  # Uses MySQL
```

All 25+ methods updated to use MySQL via SQLAlchemy.

## Environment Variables

Required in `.env`:
```env
DB_HOST=DESKTOP-LA0J01G
DB_PORT=3306
DB_NAME=immigration_data_pool
DB_USER=root
DB_PASSWORD=root
```

## Benefits of Migration

1. **Scalability** - Can handle multiple concurrent users
2. **Performance** - Better query optimization and indexing
3. **Reliability** - ACID transactions, row-level locking
4. **Production-Ready** - Industry-standard database
5. **Network Access** - Remote database connections possible
6. **Better Tooling** - MySQL Workbench, monitoring tools
7. **Backup/Recovery** - Database-level backup strategies
