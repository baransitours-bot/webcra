#!/usr/bin/env python3
"""List manual uploads content"""

from shared.database import Database

def list_manual_uploads():
    db = Database()
    pages = db.get_unclassified_pages()
    manual_uploads = [p for p in pages if p.url.startswith('manual_upload://')]
    
    print("📁 Manual Upload Files:")
    print("=" * 80)
    
    for i, p in enumerate(manual_uploads):
        preview = p.content[:150].replace('\n', ' ').replace('\r', ' ')[:80]
        print(f"{i+1}. {p.title}")
        print(f"   Length: {len(p.content)} chars")
        print(f"   Preview: {preview}...")
        print(f"   Country: {p.country}")
        print()

if __name__ == "__main__":
    list_manual_uploads()