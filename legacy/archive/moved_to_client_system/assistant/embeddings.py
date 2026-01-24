"""
Semantic Embeddings for Enhanced Retrieval
Uses FREE sentence-transformers model (runs locally, no API costs)

NOW SUPPORTS:
- Visa embeddings (for visa programs)
- General content embeddings (for employment, healthcare, benefits, etc.)
- Unified search across both types
- DATABASE STORAGE with versioning (no more cache files!)
- Multiple embedding versions (compare different models/approaches)
"""

import os
import json
import pickle
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import numpy as np
from shared.logger import setup_logger
from services.assistant.embeddings_repository import EmbeddingsRepository

class SemanticRetriever:
    """
    Semantic search using sentence-transformers

    Supports TWO types of content:
    1. Visas - Immigration programs
    2. General Content - Employment, healthcare, settlement services, etc.

    Storage:
    - Embeddings stored in DATABASE with versioning
    - Can switch between embedding versions without re-indexing
    - Backward compatible with old cache files (auto-migrates)

    100% FREE - runs locally on CPU
    """

    def __init__(self, db_path: str = "data/immigration.db"):
        self.logger = setup_logger('semantic_retriever')
        self.model = None

        # Database repository for embeddings
        self.repo = EmbeddingsRepository(db_path)

        # In-memory embeddings for fast search (loaded from DB)
        self.visa_embeddings = {}
        self.general_embeddings = {}

        # Cache files (for backward compatibility and migration)
        self.visa_cache = Path('data/.visa_embeddings.pkl')
        self.general_cache = Path('data/.general_embeddings.pkl')

        # Current version being used
        self.current_version = 'latest'

        # Lazy load model
        self._model_loaded = False

    def _load_model(self):
        """Load model on first use (lazy loading)"""
        if self._model_loaded:
            return

        try:
            from sentence_transformers import SentenceTransformer

            # Small, fast model (90MB, runs on CPU)
            # Accuracy: 68.06% on semantic similarity tasks
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
            self._model_loaded = True
            self.logger.info("✅ Loaded semantic search model (all-MiniLM-L6-v2)")
        except ImportError:
            self.logger.warning("⚠️  sentence-transformers not installed. Run: pip install sentence-transformers")
            raise ImportError("Install sentence-transformers: pip install sentence-transformers")

    def _visa_to_text(self, visa: Dict) -> str:
        """Convert visa data to searchable text"""
        parts = [
            visa.get('visa_type', ''),
            visa.get('category', ''),
            visa.get('country', ''),
        ]

        # Add requirements as text
        reqs = visa.get('requirements', {})
        if reqs:
            if 'education' in reqs and reqs['education']:
                parts.append(' '.join(reqs['education']))
            if 'work_experience' in reqs and reqs['work_experience']:
                parts.append(f"{reqs['work_experience'].get('years', '')} years experience")

        return ' '.join(str(p) for p in parts if p)

    def index_visas(self, visas: List[Dict], force_reindex: bool = False, version: Optional[int] = None):
        """
        Create embeddings for all visas and save to DATABASE

        Args:
            visas: List of visa dictionaries
            force_reindex: If True, regenerate embeddings even if in database
            version: Optional specific version number (auto-increments if None)
        """
        # Try to load from database if not forcing reindex
        if not force_reindex:
            try:
                existing = self.repo.get_embeddings(content_type='visa', version=self.current_version)
                if len(existing) >= len(visas):
                    self.logger.info(f"✅ Loaded {len(existing)} visa embeddings from database")
                    # Load into memory for fast search with actual visa data
                    self.visa_embeddings = {}
                    # Create lookup map for visas by ID
                    visa_map = {v.get('id'): v for v in visas if v.get('id')}
                    for emb_data in existing:
                        content_id = emb_data['content_id']
                        visa_data = visa_map.get(content_id)
                        if visa_data:
                            visa_key = f"visa_{content_id}"
                            self.visa_embeddings[visa_key] = {
                                'embedding': emb_data['embedding'],
                                'content_id': content_id,
                                'visa': visa_data  # Include actual visa data
                            }
                    return
                elif len(existing) > 0 and len(existing) < len(visas):
                    self.logger.warning(f"⚠️ Found {len(existing)} embeddings but need {len(visas)}. Re-indexing...")
            except Exception as e:
                self.logger.warning(f"⚠️ Failed to load embeddings from database: {e}. Re-indexing...")

        # Need to index
        self._load_model()

        self.logger.info(f"🔄 Indexing {len(visas)} visas (this may take 1-2 minutes)...")

        # Prepare bulk insert data
        embeddings_to_save = []

        for visa in visas:
            # Get or create visa ID from database
            visa_id = visa.get('id')  # Database ID
            if not visa_id:
                self.logger.warning(f"Visa missing ID, skipping: {visa.get('visa_type')}")
                continue

            text = self._visa_to_text(visa)

            # Create embedding
            embedding = self.model.encode(text, convert_to_numpy=True)

            embeddings_to_save.append({
                'content_type': 'visa',
                'content_id': visa_id,
                'embedding': embedding
            })

        # Save all to database in bulk
        count = self.repo.save_embeddings_bulk(
            embeddings_to_save,
            model_name='all-MiniLM-L6-v2',
            version=version
        )

        self.logger.info(f"✅ Indexed {count} visas. Saved to database.")

        # Load into memory for searching
        self._load_from_database(content_type='visa', version=self.current_version)

    def _general_content_to_text(self, content: Dict) -> str:
        """Convert general content to searchable text"""
        parts = [
            content.get('title', ''),
            content.get('content_type', ''),  # employment, healthcare, benefits, etc.
            content.get('country', ''),
            content.get('summary', ''),
        ]

        # Add key points (most important!)
        key_points = content.get('key_points', [])
        if key_points:
            parts.extend(key_points[:10])  # Top 10 key points

        # Add audience info
        metadata = content.get('metadata', {})
        if metadata.get('audience'):
            parts.append(metadata['audience'])

        # Add topics
        topics = metadata.get('topics', [])
        if topics:
            parts.extend(topics)

        return ' '.join(str(p) for p in parts if p)

    def index_general_content(self, content_list: List[Dict], force_reindex: bool = False, version: Optional[int] = None):
        """
        Create embeddings for all general content (employment, healthcare, etc.) and save to DATABASE

        Args:
            content_list: List of general content dictionaries
            force_reindex: If True, regenerate embeddings even if in database
            version: Optional specific version number (auto-increments if None)
        """
        # Try to load from database if not forcing reindex
        if not force_reindex:
            try:
                existing = self.repo.get_embeddings(content_type='general_content', version=self.current_version)
                if len(existing) >= len(content_list):
                    self.logger.info(f"✅ Loaded {len(existing)} general content embeddings from database")
                    # Load into memory for fast search with actual content data
                    self.general_embeddings = {}
                    # Create lookup map for content by ID
                    content_map = {c.get('id'): c for c in content_list if c.get('id')}
                    for emb_data in existing:
                        content_id = emb_data['content_id']
                        content_data = content_map.get(content_id)
                        if content_data:
                            content_key = f"general_{content_id}"
                            self.general_embeddings[content_key] = {
                                'embedding': emb_data['embedding'],
                                'content_id': content_id,
                                'content': content_data  # Include actual content data
                            }
                    return
                elif len(existing) > 0 and len(existing) < len(content_list):
                    self.logger.warning(f"⚠️ Found {len(existing)} embeddings but need {len(content_list)}. Re-indexing...")
            except Exception as e:
                self.logger.warning(f"⚠️ Failed to load embeddings from database: {e}. Re-indexing...")

        # Need to index
        self._load_model()

        self.logger.info(f"🔄 Indexing {len(content_list)} general content items...")

        # Prepare bulk insert data
        embeddings_to_save = []

        for content in content_list:
            # Get database ID
            content_id = content.get('id')
            if not content_id:
                self.logger.warning(f"Content missing ID, skipping: {content.get('title')}")
                continue

            text = self._general_content_to_text(content)

            # Create embedding
            embedding = self.model.encode(text, convert_to_numpy=True)

            embeddings_to_save.append({
                'content_type': 'general_content',
                'content_id': content_id,
                'embedding': embedding
            })

        # Save all to database in bulk
        count = self.repo.save_embeddings_bulk(
            embeddings_to_save,
            model_name='all-MiniLM-L6-v2',
            version=version
        )

        self.logger.info(f"✅ Indexed {count} general content items. Saved to database.")

        # Load into memory for searching
        self._load_from_database(content_type='general_content', version=self.current_version)

    def index_all(self, visas: List[Dict], general_content: List[Dict], force_reindex: bool = False):
        """
        Index both visas and general content in one call

        Args:
            visas: List of visa dictionaries
            general_content: List of general content dictionaries
            force_reindex: If True, regenerate all embeddings
        """
        self.logger.info(f"🔄 Indexing ALL content: {len(visas)} visas + {len(general_content)} general items")

        # Index both
        if visas:
            self.index_visas(visas, force_reindex)

        if general_content:
            self.index_general_content(general_content, force_reindex)

        total = len(self.visa_embeddings) + len(self.general_embeddings)
        self.logger.info(f"✅ Total indexed: {total} items ({len(self.visa_embeddings)} visas + {len(self.general_embeddings)} general)")

    def search(self, query: str, top_k: int = 10) -> List[tuple]:
        """
        LEGACY METHOD - Find most semantically similar visas only

        For new code, use search_all() to search both visas and general content

        Args:
            query: User query
            top_k: Number of results to return

        Returns:
            List of (similarity_score, visa) tuples, sorted by similarity
        """
        return self.search_visas(query, top_k)

    def search_visas(self, query: str, top_k: int = 10) -> List[Tuple[float, Dict]]:
        """
        Search only visa embeddings

        Args:
            query: User query
            top_k: Number of results

        Returns:
            List of (similarity_score, visa_dict) tuples
        """
        if not self.visa_embeddings:
            self.logger.warning("⚠️  No visa embeddings found. Run index_visas() first.")
            return []

        self._load_model()

        # Encode query
        query_embedding = self.model.encode(query, convert_to_numpy=True)

        # Calculate similarities
        similarities = []
        for visa_id, data in self.visa_embeddings.items():
            # Cosine similarity
            similarity = self._cosine_similarity(query_embedding, data['embedding'])
            similarities.append((float(similarity), data['visa']))

        # Sort by similarity (highest first)
        similarities.sort(reverse=True, key=lambda x: x[0])

        return similarities[:top_k]

    def search_general_content(self, query: str, top_k: int = 10) -> List[Tuple[float, Dict]]:
        """
        Search only general content embeddings

        Args:
            query: User query
            top_k: Number of results

        Returns:
            List of (similarity_score, content_dict) tuples
        """
        if not self.general_embeddings:
            self.logger.warning("⚠️  No general content embeddings found. Run index_general_content() first.")
            return []

        self._load_model()

        # Encode query
        query_embedding = self.model.encode(query, convert_to_numpy=True)

        # Calculate similarities
        similarities = []
        for content_id, data in self.general_embeddings.items():
            # Cosine similarity
            similarity = self._cosine_similarity(query_embedding, data['embedding'])
            similarities.append((float(similarity), data['content']))

        # Sort by similarity (highest first)
        similarities.sort(reverse=True, key=lambda x: x[0])

        return similarities[:top_k]

    def search_all(
        self,
        query: str,
        max_visas: int = 10,
        max_general: int = 5,
        visa_weight: float = 1.0,
        general_weight: float = 1.0
    ) -> Tuple[List[Tuple[float, Dict]], List[Tuple[float, Dict]]]:
        """
        Search BOTH visas and general content with separate limits

        This is the RECOMMENDED method for comprehensive results.

        Args:
            query: User query
            max_visas: Max visa results
            max_general: Max general content results
            visa_weight: Weight for visa scores (for ranking)
            general_weight: Weight for general content scores (for ranking)

        Returns:
            Tuple of (visa_results, general_results)
            - visa_results: List of (score, visa_dict)
            - general_results: List of (score, content_dict)
        """
        visa_results = []
        general_results = []

        # Search visas
        if self.visa_embeddings:
            visa_results = self.search_visas(query, max_visas)
            # Apply weight
            if visa_weight != 1.0:
                visa_results = [(score * visa_weight, visa) for score, visa in visa_results]

        # Search general content
        if self.general_embeddings:
            general_results = self.search_general_content(query, max_general)
            # Apply weight
            if general_weight != 1.0:
                general_results = [(score * general_weight, content) for score, content in general_results]

        self.logger.info(f"🔍 Search results: {len(visa_results)} visas + {len(general_results)} general content")

        return visa_results, general_results

    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

    def _load_from_database(self, content_type: Optional[str] = None, version: str = 'latest'):
        """
        Load embeddings from database into memory for searching.

        Args:
            content_type: 'visa', 'general_content', or None for both
            version: 'latest' or specific version number
        """
        from services.assistant.repository import AssistantRepository

        embeddings = self.repo.get_embeddings(content_type=content_type, version=version)

        # Load actual content data from database
        assistant_repo = AssistantRepository()
        all_visas = {v.id: v.to_dict() for v in assistant_repo.get_visas()}
        all_general = {g.id: g.to_dict() for g in assistant_repo.get_general_content()}

        for emb_data in embeddings:
            emb_type = emb_data['content_type']
            content_id = emb_data['content_id']
            embedding = emb_data['embedding']

            if emb_type == 'visa':
                # Get actual visa data
                visa_data = all_visas.get(content_id)
                if visa_data:
                    key = f"visa_{content_id}"
                    self.visa_embeddings[key] = {
                        'embedding': embedding,
                        'content_id': content_id,
                        'visa': visa_data  # Add the actual visa data
                    }
            elif emb_type == 'general_content':
                # Get actual content data
                content_data = all_general.get(content_id)
                if content_data:
                    key = f"general_{content_id}"
                    self.general_embeddings[key] = {
                        'embedding': embedding,
                        'content_id': content_id,
                        'content': content_data  # Add the actual content data
                    }

        self.logger.debug(f"Loaded {len(embeddings)} embeddings from database (version={version})")

    def set_version(self, version: str = 'latest'):
        """
        Switch to a specific embedding version.

        Args:
            version: 'latest' or specific version number
        """
        self.current_version = version
        self.logger.info(f"Switched to embedding version: {version}")

        # Reload embeddings from database with new version
        self.visa_embeddings = {}
        self.general_embeddings = {}
        self._load_from_database(version=version)

    def get_available_versions(self) -> List[Dict]:
        """
        Get list of available embedding versions.

        Returns:
            List of version info dicts
        """
        return self.repo.get_embedding_versions()

    def get_stats(self) -> Dict:
        """Get embeddings statistics from DATABASE"""
        # Get stats from database
        db_stats = self.repo.get_stats(version=self.current_version)

        # Combine with in-memory stats
        return {
            'visa_embeddings': db_stats['visa_embeddings'],
            'general_embeddings': db_stats['general_embeddings'],
            'total_embeddings': db_stats['total_embeddings'],
            'current_version': self.current_version,
            'model_name': db_stats.get('model_name', 'all-MiniLM-L6-v2'),
            'in_memory_visas': len(self.visa_embeddings),
            'in_memory_general': len(self.general_embeddings),
            'model_loaded': self._model_loaded,
            # Legacy cache files (for migration info)
            'visa_cache_exists': self.visa_cache.exists(),
            'general_cache_exists': self.general_cache.exists()
        }

    def clear_cache(self, cache_type: str = 'all'):
        """
        Clear embeddings from DATABASE and legacy cache files

        Args:
            cache_type: 'all', 'visas', or 'general'
        """
        # Clear database embeddings
        if cache_type in ['all', 'visas']:
            deleted = self.repo.delete_embeddings(content_type='visa')
            self.logger.info(f"✅ Deleted {deleted} visa embeddings from database")
            self.visa_embeddings = {}

            # Also clear legacy cache file if exists
            if self.visa_cache.exists():
                self.visa_cache.unlink()
                self.logger.info("✅ Visa cache file removed")

        if cache_type in ['all', 'general']:
            deleted = self.repo.delete_embeddings(content_type='general_content')
            self.logger.info(f"✅ Deleted {deleted} general content embeddings from database")
            self.general_embeddings = {}

            # Also clear legacy cache file if exists
            if self.general_cache.exists():
                self.general_cache.unlink()
                self.logger.info("✅ General content cache file removed")

        if cache_type == 'all':
            self.logger.info("✅ All embeddings cleared from database and cache")
