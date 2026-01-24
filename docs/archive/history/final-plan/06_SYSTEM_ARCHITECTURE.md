# System Architecture

## Document Purpose

This document provides the complete technical architecture for the Immigration AI Assistant System. It defines the component-tool pattern, data flow, integration points, and design decisions that shape how the system is built.

---

## Architectural Philosophy

### Core Principles

**1. Component-Tool Separation**
```
Components = Use Cases (high-level orchestration)
Tools = Functions (low-level, reusable logic)
Data = Single source of truth (databases)
```

**2. Stateless Processing**
```
Tool Input (Fuel) → Tool Processes → Tool Output (Power) → Save to Database
No state retained in tools between calls
```

**3. API-First Integration**
```
Components expose REST APIs
Components consume other component APIs
Clear contracts, loosely coupled
```

**4. Single Responsibility**
```
Each component has ONE job
Each tool has ONE function
No overlap, no confusion
```

---

## System Overview: The Three-Component Architecture

### Visual Representation

```
┌──────────────────────────────────────────────────────────────────┐
│                    IMMIGRATION AI SYSTEM                          │
├──────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌────────────────────┐      ┌─────────────────────┐            │
│  │   COMPONENT 1:     │      │   COMPONENT 2:      │            │
│  │   DATA POOL        │─────▶│   RAG / AI          │◀────┐      │
│  │   (Python)         │      │   (Python +         │     │      │
│  │                    │      │    LlamaIndex)      │     │      │
│  │ Responsibilities:  │      │                     │     │      │
│  │ • Crawl websites   │      │ Responsibilities:   │     │      │
│  │ • Parse documents  │      │ • Index data        │     │      │
│  │ • Classify content │      │ • Semantic search   │     │      │
│  │ • Validate data    │      │ • Generate answers  │     │      │
│  │ • Store structured │      │ • Eligibility check │     │      │
│  │                    │      │ • REST API          │     │      │
│  │ Tools Used:        │      │                     │     │      │
│  │ • Crawler          │      │ Tools Used:         │     │      │
│  │ • Classifier       │      │ • Embedder          │     │      │
│  │ • Parser           │      │ • Indexer           │     │      │
│  │ • Validator        │      │ • Retriever         │     │      │
│  │                    │      │ • LLM               │     │      │
│  │ Database:          │      │ • Matcher           │     │      │
│  │ SQLite             │      │                     │     │      │
│  │ (immigration.db)   │      │ Database:           │     │      │
│  └────────────────────┘      │ Vector DB           │     │      │
│           │                  │ (ChromaDB/Qdrant)   │     │      │
│           │                  └─────────────────────┘     │      │
│           │                           ▲                  │      │
│           │ Feeds data                │ HTTP API calls   │      │
│           │                           │                  │      │
│           ▼                           │                  │      │
│  ┌────────────────────────────────────┴──────────────────┴────┐ │
│  │              COMPONENT 3: SYSTEM / CLIENT MANAGER          │ │
│  │              (Laravel + FilamentPHP)                       │ │
│  │                                                            │ │
│  │ Responsibilities:                                          │ │
│  │ • Client management                                        │ │
│  │ • Case management                                          │ │
│  │ • Document management                                      │ │
│  │ • Template system                                          │ │
│  │ • Question banks                                           │ │
│  │ • Notifications                                            │ │
│  │ • User authentication                                      │ │
│  │ • Web UI (staff interface)                                 │ │
│  │                                                            │ │
│  │ Tools Used:                                                │ │
│  │ • Client Manager • Case Manager • Document Manager        │ │
│  │ • Template Tool  • Notification Tool                       │ │
│  │                                                            │ │
│  │ Database: MySQL (clients, cases, documents, templates)     │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│                        SHARED TOOLS LAYER                         │
│                       (Reusable, Stateless)                       │
├──────────────────────────────────────────────────────────────────┤
│  Crawler │ Classifier │ Parser │ Validator │ Embedder │          │
│  Indexer │ Retriever  │ LLM    │ Matcher   │ Template Builder   │
└──────────────────────────────────────────────────────────────────┘
```

### The "Three Balls" Mental Model

Think of the system as three interconnected but independent balls:

**Ball 1: Data Pool**
- Purpose: Collect and structure raw immigration data
- Input: Government websites, PDFs, manual entries
- Process: Crawl → Parse → Classify → Validate
- Output: Clean, structured data in SQLite
- Analogy: Fuel refinery (raw materials → clean fuel)

**Ball 2: RAG / AI**
- Purpose: Intelligent knowledge retrieval and answer generation
- Input: Structured data from Ball 1, user queries from Ball 3
- Process: Index → Search → Retrieve → Generate
- Output: Answers, sources, eligibility scores
- Analogy: Brain (stores knowledge, retrieves, reasons, answers)

**Ball 3: System / Client Manager**
- Purpose: Business operations and user interface
- Input: User actions (create case, upload document, ask question)
- Process: Workflow management, data organization, API calls to Ball 2
- Output: Beautiful UI, case tracking, notifications
- Analogy: Front office (customer-facing, operations, coordination)

**Key Insight**: Each ball is standalone but dependent on others. Data Pool doesn't know about Client Manager. RAG doesn't know about Web UI. Clean separation.

---

## Component 1: Data Pool (Detailed Architecture)

### Responsibility
**Gather, structure, and validate immigration knowledge from any source.**

### Architecture Diagram
```
┌─────────────────────────────────────────────────────────┐
│             DATA POOL COMPONENT                         │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │  Data Pool Service (Orchestrator)              │    │
│  │                                                 │    │
│  │  def gather_visa_data(country):                │    │
│  │      pages = crawler_tool.crawl(country)       │    │
│  │      for page in pages:                        │    │
│  │          structured = classifier_tool.extract( │    │
│  │              page.html,                        │    │
│  │              schema=visa_schema                │    │
│  │          )                                      │    │
│  │          validated = validator_tool.check(     │    │
│  │              structured                        │    │
│  │          )                                      │    │
│  │          repository.save(validated)            │    │
│  │      return summary                            │    │
│  └────────────────────────────────────────────────┘    │
│                      ▲                                  │
│                      │ uses                            │
│                      ▼                                  │
│  ┌─────────────┬─────────────┬─────────────────────┐  │
│  │ Crawler     │ Classifier  │ Parser    │Validator│  │
│  │ Tool        │ Tool        │ Tool      │ Tool    │  │
│  │             │             │           │         │  │
│  │ .crawl()    │ .extract()  │ .parse()  │.check() │  │
│  │ .follow()   │ .classify() │ .clean()  │.score() │  │
│  └─────────────┴─────────────┴─────────────────────┘  │
│                      │                                  │
│                      │ saves to                        │
│                      ▼                                  │
│  ┌────────────────────────────────────────────────┐    │
│  │  Repository Layer                              │    │
│  │  - save_visa()                                 │    │
│  │  - save_general_content()                      │    │
│  │  - save_crawled_page()                         │    │
│  │  - get_latest_visas()                          │    │
│  └────────────────────────────────────────────────┘    │
│                      │                                  │
│                      ▼                                  │
│  ┌────────────────────────────────────────────────┐    │
│  │  SQLite Database (immigration.db)              │    │
│  │                                                 │    │
│  │  Tables:                                        │    │
│  │  • crawled_pages (raw HTML)                    │    │
│  │  • visas (structured visa data)                │    │
│  │  • general_content (employment, healthcare)    │    │
│  │  • embeddings (metadata for vectors)           │    │
│  └────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
```

