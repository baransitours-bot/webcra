# Decision Log

## Document Purpose

This document records all major architectural and technical decisions made during the planning and development of the Immigration AI Assistant System. Each decision includes context, alternatives considered, rationale, and consequences.

**Format**: Decision Record Template
```
## Decision: [Title]
- **Date**: YYYY-MM-DD
- **Status**: ✅ Accepted | ⚠️ Proposed | ❌ Rejected | 🔄 Superseded
- **Context**: Why this decision was needed
- **Decision**: What was decided
- **Alternatives Considered**: Other options
- **Rationale**: Why this choice
- **Consequences**: Impact (positive and negative)
- **Related Decisions**: Links to related decisions
```

---

## ADR-001: Use Component-Tool Pattern Instead of Monolithic Services

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
Initial architecture had isolated services (Crawler Service, Classifier Service, Matcher Service, Assistant Service). Each service contained similar logic but couldn't share code effectively. Need for better code reuse and clearer separation of concerns.

### Decision
Adopt Component-Tool pattern:
- **Components**: High-level orchestrators for specific use cases (Data Pool, RAG, System)
- **Tools**: Reusable, stateless functions (Crawler Tool, Classifier Tool, etc.)
- Components use multiple tools; tools can be used by multiple components

### Alternatives Considered
1. **Keep Service-Based Architecture**
   - Pros: Familiar pattern, each service independent
   - Cons: Code duplication, tight coupling, hard to reuse

2. **Microservices with Shared Libraries**
   - Pros: Modern, scalable
   - Cons: Too complex for initial scale, deployment overhead

3. **Monolith (Single Codebase)**
   - Pros: Simple deployment
   - Cons: Becomes unmaintainable as grows

### Rationale
- **Reusability**: Classifier Tool used by Data Pool and RAG components
- **Testability**: Tools are stateless, easy to unit test
- **Maintainability**: Change tool implementation without touching components
- **Clarity**: Clear distinction between business logic (components) and functions (tools)
- **Scalability**: Can extract tools to separate services later if needed

### Consequences
**Positive**:
- ✅ Reduced code duplication
- ✅ Easier testing
- ✅ Clear architecture (easy for new developers to understand)
- ✅ Can refactor tools independently

**Negative**:
- ⚠️ Need to document pattern clearly (learning curve)
- ⚠️ Requires discipline to maintain separation

**Related Decisions**: ADR-002 (Stateless Engines)

---

## ADR-002: Tools Must Be Stateless (Engine Pattern)

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
Need to decide whether tools should maintain state (e.g., remember previous calls) or be stateless. Stateful tools are complex but flexible. Stateless tools are simple but require external storage.

### Decision
All tools MUST be stateless. State lives in databases, not in tools.

**Pattern**: Tool = Engine (burns fuel → produces power, no memory)
```python
# Stateless
result = crawler_tool.crawl(url)  # Input → Output
# Tool saves to database and forgets

# NOT stateful
crawler_tool.remember_this(data)  # ❌ NO
crawler_tool.get_previous_result()  # ❌ NO
```

### Alternatives Considered
1. **Stateful Tools**
   - Pros: Can optimize with caching, more flexible
   - Cons: Hard to test, can't run in parallel, complex

2. **Hybrid (Some Stateful, Some Stateless)**
   - Pros: Best of both
   - Cons: Confusing, inconsistent

### Rationale
- **Predictability**: Same input always produces same output
- **Parallelism**: Can run multiple tool instances simultaneously (no shared state)
- **Testability**: No need to set up state before tests
- **Simplicity**: Easier to reason about
- **Scalability**: Can scale horizontally (multiple servers, no session management)

### Consequences
**Positive**:
- ✅ Easy to test (pure functions)
- ✅ No race conditions
- ✅ Can run in parallel
- ✅ Simple mental model

**Negative**:
- ⚠️ Must always pass all needed data as parameters
- ⚠️ No optimization via in-memory caching (must use database or external cache)

