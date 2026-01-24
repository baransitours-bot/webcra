# Build Methodology

## Document Purpose

This document provides the complete, step-by-step methodology for building the Immigration AI Assistant System. It includes phase breakdown, daily tasks, acceptance criteria, and testing strategies.

---

## Build Philosophy

### Core Principles

1. **Build in Order**: Data Pool → RAG → System (dependencies flow correctly)
2. **Test Continuously**: Test each tool as it's built, don't wait until end
3. **Iterate Quickly**: Build minimum viable version, test, refine
4. **Document as You Go**: Update docs when code changes
5. **Start Simple**: Basic implementation first, optimize later

### Success Metrics

**Each phase must meet these criteria before moving to next**:
- ✅ All tests passing
- ✅ Core functionality working end-to-end
- ✅ Documentation updated
- ✅ Acceptance criteria met

---

## Overall Timeline

```
┌─────────────────────────────────────────────────────────────┐
│                    10-WEEK BUILD PLAN                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Weeks 1-2: COMPONENT 1 - Data Pool                         │
│  │                                                           │
│  ├─ Week 1: Tools (Crawler, Classifier, Parser)             │
│  │           Database setup, basic data models              │
│  │                                                           │
│  └─ Week 2: Data Pool Component integration                 │
│             Initial data collection (5 countries)           │
│             Validation and testing                          │
│                                                              │
│  Weeks 3-5: COMPONENT 2 - RAG Component                     │
│  │                                                           │
│  ├─ Week 3: LlamaIndex setup, indexing pipeline             │
│  │           Embedder and Indexer tools                     │
│  │                                                           │
│  ├─ Week 4: Retriever and LLM tools                         │
│  │           Query engine and answer generation             │
│  │                                                           │
│  └─ Week 5: FastAPI REST API                                │
│             Testing and optimization                        │
│             Integration with Data Pool                      │
│                                                              │
│  Weeks 6-9: COMPONENT 3 - System Component                  │
│  │                                                           │
│  ├─ Week 6: FilamentPHP setup, database schema              │
│  │           Client and Case resources                      │
│  │                                                           │
│  ├─ Week 7: Document management                             │
│  │           Template and question bank systems             │
│  │                                                           │
│  ├─ Week 8: RAG integration (AI assistant interface)        │
│  │           Answer generation workflow                     │
│  │                                                           │
│  └─ Week 9: Notifications, permissions, polish              │
│             End-to-end workflow testing                     │
│                                                              │
│  Week 10: PRODUCTION PREPARATION                            │
│  │                                                           │
│  ├─ Integration testing (all components)                    │
│  ├─ Performance optimization                                │
│  ├─ Deployment setup (Docker)                               │
│  ├─ Staff training materials                                │
│  └─ Production deployment                                   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Phase 1: Data Pool Component (Weeks 1-2)

### Objective
Build tools and component for collecting, classifying, and storing immigration data from government websites.

### Week 1: Tools Development

#### Day 1: Project Setup

**Tasks**:
1. **Repository Setup**:
```bash
mkdir immigration-system
cd immigration-system
git init

mkdir -p components/data_pool
mkdir -p tools/{crawler,classifier,parser,validator}
mkdir -p shared
mkdir -p tests
```

2. **Create Project Structure**:
```
components/data_pool/
├── __init__.py
├── service.py         # Data Pool Component
├── repository.py      # Database access
├── config.yaml        # Configuration
└── requirements.txt   # Dependencies

tools/
├── crawler/
│   ├── __init__.py
│   └── tool.py        # Crawler Tool
├── classifier/
│   ├── __init__.py
│   └── tool.py        # Classifier Tool
├── parser/
│   ├── __init__.py
│   └── tool.py        # Parser Tool
└── validator/
    ├── __init__.py
    └── tool.py        # Validator Tool

