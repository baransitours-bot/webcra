"""
Centralized Configuration System
All services get configuration from MySQL database via ConfigManager
YAML files are ONLY used as defaults on first run
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional
import yaml
from shared.config_manager import ConfigManager


class ServiceConfigLoader:
    """
    Centralized configuration loader for all services
    Priority: Runtime > Database > YAML Defaults
    """

    def __init__(self):
        self.config_mgr = ConfigManager()
        self._initialized = False

    def initialize_from_yaml_if_empty(self):
        """
        Load defaults from YAML files into database if database is empty
        This runs ONCE on first setup
        """
        if self._initialized:
            return

        # Check if database has configuration
        countries = self.config_mgr.get_countries()

        if not countries:
            # Database is empty, load from YAML defaults
            print("📥 First-time setup: Loading configuration defaults from YAML...")
            self._load_yaml_defaults()

        self._initialized = True

    def _load_yaml_defaults(self):
        """Load all configuration defaults from YAML files into database"""

        # 1. Load global config.yaml
        global_config_path = Path('config.yaml')
        if global_config_path.exists():
            with open(global_config_path, 'r') as f:
                global_config = yaml.safe_load(f)

            # Load countries
            if 'countries' in global_config:
                self.config_mgr.set_countries(global_config['countries'])
                print(f"  ✓ Loaded {len(global_config['countries'])} countries")

            # Load keywords
            if 'keywords' in global_config:
                self.config_mgr.set_list_config('keywords', global_config['keywords'])
                print(f"  ✓ Loaded {len(global_config['keywords'])} keywords")

            # Load visa categories
            if 'visa_categories' in global_config:
                self.config_mgr.set_list_config('visa_categories', global_config['visa_categories'])
                print(f"  ✓ Loaded {len(global_config['visa_categories'])} visa categories")

        # 2. Load service-specific configs
        self._load_service_yaml('crawler')
        self._load_service_yaml('classifier')
        self._load_service_yaml('matcher')
        self._load_service_yaml('assistant')

        print("✅ Configuration defaults loaded into database")

    def _load_service_yaml(self, service_name: str):
        """Load service-specific YAML config into database"""
        config_path = Path(f'services/{service_name}/config.yaml')

        if not config_path.exists():
            return

        with open(config_path, 'r') as f:
            service_config = yaml.safe_load(f)

        # Store service config as JSON in database
        if service_config:
            self.config_mgr.set_dict_config(f'{service_name}_config', service_config)
            print(f"  ✓ Loaded {service_name} configuration")

    # ========== SERVICE CONFIG GETTERS ==========

    def get_crawler_config(self) -> Dict[str, Any]:
        """Get complete crawler configuration from database"""
        self.initialize_from_yaml_if_empty()

        # Load from ConfigManager (DB > YAML defaults)
        service_config = self.config_mgr.get_dict_config('crawler_config', service='crawler', default={})

        # Get browser-specific configuration
        browser_config = service_config.get('browser', {})
        
        config = {
            'crawling': {
                'max_depth': self.config_mgr.get('crawler.max_depth', 3),
                'max_pages_per_country': self.config_mgr.get('crawler.max_pages', 100),
                'delay_between_requests': self.config_mgr.get('crawler.delay', 1.0),
                'concurrent_requests': service_config.get('crawling', {}).get('concurrent_requests', 1),
                'timeout': service_config.get('crawling', {}).get('timeout', 30),
                'robots_txt': service_config.get('crawling', {}).get('robots_txt', True),
                'user_agent': service_config.get('crawling', {}).get('user_agent', 'Mozilla/5.0 (compatible; ImmigrationBot/1.0)')
            },
            'keywords': self.config_mgr.get_list_config('keywords', []),
            'download_extensions': service_config.get('download_extensions', ['.pdf', '.doc', '.docx', '.xlsx']),
            'exclude_patterns': service_config.get('exclude_patterns', ['/news/', '/media/', '/contact/', '/about/']),
            # Browser-specific configuration (single-threaded, no parallel processing)
            'browser': {
                'headless': browser_config.get('headless', True),
                'browser_type': browser_config.get('browser_type', 'chromium'),
                'page_load_wait': browser_config.get('page_load_wait', 2000),
                'screenshot_on_error': browser_config.get('screenshot_on_error', False),
                # Timeout settings for browser operations
                'page_timeout_ms': browser_config.get('page_timeout_ms', 20000),
                'dynamic_wait_ms': browser_config.get('dynamic_wait_ms', 1000),
                'browser_launch_timeout_ms': browser_config.get('browser_launch_timeout_ms', 30000),
                # User agent for browser mode
                'user_agent': browser_config.get(
                    'user_agent',
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                ),
            }
        }

        return config

    def get_classifier_config(self) -> Dict[str, Any]:
        """Get complete classifier configuration from database"""
        self.initialize_from_yaml_if_empty()

        service_config = self.config_mgr.get_dict_config('classifier_config', service='classifier', default={})
        llm_config = self.config_mgr.get_llm_config()

        config = {
            'llm': llm_config,
            'visa_categories': self.config_mgr.get_list_config('visa_categories', []),
            'visa_type_keywords': self.config_mgr.get_dict_config('visa_type_keywords', service='classifier', default={}),
            'patterns': self.config_mgr.get_dict_config('patterns', service='classifier', default={}),
            'extraction_schema': self.config_mgr.get_extraction_schema(),  # Configurable extraction schema
            'extraction_fields': service_config.get('extraction_fields', []),
            'batch_size': service_config.get('batch_size', 1),
            'retry_attempts': service_config.get('retry_attempts', 2)
        }

        return config

    def get_matcher_config(self) -> Dict[str, Any]:
        """Get complete matcher configuration from database"""
        self.initialize_from_yaml_if_empty()

        service_config = self.config_mgr.get_dict_config('matcher_config', service='matcher', default={})

        # Return full config structure expected by matcher/scorer
        config = {
            'scoring': service_config.get('scoring', {
                'age_match': 20,
                'education_match': 30,
                'experience_match': 25,
                'language_match': 15,
                'other': 10
            }),
            'education_levels': service_config.get('education_levels', {
                'phd': 5,
                'masters': 4,
                'bachelors': 3,
                'diploma': 2,
                'secondary': 1
            }),
            'thresholds': service_config.get('thresholds', {
                'high_match': 80,
                'medium_match': 60,
                'low_match': 40
            })
        }

        return config

    def get_assistant_config(self) -> Dict[str, Any]:
        """Get complete assistant configuration from database"""
        self.initialize_from_yaml_if_empty()

        service_config = self.config_mgr.get_dict_config('assistant_config', service='assistant', default={})
        llm_config = self.config_mgr.get_llm_config()

        config = {
            'llm': llm_config,
            'retrieval': service_config.get('retrieval', {
                'top_k': 5,
                'similarity_threshold': 0.7
            }),
            'context': service_config.get('context', {
                'max_visas': 5,
                'max_general_content': 5,
                'max_history': 10
            }),
            'response_style': service_config.get('response_style', 'professional'),
            'use_enhanced_retrieval': service_config.get('use_enhanced_retrieval', True)
        }

        return config

    def get_countries(self) -> Dict[str, Dict]:
        """Get all countries from database"""
        self.initialize_from_yaml_if_empty()
        return self.config_mgr.get_countries()

    def get_country_list(self) -> list:
        """Get list of country codes"""
        countries = self.get_countries()
        return list(countries.keys())


# Global instance
_service_config = None


def get_service_config() -> ServiceConfigLoader:
    """Get global service config loader instance"""
    global _service_config
    if _service_config is None:
        _service_config = ServiceConfigLoader()
    return _service_config
