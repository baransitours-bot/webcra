# Glossary

## Purpose

This document defines all terminology, concepts, and acronyms used throughout the Immigration AI System documentation. Understanding these terms is critical for navigating the architecture and implementation.

---

## Core Concepts

### Component
**Definition**: A high-level service that wraps multiple tools to accomplish a specific business use case.

**Characteristics**:
- Contains business logic and workflow orchestration
- Stateful at the component level (manages data flow)
- Uses multiple tools to accomplish goals
- Exposes clean API for other components

**Examples**:
- Data Pool Component (gathers and structures data)
- RAG Component (retrieves knowledge and generates answers)
- System Component (manages clients, cases, UI)

**Code Example**:
```python
class DataPoolComponent:
    """Component = Orchestrator of tools for a use case"""
    def __init__(self):
        self.crawler = CrawlerTool()      # Tool 1
        self.classifier = ClassifierTool() # Tool 2
        self.validator = ValidatorTool()   # Tool 3

    def gather_visa_data(self, country):
        """Business workflow using multiple tools"""
        html = self.crawler.crawl(url)
        structured = self.classifier.extract(html)
        validated = self.validator.check(structured)
        return validated
```

### Tool
**Definition**: A reusable, stateless function that performs a single, well-defined task.

**Characteristics**:
- Stateless (no memory between calls)
- Single responsibility
- Reusable across multiple components
- Pure function: same input → same output

**Examples**:
- Crawler Tool (fetches web pages)
- Classifier Tool (extracts structured data)
- Matcher Tool (calculates eligibility scores)
- Embedder Tool (generates vector embeddings)

**Code Example**:
```python
class CrawlerTool:
    """Tool = Stateless function"""
    def crawl(self, url: str) -> str:
        """Input: URL → Output: HTML content"""
        response = requests.get(url)
        return response.text
        # No state saved, no memory
```

**Mental Model**: Tool = Wrench. Component = Mechanic who uses multiple wrenches.

### Engine (Stateless Engine)
**Definition**: A processor that takes input (fuel), processes it, and produces output (power) without retaining state.

**The Engine Metaphor**:
```
Fuel (Input) ───▶ [Engine] ───▶ Power (Output)
                     │
                     │ No memory
                     │ No state between runs
                     ▼
                 Database
                 (Persistent storage)
```

**Characteristics**:
- Burns fuel (data) to produce power (results)
- No memory between operations
- Processes and forgets
- State lives in database, not engine

**Example**:
```python
# Crawler Engine
input_fuel = {"url": "example.com"}
output_power = crawler_engine.crawl(input_fuel)
# Engine saves to database and forgets
# Next call starts fresh
```

**Key Principle**: Engines are disposable. Data is permanent (in database).

### Service
**Definition**: Legacy term from old architecture. Being replaced by "Component" in new architecture.

**Historical Context**:
- Old architecture: Crawler Service, Classifier Service, Matcher Service
- New architecture: Data Pool Component, RAG Component, System Component

**Migration**:
- `services/crawler/` → `components/data_pool/` (uses Crawler Tool)
- `services/classifier/` → `components/data_pool/` (uses Classifier Tool)
- `services/assistant/` → `components/rag/` (uses LLM Tool)

**Status**: ⚠️ Deprecated - Use "Component" in all new code

---

## Architectural Patterns

### Component-Tool Pattern
**Definition**: Architectural pattern separating business orchestration (components) from reusable logic (tools).

**Structure**:
```
Components (High-level, use case specific)
    ↓ uses
Tools (Low-level, reusable, stateless)
    ↓ accesses
Data (Database, files, APIs)
```

**Benefits**:
- Reusability: Same tool used by multiple components
- Testability: Tools easy to unit test (stateless)
- Maintainability: Change tool implementation without changing components
- Clarity: Clear separation of concerns

### RAG (Retrieval-Augmented Generation)
**Definition**: AI technique that retrieves relevant context from a knowledge base before generating answers.

**The Problem RAG Solves**:
```
Traditional LLM:
User: "What are Canadian visa requirements?"
LLM: [Hallucinates or uses outdated training data]

RAG-Enhanced LLM:
User: "What are Canadian visa requirements?"
System: [Retrieves latest visa data from database]
LLM: [Generates answer based on retrieved context]
Result: Accurate, current, sourced answer
```

