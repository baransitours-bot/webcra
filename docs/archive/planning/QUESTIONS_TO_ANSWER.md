# Case Manager System - Open Questions & Decisions Needed

**Date:** 2024-12-03
**Purpose:** Review and answer all critical design questions before building
**Instructions:** Read carefully, write your answers, and we'll update the plan accordingly

---

## ✅ Already Answered (Summary)

| Question | Your Answer |
|----------|-------------|
| Can client have multiple cases? | ✅ YES - Multiple active cases allowed |
| Reapplication after rejection? | ✅ NEW case with option to CLONE previous case data |
| Document templates - who creates? | ✅ Auto-generated from classifier + Staff can edit manually |
| Can staff jump back to edit steps? | ✅ YES - Full flexibility (jump, skip, edit, remove steps) |
| Multi-user system? | ✅ YES - 2 users with 2 permission levels |
| Post-submission tracking? | ✅ YES - Manual tracking (biometrics, interviews, status updates) |
| AI answer generation? | ✅ YES - Generate visa application answers from case data |
| All 10 missing features needed? | ✅ YES - All are must-haves |
| File storage location? | ✅ Local centralized server (later: hosting with domain) |
| Automated backup? | ✅ YES - Automated backup strategy needed |
| Search capabilities? | ✅ By: name, passport, national ID, phone, email |
| Filters needed? | ✅ Status, country, staff, date, progress, visa type |
| Sorting options? | ✅ Creation date, last updated, progress, deadline |

---

## ❓ QUESTIONS THAT NEED ANSWERS

### **PRIORITY 1: Critical Design Decisions**

---

#### **Question 1: Profile Data - Snapshot or Live?**

**Context:**
When a case is created, it uses the client's profile (age, education, experience, etc.). If the client's profile is updated later (e.g., gains more work experience), what should happen to existing cases?

**Option A: SNAPSHOT (Frozen at creation)**
- Case stores a copy of profile at creation time
- Profile changes don't affect existing cases
- Case shows original data forever
- Pro: Data integrity - case never changes unexpectedly
- Con: Red flags don't auto-resolve when profile improves

**Option B: LIVE (Always current)**
- Case always reads client's current profile
- Profile updates automatically reflect in all cases
- Red flags can auto-resolve when profile improves
- Pro: Always shows current client info
- Con: Case data can change unexpectedly

**YOUR ANSWER:**
☐ Option A: Snapshot (frozen)
☐ Option B: Live (always current)
☐ Other (explain): ___________________________________

**Notes/Comments:**
```




```

---

#### **Question 2: Template Changes - How to Update Cases?**

**Context:**
You decided that when a visa template changes, existing cases using that template should be updated. But HOW should this happen?

**Scenario:**
- 50 cases exist using "Canada Skilled Worker" template (7 documents)
- Government adds new requirement
- Staff updates template → now 8 documents
- What happens to the 50 existing cases?

**Option A: AUTO-UPDATE (Immediate)**
- Cases automatically get new item when template changes
- Progress % recalculates automatically
- Staff might see completed case (100%) suddenly incomplete (87.5%)
- Pro: Cases always match current requirements
- Con: Confusing for staff, no control

**Option B: MANUAL UPDATE (On-demand)**
- Template changes don't affect existing cases automatically
- Staff must click "Update from template" button in each case
- Staff decides when/if to apply changes
- Pro: Staff has control, no surprises
- Con: Cases can become outdated if staff forgets to update

**Option C: NOTIFICATION (Alert + choice)**
- When template changes, case shows alert: "⚠️ Template updated - Click to review changes"
- Staff reviews changes and decides whether to apply
- Can see what changed before applying
- Pro: Balance of automation + control
- Con: Requires staff action for every case

**YOUR ANSWER:**
☐ Option A: Auto-update
☐ Option B: Manual update
☐ Option C: Notification
☐ Other (explain): ___________________________________

