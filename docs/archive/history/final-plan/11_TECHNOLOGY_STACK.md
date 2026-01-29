# Technology Stack

## Document Purpose

This document specifies all technologies, libraries, frameworks, and tools used in the Immigration AI Assistant System, along with justifications for each choice.

---

## Technology Selection Principles

1. **Proven & Stable**: Use battle-tested technologies with active communities
2. **Best Tool for Job**: Python for AI/data, PHP for business applications
3. **Developer Productivity**: Frameworks that accelerate development
4. **Cost-Effective**: Prefer open-source, avoid vendor lock-in where possible
5. **Scalable**: Can grow from 5 users to 500 users without rewrite

---

## Component 1: Data Pool - Technology Stack

### Core Language
**Python 3.11+**
- **Why**: Best ecosystem for web scraping, data processing, AI/ML
- **Alternatives Considered**: Node.js (worse for ML), Go (less mature AI libs)
- **Decision**: Python is the standard for data science and AI

### Web Scraping
**Playwright (Python)**
- **Purpose**: Browser automation for crawling JavaScript-heavy government sites
- **Why**: Bypasses bot detection (403 errors), executes JavaScript, handles modern web apps
- **Alternatives**:
  - ❌ Requests + BeautifulSoup (blocked by bot detection)
  - ❌ Selenium (heavier, slower)
  - ❌ Puppeteer (Node.js only)
- **Version**: `playwright==1.40.0`
- **Installation**: `playwright install chromium`

**Requests** (fallback for simple pages)
- **Purpose**: Fast HTTP client for basic scraping
- **Why**: 10x faster than Playwright for static pages
- **Version**: `requests==2.31.0`

**BeautifulSoup4**
- **Purpose**: HTML parsing and extraction
- **Why**: Simple, powerful, well-documented
- **Version**: `beautifulsoup4==4.12.2`

### Data Processing
**Pandas**
- **Purpose**: Data manipulation, CSV export
- **Why**: Industry standard for tabular data
- **Version**: `pandas==2.1.4`

**lxml**
- **Purpose**: Fast XML/HTML parsing (used by BeautifulSoup)
- **Version**: `lxml==4.9.3`

### Database
**SQLite 3**
- **Purpose**: Local database for structured data storage
- **Why**:
  - ✅ Zero configuration (no server needed)
  - ✅ Fast for read-heavy workloads
  - ✅ Single file = easy backups
  - ✅ Perfect for Python data processing
- **Alternatives**:
  - PostgreSQL (overkill, need server)
  - MySQL (same, prefer for FilamentPHP component)
- **File**: `data/immigration.db`

### Configuration
**PyYAML**
- **Purpose**: YAML config file parsing
- **Why**: Human-readable configuration
- **Version**: `pyyaml==6.0.1`

**python-dotenv**
- **Purpose**: Load environment variables from `.env`
- **Why**: Secure API key storage
- **Version**: `python-dotenv==1.0.0`

### Testing
**pytest**
- **Purpose**: Unit and integration testing
- **Why**: Best Python testing framework
- **Version**: `pytest==7.4.3`

---

## Component 2: RAG Component - Technology Stack

### Core Language
**Python 3.11+**
- Same as Data Pool component for consistency

### RAG Framework
**LlamaIndex 0.9.0+**
- **Purpose**: Complete RAG (Retrieval-Augmented Generation) framework
- **Why**:
  - ✅ Automatic vector search (no manual collection specification)
  - ✅ Multiple retrieval strategies (vector, keyword, hybrid)
  - ✅ Built-in tool/function calling support
  - ✅ Production-ready indexing and embedding
  - ✅ Flexible LLM provider support
  - ✅ Active development and community
- **Alternatives**:
  - ❌ LangChain (more complex, less focused on RAG)
  - ❌ Haystack (heavier, more enterprise-focused)
  - ❌ Custom RAG (reinventing wheel, 5+ weeks development time)
- **Version**: `llama-index==0.9.20`
- **Key Modules**:
  - `llama-index-core`: Core functionality
  - `llama-index-llms-openai`: OpenAI integration
  - `llama-index-llms-anthropic`: Claude integration
  - `llama-index-embeddings-openai`: OpenAI embeddings
  - `llama-index-vector-stores-chroma`: ChromaDB integration

