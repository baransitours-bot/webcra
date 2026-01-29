# File Organization Guide

**Purpose:** Understand what every file and folder does in this project

---

## 📁 Root Directory Structure

```
immigration-crawler-demo/
├── 🚀 MAIN FILES
├── 📁 CORE DIRECTORIES  
├── 📁 DATA & CONFIG
├── 📁 DEVELOPMENT
└── 📁 LEGACY/UNUSED
```

---

## 🚀 Main Files (Start Here)

| File | Purpose | When to Use |
|------|---------|-------------|
| `app.py` | **Main application** - Streamlit UI | Run this to start the system |
| `main.py` | CLI interface (legacy) | Command-line usage (optional) |
| `requirements.txt` | Python dependencies | `pip install -r requirements.txt` |
| `.env.example` | API key template | Copy to `.env` and add your keys |
| `README.md` | Quick start guide | First-time setup instructions |

### Commands for Main Files
```bash
streamlit run app.py          # Start the UI (main way to use)
python main.py --help         # CLI help (alternative)
pip install -r requirements.txt  # Install dependencies
cp .env.example .env          # Set up API keys
```

---

## 📁 Core Directories

### `services/` - The Brain of the System
**Purpose:** All business logic and AI processing

```
services/
├── crawler/          # 🕷️ Web scraping system
│   ├── repository.py     # Database access
│   ├── engine.py         # Simple HTTP crawler
│   ├── browser_engine.py # Browser automation crawler
│   ├── interface.py      # Service API
│   ├── api.py           # REST API endpoints
│   ├── job_manager.py   # Background job processing
│   ├── client.py        # Python client library
│   └── run_service.py   # Standalone service runner
│
├── classifier/       # 🧠 AI data extraction
│   ├── repository.py     # Database access
│   ├── engine.py         # AI extraction logic
│   └── interface.py      # Service API
│
├── matcher/          # 🎯 Eligibility checking
│   ├── repository.py     # Database access
│   ├── engine.py         # Matching algorithms
│   └── interface.py      # Service API
│
├── assistant/        # 💬 Q&A chatbot (MAIN PRODUCT)
│   ├── repository.py     # Database access
│   ├── engine.py         # Question answering logic
│   ├── retriever.py      # Context retrieval
│   ├── llm_client.py     # AI API client
│   └── interface.py      # Service API
│
└── shared/           # 🔗 Common utilities
    ├── models.py         # Data structures
    ├── database.py       # Database operations
    ├── config_manager.py # Configuration handling
    └── logger.py         # Logging utilities
```

### `pages/` - User Interface
**Purpose:** Streamlit pages that users interact with

```
pages/
├── 1_🕷️_Crawler.py      # Data collection interface
├── 2_🧠_Classifier.py    # Data processing interface
├── 3_🔍_Matcher.py       # Eligibility checking interface
├── 4_💬_Assistant.py     # Q&A interface (MAIN PAGE)
├── 5_⚙️_Settings.py      # Configuration interface
└── 6_🗄️_Database.py      # Data viewing interface
```

**Navigation:** Each page appears as a tab in the Streamlit sidebar

---

## 📁 Data & Configuration

### `data/` - All Data Storage
```
data/
├── immigration.db        # 🗄️ Main database (SQLite)
├── crawled_pages.json   # 📄 Raw scraped data (legacy)
├── processed/           # 📊 Structured data files
│   └── visas.json          # Processed visa data
├── cases/              # 📁 Future: Client case files
└── database/           # 📁 Database backups
```

### Configuration Files
```
├── config.yaml          # ⚙️ Global configuration
├── .env                 # 🔑 API keys (create from .env.example)
├── .env.example         # 🔑 API key template
└── services/*/config.yaml  # Service-specific configs
```

---

## 📁 Development Files

### `tests/` - Automated Testing
```
tests/
├── test_crawler.py              # Crawler tests
├── test_classifier.py           # Classifier tests
├── test_browser_crawler_properties.py  # Property-based tests
└── ...                         # Other test files
```

### `.kiro/` - Development Specifications
```
.kiro/
└── specs/
    ├── browser-crawler-fix/      # ✅ Completed: Fixed threading issues
    ├── crawler-service-separation/ # ✅ Completed: Standalone service
    └── crawler-ui-integration/   # ✅ Completed: UI integration
```

### Development Scripts
```
├── start-crawler-service.bat    # 🪟 Windows: Start crawler service
├── start-crawler-service.sh     # 🐧 Linux/Mac: Start crawler service
├── start-ui.bat                # 🪟 Windows: Start UI
├── start-ui.sh                 # 🐧 Linux/Mac: Start UI
├── run_tests.py                # 🧪 Test runner
└── add_sample_data.py          # 📊 Add test data
```

