#!/usr/bin/env python3
"""Test manual upload classification"""

from shared.database import Database
from services.classifier.interface import ClassifierService

def test_manual_upload_classification():
    print("🔍 Testing Manual Upload Classification")
    print("=" * 50)
    
    # Get manual uploads
    db = Database()
    pages = db.get_unclassified_pages()
    manual_uploads = [p for p in pages if p.url.startswith('manual_upload://')]
    
    print(f"Found {len(manual_uploads)} unclassified manual uploads")
    
    if not manual_uploads:
        print("No manual uploads to test")
        return
    
    # Test classification on first manual upload
    test_page = manual_uploads[0]
    print(f"\n📄 Testing: {test_page.title}")
    print(f"URL: {test_page.url}")
    print(f"Content length: {len(test_page.content)} characters")
    print(f"Content preview: {test_page.content[:200]}...")
    
    # Initialize classifier
    cs = ClassifierService()
    
    # Test extraction
    try:
        visa, content = cs.engine.extract_from_page(test_page)
        
        print(f"\n📊 Results:")
        print(f"Visa extracted: {visa is not None}")
        print(f"General content extracted: {content is not None}")
        
        if visa:
            print(f"  Visa type: {visa.visa_type}")
            print(f"  Category: {visa.category}")
            print(f"  Requirements: {visa.requirements}")
            
        if content:
            print(f"  Content title: {content.title}")
            print(f"  Content type: {content.content_type}")
            
        if not visa and not content:
            print("❌ No data extracted - content might not match visa patterns")
            
    except Exception as e:
        print(f"❌ Classification failed: {e}")

if __name__ == "__main__":
    test_manual_upload_classification()