**How It Works**:
1. **Index**: Convert knowledge to vector embeddings
2. **Retrieve**: Find relevant chunks for user query
3. **Augment**: Add retrieved chunks to LLM prompt
4. **Generate**: LLM produces answer based on context

**Key Technologies**: LlamaIndex, LangChain, ChromaDB, Pinecone

### Engine/Fuel Pattern
**Definition**: Pattern where processors (engines) burn input data (fuel) to produce output (power) without retaining state.

**Analogy**: Car engine
- Fuel goes in → Engine burns it → Power comes out
- Engine doesn't remember previous fuel
- Each ignition cycle is independent

**In Our System**:
```python
# Classifier Engine
fuel = {"html": "<html>...</html>", "schema": visa_schema}
power = classifier_engine.classify(fuel)
# Result saved to database
# Engine forgets everything
```

**Storage**:
- ❌ State NOT stored in engine
- ✅ State stored in database
- ✅ Engine reads from DB, processes, writes to DB, forgets

---

## System Components

### Data Pool Component
**Definition**: Component responsible for gathering, structuring, and validating immigration data.

**Responsibilities**:
- Crawl government websites
- Parse documents (PDFs, forms)
- Classify content into schemas
- Validate data quality
- Store in database
- Provide data to RAG component

**Tools Used**:
- Crawler Tool (web scraping)
- Classifier Tool (structure extraction)
- Parser Tool (PDF/HTML parsing)
- Validator Tool (data quality)

**Output**: Clean, structured immigration data in SQLite

### RAG Component
**Definition**: Component responsible for intelligent knowledge retrieval and AI-powered answer generation.

**Responsibilities**:
- Index all data into vector database
- Perform semantic search (understand meaning)
- Retrieve relevant context for queries
- Generate natural language answers
- Calculate eligibility scores
- Expose REST API

**Tools Used**:
- Embedder Tool (vector generation)
- Indexing Tool (vector storage)
- Retrieval Tool (semantic search)
- LLM Tool (answer generation)
- Matcher Tool (eligibility scoring)

**Key Technology**: LlamaIndex

**Output**: Answers, sources, eligibility scores via REST API

### System Component
**Definition**: Component responsible for business logic, UI, and workflow management.

**Responsibilities**:
- Client and case management
- Document organization
- Template management
- Question bank management
- Notification system
- Progress tracking
- User authentication

**Tools Used**:
- Client Manager Tool
- Case Manager Tool
- Document Manager Tool
- Template Tool
- Notification Tool

**Key Technology**: Laravel + Filament PHP

**Output**: Web UI for tourism office staff

---

## Data Models

### Visa
**Definition**: Structured representation of a visa program (e.g., Canadian Skilled Worker Visa).

**Fields**:
- `country`: Target country (e.g., "Canada")
- `visa_type`: Type/name (e.g., "Skilled Worker Visa")
- `category`: Classification (e.g., "Work", "Study", "Family")
- `requirements`: Structured requirements (age, education, experience)
- `fees`: Application costs
- `processing_time`: Expected duration
- `documents`: Required documents list
- `source_urls`: Where data came from

**Example**:
```python
@dataclass
class Visa:
    country: str = "Canada"
    visa_type: str = "Skilled Worker Visa"
    category: str = "Work"
    requirements: Dict = {
        "age_min": 18,
        "age_max": 45,
        "education": "Bachelor degree",
        "experience_years": 2
    }
    fees: str = "$850 application + $500 processing"
    processing_time: str = "6-12 months"
```

### GeneralContent
**Definition**: Structured representation of non-visa immigration information.

**Categories**:
- Employment services (job search help, resume workshops)
- Healthcare (insurance, medical services)
- Benefits (social security, unemployment)
- Education (schools, language training)

**Fields**:
- `country`: Country (e.g., "Australia")
- `category`: Type (e.g., "Employment")
- `title`: Title (e.g., "Job Search Services for Immigrants")
- `summary`: Brief overview
- `key_points`: List of important points
- `source_urls`: Source links