### Vector Database
**ChromaDB**
- **Purpose**: Store and search vector embeddings
- **Why**:
  - ✅ Simple, Python-native
  - ✅ Zero configuration (like SQLite for vectors)
  - ✅ Perfect for small-medium datasets (< 1M vectors)
  - ✅ Built-in filtering and metadata support
  - ✅ Can run in-memory or persistent
- **Alternatives**:
  - Qdrant (more features, need Docker)
  - Pinecone (cloud-only, costs money)
  - Weaviate (heavier, more complex)
- **Decision**: ChromaDB for development/small deployments, Qdrant for production scale
- **Version**: `chromadb==0.4.18`

**Qdrant** (production alternative)
- **Purpose**: Production-grade vector database
- **When to Use**: > 100K vectors, need high performance
- **Deployment**: Docker container
- **Version**: `qdrant-client==1.7.0`

### LLM Integration
**OpenAI Python SDK**
- **Purpose**: GPT-3.5, GPT-4, text-embedding-ada-002
- **Why**: Industry-leading quality, reliable API
- **Costs**:
  - GPT-4: $0.03/1K tokens (expensive but best quality)
  - GPT-3.5-turbo: $0.002/1K tokens (fast and cheap)
  - Embeddings: $0.0001/1K tokens (very cheap)
- **Version**: `openai==1.6.0`

**Anthropic Python SDK**
- **Purpose**: Claude Opus, Sonnet, Haiku
- **Why**: Alternative to OpenAI, sometimes better reasoning
- **Costs**: Similar to OpenAI
- **Version**: `anthropic==0.8.0`

**OpenRouter** (cost-saving option)
- **Purpose**: Access to free and cheaper models
- **Why**:
  - ✅ Free models available (Google Gemini, Meta Llama)
  - ✅ Single API for multiple providers
  - ✅ No rate limits on free tier
- **Use Case**: Development, classification (non-critical tasks)
- **URL**: `https://openrouter.ai/api/v1`

### Embeddings
**OpenAI Embeddings** (text-embedding-ada-002)
- **Purpose**: Convert text to 1536-dimension vectors
- **Why**: Best quality/price ratio, standard in industry
- **Cost**: $0.0001/1K tokens (very cheap)
- **Alternative**:
  - Sentence-Transformers (free, local, but lower quality)
  - Cohere (similar quality, different vendor)

**Sentence-Transformers** (local option)
- **Purpose**: Free, local embedding models
- **Models**: `all-MiniLM-L6-v2`, `all-mpnet-base-v2`
- **Why**: No API costs, works offline
- **Trade-off**: Lower quality than OpenAI, needs GPU for speed
- **Version**: `sentence-transformers==2.2.2`

### API Framework
**FastAPI**
- **Purpose**: REST API server for RAG component
- **Why**:
  - ✅ Fast (async/await support)
  - ✅ Auto-generated OpenAPI docs (Swagger)
  - ✅ Type hints and validation (Pydantic)
  - ✅ Modern, easy to test
- **Alternatives**:
  - Flask (older, synchronous)
  - Django REST (too heavy for this)
- **Version**: `fastapi==0.108.0`

**Uvicorn**
- **Purpose**: ASGI server to run FastAPI
- **Why**: Recommended by FastAPI, production-ready
- **Version**: `uvicorn==0.25.0`

**Pydantic**
- **Purpose**: Data validation and serialization
- **Why**: Enforces type safety, auto-validates API requests
- **Version**: `pydantic==2.5.0`

### Testing
**httpx** (async HTTP client)
- **Purpose**: Test FastAPI endpoints
- **Why**: Async support, works with FastAPI test client
- **Version**: `httpx==0.26.0`

---

## Component 3: System Component - Technology Stack

### Core Language
**PHP 8.2+**
- **Why**: Laravel/FilamentPHP ecosystem, best for business applications with UI
- **Alternatives**:
  - ❌ Python with Django (less mature admin panels)
  - ❌ Node.js (not ideal for this use case)
- **Decision**: PHP + Laravel is the standard for rapid admin panel development

### Framework
**Laravel 10+**
- **Purpose**: Full-stack PHP framework
- **Why**:
  - ✅ Mature, well-documented
  - ✅ Eloquent ORM (beautiful database abstraction)
  - ✅ Built-in authentication (Sanctum)
  - ✅ Job queues, caching, events
  - ✅ Huge ecosystem
