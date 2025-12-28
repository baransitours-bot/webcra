# Project Cleanup Plan

**Date:** December 28, 2025  
**Purpose:** Clean up project structure, remove redundant files, and organize for production  
**Status:** Ready for execution

---

## 🎯 Cleanup Objectives

1. **Remove redundant/obsolete files** - Clean up development artifacts
2. **Consolidate documentation** - Merge overlapping docs
3. **Organize directory structure** - Clear separation of concerns
4. **Remove development clutter** - Cache files, temp files, duplicates
5. **Streamline for production** - Keep only what's needed

---

## 📁 Files and Directories to Remove

### **Immediate Removal (Safe)**

#### **Development Artifacts**
```bash
# Cache and temporary files
rm -rf .pytest_cache/
rm -rf .hypothesis/
rm -rf __pycache__/ (all instances)
rm -rf services/__pycache__/
rm -rf shared/__pycache__/
rm -rf tests/__pycache__/
rm -rf scripts/__pycache__/

# Virtual environments (user-specific)
rm -rf venv/
rm -rf venv_linux/

# IDE settings (user-specific)
rm -rf .vscode/
rm -rf .claude/

# Log files (regenerated)
rm -rf logs/
```

#### **Redundant Files**
```bash
# Duplicate CSV files (data is in database)
rm crawled_pages.csv
rm general_content.csv

# Mystery file
rm m

# Development test file
rm test_browser_crawler.py  # (duplicate of tests/test_browser_crawler_properties.py)
```

#### **Redundant Documentation**
```bash
# Remove overlapping plan directories
rm -rf plan/  # Superseded by final-plan/ and docs/
```

### **Conditional Removal (After Review)**

#### **Legacy Code (Keep for 1-2 weeks, then remove)**
```bash
# Old implementations - keep until fully tested
# rm -rf legacy/  # Remove after confirming new architecture works
```

#### **Development Scripts (Review and consolidate)**
```bash
# Keep essential scripts, remove duplicates
# Review scripts/ directory and remove unused ones
```

#### **Kiro Specs (Archive after project completion)**
```bash
# Keep for now - shows development history
# Consider moving to docs/archive/ later
```

---

## 📂 Directory Reorganization

### **Current Structure Issues**
- Multiple documentation directories (`docs/`, `final-plan/`, `plan/`)
- Mixed development and production files
- Unclear separation between active and archived content

### **Proposed New Structure**

```
immigration-crawler-demo/
├── 🚀 PRODUCTION FILES
│   ├── app.py                    # Main application
│   ├── main.py                   # CLI interface
│   ├── requirements.txt          # Dependencies
│   ├── .env.example             # Configuration template
│   ├── config.yaml              # Global config
│   ├── start-crawler-service.*  # Service startup scripts
│   └── start-ui.*               # UI startup scripts
│
├── 📁 CORE SYSTEM
│   ├── services/                # Business logic
│   ├── shared/                  # Common utilities
│   ├── pages/                   # UI pages
│   └── data/                    # Data storage
│
├── 📚 DOCUMENTATION
│   ├── README.md                # Quick start
│   ├── CLAUDE.md                # Developer guide
│   ├── docs/
│   │   ├── PROJECT_MASTER_PLAN.md      # Main project overview
│   │   ├── CRAWLER_SERVICE.md          # API documentation
│   │   ├── CRAWLER_FINAL_STATE_REPORT.md # Status report
│   │   └── archive/                    # Detailed technical docs
│   └── .kiro/                   # Development specs (temporary)
│
├── 🧪 TESTING
│   ├── tests/                   # Test files
│   └── scripts/                 # Utility scripts
│
└── 📦 DEVELOPMENT (gitignored)
    ├── venv/                    # Virtual environment
    ├── logs/                    # Log files
    ├── .pytest_cache/           # Test cache
    └── __pycache__/             # Python cache
```

---