shared/
├── __init__.py
├── models.py          # Data models (Visa, GeneralContent, etc.)
├── database.py        # Database class
└── config.py          # Shared config utilities
```

3. **Setup Python Environment**:
```bash
python3 -m venv venv
source venv/bin/activate
pip install playwright requests beautifulsoup4 pyyaml python-dotenv pytest
playwright install chromium
```

4. **Create .env File**:
```bash
# .env
OPENAI_API_KEY=sk-...
OPENROUTER_API_KEY=sk-or-v1-...
LLM_PROVIDER=openrouter  # or openai
```

**Acceptance Criteria**:
- ✅ Git repository initialized
- ✅ Directory structure created
- ✅ Virtual environment working
- ✅ Playwright browsers installed

**Testing**: Run `python --version`, `playwright --version`

---

#### Day 2: Data Models

**File**: `shared/models.py`

**Tasks**:
```python
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
from datetime import datetime

@dataclass
class CrawledPage:
    """Raw HTML from government website"""
    url: str
    html_content: str
    title: str
    country: str
    depth: int
    timestamp: datetime
    version: int = 1
    is_latest: bool = True

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_db_row(cls, row: dict) -> 'CrawledPage':
        return cls(**row)


@dataclass
class Visa:
    """Structured visa program data"""
    country: str
    visa_type: str
    category: str  # Work, Study, Family, Visit
    requirements: Dict
    fees: str
    processing_time: str
    documents: List[str]
    source_urls: List[str]
    summary: str = ""
    key_points: List[str] = None
    version: int = 1
    is_latest: bool = True

    def to_dict(self) -> dict:
        return asdict(self)

    def to_llm_context(self) -> str:
        """Format for LLM consumption"""
        return f"""
Visa: {self.visa_type} ({self.country})
Category: {self.category}
Requirements: {self.requirements}
Fees: {self.fees}
Processing Time: {self.processing_time}
Documents Required: {', '.join(self.documents)}

Summary: {self.summary}

Key Points:
{chr(10).join('- ' + point for point in (self.key_points or []))}

Source: {self.source_urls[0] if self.source_urls else 'N/A'}
"""

    @classmethod
    def from_db_row(cls, row: dict) -> 'Visa':
        import json
        return cls(
            country=row['country'],
            visa_type=row['visa_type'],
            category=row['category'],
            requirements=json.loads(row['requirements']) if isinstance(row['requirements'], str) else row['requirements'],
            fees=row['fees'],
            processing_time=row['processing_time'],
            documents=json.loads(row['documents']) if isinstance(row['documents'], str) else row['documents'],
            source_urls=json.loads(row['source_urls']) if isinstance(row['source_urls'], str) else row['source_urls'],
            summary=row.get('summary', ''),
            key_points=json.loads(row['key_points']) if row.get('key_points') and isinstance(row['key_points'], str) else row.get('key_points'),
            version=row.get('version', 1),
            is_latest=row.get('is_latest', True)
        )


@dataclass
class GeneralContent:
    """Non-visa immigration information"""
    country: str
    category: str  # Employment, Healthcare, Benefits, Education
    title: str
    summary: str
    key_points: List[str]
    source_urls: List[str]
    content_text: str = ""
    version: int = 1
    is_latest: bool = True

    def to_dict(self) -> dict:
        return asdict(self)

    def to_llm_context(self) -> str:
        """Format for LLM consumption"""
        return f"""
{self.title} ({self.country})
Category: {self.category}

Summary: {self.summary}

Key Points:
{chr(10).join('- ' + point for point in self.key_points)}

Source: {self.source_urls[0] if self.source_urls else 'N/A'}
"""

    @classmethod
    def from_db_row(cls, row: dict) -> 'GeneralContent':
        import json
        return cls(
            country=row['country'],
            category=row['category'],
            title=row['title'],
            summary=row['summary'],
            key_points=json.loads(row['key_points']) if isinstance(row['key_points'], str) else row['key_points'],
            source_urls=json.loads(row['source_urls']) if isinstance(row['source_urls'], str) else row['source_urls'],
            content_text=row.get('content_text', ''),
            version=row.get('version', 1),
            is_latest=row.get('is_latest', True)
        )
