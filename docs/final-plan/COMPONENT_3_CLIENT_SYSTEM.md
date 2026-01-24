# Component 3: Client System

## Component Overview

**Main Goal**: Automate immigration consultancy workflow

**Core Function**: Workflow automation and case management for tourism offices

**Status**: Business value layer - Where staff interact with the system daily

---

## 🎯 Purpose & Responsibility

### What This Component Does

The Client System is the **business operations hub** for immigration consultancies. It:

1. **Manages clients** - Store client profiles, contact info, immigration history
2. **Tracks cases** - Monitor visa applications from start to finish
3. **Organizes documents** - Upload, categorize, and download client documents
4. **Automates workflows** - Status updates, progress tracking, deadline management
5. **Sends notifications** - Deadline reminders, status changes, missing documents
6. **Provides UI** - Beautiful web interface for staff (FilamentPHP admin panel)

### What This Component Does NOT Do

- ❌ Collect immigration data (that's Data Pool's job)
- ❌ Answer AI questions (that's RAG Component's job - but Client System can call RAG API)
- ❌ Store visa requirements (that's Data Pool's job)
- ❌ Generate embeddings or do AI operations (that's RAG's job)

### Standalone Value

**Even without AI/RAG**, Client System provides:
- ✅ Complete case management (CRM for immigration consultancies)
- ✅ Document organization (no more email attachments)
- ✅ Progress tracking (know exactly where each case stands)
- ✅ Deadline management (never miss a submission deadline)
- ✅ Team collaboration (assign cases to staff members)

**With AI/RAG Integration** (enhancement):
- 🤖 "Ask AI" button for instant answers
- 🤖 Automated eligibility checking
- 🤖 AI-powered form completion suggestions

---

## 🏗️ Logical Architecture

### The Workflow Automation System

```
┌─────────────────────────────────────────────────────────────┐
│                   CLIENT SYSTEM                              │
│            (FilamentPHP Workflow Automation)                 │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  🖥️ USER INTERFACE LAYER (FilamentPHP)                      │
│  ├─ Dashboard:                                              │
│  │  ├─ Cases overview (today's deadlines, status summary)   │
│  │  ├─ Quick stats (total clients, active cases)            │
│  │  └─ Notifications (deadline alerts, status changes)      │
│  │                                                           │
│  ├─ Clients Page:                                           │
│  │  ├─ List all clients (search, filter, sort)             │
│  │  ├─ Create new client                                    │
│  │  ├─ Edit client profile                                  │
│  │  └─ View client history (all cases)                      │
│  │                                                           │
│  ├─ Cases Page:                                             │
│  │  ├─ List all cases (filter by status, deadline)         │
│  │  ├─ Create new case                                      │
│  │  ├─ Update case status                                   │
│  │  ├─ Track progress (visual progress bar)                │
│  │  └─ View case timeline                                   │
│  │                                                           │
│  ├─ Documents Page:                                         │
│  │  ├─ Upload documents (drag & drop)                       │
│  │  ├─ Organize by case/client                             │
│  │  ├─ Tag documents (Passport, Degree, Resume, etc.)      │
│  │  └─ Download as ZIP                                     │
│  │                                                           │
│  ├─ Templates Page:                                         │
│  │  ├─ Manage visa form templates                          │
│  │  ├─ Link templates to visas                             │
│  │  └─ Create question banks                               │
│  │                                                           │
│  └─ AI Assistant (Optional - requires RAG integration):    │
│     ├─ Ask questions interface                              │
│     ├─ Eligibility checker                                  │
│     └─ Answer history                                        │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ⚙️ BUSINESS LOGIC LAYER (Laravel Services)                 │
│  ├─ Client Manager:                                         │
│  │  └─ CRUD operations, search, profile management          │
│  │                                                           │
│  ├─ Case Manager:                                           │
│  │  └─ Status workflow, progress calculation, timeline      │
│  │                                                           │
│  ├─ Document Manager:                                       │
│  │  └─ Upload, organize, tag, download, OCR (optional)      │
│  │                                                           │
│  ├─ Template Manager:                                       │
│  │  └─ Load templates, populate with data, export           │
│  │                                                           │
│  ├─ Notification Manager:                                   │
│  │  └─ Send deadline reminders, status alerts               │
│  │                                                           │
│  └─ RAG Client (API wrapper):                               │
│     └─ Call RAG API for AI features                         │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  💾 DATA LAYER (MySQL Database)                             │
│  ├─ clients table                                           │
│  ├─ cases table                                             │
│  ├─ documents table                                         │
│  ├─ templates table                                         │
│  ├─ question_banks table                                    │
│  ├─ notifications table                                     │
│  └─ users table (staff accounts)                            │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  🔌 INTEGRATION LAYER (External APIs)                       │
│  └─ RAG Component API (optional):                           │
│     ├─ POST /api/answer (ask AI)                            │
│     ├─ POST /api/eligibility (check eligibility)            │
│     └─ GET /api/visas (browse visa data)                    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 Input → Process → Output

### INPUT: What Client System Receives

**1. User Actions** (from staff via web UI)
```
Examples:
- Create new client: "John Doe, age 32, Indian, Bachelor degree"
- Create new case: "Canadian Skilled Worker visa for John Doe"
- Upload document: "John_Passport.pdf"
- Update status: "Case moved to 'Gathering Documents' stage"
- Ask AI: "What documents does John need for this visa?"
```

**2. Client Information**
```
- Personal details (name, DOB, nationality)
- Contact info (email, phone)
- Education history
- Work experience
- Language skills
- Immigration history
```

**3. Documents** (uploads)
```
- Passports (PDF/JPG)
- Degree certificates (PDF/JPG)
- Work references (PDF/DOCX)
- Financial statements (PDF)
- Forms (filled or blank)
```

**4. AI Responses** (from RAG API - if integrated)
```
- Answers to questions
- Eligibility scores
- Visa recommendations
```

### PROCESS: Business Workflows

**Workflow 1: Client Onboarding**

```
Staff creates new client
  ↓
