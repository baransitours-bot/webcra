# Immigration Data Pool

**A data collection and exposure service for immigration visa information.**

```
COLLECT → STRUCTURE → EXPOSE
```

---

## 🚀 New Here? Start Here!

**You're lost?** → Read [`QUICKSTART.md`](QUICKSTART.md) (5 minutes to get running)

**Want to understand the system?** → Read [`START_HERE.md`](START_HERE.md) (full recovery guide)

**Want complete documentation?** → Read [`baseline-docs/`](baseline-docs/) (for humans and agents)

---

## What This System Is

**Immigration Data Pool** = Data provider for immigration visa information

### What it does:
- ✅ **Collects** data from government websites (automated crawler)
- ✅ **Processes** manual uploads (PDF/Word/Excel with OCR)
- ✅ **Structures** data using AI (extract requirements, fees, documents)
- ✅ **Stores** in MySQL database (with versioning)
- ✅ **Exposes** via REST API (planned)

### What it is NOT:
- ❌ Client management system
- ❌ Case tracking application
- ❌ End-user visa application tool
- ❌ Business logic processor

> **Key concept**: This is a **data provider**. Other systems consume the data via API.

---

## ⚡ Quick Start

### 1. Run Setup (One Time)

**Windows**:
```cmd
SETUP.bat
```

**Linux/Mac/WSL**:
```bash
./SETUP.sh
```

This installs everything and creates the database.

### 2. Configure API Key

Edit `.env` file and add your LLM API key:
```bash
OPENROUTER_API_KEY=sk-or-v1-your-key-here
# OR
OPENAI_API_KEY=sk-your-key-here
```

Get free key at: https://openrouter.ai

### 3. Start Services

**Terminal 1** - Crawler Service:
```bash
./start-crawler-service.sh  # Linux/Mac/WSL
start-crawler-service.bat   # Windows
```

**Terminal 2** - Main App:
```bash
streamlit run app.py
```

### 4. Open Browser

Go to: http://localhost:8501

You're ready to go! 🎉

---

## 📖 Documentation

### For Humans

1. **Quick Start**: [`QUICKSTART.md`](QUICKSTART.md) - Get running in 5 minutes
2. **Recovery Guide**: [`START_HERE.md`](START_HERE.md) - Full setup walkthrough
3. **Complete Docs**: [`baseline-docs/for-humans/`](baseline-docs/for-humans/)
   - What is this system?
   - Architecture guide
   - Services usage guide

### For AI Agents

- **Baseline Docs**: [`baseline-docs/for-agents/`](baseline-docs/for-agents/)
  - Concise technical reference
  - ~20k tokens total
  - Optimized for AI context

### For Developers

- **Developer Guide**: [`CLAUDE.md`](CLAUDE.md) - Coding patterns and conventions
- **Old Docs**: [`docs/`](docs/) - Historical reference (verbose, may be outdated)

---

## 🏗️ System Architecture

```
┌────────────────────────────────────────┐
│   IMMIGRATION DATA POOL (This System)  │
│                                        │
│  INPUT:                                │
│  • Crawler Service → Web scraping      │
│  • Document Processor → Manual uploads │
│                                        │
│  PROCESSING:                           │
│  • Classifier Service → AI extraction  │
│                                        │
│  STORAGE:                              │
│  • MySQL Database → Structured data    │
│                                        │
│  ACCESS:                               │
│  • Streamlit UI → Admin interface      │
│  • REST API (planned) → External apps  │
│                                        │
└────────────────────────────────────────┘
```

**Ports**:
- 8501: Streamlit Admin UI
- 8002: Crawler Service
- 8001: Data API (planned)
- 3306: MySQL Database

---

## 🔧 Technology Stack

- **Language**: Python 3.8+
- **Database**: MySQL 8.0+
- **Web Scraping**: Playwright (browser automation)
- **OCR**: Tesseract + pytesseract
- **Document Processing**: pdfplumber, python-docx, openpyxl
- **Admin UI**: Streamlit
- **API** (planned): FastAPI
- **AI**: OpenRouter or OpenAI APIs

---

## 📊 What You Can Do

### Collect Data from Websites

1. Go to "🕷️ Crawler" page
2. Select country (e.g., Australia)
3. Enter starting URL
4. Click "Start Crawl"
5. System collects 20-100 pages automatically

### Upload Documents Manually

1. Go to "📄 Manual Upload" page
2. Upload PDF, Word, Excel files
3. System extracts text (OCR for scanned docs)
4. Data ready for classification

### Extract Structured Visa Data

1. Go to "🧠 Classifier" page
2. Click "Classify All"
3. AI extracts:
   - Visa types
   - Requirements (age, education, experience)
   - Fees and costs
   - Processing times
   - Required documents

### View and Search Data

1. Go to "💾 Database" page
2. Browse:
   - Crawled Pages (raw data)
   - Visas (structured programs)
   - General Content (other info)
3. Search, filter, export

---

## 🎯 Common Use Cases

### Tourism Office

**Goal**: Help clients with visa applications

**How**:
1. Crawl visa data for countries you work with (Canada, Australia, UK, etc.)
2. Upload any PDF guides from government sources
3. Extract structured visa requirements
4. External system (Client Management) queries Data Pool API
5. Staff can instantly see visa options for each client

### Immigration Consultant