```

**Acceptance Criteria**:
- ✅ All models defined with type hints
- ✅ `to_dict()` and `from_db_row()` methods working
- ✅ `to_llm_context()` methods format nicely

**Testing**:
```python
# tests/test_models.py
def test_visa_model():
    visa = Visa(
        country="Canada",
        visa_type="Skilled Worker",
        category="Work",
        requirements={"age_min": 18, "age_max": 45},
        fees="$850",
        processing_time="6-12 months",
        documents=["Passport", "Degree"],
        source_urls=["https://canada.ca/visa"]
    )

    assert visa.country == "Canada"
    assert visa.to_dict()['country'] == "Canada"

    llm_text = visa.to_llm_context()
    assert "Skilled Worker" in llm_text
    assert "Canada" in llm_text

pytest tests/test_models.py
```

---

#### Day 3: Database Layer

**File**: `shared/database.py`

**Tasks**:
```python
import sqlite3
import json
from typing import List, Optional
from shared.models import Visa, GeneralContent, CrawledPage
from datetime import datetime

class Database:
    def __init__(self, db_path: str = "data/immigration.db"):
        self.db_path = db_path
        self._ensure_tables()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _ensure_tables(self):
        """Create tables if they don't exist"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Crawled pages table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS crawled_pages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            html_content TEXT,
            title TEXT,
            country TEXT,
            depth INTEGER,
            timestamp DATETIME,
            version INTEGER DEFAULT 1,
            is_latest BOOLEAN DEFAULT 1
        )
        """)

        # Visas table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS visas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country TEXT NOT NULL,
            visa_type TEXT NOT NULL,
            category TEXT,
            requirements TEXT,  -- JSON
            fees TEXT,
            processing_time TEXT,
            documents TEXT,  -- JSON array
            source_urls TEXT,  -- JSON array
            summary TEXT,
            key_points TEXT,  -- JSON array
            version INTEGER DEFAULT 1,
            is_latest BOOLEAN DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # General content table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS general_content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country TEXT NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            summary TEXT,
            key_points TEXT,  -- JSON array
            source_urls TEXT,  -- JSON array
            content_text TEXT,
            version INTEGER DEFAULT 1,
            is_latest BOOLEAN DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)

        conn.commit()
        conn.close()

    def save_crawled_page(self, page: CrawledPage) -> int:
        """Save crawled page, returns ID"""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO crawled_pages (url, html_content, title, country, depth, timestamp, version, is_latest)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            page.url,
            page.html_content,
            page.title,
            page.country,
            page.depth,
            page.timestamp,
            page.version,
            page.is_latest
        ))

        page_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return page_id

    def save_visa(self, visa: Visa) -> int:
        """Save visa, returns ID"""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO visas (
            country, visa_type, category, requirements, fees, processing_time,
            documents, source_urls, summary, key_points, version, is_latest
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            visa.country,
            visa.visa_type,
            visa.category,
            json.dumps(visa.requirements),
            visa.fees,
            visa.processing_time,
            json.dumps(visa.documents),
            json.dumps(visa.source_urls),
            visa.summary,
            json.dumps(visa.key_points) if visa.key_points else None,
            visa.version,
            visa.is_latest
        ))

        visa_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return visa_id

    def get_visas(self, country: Optional[str] = None, is_latest: bool = True) -> List[Visa]:
        """Get all visas, optionally filtered by country"""
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = "SELECT * FROM visas WHERE is_latest = ?"
        params = [1 if is_latest else 0]

        if country:
            query += " AND country = ?"
            params.append(country)

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        return [Visa.from_db_row(dict(row)) for row in rows]

    def save_general_content(self, content: GeneralContent) -> int:
        """Save general content, returns ID"""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO general_content (
            country, category, title, summary, key_points, source_urls, content_text, version, is_latest
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            content.country,
            content.category,
            content.title,
            content.summary,
            json.dumps(content.key_points),
            json.dumps(content.source_urls),
            content.content_text,
            content.version,
            content.is_latest
        ))

        content_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return content_id

    def get_general_content(self, country: Optional[str] = None, is_latest: bool = True) -> List[GeneralContent]:
        """Get all general content, optionally filtered by country"""
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = "SELECT * FROM general_content WHERE is_latest = ?"
        params = [1 if is_latest else 0]

        if country:
            query += " AND country = ?"
            params.append(country)

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        return [GeneralContent.from_db_row(dict(row)) for row in rows]
```

**Acceptance Criteria**:
- ✅ Tables created automatically
- ✅ Can save and retrieve Visa objects
- ✅ Can save and retrieve GeneralContent objects
- ✅ Can save and retrieve CrawledPage objects

**Testing**:
```python
# tests/test_database.py
def test_save_and_retrieve_visa():
    db = Database("test.db")

    visa = Visa(
        country="Canada",
        visa_type="Test Visa",
        category="Work",
        requirements={"age_min": 18},
        fees="$100",
        processing_time="1 month",
        documents=["Passport"],
        source_urls=["http://test.com"]
    )

    visa_id = db.save_visa(visa)
    assert visa_id > 0

    retrieved = db.get_visas(country="Canada")
    assert len(retrieved) == 1
    assert retrieved[0].visa_type == "Test Visa"