**Purpose**: Provides context beyond visa requirements (e.g., "What support is available after I arrive?")

### CrawledPage
**Definition**: Raw HTML content captured from government websites.

**Fields**:
- `url`: Source URL
- `html_content`: Full HTML
- `title`: Page title
- `country`: Country tag
- `depth`: Crawl depth (0 = start page, 1 = linked page, etc.)
- `timestamp`: When crawled
- `version`: For tracking changes over time

**Purpose**: Raw material for classification. Stores unprocessed data before structure extraction.

### Client (UserProfile)
**Definition**: Person seeking immigration assistance.

**Fields**:
- `nationality`: Country of origin
- `age`: Current age
- `education`: Highest degree
- `work_experience`: Years of experience
- `occupation`: Current job
- `language_skills`: Languages and proficiency
- `funds`: Available budget
- `family_status`: Married, children, etc.

**Purpose**: Used for eligibility matching and personalized answers.

### Case
**Definition**: An immigration case being managed for a client.

**Fields**:
- `client_id`: Link to client
- `visa_id`: Target visa program
- `status`: Current stage (e.g., "Gathering Documents", "Submitted", "Approved")
- `created_at`: Case start date
- `deadline`: Application deadline
- `progress_percentage`: Completion status
- `documents`: Uploaded files
- `answers`: Generated responses for visa questions

**Purpose**: Tracks entire visa application workflow.

---

## Technical Terms

### Vector Embedding
**Definition**: Mathematical representation of text as a list of numbers, where similar meanings have similar numbers.

**Example**:
```
"work visa" → [0.23, 0.45, -0.12, ..., 0.67]
"employment permit" → [0.24, 0.44, -0.11, ..., 0.66]
                       ↑ Very similar vectors (same meaning)

"tourist visa" → [-0.45, 0.12, 0.89, ..., -0.23]
                  ↑ Different vector (different meaning)
```

**Why It Matters**: Enables semantic search (search by meaning, not just keywords)

**How It's Created**: Embedder Tool uses AI model (e.g., OpenAI `text-embedding-ada-002`) to convert text → numbers

### Semantic Search
**Definition**: Search based on meaning, not just keyword matching.

**Traditional Keyword Search**:
```
Query: "work visa"
Matches: Documents containing exact words "work" and "visa"
Misses: Documents with "employment permit" (same meaning, different words)
```

**Semantic Search**:
```
Query: "work visa"
Process: Convert query → vector → find similar vectors
Matches: "work visa", "employment permit", "skilled worker program"
Result: Better, meaning-based results
```

**Technology**: Vector embeddings + similarity calculation (cosine similarity)

### LLM (Large Language Model)
**Definition**: AI model trained on massive text data to understand and generate human language.

**Examples**:
- OpenAI GPT-4, GPT-3.5
- Anthropic Claude (Sonnet, Opus, Haiku)
- Google Gemini
- Meta Llama
- Mistral

**Capabilities**:
- Answer questions
- Extract structured data from text
- Generate content (essays, code, emails)
- Translate languages
- Summarize documents

**Limitations**:
- ❌ No knowledge of data after training cutoff
- ❌ Can hallucinate (make up false information)
- ✅ RAG solves both: provides current, real data

### API (Application Programming Interface)
**Definition**: Set of rules for how software components communicate.

**In Our System**:
- **FastAPI (Python)**: RAG Component exposes REST API
- **HTTP Requests**: FilamentPHP calls RAG API
- **JSON Format**: Data exchanged as JSON

**Example**:
```python
# FastAPI endpoint (RAG Component)
@app.post("/api/answer")
def answer_query(query: str, client_id: int):
    context = retriever.get_context(query)
    answer = llm.generate(context, query)
    return {"answer": answer, "sources": context.sources}
```

```php
// FilamentPHP calls API (System Component)
$response = Http::post('http://rag-api:8000/api/answer', [
    'query' => 'What work visas are available?',
    'client_id' => $client->id
]);
$answer = $response->json()['answer'];
```

### REST (Representational State Transfer)
**Definition**: Architecture style for APIs using HTTP methods.

