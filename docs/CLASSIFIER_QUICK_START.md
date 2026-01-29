# Classifier Quick Start Guide

## New Features Added ✨

### 1. Page Selection Options
Choose exactly what pages to classify:

**📊 Classifier Page → Configuration Tab → Page Selection**

| Mode | Description | Use Case |
|------|-------------|----------|
| **All Pages** | Process everything (default) | Initial classification |
| **By Country** | Use countries filter | Focus on specific countries |
| **By URL Pattern** | Match URLs containing text | Re-process specific visa types |
| **Select Manually** | Pick individual pages | Quality assurance, testing |

**Example - Classify Only Work Visas:**
1. Go to Classifier → Configuration
2. Expand "Select Specific Pages"
3. Choose "By URL Pattern"
4. Enter: `work-permit`
5. See preview of matching pages
6. Run classification

### 2. Classifier Settings Page
Dedicated page for schema and prompt management:

**⚙️ Classifier Settings** (new page in sidebar)

**4 Tabs:**
1. **Schema Presets** - View/compare basic/standard/comprehensive
2. **Custom Schema** - Interactive schema builder
3. **Prompt Templates** - View/customize prompts
4. **Advanced Settings** - LLM parameters, normalization

---

## Quick Tasks

### Task 1: Change Extraction Schema

**Goal:** Switch from standard to comprehensive extraction

**Steps:**
1. Open `shared/extraction_schema.py`
2. Find line ~268: `def get_default_schema()`
3. Change `return "standard"` to `return "comprehensive"`
4. Save file
5. Restart Streamlit

**Result:** Classifier will now extract all available fields

---

### Task 2: Classify Specific Pages

**Goal:** Re-classify only skilled worker visas

**Steps:**
1. Go to **Classifier** page
2. Click **Configuration** tab
3. Expand **Page Selection**
4. Select **By URL Pattern**
5. Enter: `skilled-worker`
6. Review preview (e.g., "Found 15 matching pages")
7. Go to **Run** tab
8. Click **Start Classification**

**Result:** Only skilled worker pages will be classified

---

### Task 3: Extract Only Age and Education

**Goal:** Create minimal schema for age/education only

**Method 1: Visual (Easy)**
1. Go to **Classifier Settings** page
2. Click **Custom Schema** tab
3. Uncheck all fields except:
   - visa_type ✅ (required)
   - country ✅ (required)
   - requirements ✅
     - age ✅
     - education ✅
4. Click "Preview Schema Structure"
5. Follow instructions to save

**Method 2: Code (Fast)**
1. Open `shared/extraction_schema.py`
2. Add to `SCHEMA_PRESETS` dict:

```python
"age_education_only": {
    "name": "Age & Education Only",
    "description": "Minimal extraction",
    "fields": {
        "visa_type": {"enabled": True, "required": True},
        "country": {"enabled": True, "required": True},
        "requirements": {
            "enabled": True,
            "subfields": {
                "age": True,
                "education": True,
                # All others False
                "experience_years": False,
                "language": False,
                "skills": False,
                "occupation": False,
                "health": False,
                "character": False,
                "other": False
            }
        },
        # Disable everything else
        "category": {"enabled": False},
        "fees": {"enabled": False},
        "processing_time": {"enabled": False},
        "documents_required": {"enabled": False}
    }
}
```

3. Update `get_default_schema()`:
```python
def get_default_schema() -> str:
    return "age_education_only"
```

4. Save and restart Streamlit

---

### Task 4: Improve Extraction Accuracy

**Goal:** Fix LLM returning wrong data formats

**Steps:**
1. Go to **Classifier Settings**
2. Click **Prompt Templates** tab
3. Select "Dual Extraction (Recommended)"
4. Review current prompt
5. Open `shared/extraction_schema.py`
6. Find `build_dual_extraction_prompt()` (~line 348)
7. Add to CRITICAL DATA TYPE RULES section:

```python
# Add more examples
❌ WRONG: "fees": "100 dollars"
✅ CORRECT: "fees": {{"application_fee": "100 dollars"}}

❌ WRONG: "age": "18 to 45"
✅ CORRECT: "age": {{"min": 18, "max": 45}}

# Emphasize
** CRITICAL**: ALWAYS use dict structure for requirements and fees, NEVER arrays or strings
```

8. Save and restart

**Result:** LLM will follow structure more consistently

---

### Task 5: Debug Classification Issues

**Goal:** Find out why certain pages aren't extracting data