- **Alternatives**:
  - Symfony (more complex)
  - CodeIgniter (less features)
- **Version**: `^10.0`

### Admin Panel
**Filament PHP 3+**
- **Purpose**: Beautiful admin panel and CRUD interface builder
- **Why**:
  - ✅ Zero-config CRUD (auto-generates create/edit/list/delete pages)
  - ✅ Professional UI out-of-the-box (Tailwind CSS)
  - ✅ Form builder, table builder, filters
  - ✅ User authentication and permissions built-in
  - ✅ Rapid development (weeks vs months)
- **Alternatives**:
  - Laravel Nova (paid, $99/site/year)
  - Custom admin (3-4 months development)
- **Decision**: Filament is perfect balance of features and ease
- **Version**: `^3.0`

### Database
**MySQL 8.0+**
- **Purpose**: Relational database for business data (clients, cases, documents)
- **Why**:
  - ✅ Laravel standard
  - ✅ Better for concurrent writes than SQLite
  - ✅ ACID compliance
  - ✅ Full-text search
- **Alternatives**:
  - PostgreSQL (equally good, chose MySQL for familiarity)
  - SQLite (used in Data Pool, not suitable for multi-user writes)
- **Version**: MySQL 8.0 or MariaDB 10.6+

### Frontend
**Livewire 3+**
- **Purpose**: Reactive components without writing JavaScript
- **Why**: Filament built on Livewire, seamless integration
- **Version**: `^3.0`

**Alpine.js**
- **Purpose**: Lightweight JavaScript for UI interactions
- **Why**: Filament uses it, minimal learning curve
- **Version**: Included with Filament

**Tailwind CSS**
- **Purpose**: Utility-first CSS framework
- **Why**: Filament's design system, modern, responsive
- **Version**: Included with Filament

### HTTP Client
**Guzzle HTTP**
- **Purpose**: Call RAG Component API from PHP
- **Why**: Laravel default, reliable
- **Version**: Included with Laravel

**Laravel HTTP Facade**
- **Purpose**: Wrapper around Guzzle for cleaner syntax
- **Why**: Built into Laravel
```php
Http::post('http://rag-api:8000/api/answer', [...])
```

### File Storage
**Laravel Storage / Flysystem**
- **Purpose**: File upload and organization
- **Why**: Abstracts local/S3/cloud storage
- **Supports**: Local disk, AWS S3, Google Cloud Storage

### Authentication
**Laravel Sanctum** or **Filament Shield**
- **Purpose**: User authentication and API tokens
- **Why**: Built-in, secure, easy to use
- **Filament Shield**: Adds role/permission management to Filament

### Testing
**PHPUnit**
- **Purpose**: Unit and feature testing
- **Why**: Laravel default
- **Version**: Included with Laravel

**Pest** (optional)
- **Purpose**: Alternative testing framework (more elegant syntax)
- **Why**: Modern, easier to read
- **Version**: `^2.0`

---

## Shared Technologies (All Components)

### Version Control
**Git**
- **Purpose**: Source code version control
- **Why**: Industry standard
- **Repository Structure**:
```
immigration-system/
├── .git/
├── components/
│   ├── data_pool/     (Python)
│   ├── rag/           (Python + LlamaIndex)
│   └── system/        (PHP + Filament)
├── shared/            (Shared code, configs)
└── docs/              (Documentation)
```

### Environment Variables
**.env Files**
- **Purpose**: Store secrets (API keys, DB passwords)
- **Why**: Security, different configs for dev/staging/prod
- **Tools**:
  - Python: `python-dotenv`
  - PHP: Laravel built-in

### Containerization
**Docker & Docker Compose**
- **Purpose**: Consistent deployment environments
- **Why**:
  - ✅ Works same on dev and production
  - ✅ Isolated dependencies
  - ✅ Easy scaling
- **Images**:
  - `python:3.11-slim` for Data Pool and RAG
  - `php:8.2-fpm` for System
  - `nginx:alpine` for web server
  - `mysql:8.0` for database
  - `chromadb/chroma:latest` for vector DB

### CI/CD
**GitHub Actions** (if using GitHub)
- **Purpose**: Automated testing and deployment
- **Workflows**:
  - Run tests on every push
  - Deploy to production on tag

**GitLab CI** (alternative)
- Same purpose, if using GitLab