Enter profile information:
  - Name, DOB, nationality
  - Education, work experience
  - Contact details
  ↓
Save to clients table
  ↓
Client appears in client list
  ↓
Optional: Run eligibility check
  └─ Call RAG API with client profile
  └─ Get suggested visas
  └─ Show to staff
```

**Workflow 2: Case Creation**

```
Staff creates new case
  ↓
Select client (from dropdown)
  ↓
Select target visa:
  Option A: Browse visas from Data Pool API
  Option B: Manual entry
  ↓
Set case details:
  - Visa country and type
  - Deadline
  - Assigned staff member
  ↓
Case status: "Lead" (initial stage)
  ↓
Save to cases table
  ↓
Case appears in dashboard
```

**Workflow 3: Case Progression**

```
Case Status Workflow:
1. Lead → Client inquired
2. Consultation → Eligibility assessed
3. Engaged → Client hired consultancy
4. Gathering Documents → Collecting required files
5. Preparing Application → Filling forms
6. Review → Quality control
7. Submitted → Application sent to government
8. Follow-up → Tracking status, responding to requests
9. Outcome → Approved / Rejected / Withdrawn

Staff updates status → Progress % auto-calculated → Notifications sent
```

**Workflow 4: Document Management**

```
Staff uploads document
  ↓
Select case (document belongs to)
  ↓
Drag & drop PDF/image
  ↓
System:
  - Saves file to storage/documents/case-{id}/
  - Creates record in documents table
  - Extracts metadata (filename, size, type)
  ↓
Optional: Tag document
  - "Passport", "Degree", "Resume", etc.
  ↓
Document appears in case documents tab
  ↓
Staff can:
  - View (open in browser)
  - Download
  - Delete
  - Replace (upload new version)
```

**Workflow 5: Deadline Management**

```
Case has deadline: 2025-03-15
  ↓
System checks daily (scheduled job):
  - 7 days before: Send reminder to assigned staff
  - 3 days before: Send urgent reminder
  - 1 day before: Send critical alert
  ↓
Notifications created in database
  ↓
Staff sees notification in dashboard
  ↓
Staff clicks notification → Opens case
```

**Workflow 6: AI-Assisted Work** (requires RAG integration)

```
Staff working on case
  ↓
Clicks "Ask AI" button
  ↓
Interface appears:
  - Text input for question
  - "Ask" button
  ↓
Staff types: "What documents needed for Canadian Skilled Worker?"
  ↓