pytest tests/test_database.py
```

---

#### Day 4: Crawler Tool

**File**: `tools/crawler/tool.py`

**Tasks**:
```python
from playwright.sync_api import sync_playwright, Page
from typing import List, Set
from urllib.parse import urljoin, urlparse
from shared.models import CrawledPage
from datetime import datetime
import time

class CrawlerTool:
    """
    Stateless web crawler using Playwright browser automation
    """

    def __init__(self, headless: bool = True):
        self.headless = headless

    def crawl(
        self,
        start_url: str,
        country: str,
        max_pages: int = 100,
        max_depth: int = 3
    ) -> List[CrawledPage]:
        """
        Crawl starting from start_url up to max_pages

        Returns: List of CrawledPage objects
        """
        visited: Set[str] = set()
        to_visit: List[tuple] = [(start_url, 0)]  # (url, depth)
        crawled_pages: List[CrawledPage] = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            page = browser.new_page()

            while to_visit and len(crawled_pages) < max_pages:
                url, depth = to_visit.pop(0)

                if url in visited or depth > max_depth:
                    continue

                try:
                    print(f"Crawling ({len(crawled_pages)+1}/{max_pages}): {url}")

                    page.goto(url, wait_until="networkidle", timeout=30000)
                    time.sleep(1)  # Let JavaScript execute

                    # Extract content
                    html_content = page.content()
                    title = page.title()

                    # Save crawled page
                    crawled_page = CrawledPage(
                        url=url,
                        html_content=html_content,
                        title=title,
                        country=country,
                        depth=depth,
                        timestamp=datetime.now()
                    )
                    crawled_pages.append(crawled_page)
                    visited.add(url)

                    # Extract links (only from same domain)
                    if depth < max_depth:
                        links = page.eval_on_selector_all(
                            "a[href]",
                            "elements => elements.map(e => e.href)"
                        )

                        for link in links:
                            absolute_url = urljoin(url, link)

                            # Only follow links from same domain
                            if self._same_domain(start_url, absolute_url):
                                if absolute_url not in visited:
                                    to_visit.append((absolute_url, depth + 1))

                except Exception as e:
                    print(f"Error crawling {url}: {e}")
                    continue

            browser.close()

        return crawled_pages

    def _same_domain(self, url1: str, url2: str) -> bool:
        """Check if two URLs are from the same domain"""
        return urlparse(url1).netloc == urlparse(url2).netloc
```

**Acceptance Criteria**:
- ✅ Can crawl a single page
- ✅ Can follow links up to max_depth
- ✅ Respects max_pages limit
- ✅ Only follows links from same domain
- ✅ Returns List[CrawledPage]

**Testing**:
```python
# tests/test_crawler.py
def test_crawler_tool():
    crawler = CrawlerTool(headless=True)

    pages = crawler.crawl(
        start_url="https://example.com",
        country="Test",
        max_pages=5,
        max_depth=1
    )

    assert len(pages) > 0
    assert pages[0].url == "https://example.com"
    assert "Example Domain" in pages[0].title

