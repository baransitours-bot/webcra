# Case Manager System - Documentation Hub

**Complete reference for building the internal visa application management system**

---

## 📚 Documentation Index

Start here and follow the guides in order:

### 1️⃣ **Planning & Architecture** (Read First)
- **[CASE_MANAGER_MASTER_PLAN.md](CASE_MANAGER_MASTER_PLAN.md)** ⭐ MAIN DOCUMENT
  - Complete component inventory (13 core + 6 enhancement + 3 integration)
  - Detailed specifications for each component
  - Database schema
  - API reference
  - Build sequence (5 phases)

- **[COMPONENT_DIAGRAM.md](COMPONENT_DIAGRAM.md)** 📊 VISUAL GUIDE
  - System architecture diagrams
  - Component dependencies
  - Data flow diagrams
  - File structure
  - Quick reference table

### 2️⃣ **Getting Started** (Build It)
- **[QUICK_START_BUILDING.md](QUICK_START_BUILDING.md)** 🚀 START HERE
  - 5-minute setup
  - Day 1 tasks with code examples
  - Daily workflow
  - Testing strategy
  - Debugging tips

- **[BUILD_PROGRESS.md](BUILD_PROGRESS.md)** ✅ TRACK PROGRESS
  - Phase-by-phase checklist
  - Current status
  - Decisions log
  - Issues & blockers
  - Update daily!

### 3️⃣ **Reference** (As Needed)
- **[../claude-references/](../claude-references/)** - Existing system architecture
- **[../CLAUDE.md](../CLAUDE.md)** - Project instructions for Claude Code

---

## 🎯 What Are We Building?

### Purpose
**Internal tool** for tourism office staff to manage client visa applications.

### Key Features
- ✅ Client profiles (contacts, credentials, notes)
- ✅ Case management (auto-generated from visa data)
- ✅ Document upload (dynamic per visa type)
- ✅ Linear progress tracking (6-step roadmap)
- ✅ Integration with existing services (Matcher, Assistant)
- ✅ Manual visa editing and data import

### Why This Approach?
- **Data-driven:** Everything generated from visa data (not hardcoded)
- **Flexible:** Works for ANY visa type automatically
- **Modular:** Build component-by-component
- **Leverages existing:** Uses crawler, classifier, matcher, assistant

---

## 🏗️ Architecture Summary

### 4-Layer Pattern (Engine/Fuel)
```
UI (Streamlit)
    ↓
Controllers (callbacks)
    ↓
Engines (business logic)
    ↓
Repositories (database)
    ↓
Data (models + SQLite)
```

### 22 Components Total
- **13 Core** (must build): Client/Case management, Documents, Progress
- **6 Enhancement** (nice to have): Visa editor, Data import, Red flags
- **3 Integration** (modify existing): Assistant/Matcher profile selector

### 5 Build Phases (6 weeks)
1. **Phase 1:** Foundation (models, database, repositories, engines)
2. **Phase 2:** Basic UI (client/case management)
3. **Phase 3:** Documents & Progress (upload system, roadmap)
4. **Phase 4:** Manual Data (visa editor, import)
5. **Phase 5:** Enhancements (polish, advanced features)

---

## 📖 Quick Reference

### Key Documents by Task

| Task | Document to Read | Section |
|------|------------------|---------|
| **Understand overall system** | COMPONENT_DIAGRAM.md | System Layers |
| **Start building** | QUICK_START_BUILDING.md | Setup → Day 1 |
| **Implement specific component** | CASE_MANAGER_MASTER_PLAN.md | Component Details (C1-C13, E1-E6) |
| **Track progress** | BUILD_PROGRESS.md | Phase checklists |
| **Understand data flow** | COMPONENT_DIAGRAM.md | Data Flow Diagrams |
| **Database schema** | CASE_MANAGER_MASTER_PLAN.md | Database Schema section |
| **API reference** | CASE_MANAGER_MASTER_PLAN.md | API Reference section |
| **Testing strategy** | CASE_MANAGER_MASTER_PLAN.md | Testing Strategy section |