### Data Sources
1. **Government Websites** (Primary)
   - Australia: homeaffairs.gov.au
   - Canada: canada.ca/immigration
   - UK: gov.uk/visa-immigration
   - UAE: u.ae/en/information-and-services/visa-and-emirates-id
   - Germany: germany.info/visa

2. **Manual Uploads** (Secondary)
   - PDF forms
   - Policy documents
   - Internal knowledge base articles

3. **API Integrations** (Future)
   - If governments provide official APIs

### Tools and Their Responsibilities

**Crawler Tool** (`tools/crawler/tool.py`)
```python
class CrawlerTool:
    """Stateless web scraper"""

    def crawl(self, start_url: str, max_pages: int = 100) -> List[CrawledPage]:
        """
        Input: Starting URL, limits
        Process:
          - Visit page with Playwright (browser mode)
          - Extract HTML content
          - Find links to follow
          - Recursively crawl up to max_pages
        Output: List of CrawledPage objects

        No state: Each call independent
        """
        pass
```

**Classifier Tool** (`tools/classifier/tool.py`)
```python
class ClassifierTool:
    """Stateless structure extractor"""

    def extract(self, html: str, schema: Dict) -> Union[Visa, GeneralContent]:
        """
        Input: HTML string, extraction schema
        Process:
          - Send HTML + schema to LLM
          - LLM extracts structured fields
          - Parse LLM response into model
        Output: Visa or GeneralContent object

        Uses: OpenAI/Claude API for extraction
        No state: Each call independent
        """
        pass
```

**Parser Tool** (`tools/parser/tool.py`)
```python
class ParserTool:
    """Stateless document parser"""

    def parse_pdf(self, file_path: str) -> str:
        """Extract text from PDF"""
        pass

    def parse_html(self, html: str) -> str:
        """Clean HTML, extract readable text"""
        pass

    def parse_docx(self, file_path: str) -> str:
        """Extract text from Word document"""
        pass
```

**Validator Tool** (`tools/validator/tool.py`)
```python
class ValidatorTool:
    """Stateless data quality checker"""

    def validate(self, data: Union[Visa, GeneralContent]) -> ValidationResult:
        """
        Input: Structured data object
        Process:
          - Check required fields present
          - Validate field formats (URLs, dates, etc.)
          - Check for suspicious values
          - Score data quality (0-100)
        Output: ValidationResult (valid: bool, issues: List, score: int)
        """
        pass
```

### Data Flow Example: Crawling Canada

```
1. User: "Crawl Canadian immigration data"

2. Data Pool Component:
   data_pool.gather_visa_data(country="canada")

3. Crawler Tool:
   pages = crawler.crawl(
       start_url="https://www.canada.ca/en/immigration-refugees-citizenship.html",
       max_pages=100
   )
   # Returns: 100 CrawledPage objects with HTML

4. Save raw pages:
   for page in pages:
       repository.save_crawled_page(page)
   # Saved to crawled_pages table

5. Classifier Tool (for each page):
   for page in pages:
       structured = classifier.extract(
           html=page.html_content,
           schema=visa_schema  # Defines expected fields
       )
       # Returns: Visa or GeneralContent object

6. Validator Tool:
       validation = validator.validate(structured)
       if validation.score > 70:  # Quality threshold
           repository.save_visa(structured)
       else:
           log_for_manual_review(structured, validation.issues)

7. Result:
   - 100 raw pages in database
   - 45 visas extracted
   - 23 general content items extracted
   - 32 pages flagged for manual review (low quality extraction)
```

### Data Pool API (Future Enhancement)
```python
# FastAPI endpoints for external access

@app.post("/api/data-pool/crawl")
def trigger_crawl(country: str):
    """Trigger crawl for a country"""
    result = data_pool_service.gather_visa_data(country)
    return {"status": "complete", "visas_found": result.visa_count}

@app.get("/api/data-pool/visas")
def get_visas(country: Optional[str] = None):
    """Get all visas, optionally filtered by country"""
    return repository.get_visas(country=country)
```

---

## Component 2: RAG Component (Detailed Architecture)

### Responsibility
**Intelligent knowledge retrieval and AI-powered answer generation using LlamaIndex.**

### Architecture Diagram
```
┌──────────────────────────────────────────────────────────┐
│                RAG COMPONENT (LlamaIndex)                 │
├──────────────────────────────────────────────────────────┤
│                                                           │
│  ┌────────────────────────────────────────────────────┐  │
│  │  RAG Service (Orchestrator)                        │  │
│  │                                                     │  │
│  │  def answer_query(question, client_profile):       │  │
│  │      # Step 1: Retrieve context                    │  │
│  │      context = retriever_tool.retrieve(question)   │  │
│  │                                                     │  │
│  │      # Step 2: Format prompt                       │  │
│  │      prompt = format_prompt(context, question,     │  │
│  │                             client_profile)        │  │
│  │                                                     │  │
│  │      # Step 3: Generate answer                     │  │
│  │      answer = llm_tool.generate(prompt)            │  │
│  │                                                     │  │
│  │      # Step 4: Return with sources                 │  │
│  │      return {                                       │  │
│  │          "answer": answer,                         │  │
│  │          "sources": context.sources,               │  │
│  │          "confidence": context.score               │  │
│  │      }                                              │  │
│  └────────────────────────────────────────────────────┘  │
│                        ▲                                  │
│                        │ uses                             │
│                        ▼                                  │
│  ┌────────────────────────────────────────────────────┐  │
│  │         LlamaIndex Integration Layer               │  │
│  │                                                     │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │  VectorStoreIndex                            │ │  │
│  │  │  - Manages document indexing                 │ │  │
│  │  │  - Handles embedding generation              │ │  │
│  │  │  - Provides query interface                  │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  │                                                     │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │  Query Engine                                │ │  │
│  │  │  - Processes natural language queries        │ │  │
│  │  │  - Retrieves relevant chunks                 │ │  │
│  │  │  - Synthesizes answers                       │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  │                                                     │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │  Tools / Functions                           │ │  │
│  │  │  - check_eligibility(client, visa)           │ │  │
│  │  │  - get_client_profile(client_id)             │ │  │
│  │  │  - calculate_scores(criteria)                │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  └────────────────────────────────────────────────────┘  │
│                        ▲                                  │
│                        │ uses                             │
│                        ▼                                  │
│  ┌─────────────┬────────────┬──────────┬──────────────┐  │
│  │ Embedder    │ Retriever  │ LLM Tool │ Matcher Tool │  │
│  │ Tool        │ Tool       │          │              │  │
│  │             │            │          │              │  │
│  │ .embed()    │ .search()  │.generate │.score_match()│  │
│  │ .batch()    │ .filter()  │.complete │.explain()    │  │
│  └─────────────┴────────────┴──────────┴──────────────┘  │
│                        │                                  │
│                        │ reads/writes                     │
│                        ▼                                  │
│  ┌────────────────────────────────────────────────────┐  │
│  │  Vector Database (ChromaDB / Qdrant)               │  │
│  │                                                     │  │
│  │  Collections:                                       │  │
│  │  • visas_collection (all visa embeddings)          │  │
│  │  • general_content_collection (guides, info)       │  │
│  │                                                     │  │
│  │  For each document:                                 │  │
│  │  • embedding: [0.23, 0.45, -0.12, ..., 0.67]      │  │
│  │  • metadata: {country, visa_type, source_url}      │  │
│  │  • text: original chunk                            │  │
│  └────────────────────────────────────────────────────┘  │
│                                                           │
│  ┌────────────────────────────────────────────────────┐  │
│  │  FastAPI REST API Layer                            │  │
│  │                                                     │  │
│  │  POST /api/answer                                   │  │
│  │  POST /api/eligibility                              │  │
│  │  POST /api/index/refresh                            │  │
│  │  GET  /api/visas/search                             │  │
│  └────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────┘
```

