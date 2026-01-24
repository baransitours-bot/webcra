# Case Manager - Component Diagram

**Visual reference for system architecture**

---

## 🏗️ System Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    LAYER 4: UI (Streamlit)                  │
│                                                              │
│  Pages:                                                      │
│  ├─ 9_👤_Client_Profiles.py                                 │
│  ├─ 10_📋_Case_Manager.py                                   │
│  ├─ 8_✏️_Visa_Editor.py                                     │
│  └─ 9_📥_Data_Import.py                                     │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────┴───────────────────────────────────┐
│              LAYER 3: CONTROLLERS (Interface)                │
│                                                              │
│  services/case_manager/interface.py                         │
│  ├─ CaseManagerController  (UI callbacks)                   │
│  └─ CaseManagerService     (clean API)                      │
│                                                              │
│  services/client_manager/interface.py                       │
│  ├─ ClientManagerController                                 │
│  └─ ClientManagerService                                    │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────┴───────────────────────────────────┐
│                LAYER 2: ENGINES (Business Logic)             │
│                                                              │
│  services/case_manager/engine.py                            │
│  └─ CaseManagerEngine                                       │
│      ├─ create_case()                                       │
│      ├─ _generate_document_items()                          │
│      ├─ _generate_requirement_items()                       │
│      ├─ _validate_profile()                                 │
│      └─ get_case_summary()                                  │
│                                                              │
│  services/case_manager/step_tracker.py                      │
│  └─ StepTracker                                             │
│      ├─ mark_step_complete()                                │
│      └─ calculate_progress()                                │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────┴───────────────────────────────────┐
│            LAYER 1: REPOSITORIES (Data Access)               │
│                                                              │
│  services/case_manager/repository.py                        │
│  └─ CaseRepository                                          │
│      ├─ create_case()                                       │
│      ├─ get_case()                                          │
│      ├─ save_case_item()                                    │
│      └─ save_uploaded_file()                                │
│                                                              │
│  services/client_manager/repository.py                      │
│  └─ ClientRepository                                        │
│      ├─ create_client()                                     │
│      ├─ get_client()                                        │
│      └─ save_credential()                                   │
│                                                              │
│  shared/credential_manager.py                               │
│  └─ CredentialManager                                       │
│      ├─ encrypt_password()                                  │
│      └─ decrypt_password()                                  │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────┴───────────────────────────────────┐
│                LAYER 0: DATA (Models & Database)             │
│                                                              │
│  shared/models.py                                           │
│  ├─ Client                                                  │
│  ├─ Case                                                    │
│  ├─ CaseItem                                                │
│  └─ DocumentTemplate                                        │
│                                                              │
│  shared/database.py                                         │
│  └─ Database (SQLite)                                       │
│      ├─ clients                                             │
│      ├─ client_credentials                                  │
│      ├─ cases                                               │
│      ├─ case_items                                          │
│      ├─ case_history                                        │
│      └─ document_templates                                  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔗 Component Dependencies

```
C4: Client Profile UI
    ↓ depends on
C3: Client Repository
    ↓ depends on
C1: Client Model + C2: Credential Manager
    ↓ depends on
Database


C11: Case Details UI
    ↓ depends on
C9: Case Manager Interface
    ↓ depends on
C8: Case Manager Engine
    ↓ depends on
C7: Case Repository + C3: Client Repository + Visa Repository
    ↓ depends on
C6: Case Model + C1: Client Model + Visa Model
    ↓ depends on
Database
```

---

## 📦 Component Ownership

### Core Components (Must Build)

| Component ID | Component Name | Files | Status |
|--------------|----------------|-------|--------|
| C1 | Enhanced Client Model | `shared/models.py` | ⏳ Not Started |
| C2 | Credential Manager | `shared/credential_manager.py` | ⏳ Not Started |
| C3 | Client Repository | `services/client_manager/repository.py` | ⏳ Not Started |
| C4 | Client Profile UI | `pages/9_👤_Client_Profiles.py` | ⏳ Not Started |
| C5 | Document Templates | `shared/models.py`, `services/visa_manager/repository.py` | ⏳ Not Started |
| C6 | Case Model | `shared/models.py` | ⏳ Not Started |
| C7 | Case Repository | `services/case_manager/repository.py` | ⏳ Not Started |
| C8 | Case Manager Engine | `services/case_manager/engine.py` | ⏳ Not Started |
| C9 | Case Manager Interface | `services/case_manager/interface.py` | ⏳ Not Started |
| C10 | Case List UI | `pages/10_📋_Case_Manager.py` (Tab 1) | ⏳ Not Started |
| C11 | Case Details UI | `pages/10_📋_Case_Manager.py` (Tab 2) | ⏳ Not Started |
| C12 | Step Progress Tracker | `services/case_manager/step_tracker.py` | ⏳ Not Started |
| C13 | Document Upload UI | `services/case_manager/components/document_upload.py` | ⏳ Not Started |

