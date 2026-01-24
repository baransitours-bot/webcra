# Immigration Data Pool - Production Edition

**Version:** 1.0
**Status:** Production Ready
**Last Updated:** 2026-01-22

## What is This?

The **Immigration Data Pool** is a centralized data management system that:
- **Crawls** government immigration websites
- **Structures** data using AI classification
- **Exposes** clean data via REST API for external systems

This is NOT an end-user application. This is a **data infrastructure service** that powers immigration consulting platforms.

---

## Quick Start

### 1. Prerequisites

```bash
# System requirements
- MySQL 5.7+ or MariaDB 10.3+
- Python 3.8+
- 4GB+ RAM

# Install dependencies
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure Database

```bash
# Create MySQL database
mysql -u root -p
> CREATE DATABASE immigration_data_pool CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
> EXIT;

# Configure .env file
cp .env.example .env
nano .env  # Add MySQL credentials
```

**.env file:**
```bash
DB_HOST=localhost
DB_PORT=3306
DB_NAME=immigration_data_pool
DB_USER=root
DB_PASSWORD=your_password

OPENROUTER_API_KEY=sk-or-v1-xxxxx  # For AI classification
```

### 3. Test Configuration

```bash
python test_production.py
```

### 4. Start Services

```bash
# Terminal 1: Crawler Service (port 8002)
./start-crawler-service.sh   # Linux/Mac
start-crawler-service.bat     # Windows

# Terminal 2: Data API (port 8001)
./start-data-api.sh
start-data-api.bat

# Terminal 3: Admin UI (port 8501)
streamlit run app.py
```

### 5. Access Admin Panel

Open browser: **http://localhost:8501**

---

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│               IMMIGRATION DATA POOL                     │
├─────────────────────────────────────────────────────────┤
│                                                         │
│   [Crawler] → [Classifier] → [MySQL] → [REST API]      │
│                                                         │
│   - Collects raw data from gov websites                 │
│   - AI extracts structured visa info                    │
│   - Stores with version control                         │
│   - Exposes via authenticated API                       │
│                                                         │
└─────────────────────────────────────────────────────────┘
                         ↓ REST API
┌─────────────────────────────────────────────────────────┐
│            EXTERNAL CLIENT SYSTEMS                      │
│   (Your apps pull data and do business logic)           │
└─────────────────────────────────────────────────────────┘
```

---

## Admin Interface Overview

### Home Dashboard (http://localhost:8501)
- **Service Status**: Real-time health of all services
- **Data Overview**: Current database statistics
- **Quick Actions**: Jump to key tasks
- **API Reference**: Endpoint documentation

### Pages

| Page | Purpose |
|------|---------|
| 🕷️ **Crawler** | Configure and run web scraping jobs |
| 📊 **Classifier** | Process raw pages into structured visas |
| 💾 **Database** | View and manage stored data |
| 🔑 **API Keys** | Create/revoke keys for external access |
| 🔍 **Embeddings** | Manage semantic search indexes |
| ⚙️ **Settings** | Configure LLM, crawler, and app settings |
| 🌐 **Config** | Global configuration management |

---

## API Usage

### Authentication

All API requests (except `/health`) require an API key:

```bash
X-API-Key: dp_your_key_here
```

**Create API Key:**
1. Go to Admin UI → 🔑 API Keys
2. Click "Create New Key"
3. Copy key immediately (shown only once)

### Endpoints

**Base URL:** `http://localhost:8001`

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check (no auth) |
| `/data/visas` | GET | List visa programs |
| `/data/visas/{id}` | GET | Get visa details |
| `/data/visas/search` | POST | Search visas |
| `/data/countries` | GET | List countries |
| `/data/categories` | GET | List visa categories |
| `/data/general-content` | GET | List general content |
| `/data/changes?since=` | GET | Delta sync |
| `/data/export` | GET | Full data export |

**Full API Docs:** http://localhost:8001/docs

