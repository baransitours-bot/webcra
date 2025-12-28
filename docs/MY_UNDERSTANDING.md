# What I Understand About Your Requirements
## Case Manager System - Claude's Perspective

**Date:** 2024-12-03
**Purpose:** Document what I (Claude) understand from our discussions
**Read this to verify I understood correctly**

---

## 🎯 What You're Building

### **The Big Picture**
You're building an **internal case management system** for your tourism office to manage client visa applications. This is NOT a public-facing tool - it's for your staff to efficiently handle multiple clients applying for visas to different countries.

### **The Core Problem You're Solving**
Currently, you have:
- ✅ Data collection system (crawler + classifier) that gathers visa information
- ✅ Tools to check eligibility (matcher) and answer questions (assistant)
- ❌ **NO way to manage actual client applications** from start to finish

You need a system where staff can:
1. Create client profiles (with all their info, documents, credentials for immigration portals)
2. Start visa application cases for clients
3. Track progress through the entire application process
4. Upload documents dynamically (different visas need different documents)
5. Get help from AI (matcher for eligibility, assistant for questions)
6. Generate visa application answers automatically
7. Track everything after submission (biometrics, interviews, approval/rejection)

---

## 👥 Who Will Use This

### **2 Types of Users:**

**User Type 1: Admin (Full Access)**
- Can do everything
- Manages crawler, classifier, settings
- Manages clients, cases, visas, templates
- Full system access

**User Type 2: Client Manager (Limited Access)**
- Can only manage clients and their cases
- Can upload documents, use assistant/matcher
- Cannot touch crawler, classifier, or system settings
- You're unsure if they should create templates or just select existing ones

**How Many Users:** 2 people total, using at the same time (multi-user system)

---

## 📋 What You Already Have (Existing System)

### **Working Components:**
1. **Crawler** - Scrapes government websites for visa info (simple HTTP + browser modes)
2. **Classifier** - Uses AI to extract structured visa data (requirements, documents, fees)
3. **Database** - SQLite storing visas, general content, crawled pages
4. **Matcher** - Scores visa eligibility against user profiles
5. **Assistant** - Q&A chatbot using AI + retrieved context
6. **Embeddings** - Semantic search for better retrieval

### **What's Missing:**
- Client management
- Case/application management
- Document upload system
- Progress tracking
- Post-submission tracking

---

## 🏗️ How You Want It to Work

### **The Workflow (As I Understand It):**

```
1. CLIENT WALKS IN
   └─> Staff creates client profile
       - Name, passport, age, education, experience
       - Contact: emails, phone, WhatsApp
       - Immigration account credentials (IRCC, VFS, etc.) - ENCRYPTED
       - Notes, meeting history, important dates

2. SELECT VISA
   └─> Staff creates case, selects visa type
       - Example: "Canada Skilled Worker"
       - System automatically generates checklist from visa data:
         * Document items (7 documents needed)
         * Requirement checks (age, education, experience)
         * Fee items ($850 application + $500 processing)
         * Red flags (if profile doesn't match requirements)

3. WORK THROUGH 6 STEPS (Linear but flexible)
   Step 1: Profile Setup - Confirm client info
   Step 2: Eligibility Check - Use Matcher with client's profile
   Step 3: Documents Upload - Upload required docs (dynamic per visa)
   Step 4: Review & Red Flags - Fix any issues
   Step 5: Payment - Track fee payments
   Step 6: Submit - Generate application answers, submit

   IMPORTANT: Staff can jump back, edit any step, skip, or even remove steps!

4. GENERATE APPLICATION ANSWERS (AI-powered)
   └─> System has questions for this visa type
       - AI reads case data + documents (PDF parsing!)
       - AI generates answers for each question
       - Export to PDF or page for staff to review/edit
       - Example: "What is your language proficiency?" → AI reads IELTS PDF, generates answer

5. SUBMIT APPLICATION
   └─> Staff marks as submitted
       - Track status manually (pending, biometrics, interview, approved, rejected)
       - Track deadlines (biometrics due in 30 days, IELTS expires in 2 years)
       - Send reminders as deadlines approach
       - Log all follow-up communication

6. POST-SUBMISSION
   └─> If approved: Mark case as approved, celebrate!
       If rejected: Mark as rejected, option to create new attempt (clone case data)
```