System calls RAG API:
  POST /api/answer
  { query: "...", client_id: 123 }
  ↓
RAG returns:
  {
    answer: "Required documents include: 1. Passport...",
    sources: [...]
  }
  ↓
System displays answer in modal
  ↓
Staff reads answer
  ↓
Optional: Save answer to case notes
```

### OUTPUT: What Client System Produces

**1. Web UI** (primary output)
```
Beautiful, professional admin panel
├─ Dashboard with stats and alerts
├─ Client management pages
├─ Case tracking pages
├─ Document library
└─ Reports and analytics
```

**2. Notifications** (emails/in-app)
```
- "Case deadline in 3 days: John Doe - Canadian Visa"
- "Document uploaded: Jane Smith added Passport.pdf"
- "Status changed: Case moved to 'Submitted'"
```

**3. Reports** (exports)
```
- Cases by status (CSV/PDF)
- Client list (CSV/Excel)
- Documents inventory
- Monthly statistics
```

**4. REST API** (for other systems - optional)
```
GET /api/clients/{id} - Client details
GET /api/cases/{id} - Case information
POST /api/cases - Create case programmatically
```

---

## 🔧 Logical Build Approach

### Phase 1: Foundation (FilamentPHP Setup)

**Goal**: Get basic infrastructure running

**Logical Steps**:

1. **Install Laravel + Filament**
   ```bash
   composer create-project laravel/laravel client-system
   cd client-system
   composer require filament/filament:"^3.0"
   php artisan filament:install --panels
   ```

2. **Set Up Database**
   - Configure MySQL connection (.env)
   - Create database: `immigration_system`

3. **User Authentication**
   - FilamentPHP provides this out-of-the-box
   - Create admin user: `php artisan make:filament-user`

4. **Test**
   - Run: `php artisan serve`
   - Visit: http://localhost:8000/admin
   - Login with admin credentials
   - See empty Filament dashboard ✅

### Phase 2: Client Management

**Goal**: Staff can manage client profiles

**Logical Steps**:

1. **Create Client Model & Migration**
   ```bash
   php artisan make:model Client -m
   ```

2. **Define Database Schema**
   ```php
   Schema::create('clients', function (Blueprint $table) {
       $table->id();
       $table->string('name');
       $table->string('email')->nullable();
       $table->string('phone')->nullable();
       $table->string('nationality');
       $table->date('date_of_birth')->nullable();
       $table->string('education')->nullable();
       $table->string('occupation')->nullable();
       $table->integer('work_experience_years')->nullable();
       $table->json('language_skills')->nullable();
       $table->timestamps();
   });
   ```

3. **Create Filament Resource**
   ```bash
   php artisan make:filament-resource Client
   ```

4. **Configure Form Fields** (in ClientResource.php)
   - Name (TextInput, required)
   - Email (TextInput, email validation)
   - Nationality (Select dropdown)
   - Date of Birth (DatePicker)
   - Education (Select: High School, Bachelor, Master, PhD)
   - Etc.

5. **Configure Table Columns**
   - Name (searchable)
   - Email (searchable)
   - Nationality (filterable)
   - Created date

6. **Test**
   - Create new client
   - Edit client
   - List clients (search/filter working)
   - Delete client ✅

### Phase 3: Case Management

**Goal**: Track visa applications

**Logical Steps**:

1. **Create Case Model & Migration**
   ```php
   Schema::create('cases', function (Blueprint $table) {
       $table->id();
       $table->foreignId('client_id')->constrained()->onDelete('cascade');
       $table->string('visa_country');
       $table->string('visa_type');
       $table->enum('status', ['lead', 'consultation', 'engaged', 'gathering_docs', 'preparing_app', 'review', 'submitted', 'follow_up', 'outcome']);
       $table->enum('outcome', ['pending', 'approved', 'rejected', 'withdrawn'])->default('pending');
       $table->date('deadline')->nullable();
       $table->integer('progress_percentage')->default(0);
       $table->foreignId('assigned_to')->nullable()->constrained('users');
       $table->text('notes')->nullable();
       $table->timestamps();
   });
   ```

2. **Create Filament Resource**
   - Form: Client select, visa details, status, deadline, assigned staff
   - Table: Client name, visa type, status badge, deadline, progress bar

3. **Add Status Workflow**
   - Color-coded badges (lead=gray, submitted=blue, approved=green, rejected=red)
   - Progress auto-calculation based on status

4. **Test**
   - Create case for existing client
   - Update status
   - See progress update ✅

### Phase 4: Document Management

**Goal**: Upload and organize documents

**Logical Steps**:

1. **Create Documents Model & Migration**
   ```php
   Schema::create('documents', function (Blueprint $table) {
       $table->id();
       $table->foreignId('case_id')->constrained()->onDelete('cascade');
       $table->string('filename');
       $table->string('file_path');
       $table->string('file_type'); // PDF, JPG, etc.
       $table->string('document_type')->nullable(); // Passport, Degree, etc.
       $table->bigInteger('file_size');
       $table->foreignId('uploaded_by')->constrained('users');
       $table->timestamps();
   });
   ```

2. **Add File Upload to Case Form**
   - FileUpload field (drag & drop)
   - Multiple files allowed
   - Preview thumbnails

3. **Configure Storage**
   - Laravel Storage (local or S3)
   - Path: `storage/app/documents/case-{id}/`

4. **Test**
   - Upload PDF to case
   - Upload multiple files
   - Download file
   - Delete file ✅

### Phase 5: Templates & Question Banks

**Goal**: Reusable visa form templates

**Logical Steps**:

1. **Create Templates Table**
   ```php
   Schema::create('templates', function (Blueprint $table) {
       $table->id();
       $table->string('name');
       $table->text('description')->nullable();
       $table->string('visa_country');
       $table->string('visa_type');
       $table->string('form_file_path')->nullable(); // Original PDF template
       $table->timestamps();
   });
   ```

2. **Create Question Banks Table**
   ```php
   Schema::create('question_banks', function (Blueprint $table) {
       $table->id();
       $table->string('name');
       $table->text('description')->nullable();
       $table->timestamps();
   });

   Schema::create('questions', function (Blueprint $table) {
       $table->id();
       $table->foreignId('question_bank_id')->constrained();
       $table->text('question_text');
       $table->enum('question_type', ['short_text', 'long_text', 'date', 'multiple_choice']);
       $table->integer('max_length')->nullable();
       $table->boolean('is_required')->default(true);
       $table->text('guidance')->nullable();
       $table->integer('order_index')->default(0);
       $table->timestamps();
   });
   ```

3. **Link Templates to Question Banks** (many-to-many)

4. **Test**
   - Create template
   - Create question bank
   - Link them ✅

### Phase 6: Notifications

**Goal**: Automated deadline reminders

**Logical Steps**:

1. **Create Notifications Table**
   ```php
   Schema::create('notifications', function (Blueprint $table) {
       $table->id();
       $table->foreignId('user_id')->constrained();
       $table->string('type'); // deadline, status_change, new_document
       $table->string('title');
       $table->text('message');
       $table->foreignId('related_case_id')->nullable()->constrained('cases');
       $table->boolean('is_read')->default(false);
       $table->timestamp('sent_at')->nullable();
       $table->timestamps();
   });
   ```

2. **Create Scheduled Job** (Laravel scheduler)
   ```php
   // app/Console/Kernel.php
   protected function schedule(Schedule $schedule)
   {
       $schedule->call(function () {
           // Find cases with upcoming deadlines
           // Create notifications
       })->daily();
   }
   ```

3. **Display Notifications in UI**
   - Bell icon in header
   - Notification count badge
   - Click to see list
   - Mark as read

4. **Test**
   - Create case with deadline in 3 days
   - Wait for scheduled job to run
   - See notification appear ✅

### Phase 7: RAG Integration (Optional)

**Goal**: Add AI features

**Logical Steps**:

1. **Create RAG API Client**
   ```php
   // app/Services/RAGClient.php
   class RAGClient {
       public function askQuestion($query, $clientId = null) {
           $response = Http::post(config('services.rag.url') . '/api/answer', [
               'query' => $query,
               'client_id' => $clientId
           ]);
           return $response->json();
       }

       public function checkEligibility($clientId, $visaId) {
           $response = Http::post(config('services.rag.url') . '/api/eligibility', [
               'client_id' => $clientId,
               'visa_id' => $visaId
           ]);
           return $response->json();
       }
   }
   ```

2. **Add "Ask AI" Button to Case Page**
   - Modal with text input
   - Call RAG API on submit
   - Display answer

3. **Add Eligibility Check**
   - Button on client profile page
   - Call RAG API with client data
   - Display eligibility scores

4. **Test**
   - Click "Ask AI"
   - Type question
   - Get answer from RAG ✅

---

## 🔌 Integration Points

### How Client System Uses Other Components

**Data Pool Integration** (Optional - via API):
```php
// Browse available visas
$visas = Http::get('http://data-pool-api/api/visas', [
    'country' => 'Canada',
    'category' => 'Work'
])->json();

