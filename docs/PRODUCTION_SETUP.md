# Production Setup Guide

Complete guide for deploying the Immigration Data Pool in production.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Database Setup](#database-setup)
3. [Application Configuration](#application-configuration)
4. [Service Startup](#service-startup)
5. [API Key Management](#api-key-management)
6. [Monitoring & Maintenance](#monitoring--maintenance)
7. [Security Best Practices](#security-best-practices)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements
- **OS**: Linux (recommended), Windows, macOS
- **Python**: 3.8 or higher
- **MySQL**: 5.7 or higher (or MariaDB 10.3+)
- **RAM**: Minimum 4GB, Recommended 8GB+
- **Disk**: Minimum 10GB free space

### Software Dependencies
```bash
# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers (for crawler)
playwright install chromium
```

---

## Database Setup

### 1. Install MySQL

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install mysql-server
sudo systemctl start mysql
sudo systemctl enable mysql
```

**Windows:**
- Download MySQL Community Server from https://dev.mysql.com/downloads/
- Run installer and follow setup wizard

**macOS:**
```bash
brew install mysql
brew services start mysql
```

### 2. Create Database

```sql
-- Login to MySQL
mysql -u root -p

-- Create database
CREATE DATABASE immigration_data_pool CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Create dedicated user (recommended for production)
CREATE USER 'immigration_app'@'localhost' IDENTIFIED BY 'your_secure_password_here';
GRANT ALL PRIVILEGES ON immigration_data_pool.* TO 'immigration_app'@'localhost';
FLUSH PRIVILEGES;

-- Verify
SHOW DATABASES;
```

### 3. Verify Connection

```bash
mysql -u immigration_app -p immigration_data_pool
```

---

## Application Configuration

### 1. Environment Variables

Create `.env` file in project root:

```bash
# Copy template
cp .env.example .env

# Edit with your values
nano .env
```

**Required Configuration:**
```bash
# Database Configuration
DB_HOST=localhost
DB_PORT=3306
DB_NAME=immigration_data_pool
DB_USER=immigration_app
DB_PASSWORD=your_secure_password_here

# LLM API Keys (choose one)
OPENROUTER_API_KEY=sk-or-v1-xxxxx
# OR
OPENAI_API_KEY=sk-xxxxx

# Optional: Application Settings
APP_ENV=production
LOG_LEVEL=INFO
```

### 2. Initialize Database Schema

The application will automatically create tables on first run, but you can verify:

```bash
# Start admin UI briefly
streamlit run app.py

# Or run Python to init DB
python -c "from shared.database import Database; db = Database(); print('Database initialized')"
```

### 3. Verify Configuration

```bash
# Test database connection
python -c "from shared.database import Database; db = Database(); print('✅ Database OK')"

# Test config loading
python -c "from shared.config_manager import get_config; c = get_config(); print('✅ Config OK')"
```

---

## Service Startup

### Service Architecture

```
┌─────────────────────┐
│   Admin UI (8501)   │ ← Main control panel
└─────────────────────┘

┌─────────────────────┐
│ Crawler Service     │ ← Background crawling
│    (Port 8002)      │
└─────────────────────┘

┌─────────────────────┐
│   Data API          │ ← External access
│    (Port 8001)      │
└─────────────────────┘

        ↓↓↓
┌─────────────────────┐
│   MySQL Database    │
└─────────────────────┘
```

### Start Services

**Windows:**
```bash
# Terminal 1: Crawler Service
start-crawler-service.bat

# Terminal 2: Data API
start-data-api.bat

# Terminal 3: Admin UI
streamlit run app.py
```

**Linux/Mac:**
```bash
# Terminal 1: Crawler Service
./start-crawler-service.sh

# Terminal 2: Data API
./start-data-api.sh

# Terminal 3: Admin UI
streamlit run app.py
```

### Production Deployment (Linux with systemd)

Create systemd service files:

**1. Crawler Service** (`/etc/systemd/system/immigration-crawler.service`):
```ini
[Unit]
Description=Immigration Data Pool - Crawler Service
After=network.target mysql.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/immigration-data-pool
Environment="PATH=/opt/immigration-data-pool/venv/bin"
ExecStart=/opt/immigration-data-pool/venv/bin/python -m uvicorn services.crawler.api:app --host 0.0.0.0 --port 8002
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**2. Data API** (`/etc/systemd/system/immigration-data-api.service`):
```ini
[Unit]
Description=Immigration Data Pool - Data API
After=network.target mysql.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/immigration-data-pool
Environment="PATH=/opt/immigration-data-pool/venv/bin"
ExecStart=/opt/immigration-data-pool/venv/bin/python -m uvicorn services.data_api.main:app --host 0.0.0.0 --port 8001
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**3. Admin UI** (`/etc/systemd/system/immigration-admin.service`):
```ini
[Unit]
Description=Immigration Data Pool - Admin UI
After=network.target mysql.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/immigration-data-pool
Environment="PATH=/opt/immigration-data-pool/venv/bin"
ExecStart=/opt/immigration-data-pool/venv/bin/streamlit run app.py --server.port 8501 --server.address 0.0.0.0
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Enable and start:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable immigration-crawler immigration-data-api immigration-admin
sudo systemctl start immigration-crawler immigration-data-api immigration-admin

# Check status
sudo systemctl status immigration-crawler immigration-data-api immigration-admin
```

### Nginx Reverse Proxy (Optional)

```nginx
# /etc/nginx/sites-available/immigration-data-pool
server {
    listen 80;
    server_name datapool.example.com;

    # Admin UI
    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Data API
    location /api/ {
        proxy_pass http://localhost:8001/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## API Key Management

### Create API Keys

1. **Via Admin UI:**
   - Navigate to 🔑 API Keys page
   - Click "Create New Key" tab
   - Fill in details and save
   - **Copy the key immediately** (shown only once)

2. **Via Python:**
   ```python
   from services.data_api.auth import APIKeyManager

   manager = APIKeyManager()
   api_key, key_id = manager.create_key(
       name="Production Client",
       permissions={'all': True},
       rate_limit=10000
   )
   print(f"API Key: {api_key}")
   print(f"Key ID: {key_id}")
   ```

### Using API Keys

**Example API Request:**
```bash
curl -H "X-API-Key: dp_your_key_here" \
     http://localhost:8001/data/visas?country=CA&limit=10
```

**Python Client:**
```python
import requests

headers = {"X-API-Key": "dp_your_key_here"}
response = requests.get("http://localhost:8001/data/visas", headers=headers)
data = response.json()
```

---

## Monitoring & Maintenance

### Health Checks

```bash
# Crawler Service
curl http://localhost:8065/health

# Data API
curl http://localhost:8001/health

# Expected response
{"status":"healthy","database":"connected","data":{...}}
```

### Database Backups

**Automated Daily Backup (Linux):**
```bash
# Create backup script
cat > /opt/immigration-data-pool/backup.sh << 'EOF'
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/opt/immigration-data-pool/backups"
mkdir -p $BACKUP_DIR

mysqldump -u immigration_app -p'your_password' immigration_data_pool \
  | gzip > $BACKUP_DIR/backup_$DATE.sql.gz

# Keep only last 30 days
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +30 -delete

echo "Backup completed: backup_$DATE.sql.gz"
EOF

chmod +x /opt/immigration-data-pool/backup.sh

# Add to crontab (daily at 2 AM)
(crontab -l 2>/dev/null; echo "0 2 * * * /opt/immigration-data-pool/backup.sh") | crontab -
```

**Restore from Backup:**
```bash
gunzip < backup_20260122_020000.sql.gz | mysql -u immigration_app -p immigration_data_pool
```

### Log Management

**View Logs:**
```bash
# Systemd services
sudo journalctl -u immigration-crawler -f
sudo journalctl -u immigration-data-api -f
sudo journalctl -u immigration-admin -f

# Application logs
tail -f /var/log/immigration-data-pool/app.log
```

### Performance Monitoring

```sql
-- Check database size
SELECT
    table_name,
    ROUND((data_length + index_length) / 1024 / 1024, 2) AS size_mb
FROM information_schema.tables
WHERE table_schema = 'immigration_data_pool'
ORDER BY size_mb DESC;

-- Check row counts
SELECT
    'visas' as table_name, COUNT(*) as rows FROM visas WHERE is_latest = TRUE
UNION ALL
SELECT 'general_content', COUNT(*) FROM general_content WHERE is_latest = TRUE
UNION ALL
SELECT 'crawled_pages', COUNT(*) FROM crawled_pages WHERE is_latest = TRUE;
```

---

## Security Best Practices

### 1. Database Security
- Use strong passwords
- Create dedicated database user (not root)
- Limit network access (bind to 127.0.0.1)
- Regular security updates

### 2. API Key Security
- Rotate keys regularly (every 90 days)
- Use descriptive names to track usage
- Revoke unused keys immediately
- Store keys in environment variables, never in code
- Use different keys for different environments

### 3. Network Security
- Use HTTPS/SSL in production (via nginx)
- Configure firewall rules
- Rate limiting on API endpoints
- CORS configuration in Data API

### 4. Application Security
- Keep dependencies updated: `pip install --upgrade -r requirements.txt`
- Regular security audits
- Monitor for unusual API usage
- Backup before major changes

---

## Troubleshooting

### Database Connection Errors

**Error:** `Can't connect to MySQL server`
```bash
# Check if MySQL is running
sudo systemctl status mysql

# Test connection
mysql -u immigration_app -p -h localhost

# Check .env credentials
cat .env | grep DB_
```

### Service Won't Start

**Error:** `Address already in use`
```bash
# Find process using port
sudo lsof -i :8001  # or :8002, :8501

# Kill process
kill -9 <PID>

# Or use different port
python -m uvicorn services.data_api.main:app --port 8003
```

### API Key Not Working

**Error:** `401 Unauthorized`
```bash
# Verify key exists
mysql -u immigration_app -p immigration_data_pool -e \
  "SELECT id, name, is_active FROM api_keys WHERE key_hash LIKE '<hash>%';"

# Check if key is active
# Regenerate key if needed
```

### Crawler Timeout Issues

**Error:** `Playwright timeout`
- Increase timeout in crawler config
- Use simple mode instead of browser mode
- Check internet connectivity
- Verify website is accessible

### Out of Memory

**Error:** `MemoryError` during crawling
- Reduce max_pages setting
- Increase system RAM
- Process countries separately
- Enable swap space

---

## Performance Tuning

### MySQL Optimization

Add to `/etc/mysql/mysql.conf.d/mysqld.cnf`:
```ini
[mysqld]
innodb_buffer_pool_size = 2G
innodb_log_file_size = 512M
max_connections = 200
query_cache_size = 64M
query_cache_type = 1
```

### Application Tuning

**.env settings:**
```bash
# Increase connection pool
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20

# Crawler performance
CRAWLER_DELAY=1.0
CRAWLER_MAX_WORKERS=5
```

---

## Scaling Considerations

### Horizontal Scaling
- Multiple Data API instances behind load balancer
- Separate crawler workers per country
- Read replicas for MySQL

### Vertical Scaling
- Increase server resources (RAM, CPU)
- SSD storage for database
- Dedicated MySQL server

---

## Support & Contact

For issues and questions:
- GitHub Issues: [repository]
- Documentation: `docs/` folder
- CLAUDE.md: Development guide

---

**Last Updated:** 2026-01-22
**Version:** 1.0