---

## 📁 Documentation

### `docs/` - All Documentation
```
docs/
├── PROJECT_MASTER_PLAN.md       # 📋 Complete project overview (START HERE)
├── QUICK_REFERENCE.md           # 🔍 Fast answers to common questions
├── FILE_ORGANIZATION.md         # 📁 This file
├── CRAWLER_SERVICE.md           # 🕷️ Crawler API documentation
├── CRAWLER_FINAL_STATE_REPORT.md # 📊 Current implementation status
├── BUILD_PROGRESS.md            # 📈 Development progress tracker
├── COMPONENT_DIAGRAM.md         # 🏗️ System architecture diagrams
└── archive/                     # 📚 Detailed technical documentation
```

### `final-plan/` - Project Planning
```
final-plan/
└── 01_EXECUTIVE_SUMMARY.md      # 🎯 High-level project vision
```

---

## 📁 Legacy/Unused Files

### Files You Can Ignore
```
├── legacy/              # 📦 Old code (reference only)
├── venv/               # 🐍 Python virtual environment
├── venv_linux/         # 🐧 Linux Python environment  
├── .pytest_cache/      # 🧪 Test cache
├── .hypothesis/        # 🧪 Property test cache
├── logs/               # 📝 System logs
├── .git/               # 📚 Git version control
├── .vscode/            # 💻 VS Code settings
└── .claude/            # 🤖 Claude AI settings
```

### Temporary/Generated Files
```
├── crawled_pages.csv    # 📊 Export file (generated)
├── general_content.csv  # 📊 Export file (generated)
├── m                   # 🗑️ Temporary file
├── *.log               # 📝 Log files
└── __pycache__/        # 🐍 Python cache
```

---

## 🎯 File Priority Guide

### **Priority 1: Must Know**
- `app.py` - Start the system
- `.env` - Configure API keys
- `pages/4_💬_Assistant.py` - Main product
- `docs/PROJECT_MASTER_PLAN.md` - Understand everything

### **Priority 2: Should Know**
- `services/` - Core system logic
- `data/immigration.db` - Your data
- `docs/QUICK_REFERENCE.md` - Common tasks
- `start-crawler-service.*` - Production setup

### **Priority 3: Nice to Know**
- `tests/` - Quality assurance
- `docs/CRAWLER_SERVICE.md` - Technical details
- `.kiro/specs/` - Development history

### **Priority 4: Ignore Unless Developer**
- `legacy/` - Old code
- `venv/` - Python environment
- `.git/` - Version control
- Cache directories

---

## 🔍 Finding Specific Things

### "I want to..."

**Start using the system**
→ `app.py`

**Configure API keys**
→ `.env` (copy from `.env.example`)

**Understand what this project does**
→ `docs/PROJECT_MASTER_PLAN.md`

**See what data I have**
→ `data/immigration.db` or Database page in UI

**Fix a bug in the crawler**
→ `services/crawler/`

**Add a new page to the UI**
→ `pages/` (follow existing patterns)

**Run tests**
→ `tests/` and `run_tests.py`

**Deploy to production**
→ `start-crawler-service.*` and `docs/CRAWLER_SERVICE.md`

**Understand the architecture**
→ `docs/COMPONENT_DIAGRAM.md` and `CLAUDE.md`

---

## 📊 File Size Guide

### Large Files (>1MB)
- `data/immigration.db` - Main database
- `venv/` - Python environment
- `.git/` - Version history

### Medium Files (100KB-1MB)
- Documentation files in `docs/`
- Service implementation files
- Test files

### Small Files (<100KB)
- Configuration files
- UI pages
- Utility scripts

---

## 🧹 Cleanup Recommendations

### Safe to Delete
```
├── logs/*.log          # Old log files
├── .pytest_cache/      # Test cache
├── .hypothesis/        # Property test cache
├── __pycache__/        # Python cache
└── *.pyc              # Compiled Python files
```

### Never Delete
```
├── services/           # Core system
├── pages/             # User interface
├── data/immigration.db # Your data!
├── .env               # Your API keys
└── requirements.txt   # Dependencies
```

### Archive (Move to backup)
```
├── legacy/            # Old code
├── .kiro/specs/       # Development specs
└── docs/archive/      # Old documentation
```

---

**Summary:** Focus on `app.py`, `services/`, `pages/`, and `docs/PROJECT_MASTER_PLAN.md`. Everything else is either supporting infrastructure or can be ignored for normal usage.