### LlamaIndex Integration Details

**Why LlamaIndex?**
1. ✅ Automatic vector search (no manual collection specification)
2. ✅ Built-in tool/function support
3. ✅ Multiple retrieval strategies (vector, keyword, hybrid)
4. ✅ Production-ready and well-documented
5. ✅ Flexible LLM provider support

**Core Components**:

```python
from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, Document
from llama_index.core.tools import FunctionTool
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding

# Setup
llm = OpenAI(model="gpt-4", temperature=0.3)
embed_model = OpenAIEmbedding()

# Vector store
chroma_client = chromadb.PersistentClient(path="./chroma_db")
vector_store = ChromaVectorStore(chroma_collection=chroma_client.get_or_create_collection("visas"))

# Index
index = VectorStoreIndex.from_vector_store(vector_store)

# Query engine
query_engine = index.as_query_engine(
    llm=llm,
    similarity_top_k=10,  # Retrieve top 10 most relevant chunks
    response_mode="tree_summarize"
)
```

### Tools and Their Responsibilities

**Embedder Tool** (`tools/embedder/tool.py`)
```python
class EmbedderTool:
    """Stateless vector embedding generator"""

    def embed_text(self, text: str) -> List[float]:
        """
        Input: Text string
        Process: Call OpenAI embedding API
        Output: Vector (list of 1536 numbers)
        """
        response = openai.Embedding.create(
            model="text-embedding-ada-002",
            input=text
        )
        return response['data'][0]['embedding']

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Batch process for efficiency"""
        pass
```

**Retriever Tool** (`tools/retriever/tool.py`)
```python
class RetrieverTool:
    """Stateless semantic search"""

    def retrieve(self, query: str, top_k: int = 10) -> RetrievalResult:
        """
        Input: Query string, limit
        Process:
          1. Embed query → vector
          2. Search vector DB for similar vectors
          3. Return top K matching chunks
        Output: RetrievalResult (chunks, sources, scores)
        """
        query_vector = embedder.embed_text(query)
        results = vector_db.search(query_vector, limit=top_k)
        return RetrievalResult(
            chunks=[r.text for r in results],
            sources=[r.metadata for r in results],
            scores=[r.score for r in results]
        )
```

**LLM Tool** (`tools/llm/tool.py`)
```python
class LLMTool:
    """Stateless LLM interface"""

    def generate(self, prompt: str, temperature: float = 0.3) -> str:
        """
        Input: Prompt, settings
        Process: Call LLM API (OpenAI/Claude)
        Output: Generated text
        """
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature
        )
        return response.choices[0].message.content

    def generate_with_tools(self, prompt: str, tools: List[FunctionTool]) -> str:
        """LLM with function calling capability"""
        pass
```

**Matcher Tool** (`tools/matcher/tool.py`)
```python
class MatcherTool:
    """Stateless eligibility scoring"""

    def calculate_eligibility(self, client: Client, visa: Visa) -> EligibilityScore:
        """
        Input: Client profile, Visa requirements
        Process:
          - Compare age (client.age vs visa.age_min/max)
          - Compare education (client.education vs visa.education_required)
          - Compare experience (client.experience vs visa.experience_years)
          - Score each criteria (0-100)
          - Weighted average
        Output: EligibilityScore (score: int, details: Dict, passed: List, failed: List)
        """
        scores = {}

        # Age check
        if visa.age_min <= client.age <= visa.age_max:
            scores['age'] = 100
        else:
            scores['age'] = 0

        # Education check (simple example)
        education_levels = ["High School", "Bachelor", "Master", "PhD"]
        client_level = education_levels.index(client.education)
        required_level = education_levels.index(visa.education_required)
        if client_level >= required_level:
            scores['education'] = 100
        else:
            scores['education'] = max(0, 100 - (required_level - client_level) * 30)

        # Overall score (weighted average)
        overall = sum(scores.values()) / len(scores)

        return EligibilityScore(
            score=overall,
            details=scores,
            passed=[k for k, v in scores.items() if v >= 70],
            failed=[k for k, v in scores.items() if v < 70]
        )
```

### Data Indexing Process

**When Data Pool Component adds new visas**:

```
1. Data Pool saves new Visa to SQLite

2. RAG Component detects new data (polling or webhook)

3. Indexing Process:
   a. Load new visa from SQLite

   b. Convert to LlamaIndex Document:
      doc = Document(
          text=f"{visa.visa_type} - {visa.country}\n{visa.requirements}...",
          metadata={
              "country": visa.country,
              "type": visa.visa_type,
              "category": visa.category,
              "source_url": visa.source_urls[0],
              "id": visa.id
          }
      )

   c. Add to index:
      index.insert(doc)
      # LlamaIndex automatically:
      # - Chunks document (splits into ~512 token pieces)
      # - Generates embeddings for each chunk
      # - Stores in vector DB with metadata

4. Now searchable via RAG Component
```

### Query Processing Flow

**Example: "What work visas are available for Canada?"**

