# Case Manager System - Requirements Document
## Written From Your Perspective (As If You're Describing Your Needs)

**Date:** 2024-12-03
**Author:** Tourism Office Owner
**Purpose:** Define requirements for internal visa case management system
**Audience:** Development team

---

## 🏢 Business Context

### **Who We Are**
We run a tourism and immigration consultancy office. We help clients apply for visas to multiple countries (Canada, Australia, UK, UAE, Germany, etc.). Our business is helping people navigate the complex visa application process.

### **Current Situation**
We already built a powerful backend system:
- We crawl government websites to get latest visa information
- We use AI to extract and structure this data
- We have tools to check if someone is eligible for a visa
- We have an AI assistant that can answer visa questions

**But we have a problem:** We have NO system to manage actual client cases from start to finish!

### **The Pain Points**
Right now, when a client comes to us:
1. We manually track their information in Excel or paper files
2. We manually check what documents they need for their chosen visa
3. We manually upload documents to various government portals using client credentials
4. We manually track progress (did they do biometrics? when is their interview?)
5. We manually generate answers for visa application forms
6. We lose track of deadlines, forget to follow up, miss important dates
7. We can't easily see status of all our clients at once
8. We waste time searching for client information across scattered files

**Result:** Inefficient, error-prone, stressful, doesn't scale.

---

## 🎯 What I Need

### **The Solution: Case Manager System**
An internal tool (just for my 2 staff members) that manages the entire client journey:

**From:** Client walks in with a visa question
**To:** Client gets their visa approved (or rejected, and we help them reapply)

---

## 👥 Users of This System

### **User 1: Me (Admin)**
- I manage everything
- I run the crawler to get new visa data
- I configure the system
- I manage both clients and system settings
- Full access to everything

### **User 2: My Assistant (Client Manager)**
- They only work with clients and their cases
- They should NOT touch system settings, crawler, or classifier
- They need access to:
  - Create/edit client profiles
  - Create/manage cases
  - Upload documents
  - Use AI assistant and eligibility checker
  - Track progress

**Question I'm unsure about:** Should my assistant be able to create visa templates, or just select from ones I already created?

---

## 📋 Core Requirements

### **1. Client Profile Management**

When a client comes to our office, I need to create a complete profile with:

**Basic Information:**
- Full name, date of birth, nationality
- Passport number and expiry date
- National ID

**Contact Information:**
- Primary email (required)
- Secondary email (optional)
- Phone number
- WhatsApp number
- Address

**Immigration Portal Credentials (CRITICAL!):**
This is KEY - clients create accounts on government portals (IRCC, VFS Global, UK Visa Application Centre, etc.). We need to store their login credentials to help them with applications.

Example:
- Portal: "IRCC (Canada)"
- Username: john.doe@email.com
- Password: [ENCRYPTED!]
- UCI Number: 1234567890
- Application Number: E000123456

**SECURITY REQUIREMENT:** Passwords MUST be encrypted! We can view them when needed, but they're stored securely.

**Immigration Profile:**
- Education level
- Work experience (years)
- Language test scores (IELTS, TOEFL, etc.)
- Marital status
- Dependents (spouse, children)

**Financial:**
- Available funds
- Payment history (fees they paid us)

**Notes & Communication:**
- General notes about the client
- Meeting notes (date + what we discussed)
- Communication history (emails sent, calls made)
- Important dates (IELTS exam, biometrics appointment, etc.)

**Search Requirement:** I need to quickly find clients by name, passport, national ID, phone, or email.

---

### **2. Case/Application Management**

When a client decides to apply for a visa, I create a "case" for them.

**Case Creation:**
- Select the client (from existing clients)
- Select the visa they want to apply for (from our database of visas)
- Optionally: Clone from a previous case (if reapplying or similar situation)

**What Happens Automatically:**
When I create a case, the system should:
1. Look at the visa requirements and generate a checklist of documents needed
2. Check the client's profile against visa requirements (age, education, experience)
3. Flag any issues (red flags) - e.g., "Client is 29 but visa requires 18-45" ✅ or "Client has 1 year experience but needs 2+" ❌
4. Generate a list of fees they need to pay
5. Create a 6-step roadmap to guide us through the process