**Related Decisions**: ADR-001 (Component-Tool Pattern)

---

## ADR-003: Use LlamaIndex for RAG Component

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
Need a RAG (Retrieval-Augmented Generation) system that can:
- Automatically search across all vectors without manual collection specification
- Support tool/function calling (LLM can call external APIs)
- Provide production-ready indexing and embedding
- Work with multiple LLM providers

User tested Open WebUI and found critical limitation: requires explicit file/collection ID in every request, can't automatically search all knowledge.

### Decision
Use **LlamaIndex** as the RAG framework for Component 2.

### Alternatives Considered

1. **Open WebUI / LibreChat**
   - **Tested**: Yes, user installed and tested API
   - **Pros**: Beautiful UI, ready-to-use
   - **Cons**: ❌ **Critical limitation** - requires `"files": [{"id": "collection-123"}]` in every request
   - **Why Rejected**: Cannot do automatic "search everything" queries. User would need to specify which collections to search, defeating the purpose.

2. **LangChain**
   - **Pros**: Popular, lots of integrations
   - **Cons**: More complex than needed, less focused on RAG specifically
   - **Why Not Chosen**: LlamaIndex is more purpose-built for RAG

3. **Haystack**
   - **Pros**: Production-grade, enterprise-focused
   - **Cons**: Heavier, more complex setup
   - **Why Not Chosen**: Overkill for current scale

4. **Build Custom RAG from Scratch**
   - **Pros**: Total control
   - **Cons**: 5+ weeks development time, reinventing wheel
   - **Why Not Chosen**: LlamaIndex provides 80% of what we need out-of-the-box

5. **Flowise / Dify.AI**
   - **Pros**: Visual flow builders
   - **Cons**: Less control, may have same limitations as Open WebUI
   - **Why Not Chosen**: Need programmatic control from FilamentPHP

### Rationale
- ✅ **Automatic Vector Search**: Can query across all data without specifying collections
- ✅ **Tool Support**: Built-in function calling (LLM can call Python functions)
- ✅ **Flexible Retrieval**: Supports vector, keyword, hybrid search
- ✅ **LLM Agnostic**: Works with OpenAI, Anthropic, local models
- ✅ **Production Ready**: Battle-tested, used by many companies
- ✅ **Active Development**: Strong community, frequent updates
- ✅ **Saves Time**: 5.5 weeks saved vs building custom

### Consequences
**Positive**:
- ✅ 80% complexity reduction vs custom build
- ✅ Production-ready RAG in 1 week instead of 5+ weeks
- ✅ Proven architecture
- ✅ Can still build custom tools and integrate

**Negative**:
- ⚠️ Tied to LlamaIndex framework (but can migrate if needed)
- ⚠️ Must learn LlamaIndex API

**Cost Savings**:
- Development time: 5.5 weeks saved = $20K-30K saved (if outsourced)
- API costs: Same (still using OpenAI/Claude)

**Related Decisions**: ADR-011 (Why Not Open WebUI)

---

## ADR-004: Use Hybrid Tech Stack (Python + PHP) Instead of Single Language

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
Need to choose technology for all three components. Options: all Python, all PHP, or hybrid.

### Decision
Use **hybrid stack**:
- **Python**: Data Pool + RAG Component (Components 1 & 2)
- **PHP (Laravel + Filament)**: System Component (Component 3)

### Alternatives Considered

1. **All Python (Django/Streamlit)**
   - **Pros**: Single language, consistent tooling
   - **Cons**:
     - ❌ Python admin panels (Django Admin, Streamlit) less polished than FilamentPHP
     - ❌ Django takes longer to build business UI
     - ❌ Streamlit not suitable for multi-user production apps