```
1. User submits query via FilamentPHP

2. FilamentPHP calls RAG API:
   POST /api/answer
   {
       "query": "What work visas are available for Canada?",
       "client_id": 123  # Optional, for personalization
   }

3. RAG Service receives request:
   def answer_query(query, client_id=None):

4. Retrieval step:
   context = retriever_tool.retrieve(query, top_k=10)
   # Returns top 10 relevant chunks about Canadian work visas

5. Optional: Load client profile
   if client_id:
       client = http_get(f"http://system-api/clients/{client_id}")

6. Format prompt:
   prompt = f"""
   You are an immigration consultant assistant.
   Use ONLY the context below to answer the question.

   CONTEXT:
   {context.chunks}

   {f"CLIENT PROFILE: {client}" if client else ""}

   QUESTION: {query}

   Provide a detailed answer with specific visa names, requirements, and sources.
   """

7. Generate answer:
   answer = llm_tool.generate(prompt, temperature=0.3)

8. Return response:
   return {
       "answer": answer,
       "sources": context.sources,  # URLs for verification
       "confidence": context.average_score
   }
```

### Eligibility Check Flow

**Example: "Is client eligible for Australian Skilled Worker visa?"**

```
1. FilamentPHP request:
   POST /api/eligibility
   {
       "client_id": 123,
       "visa_id": 45
   }

2. RAG Service:
   def check_eligibility(client_id, visa_id):

3. Fetch data:
   client = http_get(f"http://system-api/clients/{client_id}")
   visa = repository.get_visa(visa_id)

4. Calculate match:
   score = matcher_tool.calculate_eligibility(client, visa)

5. Generate explanation:
   prompt = f"""
   Explain why this client {"qualifies" if score.score >= 70 else "does not qualify"}
   for {visa.visa_type}.

   Client: {client.to_dict()}
   Visa Requirements: {visa.requirements}
   Scores: {score.details}
   Passed: {score.passed}
   Failed: {score.failed}
   """

   explanation = llm_tool.generate(prompt)

6. Return:
   return {
       "eligible": score.score >= 70,
       "score": score.score,
       "explanation": explanation,
       "details": score.details
   }
```

### REST API Specification

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="RAG Component API")

class QueryRequest(BaseModel):
    query: str
    client_id: Optional[int] = None
    max_sources: int = 5

class QueryResponse(BaseModel):
    answer: str
    sources: List[Dict]
    confidence: float

@app.post("/api/answer", response_model=QueryResponse)
async def answer_query(request: QueryRequest):
    """
    Answer natural language question about immigration
    """
    result = rag_service.answer_query(
        query=request.query,
        client_id=request.client_id
    )
    return result

class EligibilityRequest(BaseModel):
    client_id: int
    visa_id: int

class EligibilityResponse(BaseModel):
    eligible: bool
    score: float  # 0-100
    explanation: str
    details: Dict

@app.post("/api/eligibility", response_model=EligibilityResponse)
async def check_eligibility(request: EligibilityRequest):
    """
    Check if client is eligible for specific visa
    """
    result = rag_service.check_eligibility(
        client_id=request.client_id,
        visa_id=request.visa_id
    )
    return result

@app.post("/api/index/refresh")
async def refresh_index():
    """
    Rebuild index from latest data in SQLite
    Typically called after Data Pool crawls new data
    """
    rag_service.rebuild_index()
    return {"status": "complete"}

@app.get("/api/visas/search")
async def search_visas(q: str, country: Optional[str] = None, limit: int = 20):
    """
    Semantic search across all visas
    """
    results = rag_service.search_visas(query=q, country=country, limit=limit)
    return results
```

---

## Component 3: System Component (Detailed Architecture)

### Responsibility
**Business logic, workflow management, and user interface for immigration consultants.**

### Architecture Diagram
```
┌────────────────────────────────────────────────────────────┐
│          SYSTEM COMPONENT (Laravel + FilamentPHP)          │
├────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │            Web UI (Filament Admin Panel)             │  │
│  │                                                       │  │
│  │  Pages:                                               │  │
│  │  • Dashboard (cases overview, deadlines, stats)      │  │
│  │  • Clients (list, create, edit, profile)             │  │
│  │  • Cases (list, create, manage workflow)             │  │
│  │  • Documents (upload, organize, download)            │  │
│  │  • Templates (visa forms, question banks)            │  │
│  │  • AI Assistant (ask questions, get answers)         │  │
│  │  • Reports (statistics, analytics)                   │  │
│  └──────────────────────────────────────────────────────┘  │
│                          ▲                                  │
│                          │ user interactions               │
│                          ▼                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │         Filament Resources (Controllers)             │  │
│  │                                                       │  │
│  │  • ClientResource                                     │  │
│  │  • CaseResource                                       │  │
│  │  • DocumentResource                                   │  │
│  │  • TemplateResource                                   │  │
│  └──────────────────────────────────────────────────────┘  │
│                          ▲                                  │
│                          │ uses                            │
│                          ▼                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │               Business Logic Layer                    │  │
│  │              (Service Classes / Tools)                │  │
│  │                                                       │  │
│  │  ┌────────────────┬──────────────┬────────────────┐  │  │
│  │  │ ClientManager  │ CaseManager  │DocumentManager │  │  │
│  │  │ Tool           │ Tool         │Tool            │  │  │
│  │  │                │              │                │  │  │
│  │  │ .create()      │ .create()    │.upload()       │  │  │
│  │  │ .update()      │ .update()    │.organize()     │  │  │
│  │  │ .delete()      │ .progress()  │.download_zip() │  │  │
│  │  │ .search()      │ .deadline()  │.extract_text() │  │  │
│  │  └────────────────┴──────────────┴────────────────┘  │  │
│  │                                                       │  │
│  │  ┌────────────────┬──────────────┬────────────────┐  │  │
│  │  │ TemplateTool   │Notification  │ RAGClient      │  │  │
│  │  │                │ Tool         │ (API wrapper)  │  │  │
│  │  │ .load()        │ .send()      │                │  │  │
│  │  │ .render()      │ .schedule()  │ .ask_question()│  │  │
│  │  │ .save()        │ .cancel()    │ .check_elig()  │  │  │
│  │  └────────────────┴──────────────┴────────────────┘  │  │
│  └──────────────────────────────────────────────────────┘  │
│                          ▲                                  │
│                          │ communicates                    │
│                          ▼                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │            External API Client                        │  │
│  │                                                       │  │
│  │  RAG Component API:                                   │  │
│  │  • Http::post('http://rag-api:8000/api/answer')      │  │
│  │  • Http::post('http://rag-api:8000/api/eligibility') │  │
│  └──────────────────────────────────────────────────────┘  │
│                          ▲                                  │
│                          │ reads/writes                    │
│                          ▼                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Eloquent ORM (Data Layer)                │  │
│  │                                                       │  │
│  │  Models:                                              │  │
│  │  • Client (clients table)                             │  │
│  │  • Case (cases table)                                 │  │
│  │  • Document (documents table)                         │  │
│  │  • Template (templates table)                         │  │
│  │  • QuestionBank (question_banks table)                │  │
│  │  • User (users table - authentication)                │  │
│  └──────────────────────────────────────────────────────┘  │
│                          ▲                                  │
│                          │                                  │
│                          ▼                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           MySQL Database (system.db)                  │  │
│  │                                                       │  │
│  │  Tables:                                              │  │
│  │  • clients                                            │  │
│  │  • cases                                              │  │
│  │  • documents                                          │  │
│  │  • templates                                          │  │
│  │  • question_banks                                     │  │
│  │  • template_question_bank (pivot)                     │  │
│  │  • notifications                                      │  │
│  │  • users, roles, permissions                          │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────┘
```

### Database Schema (MySQL)

```sql
-- Clients table
CREATE TABLE clients (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE,
    phone VARCHAR(50),
    nationality VARCHAR(100),
    date_of_birth DATE,
    education VARCHAR(100),
    occupation VARCHAR(255),
    work_experience_years INT,
    language_skills JSON,  -- {"english": "fluent", "french": "basic"}
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- Cases table
CREATE TABLE cases (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    client_id BIGINT NOT NULL,
    visa_id INT,  -- References visa in SQLite (Data Pool)
    visa_country VARCHAR(100),
    visa_type VARCHAR(255),
    status ENUM('lead', 'consultation', 'engaged', 'gathering_docs',
                'preparing_app', 'review', 'submitted', 'follow_up', 'outcome'),
    outcome ENUM('pending', 'approved', 'rejected', 'withdrawn'),
    deadline DATE,
    progress_percentage INT DEFAULT 0,
    assigned_to BIGINT,  -- User ID
    notes TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    FOREIGN KEY (client_id) REFERENCES clients(id),
    FOREIGN KEY (assigned_to) REFERENCES users(id)
);

-- Documents table
CREATE TABLE documents (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    case_id BIGINT NOT NULL,
    filename VARCHAR(255),
    file_path VARCHAR(500),
    file_type VARCHAR(50),  -- PDF, JPG, DOCX, etc.
    document_type VARCHAR(100),  -- Passport, Degree, Resume, etc.
    file_size BIGINT,
    uploaded_by BIGINT,
    created_at TIMESTAMP,
    FOREIGN KEY (case_id) REFERENCES cases(id),
    FOREIGN KEY (uploaded_by) REFERENCES users(id)
);

-- Templates table
CREATE TABLE templates (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255),
    description TEXT,
    visa_country VARCHAR(100),
    visa_type VARCHAR(255),
    form_file_path VARCHAR(500),  -- Original PDF/DOCX template
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- Question banks table
CREATE TABLE question_banks (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255),
    description TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- Questions table
CREATE TABLE questions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    question_bank_id BIGINT NOT NULL,
    question_text TEXT,
    question_type ENUM('short_text', 'long_text', 'date', 'multiple_choice', 'file_upload'),
    max_length INT,
    is_required BOOLEAN DEFAULT TRUE,
    guidance TEXT,
    order_index INT,
    created_at TIMESTAMP,
    FOREIGN KEY (question_bank_id) REFERENCES question_banks(id)
);

