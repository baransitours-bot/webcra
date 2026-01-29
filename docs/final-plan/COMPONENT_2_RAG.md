# Component 2: RAG Component

## Component Overview

**Main Goal**: Provide intelligent answers using retrieved knowledge

**Core Function**: Retrieval-Augmented Generation (the "R" and "G" in RAG)

**Status**: Intelligence layer - Transforms data into actionable knowledge

---

## 🎯 Purpose & Responsibility

### What This Component Does

The RAG Component is the **intelligence engine** of the system. It:

1. **Indexes data** - Converts immigration data into searchable vectors
2. **Retrieves context** - Finds relevant information for any query
3. **Generates answers** - Uses LLM to create natural language responses
4. **Assesses eligibility** - Scores clients against visa requirements
5. **Provides AI service** - Exposes capabilities via REST API

### What This Component Does NOT Do

- ❌ Collect or crawl data (that's Data Pool's job)
- ❌ Manage clients or cases (that's Client System's job)
- ❌ Store raw immigration data (that's Data Pool's job)
- ❌ Provide business workflow UI (that's Client System's job)

### Standalone Value

Even without Client System, RAG Component provides:
- ✅ AI assistant accessible via API
- ✅ Can be used by any system (CLI, web UI, Slack bot, mobile app)
- ✅ Instant answers to immigration questions
- ✅ Eligibility checking as a service

---

## 🏗️ Logical Architecture

### The RAG Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│                     RAG COMPONENT                            │
│          (Retrieval-Augmented Generation Engine)             │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  📥 INPUT LAYER - What RAG Receives                         │
│  ├─ User Queries:                                           │
│  │  └─ Natural language questions                           │
│  │     "What work visas are available for Canada?"          │
│  │     "Am I eligible for Australian Skilled Worker visa?"  │
│  │                                                           │
│  ├─ Client Profiles (optional):                             │
│  │  └─ Structured data about person                         │
│  │     { age: 32, education: "Bachelor", nationality: ... } │
│  │                                                           │
│  └─ Immigration Data (from Data Pool):                      │
│     └─ Visa programs, requirements, general content         │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  🔄 PROCESSING LAYER - The RAG Magic                        │
│                                                              │
│  STAGE 1: INDEXING (happens once, updated periodically)     │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ Embedder Tool:                                         │ │
│  │ ├─ Reads data from Data Pool                          │ │
│  │ ├─ Converts text → vectors (embeddings)               │ │
│  │ └─ Stores in vector database                          │ │
│  │                                                         │ │
│  │ Input: "Skilled Worker Visa requires Bachelor degree" │ │
│  │ Output: [0.23, 0.45, -0.12, ..., 0.67]               │ │
│  │         (1536-dimension vector)                        │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  STAGE 2: RETRIEVAL (happens per query)                     │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ Retriever Tool:                                        │ │
│  │ ├─ Converts query → vector                            │ │
│  │ ├─ Searches vector DB for similar vectors            │ │
│  │ ├─ Finds top N most relevant chunks                  │ │
│  │ └─ Fetches actual data from Data Pool                │ │
│  │                                                         │ │
│  │ Query: "What work visas for Canada?"                  │ │
│  │ ↓ Convert to vector                                   │ │
│  │ ↓ Search vector DB                                    │ │
│  │ ↓ Find: Skilled Worker, Provincial Nominee, etc.     │ │
│  │ ↓ Fetch full data from Data Pool                     │ │
│  │ Output: Relevant context (visa details)              │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  STAGE 3: GENERATION (happens per query)                    │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ LLM Tool:                                              │ │
│  │ ├─ Receives: Query + Retrieved Context                │ │
│  │ ├─ Builds prompt: System instructions + context       │ │
│  │ ├─ Calls LLM: GPT-4, Claude, etc.                     │ │
│  │ └─ Returns: Natural language answer + sources         │ │
│  │                                                         │ │
│  │ Prompt:                                                │ │
│  │ "You are an immigration consultant.                   │ │
│  │  Use ONLY the context below to answer.                │ │
│  │  Context: [Retrieved visa details]                    │ │
│  │  Question: What work visas for Canada?                │ │
│  │  Answer:"                                              │ │
│  │                                                         │ │
│  │ LLM Response: "Based on current data, Canada offers:  │ │
│  │  1. Skilled Worker Visa (Express Entry)...            │ │
│  │  2. Provincial Nominee Program...                     │ │
│  │  Source: https://canada.ca/express-entry"             │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  OPTIONAL: ELIGIBILITY SCORING                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ Matcher Tool:                                          │ │
│  │ ├─ Compares client profile vs visa requirements       │ │
│  │ ├─ Scores each criterion (age, education, etc.)       │ │
│  │ ├─ Calculates overall match (0-100%)                  │ │
│  │ └─ Generates explanation via LLM                      │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  📤 OUTPUT LAYER - What RAG Returns                         │
│  └─ REST API Responses:                                     │
│     ├─ POST /api/answer → AI-generated answer + sources    │
│     ├─ POST /api/eligibility → Eligibility score + explain │
│     └─ GET /api/search → Semantic search results           │
│                                                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  💾 STORAGE LAYER - What RAG Stores                         │
│  ├─ Vector Database (ChromaDB or Qdrant):                  │
│  │  └─ Embeddings of all visas and general content         │
│  │                                                           │
│  └─ Cache (optional):                                        │
│     └─ Frequently asked questions and answers               │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 Input → Process → Output