---

## 🚀 Getting Started (3 Steps)

### Step 1: Read (30 minutes)
1. This file (README_CASE_MANAGER.md) ✅ You are here
2. COMPONENT_DIAGRAM.md (5 min) - Visual overview
3. CASE_MANAGER_MASTER_PLAN.md (15 min) - Skim sections
4. QUICK_START_BUILDING.md (10 min) - Setup guide

### Step 2: Setup (5 minutes)
```bash
# Install dependencies
pip install cryptography pypdf2 pdfplumber

# Generate encryption key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# Add to .env
echo "CREDENTIAL_ENCRYPTION_KEY=<paste_key_here>" >> .env

# Create directories
mkdir -p services/{case_manager,client_manager,visa_manager,data_import}/components
mkdir -p tests/test_case_manager
mkdir -p data/cases
```

### Step 3: Build Day 1 (2 hours)
Follow **QUICK_START_BUILDING.md** → Phase 1, Day 1:
- [ ] Task 1: Enhanced Client Model (30 min)
- [ ] Task 2: Credential Manager (45 min)
- [ ] Task 3: Database Schema (60 min)

---

## 📊 Progress Overview

**Current Status:** Not Started (0%)

**Next Milestone:** Phase 1 Complete (Database & Models ready)

**Estimated Timeline:** 6 weeks (5 phases)

See **BUILD_PROGRESS.md** for detailed tracking.

---

## 🔑 Key Concepts

### Data-Driven Generation
```python
# Traditional (hardcoded)
if visa_type == "schengen":
    checklist = ["passport", "photo", "insurance"]

# Our approach (data-driven)
visa = get_visa(visa_id)
checklist = generate_from_visa_data(visa.documents_required)
```

### Dynamic Document Upload
- Each visa defines its own document templates
- Some docs: single file (passport)
- Some docs: multiple files (work letters)
- Instructions per document
- File type/size validation

### Linear Progress (Not Wizard)
- All 6 steps visible at once
- Can jump between steps (if prerequisites met)
- Current step highlighted
- Natural progression
- Automatic progress calculation

### Secure Credentials
- Passwords encrypted with Fernet (symmetric)
- Key stored in .env (not in code)
- Staff can view decrypted (internal tool)
- Never logged in plain text

---

## 🧩 Component Map

**Core Flow:**
```
Client → Case → Items (auto-generated) → Documents (upload) → Progress → Submit
```

**Supporting Systems:**
```
Visa Editor → Manual visa creation
Data Import → PDF/CSV import
Matcher → Eligibility checking (with profile)
Assistant → Q&A (with profile)
```

**All Components:**
- **C1-C4:** Client Management
- **C5:** Document Templates (dynamic)
- **C6-C9:** Case Management Core
- **C10-C11:** Case UI
- **C12:** Progress Tracker
- **C13:** Document Upload
- **E1-E6:** Enhancements
- **I1-I3:** Integrations

See **COMPONENT_DIAGRAM.md** for full map.

---

## 🧪 Testing Approach

### Unit Tests (During Build)
```bash
# Test each component
python -m pytest tests/test_case_manager/test_models.py -v
python -m pytest tests/test_case_manager/test_repository.py -v
```

### Integration Tests (End of Phase)
```bash
# Test full workflows
python -m pytest tests/integration/test_case_creation_flow.py -v
```

### Manual Tests (End of Build)
- Create client → Create case → Upload documents → Complete all steps

---

## 📞 Support