### Monitoring
**Sentry**
- **Purpose**: Error tracking and monitoring
- **Why**: Free tier, great Python and PHP support
- **Setup**:
  - Python: `sentry-sdk==1.39.0`
  - PHP: `sentry/sentry-laravel`

**Laravel Telescope** (for System Component)
- **Purpose**: Debug and monitor Laravel app
- **Why**: Built for Laravel, great for development

---

## Development Tools

### IDEs
**VS Code**
- **Extensions**:
  - Python (Microsoft)
  - Pylance (type checking)
  - PHP Intelephense
  - Laravel Blade Snippets
  - Tailwind CSS IntelliSense

**PyCharm** (alternative for Python)
**PhpStorm** (alternative for PHP)

### Database Clients
**DBeaver** (for MySQL)
**DB Browser for SQLite** (for SQLite)
**TablePlus** (all databases, paid but nice)

### API Testing
**Postman** or **Insomnia**
- **Purpose**: Test RAG Component API
- **Why**: Better than curl for complex requests

**HTTPie** (CLI alternative)
```bash
http POST http://localhost:8000/api/answer query="What work visas?" client_id:=123
```

### Python Package Management
**pip** (with `requirements.txt`)
```txt
# requirements.txt for Data Pool
playwright==1.40.0
beautifulsoup4==4.12.2
requests==2.31.0
pandas==2.1.4
pyyaml==6.0.1
python-dotenv==1.0.0
pytest==7.4.3
```

**Poetry** (alternative, better dependency management)
```toml
[tool.poetry.dependencies]
python = "^3.11"
playwright = "^1.40.0"
...
```

### PHP Package Management
**Composer**
```json
{
    "require": {
        "php": "^8.2",
        "laravel/framework": "^10.0",
        "filament/filament": "^3.0"
    }
}
```

---

## Cost Analysis

### Development Costs (One-Time)
- Tools: $0 (all open-source)
- Developer time: 6-10 weeks

### Monthly Operational Costs

| Item | Cost | Notes |
|------|------|-------|
| **Infrastructure** |
| VPS (4GB RAM, 2 CPU) | $20-50 | DigitalOcean, Linode, Vultr |
| MySQL database | $0-15 | Included in VPS or managed |
| Storage (50GB) | $5 | Document uploads |
| **APIs** |
| OpenAI API (embeddings) | $5-10 | Very cheap for embeddings |
| OpenAI API (LLM calls) | $50-100 | Depends on usage |
| **Optional** |
| Sentry (error tracking) | $0 | Free tier sufficient |
| Backup storage | $5 | AWS S3 or similar |
| **Total** | **$85-180/month** | For 5-10 user operation |

### Cost Optimization Strategies

1. **Use Free Models for Classification**:
   ```python
   # Use OpenRouter free models for classification
   CLASSIFIER_MODEL = "google/gemini-2.0-flash:free"

   # Use OpenAI GPT-4 only for final answers
   ANSWER_MODEL = "gpt-4"
   ```

2. **Implement Caching**:
   ```python
   # Cache repeated questions
   @lru_cache(maxsize=1000)
   def answer_query(query: str):
       ...
   ```

3. **Local Models for Embeddings** (if high volume):
   ```python
   # Use Sentence-Transformers instead of OpenAI
   from sentence_transformers import SentenceTransformer
   model = SentenceTransformer('all-MiniLM-L6-v2')
   embeddings = model.encode(texts)
   # Cost: $0 (runs locally)
   # Trade-off: Need GPU for speed, slightly lower quality
   ```

4. **Batch Processing**:
   ```python
   # Batch embed multiple texts in one API call
   embeddings = openai.Embedding.create(
       model="text-embedding-ada-002",
       input=[text1, text2, text3, ...]  # Up to 2048 texts
   )
   # Reduces API overhead
   ```

---

## Scalability Considerations

### Small Scale (5-10 users, < 1000 clients)
- **Current Stack**: Perfect as-is
- **Hosting**: Single VPS
- **Database**: SQLite + MySQL on same server
- **Costs**: ~$100/month

### Medium Scale (50 users, 10,000 clients)
- **Hosting**: Separate servers for components
  - Web server (FilamentPHP)
  - API server (RAG Component)
  - Database server (MySQL)
- **Vector DB**: Switch ChromaDB → Qdrant
- **Caching**: Redis for query caching
- **Costs**: ~$300-500/month