### Example Requests

**Get all Canadian visas:**
```bash
curl -H "X-API-Key: dp_xxxxx" \
  "http://localhost:8001/data/visas?country=CA"
```

**Search for work visas:**
```bash
curl -X POST \
  -H "X-API-Key: dp_xxxxx" \
  -H "Content-Type: application/json" \
  -d '{"keyword": "work", "country": "CA"}' \
  "http://localhost:8001/data/visas/search"
```

**Delta sync (changes since timestamp):**
```bash
curl -H "X-API-Key: dp_xxxxx" \
  "http://localhost:8001/data/changes?since=2026-01-01T00:00:00"
```

**Python client:**
```python
import requests

headers = {"X-API-Key": "dp_xxxxx"}
response = requests.get(
    "http://localhost:8001/data/visas",
    headers=headers,
    params={"country": "CA", "limit": 10}
)
visas = response.json()
```

---

## Typical Workflow

### Initial Setup

1. **Configure System**
   - Set database credentials in `.env`
   - Add LLM API key for classification
   - Test configuration

2. **Create API Keys**
   - Generate keys for each external system
   - Set appropriate permissions and rate limits
   - Distribute keys securely

### Regular Operation

3. **Collect Data**
   - Go to 🕷️ Crawler page
   - Add government URLs
   - Run crawl jobs (simple or browser mode)

4. **Structure Data**
   - Go to 📊 Classifier page
   - Select unclassified pages
   - Run AI extraction
   - Review and verify results

5. **Expose Data**
   - Data API automatically serves classified data
   - External systems pull via REST API
   - Monitor usage in 🔑 API Keys page

### Maintenance

6. **Monitor & Maintain**
   - Check service health daily
   - Review API usage patterns
   - Rotate API keys quarterly
   - Backup database weekly
   - Update data as visa rules change

---

## Data Model

### Visas Table
```json
{
  "id": 1,
  "visa_type": "Federal Skilled Worker Program",
  "country": "CA",
  "category": "work",
  "requirements": { /* eligibility criteria */ },
  "fees": { /* fee structure */ },
  "processing_time": "6-8 months",
  "documents_required": [ /* list of docs */ ],
  "source_urls": [ /* gov website URLs */ ],
  "version": 2,
  "is_latest": true
}
```

### General Content Table
```json
{
  "id": 1,
  "country": "CA",
  "title": "Work Permit Application Process",
  "content_type": "guide",
  "summary": "Step-by-step guide...",
  "key_points": [ /* bullet points */ ],
  "content": "Full guide text...",
  "source_url": "https://...",
  "version": 1,
  "is_latest": true
}
```

---

## Production Deployment

### Option 1: Linux with systemd

See `docs/PRODUCTION_SETUP.md` for complete guide.

```bash
# Create systemd services
sudo cp systemd/*.service /etc/systemd/system/
sudo systemctl enable immigration-{crawler,data-api,admin}
sudo systemctl start immigration-{crawler,data-api,admin}
```

### Option 2: Docker (TODO)

```bash
docker-compose up -d
```

### Option 3: Cloud Deployment

**AWS:**
- RDS for MySQL
- EC2/ECS for services
- ALB for load balancing

**Azure:**
- Azure Database for MySQL
- App Service for services
- Application Gateway

**GCP:**
- Cloud SQL for MySQL
- Cloud Run for services
- Cloud Load Balancing

---

## Monitoring

### Health Checks

```bash
# Check all services
curl http://localhost:8002/health  # Crawler
curl http://localhost:8001/health  # Data API
curl http://localhost:8501         # Admin UI
```

### Database Stats

Via Admin UI or SQL:
```sql
-- Data summary
SELECT
  (SELECT COUNT(*) FROM visas WHERE is_latest = TRUE) as visas,
  (SELECT COUNT(*) FROM general_content WHERE is_latest = TRUE) as content,
  (SELECT COUNT(*) FROM crawled_pages WHERE is_latest = TRUE) as pages,
  (SELECT COUNT(*) FROM api_keys WHERE is_active = TRUE) as api_keys;
```

