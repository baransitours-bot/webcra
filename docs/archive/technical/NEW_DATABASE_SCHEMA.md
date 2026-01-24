# New Database Schema for Modern Features

## Overview

Adding proper database storage for:
1. **Embeddings** - Vector embeddings with versioning
2. **Query Logs** - Track what context was sent to LLM for each query
3. **Chat Sessions** - Persistent conversation history
4. **Chat Messages** - Individual messages in conversations

---

## 1. Embeddings Table

**Purpose:** Store vector embeddings in database (not cache files)

```sql
CREATE TABLE embeddings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Content reference
    content_type TEXT NOT NULL,        -- 'visa' or 'general_content'
    content_id INTEGER NOT NULL,       -- ID of the visa or general_content

    -- Embedding data
    embedding BLOB NOT NULL,           -- Pickled numpy array
    embedding_dim INTEGER NOT NULL,    -- Dimension (384 for all-MiniLM-L6-v2)

    -- Model info
    model_name TEXT NOT NULL,          -- 'all-MiniLM-L6-v2'
    model_version TEXT,                -- Model version if available

    -- Versioning
    version INTEGER NOT NULL DEFAULT 1,
    is_latest INTEGER NOT NULL DEFAULT 1,  -- 0 or 1

    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT DEFAULT 'system',

    -- Indexes
    UNIQUE(content_type, content_id, version)
);

CREATE INDEX idx_embeddings_latest ON embeddings(content_type, content_id, is_latest);
CREATE INDEX idx_embeddings_version ON embeddings(version);
```

**Benefits:**
- ✅ Proper database storage (not files)
- ✅ Versioning support
- ✅ Can track which model created embeddings
- ✅ Can have multiple versions and select which to use
- ✅ Integrates with existing versioning system

---

## 2. Query Logs Table

**Purpose:** Log every Assistant query with full context sent to LLM

```sql
CREATE TABLE query_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Query info
    query TEXT NOT NULL,               -- User's question
    user_profile TEXT,                 -- JSON of user profile if provided

    -- Context sent to LLM
    visas_context TEXT,                -- JSON array of visas sent to LLM
    general_context TEXT,              -- JSON array of general content sent to LLM
    full_context TEXT,                 -- Full formatted context string

    -- LLM details
    llm_provider TEXT,                 -- 'openai' or 'openrouter'
    llm_model TEXT,                    -- Model used
    system_prompt TEXT,                -- System prompt used

    -- Response
    answer TEXT,                       -- LLM's answer

    -- Metadata
    embedding_version INTEGER,         -- Which embedding version was used
    retrieval_method TEXT,             -- 'enhanced' or 'basic'
    tokens_used INTEGER,               -- Total tokens if available
    response_time_ms INTEGER,          -- How long it took

    -- Status
    status TEXT DEFAULT 'success',     -- 'success', 'error', 'timeout'
    error_message TEXT,                -- Error details if failed

    -- Session tracking
    session_id TEXT,                   -- Link to chat session if part of conversation

    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_query_logs_session ON query_logs(session_id);
CREATE INDEX idx_query_logs_created ON query_logs(created_at);
```

**Benefits:**
- ✅ See exactly what context was sent for each query
- ✅ Debug why certain answers were given
- ✅ Track LLM usage and performance
- ✅ Audit trail for compliance

---

## 3. Chat Sessions Table

**Purpose:** Track conversation sessions

```sql
CREATE TABLE chat_sessions (
    id TEXT PRIMARY KEY,               -- UUID

    -- Session metadata
    title TEXT,                        -- Auto-generated or user-set
    user_profile TEXT,                 -- JSON of user profile for this session

    -- Configuration for this session
    config TEXT,                       -- JSON of session-specific config
                                       -- (LLM model, temperature, embedding version, etc.)

    -- Status
    is_active INTEGER DEFAULT 1,      -- 0 or 1
    message_count INTEGER DEFAULT 0,

    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_message_at TIMESTAMP
);

CREATE INDEX idx_sessions_active ON chat_sessions(is_active, updated_at DESC);
```

**Benefits:**
- ✅ Persistent conversation history
- ✅ Session-specific configuration
- ✅ Can resume conversations
- ✅ Track conversation metadata

---

## 4. Chat Messages Table

**Purpose:** Store individual messages in conversations

```sql
CREATE TABLE chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Session reference
    session_id TEXT NOT NULL,

    -- Message data
    role TEXT NOT NULL,                -- 'user' or 'assistant'
    content TEXT NOT NULL,             -- Message content

    -- Context (for assistant messages)
    context_visas TEXT,                -- JSON of visas used for this response
    context_general TEXT,              -- JSON of general content used
    query_log_id INTEGER,              -- Link to query_logs for full details

    -- Metadata
    tokens INTEGER,                    -- Token count
    model_used TEXT,                   -- Which LLM model generated this

    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (query_log_id) REFERENCES query_logs(id)
);

CREATE INDEX idx_messages_session ON chat_messages(session_id, created_at);
CREATE INDEX idx_messages_role ON chat_messages(role);
```