2. **All PHP**
   - **Pros**: Single language, Laravel ecosystem strong
   - **Cons**:
     - ❌ PHP weak for AI/ML (LlamaIndex, OpenAI SDK better in Python)
     - ❌ PHP web scraping libraries inferior to Python (Playwright, BeautifulSoup)
     - ❌ PHP data processing weaker than Python (no Pandas equivalent)

3. **All Node.js (TypeScript)**
   - **Pros**: Modern, async-friendly
   - **Cons**:
     - ❌ AI/ML ecosystem much weaker than Python
     - ❌ Admin panels (AdminJS) not as mature as Filament

### Rationale
**Use the best tool for each job**:
- **Python excels at**:
  - Web scraping (Playwright, BeautifulSoup)
  - Data processing (Pandas, numpy)
  - AI/ML operations (LlamaIndex, OpenAI SDK, transformers)
  - Scientific computing

- **PHP excels at**:
  - Web applications with database CRUD
  - Admin panels (FilamentPHP is unmatched)
  - User authentication and permissions
  - Rapid development of business logic

**Communication**: REST APIs bridge the gap cleanly

### Consequences
**Positive**:
- ✅ Best technology for each task
- ✅ FilamentPHP saves weeks on UI development
- ✅ Python ecosystem perfect for AI/data
- ✅ Can hire specialists (Python data engineers, PHP web developers)

**Negative**:
- ⚠️ Two languages to maintain
- ⚠️ Need developers comfortable with both (or two developer types)
- ⚠️ Slightly more complex deployment

**Trade-off**: Complexity worth it for 10x faster development in each domain

**Related Decisions**: ADR-005 (FilamentPHP for UI)

---

## ADR-005: Use FilamentPHP for System UI Instead of Custom Admin or Streamlit

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
Need to build user interface for staff to manage clients, cases, documents. Options: custom build, Streamlit (Python), or FilamentPHP.

### Decision
Use **FilamentPHP 3** for all UI in System Component.

### Alternatives Considered

1. **Custom Laravel UI**
   - **Pros**: Total control
   - **Cons**: 3-4 months development time, need frontend developer
   - **Why Not**: FilamentPHP provides same result in weeks

2. **Streamlit (Python)**
   - **Pros**: Same language as other components, fast for prototypes
   - **Cons**:
     - ❌ Not designed for multi-user production apps
     - ❌ Limited authentication/permissions
     - ❌ No CRUD auto-generation
     - ❌ Less professional looking than FilamentPHP
   - **Why Not**: Great for demos, not for production business apps

3. **Django Admin**
   - **Pros**: Python ecosystem, mature
   - **Cons**:
     - Less modern UI than Filament
     - More code needed for complex forms
     - Less active development than Filament

4. **Laravel Nova**
   - **Pros**: Professional, Laravel official
   - **Cons**: Paid ($99/site/year), less features than Filament 3
   - **Why Not**: Filament is free and more feature-rich

### Rationale
FilamentPHP provides:
- ✅ **Auto-generated CRUD**: Define model, get create/edit/list/delete pages
- ✅ **Professional UI**: Modern, beautiful (Tailwind CSS)
- ✅ **Form Builder**: Complex forms in minutes
- ✅ **Table Builder**: Filters, search, sorting built-in
- ✅ **Authentication**: User login, roles, permissions
- ✅ **Rapid Development**: Features that take days in custom UI take hours in Filament

**Example**: Creating full client management (list, create, edit, delete, search, filters) takes ~30 minutes with Filament vs 2-3 days custom.

### Consequences
**Positive**:
- ✅ 90% time savings on UI development
- ✅ Professional appearance (clients impressed)
- ✅ Non-technical staff can use easily
- ✅ Active community, lots of plugins

**Negative**:
- ⚠️ Opinionated (must follow Filament patterns)
- ⚠️ Requires learning Filament (but well-documented)

**Time Savings**: 6-8 weeks of UI development → 1-2 weeks

**Related Decisions**: ADR-004 (Hybrid Stack)

---