**Steps:**
1. **Classifier** → **Configuration** → **Advanced Settings**
2. Check ✅ "Show LLM Responses"
3. **Page Selection** → "By URL Pattern"
4. Enter URL of problematic page (partial match)
5. **Run** tab → Start Classification
6. Expand "🤖 LLM Responses (Debug)"
7. Review what LLM actually returned
8. Compare input text vs output
9. Adjust prompt based on findings

**Common Issues Found:**
- LLM can't find data → Add emphasis in prompt
- Wrong format → Add more examples
- Truncated → Increase max_tokens

---

### Task 6: Test on Small Subset

**Goal:** Test prompt changes before full run

**Steps:**
1. Make changes to schema/prompt
2. **Classifier** → **Configuration** → **Page Selection**
3. Choose **Select Manually**
4. Filter by one country
5. Check 5-10 diverse pages
6. Run classification
7. Review results in **Data Reviewer**
8. Iterate until satisfied
9. Run on all pages

---

## Common Customizations

### Change LLM Temperature
**File:** `services/classifier/engine.py` (~line 430)

```python
temperature=0.1  # More deterministic (0.0-1.0)
```

### Change Max Tokens
**File:** `services/classifier/engine.py` (~line 431)

```python
max_tokens=6000  # More output space
```

### Change Input Length
**File:** `shared/extraction_schema.py` (all prompt functions)

```python
text_sample = text[:3000] if len(text) > 3000 else text  # Smaller input
```

### Add Custom Data Normalization
**File:** `services/classifier/engine.py` (~line 480)

```python
def _normalize_llm_data(self, data: Dict, item_type: str) -> Dict:
    # ... existing code ...

    # Custom: Standardize country names
    if 'country' in data:
        data['country'] = data['country'].title()

    return data
```

---

## File Locations Quick Reference

| What to Change | File | Line | Restart Needed? |
|----------------|------|------|-----------------|
| Default schema | `shared/extraction_schema.py` | ~268 | Yes |
| Add custom schema | `shared/extraction_schema.py` | ~10 | Yes |
| Edit prompt | `shared/extraction_schema.py` | ~348 | Yes |
| LLM temperature | `services/classifier/engine.py` | ~430 | Yes |
| Max tokens | `services/classifier/engine.py` | ~431 | Yes |
| Input length | `shared/extraction_schema.py` | varies | Yes |
| Normalization | `services/classifier/engine.py` | ~480 | Yes |
| Page selection | Classifier UI | - | No |

---

## Workflow Checklist

### Before Running Classifier:

- [ ] Choose schema preset (basic/standard/comprehensive)
- [ ] Select pages to process (all/country/pattern/manual)
- [ ] Decide: skip classified or re-classify all?
- [ ] Set model and provider
- [ ] (Optional) Test on small subset first
- [ ] (Optional) Enable debug mode if testing

### After Classification:

- [ ] Check logs: `logs/classifier_YYYYMMDD.log`
- [ ] Review results in Data Reviewer
- [ ] Verify data quality (side-by-side comparison)
- [ ] Note any errors or missing data
- [ ] Adjust schema/prompts if needed
- [ ] Re-classify problematic pages

---

## Troubleshooting Checklist

**Problem: No data extracted**
- [ ] Check LLM API key is valid
- [ ] Enable debug mode to see responses
- [ ] Check logs for errors
- [ ] Verify pages have content
- [ ] Try simpler schema first

**Problem: Wrong data types (arrays instead of dicts)**
- [ ] Review prompt examples
- [ ] Add more explicit examples
- [ ] Check normalization is working
- [ ] Update CRITICAL DATA TYPE RULES

**Problem: Truncated responses**
- [ ] Increase max_tokens (4000 → 6000)
- [ ] Reduce input length (5000 → 3000)
- [ ] Use simpler schema
- [ ] Check model token limits

**Problem: Low success rate**
- [ ] Test on known good pages
- [ ] Review actual LLM responses
- [ ] Simplify prompt
- [ ] Try different model
- [ ] Check if pages have actual visa data

---

## Next Steps

1. **Read full guide:** `docs/CLASSIFIER_CUSTOMIZATION_GUIDE.md`
2. **Explore Classifier Settings page**
3. **Test on 5-10 pages first**
4. **Review extraction quality in Data Reviewer**
5. **Iterate and improve**

---

**Quick Links:**
- Full Customization Guide: `/docs/CLASSIFIER_CUSTOMIZATION_GUIDE.md`
- Data Reviewer Guide: `/docs/DATA_REVIEWER_GUIDE.md`
- Classifier Service Docs: `/docs/CLASSIFIER_SERVICE.md`

---

**Happy Classifying! 🚀**
