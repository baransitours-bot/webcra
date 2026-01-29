#!/bin/bash
# Legacy Data Migration Script
# Migrates old visas and general_content to new flexible classification system

echo "========================================"
echo "Legacy Data Migration"
echo "========================================"
echo ""

cd "$(dirname "$0")"

if [ ! -f "venv/bin/python" ]; then
    echo "ERROR: Virtual environment not found!"
    echo "Please run SETUP.sh first"
    exit 1
fi

echo "Running migration..."
echo ""

venv/bin/python scripts/migrate_legacy_data.py

echo ""
echo "========================================"
echo "Migration complete!"
echo "========================================"
echo ""