---

## 🔑 Key Design Decisions You Made

### **Multiple Cases Per Client**
- ✅ Client can have multiple active cases (applying to Canada AND Australia simultaneously)
- ✅ Each case is independent

### **Reapplication After Rejection**
- ✅ Create NEW case (not versioning the old one)
- ✅ Option to CLONE previous case data (documents, profile) to new case
- ✅ Cloned case is independent - can be modified

### **Document Templates**
- ✅ Both auto-generated (from classifier) AND manually created (by staff)
- ✅ Templates are the SINGLE source of truth (not visa.documents_required)
- ✅ When template changes, cases using it MUST update (but HOW is still undecided)
- ✅ Some documents allow multiple files (e.g., "work experience letters" - one per employer)

### **Step Progression**
- ✅ 6-step linear workflow (but VERY flexible)
- ✅ Staff can jump back to any step
- ✅ Staff can edit completed steps (case re-evaluates progress)
- ✅ Staff can skip or even REMOVE steps
- ✅ Validate button at end to check everything is complete

### **File Storage**
- ✅ Local centralized server (for now)
- ✅ Later: Deploy with domain access (hosting)
- ✅ Need automated backup (daily? to external drive/network share?)
- ✅ Files stored on disk (not database BLOBs)

### **Post-Submission Tracking**
- ✅ System does NOT submit to government (manual process)
- ✅ Staff manually updates status (biometrics done, interview scheduled, approved, rejected)
- ✅ Track important dates (biometrics deadline, interview date)
- ✅ No APIs for tracking - all manual data entry

---

## ✨ Features You Absolutely Need

### **The "Must-Haves" (All 10!):**
1. ✅ **Export case to PDF** - Complete application summary
2. ✅ **Email notifications** - Documents uploaded, case complete, deadlines approaching
3. ✅ **Deadline tracking** - Biometrics (30 days), IELTS expiry (2 years), passport expiry
4. ✅ **Reminders** - Send emails before deadlines
5. ✅ **Case notes/comments** - Staff internal notes per case
6. ✅ **Document versioning** - Upload new version of same document, keep history
7. ✅ **Bulk operations** - Mark multiple documents as verified at once
8. ✅ **Case cloning** - Duplicate case for reapplication or similar client
9. ✅ **Dashboard/analytics** - How many cases this month, success rate, cases by country
10. ✅ **Communication history** - Log emails, calls, meetings with client

### **AI Answer Generation (NEW Major Feature)**
You want the system to:
- Have a question bank (per visa type)
- When case is ready, AI generates answers to all questions
- AI uses: case profile + uploaded documents (reads PDFs!) + system context
- Example: "What is your work experience?" → AI reads work letters, generates professional answer
- Staff can review/edit before finalizing
- Export to PDF with all questions + AI-generated answers
- **Purpose:** At case creation, define "visa purpose" to give AI clear instructions

---

## 🔍 Search & Filters You Need

### **Search By:**
- Client name
- Passport number
- National ID
- Phone number
- Email

### **Filters:**
- Status (draft, active, submitted, approved, rejected)
- Country
- Visa type
- Assigned staff
- Date range
- Progress % (< 50%, > 50%, 100%)

### **Sorting:**
- Creation date
- Last updated
- Progress %
- Deadline

---

## ⚙️ System Architecture

### **Your Requirements:**
- ✅ Build on existing Python services (crawler, classifier, matcher, assistant)
- ✅ Use APIs - both programmatic (Python) and REST (if needed)
- ✅ **Data-driven** approach: Everything auto-generated from visa data (not hardcoded!)
- ✅ Modular: Build component-by-component
- ✅ Test as you go

### **Tech Stack Question:**
You asked about FilamentPHP or React vs Streamlit. My understanding:
- You're considering switching for better multi-user support and permissions
- But you want to start fast
- Leaning toward: **Streamlit for MVP**, maybe migrate to **FilamentPHP** later for production

---

## 🎯 What Success Looks Like (As I Understand It)

