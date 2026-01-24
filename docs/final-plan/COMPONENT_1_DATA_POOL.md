# Component 1: Data Pool

## Component Overview

**Main Goal**: Control every single byte of immigration domain data

**Core Principle**: "To build domain-specific RAG, you MUST obtain ALL available data about the domain"

**Status**: Foundation component - Must be built first or in parallel with others

---

## 🎯 Purpose & Responsibility

### What This Component Does

The Data Pool Component is the **single source of truth** for all immigration knowledge. It:

1. **Acquires data** from multiple sources (automated and manual)
2. **Structures data** into usable formats
3. **Validates quality** to ensure accuracy and completeness
4. **Stores data** with version control and metadata
5. **Provides access** via REST API endpoints


I did not mentiond the controll way of it in deep 
we need to controll the input and the output schema of the data pool input and ouput (Like to be able to dynmicly having multible data models )
This will give us the mobilty i want to be domin specific and not be limited to the data pool input and output schema
we create a schema for each input process to be used for ouput this for example will give me 
Data Pool -> Visa Data -> in visa data we enter the schema we want to output by having schema template CRUD first for easy we start templating scham with json and import it to the system. 

### What This Component Does NOT Do

- ❌ Answer questions (that's RAG Component's job)
- ❌ Manage clients or cases (that's Client System's job)
- ❌ Generate AI responses (that's RAG Component's job)
- ❌ Provide UI for end users (it has admin tools only)

### Standalone Value

Even without RAG or Client System, Data Pool provides:
- ✅ Central immigration knowledge base
- ✅ Structured, queryable visa data
- ✅ API anyone can use to access immigration info
- ✅ Automated data freshness (re-crawling)

---

## 🏗️ Logical Architecture

### The Data Pool Concept

Ok here is it the data pool will be used to query data for AI purposes and the most stright forword is to provide data as a textual context no binaray data 
There for the 
 -Calssification
 -Text Transformation
 -Validation
 -Versioning
 -Metadata
 -API

 Done inside the data pool 

 we need to Parse,extract and classify in the data pool 

```
┌─────────────────────────────────────────────────────────────┐
│                        DATA POOL                             │
│              (Controls Every Single Byte)                    │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  📥 INPUT LAYER - How Data Enters                           │
│  ├─ Automated Connectors:                                   │
│  │  ├─ Web Crawler (Playwright browser automation)          │ For the crawler there is output schema too
│  │  ├─ API Client (if government provides APIs)             │ this can be done internal with connectors so each API has differant schmea so internal  
│  │  └─ RSS/Feed Reader (for updates)                        │ I have no idea here what to use itneral or schmae template
│  │                                                           │
│  └─ Manual Connectors:                                       │
│     ├─ Document Upload (PDF, DOCX)                          │ How we store these
│     ├─ Form Entry (manual visa program entry)               │
│     ├─ Spreadsheet Import (CSV, Excel)                      │
│     └─ Copy-Paste Interface (quick text import)             │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  🔄 PROCESSING LAYER - How Data Gets Structured             │
│  ├─ Classifier Tool:                                        │
│  │  ├─ Extracts structure from raw HTML/text               │
│  │  ├─ Identifies content type (visa vs general)           │  At this place we need the schma templted
│  │  └─ Maps to data schemas                                │
│  │                                                           │
│  ├─ Parser Tool:                                            │
│  │  ├─ Extracts text from PDFs                             │
│  │  ├─ Cleans HTML                                         │
│  │  └─ Handles various document formats                    │
│  │                                                           │
│  └─ Validator Tool:                                         │
│     ├─ Checks required fields present                       │
│     ├─ Validates data formats (URLs, dates, numbers)        │
│     ├─ Scores data quality (0-100%)                         │
│     └─ Flags items for manual review                        │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  💾 STORAGE LAYER - How Data is Stored                      │
│  ├─ SQLite Database (immigration.db):                       │
│  │  ├─ crawled_pages (raw HTML, metadata)                  │
│  │  ├─ visas (structured visa programs)                    │
│  │  ├─ general_content (employment, healthcare, benefits)  │
│  │  └─ metadata (sources, timestamps, versions)            │
│  │                                                           │
│  └─ Data Control:                                            │
│     ✅ Version tracking (changes over time)                  │
│     ✅ Source attribution (where data came from)             │
│     ✅ Quality scores (validation results)                   │
│     ✅ Timestamps (when collected/updated)                   │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  📤 OUTPUT LAYER - How Data is Accessed                     │
│  └─ REST API:                                                │
│     ├─ GET /api/visas                                       │
│     ├─ GET /api/general-content                             │
│     ├─ GET /api/countries                                   │
│     └─ GET /api/stats                                       │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 Input → Process → Output

### INPUT: Data Sources

**Automated Sources** (Connectors):

1. **Government Websites**
   - Target: Official immigration pages (canada.ca, homeaffairs.gov.au, etc.)
   - Method: Playwright browser automation (bypasses bot detection)
   - Frequency: Weekly or monthly re-crawl
   - Volume: 100-500 pages per country

2. **Government APIs** (if available)
   - Method: HTTP client consuming JSON/XML
   - Frequency: Daily updates
   - Volume: Varies by country

3. **RSS Feeds / Update Notifications**
   - Method: Feed reader
   - Frequency: Real-time
   - Purpose: Detect policy changes quickly

**Manual Sources**:

1. **PDF Documents**
   - Source: Immigration forms, policy documents
   - Method: Staff uploads via admin interface
   - Format: Text extraction + classification

2. **Direct Entry**
   - Source: Staff knowledge, phone updates from govt
   - Method: Web form for structured entry
   - Purpose: Fill gaps in automated collection

3. **Spreadsheet Import**
   - Source: Bulk visa data, requirements matrices
   - Method: CSV/Excel upload with mapping
   - Purpose: Quick data population

### PROCESS: Data Transformation

**Step 1: Raw Data Capture**
```
Input: URL or Document
↓
Crawler/Parser Tool fetches content
↓
Output: Raw HTML/text + metadata
↓
Store in: crawled_pages table
```

**Step 2: Classification & Extraction**
```
Input: Raw HTML/text from crawled_pages
↓
Classifier Tool (LLM-based):
  - Identifies content type (visa program vs general info)
  - Extracts structured fields:
    For Visa: type, requirements, fees, processing_time, documents
    For General: category, title, key_points, summary
