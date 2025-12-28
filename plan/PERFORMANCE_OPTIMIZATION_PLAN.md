# PERFORMANCE OPTIMIZATION PLAN
**System:** Immigration Crawler Demo - AI Assistant
**Created:** 2025-11-30
**Status:** READY FOR EXECUTION

---

## 🎯 GOAL
Dramatically improve system speed across all services while maintaining functionality.

---

## 📊 CURRENT PERFORMANCE ISSUES (From Logs Analysis)

### Critical Issues:
1. **Assistant Engine initialized 6+ times per request** ❌
   - Every Streamlit interaction creates new engine
   - LLM client re-initialized each time
   - Embeddings re-loaded from DB repeatedly

2. **Embeddings loaded from database on EVERY query** ⚠️
   - Takes 2-3 seconds each time
   - 385 items loaded repeatedly
   - No session-level caching

3. **Multiple duplicate initializations in parallel** 🔴
   - Logs show 4-6x duplicate initialization messages
   - Streamlit re-running components unnecessarily

4. **Enhanced retriever re-indexes frequently** ⚠️
   - "⚠️ Embeddings not cached. Indexing content..."
   - Happens on every Assistant page interaction

5. **No connection pooling for database** ⚠️
   - New connection per query
   - SQLite overhead on every call

---

## 🔧 OPTIMIZATION PLAN BY SERVICE

---

### 1️⃣ ASSISTANT SERVICE (HIGHEST PRIORITY)
**Current Speed:** 10-15 seconds per query
**Target Speed:** 1-3 seconds per query

#### Issues:
- Engine initialized on every request
- Embeddings loaded from DB each time
- LLM client re-created repeatedly
- No caching of retriever instances

#### Optimizations:

**A. Session-Level Caching (CRITICAL)**
- Cache `AssistantEngine` in `st.session_state`
- Cache `EnhancedRetriever` with loaded embeddings
- Cache `LLMClient` instance
- Only reinitialize when config changes

**B. Embeddings In-Memory Cache**
- Load embeddings ONCE per session
- Keep in `st.session_state['embeddings_cache']`
- Add `@st.cache_resource` decorator for retriever
- Lazy load model (already done, verify)

**C. Reduce Duplicate Initializations**
- Use `@st.cache_resource` for expensive objects
- Prevent Streamlit re-runs with proper state management
- Add initialization guards

**D. Async LLM Calls (Future)**
- Stream responses (already implemented)
- Pre-warm LLM connection
- Connection pooling if using API

#### Files to Modify:
- `pages/4_💬_Assistant.py` - Add session caching
- `services/assistant/engine.py` - Add initialization guards
- `services/assistant/enhanced_retriever.py` - Add @st.cache_resource
- `services/assistant/embeddings.py` - Optimize loading

#### Expected Improvement: **70-80% faster** (10s → 2-3s)

---

### 2️⃣ EMBEDDINGS SERVICE
**Current Speed:** 2-3 seconds to load from DB
**Target Speed:** < 100ms (after first load)

#### Issues:
- No in-memory persistence across requests
- Re-loads 385 embeddings every query
- Database queries not optimized

#### Optimizations:

**A. Single Global Instance**
- Use `@st.cache_resource` for SemanticRetriever
- Load once, reuse forever
- Clear only on explicit user action

**B. Optimized Database Loading**
- Batch fetch all embeddings in 1 query (already done)
- Index by content_id for O(1) lookup
- Use prepared statements

**C. Lazy Model Loading**
- Already implemented, verify it works
- Model should load once per app lifecycle

#### Files to Modify:
- `services/assistant/embeddings.py` - Add singleton pattern
- `pages/4_💬_Assistant.py` - Use cached instance

#### Expected Improvement: **95% faster** after first load (3s → 100ms)

---

### 3️⃣ DATABASE SERVICE
**Current Speed:** Multiple connections per request
**Target Speed:** Single connection pool

#### Issues:
- New SQLite connection per query
- No connection pooling
- Repeated database file opens

#### Optimizations:

**A. Connection Pooling**
- Create connection pool in Database class
- Reuse connections across queries
- Close pool only on shutdown

**B. Prepared Statements**
- Cache compiled SQL queries
- Use parameterized queries everywhere