pytest tests/test_crawler.py
```

---

#### Day 5: Classifier Tool

**File**: `tools/classifier/tool.py`

**Tasks**:
```python
import openai
import os
from typing import Union, Optional
from shared.models import Visa, GeneralContent
import json

class ClassifierTool:
    """
    Stateless LLM-based content classifier
    Extracts structured data from HTML
    """

    def __init__(self):
        # Load API key from environment
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment")

        openai.api_key = self.api_key
        self.model = "gpt-3.5-turbo"  # Use cheap model for classification

    def extract(
        self,
        html_content: str,
        country: str,
        extract_type: str = "auto"  # "visa", "general", or "auto"
    ) -> Optional[Union[Visa, GeneralContent]]:
        """
        Extract structured data from HTML

        Returns: Visa or GeneralContent object, or None if not relevant
        """

        # Clean HTML (basic - just extract text)
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html_content, 'html.parser')
        text = soup.get_text(separator='\n', strip=True)

        # Limit to first 4000 characters (LLM context limit)
        text = text[:4000]

        # Determine what to extract
        if extract_type == "auto":
            extract_type = self._classify_content_type(text)

        if extract_type == "visa":
            return self._extract_visa(text, country)
        elif extract_type == "general":
            return self._extract_general_content(text, country)
        else:
            return None

    def _classify_content_type(self, text: str) -> str:
        """Determine if content is about visa program or general immigration info"""

        prompt = f"""
Classify the following text as either "visa" (specific visa program) or "general" (general immigration information like employment services, healthcare, benefits) or "irrelevant".

Text:
{text[:500]}

Classification (reply with only: visa, general, or irrelevant):
"""

        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=10
        )

        classification = response.choices[0].message.content.strip().lower()
        return classification if classification in ["visa", "general"] else "irrelevant"

    def _extract_visa(self, text: str, country: str) -> Optional[Visa]:
        """Extract structured visa data"""

        prompt = f"""
Extract visa program information from the following text and return as JSON.

Required fields:
- visa_type: Name of the visa program
- category: One of: Work, Study, Family, Visit, Permanent Residence
- requirements: Object with fields like age_min, age_max, education, experience_years, etc.
- fees: Application fees as string
- processing_time: Expected processing duration
- documents: Array of required documents
- summary: 2-3 sentence summary
- key_points: Array of 3-5 important points

Text:
{text}

JSON (if no visa program found, return {{"no_visa": true}}):
"""

        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=1000
        )

        try:
            data = json.loads(response.choices[0].message.content)

            if "no_visa" in data:
                return None

            return Visa(
                country=country,
                visa_type=data.get("visa_type", "Unknown"),
                category=data.get("category", "Other"),
                requirements=data.get("requirements", {}),
                fees=data.get("fees", "Unknown"),
                processing_time=data.get("processing_time", "Unknown"),
                documents=data.get("documents", []),
                source_urls=[],  # Will be filled by caller
                summary=data.get("summary", ""),
                key_points=data.get("key_points", [])
            )
        except Exception as e:
            print(f"Error parsing LLM response: {e}")
            return None

    def _extract_general_content(self, text: str, country: str) -> Optional[GeneralContent]:
        """Extract general immigration information"""

        prompt = f"""
Extract general immigration information from the following text and return as JSON.

Required fields:
- category: One of: Employment, Healthcare, Benefits, Education, Housing
- title: Title of the information/service
- summary: 2-3 sentence summary
- key_points: Array of 3-5 important points

Text:
{text}

JSON (if no relevant information, return {{"no_content": true}}):
"""

        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=800
        )

        try:
            data = json.loads(response.choices[0].message.content)

            if "no_content" in data:
                return None

            return GeneralContent(
                country=country,
                category=data.get("category", "Other"),
                title=data.get("title", "Unnamed"),
                summary=data.get("summary", ""),
                key_points=data.get("key_points", []),
                source_urls=[],  # Will be filled by caller
                content_text=text[:2000]  # Store excerpt
            )
        except Exception as e:
            print(f"Error parsing LLM response: {e}")
            return None