**Benefits:**
- ✅ Full conversation history
- ✅ Links to query logs for debugging
- ✅ Can replay conversations
- ✅ Track token usage per message

---

## 5. Migration Strategy

### Phase 1: Add New Tables
```python
def upgrade_database_for_modern_features():
    """Add new tables without breaking existing data"""
    db = Database()

    # Add embeddings table
    db.execute(CREATE_EMBEDDINGS_TABLE)

    # Add query_logs table
    db.execute(CREATE_QUERY_LOGS_TABLE)

    # Add chat_sessions table
    db.execute(CREATE_CHAT_SESSIONS_TABLE)

    # Add chat_messages table
    db.execute(CREATE_CHAT_MESSAGES_TABLE)

    # Migrate existing cache to database
    migrate_embeddings_from_cache()
```

### Phase 2: Migrate Embeddings
```python
def migrate_embeddings_from_cache():
    """Move embeddings from .pkl files to database"""

    # Load visa embeddings cache
    if visa_cache_exists():
        visa_embeddings = load_pickle(visa_cache)
        for visa_id, data in visa_embeddings.items():
            save_embedding_to_db(
                content_type='visa',
                embedding=data['embedding'],
                visa=data['visa']
            )

    # Load general content embeddings cache
    if general_cache_exists():
        general_embeddings = load_pickle(general_cache)
        for content_id, data in general_embeddings.items():
            save_embedding_to_db(
                content_type='general_content',
                embedding=data['embedding'],
                content=data['content']
            )

    # Delete old cache files
    delete_cache_files()
```

---

## 6. API Changes

### Embeddings API
```python
class EmbeddingsRepository:
    def save_embedding(self, content_type, content_id, embedding, model_name):
        """Save embedding to database with versioning"""

    def get_embeddings(self, content_type, version='latest'):
        """Get embeddings by version"""

    def get_embedding_versions(self):
        """List all embedding versions"""

    def set_latest_version(self, version):
        """Mark version as latest"""
```

### Query Logs API
```python
class QueryLogRepository:
    def log_query(self, query, context, response, metadata):
        """Log a query with full context"""

    def get_query_logs(self, session_id=None, limit=100):
        """Get query history"""

    def get_query_details(self, query_id):
        """Get full details of a specific query"""
```

### Chat Sessions API
```python
class ChatRepository:
    def create_session(self, config=None):
        """Create new chat session"""

    def save_message(self, session_id, role, content, context=None):
        """Save message to session"""

    def get_session_messages(self, session_id):
        """Get all messages in session"""

    def update_session_config(self, session_id, config):
        """Update session-specific config"""
```

---

## 7. UI Components

### Embedding Version Selector
```python
# In Assistant page
st.sidebar.selectbox(
    "Embedding Version",
    options=get_embedding_versions(),
    help="Select which embedding version to use for semantic search"
)
```

### Query Log Viewer
```python
# New page: Query Logs
with st.expander("Query Details"):
    st.json(query_log.visas_context)
    st.json(query_log.general_context)
    st.code(query_log.full_context)
```

### Session Config Modal
```python
# In Assistant page
if st.button("⚙️", key="session_config"):
    with st.popover("Session Settings"):
        model = st.selectbox("LLM Model", models)
        temp = st.slider("Temperature", 0.0, 1.0)
        embedding_v = st.selectbox("Embedding Version", versions)

        if st.button("Save for This Session"):
            update_session_config(session_id, {
                'model': model,
                'temperature': temp,
                'embedding_version': embedding_v
            })
```

---

## 8. Streaming Implementation

### LLM Client Changes
```python
class LLMClient:
    def chat(self, messages, stream=False):
        """Support streaming responses"""
        if stream:
            return self._chat_stream(messages)
        else:
            return self._chat_complete(messages)

    def _chat_stream(self, messages):
        """Yield tokens as they arrive"""
        for chunk in openai.chat.completions.create(
            model=self.model,
            messages=messages,
            stream=True
        ):
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
```

### UI Streaming Display
```python
# In Assistant page
response_placeholder = st.empty()
full_response = ""

for chunk in llm_client.chat(messages, stream=True):
    full_response += chunk
    response_placeholder.markdown(full_response + "▌")  # Cursor effect

response_placeholder.markdown(full_response)  # Final without cursor
```

---

## Summary

**Database Changes:**
- 4 new tables: `embeddings`, `query_logs`, `chat_sessions`, `chat_messages`
- All with proper indexing and foreign keys
- Versioning support throughout

**Benefits:**
✅ Embeddings in database (not cache files)
✅ Full query logging with context
✅ Persistent chat history
✅ Session-specific configuration
✅ Streaming responses
✅ Modern chat UX

**Migration:**
- Backward compatible
- Migrate existing cache to database
- No data loss