-- Many-to-many: templates can have multiple question banks
CREATE TABLE template_question_bank (
    template_id BIGINT,
    question_bank_id BIGINT,
    PRIMARY KEY (template_id, question_bank_id),
    FOREIGN KEY (template_id) REFERENCES templates(id),
    FOREIGN KEY (question_bank_id) REFERENCES question_banks(id)
);

-- Case answers (generated by AI or filled manually)
CREATE TABLE case_answers (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    case_id BIGINT NOT NULL,
    question_id BIGINT NOT NULL,
    answer_text TEXT,
    generated_by_ai BOOLEAN DEFAULT FALSE,
    reviewed BOOLEAN DEFAULT FALSE,
    reviewed_by BIGINT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    FOREIGN KEY (case_id) REFERENCES cases(id),
    FOREIGN KEY (question_id) REFERENCES questions(id),
    FOREIGN KEY (reviewed_by) REFERENCES users(id)
);

-- Notifications table
CREATE TABLE notifications (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    type VARCHAR(100),  -- deadline, status_change, new_document, etc.
    title VARCHAR(255),
    message TEXT,
    related_case_id BIGINT,
    is_read BOOLEAN DEFAULT FALSE,
    sent_at TIMESTAMP,
    created_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (related_case_id) REFERENCES cases(id)
);

-- Users (Laravel default + Filament)
CREATE TABLE users (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255),
    email VARCHAR(255) UNIQUE,
    password VARCHAR(255),
    role ENUM('admin', 'senior_consultant', 'consultant', 'junior_consultant', 'read_only'),
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

### FilamentPHP Resources (Examples)

**ClientResource.php**:
```php
<?php

namespace App\Filament\Resources;

use App\Models\Client;
use Filament\Resources\Resource;
use Filament\Resources\Form;
use Filament\Resources\Table;
use Filament\Forms;
use Filament\Tables;

class ClientResource extends Resource
{
    protected static ?string $model = Client::class;
    protected static ?string $navigationIcon = 'heroicon-o-users';

    public static function form(Form $form): Form
    {
        return $form
            ->schema([
                Forms\Components\TextInput::make('name')
                    ->required()
                    ->maxLength(255),
                Forms\Components\TextInput::make('email')
                    ->email()
                    ->unique(ignoreRecord: true),
                Forms\Components\TextInput::make('phone'),
                Forms\Components\Select::make('nationality')
                    ->options([
                        'USA' => 'United States',
                        'India' => 'India',
                        'China' => 'China',
                        // ... more countries
                    ]),
                Forms\Components\DatePicker::make('date_of_birth'),
                Forms\Components\Select::make('education')
                    ->options([
                        'High School' => 'High School',
                        'Bachelor' => 'Bachelor Degree',
                        'Master' => 'Master Degree',
                        'PhD' => 'PhD',
                    ]),
                Forms\Components\TextInput::make('work_experience_years')
                    ->numeric(),

                // AI-Powered Eligibility Check
                Forms\Components\Placeholder::make('eligibility_check')
                    ->label('Quick Eligibility Check')
                    ->content(fn ($record) => $record ?
                        view('filament.components.eligibility-widget', ['client' => $record])
                        : 'Save client to check eligibility'),
            ]);
    }

    public static function table(Table $table): Table
    {
        return $table
            ->columns([
                Tables\Columns\TextColumn::make('name')->searchable(),
                Tables\Columns\TextColumn::make('email')->searchable(),
                Tables\Columns\TextColumn::make('nationality'),
                Tables\Columns\TextColumn::make('cases_count')->counts('cases'),
                Tables\Columns\TextColumn::make('created_at')->dateTime(),
            ])
            ->filters([
                Tables\Filters\SelectFilter::make('nationality'),
            ])
            ->actions([
                Tables\Actions\EditAction::make(),
                Tables\Actions\Action::make('check_eligibility')
                    ->icon('heroicon-o-search-circle')
                    ->action(function (Client $record) {
                        // Call RAG API for eligibility
                        $response = Http::post('http://rag-api:8000/api/visas/search', [
                            'client_profile' => $record->toArray(),
                            'limit' => 10
                        ]);

                        // Show results modal
                        return redirect()->route('filament.pages.eligibility-results', [
                            'client' => $record->id,
                            'results' => $response->json()
                        ]);
                    }),
            ]);
    }
}
```

