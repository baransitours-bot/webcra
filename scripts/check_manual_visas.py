#!/usr/bin/env python3
"""Check visas extracted from manual uploads"""

from shared.database import Database

def check_manual_upload_visas():
    print("🔍 Visas Extracted from Manual Uploads")
    print("=" * 50)
    
    db = Database()
    visas = db.get_visas()
    
    # Find visas from manual uploads
    manual_visas = []
    for v in visas:
        if any(url.startswith('manual_upload://') for url in v.source_urls):
            manual_visas.append(v)
    
    print(f"Total visas from manual uploads: {len(manual_visas)}")
    print()
    
    if manual_visas:
        for i, v in enumerate(manual_visas, 1):
            filename = v.source_urls[0].replace('manual_upload://', '')
            print(f"{i}. {v.visa_type}")
            print(f"   Category: {v.category}")
            print(f"   From file: {filename}")
            print(f"   Requirements: {v.requirements}")
            print(f"   Fees: {v.fees}")
            print()
    else:
        print("No visas found from manual uploads yet.")
        print("This could mean:")
        print("- Content doesn't match visa patterns")
        print("- Classification not run yet")
        print("- Content quality issues")

if __name__ == "__main__":
    check_manual_upload_visas()