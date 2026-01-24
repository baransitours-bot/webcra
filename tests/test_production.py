"""
Production Readiness Test Suite
Verifies all components are properly configured and working
"""

import sys
import os
from typing import Dict, List, Tuple

# Color codes for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


class ProductionTester:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.warnings = []

    def test(self, name: str, func) -> bool:
        """Run a test and track results"""
        try:
            result = func()
            if result:
                self.passed.append(name)
                print(f"{GREEN}✓{RESET} {name}")
                return True
            else:
                self.failed.append(name)
                print(f"{RED}✗{RESET} {name}")
                return False
        except Exception as e:
            self.failed.append(f"{name}: {str(e)}")
            print(f"{RED}✗{RESET} {name}: {str(e)}")
            return False

    def warn(self, message: str):
        """Add a warning"""
        self.warnings.append(message)
        print(f"{YELLOW}⚠{RESET} {message}")

    def section(self, title: str):
        """Print section header"""
        print(f"\n{BLUE}{'=' * 60}{RESET}")
        print(f"{BLUE}{title}{RESET}")
        print(f"{BLUE}{'=' * 60}{RESET}\n")

    def summary(self):
        """Print test summary"""
        print(f"\n{BLUE}{'=' * 60}{RESET}")
        print(f"{BLUE}TEST SUMMARY{RESET}")
        print(f"{BLUE}{'=' * 60}{RESET}\n")

        print(f"{GREEN}Passed:{RESET} {len(self.passed)}")
        print(f"{RED}Failed:{RESET} {len(self.failed)}")
        print(f"{YELLOW}Warnings:{RESET} {len(self.warnings)}")

        if self.failed:
            print(f"\n{RED}Failed Tests:{RESET}")
            for test in self.failed:
                print(f"  - {test}")

        if self.warnings:
            print(f"\n{YELLOW}Warnings:{RESET}")
            for warning in self.warnings:
                print(f"  - {warning}")

        if not self.failed:
            print(f"\n{GREEN}✓ All critical tests passed! System is production-ready.{RESET}")
            return True
        else:
            print(f"\n{RED}✗ Some tests failed. Please fix issues before production deployment.{RESET}")
            return False