### Enhancement Components (Nice to Have)

| Component ID | Component Name | Files | Status |
|--------------|----------------|-------|--------|
| E1 | Visa Editor UI | `pages/8_✏️_Visa_Editor.py` | ⏳ Not Started |
| E2 | Data Import System | `pages/9_📥_Data_Import.py`, `services/data_import/engine.py` | ⏳ Not Started |
| E3 | Red Flags Engine | `services/case_manager/red_flags.py` | ⏳ Not Started |
| E4 | Payment Tracker | `services/case_manager/payment_tracker.py` | ⏳ Not Started |
| E5 | Communication Log | `services/client_manager/communication.py` | ⏳ Not Started |
| E6 | Timeline Manager | `services/case_manager/timeline.py` | ⏳ Not Started |

### Integration Components (Modify Existing)

| Component ID | Component Name | Files | Status |
|--------------|----------------|-------|--------|
| I1 | Assistant with Profile Selector | `services/assistant/engine.py`, `pages/4_💬_Assistant.py` | ⏳ Not Started |
| I2 | Matcher with Profile Selector | `services/matcher/engine.py`, `pages/3_🔍_Matcher.py` | ⏳ Not Started |
| I3 | Database Schema | `shared/database.py` | ⏳ Not Started |

---

## 🔄 Data Flow Diagrams

### Create Case Flow

```
Staff clicks "Create Case"
         ↓
Select Client (from dropdown)
         ↓
Select Visa (from database)
         ↓
CaseManagerController.create_case()
         ↓
CaseManagerService.create_case()
         ↓
CaseManagerEngine.create_case()
    ├─ Get visa data (VisaRepository)
    ├─ Get client data (ClientRepository)
    ├─ Generate Case object
    ├─ Save case (CaseRepository)
    ├─ Generate document items from visa.documents_required
    ├─ Generate requirement items from visa.requirements
    ├─ Validate client profile vs requirements
    └─ Generate fee items from visa.fees
         ↓
CaseRepository saves all to database
         ↓
Return Case object
         ↓
UI displays case details
```

### Upload Document Flow

```
Staff uploads file in UI
         ↓
st.file_uploader() captures file
         ↓
CaseManagerController.upload_document()
         ↓
Save file to disk (data/cases/{case_id}/{item_id}/{filename})
         ↓
CaseRepository.save_uploaded_file()
    ├─ Update case_items.file_path
    ├─ Update case_items.upload_date
    ├─ Update case_items.status = 'completed'
    └─ Log to case_history
         ↓
CaseManagerEngine.update_case_progress()
    ├─ Count completed items
    ├─ Calculate percentage
    └─ Update case.progress_percent
         ↓
UI refreshes with updated progress
```

### Step Progression Flow

```
Staff completes all items in Step 3
         ↓
StepTracker.mark_step_complete(case_id, 3)
         ↓
Update case.steps[2].status = 'completed'
         ↓
Update case.steps[2].completed_at = now()
         ↓
Advance: case.current_step = 4
         ↓
Update case.steps[3].status = 'in_progress'
         ↓
CaseRepository.update_case()
         ↓
Log to case_history: "Step 3 completed"
         ↓
UI shows Step 4 content
```

---

## 🔐 Security Components

### Password Encryption Flow

```
Staff enters password in UI
         ↓
CredentialManager.encrypt_password(plain_password)
    ├─ Load encryption key from .env
    ├─ Use Fernet symmetric encryption
    └─ Return encrypted_password
         ↓
ClientRepository.save_credential()
    ├─ Insert into client_credentials table
    └─ Store encrypted_password (never plain!)
         ↓
Database stores encrypted value


When viewing:
         ↓
CredentialManager.decrypt_password(encrypted_password)
    ├─ Load encryption key from .env
    ├─ Use Fernet to decrypt
    └─ Return plain_password
         ↓
Display in UI (masked with type="password")
```