## 🗂️ Documentation Consolidation

### **Current Documentation Chaos**
- `docs/` - 15 different files
- `final-plan/` - 6 files
- `plan/` - 6 files
- Root level - README.md, CLAUDE.md

### **Consolidation Plan**

#### **Keep as Primary Documentation**
```
docs/
├── PROJECT_MASTER_PLAN.md       # Main overview (already created)
├── CRAWLER_SERVICE.md           # API documentation
├── CRAWLER_FINAL_STATE_REPORT.md # Current status
└── archive/                     # Move detailed docs here
    ├── technical/               # Technical deep-dives
    ├── planning/                # Planning documents
    └── history/                 # Development history
```

#### **Files to Archive**
```bash
# Move to docs/archive/planning/
mv docs/CASE_MANAGER_MASTER_PLAN.md docs/archive/planning/
mv docs/COMPONENT_DIAGRAM.md docs/archive/planning/
mv docs/MY_REQUIREMENTS.md docs/archive/planning/
mv docs/MY_UNDERSTANDING.md docs/archive/planning/
mv docs/QUESTIONS_TO_ANSWER.md docs/archive/planning/

# Move to docs/archive/technical/
mv docs/BUILD_PROGRESS.md docs/archive/technical/
mv docs/GENERAL_CONTENT_DESIGN.md docs/archive/technical/
mv docs/NEW_DATABASE_SCHEMA.md docs/archive/technical/
mv docs/RETRIEVER_SYSTEM.md docs/archive/technical/
mv docs/TEST_RESULTS_SUMMARY.md docs/archive/technical/
mv docs/TESTING_STRATEGY.md docs/archive/technical/

# Move to docs/archive/history/
mv final-plan/ docs/archive/history/
mv plan/ docs/archive/history/
```

---

## 🧹 Specific Cleanup Actions

### **Phase 1: Safe Removals (Execute Now)**

```bash
# Remove cache and temporary files
find . -name "__pycache__" -type d -exec rm -rf {} +
find . -name "*.pyc" -delete
rm -rf .pytest_cache/
rm -rf .hypothesis/
rm -rf logs/

# Remove user-specific files
rm -rf venv/
rm -rf venv_linux/
rm -rf .vscode/
rm -rf .claude/

# Remove redundant files
rm crawled_pages.csv
rm general_content.csv
rm m
rm test_browser_crawler.py

# Remove redundant documentation
rm -rf plan/
```

### **Phase 2: Documentation Reorganization**

```bash
# Create archive structure
mkdir -p docs/archive/{planning,technical,history}

# Move planning documents
mv docs/CASE_MANAGER_MASTER_PLAN.md docs/archive/planning/
mv docs/COMPONENT_DIAGRAM.md docs/archive/planning/
mv docs/MY_REQUIREMENTS.md docs/archive/planning/
mv docs/MY_UNDERSTANDING.md docs/archive/planning/
mv docs/QUESTIONS_TO_ANSWER.md docs/archive/planning/
mv docs/QUICK_START_BUILDING.md docs/archive/planning/
mv docs/README_CASE_MANAGER.md docs/archive/planning/

# Move technical documents
mv docs/BUILD_PROGRESS.md docs/archive/technical/
mv docs/GENERAL_CONTENT_DESIGN.md docs/archive/technical/
mv docs/NEW_DATABASE_SCHEMA.md docs/archive/technical/
mv docs/RETRIEVER_SYSTEM.md docs/archive/technical/
mv docs/TEST_RESULTS_SUMMARY.md docs/archive/technical/
mv docs/TESTING_STRATEGY.md docs/archive/technical/

# Move history
mv final-plan/ docs/archive/history/
```

### **Phase 3: Code Cleanup (After Testing)**

```bash
# Remove legacy code (after 1-2 weeks of testing)
# rm -rf legacy/

# Clean up services/crawler/browser/ redundancy
# (Keep for now - it's the actual implementation)

# Review and clean scripts/
# (Keep essential ones, remove duplicates)
```

