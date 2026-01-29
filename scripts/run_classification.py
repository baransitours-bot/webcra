#!/usr/bin/env python3
"""Run classification on all unclassified pages"""

from services.classifier.interface import ClassifierService

def run_full_classification():
    print("🤖 Running Full Classification")
    print("=" * 40)
    
    cs = ClassifierService()
    result = cs.classify_all()
    
    print("📊 Classification Results:")
    print(f"Pages processed: {result['pages_processed']}")
    print(f"Visas extracted: {result['visas_extracted']}")
    print(f"General content extracted: {result['general_content_extracted']}")
    print(f"Errors: {result['errors']}")

if __name__ == "__main__":
    run_full_classification()