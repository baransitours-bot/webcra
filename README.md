# Immigration Platform

Multi-source visa data collection, classification, and query system.

## Quick Start

**Read this first:** [`SYSTEM.md`](SYSTEM.md) - Complete system overview in one page

## What It Does

1. **Collects** visa data (web crawler + manual entry)
2. **Classifies** data (extracts structured requirements)
3. **Queries** data (chat interface + profile matching)

## Run It

```bash
# Install
pip install -r requirements.txt

# Install Playwright browsers (for web crawling)
playwright install chromium

# Start the crawler service (required for web crawling)
# Windows:
start-crawler-service.bat
# Linux/Mac:
./start-crawler-service.sh

# Collect data
python main.py crawl --countries australia --max-pages 10

# Extract structured data
python main.py classify --all

# Ask questions (set API key first)
python main.py assist --query "What work visas are available?"

# Or use Web UI
streamlit run app.py
```

## Current Data

- **Countries**: USA, TestCountry
- **Visas**: 13 visa types
- **File**: `data/processed/visas.json`

## Documentation

- **Main doc**: [SYSTEM.md](SYSTEM.md) ← Start here
- **Crawler Service**: [docs/CRAWLER_SERVICE.md](docs/CRAWLER_SERVICE.md) - API documentation
- **Old docs**: `docs/archive/` (detailed reference)

## Requirements

- Python 3.8+
- Playwright (for web crawling): `playwright install chromium`
- LLM API key (OpenRouter FREE or OpenAI)
- Set in: `services/*/config.yaml`

---

**Everything you need is in [SYSTEM.md](SYSTEM.md)**