**The 6-Step Process:**
1. **Profile Setup** - Confirm client information is complete
2. **Eligibility Check** - Use our Matcher tool to check if client qualifies
3. **Documents Upload** - Upload all required documents (THIS IS COMPLEX - see below)
4. **Review & Red Flags** - Fix any issues, ensure everything is correct
5. **Payment** - Track visa application fees
6. **Submit** - Generate application answers, prepare final submission

**IMPORTANT:** This workflow must be flexible!
- We need to jump back to previous steps if we find an error
- We need to skip steps if not applicable (e.g., payment handled outside system)
- We need to edit completed steps if information changes
- When we update a step, the system should re-check if everything is still valid

**Multiple Cases:**
- One client can have multiple active cases (applying to Canada AND Australia at same time)
- If a visa gets rejected, we create a NEW case (not version the old one)
- But we should be able to CLONE the rejected case's data to the new one (save time re-entering everything)

---

### **3. Document Upload System (CRITICAL REQUIREMENT)**

This is where it gets complex, and it's one of the most important features.

**The Problem:**
Different visas need different documents, and some documents need multiple files.

**Example 1: Schengen Tourist Visa**
- Passport (1 file)
- Two passport photos (2 files)
- Travel insurance (1 file)
- Hotel bookings (might be 3 files - one per hotel)
- Flight reservations (1-2 files)

**Example 2: Canada Express Entry**
- Educational Credential Assessment (1 file)
- IELTS results (1 file)
- Work experience letters (3-5 files - one per employer!)
- Police certificates (1-3 files - one per country lived in)
- Proof of funds (1 file)

**What I Need:**
- When creating a case, the system should know which documents this specific visa requires
- For each document, show:
  - What it is (name)
  - Why we need it (description)
  - How to prepare it (instructions)
  - Can we upload multiple files? (yes/no)
  - Max number of files allowed
  - File size limit
  - Allowed file types (PDF, JPG, PNG, etc.)

**Upload Process:**
- Drag and drop files
- View uploaded files
- Download uploaded files
- Remove incorrect uploads
- Upload new version of same document (keep history!)

**Progress Tracking:**
- Show "3 out of 7 documents uploaded"
- Update overall case progress percentage

---

### **4. AI-Powered Features (VERY IMPORTANT)**

We already have AI tools, and I want to use them WITH client profiles:

**Eligibility Checker (Existing Matcher):**
- Currently, the Matcher checks eligibility using a generic profile
- I need to use it with THIS CLIENT'S specific profile
- Show me: Eligibility score (67%), what's missing, recommendations