**HTTP Methods**:
- `GET /api/visas` - Retrieve visas
- `POST /api/answer` - Send query, get answer
- `PUT /api/client/123` - Update client
- `DELETE /api/case/456` - Delete case

**Characteristics**:
- Stateless (each request independent)
- Uses standard HTTP
- Returns JSON data

### JSON (JavaScript Object Notation)
**Definition**: Text format for structured data exchange.

**Example**:
```json
{
  "visa": {
    "country": "Canada",
    "type": "Skilled Worker",
    "requirements": {
      "age": "18-45",
      "education": "Bachelor degree"
    }
  }
}
```

**Why We Use It**: Universal format understood by Python, PHP, JavaScript, etc.

---

## Database Terms

### SQLite
**Definition**: Lightweight, file-based SQL database.

**Used For**: Data Pool Component storage
- Crawled pages
- Classified visas
- General content
- Embeddings metadata

**Why SQLite**:
- No server required (just a file)
- Fast for read-heavy workloads
- Perfect for Python data processing
- Easy to backup (copy file)

**File Location**: `data/immigration.db`

### MySQL
**Definition**: Full-featured relational database server.

**Used For**: System Component storage (FilamentPHP)
- Clients
- Cases
- Documents
- Templates
- Question banks
- User accounts

**Why MySQL**:
- Laravel/FilamentPHP standard
- Better for concurrent writes
- User authentication built-in
- Relational integrity

### Vector Database
**Definition**: Specialized database for storing and searching vector embeddings.

**Options**:
- **ChromaDB**: Simple, local, Python-native
- **Qdrant**: Production-grade, fast, Docker-friendly
- **Pinecone**: Cloud-hosted, managed service
- **Weaviate**: Graph-based, feature-rich

**Used For**: RAG Component
- Store embeddings of all visa data
- Fast similarity search
- Semantic retrieval

**Operations**:
```python
# Insert
vector_db.add(text="Skilled Worker Visa...", id="visa-123")

# Search
results = vector_db.search(query="work visas", limit=10)
# Returns: Most similar documents
```

---

## Framework/Library Terms

### LlamaIndex
**Definition**: Python framework for building LLM applications with data (RAG systems).

**Core Features**:
- Data connectors (load from files, databases, APIs)
- Indexing (convert data → searchable format)
- Query engines (retrieve + generate answers)
- Tool/function support (LLM can call Python functions)

**Why We Chose It**:
- ✅ Automatic vector search (no manual collection selection)
- ✅ Rich tool ecosystem
- ✅ Production-ready
- ✅ Flexible retrieval strategies

**Key Classes**:
```python
from llama_index import VectorStoreIndex, SimpleDirectoryReader

# Load data
documents = SimpleDirectoryReader('data/').load_data()

# Create index
index = VectorStoreIndex.from_documents(documents)

# Query
query_engine = index.as_query_engine()
response = query_engine.query("What work visas are available?")
```

### FilamentPHP
**Definition**: Laravel package for building admin panels and business applications.

**Features**:
- Auto-generated CRUD interfaces
- Beautiful, professional UI (Tailwind CSS)
- Form builders
- Table builders with filters, search, sorting
- User authentication and permissions
- Dashboard widgets

**Why We Chose It**:
- ✅ Professional UI out-of-the-box
- ✅ Rapid development (weeks vs months)
- ✅ Non-technical staff friendly
- ✅ Mature Laravel ecosystem

**Example**:
```php
// Define a Client resource
class ClientResource extends Resource
{
    public static function form(Form $form): Form
    {
        return $form->schema([
            TextInput::make('name')->required(),
            TextInput::make('nationality'),
            DatePicker::make('date_of_birth'),
        ]);
    }
}
// FilamentPHP auto-generates: create, edit, list, delete pages
```

### FastAPI
**Definition**: Modern Python web framework for building APIs.

**Features**:
- Fast (uses async/await)
- Auto-generated API documentation (Swagger)
- Type hints and validation (Pydantic)
- Easy to test

**Why We Use It**: RAG Component API layer

**Example**:
```python
from fastapi import FastAPI

app = FastAPI()

@app.post("/api/answer")
async def answer_query(query: str):
    # Process query
    return {"answer": "..."}
```