### **When staff member sits down, they should be able to:**

1. **See dashboard**: 5 active cases, 2 deadlines this week, 3 cases need documents
2. **Create new client**: Fill profile, save credentials securely
3. **Start case**: Select client, select visa, system generates checklist automatically
4. **Check eligibility**: Click button, system uses Matcher with client profile, shows score
5. **Ask questions**: Use Assistant with client profile to get specific answers
6. **Upload documents**: Dynamic upload (some docs = 1 file, some = multiple files)
7. **See progress**: Visual roadmap showing "Step 3 of 6 - 45% complete"
8. **Generate answers**: Click button, AI reads everything, generates visa application answers
9. **Get notified**: Email when deadline approaching, document uploaded, case needs attention
10. **Track post-submission**: Manually update when biometrics done, interview scheduled, visa approved

### **The Big Win:**
Instead of scattered Excel sheets, emails, and manual tracking → **ONE system** that handles entire client journey from first meeting to visa approval.

---

## 🚨 Your Main Concerns (As I Understand Them)

### **Complexity:**
You mentioned several times being "afraid" of:
- Over-complexity (don't overkill it)
- Template update system being "too connected" (cascading changes)
- Assignment system requiring too much complexity
- System becoming unmaintainable

**What I hear:** You want it powerful but not complicated. Keep it simple where possible.

### **Effort Going to Nothing:**
You said: "I'm afraid this effort goes for nothing"

**What I hear:** You want to validate the design before building to make sure:
- We're solving the right problem
- The approach is sound
- No major logical flaws
- All requirements captured

### **Real-World Usability:**
You corrected me several times with real-world scenarios:
- Multiple work letters (not just one)
- Biometrics deadline (30 days from letter)
- No APIs for post-submission (must be manual)
- Two users with different permission levels

**What I hear:** You know exactly how this will be used in practice. You want the system to match real workflow, not theoretical ideals.

---

## ✅ What I'm Confident I Understand

1. ✅ This is an **internal tool** for your tourism office (not public)
2. ✅ Manages **client visa applications end-to-end**
3. ✅ **2 users** with different permission levels
4. ✅ **Multi-country, multi-visa** support (not just Canada!)
5. ✅ **Data-driven**: Checklists auto-generated from visa data
6. ✅ **Flexible workflow**: 6 steps but staff can jump around
7. ✅ **All 10 extra features needed** (not nice-to-haves, but must-haves)
8. ✅ **AI answer generation** is a major new feature
9. ✅ **Post-submission tracking** is manual (no APIs)
10. ✅ **File security** and **automated backup** are important

---

## ❓ What I'm Still Unclear About (Need Your Answers)

These are in the **QUESTIONS_TO_ANSWER.md** document:

1. ❓ Profile data: Snapshot (frozen) or Live (always current)?
2. ❓ Template updates: Auto, Manual, or Notification?
3. ❓ Exact permissions for Level 2 user (marked in table)
4. ❓ Service integration: Hard or soft dependency?
5. ❓ Document templates: How exactly do they relate to visa.documents_required?
6. ❓ Visa data changes: Immutable, Live, or Versioned?
7. ❓ AI answer generation: Where do questions come from? (manual, predefined, AI-generated?)
8. ❓ Backup schedule: Daily? Weekly? What time?
9. ❓ Email notifications: When exactly to send?
10. ❓ Deadline tracking: Which specific deadlines?
11. ❓ User authentication: Simple username/password? Email verification? None?
12. ❓ File upload limits: Size? Types?
13. ❓ Dashboard metrics: Which ones exactly?
14. ❓ Case assignment: Automatic? Manual? Can it change?
15. ❓ Communication history: What to log? How?

---

## 📝 Summary: What I Believe You Want

**In one sentence:**
"A complete internal case management system that handles client visa applications from initial consultation to final approval, with AI-powered assistance, flexible workflows, and comprehensive tracking - all built on top of our existing visa data collection infrastructure."

**Is this correct?** ✅ ❌

---

**END OF DOCUMENT**

**Next Step:** Review this document and tell me:
- ✅ What I got right
- ❌ What I misunderstood
- ➕ What I missed