// Display in dropdown for case creation
```

**RAG Integration** (Optional - via API):
```php
// Ask AI assistant
$answer = app(RAGClient::class)->askQuestion(
    "What documents needed for Canadian Skilled Worker visa?",
    $clientId
);

// Display answer in modal

// Check eligibility
$eligibility = app(RAGClient::class)->checkEligibility($clientId, $visaId);
// Show score and explanation
```

### API Endpoints Client System Exposes

```yaml
GET /api/clients/{id}
  Returns: Client profile (for RAG to personalize answers)

GET /api/cases/{id}
  Returns: Case details

POST /api/webhook/rag-answer
  Receives: AI-generated answers (if async processing)
```

---

## 📊 Success Metrics

### Operational Metrics
- ✅ Can manage 100+ clients
- ✅ Track 50+ concurrent cases
- ✅ Store 1000+ documents
- ✅ Send notifications reliably (0 missed deadlines)

### Performance Metrics
- ✅ Page load time < 1 second
- ✅ UI responsive (no lag when typing)
- ✅ Can handle 10+ concurrent staff users

### User Satisfaction
- ✅ Staff satisfaction > 8/10
- ✅ Staff training time < 4 hours
- ✅ 100% staff adoption (everyone uses it daily)

---

## 🎯 Key Decisions

### Why FilamentPHP?
- ✅ Auto-generated CRUD (saves 6-8 weeks)
- ✅ Professional UI out-of-the-box
- ✅ Non-technical staff friendly
- ✅ Laravel ecosystem (mature, stable)

### Why MySQL?
- ✅ Laravel standard
- ✅ Better for concurrent writes (multi-user)
- ✅ ACID compliance
- ✅ FilamentPHP expects SQL database

### Why Separate from RAG?
- ✅ Client System works without AI (immediate value)
- ✅ AI is enhancement, not requirement
- ✅ Different technology stacks (PHP vs Python)
- ✅ Different scaling needs

---

## 🚀 Getting Started

### Minimum Viable Client System

**Week 1: Foundation + Client Management**
- Install Laravel + FilamentPHP
- Create clients table and resource
- Staff can create/edit/list clients ✅

**Week 2: Case Management**
- Create cases table and resource
- Link cases to clients
- Status workflow working ✅

**Week 3: Document Management**
- File upload working
- Documents organized by case
- Download functionality ✅

**Week 4: Notifications + Polish**
- Deadline reminders working
- Dashboard with stats
- Production-ready UI ✅

**Week 5+ (Optional): AI Integration**
- Add RAG API client
- "Ask AI" feature
- Eligibility checker ✅

---

## 📋 Summary

**Client System = Workflow Automation Hub**

- Manages immigration consultancy operations
- Provides immediate business value (even without AI)
- Beautiful UI for staff (FilamentPHP)
- Independent component (works without RAG or Data Pool)
- AI enhancement optional (calls RAG API when ready)

**Core Principle**:
> "Workflow automation first, AI enhancement second"

Client System delivers value on day 1. AI makes it better, but isn't required for system to be useful.

---

**Complete**: All three components now documented! 🎉
- [PROJECT_OVERVIEW.md](./PROJECT_OVERVIEW.md) - Overall architecture
- [COMPONENT_1_DATA_POOL.md](./COMPONENT_1_DATA_POOL.md) - Data control
- [COMPONENT_2_RAG.md](./COMPONENT_2_RAG.md) - AI intelligence
- [COMPONENT_3_CLIENT_SYSTEM.md](./COMPONENT_3_CLIENT_SYSTEM.md) - Workflow automation (this doc)
 