```

**Acceptance Criteria**:
- ✅ Can classify content type (visa vs general vs irrelevant)
- ✅ Can extract Visa from HTML
- ✅ Can extract GeneralContent from HTML
- ✅ Returns None for irrelevant content
- ✅ Handles LLM errors gracefully

**Testing**:
```python
# tests/test_classifier.py
def test_classifier_visa_extraction():
    classifier = ClassifierTool()

    sample_html = """
    <html>
    <body>
    <h1>Skilled Worker Visa</h1>
    <p>The Skilled Worker visa allows you to come to the UK to work in an eligible job with an approved employer.</p>
    <p>Age: 18+</p>
    <p>Fee: £625</p>
    <p>Processing: 3 weeks</p>
    </body>
    </html>
    """

    result = classifier.extract(sample_html, country="UK", extract_type="visa")

    assert result is not None
    assert isinstance(result, Visa)
    assert "Skilled Worker" in result.visa_type
    assert result.country == "UK"

pytest tests/test_classifier.py
```

---

### Week 2: Data Pool Component Integration

#### Day 6-7: Data Pool Component

**File**: `components/data_pool/service.py`

**Tasks**: Create Data Pool Component that orchestrates tools

**File**: `components/data_pool/repository.py`

**Tasks**: Create repository layer

**Implementation**: See architecture document for details

**Acceptance Criteria**:
- ✅ Can trigger crawl for a country
- ✅ Automatically classifies crawled pages
- ✅ Saves structured data to database
- ✅ Provides summary of results

#### Day 8-9: Initial Data Collection

**Tasks**:
1. **Crawl 5 Countries**:
```bash
python -m components.data_pool.service crawl --country canada --max-pages 50
python -m components.data_pool.service crawl --country australia --max-pages 50
python -m components.data_pool.service crawl --country uk --max-pages 50
python -m components.data_pool.service crawl --country uae --max-pages 50
python -m components.data_pool.service crawl --country germany --max-pages 50
```

2. **Validate Data Quality**:
- Check database: Should have 200-250 crawled pages
- Check visas extracted: Should have 40-60 visas
- Check general content: Should have 20-30 items

3. **Manual Review**:
- Review sample of extracted visas for accuracy
- Flag any major issues
- Document any patterns that need schema adjustments

**Acceptance Criteria**:
- ✅ 200+ crawled pages in database
- ✅ 40+ visas extracted
- ✅ 90%+ extraction accuracy (manual review)
- ✅ Data quality acceptable for next phase

#### Day 10: Testing & Documentation

**Tasks**:
1. **Write Integration Tests**
2. **Update Documentation**
3. **Create Data Collection SOP** (Standard Operating Procedure)

**Phase 1 Complete**: ✅

---

## Phase 2: RAG Component (Weeks 3-5)

### Week 3: LlamaIndex Setup & Indexing

#### Day 11: LlamaIndex Installation & Setup

**Tasks**:
```bash
cd components/rag
pip install llama-index llama-index-llms-openai llama-index-embeddings-openai chromadb
```

**Create Structure**:
```
components/rag/
├── __init__.py
├── service.py          # RAG Component
├── indexer.py          # Indexing logic
├── retriever.py        # Retrieval logic
├── config.yaml
└── requirements.txt

tools/
├── embedder/
│   └── tool.py
├── indexer/
│   └── tool.py
├── retriever/
│   └── tool.py
└── llm/
    └── tool.py
```

**Acceptance Criteria**:
- ✅ LlamaIndex installed
- ✅ Can import and initialize
- ✅ ChromaDB working

#### Day 12-14: Indexing Pipeline

**Implementation**: Index all data from Data Pool into LlamaIndex

**Key Code**:
```python
from llama_index.core import VectorStoreIndex, Document
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.openai import OpenAIEmbedding
import chromadb