### INPUT: What RAG Receives

**1. User Queries** (primary input)
```
Examples:
- "What work visas are available for Canada?"
- "What are the requirements for Australian Skilled Worker visa?"
- "Can I bring my family on a UK work visa?"
- "How long does German visa processing take?"
- "What documents do I need for UAE work visa?"
```

**2. Client Profiles** (optional, for personalization)
```json
{
  "client_id": 123,
  "nationality": "India",
  "age": 32,
  "education": "Bachelor degree in Computer Science",
  "work_experience_years": 7,
  "occupation": "Software Engineer",
  "language_skills": {
    "english": "fluent",
    "french": "basic"
  },
  "funds_available": 50000
}
```

**3. Immigration Data** (from Data Pool)
```
Source: Data Pool Component
Method: Direct SQLite read OR API call
Data: All visa programs and general content
Frequency: Synced periodically (hourly or on-demand)
```

### PROCESS: The RAG Pipeline

**Step 1: Data Indexing** (one-time setup, then periodic updates)

```
For each visa program from Data Pool:
  ↓
1. Convert to text format:
   "Skilled Worker Visa (Canada) - Work category
    Requirements: Age 18-45, Bachelor degree, 2+ years experience
    Fees: $850 application + $500 processing
    Processing time: 6-12 months
    Documents: Passport, degree certificate, work references"

  ↓
2. Generate embedding (convert text → vector):
   Call OpenAI embedding API
   Input: Text string
   Output: [0.23, 0.45, -0.12, ..., 0.67] (1536 numbers)

  ↓
3. Store in vector database:
   Vector: [0.23, 0.45, ...]
   Metadata: { id: 1, type: "visa", country: "Canada", category: "Work" }
   Text: Original text (for retrieval)

  ↓
Repeat for all visas and general content
```

**Step 2: Query Processing** (happens every time user asks)

```
User asks: "What work visas for Canada?"
  ↓
1. Convert query to vector:
   Input: "What work visas for Canada?"
   Output: [0.24, 0.44, -0.11, ..., 0.66]

  ↓
2. Search vector database:
   Find vectors most similar to query vector
   Method: Cosine similarity or dot product
   Return: Top 10 most similar chunks

  ↓
3. Retrieve full data:
   Get IDs of top chunks: [1, 5, 12, 23, ...]
   Fetch complete data from Data Pool
   Result: Full visa programs with all details
```

**Step 3: Answer Generation** (happens after retrieval)

