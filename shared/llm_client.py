"""
LLM Client - Minimal replacement for deprecated services.assistant.LLMClient

Provides basic chat completion functionality for classification tasks.
Supports OpenAI and OpenRouter providers with existing configuration integration.

Usage:
    from shared.llm_client import LLMClient
    
    client = LLMClient()
    response = client.chat([
        {"role": "user", "content": "Extract visa information from: ..."}
    ])
"""

import os
from typing import List, Dict, Any, Optional
from shared.config_manager import ConfigManager
from shared.logger import setup_logger


class LLMClient:
    """
    Minimal LLM client for classification tasks.
    
    Responsibilities:
    - Chat completion with OpenAI/OpenRouter APIs
    - Configuration integration via ConfigManager
    - Debug vs production error handling
    - Graceful fallback when LLM unavailable
    
    Does NOT:
    - Support streaming (not needed for classification)
    - Handle retries or model switching
    - Provide assistant chat features
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize LLM client with configuration.

        Args:
            config: Optional legacy dict config (for backward compatibility)
        """
        from datetime import datetime
        log_filename = f"llm_client_{datetime.now().strftime('%Y%m%d')}.log"
        self.logger = setup_logger('llm_client', log_file=log_filename)

        self.config_manager = ConfigManager() if config is None else None
        self.legacy_config = config
        self.client = None

        # Initialize OpenAI client
        self._init_client()
    
    def _init_client(self):
        """Initialize OpenAI client with proper configuration."""
        self.logger.info("Starting LLM client initialization...")

        try:
            self.logger.info("Step 1: Importing OpenAI library...")
            from openai import OpenAI
            self.logger.info("✓ OpenAI library imported successfully")

            # Get LLM configuration
            self.logger.info("Step 2: Loading configuration...")
            if self.config_manager:
                self.logger.info("   Using ConfigManager for configuration")
                llm_config = self.config_manager.get_llm_config()
                provider = llm_config.get('provider', 'openrouter')
                self.logger.info(f"   Provider: {provider}")

                api_key_name = f"{provider.upper()}_API_KEY"
                self.logger.info(f"   Looking for API key: {api_key_name}")
                api_key = self.config_manager.get_api_key(provider)  # Pass provider name, not env var name
            else:
                # Legacy config fallback
                self.logger.info("   Using legacy config")
                provider = self.legacy_config.get('llm', {}).get('provider', 'openrouter')
                provider_config = self.legacy_config.get('llm', {}).get(provider, {})
                api_key_env = provider_config.get('api_key_env', f"{provider.upper()}_API_KEY")
                self.logger.info(f"   Looking for API key in env: {api_key_env}")
                api_key = os.getenv(api_key_env)

            if not api_key:
                self.logger.error(f"❌ API key not found!")
                self.logger.error(f"   Expected: {provider.upper()}_API_KEY in .env file")
                raise ValueError(f"Missing API key for {provider}. Please set {provider.upper()}_API_KEY environment variable.")

            self.logger.info(f"✓ API key found (length: {len(api_key)} chars)")

            # Set up client based on provider
            self.logger.info("Step 3: Initializing OpenAI client...")
            if provider == 'openrouter':
                self.logger.info("   Creating OpenRouter client...")
                self.client = OpenAI(
                    api_key=api_key,
                    base_url="https://openrouter.ai/api/v1"
                )
                self.logger.info("✓ OpenRouter client created")
            elif provider == 'openai':
                self.logger.info("   Creating OpenAI client...")
                self.client = OpenAI(api_key=api_key)
                self.logger.info("✓ OpenAI client created")
            else:
                raise ValueError(f"Unsupported LLM provider: {provider}")

            self.provider = provider
            self._log_success()

        except ImportError as e:
            self.logger.error(f"❌ ImportError at initialization")
            self.logger.error(f"   Error: {e}")
            self._handle_init_error(f"OpenAI library not installed: {e}")
        except ValueError as e:
            self.logger.error(f"❌ ValueError at initialization")
            self.logger.error(f"   Error: {e}")
            self._handle_init_error(str(e))
        except Exception as e:
            self.logger.error(f"❌ Unexpected error at initialization")
            self.logger.error(f"   Error type: {type(e).__name__}")
            self.logger.error(f"   Error: {e}")
            import traceback
            self.logger.error(f"   Traceback:\n{traceback.format_exc()}")
            self._handle_init_error(f"Failed to initialize LLM client: {e}")
    
    def _log_success(self):
        """Log successful initialization."""
        self.logger.info(f"✅ LLM client initialized successfully")
        self.logger.info(f"   Provider: {self.provider}")

    def _handle_init_error(self, error_msg: str):
        """Handle initialization errors - always log."""
        self.logger.error(f"❌ LLM initialization failed: {error_msg}")
        self.logger.warning("⚠️ Classifier will use pattern-based extraction")
        # Set client to None so caller knows initialization failed
        self.client = None
    
    def _is_debug_mode(self) -> bool:
        """Check if debug mode is enabled."""
        if self.config_manager:
            return self.config_manager.get('debug.enabled', False)
        elif self.legacy_config:
            return self.legacy_config.get('debug', {}).get('enabled', False)
        return False
    
    def chat(self, messages: List[Dict[str, str]]) -> str:
        """
        Send chat completion request to LLM.
        
        Args:
            messages: List of message dicts with 'role' and 'content' keys
            
        Returns:
            Response text from LLM
            
        Raises:
            RuntimeError: If LLM client not initialized or API call fails
        """
        if not self.client:
            raise RuntimeError("LLM client not initialized")
        
        try:
            # Get model from configuration
            if self.config_manager:
                llm_config = self.config_manager.get_llm_config()
                model = llm_config.get('model')
                temperature = llm_config.get('temperature', 0.3)
                max_tokens = llm_config.get('max_tokens', 2000)
            else:
                # Legacy config fallback
                provider_config = self.legacy_config.get('llm', {}).get(self.provider, {})
                model = provider_config.get('model')
                temperature = self.legacy_config.get('llm', {}).get('temperature', 0.3)
                max_tokens = self.legacy_config.get('llm', {}).get('max_tokens', 2000)
            
            if not model:
                # Default models by provider
                model = "google/gemini-2.0-flash-001:free" if self.provider == 'openrouter' else "gpt-4o-mini"
            
            # Make API call
            response = self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            content = response.choices[0].message.content
            if self._is_debug_mode():
                self.logger.debug(f"LLM response length: {len(content)} chars")
            
            return content
            
        except Exception as e:
            error_msg = f"LLM API call failed: {e}"
            if self._is_debug_mode():
                self.logger.warning(f"⚠️ {error_msg}")
            raise RuntimeError(error_msg)