### Logs

```bash
# Application logs
tail -f logs/app.log

# Systemd services
sudo journalctl -u immigration-crawler -f
sudo journalctl -u immigration-data-api -f
```

---

## Security

### API Key Management
- **Create keys** with descriptive names
- **Rotate regularly** (every 90 days)
- **Revoke immediately** if compromised
- **Monitor usage** for anomalies
- **Use permissions** for least privilege

### Database Security
- **Strong passwords** for MySQL
- **Dedicated user** (not root)
- **Firewall rules** (bind to 127.0.0.1)
- **Regular backups**
- **SSL/TLS** for remote connections

### Network Security
- **HTTPS** via nginx/reverse proxy
- **CORS** configured in API
- **Rate limiting** per API key
- **Firewall** on ports 8001, 8002

---

## Backup & Recovery

### Automated Backups

```bash
# Daily backup script
mysqldump -u immigration_app -p immigration_data_pool | \
  gzip > backup_$(date +%Y%m%d).sql.gz

# Cron job (2 AM daily)
0 2 * * * /opt/immigration-data-pool/backup.sh
```

### Restore

```bash
# From backup
gunzip < backup_20260122.sql.gz | \
  mysql -u immigration_app -p immigration_data_pool
```

---

## Troubleshooting

### Common Issues

**Can't connect to database**
```bash
# Check MySQL is running
sudo systemctl status mysql

# Test connection
mysql -u immigration_app -p -h localhost immigration_data_pool

# Verify .env credentials
cat .env | grep DB_
```

**Service won't start**
```bash
# Check if port is in use
sudo lsof -i :8001

# Kill process if needed
kill -9 <PID>

# Check logs
sudo journalctl -u immigration-data-api -n 50
```

**API returns 401**
- Verify API key is active
- Check key hasn't expired
- Ensure correct header: `X-API-Key`

**Crawler timeouts**
- Use simple mode instead of browser mode
- Increase timeout in config
- Check internet connectivity

---

## Performance Tuning

### MySQL Optimization

```ini
# /etc/mysql/mysql.conf.d/mysqld.cnf
[mysqld]
innodb_buffer_pool_size = 2G
max_connections = 200
query_cache_size = 64M
```

### Application Settings

```bash
# .env
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
CRAWLER_MAX_WORKERS=5
```

---

## Support & Documentation

| Document | Purpose |
|----------|---------|
| `README_PRODUCTION.md` | This file - production guide |
| `CLAUDE.md` | Developer instructions |
| `docs/PRODUCTION_SETUP.md` | Detailed deployment guide |
| `docs/QUICK_REFERENCE.md` | Common tasks |
| `docs/FILE_ORGANIZATION.md` | Codebase structure |
| `GETTING_STARTED.md` | First-time setup |

**Test System:**
```bash
python test_production.py
```

**API Documentation:**
http://localhost:8001/docs

---

## License & Credits

**License:** [Your License]
**Author:** [Your Name]
**Contact:** [Your Contact]

---

## What's NOT in This System

This Data Pool does **NOT** include:
- ❌ End-user interface for visa applications
- ❌ Client/case management
- ❌ Eligibility calculation/matching
- ❌ Document generation
- ❌ Payment processing
- ❌ User authentication (except API keys)

Those features belong in **your client application** that pulls data from this Data Pool.

---

## Next Steps

1. ✅ Complete production setup
2. ✅ Test all services
3. ✅ Create API keys
4. ✅ Crawl initial data
5. ✅ Classify data
6. ✅ Integrate with client system
7. ✅ Deploy to production
8. ✅ Set up monitoring
9. ✅ Configure backups
10. ✅ Document for team

**Ready to power your immigration platform! 🚀**