```
Input:
  - Query: "What work visas for Canada?"
  - Context: 10 relevant visa programs (retrieved)
  - Client profile (optional): { age: 32, education: "Bachelor", ... }

  ↓
1. Build LLM prompt:
   "You are an immigration consultant assistant.
    Use ONLY the context below to answer the question.

    CONTEXT:
    [Insert retrieved visa programs]

    CLIENT PROFILE:
    [Insert profile if provided]

    QUESTION: What work visas for Canada?

    Provide a detailed answer with specific visa names,
    requirements, and sources. If client profile provided,
    indicate which visas they might qualify for."

  ↓
2. Call LLM API:
   Model: GPT-4 or Claude
   Temperature: 0.3 (focused, less creative)
   Max tokens: 1000

  ↓
3. Parse LLM response:
   Extract: Answer text
   Extract: Confidence level (if LLM provides)
   Attach: Sources (URLs from retrieved context)

  ↓
4. Return formatted response
```

**Step 4: Eligibility Scoring** (optional, if client profile provided)

```
Input:
  - Client profile: { age: 32, education: "Bachelor", ... }
  - Visa requirements: { age_min: 18, age_max: 45, education: "Bachelor", ... }

  ↓
1. Score each criterion:
   Age: client 32, requirement 18-45 → ✅ 100% match
   Education: client "Bachelor", requirement "Bachelor" → ✅ 100% match
   Experience: client 7 years, requirement 2+ years → ✅ 100% match

  ↓
2. Calculate overall score:
   Average: (100 + 100 + 100) / 3 = 100%
   OR Weighted: (age × 0.2) + (education × 0.4) + (experience × 0.4) = score

  ↓
3. Generate explanation (using LLM):
   Prompt: "Explain why this client scored 100% for this visa.
            Client: [profile]
            Visa: [requirements]
            Score: 100%"

   LLM: "The client is an excellent match for this visa because:
         - Age 32 falls within the required range (18-45)
         - Bachelor degree meets the education requirement
         - 7 years experience exceeds the minimum 2 years"

  ↓
4. Return eligibility assessment
```

### OUTPUT: API Responses

**1. POST /api/answer**

Request:
```json
{
  "query": "What work visas are available for Canada?",
  "client_id": 123  // optional
}
```

Response:
```json
{
  "answer": "Based on current data, Canada offers several work visa options:\n\n1. **Skilled Worker Visa (Express Entry)**\n   - Requirements: Age 18-45, Bachelor degree, 2+ years experience\n   - Fees: $850 application + $500 processing\n   - Processing time: 6-12 months\n   \n2. **Provincial Nominee Program (PNP)**\n   - Requirements: Job offer from Canadian employer, provincial nomination\n   - Varies by province\n   \n3. **Temporary Foreign Worker Program**\n   - Requirements: Labour Market Impact Assessment (LMIA)\n   - Processing time: 2-4 months",

  "sources": [
    {
      "type": "visa",
      "title": "Skilled Worker Visa",
      "country": "Canada",
      "url": "https://canada.ca/express-entry",
      "relevance_score": 0.95
    },
    {
      "type": "visa",
      "title": "Provincial Nominee Program",
      "country": "Canada",
      "url": "https://canada.ca/pnp",
      "relevance_score": 0.88
    }
  ],

  "confidence": 0.92,
  "response_time_ms": 2341
}
```

**2. POST /api/eligibility**

Request:
```json
{
  "client_id": 123,
  "visa_id": 45
}
```

Response:
```json
{
  "eligible": true,
  "score": 95,
  "details": {
    "age": { "score": 100, "status": "met", "client": 32, "required": "18-45" },
    "education": { "score": 100, "status": "met", "client": "Bachelor", "required": "Bachelor" },
    "experience": { "score": 100, "status": "met", "client": "7 years", "required": "2+ years" },
    "language": { "score": 80, "status": "met", "client": "fluent", "required": "IELTS 6.0+" }
  },
  "explanation": "You are an excellent candidate for this visa. You meet all core requirements (age, education, experience) and have strong language skills. Your 7 years of experience exceeds the minimum requirement.",
  "recommendations": [
    "Consider taking IELTS test for formal language certification",
    "Prepare work reference letters from previous employers"
  ]
}
```

**3. GET /api/search**

Request:
```
GET /api/search?q=healthcare+benefits+canada&limit=10
```

Response:
```json
{
  "results": [
    {
      "id": 67,
      "type": "general",
      "country": "Canada",
      "title": "Healthcare Benefits for New Immigrants",
      "summary": "Canada provides universal healthcare coverage...",
      "relevance_score": 0.94,
      "url": "https://canada.ca/healthcare"
    },
    ...
  ],
  "total": 23,
  "query_time_ms": 145
}
```

