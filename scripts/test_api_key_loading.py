#!/usr/bin/env python3
"""
Quick test to verify API key is loading correctly
"""

import os
from pathlib import Path
from dotenv import load_dotenv

print("=" * 70)
print("API KEY LOADING TEST")
print("=" * 70)

# Check .env exists
print("\n[1] Checking .env file...")
env_file = Path(".env")
if env_file.exists():
    print(f"✅ .env exists at: {env_file.absolute()}")
else:
    print("❌ .env NOT FOUND")
    exit(1)

# Load .env
print("\n[2] Loading .env...")
load_dotenv(env_file)
print("✅ .env loaded")

# Check if key is in environment
print("\n[3] Checking environment variable...")
api_key = os.getenv("OPENROUTER_API_KEY")
if api_key:
    print(f"✅ OPENROUTER_API_KEY found (length: {len(api_key)} chars)")
    print(f"   Starts with: {api_key[:15]}...")
else:
    print("❌ OPENROUTER_API_KEY not in environment")
    exit(1)

# Test ConfigManager
print("\n[4] Testing ConfigManager...")
from shared.config_manager import ConfigManager

config = ConfigManager()
retrieved_key = config.get_api_key("openrouter")

if retrieved_key:
    print(f"✅ ConfigManager.get_api_key('openrouter') works!")
    print(f"   Retrieved key length: {len(retrieved_key)} chars")
    print(f"   Starts with: {retrieved_key[:15]}...")

    # Verify it's the same key
    if retrieved_key == api_key:
        print("✅ Keys match!")
    else:
        print("⚠️ Keys don't match (unexpected)")
else:
    print("❌ ConfigManager.get_api_key('openrouter') returned None")
    exit(1)

# Test LLMClient initialization
print("\n[5] Testing LLMClient...")
from shared.llm_client import LLMClient

client = LLMClient()

if client.client is not None:
    print(f"✅ LLMClient initialized successfully!")
    print(f"   Provider: {client.provider}")
else:
    print("❌ LLMClient.client is None")
    print("   Check log file for details")
    exit(1)

print("\n" + "=" * 70)
print("✅ ALL TESTS PASSED!")
print("=" * 70)
print("\nAPI key is loading correctly. LLM should work now.")
print("Restart Streamlit and try classification.")
