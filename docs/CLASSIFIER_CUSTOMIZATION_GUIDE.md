# Classifier Customization Guide

## Overview

This guide explains how to customize the classifier to extract exactly the data you need with maximum accuracy.

## Quick Navigation

1. [Page Selection](#1-page-selection)
2. [Schema Customization](#2-schema-customization)
3. [Prompt Engineering](#3-prompt-engineering)
4. [Advanced Configuration](#4-advanced-configuration)
5. [Troubleshooting](#5-troubleshooting)

---

## 1. Page Selection

### Where to Configure
**📊 Classifier** page → **Configuration** tab → **Page Selection** expander

### Selection Modes

#### 1.1 All Pages (Default)
- Processes all crawled pages
- Respects "Skip Already Classified" setting
- Best for initial classification

**When to use:**
- First time classifying
- Want complete coverage
- No specific target pages

#### 1.2 By Country
- Uses the "Filter by Countries" multiselect
- Only pages from selected countries
- Fast filtering

**When to use:**
- Focus on specific countries
- Testing classifier on one country
- Country-specific data updates

#### 1.3 By URL Pattern
- Filter pages whose URLs contain a pattern
- Case-insensitive matching
- Shows preview of matching pages

**Examples:**
```
Pattern: "work-permit"
→ Matches: .../work-permit-details, .../apply-work-permit, etc.

Pattern: "/visas/skilled-worker"
→ Matches: canada.ca/visas/skilled-worker, .../visas/skilled-worker-program

Pattern: "temporary-residence"
→ Matches: any URL with "temporary-residence"
```

**When to use:**
- Classify specific visa types
- Re-process problematic pages
- Test prompt changes on subset

#### 1.4 Select Manually
- Choose individual pages from a list
- Pagination for large datasets
- Filter by country first, then select pages

**Workflow:**
1. Optionally filter by countries
2. Browse pages (20 per page)
3. Check boxes for pages you want
4. Selection persists across pages
5. View count in "Selected Pages" metric

**When to use:**
- Quality assurance on specific pages
- Re-classify after manual review
- Test on hand-picked examples

---

## 2. Schema Customization

### 2.1 Understanding Schema Presets

**Location:** `shared/extraction_schema.py` → `SCHEMA_PRESETS` (line ~10)

Three built-in presets:

| Preset | Fields | Speed | Cost | Use Case |
|--------|--------|-------|------|----------|
| **Basic** | 6 core fields | Fast | Low | Quick overview, testing |
| **Standard** | 10+ fields | Medium | Medium | Production (recommended) |
| **Comprehensive** | 15+ fields | Slow | High | Complete data, research |

### 2.2 Viewing Presets

**⚙️ Classifier Settings** page → **Schema Presets** tab

See exactly what each preset extracts:
- Enabled fields list
- Subfields for nested data
- Full JSON structure

### 2.3 Changing Default Preset

**File:** `shared/extraction_schema.py`

**Line:** ~268-270

```python
def get_default_schema() -> str:
    """Get default schema preset name"""
    return "standard"  # ← Change to "basic" or "comprehensive"
```

**Steps:**
1. Open `shared/extraction_schema.py`
2. Find `get_default_schema()` function
3. Change return value to desired preset
4. Save file
5. Restart Streamlit

**Example - Use Basic Schema:**
```python
def get_default_schema() -> str:
    return "basic"  # Fast, essential fields only
```

### 2.4 Creating Custom Schemas

#### Option A: Interactive Builder (Recommended for Beginners)

**⚙️ Classifier Settings** → **Custom Schema** tab

1. Check/uncheck fields you want
2. Select subfields for nested data
3. Click "Preview Schema Structure"
4. Copy the JSON output

#### Option B: Edit Source File (Advanced)

**File:** `shared/extraction_schema.py`

**Line:** ~10 (inside `SCHEMA_PRESETS` dict)

**Example - Create "Work Visas Only" Schema:**

```python
SCHEMA_PRESETS = {
    "basic": {...},
    "standard": {...},
    "comprehensive": {...},

    # Add custom schema
    "work_only": {
        "name": "Work Visas Only",
        "description": "Focused on work visa essentials",
        "fields": {
            "visa_type": {"enabled": True, "required": True},
            "country": {"enabled": True, "required": True},
            "category": {"enabled": True, "required": False},

            "requirements": {
                "enabled": True,
                "subfields": {
                    "age": True,
                    "education": True,
                    "experience_years": True,
                    "language": True,
                    "skills": True,
                    "occupation": True,
                    # Skip health, character, other
                    "health": False,
                    "character": False,
                    "other": False
                }
            },

            "fees": {
                "enabled": True,
                "subfields": {
                    "application_fee": True,
                    "biometrics_fee": True,
                    "processing_fee": True,
                    "total_estimated": True,
                    "currency": True,
                    # Skip medical, translation, service fees
                    "medical_fee": False,
                    "translation_fee": False,
                    "service_fee": False
                }
            },

            "processing_time": {"enabled": True},
            "documents_required": {"enabled": True},

            # Skip benefits, restrictions, renewal, etc.
            "benefits": {"enabled": False},
            "restrictions": {"enabled": False},
            "renewal": {"enabled": False}
        }
    }
}
```

**Then update default:**

```python
def get_default_schema() -> str:
    return "work_only"  # Use your custom schema
```

### 2.5 Field Descriptions

**Core Fields (Always Required):**
- `visa_type`: Name of the visa program
- `country`: Country code/name

**Optional Fields:**

| Field | Data Type | Example | When to Enable |
|-------|-----------|---------|----------------|
| `category` | String | "work", "study", "family" | Always recommended |
| `requirements` | Dict | `{"age": {"min": 18}, "education": "Bachelor's"}` | Essential for matching |
| `fees` | Dict | `{"application_fee": "$850 CAD"}` | Cost analysis |
| `processing_time` | String | "6-8 months" | Timeline planning |
| `documents_required` | List | `["Passport", "Degree"]` | Application prep |
| `eligibility` | Dict | `{"must_have": [...], "recommended": [...]}` | Pre-screening |
| `benefits` | Dict | `{"work_rights": "Full-time allowed"}` | Value proposition |
| `restrictions` | String/List | "Cannot change employer" | Risk assessment |
| `renewal` | Dict | `{"renewable": true, "max_renewals": 3}` | Long-term planning |

---

## 3. Prompt Engineering

### 3.1 Prompt Types

**File:** `shared/extraction_schema.py`

Three prompt builders:

| Function | Purpose | Line | When Used |
|----------|---------|------|-----------|
| `build_dual_extraction_prompt()` | Extract both visas AND general content | ~348 | Default (recommended) |
| `build_extraction_prompt()` | Visa data only | ~183 | Legacy, visa-focused |
| `build_general_content_prompt()` | General info only | ~285 | Guides, FAQs |

### 3.2 Customizing the Dual Extraction Prompt

**Location:** `shared/extraction_schema.py` → `build_dual_extraction_prompt()` (line ~348)

**Current Structure:**
```python
def build_dual_extraction_prompt(text: str, country: str, visa_schema: Dict) -> str:
    text_sample = text[:5000]  # Input length limit

    # Build visa fields list
    visa_fields = [...]

    prompt = f"""Extract information from this government immigration webpage.

Country: {country}

Content:
{text_sample}

This page may contain:
1. SPECIFIC VISA/PROGRAM information
2. GENERAL VALUABLE INFORMATION
3. BOTH types
4. NEITHER

Extract and return as a JSON ARRAY with objects for each type found:
[
    {{"type": "visa", "data": {{...}}}},
    {{"type": "general", "data": {{...}}}}
]

CRITICAL DATA TYPE RULES:
❌ WRONG: "requirements": ["age 18+", "Bachelor's degree"]
✅ CORRECT: "requirements": {{"age": {{"min": 18}}, "education": "Bachelor's"}}
...

Rules:
1. Return ARRAY with 0, 1, or 2 objects
2. If page has SPECIFIC VISA info → include visa object
3. If page has ANY VALUABLE INFORMATION → include general object
...

Return ONLY valid JSON array, no other text."""

    return prompt
```

### 3.3 Common Customizations

#### Customization 1: Focus on Specific Visa Types

```python
# Add after "This page may contain:" section

**PRIORITY:** Focus on WORK VISAS and SKILLED MIGRATION programs.

If multiple visa types mentioned, prioritize:
1. Skilled worker programs
2. Work permits
3. Temporary work visas
4. Other visas (lower priority)
```

#### Customization 2: Strict Data Validation

```python
# Add to Rules section

11. VALIDATE all numeric data:
    - Ages must be between 0-100
    - Fees must be positive numbers
    - Processing times must include unit (days/months/years)
12. REJECT if data seems unreliable (e.g., "varies", "TBD", "contact us")
13. For fee ranges, use format: {{"min": 500, "max": 1000}}
```

#### Customization 3: Extract Additional Context

```python
# Add new fields to visa schema

"context": {{
    "last_updated": "YYYY-MM-DD or null",
    "source_section": "Which section of page this came from",
    "confidence": "high|medium|low - how confident you are"
}}
```

#### Customization 4: Handle Multi-Language Pages

```python
# Add at start of prompt

LANGUAGE HANDLING:
- Page may be in English, French, or both
- Extract data from BOTH languages if available
- Prefer official/English version if conflicting info
- Note in metadata if bilingual: {{"bilingual": true}}
```

#### Customization 5: Structured Dates

```python
# In Rules section

8. For ALL dates, use ISO format: YYYY-MM-DD
   Examples:
   - "January 15, 2024" → "2024-01-15"
   - "15/01/2024" → "2024-01-15"
   - "Q2 2024" → "2024-04-01" (first day of quarter)
```

### 3.4 Testing Prompt Changes

**Workflow:**
1. Edit `shared/extraction_schema.py`
2. Save file
3. Restart Streamlit
4. Go to **Classifier** page
5. Use **Page Selection** → **By URL Pattern** to test on specific pages
6. Enable **Show LLM Responses** in Advanced Settings
7. Run classification
8. Review output in logs and debug panel
9. Iterate until satisfied

**Pro Tip:** Test on 5-10 pages before running full classification

---

## 4. Advanced Configuration

### 4.1 LLM Parameters

**File:** `services/classifier/engine.py`

**Location:** `chat_with_more_tokens()` function (line ~415-445)

#### 4.1.1 Max Tokens

```python
response = self.llm_client.client.chat.completions.create(
    model=model,
    messages=messages,
    temperature=0.3,
    max_tokens=4000  # ← Adjust this
)
```

**What it controls:** Maximum length of LLM response

**Values:**
- `2000`: Fast, cheap, may truncate complex data
- `4000`: Balanced (current default)
- `6000`: Comprehensive, slower, more expensive
- `8000`: Maximum detail (check model limits)

**When to increase:**
- Getting "Unterminated string" errors
- Complex visas with many requirements
- Comprehensive schema preset

**When to decrease:**
- Simple data extraction
- Budget constraints
- Fast processing needed

#### 4.1.2 Temperature

```python
temperature=0.3  # ← Adjust this (0.0 to 1.0)
```

**What it controls:** Creativity/randomness of responses

**Values:**
- `0.0`: Deterministic, factual, no creativity
- `0.1-0.3`: Recommended for data extraction
- `0.5-0.7`: Balanced (not recommended here)
- `0.8-1.0`: Creative, unpredictable (avoid)

**Recommendation:** Keep at `0.1-0.3` for consistent data extraction

### 4.2 Input Length Control

**File:** `shared/extraction_schema.py`

**Location:** All prompt builder functions

```python
text_sample = text[:5000] if len(text) > 5000 else text
```

**Change 5000 to:**
- `3000`: Faster, cheaper, may miss data at end
- `5000`: Balanced (current default)
- `8000`: More context, risks token limits
- `10000`: Maximum context (only with high max_tokens)

**Formula:** `input_tokens + max_tokens < model_token_limit`

**Example:**
- Model limit: 8000 tokens
- Input: 5000 chars (~1250 tokens)
- Max tokens: 4000
- Total: ~5250 tokens ✅ (within limit)

### 4.3 Data Normalization

**File:** `services/classifier/engine.py`

**Location:** `_normalize_llm_data()` method (line ~480-550)

**Purpose:** Auto-fix common LLM mistakes

**Current fixes:**
1. Arrays → Dicts for requirements/fees
2. String links → Objects
3. Missing age structure
4. Empty/null handling

**Add custom normalization:**

```python
def _normalize_llm_data(self, data: Dict, item_type: str) -> Dict:
    # ... existing normalization ...

    # CUSTOM: Normalize country codes
    if 'country' in data:
        country_map = {
            'USA': 'United States',
            'UK': 'United Kingdom',
            'UAE': 'United Arab Emirates',
            'AUS': 'Australia'
        }
        data['country'] = country_map.get(data['country'].upper(), data['country'])

    # CUSTOM: Ensure processing_time has unit
    if 'processing_time' in data and data['processing_time']:
        pt = str(data['processing_time'])
        if pt.isdigit():  # Just a number, no unit
            data['processing_time'] = f"{pt} days"  # Add default unit

    # CUSTOM: Validate fee amounts
    if 'fees' in data and isinstance(data['fees'], dict):
        for fee_type, amount in data['fees'].items():
            if isinstance(amount, str):
                # Remove extra spaces, standardize format
                amount = amount.strip()
                data['fees'][fee_type] = amount

    return data
```

### 4.4 Error Handling

**Truncation Recovery** (line ~495-535):
- Attempts to salvage partial JSON
- Extracts first complete object
- Logs warning for review

**JSON Extraction** (line ~450-480):
- Handles markdown code blocks
- Strips extra text
- Smart bracket counting

**To disable recovery** (not recommended):
```python
# Comment out the truncation recovery block
# except json.JSONDecodeError as e:
#     # ... recovery code ...
#     pass
```

---

## 5. Troubleshooting

### 5.1 Common Issues

#### Issue: "No pages match your selection criteria"

**Cause:** Selection mode too restrictive

**Solutions:**
- Check URL pattern is correct (case-insensitive)
- Verify manually selected pages exist
- Try "All Pages" mode first

#### Issue: LLM returns wrong data types

**Example:**
```json
"requirements": ["age 18+", "Bachelor's"]  // Array (WRONG)
```

**Solutions:**
1. Check `shared/extraction_schema.py` → prompt examples
2. Make examples MORE explicit
3. Add to CRITICAL DATA TYPE RULES section
4. Test with `show_llm_response` enabled

#### Issue: Fields missing in output

**Cause:** Field not enabled in schema OR LLM didn't find data

**Solutions:**
1. Check schema preset - is field enabled?
2. Review source page - is data actually there?
3. Check logs for "Could not extract"
4. Adjust prompt to emphasize field importance

#### Issue: Truncated JSON responses

**Example:**
```
❌ JSON parsing failed: Unterminated string
```

**Solutions:**
1. Increase `max_tokens` from 4000 to 6000
2. Reduce input length from 5000 to 3000
3. Use simpler schema (fewer fields)
4. Check model token limits

#### Issue: High error rate

**Solutions:**
1. Check logs: `logs/classifier_YYYYMMDD.log`
2. Enable "Show LLM Responses" for debugging
3. Test on 5-10 pages with URL pattern
4. Adjust prompt based on actual responses
5. Consider different model (some models better at JSON)

### 5.2 Debugging Workflow

**Step 1: Enable Debug Mode**
- Classifier → Configuration → Advanced Settings
- Check "Show LLM Responses"

**Step 2: Test on Subset**
- Use Page Selection → By URL Pattern
- Select 5-10 representative pages
- Run classification

**Step 3: Review Output**
- Check live logs for errors
- Expand "LLM Responses (Debug)" section
- Compare input text vs output JSON

**Step 4: Identify Pattern**
- Same error on all pages? → Prompt issue
- Random errors? → Model temperature too high
- Specific pages only? → Content-specific issue

**Step 5: Iterate**
- Make ONE change at a time
- Test again on same subset
- Measure improvement
- Repeat until satisfied

### 5.3 Performance Optimization

#### For Speed:
1. Use "basic" schema preset
2. Reduce input length (3000 chars)
3. Lower max_tokens (2000)
4. Use faster model (gemini-2.0-flash)
5. Skip already classified pages

#### For Quality:
1. Use "comprehensive" schema preset
2. Increase input length (8000 chars)
3. Higher max_tokens (6000)
4. Use better model (claude-3.5-sonnet)
5. Re-classify all pages

#### For Cost:
1. Use free models (gemini-2.0-flash:free)
2. Basic schema
3. Skip classified pages
4. Lower max_tokens
5. Process fewer pages

---

## 6. Advanced Examples

### Example 1: Extract Only Age and Education

**File:** `shared/extraction_schema.py`

```python
"minimal_requirements": {
    "name": "Minimal Requirements",
    "description": "Only age and education",
    "fields": {
        "visa_type": {"enabled": True, "required": True},
        "country": {"enabled": True, "required": True},
        "category": {"enabled": True},
        "requirements": {
            "enabled": True,
            "subfields": {
                "age": True,
                "education": True,
                # Disable everything else
                "experience_years": False,
                "language": False,
                "skills": False,
                "occupation": False,
                "health": False,
                "character": False,
                "other": False
            }
        },
        # Disable all other fields
        "fees": {"enabled": False},
        "processing_time": {"enabled": False},
        "documents_required": {"enabled": False}
    }
}
```

### Example 2: Extract Fees in Structured Format

**File:** `shared/extraction_schema.py` (in prompt)

```python
# Add to prompt

CRITICAL FEE RULES:
1. Always extract currency symbol or code
2. For ranges, use: {{"min": 100, "max": 200, "currency": "USD"}}
3. For exact amounts: {{"amount": 150, "currency": "CAD"}}
4. Include all fee components separately:
   - "application_fee"
   - "biometrics_fee"
   - "medical_exam_fee"
   - etc.
5. Calculate "total_estimated" as sum of all known fees
```

### Example 3: Multi-Stage Processing

**Workflow:**

1. **Stage 1: Quick Scan (Basic Schema)**
   - Identify all visas
   - Get basic categorization
   - Fast overview

2. **Stage 2: Detailed Extraction (Comprehensive Schema)**
   - Use URL pattern to re-classify interesting visas
   - Extract complete details
   - Quality over speed

**Commands:**
```bash
# Stage 1
# Set schema preset to "basic"
# Run on all pages, skip classified

# Stage 2
# Set schema preset to "comprehensive"
# Use URL pattern: "skilled-worker"
# Uncheck "Skip Already Classified"
# Run classification
```

---

## 7. Best Practices

### Do's ✅

1. **Test on small subset first** - Use URL pattern or manual selection
2. **Enable debug mode when developing** - See actual LLM responses
3. **Make incremental changes** - One modification at a time
4. **Check logs regularly** - `logs/classifier_YYYYMMDD.log`
5. **Validate output** - Use Data Reviewer to verify quality
6. **Document custom schemas** - Add descriptive names and comments
7. **Version control prompts** - Save old versions before modifying
8. **Start with standard preset** - Customize only if needed

### Don'ts ❌

1. **Don't skip testing** - Always test before full run
2. **Don't ignore logs** - Errors show in logs first
3. **Don't use high temperature** - Keep at 0.1-0.3 for data extraction
4. **Don't exceed token limits** - Balance input and output
5. **Don't guess at fixes** - Use debug mode to see actual issues
6. **Don't over-customize** - Standard schema works for 90% of cases
7. **Don't forget to restart** - Restart Streamlit after code changes
8. **Don't process all pages on first try** - Start small

---

## 8. Quick Reference

### Key Files

| File | Purpose | What to Edit |
|------|---------|--------------|
| `shared/extraction_schema.py` | Schema & prompts | Presets, prompts, input length |
| `services/classifier/engine.py` | Classification logic | max_tokens, temperature, normalization |
| `pages/2_📊_Classifier.py` | UI & configuration | Page selection, display |
| `pages/11_⚙️_Classifier_Settings.py` | Settings page | Schema builder, documentation |

### Common Locations

**Schema Presets:** `shared/extraction_schema.py` line ~10

**Default Schema:** `shared/extraction_schema.py` line ~268

**Dual Extraction Prompt:** `shared/extraction_schema.py` line ~348

**LLM Parameters:** `services/classifier/engine.py` line ~415

**Data Normalization:** `services/classifier/engine.py` line ~480

**Page Selection UI:** `pages/2_📊_Classifier.py` line ~162

---

## 9. Getting Help

**Check Documentation:**
- This guide
- `docs/CLASSIFIER_SERVICE.md`
- `docs/DATA_REVIEWER_GUIDE.md`

**Review Logs:**
- `logs/classifier_YYYYMMDD.log`
- Enable "Show LLM Responses" in UI

**Test Tools:**
- Data Reviewer → Side-by-Side Comparison
- Classifier Settings → Preview Schema

**Debug Workflow:**
1. Select 5-10 problematic pages
2. Enable debug mode
3. Review LLM responses
4. Adjust prompt/schema
5. Re-test
6. Iterate

---

**Happy Classifying! 🎯**
