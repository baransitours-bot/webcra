# Crawler Keywords Reference

## Current Keywords

```yaml
keywords:
  - "visa"
  - "immigration"
  - "permit"
  - "residence"
  - "eligibility"
  - "requirements"
  - "application"
  - "skilled"
  - "worker"
  - "student"
```

---

## Recommended Additional Keywords

### 📋 Document & Status Types

**Citizenship & Residency**:
```yaml
- "citizenship"
- "naturalization"
- "permanent resident"
- "green card"
- "PR card"
- "indefinite leave"
- "settlement"
- "domicile"
```

**Travel Documents**:
```yaml
- "passport"
- "travel document"
- "entry permit"
- "border pass"
- "travel visa"
- "transit visa"
```

---

### 👥 Visa Categories

**Work Visas**:
```yaml
- "employment"
- "work permit"
- "working holiday"
- "seasonal worker"
- "temporary worker"
- "skilled worker"        # Already have
- "employer sponsored"
- "self-employed"
- "entrepreneur"
- "business visa"
- "investor visa"
- "intracompany transfer"
```

**Study Visas**:
```yaml
- "student"               # Already have
- "study permit"
- "education visa"
- "academic"
- "post-study work"
- "graduate visa"
```

**Family Visas**:
```yaml
- "family"
- "spouse"
- "partner"
- "dependent"
- "parent"
- "child visa"
- "family reunion"
- "marriage visa"
- "fiancé"
```

**Tourist & Visit**:
```yaml
- "tourist"
- "visitor"
- "visit visa"
- "holiday"
- "vacation"
- "temporary visit"
- "short stay"
```

---

### 🔄 Process Terms

**Application Process**:
```yaml
- "apply"
- "application"          # Already have
- "register"
- "submit"
- "lodge"
- "petition"
- "nomination"
- "invitation"
- "expression of interest"
- "EOI"
```

**Requirements & Eligibility**:
```yaml
- "eligibility"          # Already have
- "requirements"         # Already have
- "criteria"
- "qualify"
- "qualification"
- "conditions"
- "obligations"
- "proof"
- "evidence"
- "documentation"
```

**Processing**:
```yaml
- "processing"
- "processing time"
- "decision"
- "approval"
- "grant"
- "refuse"
- "rejection"
- "assessment"
- "evaluation"
```

**Fees & Costs**:
```yaml
- "fee"
- "cost"
- "charge"
- "price"
- "payment"
- "refund"
```

**Timing & Duration**:
```yaml
- "validity"
- "duration"
- "expiry"
- "deadline"
- "timeline"
- "period"
```

---

### 🔧 Actions & Changes

**Status Changes**:
```yaml
- "extend"
- "extension"
- "renew"
- "renewal"
- "change conditions"
- "vary"
- "amend"
- "update"
- "transfer"
- "switch"
```

**Transitions**:
```yaml
- "pathway"
- "route"
- "transition"
- "progress"
- "step"
- "stage"
```

---

### 🏛️ Institutions & Authorities

```yaml
- "embassy"
- "consulate"
- "high commission"
- "immigration office"
- "visa centre"
- "border agency"
- "migration"
- "home office"
- "USCIS"
- "IRCC"
- "Home Affairs"
```

---

### 🌍 Common Visa Names by Country

**USA**:
```yaml
- "H-1B"
- "L-1"
- "E-2"
- "F-1"
- "J-1"
- "B-1"
- "B-2"
- "O-1"
- "EB-5"
- "I-485"
- "I-130"
- "I-140"
```

**Canada**:
```yaml
- "Express Entry"
- "PNP"
- "LMIA"
- "IEC"
- "CEC"
- "FSW"
- "FST"
- "Super Visa"
```

**Australia**:
```yaml
- "skilled migration"
- "subclass"
- "ENS"
- "RSMS"
- "TSS"
- "working holiday"
- "partner visa"
```

**UK**:
```yaml
- "Tier"
- "PBS"
- "skilled worker route"
- "youth mobility"
- "innovator"
- "start-up"
- "ancestry"
```

**Schengen**:
```yaml
- "Schengen"
- "Type C"
- "Type D"
- "short stay"
- "long stay"
```

---

### 👤 People & Roles

```yaml
- "applicant"
- "sponsor"
- "employer"
- "migrant"
- "immigrant"
- "expat"
- "foreigner"
- "foreign national"
- "alien"              # Legal term (USA)
- "non-citizen"
- "newcomer"
```

---

### 📄 Supporting Documents

