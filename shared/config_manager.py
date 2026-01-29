"""
Unified Configuration Manager
Reads settings from: .env > MySQL Database > YAML (in priority order)

CONFIGURATION HIERARCHY:
- .env (HIGHEST PRIORITY): Secrets, API keys, system overrides
- MySQL Database (RUNTIME): User-editable settings via UI
- YAML (BOOTSTRAP): Default values loaded on first run

YAML files are BOOTSTRAP ONLY - used to populate MySQL initially.
After bootstrap, MySQL is the source of truth for all editable settings.
"""

import os
import yaml
import json
from typing import Any, Optional, Dict, List
from dotenv import load_dotenv
from sqlalchemy import text
from dataclasses import dataclass


@dataclass
class SettingDefinition:
    """Definition of a configurable setting"""
    key: str
    default: Any
    type: str
    category: str
    description: str
    scope: str = 'application'
    service_name: str = None
    is_editable: bool = True


class ServiceConfig:
    """
    Wrapper for service-specific configuration.
    Provides typed access to service settings.
    """

    def __init__(self, config_manager: 'ConfigManager', service_name: str):
        self._config = config_manager
        self._service = service_name

    def get(self, key: str, default: Any = None) -> Any:
        """Get service setting with service prefix"""
        full_key = f"{self._service}.{key}"
        return self._config.get(full_key, default, service=self._service)

    def set(self, key: str, value: Any, description: str = None) -> bool:
        """Set service setting"""
        full_key = f"{self._service}.{key}"
        return self._config.set(
            full_key, value,
            scope='service',
            service_name=self._service,
            description=description
        )

    def get_all(self) -> Dict[str, Any]:
        """Get all settings for this service"""
        return self._config.get_service_settings(self._service)