**Goal**: Stay updated on visa requirements

**How**:
1. Set up monthly automated crawls
2. System detects when requirements change
3. Review updated data in Database page
4. Use data in your case management workflow

### Research / Data Analysis

**Goal**: Analyze immigration policies across countries

**How**:
1. Collect data for 10-20 countries
2. Export via API (when available)
3. Analyze trends, compare requirements
4. Build reports and insights

---

## 🔄 Typical Workflow

```
1. COLLECT DATA
   ├─ Crawler → Government websites
   └─ Upload → PDF/Word/Excel files
          ↓
2. PROCESS DATA
   └─ Classifier → AI extracts structure
          ↓
3. STORE DATA
   └─ MySQL → Versioned, searchable
          ↓
4. ACCESS DATA
   ├─ Admin UI → View and manage
   └─ REST API (planned) → External systems
```

---

## 🆘 Troubleshooting

### Services won't start

```bash
# Kill processes
pkill -f streamlit
pkill -f uvicorn

# Restart
./start-crawler-service.sh
streamlit run app.py
```

### "API key not found" error

- Edit `.env` file
- Add real API key (not placeholder)
- Restart services

### "Database connection failed"

- Check MySQL is running
- Verify credentials in `.env`
- Re-run setup: `./SETUP.sh`

### OCR not working

- Install Tesseract: https://github.com/UB-Mannheim/tesseract/wiki
- Verify: `tesseract --version`

**More troubleshooting**: See [`baseline-docs/for-humans/03-SERVICES-GUIDE.md`](baseline-docs/for-humans/03-SERVICES-GUIDE.md)

---

## 🗂️ Project Structure

```
immigration-data-pool/
├── QUICKSTART.md           # 5-min quick start
├── START_HERE.md           # Full recovery guide
├── SETUP.sh / SETUP.bat    # Automated setup
├── baseline-docs/          # Complete documentation
│   ├── for-humans/         # Detailed guides
│   └── for-agents/         # AI-optimized reference
│
├── app.py                  # Streamlit Admin UI
├── requirements.txt        # Python dependencies
├── .env                    # Configuration (API keys)
│
├── services/               # Internal services
│   ├── crawler/            # Web scraping
│   ├── classifier/         # AI extraction
│   ├── document_processor/ # Manual uploads + OCR
│   └── data_api/           # REST API (planned)
│
├── pages/                  # Streamlit UI pages
│   ├── 1_Crawler.py
│   ├── 2_Classifier.py
│   ├── 3_Database.py
│   └── 8_Manual_Upload.py
│
├── shared/                 # Shared utilities
│   ├── database.py         # MySQL operations
│   ├── models.py           # Data models
│   └── llm_client.py       # AI API client
│
└── data/                   # Data storage
    └── uploads/            # Uploaded files
```

---

## 🎯 Requirements

### Prerequisites

- **Python**: 3.8 or higher
- **MySQL**: 8.0+ (Required - SQLite no longer supported)
- **Disk Space**: 1GB+ (for documents and database)
- **RAM**: 2GB+ recommended

### MySQL Database Setup

**Install MySQL 8.0+** if not already installed:
- Windows: Download from [MySQL Downloads](https://dev.mysql.com/downloads/mysql/)
- Linux: `sudo apt install mysql-server` (Ubuntu/Debian)
- Mac: `brew install mysql`

**Create database**:
```sql
CREATE DATABASE immigration_data_pool
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

**Configure .env**:
```env
DB_HOST=localhost
DB_PORT=3306
DB_NAME=immigration_data_pool
DB_USER=root
DB_PASSWORD=your_password_here
```

> **Note**: Schema auto-initializes on first run via `Database.init_database()`

### System Requirements

### Python Packages

Installed automatically by setup script:
- streamlit
- playwright
- pymysql (MySQL driver)
- sqlalchemy (Database ORM)
- pdfplumber
- python-docx
- openpyxl
- pytesseract
- ... (see requirements.txt)

### External Tools

- **Tesseract OCR**: For scanned document text extraction
- **Playwright Chromium**: For browser-based web scraping

---

## 🚧 Roadmap

### ✅ Current (v1.0 - Working)

- Web crawler (HTTP + Browser modes)
- Document processor (PDF/Word/Excel + OCR)
- AI classifier (extract visa requirements)
- MySQL storage with versioning
- Admin UI (Streamlit)

### 🟡 Planned (v1.5)

- REST API endpoints
- API key authentication
- Delta sync (get only changes)
- Webhooks for data updates
- Advanced search

### 🔵 Future (v2.0)

- LlamaIndex integration (semantic search)
- RAG-based Q&A system
- Natural language queries
- Multi-language support
- Auto-scheduling of crawls

---

## 📝 License

[Your License Here]

---

## 🤝 Contributing

This project is evolving. Suggestions and improvements welcome!

---

## 📧 Support

**Issues?** Check documentation:
- Quick fixes: `QUICKSTART.md`
- Full guide: `START_HERE.md`
- Detailed help: `baseline-docs/for-humans/`

**Still stuck?** Check old docs in `docs/` or review code in `services/`

---

**Ready to start?** → Run `./SETUP.sh` (Linux/Mac/WSL) or `SETUP.bat` (Windows)

**Questions?** → Read `START_HERE.md`

**Documentation?** → Browse `baseline-docs/`