# Setup
chroma_client = chromadb.PersistentClient(path="./chroma_db")
chroma_collection = chroma_client.get_or_create_collection("immigration")
vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
embed_model = OpenAIEmbedding()

# Load data from Data Pool
from shared.database import Database
db = Database()
visas = db.get_visas()
general = db.get_general_content()

# Convert to LlamaIndex documents
documents = []
for visa in visas:
    doc = Document(
        text=visa.to_llm_context(),
        metadata={
            "type": "visa",
            "country": visa.country,
            "visa_type": visa.visa_type,
            "category": visa.category,
            "id": visa.id
        }
    )
    documents.append(doc)

for content in general:
    doc = Document(
        text=content.to_llm_context(),
        metadata={
            "type": "general",
            "country": content.country,
            "category": content.category,
            "id": content.id
        }
    )
    documents.append(doc)

# Create index
index = VectorStoreIndex.from_documents(
    documents,
    vector_store=vector_store,
    embed_model=embed_model
)
```

**Acceptance Criteria**:
- ✅ All visas indexed
- ✅ All general content indexed
- ✅ Can query index
- ✅ Vector DB persists data

### Week 4: Query Engine & Answer Generation

#### Day 15-17: Retrieval & LLM Tools

**Implementation**: Build retrieval and LLM wrapper tools

**Key Features**:
- Semantic search
- Hybrid search (vector + keyword)
- Result ranking
- Answer generation with sources

**Acceptance Criteria**:
- ✅ Can retrieve relevant documents for query
- ✅ Can generate natural language answers
- ✅ Always includes sources
- ✅ Handles edge cases (no results, ambiguous queries)

#### Day 18-19: Matcher Tool (Eligibility Scoring)

**Implementation**: Build tool to score client eligibility against visa requirements

**Acceptance Criteria**:
- ✅ Calculates eligibility score (0-100%)
- ✅ Explains which requirements met/not met
- ✅ Works with LLM for nuanced scoring

### Week 5: FastAPI & Integration

#### Day 20-22: REST API Development

**Implementation**: Build FastAPI endpoints

**Endpoints**:
- POST /api/answer
- POST /api/eligibility
- GET /api/visas/search
- POST /api/index/refresh

**Acceptance Criteria**:
- ✅ All endpoints working
- ✅ Auto-generated Swagger docs
- ✅ Request validation
- ✅ Error handling

#### Day 23-24: Testing & Optimization

**Tasks**:
- Load testing
- Optimize retrieval
- Implement caching
- Error handling

**Phase 2 Complete**: ✅

---

## Phase 3: System Component (Weeks 6-9)

### Week 6: FilamentPHP Setup

#### Day 25-26: Laravel & Filament Installation

**Tasks**:
```bash
cd components/system
composer create-project laravel/laravel .
composer require filament/filament:"^3.0"
php artisan filament:install --panels
php artisan migrate
```

#### Day 27-30: Client & Case Resources

**Implementation**: Build Filament resources for Clients and Cases

**Acceptance Criteria**:
- ✅ Can create, edit, list, delete clients
- ✅ Can create, edit, list, delete cases
- ✅ Beautiful UI working
- ✅ Filters and search working

### Weeks 7-8: Document Management, Templates, RAG Integration

_(Detailed day-by-day tasks similar to above)_

### Week 9: Notifications, Permissions, Polish

_(Detailed day-by-day tasks)_

---

## Week 10: Production Preparation

### Integration Testing
- Test full workflow: Client → Case → AI Generation → Export
- Load testing
- Security testing

### Deployment
- Docker setup
- Environment configuration
- Database migrations
- Monitoring setup

### Training
- Staff training materials
- User guide
- Video tutorials

**Project Complete**: ✅

---

**Status**: ✅ Build Methodology Complete
**Next**: Begin implementation following this methodology
