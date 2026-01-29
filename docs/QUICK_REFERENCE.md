# Quick Reference Guide

**Purpose:** Fast answers to common questions about the project

---

## 🚀 "I Just Want to Use It"

### Start the System (2 commands)
```bash
# 1. Start crawler service (for reliable web scraping)
start-crawler-service.bat    # Windows
./start-crawler-service.sh   # Linux/Mac

# 2. Start main application
streamlit run app.py
```

### Use the System (3 steps)
1. **Collect Data**: Go to Crawler page → Select country → Click "Start Crawl"
2. **Process Data**: Go to Classifier page → Click "Classify All"  
3. **Ask Questions**: Go to Assistant page → Type your visa question

**Main Feature**: Assistant page - this is what tourism offices use daily

---

## 🔍 "What Does Each Page Do?"

| Page | Purpose | When to Use |
|------|---------|-------------|
| 🕷️ **Crawler** | Collect data from government websites | Weekly/monthly to get fresh data |
| 🧠 **Classifier** | Extract structured visa info from raw data | After crawling new data |
| 🔍 **Matcher** | Check if someone qualifies for visas | When you have a client profile |
| 💬 **Assistant** | Ask questions about visas | **DAILY - Main product** |
| ⚙️ **Settings** | Configure API keys | One-time setup |
| 🗄️ **Database** | View stored data | Check what data you have |

---

## 📁 "Where Is Everything?"

### Key Files You'll Touch
```
app.py                    # Start the UI here
.env                      # Put your API key here
data/immigration.db       # All your data is here
```

### Key Folders
```
services/                 # The brain of the system
pages/                    # The UI you see
data/                     # Where data is stored
docs/                     # Documentation (you are here)
```

### Don't Touch These (Unless You're a Developer)
```
.kiro/                    # Development specs
tests/                    # Automated tests
logs/                     # System logs
venv/                     # Python environment
```

---

## ⚙️ "How Do I Configure It?"

### 1. API Key (Required)
```bash
# Copy the template
cp .env.example .env

# Edit .env file and add:
OPENROUTER_API_KEY=your-key-here
# OR
OPENAI_API_KEY=your-key-here
```

### 2. Crawler Mode (Optional)
- **Simple Mode**: Fast, may be blocked by some sites
- **Browser Mode**: Slower, bypasses bot detection (recommended)

Change in: Crawler page → Configuration tab

### 3. Countries to Crawl
Default: Australia, Canada, UK, UAE, Germany
Change in: Crawler page → Configuration tab

---

## 🐛 "Something's Not Working"

### Common Issues

**"Service unavailable" in Crawler page**
```bash
# Start the crawler service
start-crawler-service.bat    # Windows
./start-crawler-service.sh   # Linux/Mac
```

**"API key not found" error**
```bash
# Check your .env file has:
OPENROUTER_API_KEY=your-actual-key
# No spaces, no quotes
```

**"No data found" in Assistant**
```bash
# You need to collect data first:
# 1. Go to Crawler page → Start crawl
# 2. Go to Classifier page → Classify all
# 3. Then try Assistant again
```

**Crawler gets blocked (403 errors)**
```bash
# Switch to Browser mode:
# Crawler page → Configuration → Mode: Browser
```

### Check System Health
- Crawler service: http://localhost:8001/health
- Main app: Should show pages without errors
- Database: Database page should show data

---

## 📊 "What Data Do I Have?"

### Check Your Data
1. Go to **Database** page
2. Look at these tabs:
   - **Crawled Pages**: Raw data from websites
   - **Visas**: Structured visa information  
   - **General Content**: Other immigration info

### Data Quality Indicators
- **Good**: 100+ crawled pages, 50+ visas
- **Needs Update**: Last crawl > 1 month ago
- **Empty**: Need to run Crawler → Classifier

---

## 🎯 "What's the Main Product?"

### For Tourism Office Staff
**The Assistant page is your main tool.**

**Typical workflow:**
1. Client asks: "What work visas can I get for Canada?"
2. You type the question in Assistant
3. AI gives you a detailed answer with sources
4. You help the client based on the answer

**Time saved:** 30 minutes research → 2 minutes with AI

### For System Administrators  
**The Crawler and Classifier pages keep data fresh.**

**Monthly workflow:**
1. Run Crawler to get latest government data
2. Run Classifier to extract new visa information
3. Assistant automatically uses updated data

---

## 🔧 "I'm a Developer"

### Start Here
1. Read `CLAUDE.md` - Complete developer guide
2. Understand the Engine/Fuel pattern
3. Look at `services/` directory structure

### Key Concepts
- **Engine/Fuel Pattern**: Data → Repository → Engine → Interface
- **Service Architecture**: Each service is independent
- **Dual Crawler**: Simple HTTP + Browser automation

### Add New Features
1. Follow existing patterns in `services/`
2. Add tests in `tests/`
3. Update documentation

---

## 📈 "Production Deployment"

### Minimum Requirements
- Python 3.8+
- 2GB RAM
- 10GB disk space
- Internet connection

### Deployment Steps
1. Install dependencies: `pip install -r requirements.txt`
2. Install browsers: `playwright install chromium`
3. Configure API keys in `.env`
4. Start services: `start-crawler-service.bat` + `streamlit run app.py`

### Monitoring
- Health check: http://localhost:8001/health
- Logs: `logs/` directory
- Data: `data/immigration.db`

---

## 🆘 "I Need Help"

### Documentation Priority
1. **This file** - Quick answers
2. `PROJECT_MASTER_PLAN.md` - Complete overview
3. `CRAWLER_SERVICE.md` - Technical details
4. `CLAUDE.md` - Developer guide

### Common Questions

**Q: Can clients use this directly?**  
A: No, this is for tourism office staff to help clients

**Q: Does it submit visa applications?**  
A: No, it helps research and answer questions only

**Q: How often should I update data?**  
A: Monthly crawling is usually sufficient

**Q: Can I add my own visa information?**  
A: Not yet - this is planned for the case management system

**Q: Is my data secure?**  
A: Yes, everything runs locally on your server

---

## 🎯 Quick Commands Cheat Sheet

```bash
# Start everything
start-crawler-service.bat && streamlit run app.py

# Check if crawler service is running
curl http://localhost:8001/health

# View database directly
sqlite3 data/immigration.db

# Run tests
python -m pytest

# Update dependencies
pip install -r requirements.txt --upgrade

# Reset database (careful!)
rm data/immigration.db
```

---

**Need more help?** Check `PROJECT_MASTER_PLAN.md` for the complete picture.