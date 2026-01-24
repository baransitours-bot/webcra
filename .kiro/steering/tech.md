---
inclusion: always
---

# Technology Stack & Build System

## Core Technologies

### Backend
- **Python 3.8+** - Main programming language
- **FastAPI** - REST API framework for crawler service
- **SQLite** - Database storage (`data/immigration.db`)
- **SQLAlchemy** - Database ORM
- **Playwright** - Browser automation for web scraping

### Frontend
- **Streamlit** - Current web UI framework
- **FilamentPHP** - Planned for Phase 2 case management

### AI/ML
- **OpenRouter/OpenAI APIs** - LLM integration
- **sentence-transformers** - Local semantic search (no API costs)
- **LangChain** - AI workflow orchestration

### Web Scraping
- **Scrapy** - HTTP-based crawling
- **BeautifulSoup4** - HTML parsing
- **Requests** - HTTP client

## Key Dependencies

```python
# Core web scraping
scrapy>=2.11.0
beautifulsoup4>=4.12.0
playwright>=1.40.0

# Data processing
pandas>=2.0.0
pyyaml>=6.0

# Database
sqlalchemy>=2.0.0

# AI/LLM
openai>=1.0.0
langchain>=0.1.0
sentence-transformers>=2.2.0

# Web UI
streamlit>=1.28.0
fastapi>=0.104.0

# Testing
pytest>=7.4.0
hypothesis>=6.92.0
```

## Common Commands

### Setup & Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Install browser for web scraping
playwright install chromium

# Copy environment template
cp .env.example .env
# Edit .env to add API keys
```

### Running the System
```bash
# Start crawler service (required for browser crawling)
# Windows:
start-crawler-service.bat
# Linux/Mac:
./start-crawler-service.sh

# Start main UI
streamlit run app.py

# CLI interface (legacy)
python main.py crawl --countries australia --max-pages 10
python main.py classify --all
python main.py assist --query "What work visas are available?"
```

### Development
```bash
# Run tests
python -m pytest tests/

# Run specific test file
python -m pytest tests/test_crawler.py

# Run with coverage
python -m pytest --cov=services tests/

# Property-based testing
python -m pytest tests/test_*_properties.py
```

### Database Management
```bash
# Check database stats
python check_db_stats.py

# Add sample data
python add_sample_data.py

# Query database directly
python scripts/query_database.py
```

### Service Management
```bash
# Start crawler service manually
python -m services.crawler.run_service --host 127.0.0.1 --port 8001

# Check service health
curl http://localhost:8001/health

# View logs
tail -f logs/crawler.log
```

## Build Patterns

### Engine/Fuel Architecture
Every service follows this pattern:
```
services/<service>/
├── repository.py    # Data access (FUEL TRANSPORT)
├── engine.py        # Business logic (ENGINE)  
├── interface.py     # API/UI interface (CONTROLS)
└── config.yaml      # Configuration
```

### Configuration System
- **Priority**: Runtime > Database > YAML defaults
- **Centralized**: All config via `shared/config_manager.py`
- **YAML files**: Only used as defaults on first run

### Testing Strategy
- **Unit tests**: `pytest` for individual components
- **Property-based**: `hypothesis` for edge cases
- **Integration**: End-to-end workflow testing
- **Coverage**: Aim for >80% test coverage

## Environment Setup

### Required Environment Variables
```bash
# API Keys (choose one)
OPENROUTER_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here

# Optional
DATABASE_URL=sqlite:///data/immigration.db
LOG_LEVEL=INFO
```

### Python Version Compatibility
- **Minimum**: Python 3.8
- **Recommended**: Python 3.11+
- **Windows 3.13**: Requires `asyncio.WindowsSelectorEventLoopPolicy()` for Playwright

## Performance Considerations

### Crawler Service
- **Single-threaded**: Browser automation doesn't support parallel processing
- **Memory usage**: ~200MB per browser instance
- **Timeout settings**: 20s page load, 30s browser launch

### Database
- **SQLite**: Suitable for <10GB data, single-writer scenarios
- **Indexes**: Optimized for text search and country filtering
- **Backup**: Regular exports to JSON recommended

### AI/LLM
- **Rate limits**: Respect OpenRouter/OpenAI limits
- **Local embeddings**: sentence-transformers runs offline
- **Caching**: Responses cached in database to reduce API calls