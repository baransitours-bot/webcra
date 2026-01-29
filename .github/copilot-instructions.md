# CLAUDE.md

Instructions for Claude Code when working on this codebase.

## What This System Is

**Immigration Data Pool** - A data collection and exposure service.

```
COLLECT → STRUCTURE → EXPOSE
```

| Role | Description |
|------|-------------|
| **Collects** | Crawls government immigration websites, accepts document uploads, OCR |
| **Structures** | Uses AI to extract visa requirements, categories, documents needed |
| **Exposes** | Provides data via REST API for external systems to consume |

**This is NOT an application.** It's a **data provider** for other systems.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    IMMIGRATION DATA POOL                        │
│                                                                 │
│  INTERNAL SERVICES:           DATA API (external):              │
│  ──────────────────           ────────────────────              │
│  • Crawler                    GET  /data/visas                  │
│  • Classifier                 GET  /data/countries              │
│  • Storage                    GET  /data/requirements           │
│                               GET  /data/changes                │
│  ADMIN UI:                    POST /data/search                 │
│  ─────────                    GET  /data/export                 │
│  • Manage crawl jobs                                            │
│  • View/edit data                                               │
│  • Configure services                                           │
│                                                                 │
│  NO BUSINESS LOGIC - Pure data collection and exposure          │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
                                 │
                                 │ REST API (authenticated)
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                   EXTERNAL SYSTEMS (consumers)                  │
│                                                                 │
│  • Client Management System (cases, clients, eligibility)       │
│  • Other applications that need immigration data                │
│                                                                 │
│  These systems:                                                 │
│  • Pull data from Data Pool                                     │
│  • Store locally in their own schema                            │
│  • Do their own business logic (eligibility, roadmap, etc.)     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## What Data Pool Does vs Doesn't Do

| Data Pool DOES | Data Pool DOES NOT |
|----------------|-------------------|
| Crawl websites | Manage clients |
| Process uploaded documents | Handle cases |
| OCR from PDFs/images | Eligibility checking |
| Extract/structure visa data | Roadmap generation |
| Store visas, requirements | Business logic |
| Expose data via API | User authentication* |
| Provide search/query | Payment processing |

*Data Pool has API key auth for system-to-system communication, not user login.

---

## Project Structure

```
immigration-data-pool/
├── app.py                    # Admin UI (Streamlit)
├── requirements.txt          # Python dependencies
├── .env                      # API keys
│
├── services/                 # Internal services
│   ├── crawler/             # Web scraping
│   │   ├── repository.py    # Database access
│   │   ├── engine.py        # HTTP crawler
│   │   ├── browser/         # Playwright automation
│   │   ├── api.py           # Crawler REST endpoints
│   │   └── run_service.py   # Standalone runner
│   │
│   ├── document_processor/  # Document upload & OCR
│   │   ├── engine.py        # File processing
│   │   ├── extractors.py    # Format handlers (PDF, Word, Excel, etc.)
│   │   └── interface.py     # Service API
│   │
│   ├── classifier/          # AI data extraction
│   │   ├── repository.py
│   │   ├── engine.py
│   │   └── interface.py
│   │
│   └── data_api/            # External data API
│       ├── main.py          # FastAPI app
│       ├── auth.py          # API key authentication
│       └── endpoints/
│           ├── visas.py     # Visa data endpoints
│           ├── reference.py # Reference data endpoints
│           └── sync.py      # Sync/export endpoints
│
├── shared/                   # Common utilities
│   ├── database.py          # SQLite operations
│   ├── models.py            # Data models
│   └── config_manager.py    # Configuration
│
├── pages/                    # Admin UI pages
│   ├── 1_Crawler.py         # Manage crawl jobs
│   ├── 2_Classifier.py      # Run classification
│   ├── 3_Database.py        # View/search data
│   ├── 4_Embeddings.py      # Semantic embeddings
│   ├── 5_Settings.py        # System settings
│   └── 6_Config.py          # Global configuration
│
└── data/
    └── (MySQL database: immigration_data_pool)
```

---

## Essential Commands

```bash
# Install dependencies
pip install -r requirements.txt
playwright install chromium

# Configure
cp .env.example .env
# Edit .env with:
#   - DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD (MySQL)
#   - OPENROUTER_API_KEY or OPENAI_API_KEY

# Create MySQL database
mysql -u root -p -e "CREATE DATABASE immigration_data_pool CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# Start crawler service (for browser-based crawling)
start-crawler-service.bat    # Windows
./start-crawler-service.sh   # Linux/Mac

# Start admin UI
streamlit run app.py

# Start Data API
start-data-api.bat           # Windows
./start-data-api.sh          # Linux/Mac
# Or: uvicorn services.data_api.main:app --host 0.0.0.0 --port 8001
```

---

## Data API Endpoints

```python
# QUERY DATA
GET  /data/visas                      # All visas
GET  /data/visas?country=AU           # Filter by country
GET  /data/visas?category=work        # Filter by category
GET  /data/visas?fields=id,name,fees  # Select fields
GET  /data/visa/{id}                  # Single visa details
GET  /data/visa/{id}/requirements     # Visa requirements

# REFERENCE DATA
GET  /data/countries                  # Available countries
GET  /data/categories                 # Visa categories
GET  /data/document-types             # Document types

# SYNC
GET  /data/changes?since=2024-01-01   # Delta sync (changes only)
GET  /data/export                     # Full export (JSON)
GET  /data/schema/{table}             # Table schema info

# SEARCH
POST /data/search
{
  "query": "skilled worker",
  "filters": {"country": "AU"},
  "fields": ["id", "name", "requirements"],
  "limit": 20
}

# HEALTH
GET  /health                          # Service status
GET  /stats                           # Data counts

# All endpoints require:
Header: X-API-Key: your-api-key
```