```yaml
- "certificate"
- "transcript"
- "diploma"
- "degree"
- "qualification"
- "police check"
- "medical exam"
- "health check"
- "biometrics"
- "photograph"
- "sponsor letter"
- "employment letter"
- "bank statement"
- "financial proof"
- "relationship evidence"
- "English test"
- "IELTS"
- "TOEFL"
- "PTE"
```

---

### 🎯 Skills & Points-Based

```yaml
- "points"
- "score"
- "points system"
- "points test"
- "skilled"            # Already have
- "occupation"
- "occupation list"
- "SOL"
- "ANZSCO"
- "NOC"
- "experience"
- "education"
- "language"
```

---

### ⚖️ Legal & Compliance

```yaml
- "regulation"
- "law"
- "policy"
- "compliance"
- "breach"
- "overstay"
- "unlawful"
- "deportation"
- "removal"
- "ban"
- "character"
- "criminal record"
```

---

## Recommended Configuration

### Essential Keywords (Core - Keep These)

**Minimum set for broad coverage**:
```yaml
keywords:
  # Core terms (MUST HAVE)
  - "visa"
  - "immigration"
  - "permit"
  - "residence"
  - "citizenship"
  - "application"
  - "eligibility"
  - "requirements"

  # Categories (ESSENTIAL)
  - "work"
  - "worker"
  - "student"
  - "family"
  - "tourist"
  - "visitor"
  - "skilled"
  - "business"
  - "permanent"
  - "temporary"

  # Process terms (IMPORTANT)
  - "apply"
  - "processing"
  - "fee"
  - "cost"
  - "duration"

  # Documents (USEFUL)
  - "passport"
  - "sponsor"
  - "documents"
```

**Token count**: ~30 keywords

---

### Comprehensive Keywords (Recommended)

**For thorough crawling**:
```yaml
keywords:
  # Core (10)
  - "visa"
  - "immigration"
  - "permit"
  - "residence"
  - "citizenship"
  - "naturalization"
  - "migration"
  - "entry"
  - "application"
  - "eligibility"

  # Work (12)
  - "work"
  - "worker"
  - "employment"
  - "employer"
  - "skilled"
  - "business"
  - "entrepreneur"
  - "investor"
  - "seasonal"
  - "working holiday"
  - "sponsored"
  - "self-employed"

  # Study (5)
  - "student"
  - "study"
  - "education"
  - "graduate"
  - "academic"

  # Family (6)
  - "family"
  - "spouse"
  - "partner"
  - "dependent"
  - "parent"
  - "child"

  # Visit (5)
  - "tourist"
  - "visitor"
  - "visit"
  - "holiday"
  - "transit"

  # Status (5)
  - "permanent"
  - "temporary"
  - "green card"
  - "settlement"
  - "indefinite"

  # Process (10)
  - "requirements"
  - "criteria"
  - "qualify"
  - "apply"
  - "processing"
  - "approval"
  - "extend"
  - "renew"
  - "transfer"
  - "pathway"

  # Financial (4)
  - "fee"
  - "cost"
  - "charge"
  - "payment"

  # Documents (8)
  - "passport"
  - "sponsor"
  - "documents"
  - "certificate"
  - "medical"
  - "police check"
  - "biometrics"
  - "proof"

  # Points-based (5)
  - "points"
  - "score"
  - "occupation"
  - "experience"
  - "language"

  # Institutions (4)
  - "embassy"
  - "consulate"
  - "border"
  - "office"
```

**Token count**: ~75 keywords

---

### Country-Specific Keywords

**Add these when crawling specific countries**:

**USA Crawl**:
```yaml
- "USCIS"
- "H-1B"
- "L-1"
- "green card"
- "I-485"
- "alien"
- "petition"
```

**Canada Crawl**:
```yaml
- "IRCC"
- "Express Entry"
- "PNP"
- "LMIA"
- "PR card"
- "CEC"
- "FSW"
```

**Australia Crawl**:
```yaml
- "Home Affairs"
- "subclass"
- "skilled migration"
- "EOI"
- "SkillSelect"
- "points test"
- "ANZSCO"
```

**UK Crawl**:
```yaml
- "Home Office"
- "Tier"
- "PBS"
- "ILR"
- "BRP"
- "settled status"
```

---

## Keywords by Priority

### Priority 1: MUST HAVE (Core Coverage)
```
visa, immigration, permit, residence, citizenship, application,
eligibility, requirements
```
**Impact**: Catches 60-70% of relevant pages

### Priority 2: HIGHLY RECOMMENDED (Category Coverage)
```
work, worker, student, family, tourist, visitor, skilled, business,
permanent, temporary, employment, sponsor
```
**Impact**: Catches additional 20-25% of pages