---

## 🔧 Logical Build Approach

### Phase 1: LlamaIndex Setup & Indexing

**Goal**: Convert immigration data into searchable vectors

**Logical Steps**:

1. **Choose Vector Database**
   - Development: ChromaDB (simple, no server)
   - Production: Qdrant (better performance)
   - Decision: Start with ChromaDB, migrate to Qdrant if needed

2. **Set Up LlamaIndex**
   - Install: `pip install llama-index llama-index-vector-stores-chroma`
   - Configure: OpenAI API key for embeddings
   - Initialize: Vector store connection

3. **Build Indexing Pipeline**
   - Read data from Data Pool (SQLite or API)
   - Convert each visa/content to LlamaIndex Document
   - Generate embeddings (OpenAI text-embedding-ada-002)
   - Store in vector database
   - Index 100% of available data

4. **Test Indexing**
   - Index 10 visas
   - Verify vectors stored in database
   - Check metadata preserved

### Phase 2: Retrieval Engine

**Goal**: Find relevant data for any query

**Logical Steps**:

1. **Build Query Engine**
   - LlamaIndex as_query_engine()
   - Configure: similarity_top_k = 10 (top 10 results)
   - Configure: response_mode = "tree_summarize" or "compact"

2. **Implement Semantic Search**
   - Input: User query (text)
   - Process: Convert to vector → Search → Retrieve
   - Output: Relevant chunks with metadata

3. **Test Retrieval**
   - Query: "work visas Canada"
   - Verify: Returns Canadian work visas (not study or family visas)
   - Verify: Relevance scores make sense (most relevant = highest score)

### Phase 3: Answer Generation

**Goal**: Generate natural language answers using LLM

**Logical Steps**:

1. **Configure LLM**
   - Choose model: GPT-4 (quality) or GPT-3.5-turbo (cost)
   - Set temperature: 0.3 (focused, consistent)
   - Set max_tokens: 1000

2. **Build Prompt Templates**
   - System role: "You are an immigration consultant..."
   - Instructions: "Use ONLY the context provided..."
   - Context injection: [Retrieved data]
   - Query injection: [User question]

3. **Implement Answer Generation**
   - Retrieve context (from Phase 2)
   - Build prompt with context
   - Call LLM API
   - Parse response
   - Attach sources

4. **Test Generation**
   - Ask sample questions
   - Verify answers accurate
   - Verify sources included
   - Check for hallucination (answers should only use provided context)

### Phase 4: Eligibility Scoring (Optional)

**Goal**: Score client profiles against visa requirements

**Logical Steps**:

1. **Build Matcher Tool**
   - Input: Client profile + Visa requirements
   - Process: Compare each field
   - Score: 0-100 per criterion
   - Overall: Weighted average

2. **Add LLM Explanation**
   - Generate natural language explanation of score
   - "You qualify because..."
   - "You don't qualify because..."

3. **Test Matching**
   - Create test profiles (age 25, 35, 50)
   - Match against visa (age requirement 18-45)
   - Verify scores correct

### Phase 5: REST API

**Goal**: Expose RAG capabilities via HTTP

**Logical Steps**:

1. **Build FastAPI Endpoints**
   - POST /api/answer
   - POST /api/eligibility
   - GET /api/search
   - GET /api/health

2. **Add Request Validation**
   - Pydantic models for requests/responses
   - Validate required fields
   - Return clear error messages

3. **Test API**
   - Use Postman or curl
   - Test all endpoints
   - Verify JSON responses
   - Check error handling

### Phase 6: Optimization

**Goal**: Make it fast and cost-effective

**Logical Steps**:

1. **Implement Caching**
   - Cache frequent queries
   - Redis or in-memory LRU cache
   - Invalidate when data updates

2. **Optimize Retrieval**
   - Tune similarity_top_k (5-15 optimal range)
   - Hybrid search (vector + keyword)
   - Re-ranking algorithms

3. **Reduce LLM Costs**
   - Use GPT-3.5 for simple queries
   - Use GPT-4 only for complex queries
   - Batch requests where possible