---

## Database (MySQL)

### Configuration
```bash
# .env file
DB_HOST=localhost
DB_PORT=3306
DB_NAME=immigration_data_pool
DB_USER=root
DB_PASSWORD=your_password
```

### Schema

```sql
-- Core data tables (with versioning)
visas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    visa_type, country, category,
    requirements JSON, fees JSON, processing_time,
    documents_required JSON, source_urls JSON,
    version, is_latest, created_at, updated_at
)

general_content (
    id INT AUTO_INCREMENT PRIMARY KEY,
    country, title, content_type,
    summary, key_points JSON, content LONGTEXT,
    source_url, version, is_latest
)

crawled_pages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    url, country, title, content LONGTEXT,
    metadata JSON, crawled_at, version, is_latest
)

-- Reference tables
countries (code PRIMARY KEY, name, active)
categories (code PRIMARY KEY, name, description)
document_types (code PRIMARY KEY, name, description)

-- API management
api_keys (
    id INT AUTO_INCREMENT PRIMARY KEY,
    key_hash UNIQUE, name,
    permissions JSON, rate_limit,
    is_active, created_at, last_used
)

-- System
settings (key PRIMARY KEY, value, type, category)

-- Embeddings
embeddings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    visa_id FK, embedding LONGBLOB, model_name
)
```

---

## Service Architecture (Engine/Fuel Pattern)

```
┌─────────────────────────────────────────────┐
│  CONTROLLER (interface.py)                  │  ← Admin UI facing
├─────────────────────────────────────────────┤
│  SERVICE (interface.py)                     │  ← Clean Python API
├─────────────────────────────────────────────┤
│  ENGINE (engine.py)                         │  ← Processing logic
├─────────────────────────────────────────────┤
│  REPOSITORY (repository.py)                 │  ← Database access
├─────────────────────────────────────────────┤
│  DATABASE (shared/database.py)              │  ← SQLite operations
└─────────────────────────────────────────────┘
```

### Layer Rules

| Layer | Does | Does NOT |
|-------|------|----------|
| Repository | CRUD, return Models | Business logic |
| Engine | Processing logic | Import Database directly |
| Service | Clean API | UI concerns |
| Controller | Callbacks, progress | Direct DB access |

---

## Configuration

**Priority (highest to lowest):**
1. Runtime parameters
2. Database settings (`settings` table)
3. Environment variables (`.env`)

```bash
# Required in .env
OPENROUTER_API_KEY=your_key_here
# or
OPENAI_API_KEY=your_key_here
```

---

## Internal Services

### Crawler Service
- **Purpose**: Collect raw HTML from immigration websites
- **Modes**: Simple HTTP (fast) or Browser/Playwright (bypasses blocks)
- **Output**: Raw content → `crawled_pages` table

### Classifier Service
- **Purpose**: Extract structured data from raw content
- **Uses**: LLM to identify visa types, requirements, fees
- **Output**: Structured data → `visas` and `general_content` tables

### Data API Service (To Build)
- **Purpose**: Expose data to external systems
- **Auth**: API key based
- **Features**: Query, filter, search, export, delta sync

---

## What External Systems Do

The Client System (or any consumer) is responsible for:

```
1. PULL DATA
   Client calls: GET /data/visas
   Stores in OWN database (own schema)

2. PROCESS LOCALLY
   • Eligibility checking (using local visa data)
   • Roadmap generation
   • Case validation
   • Recommendations

3. PERIODIC SYNC
   Client calls: GET /data/changes?since=last_sync
   Updates local copy

Data Pool doesn't know or care what consumers do with the data.
```

---

## Building the Data API

### Phase 1: Core Endpoints
```
services/data_api/
├── __init__.py
├── main.py           # FastAPI app
├── auth.py           # API key middleware
├── endpoints/
│   ├── visas.py      # /data/visas endpoints
│   ├── reference.py  # /data/countries, categories
│   └── sync.py       # /data/changes, export
└── queries.py        # Query builders
```

### Phase 2: Advanced Features
- Field selection (`?fields=id,name,fees`)
- Full-text search
- Webhooks for push updates
- Rate limiting

---

## Admin UI Purpose

The Streamlit UI is for **administrators** to:

- Trigger and monitor crawl jobs
- Run classification
- Browse and verify data quality
- Manage API keys
- View system stats

**Not for end users.** End users interact with the Client System.

---

## Testing

```bash
# Run all tests
python -m pytest tests/

# Test specific service
python -m pytest tests/test_crawler.py
```

---

## Key Files

| File | Purpose |
|------|---------|
| `services/crawler/api.py` | Crawler REST API (reference for Data API) |
| `shared/database.py` | All database operations |
| `shared/models.py` | Data models (Visa, CrawledPage, etc.) |
| `docs/CRAWLER_SERVICE.md` | Crawler API documentation |

---

## What's NOT in This System

- Client/user management (→ Client System)
- Case management (→ Client System)
- Eligibility logic (→ Client System)
- Roadmap/checklist generation (→ Client System)
- End-user authentication (→ Client System)
- Business rules (→ Client System)

---

## Summary

**Immigration Data Pool = COLLECT + STRUCTURE + EXPOSE**

```
Government Sites  ──→  Crawler  ──→  Raw Data
                                        │
                                        ▼
                                   Classifier  ──→  Structured Data
                                                          │
                                                          ▼
                                                     Data API  ──→  External Systems
```

This system is a **data provider**. It has no opinions about how the data is used. It just makes immigration data available, structured, and queryable.