def main():
    tester = ProductionTester()

    # ===== ENVIRONMENT CONFIGURATION =====
    tester.section("1. Environment Configuration")

    def test_env_file():
        """Check if .env file exists"""
        return os.path.exists('.env')

    def test_db_config():
        """Check database configuration"""
        from dotenv import load_dotenv
        load_dotenv()
        required = ['DB_HOST', 'DB_NAME', 'DB_USER', 'DB_PASSWORD']
        for key in required:
            if not os.getenv(key):
                tester.warn(f"Missing {key} in .env")
                return False
        return True

    def test_api_key():
        """Check if LLM API key is configured"""
        from dotenv import load_dotenv
        load_dotenv()
        has_openrouter = os.getenv('OPENROUTER_API_KEY')
        has_openai = os.getenv('OPENAI_API_KEY')
        if not (has_openrouter or has_openai):
            tester.warn("No LLM API key configured (OPENROUTER_API_KEY or OPENAI_API_KEY)")
            return False
        return True

    tester.test(".env file exists", test_env_file)
    tester.test("Database configuration complete", test_db_config)
    tester.test("LLM API key configured", test_api_key)

    # ===== DATABASE CONNECTIVITY =====
    tester.section("2. Database Connectivity")

    def test_database_connection():
        """Test MySQL connection"""
        from shared.database import Database
        try:
            db = Database()
            with db.get_connection() as conn:
                from sqlalchemy import text
                result = conn.execute(text("SELECT 1"))
                result.fetchone()
            return True
        except Exception as e:
            print(f"    Error: {str(e)}")
            return False

    def test_database_tables():
        """Check if all required tables exist"""
        from shared.database import Database
        db = Database()
        required_tables = [
            'crawled_pages', 'visas', 'general_content',
            'countries', 'categories', 'document_types',
            'api_keys', 'embeddings', 'settings'
        ]
        try:
            with db.get_connection() as conn:
                from sqlalchemy import text
                result = conn.execute(text("SHOW TABLES"))
                existing_tables = [row[0] for row in result.fetchall()]

            for table in required_tables:
                if table not in existing_tables:
                    print(f"    Missing table: {table}")
                    return False
            return True
        except Exception as e:
            print(f"    Error: {str(e)}")
            return False

    tester.test("MySQL connection successful", test_database_connection)
    tester.test("All required tables exist", test_database_tables)

    # ===== DEPENDENCIES =====
    tester.section("3. Python Dependencies")

    def test_dependencies():
        """Check if all required packages are installed"""
        required_packages = [
            'streamlit', 'fastapi', 'uvicorn', 'sqlalchemy',
            'pymysql', 'requests', 'python-dotenv', 'playwright'
        ]
        missing = []
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                missing.append(package)

        if missing:
            print(f"    Missing packages: {', '.join(missing)}")
            return False
        return True

    def test_playwright():
        """Check if Playwright browsers are installed"""
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                p.chromium.launch(headless=True).close()
            return True
        except Exception as e:
            tester.warn("Playwright browsers not installed. Run: playwright install chromium")
            return False

    tester.test("Required Python packages installed", test_dependencies)
    tester.test("Playwright browsers installed", test_playwright)

    # ===== SERVICES =====
    tester.section("4. Service Health")

    def test_crawler_service():
        """Check if crawler service is running"""
        import requests
        try:
            response = requests.get("http://localhost:8002/health", timeout=2)
            return response.status_code == 200
        except:
            tester.warn("Crawler service not running on port 8002")
            return False

    def test_data_api():
        """Check if data API is running"""
        import requests
        try:
            response = requests.get("http://localhost:8001/health", timeout=2)
            return response.status_code == 200
        except:
            tester.warn("Data API not running on port 8001")
            return False

    crawler_running = tester.test("Crawler service running (optional)", test_crawler_service)
    api_running = tester.test("Data API running (optional)", test_data_api)

    if not crawler_running:
        print(f"    {YELLOW}Note:{RESET} Start with: start-crawler-service.bat/sh")
    if not api_running:
        print(f"    {YELLOW}Note:{RESET} Start with: start-data-api.bat/sh")

    # ===== FILE STRUCTURE =====
    tester.section("5. File Structure")

    def test_file_structure():
        """Check if required directories and files exist"""
        required_paths = [
            'services/crawler',
            'services/classifier',
            'services/data_api',
            'shared/database.py',
            'shared/models.py',
            'shared/config_manager.py',
            'shared/production_utils.py',
            'pages',
            'data',
            'docs',
            'app.py',
            'requirements.txt',
            'CLAUDE.md'
        ]

        missing = []
        for path in required_paths:
            if not os.path.exists(path):
                missing.append(path)

        if missing:
            print(f"    Missing: {', '.join(missing)}")
            return False
        return True

    def test_startup_scripts():
        """Check if startup scripts exist"""
        scripts = [
            'start-crawler-service.bat',
            'start-crawler-service.sh',
            'start-data-api.bat',
            'start-data-api.sh'
        ]
        missing = [s for s in scripts if not os.path.exists(s)]

        if missing:
            print(f"    Missing scripts: {', '.join(missing)}")
            return False
        return True

    tester.test("Required directories and files exist", test_file_structure)
    tester.test("Startup scripts exist", test_startup_scripts)

    # ===== CONFIGURATION =====
    tester.section("6. Configuration")

    def test_config_loading():
        """Test config manager"""
        try:
            from shared.config_manager import get_config
            config = get_config()
            return config is not None
        except Exception as e:
            print(f"    Error: {str(e)}")
            return False

    def test_settings_in_db():
        """Check if settings table has data"""
        from shared.database import Database
        db = Database()
        try:
            settings = db.get_all_settings()
            return len(settings) > 0
        except Exception as e:
            print(f"    Error: {str(e)}")
            return False

    tester.test("Config manager loads successfully", test_config_loading)
    tester.test("Settings table populated", test_settings_in_db)

    # ===== SECURITY =====
    tester.section("7. Security")

    def test_api_keys_table():
        """Check API keys functionality"""
        from shared.database import Database
        db = Database()
        try:
            with db.get_connection() as conn:
                from sqlalchemy import text
                result = conn.execute(text("SELECT COUNT(*) FROM api_keys"))
                count = result.scalar()
            if count == 0:
                tester.warn("No API keys created yet. Create one via UI for external access.")
            return True
        except Exception as e:
            print(f"    Error: {str(e)}")
            return False

    def test_env_permissions():
        """Check .env file permissions (Unix only)"""
        if sys.platform == 'win32':
            return True  # Skip on Windows

        try:
            stat_info = os.stat('.env')
            permissions = oct(stat_info.st_mode)[-3:]
            if permissions not in ['600', '400']:
                tester.warn(f".env has insecure permissions: {permissions}. Should be 600 or 400")
                tester.warn("Fix with: chmod 600 .env")
            return True
        except:
            return True

    tester.test("API keys table accessible", test_api_keys_table)
    tester.test(".env file permissions check", test_env_permissions)

    # ===== DATA INTEGRITY =====
    tester.section("8. Data Integrity")

    def test_reference_data():
        """Check if reference data is populated"""
        from shared.database import Database
        db = Database()
        try:
            countries = db.get_countries()
            categories = db.get_categories()

            if len(countries) == 0:
                print("    No countries in database")
                return False
            if len(categories) == 0:
                print("    No categories in database")
                return False
            return True
        except Exception as e:
            print(f"    Error: {str(e)}")
            return False

    tester.test("Reference data populated", test_reference_data)

    # Print summary
    tester.summary()

    # Return exit code
    return 0 if not tester.failed else 1


if __name__ == "__main__":
    print(f"\n{BLUE}{'=' * 60}{RESET}")
    print(f"{BLUE}Immigration Data Pool - Production Readiness Test{RESET}")
    print(f"{BLUE}{'=' * 60}{RESET}\n")

    sys.exit(main())