---

## 📂 File Structure

```
immigration-crawler-demo/
├── services/
│   ├── case_manager/              # NEW SERVICE
│   │   ├── __init__.py
│   │   ├── repository.py          # C7
│   │   ├── engine.py              # C8
│   │   ├── interface.py           # C9
│   │   ├── step_tracker.py        # C12
│   │   ├── red_flags.py           # E3
│   │   ├── payment_tracker.py     # E4
│   │   ├── timeline.py            # E6
│   │   ├── config.yaml
│   │   └── components/
│   │       ├── document_upload.py # C13
│   │       ├── case_details.py
│   │       └── step_navigator.py
│   │
│   ├── client_manager/            # NEW SERVICE
│   │   ├── __init__.py
│   │   ├── repository.py          # C3
│   │   ├── interface.py
│   │   ├── communication.py       # E5
│   │   └── components/
│   │       └── profile_form.py
│   │
│   ├── visa_manager/              # NEW SERVICE
│   │   ├── __init__.py
│   │   ├── repository.py          # For templates C5
│   │   └── engine.py
│   │
│   ├── data_import/               # NEW SERVICE
│   │   ├── __init__.py
│   │   └── engine.py              # E2
│   │
│   ├── assistant/                 # MODIFY EXISTING
│   │   ├── engine.py              # I1 - add profile param
│   │   └── ...
│   │
│   └── matcher/                   # MODIFY EXISTING
│       ├── engine.py              # I2 - add profile param
│       └── ...
│
├── pages/
│   ├── 8_✏️_Visa_Editor.py       # E1
│   ├── 9_📥_Data_Import.py        # E2
│   ├── 9_👤_Client_Profiles.py   # C4
│   └── 10_📋_Case_Manager.py     # C10, C11
│
├── shared/
│   ├── models.py                  # UPDATE: C1, C6, C5
│   ├── database.py                # UPDATE: I3 (new tables)
│   └── credential_manager.py      # NEW: C2
│
├── docs/
│   ├── CASE_MANAGER_MASTER_PLAN.md    # This plan
│   ├── BUILD_PROGRESS.md              # Progress tracker
│   └── COMPONENT_DIAGRAM.md           # This file
│
└── tests/
    └── test_case_manager/
        ├── test_models.py
        ├── test_credential_manager.py
        ├── test_client_repository.py
        ├── test_case_repository.py
        ├── test_engine.py
        └── test_interface.py
```

---

## 🎯 Quick Reference: What Each Component Does

| Component | One-Line Purpose |
|-----------|------------------|
| **C1: Enhanced Client Model** | Data structure for complete client info (contacts, credentials, notes) |
| **C2: Credential Manager** | Encrypt/decrypt immigration portal passwords securely |
| **C3: Client Repository** | Database CRUD for clients and credentials |
| **C4: Client Profile UI** | Create and edit client profiles with all fields |
| **C5: Document Templates** | Define visa-specific document requirements (dynamic per visa) |
| **C6: Case Model** | Data structure for application case with steps and items |
| **C7: Case Repository** | Database CRUD for cases, items, files, history |
| **C8: Case Manager Engine** | Auto-generate checklist from visa data, validate profile |
| **C9: Case Manager Interface** | Service API + Controller with callbacks for UI |
| **C10: Case List UI** | View all cases in table with filters |
| **C11: Case Details UI** | View single case with roadmap and items |
| **C12: Step Progress Tracker** | Manage 6-step linear progression |
| **C13: Document Upload UI** | Dynamic file upload based on visa templates |
| **E1: Visa Editor UI** | Create and edit visas manually (not from crawler) |
| **E2: Data Import** | Import visas from PDF/CSV/text using LLM |
| **E3: Red Flags Engine** | Auto-detect profile/requirement mismatches |
| **E4: Payment Tracker** | Track fee payments per case |
| **E5: Communication Log** | Track emails, meetings, notes per client |
| **E6: Timeline Manager** | Track important dates and deadlines per case |
| **I1: Assistant + Profile** | Add optional profile parameter to Assistant |
| **I2: Matcher + Profile** | Add optional profile parameter to Matcher |
| **I3: Database Schema** | Add 6 new tables for case management |

---

**END OF COMPONENT DIAGRAM**
