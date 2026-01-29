#!/usr/bin/env python3
"""
Analyze manual upload content to understand classifier processing
"""

from shared.database import Database
from sqlalchemy import text

def main():
    db = Database()
    print("=== Manual Upload Content Analysis ===")
    
    with db.get_connection() as conn:
        # Get recent manual uploads with content preview
        result = conn.execute(text("""
            SELECT id, url, title, country, LEFT(content, 300) as content_preview, LENGTH(content) as content_length
            FROM crawled_pages 
            WHERE url LIKE 'manual_upload://%' 
            ORDER BY id DESC 
            LIMIT 5
        """))
        uploads = result.fetchall()
        
        for i, upload in enumerate(uploads, 1):
            print(f"\n--- Manual Upload {i} ---")
            print(f"ID: {upload[0]}")
            print(f"URL: {upload[1]}")
            print(f"Title: {upload[2]}")
            print(f"Country: {upload[3]}")
            print(f"Content Length: {upload[5]} characters")
            print(f"Content Preview:")
            print(upload[4][:200] + "..." if len(upload[4]) > 200 else upload[4])
            print("=" * 60)
        
        # Check if any manual uploads have been classified
        result = conn.execute(text("""
            SELECT v.id, v.visa_type, v.category, v.country, v.source_urls
            FROM visas v
            WHERE JSON_EXTRACT(v.source_urls, '$[0]') LIKE 'manual_upload://%'
            ORDER BY v.id DESC
            LIMIT 5
        """))
        classified_visas = result.fetchall()
        
        print(f"\n=== Classified Visas from Manual Uploads ===")
        print(f"Found {len(classified_visas)} visas extracted from manual uploads:")
        
        for visa in classified_visas:
            print(f"\nVisa ID: {visa[0]}")
            print(f"Type: {visa[1]}")
            print(f"Category: {visa[2]}")
            print(f"Country: {visa[3]}")
            print(f"Source URLs: {visa[4]}")

if __name__ == "__main__":
    main()