**Notes/Comments:**
```




```

---

#### **Question 3: Permission System - What Can Level 2 User Do?**

**Context:**
You have 2 user levels:
- **Level 1 (Admin)**: Full access to everything
- **Level 2 (Client Manager)**: Limited access

**Need to define exactly what Level 2 can/cannot do:**

| Feature | Level 1 (Admin) | Level 2 (Client Manager) | ← Mark your choice |
|---------|-----------------|--------------------------|-------------------|
| Create/edit clients | ✅ | ? | ☐ Yes ☐ No |
| Create/edit cases | ✅ | ? | ☐ Yes ☐ No |
| Upload/delete documents | ✅ | ? | ☐ Yes ☐ No |
| Use Assistant service | ✅ | ? | ☐ Yes ☐ No |
| Use Matcher service | ✅ | ? | ☐ Yes ☐ No |
| View visa list | ✅ | ? | ☐ Yes ☐ No |
| Edit visas | ✅ | ? | ☐ Yes ☐ No |
| Create visas manually | ✅ | ? | ☐ Yes ☐ No |
| View templates | ✅ | ? | ☐ Yes ☐ No |
| Create/edit templates | ✅ | ? | ☐ Yes ☐ No |
| Select existing template for case | ✅ | ? | ☐ Yes ☐ No |
| Run crawler | ✅ | ? | ☐ Yes ☐ No |
| Run classifier | ✅ | ? | ☐ Yes ☐ No |
| View database page | ✅ | ? | ☐ Yes ☐ No |
| Change settings/config | ✅ | ? | ☐ Yes ☐ No |
| View dashboard/analytics | ✅ | ? | ☐ Yes ☐ No |
| Manage users/permissions | ✅ | ? | ☐ Yes ☐ No |

**YOUR ANSWER:**
(Fill checkboxes above)

**Additional Notes:**
```




```

---

#### **Question 4: Service Integration - Hard or Soft Dependency?**

**Context:**
Case Manager uses existing services (Matcher, Assistant, Classifier). What happens if one of these services breaks or has a bug?

**Scenario:**
- Staff creates case
- Clicks "Check Eligibility" (calls Matcher service)
- Matcher service crashes with error
- What should happen?

**Option A: HARD DEPENDENCY**
- Case creation fails if Matcher is broken
- Show error: "Cannot create case - Matcher service unavailable"
- Staff cannot proceed
- Pro: Ensures all checks complete
- Con: System brittle - one broken service stops everything

**Option B: SOFT DEPENDENCY**
- Case creation continues even if Matcher fails
- Show warning: "⚠️ Eligibility check unavailable - Continuing without it"
- Staff can proceed, run Matcher later when fixed
- Pro: System resilient - still usable if one service down
- Con: Cases might be incomplete

**YOUR ANSWER:**
☐ Option A: Hard dependency (fail if service broken)
☐ Option B: Soft dependency (continue with warning)
☐ Other (explain): ___________________________________

**Notes/Comments:**
```




```

---

#### **Question 5: Document Templates - Source of Truth**

**Context:**
We have two places with document information:
1. **visa.documents_required** (list of strings from classifier)
   Example: `["Valid passport", "Educational credentials", "Language test"]`

2. **document_templates** (detailed templates with validation rules)
   Example: Each template has: name, category, instructions, multiple_files, max_size, etc.

**You said:** "Template is the single source of truth"

**Question:** What is the relationship between these two?

**Option A: Templates replace visa.documents_required**
- When visa classified, immediately create templates from documents_required
- Delete/ignore documents_required field
- Always use templates
- Pro: Single source, clean
- Con: Must create templates for every visa