**CaseResource.php** (simplified):
```php
public static function form(Form $form): Form
{
    return $form
        ->schema([
            Forms\Components\Select::make('client_id')
                ->relationship('client', 'name')
                ->required()
                ->searchable(),

            Forms\Components\TextInput::make('visa_country'),
            Forms\Components\TextInput::make('visa_type'),

            Forms\Components\Select::make('status')
                ->options([
                    'lead' => 'Lead',
                    'consultation' => 'Consultation',
                    'engaged' => 'Engaged',
                    'gathering_docs' => 'Gathering Documents',
                    'preparing_app' => 'Preparing Application',
                    'review' => 'Review',
                    'submitted' => 'Submitted',
                    'follow_up' => 'Follow-up',
                    'outcome' => 'Outcome',
                ]),

            Forms\Components\DatePicker::make('deadline'),

            Forms\Components\Select::make('assigned_to')
                ->relationship('assignee', 'name'),

            Forms\Components\Textarea::make('notes'),

            // AI Assistant Integration
            Forms\Components\Placeholder::make('ai_assistant')
                ->content(fn ($record) => $record ?
                    view('filament.components.ai-assistant-widget', ['case' => $record])
                    : null),
        ]);
}
```

### Tools and Their Responsibilities

**RAGClient Tool** (`app/Tools/RAGClient.php`):
```php
<?php

namespace App\Tools;

use Illuminate\Support\Facades\Http;

class RAGClient
{
    private string $baseUrl = 'http://rag-api:8000/api';

    public function askQuestion(string $query, ?int $clientId = null): array
    {
        $response = Http::post("{$this->baseUrl}/answer", [
            'query' => $query,
            'client_id' => $clientId,
        ]);

        return $response->json();
    }

    public function checkEligibility(int $clientId, int $visaId): array
    {
        $response = Http::post("{$this->baseUrl}/eligibility", [
            'client_id' => $clientId,
            'visa_id' => $visaId,
        ]);

        return $response->json();
    }

    public function searchVisas(string $query, ?string $country = null): array
    {
        $response = Http::get("{$this->baseUrl}/visas/search", [
            'q' => $query,
            'country' => $country,
        ]);

        return $response->json();
    }

    public function generateAnswers(int $caseId): array
    {
        $case = Case::with('client', 'questions')->findOrFail($caseId);

        $answers = [];
        foreach ($case->questions as $question) {
            $response = $this->askQuestion(
                query: $question->question_text,
                clientId: $case->client_id
            );

            $answers[$question->id] = $response['answer'];
        }

        return $answers;
    }
}
```

**NotificationTool** (`app/Tools/NotificationTool.php`):
```php
<?php

namespace App\Tools;

use App\Models\Notification;
use App\Models\User;
use Illuminate\Support\Facades\Mail;

class NotificationTool
{
    public function send(User $user, string $type, string $title, string $message, ?int $caseId = null)
    {
        // Create in-app notification
        Notification::create([
            'user_id' => $user->id,
            'type' => $type,
            'title' => $title,
            'message' => $message,
            'related_case_id' => $caseId,
            'sent_at' => now(),
        ]);

        // Send email
        if ($user->email_notifications_enabled) {
            Mail::to($user->email)->send(new \App\Mail\NotificationMail($title, $message));
        }

        // TODO: SMS for critical deadlines
    }

    public function scheduleDeadlineReminders()
    {
        // Find cases with upcoming deadlines
        $cases = Case::whereBetween('deadline', [now(), now()->addDays(7)])
            ->where('status', '!=', 'outcome')
            ->get();

        foreach ($cases as $case) {
            $daysUntil = now()->diffInDays($case->deadline);

            if (in_array($daysUntil, [7, 3, 1])) {
                $this->send(
                    user: $case->assignee,
                    type: 'deadline',
                    title: "Case Deadline Approaching",
                    message: "Case for {$case->client->name} ({$case->visa_type}) is due in {$daysUntil} days.",
                    caseId: $case->id
                );
            }
        }
    }
}
```

---

## Data Flow: Complete End-to-End Example

### Scenario: New Client Consultation → Case Creation → AI Answer Generation