↓
Output: Structured data object
```

**Step 3: Validation**
```
Input: Structured data object
↓
Validator Tool checks:
  ✅ Required fields present
  ✅ Data format correct (numbers, dates, URLs)
  ✅ Logical consistency (age_min < age_max)
  ✅ Source attribution exists
↓
Output: Quality score + validation report
↓
If score > 70%: Store in visas/general_content table
If score < 70%: Flag for manual review
```

**Step 4: Storage with Metadata**
```
Structured data + Metadata:
  - source_url (where it came from)
  - timestamp (when collected)
  - version (for tracking changes)
  - is_latest (only query latest version)
  - quality_score (validation result)
↓
Store in SQLite database
```

### OUTPUT: API Endpoints

**1. GET /api/visas**
```yaml
Description: Retrieve visa programs
Parameters:
  - country (optional): Filter by country
  - category (optional): Work, Study, Family, Visit, Permanent Residence
  - limit (optional): Max results (default: 50)

Response:
  [
    {
      id: 1,
      country: "Canada",
      visa_type: "Skilled Worker Visa",
      category: "Work",
      requirements: {
        age_min: 18,
        age_max: 45,
        education: "Bachelor degree",
        experience_years: 2
      },
      fees: "$850 application + $500 processing",
      processing_time: "6-12 months",
      documents: ["Passport", "Degree certificate", "Work references"],
      source_urls: ["https://canada.ca/express-entry"],

      summary: "The Express Entry Skilled Worker program...",
      key_points: ["Points-based system", "Job offer not required", ...]
    },
    ...
  ]
```

**2. GET /api/general-content**
```yaml
Description: Retrieve general immigration information
Parameters:
  - country (optional): Filter by country
  - category (optional): Employment, Healthcare, Benefits, Education
  - limit (optional): Max results (default: 50)

Response:
  [
    {
      id: 10,
      country: "Canada",
      category: "Employment",
      title: "Job Search Services for New Immigrants",
      summary: "Free employment assistance programs available...",
      key_points: [
        "Resume writing workshops",
        "Interview preparation",
        "Job matching services"
      ],
      source_urls: ["https://canada.ca/employment-services"],
      content_text: "Full text excerpt..."
    },
    ...
  ]