### Playwright
**Definition**: Browser automation library for Python (and Node.js).

**Features**:
- Controls real browser (Chromium, Firefox, WebKit)
- Executes JavaScript
- Bypasses bot detection
- Screenshots, PDFs

**Why We Use It**: Crawler Tool (browser mode)
- Government websites block simple HTTP crawlers (403 errors)
- Playwright acts like real human user
- Successfully crawls protected sites

**Example**:
```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto("https://example.com")
    content = page.content()  # Get full HTML
    browser.close()
```

---

## AI/ML Terms

### Hallucination
**Definition**: When an LLM generates false or made-up information confidently.

**Example**:
```
User: "What is the fee for Canadian Skilled Worker visa?"
LLM (without RAG): "$1,200" [Made up - actually $850]

User: "What is the fee for Canadian Skilled Worker visa?"
LLM (with RAG): "$850 application + $500 processing" [Correct - from database]
```

**How RAG Prevents Hallucination**:
- Grounds LLM in real data
- Provides sources (verifiable)
- LLM instructed to only use provided context

### Context Window
**Definition**: Maximum amount of text an LLM can process in one request.

**Examples**:
- GPT-3.5: 4,096 tokens (~3,000 words)
- GPT-4: 8,192 tokens (~6,000 words)
- GPT-4 Turbo: 128,000 tokens (~96,000 words)
- Claude Opus: 200,000 tokens (~150,000 words)

**Why It Matters**:
- Can't send entire database to LLM
- Must retrieve only relevant chunks (RAG)
- Bigger context = more expensive

**Token**: ~0.75 words in English

### Prompt Engineering
**Definition**: Crafting instructions for LLM to get desired output.

**Example**:
```python
# Bad prompt
prompt = "Answer this: " + user_question

# Good prompt
prompt = f"""
You are an immigration consultant assistant.
Use ONLY the context below to answer the question.
If the answer is not in the context, say "I don't have that information."

CONTEXT:
{retrieved_visa_data}

QUESTION: {user_question}

ANSWER:
"""
```

**Our Approach**: Structured prompts with clear roles, context, and instructions

### Fine-Tuning
**Definition**: Training an AI model on specific data to specialize it.

**We DON'T Use Fine-Tuning**:
- Expensive (requires many examples)
- Complex (need ML expertise)
- Inflexible (hard to update)

**We USE RAG Instead**:
- Cheaper (no training costs)
- Simple (just add data to database)
- Flexible (update data instantly)

### Temperature
**Definition**: Setting controlling LLM creativity/randomness.

**Scale**: 0.0 (deterministic) to 1.0 (creative)

**Our Usage**:
- Classification: `temperature=0.0` (want consistent, accurate extraction)
- Answers: `temperature=0.3` (want accurate but natural language)
- Creative writing: `temperature=0.7` (want variety)

---

## Business Terms

### Tourism Office
**Definition**: Business that helps clients plan trips and handle travel documentation.

**Services Provided**:
- Visa application assistance
- Travel planning
- Document preparation
- Immigration consulting
- Destination recommendations

**Our Target Users**: Staff at tourism offices who help clients with visa questions

### Immigration Consultancy
**Definition**: Specialized business focused on immigration services.

**Services Provided**:
- Visa application preparation
- Eligibility assessment
- Document compilation
- Application submission
- Client representation

**Our Target Users**: Immigration consultants who need fast, accurate visa information

### Case Management
**Definition**: Process of managing a client's visa application from start to finish.

**Workflow**:
1. Client consultation (understand needs)
2. Eligibility assessment (which visas qualify)
3. Document gathering (collect required files)
4. Application preparation (fill forms, write answers)
5. Submission (send to government)
6. Tracking (monitor status)
7. Follow-up (handle requests, notifications)

**Our System**: Automates steps 2-4, assists with 5-7

### Eligibility Assessment
**Definition**: Determining which visa programs a client qualifies for.

**Traditional Process**:
- Consultant reads client profile
- Manually checks 10-20 visa programs
- Compares client against requirements
- Lists qualifying visas
- Time: 30-60 minutes