### Questions During Build?
1. Check **CASE_MANAGER_MASTER_PLAN.md** (component details)
2. Check **COMPONENT_DIAGRAM.md** (dependencies, flow)
3. Look at existing services (crawler, classifier) for patterns
4. Check **docs/claude-references/** for architecture guides

### Issues or Blockers?
- Add to **BUILD_PROGRESS.md** → Issues & Blockers section
- Include: component, issue description, attempted solutions

---

## 🎯 Success Criteria

### Minimal Viable Product (MVP)
- [x] Staff can create client profiles
- [x] Staff can create cases (auto-generates checklist)
- [x] Staff can upload documents (dynamic per visa)
- [x] Staff can track progress
- [x] Case data stored securely

### Full System
- [x] All MVP features
- [x] 6-step linear workflow
- [x] Profile selector in Assistant/Matcher
- [x] Manual visa editing
- [x] Data import (PDF/CSV/text)
- [x] Red flags & validation
- [x] Payment tracking
- [x] All tests passing
- [x] Documentation complete

---

## 📁 Files Created by This Planning

```
docs/
├── README_CASE_MANAGER.md          ← This file (start here)
├── CASE_MANAGER_MASTER_PLAN.md     ← Main plan (22 components)
├── COMPONENT_DIAGRAM.md             ← Visual diagrams
├── BUILD_PROGRESS.md                ← Progress tracker
└── QUICK_START_BUILDING.md         ← Developer guide
```

---

## 🔄 Workflow Summary

### Daily Routine
1. **Morning:** Check BUILD_PROGRESS.md → What's next?
2. **Plan:** Read component spec in MASTER_PLAN.md
3. **Code:** Build component following Engine/Fuel pattern
4. **Test:** Write unit test, verify it passes
5. **Document:** Add docstrings, update progress
6. **Evening:** Mark complete, commit, push

### Weekly Routine
1. **Monday:** Plan week's components
2. **Daily:** Build components
3. **Friday:** Integration tests, update overall progress
4. **Review:** Check BUILD_PROGRESS.md, adjust timeline

---

## 💡 Tips for Success

### Start Small
- Build one component completely before moving to next
- Test each component in isolation
- Don't skip documentation

### Follow Patterns
- Look at existing services (crawler, classifier)
- Use Engine/Fuel pattern consistently
- Repository = data access only
- Engine = business logic only
- Interface = Service + Controller

### Test Early
- Write test alongside code
- Run tests frequently
- Don't wait until end to test

### Document Everything
- Docstrings for all classes/methods
- Update BUILD_PROGRESS.md daily
- Add examples for complex code

---

## 🎓 Learning Path

### New to the Project?
1. Read **CLAUDE.md** - Understand existing system
2. Read **docs/claude-references/SYSTEM.md** - System overview
3. Read this README - Understand case manager
4. Follow **QUICK_START_BUILDING.md** - Start building

### Experienced Developer?
1. Skim this README
2. Read **COMPONENT_DIAGRAM.md** (5 min)
3. Start building with **QUICK_START_BUILDING.md**
4. Reference **MASTER_PLAN.md** as needed

---

## 🚦 Status at a Glance

| Phase | Status | Progress |
|-------|--------|----------|
| Phase 1: Foundation | ⏳ Not Started | 0% |
| Phase 2: Basic UI | ⏳ Not Started | 0% |
| Phase 3: Documents | ⏳ Not Started | 0% |
| Phase 4: Manual Data | ⏳ Not Started | 0% |
| Phase 5: Enhancements | ⏳ Not Started | 0% |

**Overall:** 0% Complete

See **BUILD_PROGRESS.md** for detailed breakdown.

---

## 🎉 You're Ready!

Everything you need is documented:
- ✅ Complete plan (MASTER_PLAN)
- ✅ Visual diagrams (COMPONENT_DIAGRAM)
- ✅ Build guide (QUICK_START_BUILDING)
- ✅ Progress tracker (BUILD_PROGRESS)

**Next step:** Open **QUICK_START_BUILDING.md** and follow Setup → Day 1

Good luck! 🚀

---

**Questions?** All answers are in the docs above. Start with the relevant section.

**Ready to code?** → **QUICK_START_BUILDING.md**