class ConfigManager:
    """
    Centralized configuration management
    Priority: .env > MySQL Database > YAML defaults

    Features:
    - Bootstrap from YAML on first run
    - Audit logging for changes
    - Service-specific configuration
    - Type-safe value conversion
    - Uses MySQL for all settings storage
    """

    # Default settings to bootstrap if database is empty
    DEFAULT_SETTINGS = [
        SettingDefinition('llm.provider', 'openrouter', 'string', 'llm', 'LLM provider'),
        SettingDefinition('llm.model', 'google/gemini-2.0-flash-001:free', 'string', 'llm', 'Model to use'),
        SettingDefinition('llm.temperature', 0.3, 'float', 'llm', 'LLM temperature (0.0-1.0)'),
        SettingDefinition('llm.max_tokens', 2000, 'integer', 'llm', 'Max tokens per request'),
        SettingDefinition('crawler.delay', 2.0, 'float', 'crawler', 'Delay between requests (seconds)', 'service', 'crawler'),
        SettingDefinition('crawler.max_pages', 50, 'integer', 'crawler', 'Max pages per country', 'service', 'crawler'),
        SettingDefinition('crawler.max_depth', 3, 'integer', 'crawler', 'Max crawl depth', 'service', 'crawler'),
        SettingDefinition('crawler.mode', 'simple', 'string', 'crawler', 'Crawl mode: simple or browser', 'service', 'crawler'),
        SettingDefinition('crawler.timeout', 30, 'integer', 'crawler', 'Request timeout (seconds)', 'service', 'crawler'),
        SettingDefinition('crawler.headless', True, 'boolean', 'crawler', 'Run browser in headless mode', 'service', 'crawler'),
        SettingDefinition('app.log_level', 'INFO', 'string', 'app', 'Logging level'),
        SettingDefinition('app.default_country', 'australia', 'string', 'app', 'Default country in UI'),
    ]

    def __init__(self):
        """Initialize ConfigManager with MySQL database connection"""
        # Import Database here to avoid circular imports
        from shared.database import Database
        
        self._db = None
        self._bootstrapped = False

        # Load .env file if exists
        from pathlib import Path
        env_file = Path('.env')
        if env_file.exists():
            load_dotenv(env_file)

        # Cache for database settings
        self._db_cache = None
        self._yaml_cache = {}

        # Initialize database connection
        try:
            self._db = Database()
        except Exception as e:
            print(f"Warning: Could not initialize database connection: {e}")
            print("ConfigManager will use .env and YAML fallback only")

        # Bootstrap on first access
        self._ensure_bootstrapped()

    def get(self, key: str, default: Any = None, service: Optional[str] = None) -> Any:
        """
        Get configuration value with priority: .env > MySQL Database > YAML

        Args:
            key: Config key (e.g., 'llm.provider', 'OPENROUTER_API_KEY')
            default: Default value if not found
            service: Service name for YAML lookup (e.g., 'crawler', 'classifier')

        Returns:
            Configuration value
        """
        # 1. Check environment variables (highest priority)
        env_key = key.upper().replace('.', '_')
        env_value = os.getenv(env_key)
        if env_value is not None:
            return self._convert_type(env_value)

        # 2. Check MySQL database settings
        db_value = self._get_from_db(key)
        if db_value is not None:
            return db_value

        # 3. Check YAML config (lowest priority)
        if service:
            yaml_value = self._get_from_yaml(service, key)
            if yaml_value is not None:
                return yaml_value

        return default

    def set(self, key: str, value: Any, scope: str = 'application',
            service_name: str = None, description: str = None,
            changed_by: str = 'user', change_reason: str = None) -> bool:
        """
        Save setting to MySQL database with audit logging

        Args:
            key: Setting key (e.g., 'llm.provider')
            value: Setting value
            scope: 'application' or 'service'
            service_name: Service name if scope is 'service'
            description: Setting description
            changed_by: Who made the change
            change_reason: Reason for change

        Returns:
            True if successful
        """
        if not self._db:
            print(f"Error: Database not available for saving setting {key}")
            return False

        try:
            # Determine type
            value_type = type(value).__name__
            if value_type == 'int':
                value_type = 'integer'
            elif value_type == 'float':
                value_type = 'float'
            elif value_type == 'bool':
                value_type = 'boolean'
            else:
                value_type = 'string'

            with self._db.get_connection() as conn:
                # Get old value for audit log
                result = conn.execute(text("SELECT value FROM settings WHERE `key` = :key"), {'key': key})
                row = result.fetchone()
                old_value = row[0] if row else None

                # Determine category from key
                category = key.split('.')[0] if '.' in key else 'general'

                # Save to database (MySQL syntax)
                conn.execute(text("""
                    INSERT INTO settings (`key`, value, type, category, scope, service_name, description, updated_at)
                    VALUES (:key, :value, :type, :category, :scope, :service_name, :description, CURRENT_TIMESTAMP)
                    ON DUPLICATE KEY UPDATE
                        value = :value,
                        type = :type,
                        category = :category,
                        scope = :scope,
                        service_name = :service_name,
                        description = :description,
                        updated_at = CURRENT_TIMESTAMP
                """), {
                    'key': key,
                    'value': str(value),
                    'type': value_type,
                    'category': category,
                    'scope': scope,
                    'service_name': service_name,
                    'description': description
                })

                # Log to audit table
                if old_value != str(value):
                    try:
                        conn.execute(text("""
                            INSERT INTO settings_audit (setting_key, old_value, new_value, changed_by, change_reason)
                            VALUES (:key, :old_value, :new_value, :changed_by, :change_reason)
                        """), {
                            'key': key,
                            'old_value': old_value,
                            'new_value': str(value),
                            'changed_by': changed_by,
                            'change_reason': change_reason
                        })
                    except:
                        pass  # Audit table might not exist

            # Clear cache
            self._db_cache = None
            return True

        except Exception as e:
            print(f"Error saving setting {key}: {e}")
            return False

    def get_all(self, category: Optional[str] = None) -> Dict[str, Any]:
        """
        Get all settings, optionally filtered by category

        Args:
            category: Filter by category (e.g., 'llm', 'crawler')

        Returns:
            Dictionary of settings
        """
        settings = {}

        if not self._db:
            return settings

        # Get from MySQL database
        try:
            with self._db.get_connection() as conn:
                if category:
                    result = conn.execute(text("""
                        SELECT `key`, value, type FROM settings
                        WHERE category = :category
                    """), {'category': category})
                else:
                    result = conn.execute(text("SELECT `key`, value, type FROM settings"))

                for row in result.fetchall():
                    settings[row[0]] = self._convert_type_from_db(row[1], row[2])

        except Exception as e:
            print(f"Error getting all settings: {e}")

        return settings

    def get_api_key(self, provider: str = None) -> Optional[str]:
        """
        Get API key for LLM provider

        Args:
            provider: 'openrouter' or 'openai' (defaults to current provider)

        Returns:
            API key or None
        """
        if not provider:
            provider = self.get('llm.provider', 'openrouter')

        # Try environment variable first
        env_keys = {
            'openrouter': 'OPENROUTER_API_KEY',
            'openai': 'OPENAI_API_KEY'
        }

        env_key = env_keys.get(provider.lower())
        if env_key:
            api_key = os.getenv(env_key)
            if api_key:
                return api_key

        # Try database
        db_key = f'{provider}.api_key'
        return self.get(db_key)

    def _get_from_db(self, key: str) -> Optional[Any]:
        """Get value from MySQL database"""
        if not self._db:
            return None

        try:
            # Load cache if needed
            if self._db_cache is None:
                self._db_cache = {}
                with self._db.get_connection() as conn:
                    result = conn.execute(text("SELECT `key`, value, type FROM settings"))
                    for row in result.fetchall():
                        self._db_cache[row[0]] = self._convert_type_from_db(row[1], row[2])

            if self._db_cache and key in self._db_cache:
                return self._db_cache[key]

        except Exception as e:
            print(f"Error getting from database: {e}")

        return None

    def _get_from_yaml(self, service: str, key: str) -> Optional[Any]:
        """Get value from service YAML config"""
        try:
            from pathlib import Path
            
            # Load cache if needed
            if service not in self._yaml_cache:
                if service == 'global':
                    yaml_path = Path("config.yaml")
                else:
                    yaml_path = Path(f"services/{service}/config.yaml")
                    if not yaml_path.exists():
                        yaml_path = Path("config.yaml")

                if yaml_path.exists():
                    with open(yaml_path, 'r') as f:
                        self._yaml_cache[service] = yaml.safe_load(f)
                else:
                    self._yaml_cache[service] = {}

            # Navigate nested keys (e.g., 'llm.provider' -> config['llm']['provider'])
            config = self._yaml_cache[service]
            parts = key.split('.')

            for part in parts:
                if isinstance(config, dict) and part in config:
                    config = config[part]
                else:
                    return None

            return config

        except Exception:
            return None

    def _convert_type(self, value: str) -> Any:
        """Convert string value to appropriate type"""
        if isinstance(value, str):
            if value.lower() in ('true', 'yes', '1'):
                return True
            if value.lower() in ('false', 'no', '0'):
                return False

            try:
                if '.' in value:
                    return float(value)
                return int(value)
            except ValueError:
                return value
        return value

    def _convert_type_from_db(self, value: str, value_type: str) -> Any:
        """Convert database value to appropriate type"""
        if value_type == 'integer':
            return int(value)
        elif value_type == 'float':
            return float(value)
        elif value_type == 'boolean':
            return value.lower() in ('true', '1', 'yes')
        else:
            return value

    def get_llm_config(self) -> Dict[str, Any]:
        """Get complete LLM configuration"""
        provider = self.get('llm.provider', 'openrouter')

        return {
            'provider': provider,
            'model': self.get('llm.model', 'google/gemini-2.0-flash-001:free'),
            'temperature': self.get('llm.temperature', 0.3),
            'max_tokens': self.get('llm.max_tokens', 2000),
            'api_key': self.get_api_key(provider)
        }

    def get_crawler_config(self) -> Dict[str, Any]:
        """Get crawler configuration"""
        return {
            'delay': self.get('crawler.delay', 2.0),
            'max_pages': self.get('crawler.max_pages', 50),
            'max_depth': self.get('crawler.max_depth', 3)
        }

    # === Country Management ===

    def get_countries(self) -> Dict[str, Dict]:
        """
        Get all country configurations

        Returns:
            Dict of country configs with country code as key
        """
        # Try database first
        if self._db:
            try:
                with self._db.get_connection() as conn:
                    result = conn.execute(text("""
                        SELECT value FROM settings
                        WHERE `key` = 'countries' AND type = 'json'
                    """))
                    row = result.fetchone()

                    if row:
                        return json.loads(row[0])

            except Exception:
                pass

        # Fallback to YAML
        return self._get_from_yaml('global', 'countries') or {}

    def set_countries(self, countries: Dict[str, Dict]) -> bool:
        """
        Save country configurations to database

        Args:
            countries: Dict of country configs

        Returns:
            True if successful
        """
        if not self._db:
            return False

        try:
            with self._db.get_connection() as conn:
                conn.execute(text("""
                    INSERT INTO settings (`key`, value, type, updated_at)
                    VALUES ('countries', :value, 'json', CURRENT_TIMESTAMP)
                    ON DUPLICATE KEY UPDATE value = :value, updated_at = CURRENT_TIMESTAMP
                """), {'value': json.dumps(countries)})

            self._db_cache = None
            return True

        except Exception as e:
            print(f"Error saving countries: {e}")
            return False

    def add_country(self, code: str, name: str, base_url: str, seed_urls: list) -> bool:
        """
        Add or update a country configuration

        Args:
            code: Country code (e.g., 'ca', 'uk')
            name: Country name
            base_url: Base URL for the country site
            seed_urls: List of seed URLs to start crawling

        Returns:
            True if successful
        """
        countries = self.get_countries()

        countries[code] = {
            'name': name,
            'code': code.upper(),
            'base_url': base_url,
            'seed_urls': seed_urls
        }

        return self.set_countries(countries)

    def remove_country(self, code: str) -> bool:
        """Remove a country configuration"""
        countries = self.get_countries()

        if code in countries:
            del countries[code]
            return self.set_countries(countries)

        return False

    # === List Config Management ===

    def get_list_config(self, key: str, default: list = None) -> list:
        """
        Get a list configuration (e.g., keywords, visa_categories)

        Args:
            key: Config key (e.g., 'keywords', 'visa_categories')
            default: Default value

        Returns:
            List configuration
        """
        # Try database first
        if self._db:
            try:
                with self._db.get_connection() as conn:
                    result = conn.execute(text("""
                        SELECT value FROM settings
                        WHERE `key` = :key AND type = 'json'
                    """), {'key': key})
                    row = result.fetchone()

                    if row:
                        return json.loads(row[0])

            except Exception:
                pass

        # Fallback to YAML
        yaml_value = self._get_from_yaml('global', key)
        if yaml_value is not None:
            return yaml_value

        return default or []

    def set_list_config(self, key: str, value: list) -> bool:
        """
        Save a list configuration to database

        Args:
            key: Config key
            value: List value

        Returns:
            True if successful
        """
        if not self._db:
            return False

        try:
            with self._db.get_connection() as conn:
                conn.execute(text("""
                    INSERT INTO settings (`key`, value, type, updated_at)
                    VALUES (:key, :value, 'json', CURRENT_TIMESTAMP)
                    ON DUPLICATE KEY UPDATE value = :value, updated_at = CURRENT_TIMESTAMP
                """), {'key': key, 'value': json.dumps(value)})

            self._db_cache = None
            return True

        except Exception as e:
            print(f"Error saving list config: {e}")
            return False

    # === Dict Config Management ===

    def get_dict_config(self, key: str, service: str = 'global', default: dict = None) -> dict:
        """
        Get a dict configuration (e.g., patterns, visa_type_keywords)

        Args:
            key: Config key
            service: Service name for YAML lookup
            default: Default value

        Returns:
            Dict configuration
        """
        # Try database first
        if self._db:
            try:
                with self._db.get_connection() as conn:
                    result = conn.execute(text("""
                        SELECT value FROM settings
                        WHERE `key` = :key AND type = 'json'
                    """), {'key': key})
                    row = result.fetchone()

                    if row:
                        return json.loads(row[0])

            except Exception:
                pass

        # Fallback to YAML
        yaml_value = self._get_from_yaml(service, key)
        if yaml_value is not None:
            return yaml_value

        return default or {}

    def set_dict_config(self, key: str, value: dict) -> bool:
        """
        Save a dict configuration to database

        Args:
            key: Config key
            value: Dict value

        Returns:
            True if successful
        """
        if not self._db:
            return False

        try:
            with self._db.get_connection() as conn:
                conn.execute(text("""
                    INSERT INTO settings (`key`, value, type, updated_at)
                    VALUES (:key, :value, 'json', CURRENT_TIMESTAMP)
                    ON DUPLICATE KEY UPDATE value = :value, updated_at = CURRENT_TIMESTAMP
                """), {'key': key, 'value': json.dumps(value)})

            self._db_cache = None
            return True

        except Exception as e:
            print(f"Error saving dict config: {e}")
            return False

    # === Extraction Schema Management ===

    def get_extraction_schema(self) -> Dict:
        """
        Get extraction schema configuration for Classifier

        Returns:
            Extraction schema configuration
        """
        schema = self.get_dict_config('extraction_schema', service='classifier', default=None)

        if not schema:
            # Return default schema
            from shared.extraction_schema import SCHEMA_PRESETS, get_default_schema
            default_preset = get_default_schema()
            return SCHEMA_PRESETS[default_preset]

        return schema

    def set_extraction_schema(self, schema: Dict) -> bool:
        """
        Save extraction schema configuration

        Args:
            schema: Schema configuration dict

        Returns:
            True if successful
        """
        # Validate schema before saving
        from shared.extraction_schema import validate_schema
        is_valid, errors = validate_schema(schema)

        if not is_valid:
            print(f"Invalid schema: {errors}")
            return False

        return self.set_dict_config('extraction_schema', schema)

    def load_schema_preset(self, preset_name: str) -> bool:
        """
        Load a schema preset by name

        Args:
            preset_name: Preset name (basic, standard, comprehensive)

        Returns:
            True if successful
        """
        from shared.extraction_schema import SCHEMA_PRESETS

        if preset_name not in SCHEMA_PRESETS:
            print(f"Unknown preset: {preset_name}")
            return False

        schema = SCHEMA_PRESETS[preset_name]
        return self.set_extraction_schema(schema)

    def reset_to_defaults(self) -> bool:
        """
        Clear all database settings to reset to YAML defaults

        Returns:
            True if successful
        """
        if not self._db:
            return False

        try:
            with self._db.get_connection() as conn:
                conn.execute(text("DELETE FROM settings"))

            self._db_cache = None
            self._yaml_cache = {}
            return True

        except Exception as e:
            print(f"Error resetting config: {e}")
            return False

    # === Bootstrap Methods ===

    def _ensure_bootstrapped(self):
        """Bootstrap MySQL database from YAML defaults if needed"""
        if self._bootstrapped or not self._db:
            return

        try:
            with self._db.get_connection() as conn:
                # Check if settings table has data
                result = conn.execute(text("SELECT COUNT(*) FROM settings"))
                count = result.fetchone()[0]

                if count == 0:
                    self._bootstrap_from_defaults()

            self._bootstrapped = True

        except Exception as e:
            print(f"Bootstrap check failed: {e}")
            self._bootstrapped = True

    def _bootstrap_from_defaults(self):
        """Populate MySQL database with default settings"""
        print("Bootstrapping configuration from defaults...")

        for setting in self.DEFAULT_SETTINGS:
            self.set(
                key=setting.key,
                value=setting.default,
                scope=setting.scope,
                service_name=setting.service_name,
                description=setting.description,
                changed_by='bootstrap',
                change_reason='Initial bootstrap from defaults'
            )

        # Also bootstrap from YAML files if they have additional settings
        self._bootstrap_from_yaml('crawler')
        self._bootstrap_from_yaml('classifier')

        print("Configuration bootstrap complete.")

    def _bootstrap_from_yaml(self, service: str):
        """Bootstrap additional settings from service YAML file"""
        from pathlib import Path
        
        yaml_path = Path(f"services/{service}/config.yaml")
        if not yaml_path.exists():
            return

        try:
            with open(yaml_path, 'r') as f:
                yaml_config = yaml.safe_load(f)

            if not yaml_config:
                return

            # Bootstrap specific settings from YAML
            if service == 'crawler':
                self._bootstrap_crawler_yaml(yaml_config)
            elif service == 'classifier':
                self._bootstrap_classifier_yaml(yaml_config)

        except Exception as e:
            print(f"Error bootstrapping from {service} YAML: {e}")

    def _bootstrap_crawler_yaml(self, yaml_config: Dict):
        """Bootstrap crawler-specific settings from YAML"""
        crawling = yaml_config.get('crawling', {})
        browser = yaml_config.get('browser', {})

        settings_map = {
            'crawler.concurrent_requests': crawling.get('concurrent_requests', 1),
            'crawler.robots_txt': crawling.get('robots_txt', True),
            'crawler.user_agent': crawling.get('user_agent', ''),
            'crawler.browser_type': browser.get('browser_type', 'chromium'),
            'crawler.page_load_wait': browser.get('page_load_wait', 2000),
            'crawler.block_resources': browser.get('block_resources', True),
            'crawler.max_retries': browser.get('max_retries', 3),
        }

        for key, value in settings_map.items():
            if value is not None and value != '':
                # Only set if not already in database
                if self._get_from_db(key) is None:
                    self.set(key, value, scope='service', service_name='crawler',
                            changed_by='bootstrap', change_reason='Bootstrap from YAML')

    def _bootstrap_classifier_yaml(self, yaml_config: Dict):
        """Bootstrap classifier-specific settings from YAML"""
        llm = yaml_config.get('llm', {})

        # These are already handled by DEFAULT_SETTINGS, but check for overrides
        if 'temperature' in llm and self._get_from_db('llm.temperature') is None:
            self.set('llm.temperature', llm['temperature'],
                    changed_by='bootstrap', change_reason='Bootstrap from YAML')

    # === Service Config Access ===

    def get_service_config(self, service_name: str) -> ServiceConfig:
        """
        Get a ServiceConfig wrapper for a specific service

        Args:
            service_name: Service name (e.g., 'crawler', 'classifier')

        Returns:
            ServiceConfig instance for the service
        """
        return ServiceConfig(self, service_name)

    def get_service_settings(self, service_name: str) -> Dict[str, Any]:
        """
        Get all settings for a specific service

        Args:
            service_name: Service name

        Returns:
            Dictionary of service settings
        """
        settings = {}

        if not self._db:
            return settings

        try:
            with self._db.get_connection() as conn:
                # Get settings where key starts with service name or service_name matches
                result = conn.execute(text("""
                    SELECT `key`, value, type FROM settings
                    WHERE `key` LIKE :key_pattern OR service_name = :service_name
                """), {
                    'key_pattern': f"{service_name}.%",
                    'service_name': service_name
                })

                for row in result.fetchall():
                    key = row[0]
                    # Strip service prefix for cleaner keys
                    clean_key = key.replace(f"{service_name}.", '') if key.startswith(f"{service_name}.") else key
                    settings[clean_key] = self._convert_type_from_db(row[1], row[2])

        except Exception as e:
            print(f"Error getting service settings: {e}")

        return settings

    # === Audit Log Access ===

    def get_audit_log(self, key: str = None, limit: int = 50) -> List[Dict]:
        """
        Get settings audit log

        Args:
            key: Optional setting key to filter
            limit: Max entries to return

        Returns:
            List of audit log entries
        """
        entries = []

        if not self._db:
            return entries

        try:
            # Validate and sanitize limit for safe SQL injection prevention
            try:
                limit = int(limit)
            except (ValueError, TypeError):
                limit = 50
            if limit <= 0 or limit > 1000:
                limit = 50 if limit <= 0 else 1000
            
            with self._db.get_connection() as conn:
                if key:
                    # Use f-string for LIMIT (safe after int validation) to avoid MySQL binding issues
                    result = conn.execute(text(f"""
                        SELECT * FROM settings_audit
                        WHERE setting_key = :key
                        ORDER BY changed_at DESC
                        LIMIT {limit}
                    """), {'key': key})
                else:
                    result = conn.execute(text(f"""
                        SELECT * FROM settings_audit
                        ORDER BY changed_at DESC
                        LIMIT {limit}
                    """))

                for row in result.fetchall():
                    entries.append(dict(row._mapping))

        except Exception as e:
            print(f"Warning: Could not retrieve audit log: {e}")

        return entries

    def get_setting_source(self, key: str) -> str:
        """
        Determine the source of a setting value

        Args:
            key: Setting key

        Returns:
            Source string: '.env', 'mysql', or 'yaml'
        """
        env_key = key.upper().replace('.', '_')
        if os.getenv(env_key):
            return '.env'

        if self._get_from_db(key) is not None:
            return 'mysql'

        return 'yaml'


# Global instance
_config = None

def get_config() -> ConfigManager:
    """Get global config instance"""
    global _config
    if _config is None:
        _config = ConfigManager()
    return _config
