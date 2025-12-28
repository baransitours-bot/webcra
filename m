{
  "LOG": true,
  "API_TIMEOUT_MS": 600000,
  "NON_INTERACTIVE_MODE": true,
  "Providers": [
    {
      "name": "openrouter",
      "api_base_url": "https://openrouter.ai/api/v1/chat/completions",
      "api_key": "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",
       "model":"x-ai/grok-4.1-fast:free",
      "models": [
        "x-ai/grok-4.1-fast:free",
        "kwaipilot/kat-coder-pro:free",
        "qwen/qwen3-coder:free"
      ],
      "transformer": {
        "use": ["openrouter"]
      }
    }
    
  
]
,
"Router":"openrouter"
}
