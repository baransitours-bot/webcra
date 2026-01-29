# Data Reviewer - User Guide

## Overview

The **Data Reviewer** is a human-friendly viewer for reviewing crawled pages and classified content. It provides comprehensive tools to inspect, verify, and validate the quality of data extraction.

## Access

Navigate to: **🔍 Data Reviewer** page in the Streamlit admin UI

## Features

### 1. 📄 Crawled Pages Review

**Purpose:** Inspect raw crawled content with full metadata

**Features:**
- **Filters:**
  - Country filter
  - Classification status (All/Classified/Unclassified)
  - Sort options (Recent/Oldest/Title A-Z)

- **Page Details:**
  - Metadata: Country, ID, Version, Crawl timestamp
  - Content Stats: Title length, content size, word count, links found
  - Full URL display
  - Classification status indicator (✅ Classified / ⏳ Unclassified)

- **Content Tabs:**
  - **Content:** Full page text with preview/expand options
  - **Links:** All extracted links from the page
  - **Attachments:** PDFs and other file attachments
  - **Breadcrumbs:** Page navigation path
  - **Raw Metadata:** Complete metadata JSON

- **Actions:**
  - Download content as TXT file
  - View full content (expandable)

**Status Indicators:**
- ✅ **Classified:** This page has been processed and data extracted
- ⏳ **Unclassified:** This page is waiting to be classified

---

### 2. 🎫 Visa Review

**Purpose:** Review classified visa data in human-readable format

**Features:**
- **Filters:**
  - Country filter
  - Category filter (work/study/family/business/tourist/etc.)
  - Sort options (Recent/Oldest/Name A-Z)

- **Visa Display:**
  - **Basic Info:** Visa type, country, category, ID, version
  - **Fees & Processing:** Application fee, processing time, all fee types
  - **Timestamps:** When classified, source URLs

- **Detailed Tabs:**
  - **✅ Requirements:**
    - Age requirements (min/max with notes)
    - Education requirements
    - Work experience (years)
    - Language requirements
    - Skills list
    - Occupation requirements
    - Other requirements
    - Full JSON view

  - **💰 Fees Detail:**
    - All fee types displayed as metrics
    - Complete fee breakdown JSON

  - **📄 Documents:**
    - Numbered list of required documents

  - **🔗 Sources:**
    - All source URLs
    - Button to view original crawled page
    - Source page content viewer

  - **📋 Raw JSON:**
    - Complete visa data in JSON format
    - Useful for debugging

**Visual Indicators:**
- 💼 Work visas
- 📚 Study visas
- 👨‍👩‍👧 Family visas
- 💰 Business visas
- ✈️ Tourist visas
- 🏡 Permanent residence
- ⏳ Temporary visas

---

### 3. 📖 General Content Review

**Purpose:** Review classified general immigration content

**Features:**
- **Filters:**
  - Country filter
  - Content type filter (guide/faq/process/requirements/timeline/overview/etc.)
  - Sort options (Recent/Oldest/Title A-Z)

- **Content Display:**
  - **Metadata:** Type, country, ID, version
  - **Audience Info:** Target audience, difficulty level, topics
  - **Stats:** Key points count, links count, content size, classification date

- **Detailed Tabs:**
  - **📝 Summary & Key Points:**
    - Content summary (200-word overview)
    - Numbered list of key takeaways

  - **📄 Full Content:**
    - Preview (first 2000 chars)
    - Expandable full content
    - Download as TXT option

  - **🔗 Application Links:**
    - All extracted application/resource links
    - Link labels and URLs

  - **🌐 Source:**
    - Original source URL
    - View source page button
    - Source page content viewer

  - **📋 Raw JSON:**
    - Complete content data in JSON

**Content Type Icons:**
- 📘 Guides
- ❓ FAQs
- ⚙️ Processes
- 📋 Requirements
- 📅 Timelines
- 📊 Overviews
- 💼 Employment info
- 🏥 Healthcare info
- 💎 Benefits info
- 🎓 Education info

---

### 4. 🔄 Side-by-Side Comparison

**Purpose:** Compare raw crawled content with extracted structured data

**Features:**
- **Comparison Types:**
  - Visa comparison
  - General content comparison

- **Layout:**
  - **Left Panel:** Original crawled page
    - Full URL and title
    - Complete raw content

  - **Right Panel:** Extracted structured data
    - Visa type or content title
    - Category/type
    - Complete structured JSON

- **Benefits:**
  - Verify extraction accuracy
  - Identify missing information
  - Quality assurance
  - Debugging classifier issues

---

## Usage Workflows

### Workflow 1: Quality Assurance

1. Go to **🔄 Side-by-Side Comparison**
2. Select a classified item (visa or content)
3. Review:
   - Is all important data extracted?
   - Are there any errors or missing fields?
   - Is the categorization correct?
