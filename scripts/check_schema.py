#!/usr/bin/env python3
"""
Quick script to check current database schema
"""

from shared.database import Database
from sqlalchemy import text

def main():
    db = Database()
    print("=== Current Database Schema ===\n")
    
    # Get all tables
    with db.get_connection() as conn:
        
        # List tables
        result = conn.execute(text("SHOW TABLES"))
        tables = result.fetchall()
        table_names = [t[0] for t in tables]
        print(f"Tables ({len(table_names)}):")
        for table in table_names:
            print(f"  - {table}")
        
        print("\n=== Table Structures ===\n")
        
        # Show structure for key tables
        key_tables = ['crawled_pages', 'visas', 'general_content']
        for table in key_tables:
            if table in table_names:
                print(f"--- {table.upper()} ---")
                result = conn.execute(text(f"DESCRIBE {table}"))
                columns = result.fetchall()
                for col in columns:
                    print(f"  {col[0]:<20} {col[1]:<25} {col[2]:<5} {col[3]:<5} {col[4] if col[4] else ''}")
                print()
        
        # Check for manual upload entries
        print("=== Manual Upload Check ===")
        result = conn.execute(text("SELECT COUNT(*) FROM crawled_pages WHERE url LIKE 'manual_upload://%'"))
        manual_count = result.fetchone()[0]
        print(f"Manual upload entries: {manual_count}")
        
        if manual_count > 0:
            result = conn.execute(text("SELECT id, url, title, country, LENGTH(content) as content_length, crawled_at FROM crawled_pages WHERE url LIKE 'manual_upload://%' ORDER BY id DESC LIMIT 5"))
            uploads = result.fetchall()
            print("\nRecent manual uploads:")
            for upload in uploads:
                print(f"  ID:{upload[0]} | {upload[1]} | {upload[2]} | {upload[3]} | {upload[4]} chars | {upload[5]}")

if __name__ == "__main__":
    main()