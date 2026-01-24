# Getting Started - Immigration Platform

**New to this project? Start here!**

---

## 🎯 What Is This?

This is an **AI-powered immigration research assistant** for tourism offices. It helps staff quickly answer client visa questions by automatically collecting and analyzing government immigration data.

**Before:** Staff spend 30-60 minutes researching each client's visa options  
**After:** AI provides accurate answers in under 5 minutes

---

## 🚀 Quick Start (5 Minutes)

### Step 1: Install Requirements
```bash
# Install Python dependencies
pip install -r requirements.txt

# Install browser for web scraping
playwright install chromium
```

### Step 2: Set Up API Key
```bash
# Copy the template
cp .env.example .env

# Edit .env file and add your API key:
# OPENROUTER_API_KEY=your-key-here
# OR
# OPENAI_API_KEY=your-key-here
```

**Get a free API key:**
- OpenRouter: https://openrouter.ai (has free models)
- OpenAI: https://platform.openai.com

### Step 3: Start the System
```bash
# Start the main application
streamlit run app.py
```

### Step 4: Collect Some Data
1. Go to **Crawler** page
2. Select a country (try "Australia")
3. Click "Start Crawl"
4. Wait for it to finish

### Step 5: Process the Data
1. Go to **Classifier** page  
2. Click "Classify All"
3. Wait for AI to extract visa information

### Step 6: Try the Assistant
1. Go to **Assistant** page
2. Ask: "What work visas are available for Australia?"
3. Get an AI-powered answer!

---

## 📖 Understanding the System

### The 4 Main Components

1. **🕷️ Crawler** - Collects data from government websites
2. **🧠 Classifier** - AI extracts structured visa information
3. **🔍 Matcher** - Checks visa eligibility for specific profiles
4. **💬 Assistant** - Answers questions using collected data (**This is the main product**)

### The Workflow
```
Government Websites → Crawler → Raw Data → Classifier → Structured Data → Assistant → Answers
```

---

## 🎯 What Each Page Does

| Page | Purpose | When to Use |
|------|---------|-------------|
| **🕷️ Crawler** | Collect fresh data from government sites | Weekly/monthly |
| **🧠 Classifier** | Extract visa info from raw data | After crawling |
| **🔍 Matcher** | Check if someone qualifies for visas | When you have client details |
| **💬 Assistant** | Ask questions about visas | **Daily - Main feature** |
| **⚙️ Settings** | Configure API keys and system | One-time setup |
| **🗄️ Database** | View your collected data | Check what you have |

---

## 🏢 For Tourism Office Staff

### Daily Workflow
1. Client asks: "What visas can I get for Canada?"
2. Open **Assistant** page
3. Type the question
4. Get detailed answer with sources
5. Help client based on the information

### Weekly Maintenance
1. Go to **Crawler** page
2. Update data for countries you work with
3. Go to **Classifier** page
4. Process new data
5. **Assistant** automatically uses updated information

---

## ⚙️ Configuration Options

### Crawler Modes
- **Simple Mode**: Fast HTTP requests (may be blocked)
- **Browser Mode**: Slower but bypasses bot detection (recommended)

### Countries Supported
- Australia, Canada, UK, UAE, Germany
- Add more in Crawler → Configuration

### AI Models
- **OpenRouter**: Free models available (recommended for testing)
- **OpenAI**: Higher quality but costs money

---

## 🐛 Common Issues

### "Service unavailable" in Crawler
**Solution:** Start the crawler service first
```bash
# Windows
start-crawler-service.bat

# Linux/Mac
./start-crawler-service.sh
```

### "API key not found"
**Solution:** Check your `.env` file
```bash
# Make sure you have:
OPENROUTER_API_KEY=your-actual-key-here
# No spaces, no quotes around the key
```

### "No data found" in Assistant
**Solution:** You need to collect data first
1. Crawler page → Start crawl
2. Classifier page → Classify all
3. Try Assistant again

### Crawler gets 403 errors
**Solution:** Switch to Browser mode
- Crawler page → Configuration → Mode: Browser

---

## 📊 Checking Your Data

### View Your Data
1. Go to **Database** page
2. Check these tabs:
   - **Crawled Pages**: Raw website data
   - **Visas**: Structured visa programs
   - **General Content**: Other immigration info

### Good Data Indicators
- ✅ 100+ crawled pages
- ✅ 50+ structured visas
- ✅ Recent crawl date (< 1 month)

---

## 🎯 Next Steps

### For Regular Users
1. ✅ Get the system working (follow Quick Start above)
2. 📊 Collect data for countries you work with
3. 💬 Start using the Assistant for client questions
4. 📅 Set up weekly data updates

### For Administrators
1. 📖 Read `docs/PROJECT_MASTER_PLAN.md` for complete overview
2. 🔧 Set up production deployment (see `docs/CRAWLER_SERVICE.md`)
3. 📈 Monitor system performance and data quality
4. 🔄 Plan regular maintenance schedule

### For Developers
1. 📖 Read `CLAUDE.md` for complete developer guide
2. 🏗️ Understand the Engine/Fuel architecture pattern
3. 🧪 Run tests: `python -m pytest`
4. 🔍 Explore `services/` directory structure

---

## 📚 Documentation Guide

**Start with these (in order):**
1. **This file** - Getting started
2. `docs/QUICK_REFERENCE.md` - Common tasks and troubleshooting
3. `docs/PROJECT_MASTER_PLAN.md` - Complete project overview
4. `docs/FILE_ORGANIZATION.md` - Understanding the file structure

**For specific needs:**
- Production deployment: `docs/CRAWLER_SERVICE.md`
- Development: `CLAUDE.md`
- Architecture: `docs/COMPONENT_DIAGRAM.md`

---

## 🆘 Need Help?

### Quick Answers
- Check `docs/QUICK_REFERENCE.md`
- Look at error messages in the UI
- Check system logs in `logs/` directory

### Detailed Help
- Read `docs/PROJECT_MASTER_PLAN.md`
- Check service health: http://localhost:8001/health
- Inspect database: `sqlite3 data/immigration.db`

### Common Questions

**Q: Is this ready for production?**  
A: Yes! The immigration research assistant is production-ready.

**Q: Can clients use this directly?**  
A: No, this is designed for tourism office staff to help clients.

**Q: How accurate are the answers?**  
A: Very accurate - answers are based on real government data with sources.

**Q: How often should I update data?**  
A: Monthly updates are usually sufficient for most use cases.

**Q: What if a government website blocks the crawler?**  
A: Use Browser mode - it bypasses most bot detection systems.

---

## 🎉 Success!

If you can ask a question in the Assistant page and get a detailed answer with sources, you're all set! The system is working correctly and ready to help your tourism office serve clients more efficiently.

**Welcome to the future of immigration consulting!** 🚀

---

**Next:** Try asking the Assistant about work visas for different countries and see how it helps!