```
┌─────────────────────────────────────────────────────────────────────┐
│ Step 1: Client walks into tourism office                            │
│                                                                      │
│ Staff Member: Opens FilamentPHP → Clients → Create New              │
│                                                                      │
│ [SYSTEM COMPONENT]                                                   │
│   → Displays form (name, nationality, age, education, etc.)         │
│   → Staff enters client details                                     │
│   → Clicks "Save"                                                    │
│   → Client record saved to MySQL (clients table)                    │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ Step 2: Quick Eligibility Check                                     │
│                                                                      │
│ Staff Member: Clicks "Check Eligibility" button on client page      │
│                                                                      │
│ [SYSTEM COMPONENT]                                                   │
│   → RAGClient Tool calls:                                            │
│       POST http://rag-api:8000/api/visas/search                     │
│       {                                                              │
│         "client_profile": {                                          │
│           "nationality": "India",                                    │
│           "age": 32,                                                 │
│           "education": "Bachelor",                                   │
│           "experience_years": 7                                      │
│         },                                                           │
│         "limit": 10                                                  │
│       }                                                              │
│                                                                      │
│ [RAG COMPONENT]                                                      │
│   → Receives request                                                 │
│   → Retriever Tool:                                                  │
│       - Searches vector DB for relevant visas                        │
│       - Filters by "work" category (inferred from profile)           │
│       - Retrieves top 10 visas                                       │
│   → Matcher Tool:                                                    │
│       - Scores each visa against client profile                      │
│       - Calculates eligibility (0-100%)                              │
│   → LLM Tool:                                                        │
│       - Generates explanation for each match                         │
│   → Returns:                                                         │
│       {                                                              │
│         "results": [                                                 │
│           {                                                          │
│             "visa": "Canadian Express Entry - Skilled Worker",       │
│             "country": "Canada",                                     │
│             "score": 92,                                             │
│             "eligible": true,                                        │
│             "explanation": "Strong match. Client meets age,          │
│                            education, and experience requirements."  │
│           },                                                         │
│           {                                                          │
│             "visa": "Australian Skilled Independent Visa (189)",     │
│             "country": "Australia",                                  │
│             "score": 87,                                             │
│             "eligible": true,                                        │
│             "explanation": "Good match. Client qualifies but needs   │
│                            IELTS 7.0+ for full points."              │
│           },                                                         │
│           ...                                                        │
│         ]                                                            │
│       }                                                              │
│                                                                      │
│ [SYSTEM COMPONENT]                                                   │
│   → Displays results in modal/page                                   │
│   → Staff reviews with client (still on call)                        │
│   → Client chooses: "Canadian Express Entry looks good"              │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ Step 3: Create Case                                                 │
│                                                                      │
│ Staff Member: Clicks "Create Case for Canadian Express Entry"       │
│                                                                      │
│ [SYSTEM COMPONENT]                                                   │
│   → Creates case record in MySQL (cases table):                      │
│       {                                                              │
│         client_id: 123,                                              │
│         visa_country: "Canada",                                      │
│         visa_type: "Express Entry - Skilled Worker",                 │
│         visa_id: 45,  // References visa in SQLite (Data Pool)       │
│         status: "engaged",                                           │
│         deadline: "2025-06-30",                                      │
│         assigned_to: current_user.id                                 │
│       }                                                              │
│   → Loads default template for Canadian Express Entry                │
│   → Attaches question banks (Form IMM 0008, Form IMM 5669, etc.)     │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ Step 4: Document Upload                                             │
│                                                                      │
│ Staff Member: Navigates to case → Documents tab → Upload             │
│                                                                      │
│ [SYSTEM COMPONENT]                                                   │
│   → Client uploads:                                                  │
│       - Passport.pdf                                                 │
│       - Degree.pdf                                                   │
│       - Resume.docx                                                  │
│       - Work_Reference_Letter.pdf                                    │
│   → Files saved to storage/app/documents/case-123/                   │
│   → Records created in documents table                               │
│   → Parser Tool extracts text from PDFs (optional, for AI context)   │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ Step 5: AI-Powered Answer Generation                                │
│                                                                      │
│ Staff Member: Clicks "Generate Answers with AI" button              │
│                                                                      │
│ [SYSTEM COMPONENT]                                                   │
│   → Loads all questions from question banks (e.g., 50 questions)     │
│   → For each question, calls RAG Component:                          │
│                                                                      │
│   Question 1: "What is your intended occupation in Canada?"          │
│                                                                      │
│   [SYSTEM → RAG API]                                                 │
│       POST /api/answer                                               │
│       {                                                              │
│         "query": "What is your intended occupation in Canada? Based  │
│                   on client profile: Software Engineer with 7 years  │
│                   experience in Java development.",                  │
│         "client_id": 123                                             │
│       }                                                              │
│                                                                      │
│   [RAG COMPONENT]                                                    │
│       → Retrieves context about:                                     │
│           - Canadian NOC (National Occupational Classification)      │
│           - Software Engineer occupation requirements                │
│           - Client's actual occupation and experience                │
│       → LLM generates answer:                                        │
│           "My intended occupation in Canada is Software Engineer     │
│            (NOC 2174). I have 7 years of professional experience     │
│            in software development, specializing in Java-based       │
│            enterprise applications..."                               │
│       → Returns answer                                               │
│                                                                      │
│   [SYSTEM COMPONENT]                                                 │
│       → Saves answer to case_answers table:                          │
│           {                                                          │
│             case_id: 123,                                            │
│             question_id: 1,                                          │
│             answer_text: "My intended occupation...",                │
│             generated_by_ai: true,                                   │
│             reviewed: false                                          │
│           }                                                          │
│                                                                      │
│   → Repeats for all 50 questions (takes 2-3 minutes total)           │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ Step 6: Human Review & Adjustment                                   │
│                                                                      │
│ Staff Member: Reviews AI-generated answers                           │
│                                                                      │
│ [SYSTEM COMPONENT]                                                   │
│   → Displays all 50 answers in editable form                         │
│   → Staff reviews each answer:                                       │
│       - Most answers are good → marks as "Reviewed"                  │
│       - A few answers need tweaking → edits and marks "Reviewed"     │
│       - 2-3 answers require client clarification → flags for client  │
│   → Time spent: 30-45 minutes (vs 8 hours manual)                    │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ Step 7: Export & Submit                                             │
│                                                                      │
│ Staff Member: Clicks "Export Application"                            │
│                                                                      │
│ [SYSTEM COMPONENT]                                                   │
│   → Template Tool:                                                   │
│       - Loads Canadian Express Entry PDF template                    │
│       - Fills in all answers from database                           │
│       - Generates completed PDF                                      │
│   → Provides download link                                           │
│   → Staff manually submits to Canadian government portal              │
│   → Updates case status to "submitted"                               │
│   → Notification Tool:                                               │
│       - Schedules follow-up reminder for 30 days                     │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

RESULT:
- Client served in 1 consultation (instead of multiple meetings)
- Application prepared in 2 hours (instead of 8-12 hours)
- High quality (AI + human review)
- Client satisfied (fast, professional service)
- Staff can handle 4x more clients
```

---

## Communication Between Components

### Integration Summary

```
[DATA POOL] ←─── Data ───→ [RAG COMPONENT] ←─── HTTP API ───→ [SYSTEM]
   SQLite     (file read)     Vector DB           (REST)      MySQL
```

### Data Pool → RAG Component

**Method**: File-based data transfer

**Process**:
1. Data Pool Component crawls and classifies → saves to SQLite (`immigration.db`)
2. RAG Component periodically reads new data from SQLite
3. Indexes new data into vector database

**Code Example**:
```python
# In RAG Component - scheduled task (cron)

from shared.database import Database

def sync_from_data_pool():
    """
    Read new visas from SQLite and index them
    """
    db = Database()  # Connects to immigration.db

    # Get visas added since last sync
    new_visas = db.get_visas(since=last_sync_timestamp)

    # Convert to LlamaIndex documents
    documents = []
    for visa in new_visas:
        doc = Document(
            text=visa.to_llm_context(),  # Formatted text
            metadata={
                "id": visa.id,
                "country": visa.country,
                "type": visa.visa_type,
                "source": visa.source_urls[0]
            }
        )
        documents.append(doc)

    # Add to index
    index.insert_documents(documents)

    # Update sync timestamp
    last_sync_timestamp = datetime.now()
```

**Alternative** (webhook notification):
```python
# In Data Pool Component - after classification

def after_visa_saved(visa: Visa):
    """Notify RAG Component of new data"""
    requests.post('http://rag-api:8000/api/index/add', json={
        'visa_id': visa.id
    })
```

### RAG Component ↔ System Component

**Method**: REST API (HTTP)

**FilamentPHP calls RAG API**:
```php
// In System Component (FilamentPHP)

use Illuminate\Support\Facades\Http;

// Ask question
$response = Http::post('http://rag-api:8000/api/answer', [
    'query' => 'What work visas are available for Canada?',
    'client_id' => 123
]);
$answer = $response->json()['answer'];
$sources = $response->json()['sources'];

// Check eligibility
$response = Http::post('http://rag-api:8000/api/eligibility', [
    'client_id' => 123,
    'visa_id' => 45
]);
$eligible = $response->json()['eligible'];
$score = $response->json()['score'];
```

