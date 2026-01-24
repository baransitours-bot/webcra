---
inclusion: always
---

# Project Structure & Organization

## Root Directory Layout

```
immigration-crawler-demo/
├── app.py                    # 🚀 MAIN APP - Streamlit entry point
├── main.py                   # 🔧 CLI interface (legacy)
├── requirements.txt          # 📦 Python dependencies
├── config.yaml              # ⚙️ Global configuration
├── .env.example             # 🔑 Environment template
├── README.md                # 📖 Quick start guide
└── CLAUDE.md                # 🤖 Developer guidance
```

## Core Directories

### `services/` - Service Architecture
```
services/
├── crawler/          # 🕷️ Web scraping system
├── classifier/       # 🧠 AI data extraction  
├── matcher/          # 🎯 Eligibility checking
├── assistant/        # 💬 Q&A chatbot
└── shared/           # 🔗 Common utilities
```

**Engine/Fuel Pattern** - Each service follows:
```
services/<service>/
├── repository.py     # Data access (FUEL TRANSPORT)
├── engine.py         # Business logic (ENGINE)  
├── interface.py      # API/UI interface (CONTROLS)
├── config.yaml       # Service configuration
└── __init__.py       # Service exports
```

### `pages/` - Streamlit UI Pages
```
pages/
├── 1_🕷️_Crawler.py      # Data collection interface
├── 2_📊_Classifier.py    # Data processing interface
├── 3_🔍_Matcher.py       # Eligibility checking interface
├── 4_💬_Assistant.py     # Q&A interface (MAIN PRODUCT)
├── 5_⚙️_Settings.py      # Configuration management
├── 6_💾_Database.py      # Data viewing interface
└── 7_🌐_Global_Config.py # System configuration
```

### `shared/` - Common Components
```
shared/
├── config_manager.py        # Centralized configuration
├── database.py             # Database connection & models
├── database_migrations.py  # Schema updates
├── extraction_schema.py    # AI extraction schemas
├── logger.py               # Logging utilities
├── models.py               # Data models
├── service_config.py       # Service configuration loader
└── components/             # Reusable UI components
    ├── log_viewer.py
    ├── progress_display.py
    └── __init__.py
```

### `data/` - Data Storage
```
data/
├── immigration.db           # 🗄️ Main SQLite database
├── crawled_pages.json      # 📄 Raw scraped data
├── example_output.json     # 📋 Sample structured data
├── immigration.sql         # 📊 Database schema
├── processed/              # 📊 Structured data files
│   ├── visas.json
│   └── .gitkeep
├── raw/                    # 📄 Raw crawled data by country
│   ├── Canada/
│   ├── TestCountry/
│   └── United Arab Emirates/
└── database/               # 🗄️ Database backups
    └── .gitkeep
```

### `docs/` - Documentation
```
docs/
├── PROJECT_MASTER_PLAN.md           # 📋 Complete project overview
├── CRAWLER_SERVICE.md               # 🕷️ API documentation
├── CRAWLER_FINAL_STATE_REPORT.md    # 📊 Current status
├── QUICK_REFERENCE.md               # 🚀 Quick commands
├── claude-references/               # 🤖 AI assistant references
└── archive/                         # 📚 Historical documentation
```

### `tests/` - Test Suite
```
tests/
├── test_assistant.py               # Assistant service tests
├── test_classifier.py              # Classifier service tests
├── test_crawler.py                 # Crawler service tests
├── test_matcher.py                 # Matcher service tests
├── test_integration.py             # End-to-end tests
├── test_*_properties.py            # Property-based tests
└── validate_architecture.py        # Architecture validation
```

### `scripts/` - Utility Scripts
```
scripts/
├── add_settings_table.py          # Database setup
├── check_database.py              # Database inspection
├── index_embeddings.py            # Semantic search setup
├── migrate_database.py            # Schema migrations
├── query_database.py              # Database queries
├── search_semantic.py             # Semantic search testing
└── test_system.py                 # System validation
```

### `legacy/` - Legacy Code
```
legacy/
├── assistant/main.py               # Old assistant implementation
├── classifier/main.py              # Old classifier implementation
├── crawler/main.py                 # Old crawler implementation
├── matcher/main.py                 # Old matcher implementation
└── README.md                       # Legacy documentation
```

## File Naming Conventions

### Python Files
- **Services**: `engine.py`, `repository.py`, `interface.py`
- **Pages**: `N_🔥_Name.py` (numbered with emoji)
- **Tests**: `test_<component>.py`, `test_<component>_properties.py`
- **Scripts**: `<action>_<target>.py` (e.g., `check_database.py`)

### Configuration Files
- **Global**: `config.yaml` (root level)
- **Service**: `config.yaml` (in service directory)
- **Environment**: `.env` (root level, gitignored)

### Data Files
- **Database**: `immigration.db` (SQLite)
- **JSON**: `<type>.json` (e.g., `visas.json`, `crawled_pages.json`)
- **Logs**: `<service>.log` (in `logs/` directory)

## Import Patterns

### Service Imports
```python
# Import service engines
from services.crawler.engine import CrawlerEngine
from services.classifier.engine import ClassifierEngine
from services.matcher.engine import MatcherEngine
from services.assistant.engine import AssistantEngine

# Import shared utilities
from shared.config_manager import ConfigManager
from shared.database import Database
from shared.logger import get_logger
```

### Configuration Access
```python
# Get service configuration
from shared.service_config import get_service_config
config_loader = get_service_config()
crawler_config = config_loader.get_crawler_config()
```

### Database Access
```python
# Database operations
from shared.database import Database
db = Database()
stats = db.get_stats()
```

## Directory Creation Rules

### Auto-created Directories
- `data/processed/` - Created by classifier
- `data/raw/<country>/` - Created by crawler
- `logs/` - Created by logger
- `data/database/` - Created by database

### Manual Directories
- `.kiro/steering/` - Steering documents
- `.kiro/specs/` - Development specifications
- `venv/` - Python virtual environment

## Configuration Hierarchy

### Priority Order (highest to lowest)
1. **Runtime parameters** - Direct function arguments
2. **Database settings** - Stored in `immigration.db`
3. **YAML defaults** - Service `config.yaml` files
4. **Environment variables** - `.env` file
5. **Hardcoded defaults** - In source code

### Configuration Flow
```
.env → config.yaml → Database → ConfigManager → ServiceConfig → Engine
```

## Data Flow Architecture

### Collection Pipeline
```
Government Websites → Crawler → Raw JSON → Database (pages table)
```

### Processing Pipeline
```
Raw Pages → Classifier → Structured Data → Database (visas/general_content tables)
```

### Query Pipeline
```
User Question → Assistant → Database Query → LLM Processing → Response
```

## Development Workflow

### Adding New Services
1. Create `services/<service>/` directory
2. Implement Engine/Fuel pattern files
3. Add configuration in `config.yaml`
4. Create UI page in `pages/`
5. Add tests in `tests/`

### Adding New Features
1. Update service `engine.py` (business logic)
2. Update `repository.py` (data access)
3. Update `interface.py` (API/UI)
4. Add tests and documentation

### Database Changes
1. Update models in `shared/models.py`
2. Create migration in `shared/database_migrations.py`
3. Update repository methods
4. Test with sample data