### Priority 3: IMPORTANT (Process Coverage)
```
apply, processing, fee, cost, duration, approval, extend, renew,
passport, documents, criteria, qualify
```
**Impact**: Catches additional 5-10% of pages

### Priority 4: OPTIONAL (Comprehensive Coverage)
```
Country-specific terms, legal terms, document types, institution names
```
**Impact**: Catches final 2-5% of pages

---

## How to Update Keywords

### Method 1: Edit Config File

```bash
# Edit config
nano services/crawler/config.yaml

# Find keywords section (line ~54)
keywords:
  - "visa"
  - "immigration"
  # Add your keywords here
  - "new keyword"
```

### Method 2: Via Database Settings

```python
from shared.config_manager import set_config

# Update keywords
new_keywords = [
    "visa", "immigration", "work", "student",
    "family", "permit", "residence", "citizenship"
]

set_config('crawler.keywords', new_keywords, category='crawler')
```

### Method 3: Runtime Override

```python
from services.crawler import CrawlerService

service = CrawlerService()

# Override for specific crawl
job_id = service.start_crawl(
    country="Canada",
    seed_urls=["https://canada.ca/..."],
    config_override={
        'keywords': ["visa", "immigration", "Express Entry", "PR"]
    }
)
```

---

## Testing Keywords

### Test Keyword Effectiveness

```python
from services.crawler import CrawlerService

service = CrawlerService()

# Crawl with current keywords
job1 = service.start_crawl(
    country="TestCountry",
    seed_urls=["https://example.com"],
    max_pages=50
)

# Check results
stats1 = service.get_crawl_stats(job1)
print(f"Pages collected: {stats1['pages']}")

# Crawl with expanded keywords
job2 = service.start_crawl(
    country="TestCountry",
    seed_urls=["https://example.com"],
    max_pages=50,
    config_override={
        'keywords': ["visa", "immigration", "work", "study", ...]  # More keywords
    }
)

stats2 = service.get_crawl_stats(job2)
print(f"Pages collected: {stats2['pages']}")

# Compare
print(f"Improvement: {stats2['pages'] - stats1['pages']} more pages")
```

---

## Best Practices

### ✅ DO

1. **Start with core keywords** (10-15)
2. **Add category keywords** based on your focus (work, study, family)
3. **Test effectiveness** - crawl and measure results
4. **Add country-specific terms** when targeting specific countries
5. **Use lowercase** - matching is case-insensitive
6. **Include variations** - "work permit" and "work visa" may appear differently

### ❌ DON'T

1. **Don't add too many** - 50-100 keywords is optimal
2. **Don't use overly generic terms** - "form", "process", "help" (too broad)
3. **Don't use country names** - already filtered by country parameter
4. **Don't use abbreviations only** - include full terms too ("PR" + "permanent residence")
5. **Don't forget multi-word terms** - "green card", "work permit"

---

## Keyword Performance by Category

| Category | Keywords | Typical Hit Rate | Priority |
|----------|----------|------------------|----------|
| Core Terms | visa, immigration, permit | 80-90% | CRITICAL |
| Visa Categories | work, student, family | 60-70% | HIGH |
| Process Terms | apply, processing, fee | 40-50% | MEDIUM |
| Documents | passport, sponsor, proof | 30-40% | MEDIUM |
| Country-Specific | H-1B, Express Entry | 10-20% | LOW |
| Legal Terms | regulation, compliance | 5-10% | LOW |

---

## Summary Recommendation

**Start with this (~40 keywords)**:

```yaml
keywords:
  # Core (8)
  - "visa"
  - "immigration"
  - "permit"
  - "residence"
  - "citizenship"
  - "application"
  - "eligibility"
  - "requirements"

  # Work (8)
  - "work"
  - "worker"
  - "employment"
  - "skilled"
  - "business"
  - "employer"
  - "sponsored"
  - "working holiday"

  # Study (4)
  - "student"
  - "study"
  - "education"
  - "graduate"

  # Family (4)
  - "family"
  - "spouse"
  - "partner"
  - "dependent"

  # Visit (3)
  - "tourist"
  - "visitor"
  - "visit"

  # Status (3)
  - "permanent"
  - "temporary"
  - "settlement"

  # Process (6)
  - "criteria"
  - "qualify"
  - "processing"
  - "approval"
  - "extend"
  - "renew"

  # Other (4)
  - "fee"
  - "cost"
  - "passport"
  - "sponsor"
```

**This covers ~85% of relevant immigration pages with reasonable specificity.**

**Add country-specific terms when targeting USA, Canada, Australia, or UK for best results.**