## ADR-006: Use Browser Automation (Playwright) Instead of Simple HTTP Requests

**Date**: Earlier in project
**Status**: ✅ Accepted

### Context
Government immigration websites frequently block automated crawlers with 403 Forbidden errors. Simple HTTP requests (requests library) fail.

### Decision
Use **Playwright** browser automation as primary crawler, with simple HTTP as fallback for permissive sites.

### Alternatives Considered

1. **Requests + BeautifulSoup Only**
   - **Pros**: Fast (10x), simple
   - **Cons**: ❌ Blocked by bot detection (403 errors)
   - **Why Not**: Doesn't work for target sites

2. **Selenium**
   - **Pros**: Mature, widely used
   - **Cons**: Slower than Playwright, heavier
   - **Why Not**: Playwright is faster and more modern

3. **Puppeteer**
   - **Pros**: Fast, modern
   - **Cons**: Node.js only (we're using Python)
   - **Why Not**: Playwright is Python version of Puppeteer

4. **Scrapy**
   - **Pros**: Fast, scalable
   - **Cons**: Still gets blocked, no JavaScript execution
   - **Why Not**: Can't bypass bot detection

### Rationale
- ✅ Playwright acts like real browser (bypasses bot detection)
- ✅ Executes JavaScript (handles dynamic content)
- ✅ Python native (fits our stack)
- ✅ Headless mode (runs on servers without GUI)

### Consequences
**Positive**:
- ✅ Successfully crawls protected government sites
- ✅ Handles JavaScript-rendered content
- ✅ Reliable data collection

**Negative**:
- ⚠️ Slower than simple HTTP (2-3 seconds per page vs 0.2 seconds)
- ⚠️ Higher resource usage (RAM, CPU)
- ⚠️ Requires Chromium browser installation

**Solution**: Dual-mode crawler (browser for complex sites, HTTP for simple sites)

**Related Decisions**: ADR-001 (Crawler as Tool)

---

## ADR-007: Use SQLite for Data Pool, MySQL for System Component

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
Need database for two different use cases:
1. Data Pool: Store crawled pages and classified visas (read-heavy)
2. System: Store clients, cases, documents (read-write balanced, multi-user)

### Decision
- **Data Pool Component**: SQLite (`immigration.db`)
- **System Component**: MySQL

### Alternatives Considered

1. **SQLite for Everything**
   - **Pros**: Simple, zero config
   - **Cons**: Not ideal for concurrent writes (System Component needs this)
   - **Why Not**: FilamentPHP multi-user needs proper RDBMS

2. **MySQL for Everything**
   - **Pros**: Single database to manage
   - **Cons**: Overkill for Data Pool (no concurrent writes needed there)
   - **Why Not**: SQLite perfect for Data Pool's use case

3. **PostgreSQL**
   - **Pros**: Feature-rich, JSONB support
   - **Cons**: More complex than MySQL, Laravel defaults to MySQL
   - **Why Not**: MySQL simpler, more common in Laravel ecosystem

### Rationale
**SQLite for Data Pool**:
- ✅ Read-heavy workload (perfect for SQLite)
- ✅ Single process writes (crawler, classifier)
- ✅ Zero configuration
- ✅ Easy backups (copy file)
- ✅ Fast for Python data processing

**MySQL for System Component**:
- ✅ Multi-user writes (staff creating cases, uploading docs)
- ✅ Laravel standard
- ✅ Better for concurrent access
- ✅ Full ACID compliance
- ✅ FilamentPHP expects SQL database

### Consequences
**Positive**:
- ✅ Optimal database for each use case
- ✅ Data Pool can run standalone (just SQLite file)
- ✅ System Component gets proper RDBMS

**Negative**:
- ⚠️ Two databases to manage
- ⚠️ RAG Component needs to read from SQLite (cross-database)

**Solution**: RAG Component reads SQLite file directly (read-only, safe)

**Related Decisions**: ADR-003 (RAG Component)

---

## ADR-008: Use ChromaDB Initially, Qdrant for Production Scale

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
Need vector database for storing and searching embeddings. Options range from simple (ChromaDB) to enterprise (Pinecone, Weaviate).

### Decision
- **Development/Small Scale**: ChromaDB (< 100K vectors)
- **Production/Large Scale**: Qdrant (> 100K vectors)

### Alternatives Considered

1. **Pinecone**
   - **Pros**: Managed service, zero ops
   - **Cons**: Cloud-only, costs money (~$70/month minimum)
   - **Why Not**: Prefer self-hosted, cost-conscious

2. **Weaviate**
   - **Pros**: Feature-rich, graph-based
   - **Cons**: Complex setup, heavier
   - **Why Not**: Overkill for current needs

3. **FAISS (Facebook AI Similarity Search)**
   - **Pros**: Fast, widely used
   - **Cons**: Just a library (no database features), harder to use
   - **Why Not**: ChromaDB wraps FAISS and adds database features

4. **Milvus**
   - **Pros**: Enterprise-grade
   - **Cons**: Very heavy, complex deployment
   - **Why Not**: Too complex for current scale

### Rationale
**ChromaDB**:
- ✅ Python-native (import and use, like SQLite)
- ✅ Zero configuration
- ✅ Perfect for < 100K vectors
- ✅ Built-in metadata filtering
- ✅ Can run in-memory or persistent

**Qdrant** (when scaling):
- ✅ Better performance at scale
- ✅ Production-grade
- ✅ Still self-hosted (no cloud costs)
- ✅ Easy Docker deployment
- ✅ Has nice web UI

**Migration Path**: Easy to switch (both work with LlamaIndex)

### Consequences
**Positive**:
- ✅ Start simple (ChromaDB), scale later (Qdrant)
- ✅ No vendor lock-in (both open-source)
- ✅ Saves money (no Pinecone costs)

**Negative**:
- ⚠️ Need to migrate if exceeding 100K vectors
- ⚠️ ChromaDB slower than Qdrant at scale

**When to Migrate**: When queries take > 1 second or dataset > 100K vectors

**Related Decisions**: ADR-003 (LlamaIndex)

---

## ADR-009: Use REST APIs for Component Communication Instead of Message Queue

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
Components need to communicate (e.g., System calls RAG for answers). Options: REST APIs, message queues (RabbitMQ), gRPC.

### Decision
Use **REST APIs** (HTTP) for all component communication.

### Alternatives Considered

1. **Message Queue (RabbitMQ, Redis)**
   - **Pros**: Async, decoupled
   - **Cons**: More complex, need to run queue server
   - **Why Not**: Adds complexity, not needed for current scale

2. **gRPC**
   - **Pros**: Fast, efficient
   - **Cons**: More complex than REST, less debuggable
   - **Why Not**: REST is simpler and good enough

3. **Direct Database Access** (share database)
   - **Pros**: Fastest
   - **Cons**: ❌ Tight coupling, bad architecture
   - **Why Not**: Violates separation of concerns

### Rationale
REST APIs provide:
- ✅ **Simplicity**: Just HTTP requests (well-understood)
- ✅ **Debuggable**: Can test with Postman/curl
- ✅ **Language Agnostic**: PHP can call Python API easily
- ✅ **Stateless**: Each request independent
- ✅ **Scalable**: Can add load balancer later
- ✅ **Standard**: OpenAPI/Swagger documentation

For current use case:
- Queries are synchronous (staff waits for answer)
- Low latency needs (< 3 seconds)
- Not millions of requests

### Consequences
**Positive**:
- ✅ Simple to implement
- ✅ Easy to test and debug
- ✅ Well-documented patterns

**Negative**:
- ⚠️ Synchronous (if RAG API down, System Component can't get answers)
- ⚠️ Network latency (minimal on same server)

**Mitigation**: Health checks, error handling, retry logic

**When to Reconsider**: If async processing needed (e.g., batch eligibility checks for 1000 clients) → add message queue then

**Related Decisions**: ADR-010 (FastAPI for RAG API)

---

## ADR-010: Use FastAPI for RAG Component API Layer

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
RAG Component needs to expose REST API for System Component to call. Python options: Flask, Django REST, FastAPI.

### Decision
Use **FastAPI** for RAG Component API server.

### Alternatives Considered

1. **Flask**
   - **Pros**: Simple, widely used
   - **Cons**: Synchronous (blocking), no auto-docs, manual validation
   - **Why Not**: FastAPI is modern successor

2. **Django REST Framework**
   - **Pros**: Mature, feature-rich
   - **Cons**: Heavy (full Django needed), overkill for API-only
   - **Why Not**: Too heavy for just API

### Rationale
FastAPI provides:
- ✅ **Fast**: Async/await support (handle multiple requests efficiently)
- ✅ **Auto-Documentation**: Swagger UI auto-generated
- ✅ **Type Safety**: Pydantic validation (auto-validates requests)
- ✅ **Modern**: Built on Python 3.6+ type hints
- ✅ **Easy Testing**: Built-in test client

**Example**:
```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class QueryRequest(BaseModel):
    query: str
    client_id: int = None

@app.post("/api/answer")
async def answer(request: QueryRequest):
    # Auto-validates: query is string, client_id is int or null
    # Auto-documented in /docs
    return {"answer": "..."}
```

### Consequences
**Positive**:
- ✅ Faster than Flask (async)
- ✅ Less code (auto-validation)
- ✅ Great developer experience (auto-docs at /docs)

**Negative**:
- ⚠️ Newer than Flask (but mature now)

**Related Decisions**: ADR-009 (REST APIs)

---

## ADR-011: Rejected Open WebUI / LibreChat Due to Collection Specification Requirement

**Date**: 2025-12-20
**Status**: ❌ Rejected

### Context
User researched local RAG systems (Open WebUI, LibreChat) as potential centralized AI component. User installed Open WebUI and tested the API.

### Testing Results
User discovered critical limitation:

**Open WebUI API requires explicit file/collection ID**:
```python
# Every request must specify which collection to search
response = requests.post('http://localhost:3000/api/chat/completions', {
    'model': 'llama3',
    'messages': [...],
    'files': [{'type': 'collection', 'id': 'collection-name'}]  # ← REQUIRED
})
```

**Problem**: Cannot do automatic "search everything" query. System has 50+ collections (countries, visa types, general content). User questions don't map to predefined collections.

**Example Issue**:
- User: "Am I eligible for any visa?"
- System: ❓ Which collection to search? Canadian visas? Australian? Both? All 50?
- Can't automatically determine → requires manual collection selection → defeats purpose

### Decision
**Reject Open WebUI and LibreChat** as centralized AI component.

### Workarounds Considered

1. **Single Giant Collection**
   - Put all visas in one collection
   - Cons: Performance issues, relevance scoring worse

2. **Smart Collection Selection Logic**
   - Parse query, guess which collections
   - Cons: Complex, brittle, won't cover all cases

3. **Query All Collections in Parallel**
   - Search all 50 collections for every query
   - Cons: Slow (50 API calls), expensive, still limits to known collections

4. **Build Custom RAG Layer on Top**
   - Use Open WebUI UI, but custom backend
   - Cons: Defeats purpose of using pre-built system

### Consequences of Rejection
- ❌ Cannot use Open WebUI as drop-in solution
- ✅ Confirmed need for custom RAG component
- ✅ Validated decision to use LlamaIndex (ADR-003)

**User's Exact Feedback**:
> "this mean we do not have a systamic way to interact with the vectors db by indexing adding new files and at each request get a chunks for the prompt unless we defined it as explicit parameter"

**User Understanding**: ✅ 100% Correct

### Why LlamaIndex Better

```python
# LlamaIndex: Automatic search across all data
index = VectorStoreIndex(...)  # Contains ALL visas
query_engine = index.as_query_engine()
response = query_engine.query("Am I eligible for any visa?")
# ✅ Searches ALL vectors automatically, no collection needed
```

**Related Decisions**: ADR-003 (Use LlamaIndex)

---

## ADR-012: Data Flow from Data Pool to RAG via File Read (Not API)

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
Data Pool Component stores data in SQLite. RAG Component needs this data for indexing. How should RAG access it?

### Decision
RAG Component **reads directly from SQLite file** (read-only access).

```python
# In RAG Component
from shared.database import Database

db = Database()  # Opens immigration.db in read-only mode
new_visas = db.get_visas(since=last_sync)
index.insert_documents(convert_to_docs(new_visas))
```

### Alternatives Considered

1. **Data Pool Exposes API**
   - RAG calls GET /api/visas
   - Pros: Clean separation
   - Cons: Unnecessary network overhead, Data Pool needs to run HTTP server

2. **Data Pool Pushes to RAG**
   - Data Pool calls RAG's POST /index/add endpoint after each classification
   - Pros: Real-time sync
   - Cons: Tight coupling, Data Pool needs to know about RAG

3. **Shared Database** (both connect to same DB)
   - Pros: Always in sync
   - Cons: ❌ Tight coupling at data layer (bad architecture)

### Rationale
- ✅ **Simple**: Just read file
- ✅ **Fast**: No network latency
- ✅ **Loose Coupling**: Data Pool doesn't know RAG exists
- ✅ **SQLite Supports Multiple Readers**: Read-only mode is safe

**Data Pool Responsibility**: Collect and classify data, save to SQLite
**RAG Responsibility**: Read data, index it, serve queries
**No Circular Dependency**: Data Pool doesn't call RAG

### Consequences
**Positive**:
- ✅ Clean separation
- ✅ Data Pool can run standalone
- ✅ No API overhead

**Negative**:
- ⚠️ RAG must poll or schedule sync (not real-time)
- ⚠️ Assumes both components on same filesystem (true for Docker compose)

**Sync Strategy**: Scheduled task (cron) checks for new data every hour, or webhook if needed

**Related Decisions**: ADR-007 (SQLite for Data Pool)

---

## ADR-013: Use OpenAI for Embeddings, Optional Sentence-Transformers for Cost Savings

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
Need to generate vector embeddings for semantic search. Options: OpenAI API (paid), local models (free).

### Decision
- **Default**: OpenAI `text-embedding-ada-002` ($0.0001/1K tokens)
- **Option**: Sentence-Transformers local models (free) for cost-sensitive deployments

### Alternatives Considered

1. **Cohere Embeddings**
   - Pros: Good quality
   - Cons: Same cost as OpenAI, another vendor
   - Why Not: No significant advantage over OpenAI

2. **Only Sentence-Transformers**
   - Pros: Free, no API dependency
   - Cons: Lower quality than OpenAI, needs GPU for speed
   - Why Not: Quality matters for accuracy

### Rationale
**OpenAI Embeddings**:
- ✅ Best quality (1536 dimensions)
- ✅ Industry standard
- ✅ Very cheap ($0.10 per 1M tokens)
- ✅ Fast API
- ✅ Consistent results

**Sentence-Transformers** (backup):
- ✅ Free
- ✅ Works offline
- ✅ Good enough for many use cases
- ⚠️ Requires GPU for acceptable speed
- ⚠️ Slightly lower quality than OpenAI

**Cost Example**: Embedding 10,000 visas (avg 500 words each) = 5M tokens = $0.50

### Consequences
**Positive**:
- ✅ Flexibility (can switch to local if cost becomes issue)
- ✅ Cheap enough to use OpenAI by default

**Negative**:
- ⚠️ API dependency (but very reliable)

**When to Use Local Models**: If embedding > 100M tokens/month (> $10/month embedding cost)

**Related Decisions**: ADR-003 (LlamaIndex), ADR-008 (Vector DB)

---

## ADR-014: Use GPT-4 for Final Answers, Cheaper Models for Classification

**Date**: 2025-12-20
**Status**: ✅ Accepted

### Context
LLM API costs can be significant. Need to balance quality and cost.

### Decision
- **Classification** (Data Pool): Use cheap/free models (OpenRouter free tier, GPT-3.5)
- **Final Answers** (RAG Component): Use GPT-4 or Claude (best quality)

### Rationale
**Classification** (extracting visa data from HTML):
- Structured task, clear schema
- Can use cheaper model (GPT-3.5-turbo @ $0.002/1K tokens)
- Or free models (Google Gemini via OpenRouter)
- Quality good enough (90%+ accuracy)

**Final Answers** (responding to user questions):
- User-facing, quality critical
- Use GPT-4 ($ 0.03/1K tokens)
- Better reasoning, fewer errors
- Client satisfaction depends on this

**Cost Impact**:
- Classification: 1M tokens/month @ $0.002 = $2
- Answers: 100K tokens/month @ $0.03 = $3
- Total: ~$5/month (vs $30 if using GPT-4 for everything)

### Consequences
**Positive**:
- ✅ 80% cost savings
- ✅ Same user experience (answers still high quality)

**Negative**:
- ⚠️ Need to manage two model configs

**Related Decisions**: ADR-003 (LlamaIndex supports multiple models)

---

## ADR-015: Implement Caching for Repeated Queries

**Date**: 2025-12-20
**Status**: ⏳ Planned (Not Yet Implemented)

### Context
Common questions asked repeatedly ("What work visas are available for Canada?"). Each query costs API tokens.

### Decision
**Implement query caching**:
```python
@lru_cache(maxsize=1000)
def answer_query(query: str, client_id: Optional[int]):
    # Cache key: query + client_id
    # If same question asked, return cached answer
    # Cache invalidates when new data indexed
```

### Rationale
- ✅ Reduces API costs (50% of queries are repeats)
- ✅ Faster responses (no LLM call needed)
- ✅ Same answers for same questions (consistency)

### Consequences
**Positive**:
- ✅ 40-50% cost savings
- ✅ Sub-second responses for cached queries

**Negative**:
- ⚠️ Need cache invalidation strategy (when data updates)
- ⚠️ Personalized queries (with client_id) cache less effectively

**Implementation**: Redis cache or in-memory LRU cache

**Status**: Plan to implement in Week 4

---

## Summary of Key Decisions

| Decision | Impact | Status |
|----------|--------|--------|
| Component-Tool Pattern | Architecture | ✅ Accepted |
| Stateless Tools | Architecture | ✅ Accepted |
| LlamaIndex for RAG | Technology | ✅ Accepted |
| Hybrid Stack (Python + PHP) | Technology | ✅ Accepted |
| FilamentPHP for UI | Technology | ✅ Accepted |
| Playwright for Crawling | Technology | ✅ Accepted |
| SQLite + MySQL | Technology | ✅ Accepted |
| ChromaDB → Qdrant | Technology | ✅ Accepted |
| REST APIs | Integration | ✅ Accepted |
| FastAPI | Technology | ✅ Accepted |
| Reject Open WebUI | Technology | ❌ Rejected |
| Direct File Read (Data Pool → RAG) | Integration | ✅ Accepted |
| OpenAI Embeddings | Technology | ✅ Accepted |
| GPT-4 for Answers, GPT-3.5 for Classification | Cost Optimization | ✅ Accepted |
| Query Caching | Optimization | ⏳ Planned |

---

**Status**: ✅ Decision Log Complete
**Next Document**: [14_BUILD_METHODOLOGY.md](./14_BUILD_METHODOLOGY.md) - How to build the system step-by-step