---

## 📋 Updated .gitignore

Add these entries to `.gitignore`:

```gitignore
# Development environments
venv/
venv_linux/
env/
ENV/

# IDE settings
.vscode/
.idea/
.claude/

# Python cache
__pycache__/
*.pyc
*.pyo
*.pyd
.Python

# Testing
.pytest_cache/
.hypothesis/
.coverage
htmlcov/

# Logs
logs/
*.log

# OS files
.DS_Store
Thumbs.db

# Data files (keep structure, ignore content)
data/*.db-shm
data/*.db-wal
data/processed/*.json
data/raw/*

# Temporary files
*.tmp
*.temp
.cache/
```

---

## 🎯 Benefits After Cleanup

### **Reduced Complexity**
- **Before**: 200+ files across 15+ directories
- **After**: ~150 files with clear organization

### **Clearer Structure**
- **Production files** clearly separated from development
- **Documentation** organized by purpose
- **Code** follows consistent patterns

### **Easier Navigation**
- New developers can find what they need quickly
- Production deployment is straightforward
- Maintenance is simplified

### **Smaller Repository**
- Faster cloning and syncing
- Reduced storage requirements
- Cleaner git history

---

## ⚠️ Risks and Mitigation

### **Risk: Accidentally Delete Important Files**
**Mitigation**: 
- Create backup before cleanup: `git commit -am "Pre-cleanup backup"`
- Test system after each phase
- Keep cleanup script for easy reversal

### **Risk: Break Development Workflow**
**Mitigation**:
- Update documentation with new structure
- Test all startup scripts after cleanup
- Update any hardcoded paths

### **Risk: Lose Development History**
**Mitigation**:
- Move files to archive instead of deleting
- Keep git history intact
- Document what was moved where

---

## 🚀 Execution Plan

### **Step 1: Backup**
```bash
git add .
git commit -m "Pre-cleanup backup - full project state"
git tag "pre-cleanup-backup"
```

### **Step 2: Execute Phase 1 (Safe Removals)**
```bash
# Run the safe removal commands
# Test that app still works: streamlit run app.py
```

### **Step 3: Execute Phase 2 (Documentation)**
```bash
# Reorganize documentation
# Update any references to moved files
```

### **Step 4: Test Everything**
```bash
# Test main application
streamlit run app.py

# Test crawler service
./start-crawler-service.sh

# Run tests
python -m pytest tests/
```

### **Step 5: Update Documentation**
```bash
# Update README.md with new structure
# Update any path references
# Commit changes
```

### **Step 6: Phase 3 (Later)**
```bash
# After 1-2 weeks of testing
# Remove legacy code
# Final cleanup
```

---

## 📊 Cleanup Checklist

### **Immediate Actions**
- [ ] Create backup commit
- [ ] Remove cache and temp files
- [ ] Remove redundant files
- [ ] Remove user-specific directories
- [ ] Test application works

### **Documentation Reorganization**
- [ ] Create archive directory structure
- [ ] Move planning documents to archive
- [ ] Move technical documents to archive
- [ ] Move history to archive
- [ ] Update path references

### **Code Organization**
- [ ] Review scripts directory
- [ ] Clean up test files
- [ ] Update .gitignore
- [ ] Test all functionality

### **Final Steps**
- [ ] Update README.md
- [ ] Update CLAUDE.md
- [ ] Commit all changes
- [ ] Tag as "post-cleanup"

---

## 🏁 Success Criteria

**Cleanup is successful when:**
1. ✅ Project structure is clear and logical
2. ✅ All functionality still works
3. ✅ Documentation is organized and findable
4. ✅ Repository size is reduced by 30%+
5. ✅ New developers can navigate easily
6. ✅ Production deployment is straightforward

---

**Ready to execute? Start with Phase 1 safe removals!**