4. If issues found → Note them for classifier improvements

### Workflow 2: Verify Unclassified Pages

1. Go to **📄 Crawled Pages Review**
2. Filter by "Unclassified"
3. Review pages to understand why they weren't classified:
   - Is it a valid immigration page?
   - Is content too short?
   - Is it a navigation/menu page?
4. Decide: Reclassify or ignore

### Workflow 3: Content Validation

1. Go to **🎫 Visa Review** or **📖 General Content Review**
2. Select a country or category
3. Review each item:
   - Check requirements completeness
   - Verify fees are correct
   - Ensure documents list is complete
4. Export JSON for external validation

### Workflow 4: Debugging Classification Issues

1. Check logs for failed classifications
2. Go to **📄 Crawled Pages Review**
3. Find the problematic page
4. View full content
5. Go to **🔄 Side-by-Side Comparison**
6. Compare what should have been extracted vs what was
7. Adjust classifier schema/prompts accordingly

---

## Tips for Effective Review

### For Crawled Pages:
- ✅ Check content length - too short pages may not classify well
- ✅ Review breadcrumbs - helps understand page context
- ✅ Check links - identifies if page is index/navigation vs content
- ✅ Download content for offline review if needed

### For Visas:
- ✅ Always check requirements completeness
- ✅ Verify fees are in correct currency
- ✅ Ensure processing time is reasonable
- ✅ Check source URLs to validate accuracy

### For General Content:
- ✅ Review summary quality - should be clear and concise
- ✅ Check key points - should be actionable takeaways
- ✅ Verify application links work
- ✅ Ensure content type is correctly classified

### For Side-by-Side Comparison:
- ✅ Look for information in source that wasn't extracted
- ✅ Check for misclassifications (wrong category/type)
- ✅ Verify structured data matches source content
- ✅ Note patterns of missing data for schema improvements

---

## Common Issues and Solutions

### Issue: Page shows "Unclassified" but looks valid

**Possible Causes:**
- Page content too short
- LLM didn't recognize it as immigration content
- JSON extraction failed

**Solutions:**
1. Check classifier logs for errors
2. Try reclassifying with different schema preset
3. Adjust extraction schema to be more inclusive

### Issue: Extracted data missing important fields

**Possible Causes:**
- Field not enabled in extraction schema
- LLM couldn't find the information
- Information in non-standard format

**Solutions:**
1. Check schema preset (basic/standard/comprehensive)
2. Review source content - is info actually there?
3. Adjust schema to include the field
4. Improve LLM prompt with better examples

### Issue: Wrong category assigned

**Possible Causes:**
- Ambiguous page content
- LLM misinterpreted visa type

**Solutions:**
1. Review source content context
2. Check if visa name is misleading
3. Improve classifier prompts with category examples
4. Consider manual correction in database

### Issue: Fees showing as array instead of dictionary

**Cause:** LLM returned wrong data structure (should be fixed in latest version)

**Solution:**
- This should be auto-normalized now
- If still occurs, check classifier logs
- Verify you're using latest extraction_schema.py

---

## Data Export Options

All review tabs support exporting data:

1. **Crawled Pages:**
   - Download individual page as TXT
   - Export all as JSON (from Database page)

2. **Visas:**
   - View/copy raw JSON
   - Export all visas (from Database page)

3. **General Content:**
   - Download content as TXT
   - View/copy raw JSON
   - Export all content (from Database page)

---

## Integration with Other Pages

The Data Reviewer integrates with:

- **🕷️ Crawler:** Review pages after crawling
- **📊 Classifier:** Verify classification results
- **💾 Database:** Export validated data
- **⚙️ Settings:** Adjust based on review findings

**Recommended Workflow:**
1. Crawl pages (Crawler page)
2. Classify content (Classifier page)
3. **Review results (Data Reviewer page)** ← You are here
4. Adjust settings if needed (Settings/Config pages)
5. Re-classify if improvements needed

---

## Performance Tips

- **Large Content:** Use preview mode first, then expand if needed
- **Many Items:** Use filters to narrow down review scope
- **Slow Loading:** Review in batches by country/category
- **Comparison View:** Compare 5-10 items at a time for efficiency

---

## Future Enhancements (Potential)

- [ ] Mark items as "Verified" or "Needs Review"
- [ ] Add inline editing capabilities
- [ ] Bulk export selected items
- [ ] Search/filter by specific fields (fees, requirements)
- [ ] Quality scoring (completeness %)
- [ ] Side-by-side highlighting (diff view)
- [ ] Export comparison reports

---

## Questions?

For issues or suggestions:
1. Check classifier logs: `logs/classifier_YYYYMMDD.log`
2. Review extraction schema: `shared/extraction_schema.py`
3. Check database schema: `shared/database.py`
4. Review data models: `shared/models.py`

---

**Happy Reviewing! 🔍**