---

## 🔌 Integration Points

### How RAG Gets Data (from Data Pool)

**Option 1: Direct SQLite Read** (Recommended for same-server deployment)
```python
from shared.database import Database

db = Database("path/to/immigration.db")
visas = db.get_visas()

# Convert to LlamaIndex documents
documents = [
    Document(text=visa.to_llm_context(), metadata={...})
    for visa in visas
]

index.insert_documents(documents)
```

**Option 2: API Consumption** (For separate-server deployment)
```python
import requests

response = requests.get("http://data-pool-api/api/visas")
visas = response.json()

# Convert to LlamaIndex documents
documents = [
    Document(text=format_visa(visa), metadata={...})
    for visa in visas
]

index.insert_documents(documents)
```

### How Other Components Use RAG

**Client System Integration**:
```php
// In FilamentPHP
use Illuminate\Support\Facades\Http;

$response = Http::post('http://rag-api:8000/api/answer', [
    'query' => $userQuestion,
    'client_id' => $clientId  // optional
]);

$answer = $response->json()['answer'];
$sources = $response->json()['sources'];

// Display in UI
```

**CLI Tool Integration**:
```python
import requests

response = requests.post('http://rag-api:8000/api/answer', json={
    'query': 'What work visas for Canada?'
})

print(response.json()['answer'])
```

**Any System Can Use RAG via API** - that's the power of API-first design

---

## 📊 Success Metrics

### Accuracy Metrics
- ✅ Answer accuracy > 90% (validated by immigration expert)
- ✅ Zero hallucinations (answers based only on provided context)
- ✅ 100% of answers include sources
- ✅ Relevance score > 0.8 for top results

### Performance Metrics
- ✅ Query response time < 3 seconds (p95)
- ✅ Indexing time < 10 minutes for full dataset
- ✅ API uptime > 99.5%
- ✅ Can handle 100+ concurrent queries

### Cost Metrics
- ✅ Embedding cost < $5/month (for 200+ visas)
- ✅ LLM cost < $100/month (for 1000+ queries)
- ✅ Total API costs < $150/month

---

## 🎯 Key Decisions

### Why LlamaIndex?
- ✅ Automatic vector search (no manual collection specification - this is why we rejected Open WebUI!)
- ✅ Built-in tool/function support
- ✅ Multiple retrieval strategies (vector, keyword, hybrid)
- ✅ Production-ready, well-documented
- ✅ Saves 5+ weeks vs building custom RAG

### Why OpenAI Embeddings?
- ✅ Best quality (1536 dimensions)
- ✅ Industry standard
- ✅ Very cheap ($0.0001/1K tokens)
- ⚠️ Alternative: sentence-transformers (free, local, slightly lower quality)

### Why GPT-4 for Answers?
- ✅ Best reasoning and comprehension
- ✅ Fewer errors than GPT-3.5
- ✅ User-facing quality matters
- ⚠️ Can use GPT-3.5 for cost savings (test quality first)

---

## 🚀 Getting Started

### Minimum Viable RAG

**Week 1 Goal**: Index data and answer basic questions

1. Install LlamaIndex + ChromaDB
2. Index 20 visas from Data Pool
3. Build simple query engine
4. Test: Ask "work visas Canada" → Get answer

**Week 2 Goal**: Add LLM generation

1. Integrate GPT-4 API
2. Build prompt templates
3. Generate answers with sources
4. Test quality with immigration expert

**Week 3 Goal**: Expose API

1. Build FastAPI endpoints
2. POST /api/answer working
3. Test with Postman
4. Client System can consume

---

## 📋 Summary

**RAG Component = Intelligence Engine**

- Transforms data into actionable knowledge
- Retrieves relevant context automatically (no manual collection selection!)
- Generates accurate, sourced answers via LLM
- Provides AI as a service (any system can use via API)
- Independent component (works without Client System)

**The RAG Magic**:
> Retrieval ensures accuracy (grounded in real data)
> Generation ensures usability (natural language, not raw data)

---

**Next**: [COMPONENT_3_CLIENT_SYSTEM.md](./COMPONENT_3_CLIENT_SYSTEM.md) - How the Client System uses this AI intelligence
