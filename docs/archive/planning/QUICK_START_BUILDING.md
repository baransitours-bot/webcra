# Quick Start - Building Case Manager

**Get started building the Case Manager system in 5 minutes**

---

## 📋 Prerequisites

- Existing immigration-crawler-demo system working
- Python 3.9+
- Git

---

## 🚀 Setup (5 minutes)

### 1. Install New Dependencies

```bash
# Encryption library for credentials
pip install cryptography

# PDF text extraction (for data import later)
pip install pypdf2 pdfplumber

# Update requirements
pip freeze > requirements.txt
```

### 2. Create Encryption Key

```bash
# Generate encryption key for credential storage
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Add to `.env`:
```bash
# Add this line to .env
CREDENTIAL_ENCRYPTION_KEY=<paste_key_here>
```

### 3. Create Directory Structure

```bash
# Create new service directories
mkdir -p services/case_manager/components
mkdir -p services/client_manager/components
mkdir -p services/visa_manager
mkdir -p services/data_import
mkdir -p tests/test_case_manager
mkdir -p tests/integration
mkdir -p data/cases
```

### 4. Create __init__.py Files

```bash
touch services/case_manager/__init__.py
touch services/case_manager/components/__init__.py
touch services/client_manager/__init__.py
touch services/client_manager/components/__init__.py
touch services/visa_manager/__init__.py
touch services/data_import/__init__.py
touch tests/test_case_manager/__init__.py
```

---

## 📚 Read Documentation

Before coding, read these in order:

1. **CASE_MANAGER_MASTER_PLAN.md** - Complete plan (15 min read)
2. **COMPONENT_DIAGRAM.md** - Visual architecture (5 min read)
3. **BUILD_PROGRESS.md** - Current status (2 min read)

---

## 🏗️ Start Building: Phase 1, Day 1

### Task 1: Enhanced Client Model (30 minutes)

**File:** `shared/models.py`

**What to do:**
1. Open `shared/models.py`
2. Add `Client` dataclass (see Master Plan, section C1)
3. Include all fields: basic info, contact, credentials, notes
4. Add methods: `from_db_row()`, `to_dict()`, `to_user_profile()`

**Test:**
```python
# Quick test in Python REPL
from shared.models import Client

client = Client(
    full_name="John Doe",
    primary_email="john@example.com",
    education="bachelors",
    work_experience_years=5
)

print(client.to_dict())
```

**Mark complete in BUILD_PROGRESS.md:**
```markdown
- [x] C1: Enhanced Client Model
```

---

### Task 2: Credential Manager (45 minutes)

**File:** `shared/credential_manager.py` (NEW)

**What to do:**
1. Create new file `shared/credential_manager.py`
2. Implement `CredentialManager` class (see Master Plan, section C2)
3. Methods: `encrypt_password()`, `decrypt_password()`
4. Load encryption key from `.env`

**Test:**
```python
# Test encryption/decryption
from shared.credential_manager import CredentialManager

cm = CredentialManager()
encrypted = cm.encrypt_password("MySecretPass123")
print(f"Encrypted: {encrypted}")

decrypted = cm.decrypt_password(encrypted)
print(f"Decrypted: {decrypted}")
assert decrypted == "MySecretPass123"
```

**Mark complete:**
```markdown
- [x] C2: Client Credentials Storage
```

---

### Task 3: Database Schema (60 minutes)

**File:** `shared/database.py`

**What to do:**
1. Open `shared/database.py`
2. Add table creation methods (see Master Plan, section I3)
3. Tables: `clients`, `client_credentials`, `document_templates`, `cases`, `case_items`, `case_history`
4. Add indexes
5. Create migration function

**Code:**
```python
# In Database class

