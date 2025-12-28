#!/usr/bin/env python3
"""
Test script to reproduce the browser crawler NotImplementedError
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from services.crawler.interface import CrawlerController

def test_browser_crawler():
    """Test browser crawler initialization"""
    try:
        print("Testing browser crawler initialization...")
        
        # Initialize controller with browser mode
        controller = CrawlerController(mode='browser')
        print(f"✓ Controller initialized successfully")
        print(f"Mode: {controller.mode}")
        
        # Test crawling a simple country
        countries_to_crawl = [{
            'name': 'Germany',
            'seed_urls': ['https://www.germany.travel/en/home.html']  # Simple test URL
        }]
        
        print("Testing crawl execution...")
        results = controller.crawl_with_progress(countries_to_crawl)
        print(f"✓ Crawl completed: {results}")
        
    except Exception as e:
        print(f"✗ Error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_browser_crawler()