**RAG Component may need to call System Component** (for client data):
```python
# In RAG Component

import requests

def get_client_profile(client_id: int) -> dict:
    """Fetch client details from System Component"""
    response = requests.get(f'http://system-api/api/clients/{client_id}')
    return response.json()

# Use in answer generation
def answer_query(query: str, client_id: int):
    client = get_client_profile(client_id)  # Call System API
    context = retriever.retrieve(query)
    prompt = f"""
    CLIENT PROFILE: {json.dumps(client)}
    CONTEXT: {context}
    QUESTION: {query}
    """
    answer = llm.generate(prompt)
    return answer
```

**API Gateway Pattern** (Optional - for production):
```
All external requests → API Gateway → Route to components
                           │
                           ├─→ /data-pool/* → Data Pool Component
                           ├─→ /rag/* → RAG Component
                           └─→ /system/* → System Component
```

---

## Deployment Architecture

### Development Environment
```
┌────────────────────────────────────────────────────────────┐
│                    Developer Machine (WSL)                  │
├────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Data Pool    │  │ RAG Component│  │ System       │     │
│  │ (Python)     │  │ (Python +    │  │ (PHP)        │     │
│  │              │  │  LlamaIndex) │  │              │     │
│  │ Port: N/A    │  │ Port: 8000   │  │ Port: 8080   │     │
│  │ (CLI only)   │  │ (FastAPI)    │  │ (Laravel)    │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│         │                  │                  │            │
│         ▼                  ▼                  ▼            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ SQLite       │  │ ChromaDB     │  │ MySQL        │     │
│  │ immigration  │  │ (vectors)    │  │ (business    │     │
│  │ .db          │  │              │  │  data)       │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                             │
└────────────────────────────────────────────────────────────┘
```

### Production Environment (Docker)
```
┌────────────────────────────────────────────────────────────────┐
│                         Production Server                       │
├────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    Docker Compose                         │  │
│  ├──────────────────────────────────────────────────────────┤  │
│  │                                                           │  │
│  │  ┌───────────────┐  ┌───────────────┐  ┌──────────────┐ │  │
│  │  │ data-pool     │  │ rag-api       │  │ system-web   │ │  │
│  │  │ (Python)      │  │ (Python +     │  │ (PHP-FPM +   │ │  │
│  │  │               │  │  FastAPI)     │  │  Nginx)      │ │  │
│  │  │ Cron:         │  │ uvicorn       │  │              │ │  │
│  │  │ weekly crawl  │  │ 0.0.0.0:8000  │  │ Port: 80/443 │ │  │
│  │  └───────────────┘  └───────────────┘  └──────────────┘ │  │
│  │         │                   │                  │         │  │
│  │         ▼                   ▼                  ▼         │  │
│  │  ┌───────────────┐  ┌───────────────┐  ┌──────────────┐ │  │
│  │  │ sqlite-data   │  │ chroma-data   │  │ mysql        │ │  │
│  │  │ (volume)      │  │ (volume)      │  │ (volume)     │ │  │
│  │  └───────────────┘  └───────────────┘  └──────────────┘ │  │
│  │                                                           │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ▲                                  │
│                              │ HTTPS                            │
│                              │                                  │
│  ┌───────────────────────────┴──────────────────────────────┐  │
│  │                    Nginx Reverse Proxy                    │  │
│  │  - SSL termination (Let's Encrypt)                        │  │
│  │  - Load balancing (if scaled)                             │  │
│  │  - Static file serving                                    │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                 │
└────────────────────────────────────────────────────────────────┘
                              ▲
                              │ Internet
                              │
                    Tourism Office Staff Browsers
```

**docker-compose.yml**:
```yaml
version: '3.8'

services:
  # Data Pool Component (runs scheduled crawls)
  data-pool:
    build: ./components/data_pool
    volumes:
      - ./data:/app/data  # SQLite database
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    command: >
      sh -c "
        python -m pip install -r requirements.txt &&
        python -m playwright install chromium &&
        crond -f  # Run scheduled crawler
      "

  # RAG Component (API server)
  rag-api:
    build: ./components/rag
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data  # Read SQLite from Data Pool
      - chroma-data:/app/chroma_db  # Vector database
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    command: uvicorn main:app --host 0.0.0.0 --port 8000

  # System Component (FilamentPHP)
  system-web:
    build: ./components/system
    ports:
      - "8080:80"
    volumes:
      - ./storage:/var/www/html/storage
    environment:
      - DB_HOST=mysql
      - DB_DATABASE=immigration_system
      - DB_USERNAME=root
      - DB_PASSWORD=${MYSQL_PASSWORD}
      - RAG_API_URL=http://rag-api:8000
    depends_on:
      - mysql

  # MySQL for System Component
  mysql:
    image: mysql:8.0
    volumes:
      - mysql-data:/var/lib/mysql
    environment:
      - MYSQL_ROOT_PASSWORD=${MYSQL_PASSWORD}
      - MYSQL_DATABASE=immigration_system

volumes:
  chroma-data:
  mysql-data:
```

---

## Security Considerations

### Data Protection
- **Encryption at Rest**: Database files encrypted (SQLite, MySQL, vector DB)
- **Encryption in Transit**: HTTPS/TLS for all API calls
- **API Authentication**: JWT tokens or API keys for component communication
- **User Authentication**: Laravel Sanctum or Filament Shield for staff login

### Access Control
- **Role-Based Permissions**: Admin, Senior, Consultant, Junior, Read-Only
- **Row-Level Security**: Staff only see their assigned cases (unless admin)
- **Audit Logging**: Track who accessed/modified what when

### API Security
```python
# FastAPI API key authentication

from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader

API_KEY = os.getenv("RAG_API_KEY")
api_key_header = APIKeyHeader(name="X-API-Key")

def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key"
        )
    return api_key

@app.post("/api/answer", dependencies=[Depends(verify_api_key)])
async def answer_query(...):
    ...
```

### Data Retention & GDPR
- **Right to be Forgotten**: Delete client data on request
- **Data Export**: Provide client data in portable format
- **Retention Policy**: Delete old cases after N years
- **Consent Tracking**: Log client consent for data processing

---

## Monitoring & Logging

### Application Logs
- **Data Pool**: Crawl success/failures, classification errors
- **RAG Component**: Query logs, retrieval performance, LLM costs
- **System Component**: User actions, API calls, errors

### Metrics to Track
- **Performance**: API response times, page load times
- **Usage**: Queries per day, cases created, documents uploaded
- **Quality**: Eligibility accuracy, answer quality ratings
- **Costs**: LLM API usage, token consumption

### Tools
- **Logging**: Python `logging` module, Laravel `Log` facade
- **Monitoring**: Sentry (error tracking), Prometheus + Grafana (metrics)
- **Uptime**: UptimeRobot, StatusCake

---

**Status**: ✅ System Architecture Complete
**Next Document**: [07_COMPONENT_SPECIFICATIONS.md](./07_COMPONENT_SPECIFICATIONS.md) - Detailed component specs
