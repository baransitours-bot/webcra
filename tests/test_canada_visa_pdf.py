#!/usr/bin/env python3
"""Test specific manual upload classification"""

from shared.database import Database
from services.classifier.interface import ClassifierService

def test_specific_manual_upload():
    db = Database()
    pages = db.get_unclassified_pages()
    
    # Find the Canada visa PDF
    target_file = None
    for p in pages:
        if 'AMMA3326855769116_1.pdf' in p.url:
            target_file = p
            break
    
    if not target_file:
        print("❌ Canada visa PDF not found")
        return
    
    print("🔍 Testing Canada Visa PDF Classification")
    print("=" * 60)
    print(f"📄 File: {target_file.title}")
    print(f"URL: {target_file.url}")
    print(f"Content: {len(target_file.content)} chars")
    print(f"Country: {target_file.country}")
    print()
    
    # Show content sample
    print("📖 Content Sample:")
    print("-" * 40)
    content_sample = target_file.content[:800]
    print(content_sample)
    print("-" * 40)
    print()
    
    # Test classification
    cs = ClassifierService()
    
    try:
        print("🤖 Running Classification...")
        visa, content = cs.engine.extract_from_page(target_file)
        
        print("📊 Results:")
        print(f"✓ Visa extracted: {visa is not None}")
        print(f"✓ General content extracted: {content is not None}")
        
        if visa:
            print(f"\n💼 Visa Details:")
            print(f"  Type: {visa.visa_type}")
            print(f"  Category: {visa.category}")
            print(f"  Requirements: {visa.requirements}")
            print(f"  Fees: {visa.fees}")
            print(f"  Processing time: {visa.processing_time}")
            
        if content:
            print(f"\n📄 General Content:")
            print(f"  Title: {content.title}")
            print(f"  Type: {content.content_type}")
            print(f"  Summary: {content.summary[:200]}...")
            
        if not visa and not content:
            print("\n❌ No data extracted")
            print("Possible reasons:")
            print("- Content doesn't match visa patterns")
            print("- Classification patterns need updating")
            print("- Content quality issues")
            
    except Exception as e:
        print(f"❌ Classification error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_specific_manual_upload()