def create_case_manager_tables(self):
    """Create tables for case manager system"""

    # Clients table
    self.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            date_of_birth TEXT,
            ...
        )
    """)

    # Client credentials table
    self.execute("""
        CREATE TABLE IF NOT EXISTS client_credentials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            portal_name TEXT NOT NULL,
            username TEXT,
            password_encrypted TEXT,
            ...
        )
    """)

    # ... more tables

    # Create indexes
    self.execute("CREATE INDEX IF NOT EXISTS idx_clients_status ON clients(status)")
    # ... more indexes
```

**Test:**
```python
# Run migration
from shared.database import Database

db = Database()
db.create_case_manager_tables()

# Verify tables exist
import sqlite3
conn = sqlite3.connect('data/immigration.db')
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print(f"Tables: {tables}")

# Should include: clients, client_credentials, cases, case_items, etc.
```

**Mark complete:**
```markdown
- [x] I3: Database Schema (create tables)
```

---

## ✅ Day 1 Complete!

You should now have:
- ✅ Enhanced Client model
- ✅ Credential encryption working
- ✅ Database tables created

**Next:** Continue with Phase 1, Day 3-4 (Repositories)

---

## 🔄 Daily Workflow

### Morning
1. Check `BUILD_PROGRESS.md` - what's next?
2. Read component details in `CASE_MANAGER_MASTER_PLAN.md`
3. Check `COMPONENT_DIAGRAM.md` for dependencies

### Coding
1. Create file (or open existing)
2. Write code following architecture pattern
3. Add docstrings
4. Write unit test
5. Run test: `python -m pytest tests/test_case_manager/test_<component>.py -v`

### Evening
1. Mark tasks complete in `BUILD_PROGRESS.md`
2. Update overall progress percentage
3. Add any issues/blockers
4. Commit code:
   ```bash
   git add .
   git commit -m "Complete C1: Enhanced Client Model"
   git push
   ```

---

## 🧪 Testing Strategy

### Unit Tests (Write as you build)

**Location:** `tests/test_case_manager/`

**Example:**
```python
# tests/test_case_manager/test_models.py

import pytest
from shared.models import Client

def test_client_creation():
    """Test creating client with all fields"""
    client = Client(
        full_name="John Doe",
        primary_email="john@example.com",
        education="bachelors"
    )

    assert client.full_name == "John Doe"
    assert client.education == "bachelors"

def test_client_to_dict():
    """Test converting client to dictionary"""
    client = Client(full_name="John Doe")
    data = client.to_dict()

    assert isinstance(data, dict)
    assert data['full_name'] == "John Doe"

def test_client_from_db_row():
    """Test creating client from database row"""
    row = {
        'id': 1,
        'full_name': 'John Doe',
        'primary_email': 'john@example.com',
        'language_scores': '{"ielts": 7.0}'
    }

    client = Client.from_db_row(row)

    assert client.id == 1
    assert client.full_name == "John Doe"
    assert isinstance(client.language_scores, dict)
```

**Run tests:**
```bash
python -m pytest tests/test_case_manager/ -v
```

### Integration Tests (Write at end of each phase)

**Location:** `tests/integration/`

**Example:**
```python
# tests/integration/test_case_creation_flow.py

def test_full_case_creation():
    """Test complete case creation flow"""

    # 1. Create client
    client_repo = ClientRepository()
    client = Client(full_name="John Doe", primary_email="john@example.com")
    client_id = client_repo.create_client(client)

    # 2. Get visa
    visa_repo = VisaRepository()
    visa = visa_repo.get_visa_by_type("Skilled Worker")

    # 3. Create case
    case_service = CaseManagerService()
    case = case_service.create_case(client_id, visa.id)

    # 4. Verify case created
    assert case.id is not None
    assert case.client_id == client_id
    assert case.visa_id == visa.id

    # 5. Verify items auto-generated
    items = case_service.get_case_items(case.id)
    assert len(items) > 0

    # Should have documents, requirements, fees
    doc_items = [i for i in items if i.item_type == 'document']
    req_items = [i for i in items if i.item_type == 'requirement']
    fee_items = [i for i in items if i.item_type == 'fee']

    assert len(doc_items) > 0
    assert len(req_items) > 0
    assert len(fee_items) > 0
```

---

## 📖 Code Standards

### Follow Engine/Fuel Pattern

```python
# ❌ WRONG: Engine accessing database directly
class CaseManagerEngine:
    def create_case(self, client_id: int):
        db = Database()
        db.insert(...)  # NO!

# ✅ CORRECT: Engine uses repository
class CaseManagerEngine:
    def __init__(self, config: dict, repository: CaseRepository):
        self.repo = repository  # Use repository

    def create_case(self, client_id: int):
        self.repo.save_case(...)  # YES!
```

### Add Docstrings

```python
def create_case(self, client_id: int, visa_id: int) -> Case:
    """
    Create new case and auto-generate items from visa data.

    Steps:
    1. Get visa and client data
    2. Create case object
    3. Generate document items from visa.documents_required
    4. Generate requirement items from visa.requirements
    5. Validate profile against requirements

    Args:
        client_id: ID of client
        visa_id: ID of visa to apply for

    Returns:
        Case: Created case with auto-generated items

    Raises:
        ValueError: If client or visa not found

    Example:
        >>> engine = CaseManagerEngine(config, repo)
        >>> case = engine.create_case(client_id=1, visa_id=5)
        >>> print(f"Created case: {case.id}")
    """
    pass
```

### Type Hints

```python
from typing import List, Dict, Optional

def get_case(self, case_id: str) -> Optional[Case]:
    """Get case by ID"""
    pass

def get_all_cases(self, status: str = None) -> List[Case]:
    """Get all cases"""
    pass

def get_case_summary(self, case_id: str) -> Dict:
    """Get case summary"""
    pass
```

---

## 🐛 Debugging Tips

### Check Database

```bash
# Open database
sqlite3 data/immigration.db

# List tables
.tables

# View table schema
.schema clients

# Query data
SELECT * FROM clients LIMIT 5;

# Exit
.quit
```

### Check Logs

```python
from shared.logger import setup_logger

logger = setup_logger('case_manager_engine')
logger.debug(f"Creating case for client_id={client_id}")
logger.info("Case created successfully")
logger.error(f"Failed to create case: {error}")
```

### Test in REPL

```python
# Start Python REPL
python

# Import and test
from services.case_manager.repository import CaseRepository
repo = CaseRepository()
cases = repo.get_all_cases()
print(f"Found {len(cases)} cases")
```

---

## 📞 Get Help

**Questions?**
1. Check `CASE_MANAGER_MASTER_PLAN.md` - Component Details section
2. Look at existing services (crawler, classifier) for patterns
3. Check `COMPONENT_DIAGRAM.md` for dependencies
4. Review `docs/claude-references/` for architecture guides

**Stuck?**
- Add issue to `BUILD_PROGRESS.md` - Issues & Blockers section
- Review similar code in existing services
- Test each component in isolation first

---

## 🎯 Success Criteria

**Phase 1 Complete When:**
- [ ] Can create client programmatically
- [ ] Can save encrypted credential
- [ ] Can create case programmatically
- [ ] Case auto-generates items from visa data
- [ ] All data visible in database
- [ ] Unit tests pass

**System Complete When:**
- [ ] Staff can create/edit clients via UI
- [ ] Staff can create/manage cases via UI
- [ ] Staff can upload documents dynamically
- [ ] Staff can track progress through 6 steps
- [ ] Staff can use Assistant/Matcher with case profile
- [ ] Staff can create visas manually
- [ ] Staff can import data from PDF/CSV
- [ ] All tests pass
- [ ] Documentation complete

---

**Now get building! Start with Phase 1, Day 1 above.** 🚀
