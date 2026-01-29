#!/usr/bin/env python3
"""
CLI Tool to Test Embedding Search

Usage:
    python test_embeddings.py "your search query here"
    python test_embeddings.py "work visa canada" --top-k 10
    python test_embeddings.py "employment services" --debug
"""

import sys
import argparse
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from services.assistant.embeddings import SemanticRetriever
from services.assistant.repository import AssistantRepository
from shared.logger import setup_logger
import json


def test_embeddings(query: str, top_k: int = 5, debug: bool = False):
    """Test embedding search with a query"""

    logger = setup_logger('test_embeddings')

    print("=" * 80)
    print(f"🔍 TESTING EMBEDDING SEARCH")
    print("=" * 80)
    print(f"Query: {query}")
    print(f"Top-K: {top_k}")
    print("-" * 80)

    try:
        # Initialize retriever
        print("\n📦 Initializing semantic retriever...")
        retriever = SemanticRetriever()

        # Get stats
        stats = retriever.get_stats()
        print(f"\n📊 Embeddings Stats:")
        print(f"  - Visa embeddings: {stats.get('visa_embeddings', 0)}")
        print(f"  - General embeddings: {stats.get('general_embeddings', 0)}")
        print(f"  - Total: {stats.get('total_embeddings', 0)}")
        print(f"  - Current version: {stats.get('current_version', 'N/A')}")
        print(f"  - Model: {stats.get('model_name', 'N/A')}")

        # Load repository to get actual visa and general content data
        print("\n📚 Loading content from database...")
        repo = AssistantRepository()
        all_visas = repo.get_visas()
        all_general = repo.get_general_content()

        print(f"  - {len(all_visas)} visas in database")
        print(f"  - {len(all_general)} general content items in database")

        # Index content
        print("\n🔄 Indexing content...")
        retriever.index_visas([v.to_dict() for v in all_visas])
        retriever.index_general_content([g.to_dict() for g in all_general])
        print("✅ Indexing complete")

        # Search visas
        print(f"\n🎫 Searching VISAS for: '{query}'")
        print("-" * 80)

        try:
            visa_results = retriever.search_visas(query, top_k=top_k)

            if visa_results:
                print(f"Found {len(visa_results)} visa results:\n")
                for i, (score, visa) in enumerate(visa_results, 1):
                    print(f"{i}. [{score:.3f}] {visa.get('visa_type', 'Unknown')} ({visa.get('country', 'Unknown')})")
                    if debug:
                        print(f"   Category: {visa.get('category', 'N/A')}")
                        print(f"   Summary: {visa.get('summary', 'N/A')[:100]}...")
                    print()
            else:
                print("❌ No visa results found")

        except Exception as e:
            print(f"❌ Visa search failed: {type(e).__name__}: {e}")
            if debug:
                import traceback
                traceback.print_exc()

        # Search general content
        print(f"\n📄 Searching GENERAL CONTENT for: '{query}'")
        print("-" * 80)

        try:
            general_results = retriever.search_general_content(query, top_k=top_k)

            if general_results:
                print(f"Found {len(general_results)} general content results:\n")
                for i, (score, content) in enumerate(general_results, 1):
                    print(f"{i}. [{score:.3f}] {content.get('title', 'Unknown')} ({content.get('country', 'Unknown')})")
                    if debug:
                        print(f"   Category: {content.get('category', 'N/A')}")
                        print(f"   Summary: {content.get('summary', 'N/A')[:100]}...")
                    print()
            else:
                print("❌ No general content results found")

        except Exception as e:
            print(f"❌ General content search failed: {type(e).__name__}: {e}")
            if debug:
                import traceback
                traceback.print_exc()

        # Debug: Show internal state
        if debug:
            print("\n🔧 DEBUG INFO:")
            print("-" * 80)
            print(f"Visa embeddings dict keys: {list(retriever.visa_embeddings.keys())[:5] if retriever.visa_embeddings else 'Empty'}")
            print(f"General embeddings dict keys: {list(retriever.general_embeddings.keys())[:5] if retriever.general_embeddings else 'Empty'}")
            print(f"Total visa embeddings in memory: {len(retriever.visa_embeddings)}")
            print(f"Total general embeddings in memory: {len(retriever.general_embeddings)}")

        print("\n" + "=" * 80)
        print("✅ Test complete!")
        print("=" * 80)

    except Exception as e:
        print(f"\n❌ Test failed: {type(e).__name__}: {e}")
        if debug:
            import traceback
            traceback.print_exc()
        return 1

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Test embedding search functionality",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python test_embeddings.py "work visa canada"
  python test_embeddings.py "employment services" --top-k 10
  python test_embeddings.py "student visa" --debug
        """
    )

    parser.add_argument(
        'query',
        type=str,
        help='Search query to test'
    )

    parser.add_argument(
        '--top-k',
        type=int,
        default=5,
        help='Number of results to return (default: 5)'
    )

    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug output'
    )

    args = parser.parse_args()

    # Run test
    exit_code = test_embeddings(args.query, args.top_k, args.debug)
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