**Our System Process**:
- Matcher Tool automatically scores all visas
- RAG Component generates explanation
- Results in < 5 seconds
- Time: Instant

---

## Process Terms

### Crawling
**Definition**: Systematically browsing and downloading web pages.

**Process**:
1. Start with seed URL (e.g., "https://www.canada.ca/immigration")
2. Download page HTML
3. Extract links to other pages
4. Follow links (up to max depth)
5. Store all HTML in database

**Challenges**:
- Bot detection (403 errors)
- Dynamic content (JavaScript-rendered)
- Rate limiting

**Our Solution**: Playwright browser automation

### Classification
**Definition**: Converting unstructured text (HTML) into structured data (Visa model).

**Process**:
1. Read HTML content
2. Send to LLM with extraction schema
3. LLM extracts: country, visa type, requirements, fees, etc.
4. Validate extracted data
5. Save as Visa or GeneralContent

**Example**:
```
Input (HTML):
<p>The Skilled Worker visa requires applicants to be between 18-45 years old...</p>

Output (Structured):
{
  "visa_type": "Skilled Worker",
  "requirements": {"age_min": 18, "age_max": 45},
  ...
}
```

### Indexing
**Definition**: Converting text into searchable vector embeddings and storing in database.

**Process**:
1. Chunk text (split into ~500 word pieces)
2. Generate embeddings for each chunk
3. Store vectors + original text in vector database
4. Build index for fast search

**Why Chunk**:
- Embeddings work better on focused text
- Retrieve only relevant sections (not entire document)

### Retrieval
**Definition**: Finding relevant context for a user query from the knowledge base.

**Process**:
1. Convert user query → vector
2. Search vector database for similar vectors
3. Retrieve top N matching chunks
4. Return original text + metadata

**Example**:
```
Query: "What work visas are available for Canada?"
Retrieval:
  - Chunk 1: "Canadian Skilled Worker Visa requires..."
  - Chunk 2: "Temporary Foreign Worker Program allows..."
  - Chunk 3: "International Mobility Program offers..."
```

---

## Acronyms

- **RAG**: Retrieval-Augmented Generation
- **LLM**: Large Language Model
- **API**: Application Programming Interface
- **REST**: Representational State Transfer
- **JSON**: JavaScript Object Notation
- **CRUD**: Create, Read, Update, Delete
- **UI**: User Interface
- **UX**: User Experience
- **DB**: Database
- **SQL**: Structured Query Language
- **HTML**: HyperText Markup Language
- **PDF**: Portable Document Format
- **CSV**: Comma-Separated Values
- **HTTP**: HyperText Transfer Protocol
- **HTTPS**: HTTP Secure
- **SSL**: Secure Sockets Layer
- **WSL**: Windows Subsystem for Linux
- **CLI**: Command Line Interface
- **GUI**: Graphical User Interface

---

## File Naming Conventions

### Database Files
- `immigration.db` - SQLite database (Data Pool)
- `immigration.db-wal` - Write-Ahead Log (SQLite)
- `immigration.db-shm` - Shared memory (SQLite)

### Configuration Files
- `.env` - Environment variables (API keys, secrets)
- `config.yaml` - Component configuration
- `requirements.txt` - Python dependencies
- `composer.json` - PHP dependencies

### Code Files
- `tool.py` - Tool implementation
- `component.py` or `service.py` - Component implementation
- `repository.py` - Database access layer
- `models.py` - Data models (dataclasses)

### Documentation Files
- `README.md` - Project overview
- `ARCHITECTURE.md` - System architecture
- `API.md` - API documentation
- `CHANGELOG.md` - Version history

---

## Common Abbreviations in Code

```python
# Data
db = Database()
repo = Repository()
df = DataFrame  # pandas

# AI/ML
llm = LLM client
emb = Embedding
vec = Vector
idx = Index

# Web
req = Request
res = Response
html = HTML content
url = URL string

# General
cfg = Config
ctx = Context
msg = Message
doc = Document
```

---

**Next Document**: [03_BUSINESS_REQUIREMENTS.md](./03_BUSINESS_REQUIREMENTS.md)