```

**3. GET /api/countries**
```yaml
Description: List all countries with data
Response:
  [
    {
      country: "Canada",
      visa_count: 45,
      general_content_count: 23,
      last_updated: "2025-12-15T10:30:00Z"
    },
    {
      country: "Australia",
      visa_count: 38,
      general_content_count: 19,
      last_updated: "2025-12-20T14:20:00Z"
    },
    ...
  ]
```

**4. GET /api/stats**
```yaml
Description: Database statistics
Response:
  {
    total_pages_crawled: 2451,
    total_visas: 245,
    total_general_content: 128,
    countries_covered: 5,
    last_crawl: "2025-12-28T08:00:00Z",
    data_quality_avg: 92.5
  }
```

---

## 🔧 Logical Build Approach

### Phase 1: Core Data Collection

**Goal**: Get data flowing into the Data Pool

**Logical Steps**:

1. **Define Data Schemas**
   - What fields does a Visa have? (type, requirements, fees, etc.)
   - What fields does GeneralContent have? (title, category, key_points, etc.)
   - Create data models (dataclasses or schemas)

2. **Build Crawler Tool**
   - Input: URL
   - Process: Navigate browser, extract HTML
   - Output: Raw HTML + metadata
   - Storage: crawled_pages table

3. **Build Parser Tool**
   - Input: PDF/document
   - Process: Extract text
   - Output: Plain text
   - Purpose: Handle manual uploads

4. **Test Data Collection**
   - Crawl 1 country (e.g., Canada)
   - Collect 50-100 pages
   - Verify data stored in database

### Phase 2: Data Processing

**Goal**: Convert raw data to structured format

**Logical Steps**:

1. **Build Classifier Tool**
   - Input: Raw HTML/text
   - Process: LLM extracts structured fields
   - Output: Visa or GeneralContent object
   - Method: Prompt engineering + JSON parsing

2. **Build Validator Tool**
   - Input: Structured object
   - Process: Check fields, formats, logic
   - Output: Quality score + pass/fail
   - Threshold: > 70% to accept

3. **Test Classification**
   - Run classifier on collected pages
   - Review sample of extracted visas
   - Validate accuracy (manual check)
   - Adjust schemas/prompts as needed

### Phase 3: API Layer

**Goal**: Expose data for consumption

**Logical Steps**:

i have a comment here why we not deal with it as doamin specifi since the data pool as comeneted first it cant be only for toursim if so it cant bee like this fixed. Im thinking in a project archticture dealing with toursim as a project in data pool and the apis 
request 
 - Data pool for geting projects
 - Geting Project
 - Geting Project schemas whcih can be for example (visas,general-contnet) ..ets
 - Selecting a schema id  to get the data stored for this schema or category i do not know the term to use its noth schmea nor either catagory
 - Geting all the data for it 
 
 Endpoing : GET /api/projects/:uuid/:schema_data_stored_for_this (like visa , ..ets)

there for requested content becom much direct and give us the dynmicla API in ease .
the visa,generla-cotnetn becoms no need to direct API. 
1. **Build REST API** (FastAPI or similar)
   - Endpoint: GET /api/visas
   - Endpoint: GET /api/general-content
   - Endpoint: GET /api/countries
   - Endpoint: GET /api/stats

The above comment affect the filltering i have no idea how to slove it since we are strict filtering there is no truth with the schma if we continure like this

2. **Add Filtering & Pagination**
   - Filter by country, category
   - Paginate results (limit, offset)
   - Return JSON format

3. **Test API**
   - Use Postman or curl
   - Verify responses correct
   - Check performance (< 200ms)

### Phase 4: Manual Entry Tools

**Goal**: Allow staff to add data manually

I thnik all the data input need to follow a strict pattren 

Data -> Extract ->  Validate -> Store -> Admin Interface

So in the extract
- We need to know what is the ouput we need to select the schmea we want to extract to 
**Logical Steps**:

1. **Build Upload Interface**
   - Form for PDF upload
   - Form for manual visa entry
   - CSV import functionality

2. **Process Manual Data**
   - Same classification pipeline
   - Same validation rules
   - Store in same tables

3. **Admin Interface**
   - View collected data
   - Edit/delete entries
   - See validation results

### Phase 5: Automation & Scheduling

**Goal**: Keep data fresh automatically

**Logical Steps**:

1. **Schedule Crawls**
   - Weekly: Re-crawl all countries
   - Daily: Check for updates (if RSS available)
   - Cron job or scheduler

2. **Version Tracking**
   - Detect changes (compare to previous version)
   - Mark old data as not latest
   - Store new version

3. **Notifications**
   - Alert when significant change detected
   - Email/log major policy updates

---

## 🔌 Integration Points

### How Other Components Use Data Pool

**RAG Component Integration**:

```
Option 1: Direct Database Read
├─ RAG Component reads SQLite file directly (read-only)
├─ Fast, no API overhead
└─ Requires both components on same filesystem