**C. Batch Operations**
- Group multiple queries when possible
- Use transactions for multi-step operations

#### Files to Modify:
- `shared/database.py` - Add connection pool
- All repository files - Use pooled connections

#### Expected Improvement: **30-40% faster** DB operations

---

### 4️⃣ CRAWLER SERVICE (Browser Mode)
**Current Speed:** Very slow (1-2 pages per minute)
**Target Speed:** 5-10 pages per minute

#### Issues:
- Browser startup/shutdown overhead
- Synchronous page loading
- No parallel crawling

#### Optimizations:

**A. Browser Instance Reuse**
- Keep browser alive between countries
- Reuse context instead of recreating
- Close only when crawl complete

**B. Parallel Page Crawling**
- Use browser contexts for parallel tabs
- Process multiple URLs simultaneously
- Async page loading with playwright

**C. Smart Waiting**
- Reduce wait times for static pages
- Use `waitUntil: 'domcontentloaded'` instead of 'networkidle'
- Skip waiting for non-critical resources

#### Files to Modify:
- `services/crawler/browser_engine.py` - Optimize browser lifecycle
- `services/crawler/interface.py` - Add parallel processing

#### Expected Improvement: **3-5x faster** (browser mode)

---

### 5️⃣ CLASSIFIER SERVICE
**Current Speed:** 2-5 minutes per page
**Target Speed:** 30-60 seconds per page

#### Issues:
- Sequential processing of pages
- LLM calls are slow
- No batch processing

#### Optimizations:

**A. Parallel Classification**
- Process multiple pages in parallel
- Use ThreadPoolExecutor for LLM calls
- Batch database saves

**B. Smart Chunking**
- Reduce HTML sent to LLM (already doing some)
- Extract only relevant sections
- Pre-filter obvious non-visa content

**C. Streaming LLM Responses**
- Use streaming for faster perceived speed
- Process partial results as they arrive

#### Files to Modify:
- `services/classifier/engine.py` - Add parallel processing
- `services/classifier/interface.py` - Batch operations

#### Expected Improvement: **50-70% faster** with parallel processing

---

### 6️⃣ STREAMLIT UI OPTIMIZATIONS
**Current Speed:** Page loads take 5-10 seconds
**Target Speed:** < 2 seconds

#### Issues:
- Entire page re-runs on every interaction
- No fragment caching
- Expensive computations in main thread

#### Optimizations:

**A. Use @st.cache_data and @st.cache_resource**
- Cache expensive data fetches
- Cache component initialization
- Clear cache only when needed

**B. Use st.fragments (Streamlit 1.33+)**
- Isolate interactive components
- Prevent full page reruns
- Update only changed sections

**C. Lazy Loading**
- Load data only when tabs are opened
- Defer heavy computations
- Show placeholders while loading

**D. Reduce Logging in Production**
- Logs slow down UI rendering
- Move to async logging
- Reduce log verbosity

#### Files to Modify:
- All `pages/*.py` files
- Add caching decorators
- Implement fragments

#### Expected Improvement: **60-80% faster** page interactions

---

## 📋 EXECUTION ORDER (PRIORITY)

### Phase 1: Quick Wins (1-2 hours) 🔥
**Target: 50% speed improvement**
**Status: ✅ COMPLETED**

1. ✅ **DONE** - Session-level caching to Assistant page
   - Added `@st.cache_resource` for controller
   - Added `get_or_create_engine()` using `st.session_state`
   - Engine now reused across requests (no re-initialization!)
   - **File:** `pages/4_💬_Assistant.py`

2. ✅ **DONE** - Global cached retriever with embeddings
   - Added `get_cached_retriever()` singleton in engine.py
   - Retriever shared across ALL engines
   - Embeddings loaded once, reused forever
   - **Files:** `services/assistant/engine.py`

3. ✅ **DONE** - Fixed duplicate initializations
   - Enhanced retriever checks if embeddings already in memory
   - Fast path: INSTANT if already loaded
   - Eliminated repeated "Indexing content" messages
   - **File:** `services/assistant/enhanced_retriever.py`

4. ⏳ **TODO** - Optimize database connections
   - Add simple connection caching (deferred to Phase 2)