### Large Scale (500 users, 100,000 clients)
- **Hosting**: Kubernetes cluster
- **Load Balancing**: Multiple API servers
- **Database**: MySQL cluster or PostgreSQL
- **Vector DB**: Qdrant cluster or Pinecone
- **CDN**: Cloudflare for static assets
- **Costs**: $1,000-2,000/month

**Key Point**: Architecture supports scaling without rewrite. Just add more servers.

---

## Technology Decision Matrix

### When to Choose Python vs PHP

| Task | Language | Why |
|------|----------|-----|
| Web scraping | Python | Best libraries (Playwright, BeautifulSoup) |
| Data processing | Python | Pandas, numpy |
| AI/ML operations | Python | LlamaIndex, OpenAI SDK |
| Vector operations | Python | Better ecosystem |
| Business logic UI | PHP | Laravel + Filament faster |
| User management | PHP | Laravel auth built-in |
| CRUD operations | PHP | Filament auto-generates |
| API consumption | PHP | Guzzle/HTTP facade |

### When to Choose LlamaIndex vs Custom RAG

| Requirement | LlamaIndex | Custom RAG |
|-------------|------------|------------|
| Time to build | 1 week | 5+ weeks |
| Automatic vector search | ✅ Yes | ❌ Need to build |
| Tool/function calling | ✅ Built-in | ❌ Need to implement |
| Multiple retrieval strategies | ✅ Yes | ❌ Need to build |
| Production-ready | ✅ Yes | ⚠️ Need extensive testing |
| Flexibility | ⚠️ Framework constraints | ✅ Total control |
| **Decision** | **Use LlamaIndex** | Only if very specific needs |

### When to Choose ChromaDB vs Qdrant

| Scenario | ChromaDB | Qdrant |
|----------|----------|--------|
| Development | ✅ Perfect | ❌ Overkill |
| < 100K vectors | ✅ Sufficient | ⚠️ Works but heavier |
| > 100K vectors | ⚠️ Slow | ✅ Better performance |
| Need Docker | ❌ Not required | ✅ Recommended |
| Production scale | ⚠️ OK for small | ✅ Better for large |
| **Decision** | **Start with ChromaDB**, switch to Qdrant if scaling |

---

## Installation & Setup

### Data Pool Component
```bash
cd components/data_pool

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium

# Create .env file
cp .env.example .env
# Edit .env and add API keys
```

### RAG Component
```bash
cd components/rag

# Virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Add OPENAI_API_KEY, ANTHROPIC_API_KEY

# Start FastAPI server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### System Component
```bash
cd components/system

# Install Composer dependencies
composer install

# Create .env file
cp .env.example .env
# Configure database, RAG_API_URL

# Generate application key
php artisan key:generate

# Run migrations
php artisan migrate

# Install Node dependencies (for Filament assets)
npm install && npm run build

# Start Laravel dev server
php artisan serve
```

---

## Version Compatibility Matrix

| Technology | Version | Python | PHP | Notes |
|------------|---------|--------|-----|-------|
| Python | 3.11+ | - | - | Required for modern type hints |
| PHP | 8.2+ | - | - | Required for Laravel 10 |
| Laravel | 10.x | - | 8.2+ | Long-term support |
| Filament | 3.x | - | 8.1+ | Latest stable |
| LlamaIndex | 0.9.x | 3.8+ | - | Active development |
| ChromaDB | 0.4.x | 3.8+ | - | Stable |
| FastAPI | 0.108+ | 3.7+ | - | Async support |
| MySQL | 8.0+ | - | - | Or MariaDB 10.6+ |
| SQLite | 3.35+ | Built-in | - | Included with Python |

---

## Licenses

All selected technologies are open-source with permissive licenses:

- **Python, PHP**: PSF License, PHP License (open)
- **Laravel, Filament**: MIT License
- **LlamaIndex, ChromaDB**: MIT License
- **FastAPI**: MIT License
- **Playwright**: Apache 2.0
- **MySQL**: GPL (Community Edition)

**Commercial APIs** (pay-per-use):
- OpenAI API: Usage-based pricing
- Anthropic API: Usage-based pricing
- OpenRouter: Free tier + paid models

---

**Status**: ✅ Technology Stack Complete
**Next Document**: [12_LLAMAINDEX_INTEGRATION.md](./12_LLAMAINDEX_INTEGRATION.md) - Deep dive on LlamaIndex usage