Option 2: API Consumption
├─ RAG Component calls GET /api/visas
├─ Fetches data via HTTP
└─ Components can be on different servers
```

**Client System Integration**:

```
Option: API Consumption Only
├─ Client System calls GET /api/visas (for browsing data)
├─ Displays visa options to staff
└─ Client System never writes to Data Pool
```

### API Contract Guarantees

Data Pool Component guarantees:

✅ **Data Format**: JSON responses following documented schema
✅ **Data Quality**: Only data with quality_score > 70% returned
✅ **Data Freshness**: Timestamps on all data (clients can check staleness)
✅ **Data Completeness**: Required fields always present
✅ **API Stability**: Endpoints don't break (versioned if changes needed)

---

## 📊 Success Metrics

### Data Collection Metrics

**Volume**:
- ✅ 200+ pages per country
- ✅ 50+ visa programs per country
- ✅ 20+ general content items per country
- ✅ 5+ countries covered

**Quality**:
- ✅ Data quality average > 90%
- ✅ < 10% items flagged for manual review
- ✅ 100% of visas have required fields

**Freshness**:
- ✅ Data updated weekly (automated crawl)
- ✅ Changes detected within 7 days
- ✅ Version history tracked

### API Performance Metrics

- ✅ Response time < 200ms (p95)
- ✅ API uptime > 99%
- ✅ Can handle 100+ requests/minute

---

## 🎯 Key Decisions

### Why SQLite?
- ✅ Zero configuration (no database server)
- ✅ Fast for read-heavy workload (perfect for RAG data source)
- ✅ Easy backups (copy file)
- ✅ Sufficient for < 1M records
- ⚠️ Not ideal for high concurrent writes (but Data Pool writes are batch/scheduled)

### Why Playwright for Crawling?
- ✅ Bypasses bot detection (acts like real browser)
- ✅ Executes JavaScript (handles modern websites)
- ✅ Reliable for government sites
- ⚠️ Slower than simple HTTP (but accuracy > speed for domain data)

### Why LLM for Classification?
- ✅ Flexible (adapts to different page structures)
- ✅ Accurate (understands context, not just patterns)
- ✅ Low maintenance (no need to write scrapers for each site)
- ⚠️ API costs (mitigated by using cheap models like GPT-3.5)

---

## 🚀 Getting Started

### Minimum Viable Data Pool

**Week 1 Goal**: Collect and structure data for 1 country

1. Build crawler (Playwright)
2. Crawl Canada (100 pages)
3. Build classifier (LLM-based)
4. Extract 20+ visas
5. Store in SQLite
6. Verify data quality manually

**Week 2 Goal**: Expose data via API

1. Build FastAPI endpoints
2. GET /api/visas working
3. Test with Postman
4. RAG Component can consume

**Week 3+**: Scale and automate

1. Add more countries
2. Automate weekly crawls
3. Build admin interface
4. Add manual entry tools

---

## 📋 Summary

**Data Pool Component = Foundation of RAG System**

- Controls ALL immigration domain data
- Feeds data to RAG Component (via file or API)
- Provides standalone value (data API)
- Independent component (works without RAG or Client System)
- Critical for system success (garbage in = garbage out)

**Remember**:
> "To build domain-specific RAG, you MUST obtain ALL available data about the domain"

Data Pool's job is to make sure we have **ALL** the data, **structured** correctly, with **quality** validated.

---

**Next**: [COMPONENT_2_RAG.md](./COMPONENT_2_RAG.md) - How RAG uses this data to provide intelligence