**Option B: Templates extend visa.documents_required**
- Keep both
- visa.documents_required = simple list (from classifier)
- document_templates = detailed version (when staff needs more control)
- If template exists, use it; otherwise fallback to documents_required
- Pro: Flexible, works even without templates
- Con: Two sources of truth (you said you don't want this!)

**Option C: Auto-generate templates from documents_required**
- Classifier extracts documents → saves to visa.documents_required
- System automatically creates basic templates from documents_required
- Staff can enhance templates (add instructions, validation, etc.)
- Pro: Always have templates, staff can improve them
- Con: Auto-generated templates might need manual cleanup

**YOUR ANSWER:**
☐ Option A: Templates only
☐ Option B: Both (with fallback)
☐ Option C: Auto-generate templates
☐ Other (explain): ___________________________________

**Notes/Comments:**
```




```

---

#### **Question 6: Visa Data Changes - Immutable or Live?**

**Context:**
Cases are created from visa data. If the visa data changes after case creation (e.g., government updates requirements), what happens?

**Scenario:**
- Jan 1: Create case from "Canada Skilled Worker" visa (has 7 documents)
- Mar 1: Government changes requirements → staff re-crawls → classifier updates visa (now 8 documents)
- Question: What happens to case created in January?

**Note:** This is different from Question 2 (templates). This is about the underlying visa data itself.

**Option A: IMMUTABLE (Frozen)**
- Case stores snapshot of visa at creation
- Visa updates don't affect existing cases
- Old cases stay with old requirements
- Pro: Consistency - case never changes
- Con: Cases can become outdated

**Option B: LIVE (Always current)**
- Case references visa ID
- Always reads latest visa data
- When visa updates, cases automatically see changes
- Pro: Always compliant with current requirements
- Con: Cases change unexpectedly

**Option C: VERSIONED**
- Visa has versions (v1, v2, v3...)
- Case stores which version it was created from
- Can choose to upgrade to newer version manually
- Pro: Control + history
- Con: Most complex

**YOUR ANSWER:**
☐ Option A: Immutable (frozen)
☐ Option B: Live (always current)
☐ Option C: Versioned
☐ Other (explain): ___________________________________

**Notes/Comments:**
```




```

---

### **PRIORITY 2: Feature Design Details**

---

#### **Question 7: AI Answer Generation - How Does It Work?**

**Context:**
You want to generate visa application answers using AI based on case data. Need to understand the workflow.

**Sub-question 7a: Question Bank**

Where do the application questions come from?

**Option A: Manually entered per visa**
- Staff manually adds questions for each visa type
- Example: For "Canada Skilled Worker", staff adds 20 questions
- Pro: Customized per visa
- Con: Manual work for each visa

**Option B: Predefined question templates**
- System has common questions pre-loaded
- Staff selects which questions apply to each visa
- Pro: Faster, reusable
- Con: Might not cover all visa-specific questions

**Option C: AI generates questions**
- AI reads visa requirements and generates relevant questions
- Staff reviews and approves
- Pro: Automated
- Con: Might generate irrelevant questions

**YOUR ANSWER:**
☐ Option A: Manual entry
☐ Option B: Predefined templates
☐ Option C: AI-generated
☐ Other (explain): ___________________________________

---

**Sub-question 7b: Document Parsing**

Should the AI read uploaded documents (PDFs, images) to extract information for answers?

**Example:**
- Client uploads IELTS_result.pdf
- AI reads PDF, extracts: Listening 7, Reading 7, Writing 6.5, Speaking 7
- Uses these scores in answer generation

**YOUR ANSWER:**
☐ Yes - AI should read and parse uploaded documents
☐ No - AI only uses profile data (not documents)
☐ Optional - Staff can enable/disable per case

**Notes/Comments:**
```




```

---

**Sub-question 7c: Answer Format**

What format should generated answers be in?

**YOUR ANSWER (mark all that apply):**
☐ Plain text
☐ Formatted text (bold, bullets)
☐ PDF export
☐ Editable by staff before finalizing
☐ Show confidence score (AI certainty)
☐ Show sources used (which documents/profile fields)

**Notes/Comments:**
```




```

---

**Sub-question 7d: Example Questions**

Please provide 5-10 example questions you typically need answers for:

**YOUR ANSWER:**
```
1.

2.

3.

4.

5.

6.

7.

8.

9.

10.
```

---

#### **Question 8: Automated Backup - Specifications**

**Context:**
You need automated backup. Need to define exactly how it works.

**Sub-question 8a: Backup Schedule**

How often should backups run?

**YOUR ANSWER:**
☐ Every hour
☐ Every 6 hours
☐ Daily (what time? _______)
☐ Weekly
☐ After every significant change
☐ Other: ___________________________________

---

**Sub-question 8b: Backup Location**

Where should backups be stored?

**YOUR ANSWER (mark all that apply):**
☐ External USB drive
☐ Network share (path: _____________________)
☐ Cloud storage (which service? _____________________)
☐ Secondary local drive
☐ Other: ___________________________________

---

**Sub-question 8c: Backup Retention**

How long should old backups be kept?

**YOUR ANSWER:**
☐ Keep all backups forever
☐ Keep last 7 days only
☐ Keep last 30 days only
☐ Keep last 90 days only
☐ Keep one per week for last 12 weeks
☐ Other: ___________________________________

---

**Sub-question 8d: What to Backup**

What should be included in backup?

**YOUR ANSWER (mark all that apply):**
☐ Database file (immigration.db)
☐ Uploaded documents (data/cases/)
☐ Configuration files (.env, config.yaml)
☐ Application logs
☐ User data
☐ Encryption keys
☐ Other: ___________________________________

**Notes/Comments:**
```




```

---

#### **Question 9: Email Notifications - When to Send?**

**Context:**
You want email notifications. Need to define when they should be sent.

**YOUR ANSWER (mark all that should trigger email):**

☐ Document uploaded
☐ All documents uploaded (case ready for review)
☐ Case created
☐ Case status changed
☐ Case completed
☐ Case submitted
☐ Red flag detected
☐ Red flag resolved
☐ Deadline approaching (X days before)
☐ Deadline passed
☐ Step completed
☐ Comment/note added
☐ Case assigned to staff
☐ Case cloned
☐ Template updated (affecting case)
☐ Other: ___________________________________

**Additional Details:**

Who receives emails?
```
☐ Client (via their email in profile)
☐ Assigned staff member
☐ All staff members
☐ Admin only
☐ Other: ___________________________________
```

Email format preference:
```
☐ Plain text
☐ HTML with formatting
☐ Include attachments (case summary PDF)
```

**Notes/Comments:**
```




```

---

#### **Question 10: Deadline Tracking - What Deadlines?**

**Context:**
You mentioned tracking deadlines (e.g., biometrics 30 days). What deadlines should the system track?

**YOUR ANSWER (mark all that apply):**

☐ Biometrics appointment (30 days from letter)
☐ Medical exam validity
☐ Police certificate validity
☐ Passport expiry
☐ Language test validity (IELTS expires after 2 years)
☐ Work permit expiry
☐ Study permit expiry
☐ Visa application deadline
☐ Interview date
☐ Document submission deadline
☐ Payment deadline
☐ Custom deadlines (staff can add any deadline)
☐ Other: ___________________________________

**Reminder Schedule:**

How many days before deadline should system send reminder?

**YOUR ANSWER:**
```
First reminder: _____ days before
Second reminder: _____ days before
Third reminder: _____ days before (or N/A)
Final reminder: On the day of deadline ☐ Yes ☐ No
```

**Notes/Comments:**
```




```

---

### **PRIORITY 3: Implementation Details**

---

#### **Question 11: User Authentication**

**Context:**
Multi-user system with 2 permission levels. How do users log in?

**Option A: Simple username/password**
- Staff username + password stored in database
- Basic but functional
- Pro: Simple to implement
- Con: Less secure

**Option B: Email + password with email verification**
- More secure
- Password reset via email
- Pro: Industry standard
- Con: Requires email setup

**Option C: No authentication (trust network)**
- Since it's internal on local network, no login needed
- Just select which user you are from dropdown
- Pro: Simplest
- Con: No security

**YOUR ANSWER:**
☐ Option A: Username/password
☐ Option B: Email/password with verification
☐ Option C: No authentication
☐ Other (explain): ___________________________________

**Notes/Comments:**
```




```

---

#### **Question 12: File Upload Limits**

**Context:**
Need to define file upload restrictions.

**YOUR ANSWER:**

Maximum file size per document:
```
☐ 5 MB
☐ 10 MB
☐ 25 MB
☐ 50 MB
☐ No limit
☐ Other: _____
```

Allowed file types:
```
☐ PDF only
☐ PDF + Images (JPG, PNG)
☐ PDF + Images + Word (DOC, DOCX)
☐ PDF + Images + Word + Excel
☐ Any file type
☐ Other: ___________________________________
```

Maximum total storage per case:
```
☐ 50 MB
☐ 100 MB
☐ 500 MB
☐ 1 GB
☐ No limit
☐ Other: _____
```

**Notes/Comments:**
```




```

---

#### **Question 13: Dashboard/Analytics - What Metrics?**

**Context:**
You want a dashboard with analytics. What should it show?

**YOUR ANSWER (mark all that apply):**

☐ Total cases (all time)
☐ Active cases (in progress)
☐ Completed cases
☐ Cases this month
☐ Cases by status (draft, active, submitted, approved, rejected)
☐ Cases by country
☐ Cases by visa type
☐ Cases by assigned staff
☐ Success rate (% approved)
☐ Average processing time (days from creation to submission)
☐ Documents uploaded today/this week
☐ Red flags count
☐ Upcoming deadlines (next 7 days)
☐ Overdue deadlines
☐ Revenue/payments (if tracking fees)
☐ Client count
☐ Conversion rate (consultations → cases)
☐ Charts/graphs (bar, pie, line)
☐ Export analytics to Excel/PDF
☐ Other: ___________________________________

**Time Range Filters:**
```
☐ Today
☐ Last 7 days
☐ Last 30 days
☐ Last 3 months
☐ Last 12 months
☐ All time
☐ Custom date range
```

**Notes/Comments:**
```




```

---

#### **Question 14: Case Assignment - How Does It Work?**

**Context:**
You mentioned cases can be assigned to staff members. Need to understand the workflow.

**Sub-question 14a: When is case assigned?**

**YOUR ANSWER:**
☐ Automatically when case created (by the staff who creates it)
☐ Manually assigned by admin
☐ Manually assigned by case creator
☐ Round-robin (distribute evenly among staff)
☐ No assignment - any staff can work on any case
☐ Other: ___________________________________

---

**Sub-question 14b: Can assignment change?**

**YOUR ANSWER:**
☐ Yes - admin can reassign to different staff
☐ Yes - anyone can reassign
☐ No - once assigned, it's permanent
☐ Other: ___________________________________

---

**Sub-question 14c: Assignment restrictions**

Can staff see/edit cases not assigned to them?

**YOUR ANSWER:**

Admin (Level 1):
```
☐ Can see all cases (even not assigned to them)
☐ Can edit all cases (even not assigned to them)
☐ Can only see/edit their own assigned cases
```

Client Manager (Level 2):
```
☐ Can see all cases
☐ Can edit all cases
☐ Can only see their own assigned cases
☐ Can only edit their own assigned cases
```

**Notes/Comments:**
```




```

---

#### **Question 15: Communication History - What to Log?**

**Context:**
You want to track client communication. What should be logged?

**YOUR ANSWER (mark all that apply):**

☐ Phone calls (date, duration, notes)
☐ Emails sent/received (date, subject, content)
☐ WhatsApp messages
☐ In-person meetings (date, location, notes)
☐ Video calls (date, duration, notes)
☐ SMS messages
☐ Document shared with client
☐ Payment received
☐ Reminder sent
☐ Notification sent
☐ Other: ___________________________________

**How is communication logged?**

**YOUR ANSWER:**
☐ Manually - staff types in details after communication
☐ Automatically - system logs notifications/emails it sends
☐ Both manual + automatic
☐ Integration with email (read from Gmail/Outlook)
☐ Other: ___________________________________

**Notes/Comments:**
```




```

---

### **PRIORITY 4: Open-Ended Questions**

---

#### **Question 16: What else are we missing?**

Are there any features, workflows, or requirements we haven't discussed?

**YOUR ANSWER:**
```












```

---

#### **Question 17: Biggest concern?**

What is your biggest concern or fear about this system?

**YOUR ANSWER:**
```












```

---

#### **Question 18: Must-have vs Nice-to-have**

Looking at all 10 new features we added, if you had to prioritize, which 5 are MOST critical?

**YOUR ANSWER (rank 1-10, where 1 = most critical):**

___ Case Cloning
___ AI Answer Generation
___ User Permissions
___ Post-Submission Tracking
___ Email Notifications
___ Deadline Tracking
___ Document Versioning
___ Dashboard/Analytics
___ Case Notes/Comments
___ Communication History

---

#### **Question 19: Timeline Concerns**

Updated timeline is 10 weeks (was 6 weeks). Is this acceptable?

**YOUR ANSWER:**
☐ Yes - 10 weeks is fine
☐ Too long - need it sooner (when? _______)
☐ Can wait longer if needed
☐ Let's phase it - MVP first, then add features

**If phased approach, what should be in MVP (Minimum Viable Product)?**
```












```

---

#### **Question 20: Tech Stack Final Decision**

After thinking about it, what's your final decision on tech stack?

**YOUR ANSWER:**
☐ Streamlit (stay with current)
☐ FilamentPHP (switch to Laravel admin panel)
☐ React (build custom frontend)
☐ Start with Streamlit, migrate to FilamentPHP later
☐ Other: ___________________________________

**Reasoning:**
```




```

---

## 📋 CHECKLIST

Before submitting this document, make sure you've answered:

- [ ] Question 1: Profile - Snapshot or Live?
- [ ] Question 2: Template Changes - How to update?
- [ ] Question 3: Permission System - Level 2 capabilities
- [ ] Question 4: Service Integration - Hard or soft?
- [ ] Question 5: Document Templates - Source of truth
- [ ] Question 6: Visa Data Changes - Immutable or live?
- [ ] Question 7: AI Answer Generation (all sub-questions)
- [ ] Question 8: Automated Backup (all sub-questions)
- [ ] Question 9: Email Notifications - When to send?
- [ ] Question 10: Deadline Tracking - What deadlines?
- [ ] Question 11: User Authentication
- [ ] Question 12: File Upload Limits
- [ ] Question 13: Dashboard/Analytics - What metrics?
- [ ] Question 14: Case Assignment (all sub-questions)
- [ ] Question 15: Communication History
- [ ] Question 16: What else are we missing?
- [ ] Question 17: Biggest concern?
- [ ] Question 18: Must-have vs nice-to-have
- [ ] Question 19: Timeline concerns
- [ ] Question 20: Tech stack final decision

---

## 📤 NEXT STEPS

1. ✅ Print this document
2. ✅ Read carefully
3. ✅ Fill in all answers
4. ✅ Share your answers
5. ⏳ I will update the complete master plan based on your answers
6. ⏳ We'll start building!

---

**Total Questions:** 20 main questions + multiple sub-questions
**Estimated time to complete:** 30-45 minutes
**Importance:** Critical - these answers will shape the entire system

---

**END OF QUESTIONNAIRE**
