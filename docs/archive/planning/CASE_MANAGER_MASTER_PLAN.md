# Case Manager System - Master Plan

**Version:** 1.0
**Date:** 2024-12-02
**Status:** Planning Phase

---

## 📋 Table of Contents

1. [System Overview](#system-overview)
2. [Component Inventory](#component-inventory)
3. [Build Sequence](#build-sequence)
4. [Component Details](#component-details)
5. [Database Schema](#database-schema)
6. [API Reference](#api-reference)
7. [Testing Strategy](#testing-strategy)
8. [Documentation Standards](#documentation-standards)

---

## System Overview

### Purpose
Internal tool for tourism office staff to manage client visa applications. Leverages existing crawler, classifier, matcher, and assistant services.

### Key Features
- ✅ Enhanced client profiles (contacts, credentials, notes)
- ✅ Dynamic case management (auto-generated from visa data)
- ✅ Document upload system (multiple files, dynamic per visa)
- ✅ Linear progress tracking (6-step roadmap)
- ✅ Manual visa editing and data import
- ✅ Integration with existing services (Matcher, Assistant)

### Architecture
- **Pattern:** Engine/Fuel (4-layer architecture)
- **Database:** SQLite with versioning
- **UI:** Streamlit multi-page app
- **Integration:** Uses existing service APIs

---

## Component Inventory

### 🟢 Core Components (Must Build)

| # | Component | Purpose | Dependencies | Priority |
|---|-----------|---------|--------------|----------|
| C1 | Enhanced Client Model | Extended client data structure | None | P0 - Critical |
| C2 | Client Credentials Storage | Secure password storage | C1 | P0 - Critical |
| C3 | Client Repository | Database layer for clients | C1, C2 | P0 - Critical |
| C4 | Client Profile UI | Create/edit client profiles | C3 | P0 - Critical |
| C5 | Document Templates System | Define visa-specific docs | Existing Visa model | P0 - Critical |
| C6 | Case Model | Case data structure | C1, C5 | P0 - Critical |
| C7 | Case Repository | Database layer for cases | C6 | P0 - Critical |
| C8 | Case Manager Engine | Business logic | C7, Existing services | P0 - Critical |
| C9 | Case Manager Interface | Service + Controller | C8 | P0 - Critical |
| C10 | Case List UI | View all cases | C9 | P0 - Critical |
| C11 | Case Details UI | Single case view | C9 | P0 - Critical |
| C12 | Step Progress Tracker | Linear roadmap system | C6 | P1 - Important |
| C13 | Document Upload UI | Dynamic file upload | C5, C7 | P1 - Important |

### 🟡 Enhancement Components (Should Build)

| # | Component | Purpose | Dependencies | Priority |
|---|-----------|---------|--------------|----------|
| E1 | Visa Editor UI | Manual visa CRUD | Existing Visa model | P1 - Important |
| E2 | Data Import System | PDF/CSV/Text import | Existing Classifier | P1 - Important |
| E3 | Red Flags Engine | Auto-validation rules | C8, Existing Matcher | P2 - Nice to have |
| E4 | Payment Tracker | Fee tracking | C7 | P2 - Nice to have |
| E5 | Communication Log | Email/meeting notes | C3 | P2 - Nice to have |
| E6 | Timeline Manager | Important dates | C7 | P2 - Nice to have |

### 🔵 Integration Components (Modify Existing)

| # | Component | Purpose | Changes Needed | Priority |
|---|-----------|---------|----------------|----------|
| I1 | Assistant Service | Add profile selector | Add optional profile param | P0 - Critical |
| I2 | Matcher Service | Add profile selector | Add optional profile param | P0 - Critical |
| I3 | Database | Add new tables | See schema section | P0 - Critical |

---

## Build Sequence

### Phase 1: Foundation (Week 1)
**Goal:** Basic client and case management without UI

```
Day 1-2: Database & Models
├─ C1: Enhanced Client Model
├─ C2: Client Credentials Storage
├─ C6: Case Model
├─ C5: Document Templates System
└─ I3: Database Schema (create tables)

Day 3-4: Repository Layer
├─ C3: Client Repository
└─ C7: Case Repository

Day 5-7: Engine & Interface
├─ C8: Case Manager Engine
└─ C9: Case Manager Interface

✅ Deliverable: Working API to create cases, no UI yet
✅ Test: Create case programmatically, verify data in DB
```

### Phase 2: Basic UI (Week 2)
**Goal:** Staff can create/view clients and cases

```
Day 1-2: Client Management
└─ C4: Client Profile UI (create, edit, view)

Day 3-4: Case Management
├─ C10: Case List UI
└─ C11: Case Details UI (basic view)

Day 5-7: Integration
├─ I1: Assistant with profile selector
└─ I2: Matcher with profile selector

✅ Deliverable: Staff can create clients, create cases, use Assistant/Matcher
✅ Test: End-to-end workflow from client creation to eligibility check
```

### Phase 3: Documents & Progress (Week 3)
**Goal:** Upload documents and track progress

```
Day 1-3: Document System
├─ C5: Document Templates (complete implementation)
└─ C13: Document Upload UI (dynamic per visa)

Day 4-7: Progress Tracking
├─ C12: Step Progress Tracker
└─ Update C11: Case Details with roadmap

✅ Deliverable: Full linear workflow with document uploads
✅ Test: Complete case from start to finish
```

### Phase 4: Manual Data Management (Week 4)
**Goal:** Staff can manually edit visas and import data

```
Day 1-3: Visa Management
└─ E1: Visa Editor UI

Day 4-7: Data Import
└─ E2: Data Import System (PDF, CSV, text)

✅ Deliverable: Staff not dependent on crawler
✅ Test: Create visa manually, import from PDF
```

### Phase 5: Enhancements (Week 5+)
**Goal:** Polish and advanced features

```
Week 5:
├─ E3: Red Flags Engine
├─ E4: Payment Tracker
└─ E5: Communication Log

Week 6:
├─ E6: Timeline Manager
├─ Testing & bug fixes
└─ Documentation completion

✅ Deliverable: Production-ready system
✅ Test: Full regression testing
```

---

## Component Details

### C1: Enhanced Client Model

**Purpose:** Complete data structure for client information

**Files to Create:**
- `shared/models.py` (update existing file)

**Code Structure:**
```python
@dataclass
class Client:
    # Basic info
    id: Optional[int]
    full_name: str
    date_of_birth: str
    nationality: str
    passport_number: str
    passport_expiry: str

    # Contact
    primary_email: str
    secondary_email: str
    phone: str
    whatsapp: str
    address: str

    # Immigration accounts
    immigration_accounts: List[Dict]

    # Profile
    education: str
    work_experience_years: int
    language_scores: Dict
    marital_status: str
    dependents: List[Dict]

    # Financial
    funds_available: str
    payment_history: List[Dict]

    # Notes
    notes: str
    meeting_notes: List[Dict]
    communication_log: List[Dict]
    key_dates: List[Dict]

    # Metadata
    status: str
    created_at: str
    updated_at: str
    assigned_to: str

    # Methods
    @classmethod
    def from_db_row(cls, row: dict) -> 'Client'
    def to_dict(self) -> dict
    def to_user_profile(self) -> UserProfile  # Convert to matcher format
```

**Database Changes:**
- Update `clients` table (see Database Schema section)

**Testing Checklist:**
- [ ] Create client with all fields
- [ ] Create client with minimal fields
- [ ] Convert to/from database row
- [ ] Convert to UserProfile for Matcher
- [ ] Handle JSON fields correctly

**Documentation:**
- [ ] Class docstring
- [ ] Field descriptions
- [ ] Usage examples

---

### C2: Client Credentials Storage

**Purpose:** Securely store immigration portal login credentials

**Files to Create:**
- `shared/credential_manager.py` (new file)

**Code Structure:**
```python
class CredentialManager:
    """Encrypt/decrypt client credentials"""

    def __init__(self):
        self.encryption_key = self._load_or_create_key()

    def encrypt_password(self, password: str) -> str:
        """Encrypt password for storage"""
        pass

    def decrypt_password(self, encrypted: str) -> str:
        """Decrypt password for viewing"""
        pass

    def save_credential(self, client_id: int, portal: str,
                       username: str, password: str, **kwargs) -> int:
        """Save encrypted credential to database"""
        pass

    def get_credentials(self, client_id: int) -> List[Dict]:
        """Get all credentials for client (decrypted)"""
        pass

    def update_credential(self, credential_id: int, **updates):
        """Update credential"""
        pass

    def delete_credential(self, credential_id: int):
        """Delete credential"""
        pass
```

**Database Changes:**
- Create `client_credentials` table (see Database Schema)

**Security Requirements:**
- Use `cryptography` library (Fernet symmetric encryption)
- Store encryption key in `.env` file (not in code!)
- Key should be generated once and reused
- Never log decrypted passwords

**Testing Checklist:**
- [ ] Encrypt/decrypt password correctly
- [ ] Save credential to database
- [ ] Retrieve and decrypt credential
- [ ] Update credential
- [ ] Delete credential
- [ ] Handle multiple credentials per client

**Documentation:**
- [ ] Security model explanation
- [ ] How to generate encryption key
- [ ] How to backup credentials

---

### C3: Client Repository

**Purpose:** Database operations for clients

**Files to Create:**
- `services/client_manager/repository.py` (new file)

**Code Structure:**
```python
class ClientRepository:
    """Database layer for client operations"""

    def __init__(self):
        self.db = Database()
        self.credential_manager = CredentialManager()

    def create_client(self, client: Client) -> int:
        """Create new client, return ID"""
        pass

    def get_client(self, client_id: int) -> Optional[Client]:
        """Get client by ID"""
        pass

    def get_all_clients(self, status: str = 'active') -> List[Client]:
        """Get all clients, optionally filtered by status"""
        pass

    def update_client(self, client_id: int, updates: Dict) -> Client:
        """Update client fields"""
        pass

    def delete_client(self, client_id: int):
        """Soft delete (set status='inactive')"""
        pass

    def search_clients(self, query: str) -> List[Client]:
        """Search by name, email, passport number"""
        pass

    # Credential operations
    def save_credential(self, client_id: int, credential: Dict) -> int:
        """Save credential using CredentialManager"""
        pass

    def get_credentials(self, client_id: int) -> List[Dict]:
        """Get all credentials for client"""
        pass
```

**Dependencies:**
- C1: Client Model
- C2: CredentialManager
- shared/database.py

**Testing Checklist:**
- [ ] Create client
- [ ] Get client by ID
- [ ] Get all clients
- [ ] Update client
- [ ] Delete client (soft delete)
- [ ] Search clients
- [ ] Save/retrieve credentials
- [ ] Handle JSON fields correctly

**Documentation:**
- [ ] Method docstrings
- [ ] Usage examples
- [ ] Error handling

---

### C4: Client Profile UI

**Purpose:** Create and edit client profiles

**Files to Create:**
- `pages/9_👤_Client_Profiles.py` (new file)
- `services/client_manager/components/profile_form.py` (new file - reusable form)

**UI Structure:**
```
Page: 👤 Client Profiles

Tab 1: All Clients
├─ Search bar
├─ Filter by status (active, inactive)
├─ Table: Name, Email, Phone, Status, Cases, Actions
└─ [+ Create New Client]

Tab 2: Client Details (when client selected)
├─ Section: Basic Information
│   └─ Form fields (name, DOB, passport, etc.)
├─ Section: Contact Information
│   └─ Form fields (emails, phone, WhatsApp)
├─ Section: Immigration Accounts
│   ├─ List existing accounts
│   └─ [+ Add Account] with portal, username, password fields
├─ Section: Immigration Profile
│   └─ Form fields (education, experience, language)
├─ Section: Financial
│   └─ Funds, payment history
├─ Section: Notes & Communication
│   ├─ General notes textarea
│   ├─ Meeting notes (add/view)
│   └─ Communication log
├─ Section: Important Dates
│   └─ Add/edit key dates
└─ [💾 Save] [🗑️ Delete] [📋 View Cases]
```

**Code Structure:**
```python
# pages/9_👤_Client_Profiles.py

import streamlit as st
from services.client_manager.repository import ClientRepository

st.title("👤 Client Profiles")

tab1, tab2 = st.tabs(["All Clients", "Client Details"])

with tab1:
    # List all clients
    render_clients_list()

with tab2:
    if 'selected_client_id' in st.session_state:
        # Show client details form
        render_client_form(st.session_state.selected_client_id)
    else:
        st.info("Select a client from the list")
```

**Dependencies:**
- C3: ClientRepository

**Testing Checklist:**
- [ ] Create new client
- [ ] Edit existing client
- [ ] Add immigration account
- [ ] View stored passwords (decrypted)
- [ ] Add meeting notes
- [ ] Add important dates
- [ ] Search/filter clients
- [ ] Delete client

**Documentation:**
- [ ] User guide for creating clients
- [ ] Screenshots
- [ ] Field descriptions

---

### C5: Document Templates System

**Purpose:** Define required documents per visa type (dynamic per visa)

**Files to Create:**
- `shared/models.py` (update - add DocumentTemplate model)
- `services/visa_manager/repository.py` (new file - for template operations)

**Code Structure:**
```python
@dataclass
class DocumentTemplate:
    """Template for required document"""
    id: Optional[int]
    visa_id: int

    document_name: str
    category: str
    description: str

    required: bool
    multiple_files: bool
    max_files: int

    allowed_extensions: List[str]
    max_size_mb: int

    validation_rules: Dict
    instructions: str
    example_url: str

    @classmethod
    def from_db_row(cls, row: dict) -> 'DocumentTemplate'
    def to_dict(self) -> dict
```

**Database Changes:**
- Create `document_templates` table

**API Methods:**
```python
# In VisaRepository
def save_document_template(self, template: DocumentTemplate) -> int
def get_document_templates(self, visa_id: int) -> List[DocumentTemplate]
def update_document_template(self, template_id: int, updates: Dict)
def delete_document_template(self, template_id: int)
```

**Testing Checklist:**
- [ ] Create template
- [ ] Get templates for visa
- [ ] Update template
- [ ] Delete template
- [ ] Handle multiple files flag correctly

**Documentation:**
- [ ] Template model explanation
- [ ] How to define templates for new visa

---

### C6: Case Model

**Purpose:** Data structure for application case

**Files to Create:**
- `shared/models.py` (update - add Case and CaseItem models)

**Code Structure:**
```python
@dataclass
class Case:
    """Client application case"""
    id: str  # UUID
    client_id: int
    visa_id: int

    country: str
    visa_type: str

    status: str  # draft, active, submitted, approved, rejected
    progress_percent: int

    current_step: int
    steps: List[Dict]

    created_at: str
    updated_at: str
    submitted_at: Optional[str]

    @classmethod
    def from_db_row(cls, row: dict) -> 'Case'
    def to_dict(self) -> dict
    def get_current_step(self) -> Dict
    def can_proceed_to_step(self, step_number: int) -> bool

@dataclass
class CaseItem:
    """Generic item in case (document, requirement, fee)"""
    id: Optional[int]
    case_id: str

    item_type: str  # document, requirement, fee, task
    category: str
    title: str
    description: str

    required: bool
    source: str  # Where this came from

    status: str  # pending, in_progress, completed
    priority: int

    file_path: Optional[str]
    file_name: Optional[str]
    upload_date: Optional[str]

    validation_rule: Optional[str]
    validation_status: Optional[str]
    validation_message: Optional[str]

    completed_at: Optional[str]
    notes: str

    @classmethod
    def from_db_row(cls, row: dict) -> 'CaseItem'
    def to_dict(self) -> dict
```

**Database Changes:**
- Create `cases` table
- Create `case_items` table
- Create `case_history` table

**Testing Checklist:**
- [ ] Create case
- [ ] Create case item
- [ ] Convert to/from database
- [ ] Step progression logic
- [ ] Calculate overall progress

**Documentation:**
- [ ] Case lifecycle explanation
- [ ] Item types description
- [ ] Status transitions

---

### C7: Case Repository

**Purpose:** Database operations for cases

**Files to Create:**
- `services/case_manager/repository.py` (new file)

**Code Structure:**
```python
class CaseRepository:
    """Database layer for case operations"""

    def __init__(self):
        self.db = Database()

    # Case operations
    def create_case(self, case: Case) -> str:
        """Create case, return UUID"""
        pass

    def get_case(self, case_id: str) -> Optional[Case]:
        """Get case by ID"""
        pass

    def get_cases_by_client(self, client_id: int) -> List[Case]:
        """Get all cases for client"""
        pass

    def get_all_cases(self, status: str = None) -> List[Case]:
        """Get all cases, optionally filtered"""
        pass

    def update_case(self, case_id: str, updates: Dict) -> Case:
        """Update case fields"""
        pass

    def update_case_progress(self, case_id: str, progress: int):
        """Update progress percentage"""
        pass

    # Case item operations
    def save_case_item(self, item: CaseItem) -> int:
        """Save case item"""
        pass

    def get_case_items(self, case_id: str,
                       item_type: str = None) -> List[CaseItem]:
        """Get items for case, optionally filtered by type"""
        pass

    def update_case_item(self, item_id: int, updates: Dict) -> CaseItem:
        """Update item"""
        pass

    def delete_case_item(self, item_id: int):
        """Delete item"""
        pass

    # File operations
    def save_uploaded_file(self, item_id: int, file_path: str,
                          file_name: str) -> int:
        """Record file upload"""
        pass

    def get_uploaded_files(self, case_id: str,
                          template_id: int = None) -> List[Dict]:
        """Get uploaded files for case"""
        pass

    # History operations
    def log_case_action(self, case_id: str, action: str, details: Dict):
        """Log action to case_history"""
        pass

    def get_case_history(self, case_id: str) -> List[Dict]:
        """Get history for case"""
        pass
```

**Dependencies:**
- C6: Case Model

**Testing Checklist:**
- [ ] Create case
- [ ] Get case by ID
- [ ] Get cases by client
- [ ] Update case
- [ ] Save case item
- [ ] Get case items (all and filtered)
- [ ] Update case item
- [ ] Save uploaded file
- [ ] Get uploaded files
- [ ] Log case action
- [ ] Get case history

**Documentation:**
- [ ] Method docstrings
- [ ] Usage examples
- [ ] Transaction handling

---

### C8: Case Manager Engine

**Purpose:** Business logic for case management

**Files to Create:**
- `services/case_manager/engine.py` (new file)

**Code Structure:**
```python
class CaseManagerEngine:
    """Core business logic for case management"""

    def __init__(self, config: dict, repository: CaseRepository):
        self.config = config
        self.repo = repository
        self.logger = setup_logger('case_manager_engine')

    def create_case(self, client_id: int, visa_id: int) -> Case:
        """
        Create case and auto-generate items from visa data

        Steps:
        1. Get visa data
        2. Get client profile
        3. Create case
        4. Generate document items from visa.documents_required
        5. Generate requirement items from visa.requirements
        6. Generate fee items from visa.fees
        7. Validate profile against requirements
        8. Return case
        """
        pass

    def _generate_document_items(self, case_id: str, visa: Visa):
        """Generate document checklist from visa templates"""
        pass

    def _generate_requirement_items(self, case_id: str,
                                    visa: Visa, client: Client):
        """Generate requirement checks and auto-validate"""
        pass

    def _generate_fee_items(self, case_id: str, visa: Visa):
        """Generate fee payment items"""
        pass

    def _validate_profile(self, case_id: str,
                         visa: Visa, client: Client):
        """Validate client profile against visa requirements"""
        pass

    def update_case_progress(self, case_id: str):
        """Recalculate progress based on completed items"""
        pass

    def mark_step_complete(self, case_id: str, step_number: int):
        """Mark step as complete and advance to next"""
        pass

    def upload_document(self, case_id: str, item_id: int,
                       file_path: str, file_name: str):
        """Handle document upload"""
        pass

    def validate_item(self, item_id: int, validation_result: Dict):
        """Update item validation status"""
        pass

    def get_case_summary(self, case_id: str) -> Dict:
        """
        Get complete case summary for display

        Returns:
        {
            'case': Case object,
            'client': Client object,
            'visa': Visa object,
            'documents': List of document items,
            'requirements': List of requirement items,
            'fees': List of fee items,
            'red_flags': List of unresolved issues,
            'progress': Progress stats
        }
        """
        pass
```

**Dependencies:**
- C7: CaseRepository
- C3: ClientRepository
- Existing: VisaRepository

**Business Rules:**
- Case must have client and visa
- Items auto-generated from visa data
- Progress calculated from item completion
- Can't advance step if requirements not met
- Red flags prevent submission

**Testing Checklist:**
- [ ] Create case (full flow)
- [ ] Generate document items correctly
- [ ] Generate requirement items correctly
- [ ] Auto-validate profile
- [ ] Calculate progress
- [ ] Mark step complete
- [ ] Upload document
- [ ] Get case summary
- [ ] Handle errors gracefully

**Documentation:**
- [ ] Business logic explanation
- [ ] Auto-generation algorithm
- [ ] Validation rules
- [ ] Progress calculation

---

### C9: Case Manager Interface

**Purpose:** Service and Controller layers

**Files to Create:**
- `services/case_manager/interface.py` (new file)

**Code Structure:**
```python
class CaseManagerService:
    """INTERIOR interface - for service-to-service calls"""

    def __init__(self):
        self.repo = CaseRepository()
        self.engine = CaseManagerEngine(config, self.repo)

    def create_case(self, client_id: int, visa_id: int) -> Case:
        return self.engine.create_case(client_id, visa_id)

    def get_case(self, case_id: str) -> Optional[Case]:
        return self.repo.get_case(case_id)

    def get_all_cases(self, status: str = None) -> List[Case]:
        return self.repo.get_all_cases(status)

    def get_case_summary(self, case_id: str) -> Dict:
        return self.engine.get_case_summary(case_id)

    # ... more methods

class CaseManagerController:
    """EXTERIOR interface - for UI with callbacks"""

    def __init__(self):
        self.service = CaseManagerService()

    def create_case_with_progress(
        self,
        client_id: int,
        visa_id: int,
        on_start: Optional[Callable] = None,
        on_complete: Optional[Callable] = None,
        on_error: Optional[Callable] = None
    ) -> Case:
        """Create case with UI callbacks"""

        if on_start:
            on_start()

        try:
            case = self.service.create_case(client_id, visa_id)

            if on_complete:
                on_complete(case)

            return case
        except Exception as e:
            if on_error:
                on_error(str(e))
            raise

    def upload_document_with_progress(
        self,
        case_id: str,
        item_id: int,
        uploaded_file,
        on_progress: Optional[Callable] = None,
        on_complete: Optional[Callable] = None
    ):
        """Handle file upload with progress callbacks"""
        # Save file to disk
        # Update database
        # Call callbacks
        pass
```

**Dependencies:**
- C8: Engine
- C7: Repository

**Testing Checklist:**
- [ ] Service methods work
- [ ] Controller callbacks fire
- [ ] Error handling works
- [ ] File upload works

**Documentation:**
- [ ] Service API reference
- [ ] Controller callback patterns
- [ ] Usage examples

---

### C10: Case List UI

**Purpose:** View all cases

**Files to Create:**
- `pages/10_📋_Case_Manager.py` (new file)

**UI Structure:**
```
Page: 📋 Case Manager

Tab 1: All Cases
├─ Search bar
├─ Filters: Status, Country, Staff
├─ Table:
│   ├─ Case ID
│   ├─ Client Name
│   ├─ Visa Type
│   ├─ Country
│   ├─ Status
│   ├─ Progress (%)
│   ├─ Current Step
│   ├─ Created Date
│   └─ Actions [View] [Edit]
└─ [+ Create New Case]
```

**Code Structure:**
```python
import streamlit as st
from services.case_manager.interface import CaseManagerController

st.title("📋 Case Manager")

controller = CaseManagerController()

tab1, tab2 = st.tabs(["All Cases", "Case Details"])

with tab1:
    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        status_filter = st.selectbox("Status", ["All", "Draft", "Active", ...])
    with col2:
        country_filter = st.selectbox("Country", ["All", ...])
    with col3:
        search = st.text_input("Search")

    # Get cases
    cases = controller.service.get_all_cases(
        status=status_filter if status_filter != "All" else None
    )

    # Display table
    for case in cases:
        col1, col2, col3, col4, col5, col6 = st.columns([2, 2, 2, 1, 1, 1])
        with col1:
            st.write(case.client_name)
        with col2:
            st.write(case.visa_type)
        # ... more columns
        with col6:
            if st.button("View", key=f"view_{case.id}"):
                st.session_state.selected_case_id = case.id
                st.rerun()

    # Create new case button
    if st.button("+ Create New Case"):
        # Show case creation form
        pass
```

**Dependencies:**
- C9: CaseManagerController

**Testing Checklist:**
- [ ] Display all cases
- [ ] Filter by status
- [ ] Filter by country
- [ ] Search cases
- [ ] Click to view case details
- [ ] Create new case

**Documentation:**
- [ ] User guide
- [ ] Screenshots

---

### C11: Case Details UI

**Purpose:** View single case with all details

**Files to Create:**
- Update `pages/10_📋_Case_Manager.py` (Tab 2)
- `services/case_manager/components/case_details.py` (reusable component)

**UI Structure:**
```
Tab 2: Case Details

├─ Header: Client Name - Visa Type
├─ Progress bar (overall)
├─ Step Navigator (6 steps)
├─ Current Step Content
│   ├─ Step 1: Profile Setup
│   ├─ Step 2: Eligibility Check
│   ├─ Step 3: Documents Upload
│   ├─ Step 4: Review & Red Flags
│   ├─ Step 5: Payment
│   └─ Step 6: Submit
└─ Navigation: [Previous] [Next]
```

**Code Structure:**
```python
# In Tab 2
if 'selected_case_id' in st.session_state:
    case_id = st.session_state.selected_case_id

    # Get case summary
    summary = controller.service.get_case_summary(case_id)

    # Render header
    render_case_header(summary)

    # Render step navigator
    render_step_navigator(summary['case'])

    # Render current step content
    current_step = summary['case'].get_current_step()
    render_step_content(case_id, current_step, summary)
else:
    st.info("Select a case from the list")
```

**Dependencies:**
- C9: CaseManagerController

**Testing Checklist:**
- [ ] Display case header
- [ ] Show progress
- [ ] Render step navigator
- [ ] Display current step content
- [ ] Navigate between steps
- [ ] Update case data

**Documentation:**
- [ ] User workflow guide
- [ ] Step-by-step instructions

---

### C12: Step Progress Tracker

**Purpose:** Linear roadmap system

**Files to Create:**
- `services/case_manager/step_tracker.py` (new file)
- `services/case_manager/components/step_navigator.py` (UI component)

**Code Structure:**
```python
# step_tracker.py

class StepTracker:
    """Manage step progression"""

    STEPS = [
        {"number": 1, "name": "Profile Setup", "required": True},
        {"number": 2, "name": "Eligibility Check", "required": True},
        {"number": 3, "name": "Documents Upload", "required": True},
        {"number": 4, "name": "Review & Red Flags", "required": True},
        {"number": 5, "name": "Payment", "required": True},
        {"number": 6, "name": "Submit Application", "required": True}
    ]

    def __init__(self, case: Case):
        self.case = case

    def get_current_step(self) -> Dict:
        return self.case.steps[self.case.current_step - 1]

    def can_advance_to_step(self, step_number: int) -> bool:
        """Check if prerequisites met"""
        pass

    def mark_step_complete(self, step_number: int):
        """Mark step complete and advance"""
        pass

    def calculate_step_progress(self, step_number: int) -> int:
        """Calculate progress % for specific step"""
        pass

    def calculate_overall_progress(self) -> int:
        """Calculate overall case progress"""
        pass
```

**Dependencies:**
- C6: Case Model

**Testing Checklist:**
- [ ] Get current step
- [ ] Check if can advance
- [ ] Mark step complete
- [ ] Calculate progress
- [ ] Prevent skipping required steps

**Documentation:**
- [ ] Step definitions
- [ ] Progression rules
- [ ] Progress calculation logic

---

### C13: Document Upload UI

**Purpose:** Dynamic file upload based on visa templates

**Files to Create:**
- `services/case_manager/components/document_upload.py` (new file)

**UI Structure:**
```
Document Upload Section

For each document template:
├─ Document Name
├─ Description
├─ Instructions (expandable)
├─ Uploaded files (if any)
│   ├─ File 1 [View] [Download] [Remove]
│   └─ File 2 [View] [Download] [Remove]
└─ Upload widget
    ├─ Single file uploader (if multiple_files=False)
    └─ Multiple file uploader (if multiple_files=True)
```

**Code Structure:**
```python
def render_document_upload_section(case_id: str, visa_id: int):
    """Render dynamic document upload UI"""

    # Get document templates for this visa
    templates = get_document_templates(visa_id)

    for template in templates:
        st.markdown(f"### {template.document_name}")

        if template.required:
            st.markdown("**(Required)**")

        st.markdown(f"*{template.description}*")

        # Instructions
        if template.instructions:
            with st.expander("📖 How to prepare"):
                st.markdown(template.instructions)

        # Show uploaded files
        uploaded = get_uploaded_files(case_id, template.id)
        if uploaded:
            st.markdown("**Uploaded:**")
            for file in uploaded:
                render_file_row(file)

        # Upload widget
        if template.multiple_files:
            max_remaining = template.max_files - len(uploaded)
            if max_remaining > 0:
                files = st.file_uploader(
                    f"Upload files (max {max_remaining} more)",
                    accept_multiple_files=True,
                    type=template.allowed_extensions,
                    key=f"upload_{template.id}"
                )

                if files:
                    for file in files[:max_remaining]:
                        save_file(case_id, template.id, file)
        else:
            if not uploaded:
                file = st.file_uploader(
                    "Upload file",
                    type=template.allowed_extensions,
                    key=f"upload_{template.id}"
                )

                if file:
                    save_file(case_id, template.id, file)

        st.markdown("---")
```

**Dependencies:**
- C5: Document Templates
- C7: CaseRepository (file operations)

**Testing Checklist:**
- [ ] Render templates dynamically
- [ ] Single file upload
- [ ] Multiple file upload
- [ ] File type validation
- [ ] File size validation
- [ ] View uploaded file
- [ ] Download file
- [ ] Remove file
- [ ] Update progress on upload

**Documentation:**
- [ ] Upload workflow
- [ ] File requirements
- [ ] Troubleshooting

---

### E1: Visa Editor UI

**Purpose:** Manual visa CRUD

**Files to Create:**
- `pages/8_✏️_Visa_Editor.py` (new file)

**UI Structure:**
```
Page: ✏️ Visa Editor

Tab 1: All Visas
├─ List all visas (from database)
├─ Search/filter
└─ [+ Create New Visa]

Tab 2: Edit Visa (when selected)
├─ Section: Basic Info
├─ Section: Requirements
├─ Section: Documents Checklist (with templates)
├─ Section: Fees
├─ Section: Processing Info
└─ [Save] [Delete] [Duplicate]
```

**Dependencies:**
- Existing: Visa model, VisaRepository
- C5: Document Templates

**Testing Checklist:**
- [ ] Create visa manually
- [ ] Edit existing visa
- [ ] Add document template
- [ ] Edit document template
- [ ] Duplicate visa
- [ ] Delete visa

**Documentation:**
- [ ] User guide
- [ ] Best practices
- [ ] Examples

---

### E2: Data Import System

**Purpose:** Import visa data from PDF/CSV/Text

**Files to Create:**
- `pages/9_📥_Data_Import.py` (new file)
- `services/data_import/engine.py` (new file)

**UI Structure:**
```
Page: 📥 Data Import

Tab 1: Copy-Paste Text
├─ Textarea for pasted content
├─ Country/category selectors
└─ [Extract with AI]

Tab 2: Upload PDF/Word
├─ File uploader
└─ [Extract & Classify]

Tab 3: Import CSV/JSON
├─ File uploader
├─ Preview table
└─ [Import All]
```

**Dependencies:**
- Existing: LLMClient, Classifier
- C5: Document Templates (optional)

**Testing Checklist:**
- [ ] Import from text
- [ ] Import from PDF
- [ ] Import from CSV
- [ ] Import from JSON
- [ ] LLM extraction works
- [ ] Preview before import
- [ ] Handle errors

**Documentation:**
- [ ] Import formats
- [ ] CSV structure
- [ ] Examples

---

### I1: Assistant Service - Add Profile Selector

**Purpose:** Allow optional profile parameter in Assistant

**Files to Modify:**
- `services/assistant/engine.py`
- `services/assistant/interface.py`
- `pages/4_💬_Assistant.py`

**Changes:**
```python
# engine.py
def ask(self, query: str, profile: Optional[UserProfile] = None,
        context: Optional[Dict] = None) -> Dict:
    """
    Answer question with optional profile

    If profile provided, use it for context.
    Otherwise, use global profile (if any).
    """
    pass

# In UI (pages/4_💬_Assistant.py)
# Add profile selector
selected_profile = st.selectbox(
    "Use profile from case (optional)",
    options=["None"] + list_client_profiles()
)

if selected_profile != "None":
    profile = get_profile(selected_profile)
else:
    profile = None

# Pass profile to assistant
answer = assistant.ask(query, profile=profile)
```

**Testing Checklist:**
- [ ] Ask without profile (works as before)
- [ ] Ask with profile (uses profile data)
- [ ] Profile data appears in context
- [ ] Backward compatible

**Documentation:**
- [ ] API changes
- [ ] Migration guide

---

### I2: Matcher Service - Add Profile Selector

**Purpose:** Allow optional profile parameter in Matcher

**Files to Modify:**
- `services/matcher/engine.py`
- `services/matcher/interface.py`
- `pages/3_🔍_Matcher.py`

**Changes:**
```python
# engine.py
def check_eligibility(self, visa_type: str,
                     profile: Optional[UserProfile] = None) -> Dict:
    """
    Check eligibility with optional profile

    If profile provided, use it.
    Otherwise, use global profile.
    """
    pass

# In UI
# Add profile selector (same as Assistant)
```

**Testing Checklist:**
- [ ] Check without profile
- [ ] Check with profile
- [ ] Results use correct profile
- [ ] Backward compatible

**Documentation:**
- [ ] API changes
- [ ] Usage examples

---

### I3: Database Schema

**Purpose:** Add new tables for case management

**Files to Modify:**
- `shared/database.py`

**SQL to Execute:**
```sql
-- Enhanced clients table
CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    date_of_birth TEXT,
    nationality TEXT,
    passport_number TEXT,
    passport_expiry TEXT,
    primary_email TEXT,
    secondary_email TEXT,
    phone TEXT,
    whatsapp TEXT,
    address TEXT,
    education TEXT,
    work_experience_years INTEGER DEFAULT 0,
    language_scores TEXT,
    marital_status TEXT,
    dependents TEXT,
    funds_available TEXT,
    payment_history TEXT,
    notes TEXT,
    meeting_notes TEXT,
    communication_log TEXT,
    key_dates TEXT,
    status TEXT DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    assigned_to TEXT,
    preferred_contact_method TEXT DEFAULT 'email',
    language_preference TEXT DEFAULT 'english',
    timezone TEXT
);

-- Client credentials (encrypted)
CREATE TABLE IF NOT EXISTS client_credentials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    portal_name TEXT NOT NULL,
    username TEXT,
    password_encrypted TEXT,
    uci TEXT,
    application_number TEXT,
    reference_number TEXT,
    security_questions TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_used TIMESTAMP,
    notes TEXT,
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
);

-- Document templates
CREATE TABLE IF NOT EXISTS document_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visa_id INTEGER NOT NULL,
    document_name TEXT NOT NULL,
    category TEXT,
    description TEXT,
    required INTEGER DEFAULT 1,
    multiple_files INTEGER DEFAULT 0,
    max_files INTEGER DEFAULT 1,
    allowed_extensions TEXT,
    max_size_mb INTEGER DEFAULT 10,
    validation_rules TEXT,
    instructions TEXT,
    example_url TEXT,
    FOREIGN KEY (visa_id) REFERENCES visas(id) ON DELETE CASCADE
);

-- Cases
CREATE TABLE IF NOT EXISTS cases (
    id TEXT PRIMARY KEY,
    client_id INTEGER NOT NULL,
    visa_id INTEGER NOT NULL,
    country TEXT,
    visa_type TEXT,
    status TEXT DEFAULT 'draft',
    progress_percent INTEGER DEFAULT 0,
    current_step INTEGER DEFAULT 1,
    steps TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    submitted_at TIMESTAMP,
    FOREIGN KEY (client_id) REFERENCES clients(id),
    FOREIGN KEY (visa_id) REFERENCES visas(id)
);

-- Case items (documents, requirements, fees)
CREATE TABLE IF NOT EXISTS case_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    item_type TEXT NOT NULL,
    category TEXT,
    title TEXT NOT NULL,
    description TEXT,
    required INTEGER DEFAULT 1,
    source TEXT,
    status TEXT DEFAULT 'pending',
    priority INTEGER DEFAULT 0,
    file_path TEXT,
    file_name TEXT,
    upload_date TIMESTAMP,
    validation_rule TEXT,
    validation_status TEXT,
    validation_message TEXT,
    completed_at TIMESTAMP,
    notes TEXT,
    FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
);

-- Case history (audit trail)
CREATE TABLE IF NOT EXISTS case_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    action TEXT NOT NULL,
    details TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_clients_status ON clients(status);
CREATE INDEX IF NOT EXISTS idx_clients_email ON clients(primary_email);
CREATE INDEX IF NOT EXISTS idx_credentials_client ON client_credentials(client_id);
CREATE INDEX IF NOT EXISTS idx_templates_visa ON document_templates(visa_id);
CREATE INDEX IF NOT EXISTS idx_cases_client ON cases(client_id);
CREATE INDEX IF NOT EXISTS idx_cases_status ON cases(status);
CREATE INDEX IF NOT EXISTS idx_items_case ON case_items(case_id);
CREATE INDEX IF NOT EXISTS idx_items_type ON case_items(item_type);
CREATE INDEX IF NOT EXISTS idx_history_case ON case_history(case_id);
```

**Migration Script:**
```python
# shared/database_migrations.py

def migrate_to_case_manager_v1():
    """Add tables for case manager system"""
    db = Database()

    # Execute all CREATE TABLE statements
    # Add indexes
    # Verify tables created

    logger.info("Migration complete: case_manager_v1")
```

**Testing Checklist:**
- [ ] All tables created
- [ ] Indexes created
- [ ] Foreign keys work
- [ ] Default values correct
- [ ] Migration idempotent (can run multiple times)

**Documentation:**
- [ ] Schema diagram
- [ ] Table descriptions
- [ ] Migration guide

---

## Database Schema

See section **I3: Database Schema** above for complete SQL.

---

## API Reference

### ClientRepository API

```python
create_client(client: Client) -> int
get_client(client_id: int) -> Optional[Client]
get_all_clients(status: str = 'active') -> List[Client]
update_client(client_id: int, updates: Dict) -> Client
delete_client(client_id: int)
search_clients(query: str) -> List[Client]
save_credential(client_id: int, credential: Dict) -> int
get_credentials(client_id: int) -> List[Dict]
```

### CaseRepository API

```python
create_case(case: Case) -> str
get_case(case_id: str) -> Optional[Case]
get_cases_by_client(client_id: int) -> List[Case]
get_all_cases(status: str = None) -> List[Case]
update_case(case_id: str, updates: Dict) -> Case
save_case_item(item: CaseItem) -> int
get_case_items(case_id: str, item_type: str = None) -> List[CaseItem]
update_case_item(item_id: int, updates: Dict) -> CaseItem
save_uploaded_file(item_id: int, file_path: str, file_name: str) -> int
get_uploaded_files(case_id: str, template_id: int = None) -> List[Dict]
log_case_action(case_id: str, action: str, details: Dict)
get_case_history(case_id: str) -> List[Dict]
```

### CaseManagerEngine API

```python
create_case(client_id: int, visa_id: int) -> Case
update_case_progress(case_id: str)
mark_step_complete(case_id: str, step_number: int)
upload_document(case_id: str, item_id: int, file_path: str, file_name: str)
validate_item(item_id: int, validation_result: Dict)
get_case_summary(case_id: str) -> Dict
```

### CaseManagerService API

```python
create_case(client_id: int, visa_id: int) -> Case
get_case(case_id: str) -> Optional[Case]
get_all_cases(status: str = None) -> List[Case]
get_case_summary(case_id: str) -> Dict
```

---

## Testing Strategy

### Unit Tests

**Location:** `tests/test_case_manager/`

**Files:**
- `test_models.py` - Test Client, Case, CaseItem models
- `test_credential_manager.py` - Test encryption/decryption
- `test_client_repository.py` - Test client DB operations
- `test_case_repository.py` - Test case DB operations
- `test_engine.py` - Test business logic
- `test_interface.py` - Test service/controller

**Run:**
```bash
python -m pytest tests/test_case_manager/ -v
```

### Integration Tests

**Location:** `tests/integration/`

**Files:**
- `test_case_creation_flow.py` - End-to-end case creation
- `test_document_upload_flow.py` - File upload workflow
- `test_step_progression.py` - Step navigation
- `test_service_integration.py` - Integration with Matcher/Assistant

**Run:**
```bash
python -m pytest tests/integration/ -v
```

### Manual Testing Checklist

#### Phase 1 Testing
- [ ] Create client with all fields
- [ ] Create client with minimal fields
- [ ] Save encrypted credential
- [ ] Retrieve and view credential
- [ ] Create case from visa
- [ ] Verify items auto-generated
- [ ] Check database tables populated

#### Phase 2 Testing
- [ ] Create client via UI
- [ ] Edit client via UI
- [ ] Create case via UI
- [ ] View case list
- [ ] View case details
- [ ] Use Assistant with case profile
- [ ] Use Matcher with case profile

#### Phase 3 Testing
- [ ] Upload single document
- [ ] Upload multiple documents
- [ ] Download document
- [ ] Remove document
- [ ] Navigate between steps
- [ ] Complete all steps
- [ ] Verify progress calculation

#### Phase 4 Testing
- [ ] Create visa manually
- [ ] Edit visa
- [ ] Add document template
- [ ] Import from PDF
- [ ] Import from CSV
- [ ] Import from text

---

## Documentation Standards

### Code Documentation

**Every file must have:**
- Module docstring explaining purpose
- Class docstrings with responsibilities
- Method docstrings with:
  - Brief description
  - Args with types
  - Returns with type
  - Raises (if applicable)
  - Example usage (for complex methods)

**Example:**
```python
"""
Client Repository - Database Layer
Handles all client-related database operations.

This module provides CRUD operations for clients and credentials.
Uses CredentialManager for encryption/decryption.
"""

class ClientRepository:
    """
    Database operations for client management.

    Responsibilities:
    - Create, read, update, delete clients
    - Manage encrypted credentials
    - Search and filter clients

    Does NOT:
    - Contain business logic (use Engine for that)
    - Validate data (use Engine for that)
    - Handle UI concerns (use Interface for that)
    """

    def create_client(self, client: Client) -> int:
        """
        Create new client in database.

        Args:
            client: Client object with all fields populated

        Returns:
            int: ID of newly created client

        Raises:
            ValueError: If required fields missing
            DatabaseError: If database operation fails

        Example:
            >>> repo = ClientRepository()
            >>> client = Client(full_name="John Doe", ...)
            >>> client_id = repo.create_client(client)
            >>> print(f"Created client ID: {client_id}")
        """
        pass
```

### User Documentation

**Location:** `docs/user_guides/`

**Files to Create:**
- `client_management.md` - How to manage clients
- `case_management.md` - How to manage cases
- `document_upload.md` - How to upload documents
- `visa_editing.md` - How to edit visas manually
- `data_import.md` - How to import data

**Format:**
- Clear step-by-step instructions
- Screenshots for each step
- Troubleshooting section
- FAQ

### Developer Documentation

**Location:** `docs/developer_guides/`

**Files to Create:**
- `architecture.md` - System architecture
- `database_schema.md` - Complete schema with relationships
- `api_reference.md` - All APIs documented
- `testing_guide.md` - How to run tests
- `deployment.md` - How to deploy

---

## Progress Tracking

**Location:** `docs/BUILD_PROGRESS.md`

**Format:**
```markdown
# Build Progress

## Phase 1: Foundation (Week 1)

### Day 1-2: Database & Models
- [x] C1: Enhanced Client Model
- [x] C2: Client Credentials Storage
- [ ] C6: Case Model
- [ ] C5: Document Templates System
- [ ] I3: Database Schema

### Day 3-4: Repository Layer
- [ ] C3: Client Repository
- [ ] C7: Case Repository

...
```

---

## Next Steps

1. **Review this plan** - Confirm approach and priorities
2. **Set up environment** - Install dependencies, create branches
3. **Start Phase 1** - Begin with database and models
4. **Document as you go** - Update progress tracking

---

## Questions & Decisions

### Open Questions
- [ ] Encryption key storage location?
- [ ] File upload directory structure?
- [ ] Max file size limits?
- [ ] Backup strategy?

### Decisions Made
- ✅ Use SQLite (not PostgreSQL) for simplicity
- ✅ Encrypt passwords with Fernet (symmetric encryption)
- ✅ Store files on disk (not database BLOBs)
- ✅ Use UUID for case IDs (not auto-increment)
- ✅ Support multiple files per document template

---

**END OF MASTER PLAN**