**Changes Made:**
- `pages/4_💬_Assistant.py` - 3 locations updated (lines 42-61, 125-126, 163-164, 427-440)
- `services/assistant/engine.py` - Global retriever cache (lines 19-52, 104-107)
- `services/assistant/enhanced_retriever.py` - Memory check (lines 66-93)

---

### Phase 2: Deep Optimizations (2-4 hours) 🚀
**Target: 70-80% total improvement**

1. ✅ Database connection pooling
   - Create pool in shared/database.py

2. ✅ Parallel classifier processing
   - Add ThreadPoolExecutor

3. ✅ Browser crawler optimizations
   - Reuse browser contexts

4. ✅ Smart caching across all pages
   - Add @st.cache_data where needed

**Files:**
- `shared/database.py`
- `services/classifier/engine.py`
- `services/crawler/browser_engine.py`
- All `pages/*.py`

---

### Phase 3: Advanced (Future) 🔮
**Target: 90%+ total improvement**

1. ⏳ Async/await for I/O operations
2. ⏳ Redis caching layer
3. ⏳ Pre-compiled embeddings
4. ⏳ Background worker for heavy tasks
5. ⏳ Database indexing optimization

---

## 🎯 SUCCESS METRICS

### Before Optimization:
- ❌ Assistant query: **10-15 seconds**
- ❌ Page load: **5-10 seconds**
- ❌ Embeddings load: **2-3 seconds per query**
- ❌ Crawler: **1-2 pages/minute**
- ❌ Classifier: **2-5 minutes/page**

### After Phase 1:
- ✅ Assistant query: **3-5 seconds** (50-70% faster)
- ✅ Page load: **2-3 seconds** (60% faster)
- ✅ Embeddings load: **< 100ms** (95% faster after first)
- 🔄 Crawler: **1-2 pages/minute** (unchanged)
- 🔄 Classifier: **2-5 minutes/page** (unchanged)

### After Phase 2:
- ✅ Assistant query: **1-3 seconds** (80-90% faster)
- ✅ Page load: **< 2 seconds** (80% faster)
- ✅ Embeddings load: **< 50ms** (98% faster)
- ✅ Crawler: **5-10 pages/minute** (3-5x faster)
- ✅ Classifier: **30-90 seconds/page** (70-80% faster)

---

## 📝 IMPLEMENTATION NOTES

### Caching Strategy:
```python
# For data that changes per session
@st.cache_data
def load_data():
    return expensive_operation()

# For objects/resources (models, connections)
@st.cache_resource
def get_retriever():
    return SemanticRetriever()

# For session-specific state
if 'engine' not in st.session_state:
    st.session_state['engine'] = AssistantEngine(...)
```

### Parallel Processing:
```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(process_page, pages))
```

### Connection Pooling:
```python
class Database:
    _pool = None

    @classmethod
    def get_connection(cls):
        if cls._pool is None:
            cls._pool = create_pool()
        return cls._pool.get_connection()
```

---

## ⚠️ RISKS & MITIGATION

### Risks:
1. **Stale cache** - Data not updating
   - Mitigation: Add cache invalidation on data changes

2. **Memory usage** - Cached objects using too much RAM
   - Mitigation: Monitor memory, clear old caches

3. **Concurrency issues** - Race conditions
   - Mitigation: Use proper locking, test thoroughly

---

## 🔄 TESTING PLAN

### For Each Optimization:
1. ✅ Measure baseline speed
2. ✅ Implement optimization
3. ✅ Measure new speed
4. ✅ Verify functionality unchanged
5. ✅ Check for regressions
6. ✅ Document results

### Test Cases:
- Query assistant with cold start
- Query assistant after warm-up
- Load multiple pages in UI
- Crawl 10 pages
- Classify 5 pages
- Check memory usage

---

## 📈 PROGRESS TRACKING

- [ ] Phase 1 - Quick Wins
  - [ ] Assistant session caching
  - [ ] Embeddings @cache_resource
  - [ ] Fix duplicate init
  - [ ] Basic DB caching

- [ ] Phase 2 - Deep Optimizations
  - [ ] Connection pooling
  - [ ] Parallel classifier
  - [ ] Browser optimizations
  - [ ] UI caching

- [ ] Phase 3 - Advanced (Future)
  - [ ] Async operations
  - [ ] Redis layer
  - [ ] Background workers

---

**READY TO EXECUTE - START WITH PHASE 1**