**AI Assistant (Existing Assistant):**
- Currently, the Assistant answers general questions
- I need it to answer questions ABOUT THIS CLIENT
- Example: "What work visas is John eligible for?" (uses John's profile)

**NEW: AI Answer Generation**
This is a major new feature we need!

**The Problem:**
When submitting a visa application, there are 20-50 questions we need to answer. Example questions:
- "What is your current occupation?"
- "Describe your work experience in detail"
- "What is your language proficiency level?"
- "Why do you want to immigrate to this country?"
- "What are your educational qualifications?"

Writing these answers manually for every client takes 2-3 hours!

**The Solution:**
- For each visa type, we have a question bank (we'll add questions manually)
- When a case is complete, click "Generate Answers"
- AI reads:
  - Client profile (age, education, experience)
  - Uploaded documents (IELTS results PDF, work letters PDF, degree PDF)
  - Visa requirements
  - Our general immigration knowledge
- AI generates professional answers for ALL questions
- We review and edit the answers
- Export to PDF or generate a page we can print

**Example:**
```
Question: "What is your language proficiency level?"

AI Generated Answer:
"I have demonstrated English language proficiency through the
International English Language Testing System (IELTS). I achieved
an overall band score of 7.0, with the following component scores:
- Listening: 7.5
- Reading: 7.0
- Writing: 6.5
- Speaking: 7.0

This test was taken on March 15, 2024, and meets the minimum
requirement of CLB 7 for Express Entry applications."
```

**IMPORTANT:** AI should be able to READ the uploaded IELTS PDF to extract the scores!

---

### **5. Post-Submission Tracking**

After we submit the application (we do this manually on government portal, not through our system), we need to track what happens next:

**Status Updates (Manual):**
- Pending review
- Biometrics appointment scheduled
- Biometrics completed
- Interview scheduled
- Interview completed
- Approved ✅
- Rejected ❌

**Deadline Tracking:**
Critical deadlines we need to track:
- Biometrics deadline (usually 30 days from letter date)
- IELTS expiry (valid for 2 years)
- Passport expiry
- Medical exam validity
- Police certificate validity
- Interview date

**Reminders:**
- Email me 7 days before deadline
- Email me 3 days before deadline
- Email me on the day of deadline

**Follow-Up Tracking:**
- Log when we contact client (email, call, meeting)
- Log when client responds
- Notes about each interaction

---

### **6. Dashboard & Analytics**

When I open the system, I want to see at a glance:

**Overview:**
- Total active cases
- Cases completed this month
- Cases by status (5 pending, 3 in biometrics, 2 approved, 1 rejected)
- Upcoming deadlines this week
- Cases needing attention (missing documents, red flags)

**Analytics:**
- Success rate (% of cases approved)
- Cases by country (15 Canada, 8 Australia, 5 UK)
- Cases by visa type
- Average processing time (from case creation to submission)
- Revenue this month (if tracking payments)

**Charts:**
- Bar chart: Cases per month (last 6 months)
- Pie chart: Cases by status
- Line chart: Success rate trend

---

### **7. Notifications & Reminders**

I want email notifications for:
- Document uploaded (so I know client submitted something)
- All documents uploaded (case ready for review)
- Deadline approaching (7 days, 3 days, today)
- Case status changed
- Red flag detected
- Case completed (ready to submit)

---

### **8. Additional Features I Need**

**Case Notes:**
- Add internal notes to a case (not visible to client)
- Notes per step
- General case notes

**Document Versioning:**
- Client uploads wrong passport scan
- Upload new version
- Keep history of both versions
- Can download any version

**Bulk Operations:**
- Select 5 documents → mark all as "verified" at once
- Select 3 cases → change status to "submitted"

**Case Cloning:**
- Client's visa got rejected
- Create new case, clone all data from rejected one
- Modify the new case (update information, add missing documents)
- Submit again

**Communication History:**
- Log all emails, calls, meetings
- See timeline of all communication with client
- Attach files to communication (email sent, document shared)

**Backup:**
- Automatic daily backup of database and uploaded files
- Backup to external drive or network share
- Keep backups for 90 days

---

## 🔧 Technical Requirements

### **Platform:**
- Internal tool (not public-facing)
- Will run on a local centralized server (later might deploy online)
- 2 users accessing simultaneously

### **Integration:**
- Must work with our existing Python services (crawler, classifier, matcher, assistant)
- Use their APIs (programmatic Python calls)
- Don't break existing functionality

### **Data-Driven Approach:**
This is CRITICAL - I don't want hardcoded checklists!

**Instead of:**
```
if visa_type == "schengen":
    documents = ["passport", "photo", "insurance"]
```

**I want:**
```
visa = get_visa(visa_id)
documents = generate_from_visa_data(visa.documents_required)
```

Everything should be generated from the visa data we already have in the database!

### **File Storage:**
- Store files on disk (not in database)
- Organize by case: `data/cases/{case_id}/{document_id}/filename.pdf`
- Support file sizes up to 25MB
- Allow: PDF, JPG, PNG, DOC, DOCX

### **Security:**
- Encrypt client passwords for immigration portals
- Store encryption key securely (not in code!)
- Only authorized users can view decrypted passwords

---

## 🚫 What I DON'T Need

Let me be clear about what I DON'T want:

❌ Public-facing features (no client portal)
❌ User registration system (only 2 users, we'll add them manually)
❌ Payment processing (we track payments but don't process them in-system)
❌ Complex permission system (just 2 levels: admin + client manager)
❌ Social media integration
❌ Mobile app (web interface is enough)
❌ Automatic submission to government portals (we do this manually)
❌ Real-time APIs from government (they don't provide any!)

---

## ⚠️ My Main Concerns

### **Complexity:**
I'm worried about over-engineering. I want powerful features, but not so complex that:
- We can't maintain it
- It's hard to use
- It's slow to build

**Keep it simple where possible!**

### **Template Updates:**
You mentioned that when a visa template changes, all cases using it should update. I agree this is needed, but I'm concerned about:
- Cases suddenly showing as "incomplete" when they were "complete"
- Staff getting confused by unexpected changes
- Cascading effects throughout the system

**We need to design this carefully!**

### **Real-World Usage:**
This system needs to match how we ACTUALLY work, not theoretical perfect workflows:
- Sometimes we skip steps
- Sometimes we go back and change things
- Sometimes clients bring new documents weeks later
- Sometimes visa requirements change mid-application
- Sometimes we need to work on multiple cases for same client

**The system must be flexible!**

---

## ✅ Success Criteria

I'll consider this project successful when:

1. ✅ I can create a client profile in 2 minutes (including credentials)
2. ✅ I can create a case and see auto-generated checklist immediately
3. ✅ I can upload documents and see progress update in real-time
4. ✅ I can click "Check Eligibility" and get results for THIS client specifically
5. ✅ I can click "Generate Answers" and get AI-written application responses
6. ✅ I can see all my active cases on a dashboard
7. ✅ I get email reminders before deadlines
8. ✅ I can search for any client in seconds
9. ✅ My assistant can work on cases without accessing system settings
10. ✅ I have automated backups running daily

**The ultimate test:**
Can I handle 20 clients efficiently without getting overwhelmed? Currently, 10 clients feels chaotic!

---

## 📊 Expected Outcomes

### **Time Savings:**
- Client profile creation: 30 min → 5 min (6x faster)
- Document checklist generation: 20 min → instant (∞ faster)
- Application answer writing: 2 hours → 15 min review (8x faster)
- Finding client information: 10 min → 10 seconds (60x faster)

### **Quality Improvements:**
- Fewer missed deadlines (automated reminders)
- Fewer errors (validation checks, red flags)
- More professional (AI-generated answers)
- Better client experience (faster turnaround)

### **Business Growth:**
- Can handle 2x clients with same staff
- Can track success rate and improve processes
- Can identify which visas are most successful
- Can make data-driven decisions

---

## 📞 Final Notes

### **Build Approach:**
I understand this is a big project (10 weeks estimated). I'm okay with phased approach:

**Phase 1 (MVP - 4 weeks):**
- Client management
- Case management
- Document upload
- Basic progress tracking

**Phase 2 (Advanced - 3 weeks):**
- AI answer generation
- Post-submission tracking
- Notifications

**Phase 3 (Polish - 3 weeks):**
- Dashboard/analytics
- Document versioning
- Case cloning
- Communication history

**Most Important:** I need to validate the design before we start building! I don't want to invest 10 weeks and realize we built the wrong thing.

---

## 🎯 In Summary

**I need an internal case management system that:**
1. Manages complete client profiles (with secure credential storage)
2. Creates cases that auto-generate checklists from visa data
3. Handles dynamic document uploads (different per visa, multiple files)
4. Tracks progress through flexible 6-step workflow
5. Uses AI to check eligibility and generate application answers
6. Tracks post-submission status and deadlines manually
7. Sends email notifications and reminders
8. Provides dashboard with analytics
9. Works for 2 users with different permission levels
10. Is data-driven, flexible, and matches real-world workflow

**Is this clear?** ✅ ❌

---

**END OF REQUIREMENTS DOCUMENT**

**Next Step:** Validate this against your understanding, answer open questions, and start building!
