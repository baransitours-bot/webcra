# Case Manager - Build Progress Tracker

**Last Updated:** 2024-12-02

---

## 📊 Overall Progress: 0%

```
Phase 1: Foundation      [░░░░░░░░░░] 0%
Phase 2: Basic UI        [░░░░░░░░░░] 0%
Phase 3: Documents       [░░░░░░░░░░] 0%
Phase 4: Manual Data     [░░░░░░░░░░] 0%
Phase 5: Enhancements    [░░░░░░░░░░] 0%
```

---

## Phase 1: Foundation (Week 1) - 0% Complete

### Day 1-2: Database & Models
- [ ] C1: Enhanced Client Model
- [ ] C2: Client Credentials Storage
- [ ] C6: Case Model
- [ ] C5: Document Templates System
- [ ] I3: Database Schema (create tables)

### Day 3-4: Repository Layer
- [ ] C3: Client Repository
- [ ] C7: Case Repository

### Day 5-7: Engine & Interface
- [ ] C8: Case Manager Engine
- [ ] C9: Case Manager Interface

**Deliverable:** Working API to create cases, no UI yet

**Tests:**
- [ ] Create case programmatically
- [ ] Verify data in DB
- [ ] Create client with credentials
- [ ] Generate items from visa data

---

## Phase 2: Basic UI (Week 2) - 0% Complete

### Day 1-2: Client Management
- [ ] C4: Client Profile UI (create, edit, view)

### Day 3-4: Case Management
- [ ] C10: Case List UI
- [ ] C11: Case Details UI (basic view)

### Day 5-7: Integration
- [ ] I1: Assistant with profile selector
- [ ] I2: Matcher with profile selector

**Deliverable:** Staff can create clients, create cases, use Assistant/Matcher

**Tests:**
- [ ] End-to-end workflow from client creation to eligibility check
- [ ] Profile selector works in Assistant
- [ ] Profile selector works in Matcher

---

## Phase 3: Documents & Progress (Week 3) - 0% Complete

### Day 1-3: Document System
- [ ] C5: Document Templates (complete implementation)
- [ ] C13: Document Upload UI (dynamic per visa)

### Day 4-7: Progress Tracking
- [ ] C12: Step Progress Tracker
- [ ] Update C11: Case Details with roadmap

**Deliverable:** Full linear workflow with document uploads

**Tests:**
- [ ] Complete case from start to finish
- [ ] Upload multiple files per document
- [ ] Progress calculated correctly

---

## Phase 4: Manual Data Management (Week 4) - 0% Complete

### Day 1-3: Visa Management
- [ ] E1: Visa Editor UI

### Day 4-7: Data Import
- [ ] E2: Data Import System (PDF, CSV, text)

**Deliverable:** Staff not dependent on crawler

**Tests:**
- [ ] Create visa manually
- [ ] Import from PDF
- [ ] Import from CSV

---

## Phase 5: Enhancements (Week 5+) - 0% Complete

### Week 5:
- [ ] E3: Red Flags Engine
- [ ] E4: Payment Tracker
- [ ] E5: Communication Log

### Week 6:
- [ ] E6: Timeline Manager
- [ ] Testing & bug fixes
- [ ] Documentation completion

**Deliverable:** Production-ready system

---

## Current Sprint

**Working On:** Not started

**Blocked By:** N/A

**Next Up:** Phase 1 - Day 1-2 (Database & Models)

---

## Decisions Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2024-12-02 | Use SQLite (not PostgreSQL) | Simplicity, no external dependencies |
| 2024-12-02 | Encrypt passwords with Fernet | Industry standard, symmetric encryption |
| 2024-12-02 | Store files on disk (not BLOBs) | Better performance, easier backup |
| 2024-12-02 | UUID for case IDs | Prevents collision, better for distributed systems |
| 2024-12-02 | Support multiple files per document | Real-world requirement (e.g., multiple work letters) |

---

## Issues & Blockers

*None yet*

---

## Notes

- Keep this file updated daily during build
- Mark items complete with `[x]` when done
- Add issues/blockers as they arise
- Update overall progress percentage weekly
