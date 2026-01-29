#!/usr/bin/env python3
"""
Immigration Data Pool - Universal Launcher
The Red Button - One command to start everything

Usage:
    python start.py           # Start all services
    python start.py --ui      # Start only Admin UI
    python start.py --api     # Start only Data API
    python start.py --crawler # Start only Crawler Service
    python start.py --check   # Check configuration only
"""

import os
import sys
import subprocess
import time
import signal
import argparse
import webbrowser
from pathlib import Path

# ANSI colors
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'

    @staticmethod
    def disable():
        Colors.GREEN = ''
        Colors.RED = ''
        Colors.YELLOW = ''
        Colors.CYAN = ''
        Colors.BOLD = ''
        Colors.END = ''

# Disable colors on Windows if not supported
if sys.platform == 'win32':
    try:
        os.system('')  # Enable ANSI on Windows 10+
    except:
        Colors.disable()


def print_banner():
    """Print startup banner"""
    print(f"""
{Colors.CYAN}============================================================
  IMMIGRATION DATA POOL - STARTUP
============================================================{Colors.END}
""")


def print_success():
    """Print success message with service URLs"""
    print(f"""
{Colors.GREEN}============================================================
  ALL SERVICES STARTED SUCCESSFULLY!
============================================================{Colors.END}

  Admin UI:       {Colors.BOLD}http://localhost:8501{Colors.END}
  Crawler API:    http://localhost:8065
  Data API:       http://localhost:8001
  API Docs:       http://localhost:8001/docs

  Press Ctrl+C to stop all services.
""")


def check_python():
    """Check Python version"""
    print(f"{Colors.CYAN}[1/5] Checking Python...{Colors.END}")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print(f"{Colors.RED}ERROR: Python 3.10+ required (found {version.major}.{version.minor}){Colors.END}")
        return False
    print(f"      Python {version.major}.{version.minor}.{version.micro} found")
    return True


def check_venv():
    """Check if running in virtual environment"""
    print(f"{Colors.CYAN}[2/5] Checking virtual environment...{Colors.END}")

    in_venv = hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)

    if in_venv:
        print("      Running in virtual environment")
    else:
        venv_path = Path("venv")
        if venv_path.exists():
            print(f"{Colors.YELLOW}      Virtual environment exists but not activated{Colors.END}")
            print("      Activate with: source venv/bin/activate (Linux/Mac) or venv\\Scripts\\activate (Windows)")
        else:
            print(f"{Colors.YELLOW}      No virtual environment found{Colors.END}")
            print("      Consider: python -m venv venv && pip install -r requirements.txt")
    return True


def check_env():
    """Check .env file exists and has required values"""
    print(f"{Colors.CYAN}[3/5] Checking configuration...{Colors.END}")

    env_path = Path(".env")
    if not env_path.exists():
        print(f"{Colors.YELLOW}      .env file not found! Creating template...{Colors.END}")

        template = """# Immigration Data Pool Configuration

# Database - MySQL
DB_HOST=localhost
DB_PORT=3306
DB_NAME=immigration_data_pool
DB_USER=root
DB_PASSWORD=your_password_here

# LLM API Key (uncomment one)
# OPENROUTER_API_KEY=your_key_here
# OPENAI_API_KEY=your_key_here

# Service Ports
CRAWLER_PORT=8065
DATA_API_PORT=8001
STREAMLIT_PORT=8501
"""
        env_path.write_text(template)
        print(f"{Colors.RED}      IMPORTANT: Edit .env file with your database credentials!{Colors.END}")
        print("      Then run this script again.")
        return False

    print("      .env file found")
    return True


def check_database():
    """Test database connection"""
    print(f"{Colors.CYAN}[4/5] Testing database connection...{Colors.END}")

    try:
        # Import here to catch import errors
        from dotenv import load_dotenv
        load_dotenv()

        from shared.database import Database
        db = Database()
        print("      Database connected successfully")
        return True
    except ImportError as e:
        print(f"{Colors.RED}      Missing dependency: {e}{Colors.END}")
        print("      Run: pip install -r requirements.txt")
        return False
    except Exception as e:
        print(f"{Colors.RED}      Database connection failed: {e}{Colors.END}")
        print("      Please check:")
        print("        1. MySQL is running")
        print("        2. Database credentials in .env are correct")
        print("        3. Database 'immigration_data_pool' exists")
        print("")
        print("      To create database:")
        print('        mysql -u root -p -e "CREATE DATABASE immigration_data_pool CHARACTER SET utf8mb4;"')
        return False


def start_service(name, cmd, port):
    """Start a service as subprocess"""
    print(f"      Starting {name} on port {port}...")

    # Use Popen for non-blocking
    if sys.platform == 'win32':
        # Windows: create new console window
        process = subprocess.Popen(
            cmd,
            shell=True,
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
    else:
        # Unix: run in background
        process = subprocess.Popen(
            cmd,
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            preexec_fn=os.setsid
        )

    time.sleep(2)
    return process


def run_streamlit():
    """Run Streamlit in foreground"""
    cmd = "streamlit run app.py --server.port 8501"
    subprocess.run(cmd, shell=True)


class ServiceManager:
    """Manages service processes for cleanup"""

    def __init__(self):
        self.processes = []

    def add(self, process):
        self.processes.append(process)

    def cleanup(self, signum=None, frame=None):
        print("\n\nShutting down services...")
        for proc in self.processes:
            try:
                if sys.platform == 'win32':
                    proc.terminate()
                else:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except:
                pass
        sys.exit(0)


def main():
    parser = argparse.ArgumentParser(
        description="Immigration Data Pool - Universal Launcher",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python start.py           Start all services
  python start.py --ui      Start only Admin UI
  python start.py --api     Start only Data API
  python start.py --check   Check configuration only
        """
    )
    parser.add_argument('--ui', action='store_true', help='Start only Admin UI')
    parser.add_argument('--api', action='store_true', help='Start only Data API')
    parser.add_argument('--crawler', action='store_true', help='Start only Crawler Service')
    parser.add_argument('--check', action='store_true', help='Check configuration only')
    parser.add_argument('--no-browser', action='store_true', help='Do not open browser')

    args = parser.parse_args()

    # Change to script directory
    script_dir = Path(__file__).parent.absolute()
    os.chdir(script_dir)

    print_banner()

    # Run checks
    if not check_python():
        sys.exit(1)

    check_venv()

    if not check_env():
        sys.exit(1)

    if not check_database():
        sys.exit(1)

    if args.check:
        print(f"\n{Colors.GREEN}All checks passed!{Colors.END}")
        sys.exit(0)

    # Determine what to start
    start_all = not (args.ui or args.api or args.crawler)
    start_ui = args.ui or start_all
    start_api = args.api or start_all
    start_crawler = args.crawler or start_all

    print(f"{Colors.CYAN}[5/5] Starting services...{Colors.END}")
    print("")

    # Service manager for cleanup
    manager = ServiceManager()
    signal.signal(signal.SIGINT, manager.cleanup)
    signal.signal(signal.SIGTERM, manager.cleanup)

    # Start Crawler Service
    if start_crawler:
        proc = start_service(
            "Crawler Service",
            "python -m services.crawler.run_service --port 8065",
            8065
        )
        manager.add(proc)

    # Start Data API
    if start_api:
        proc = start_service(
            "Data API",
            "python -m uvicorn services.data_api.main:app --host 0.0.0.0 --port 8001",
            8001
        )
        manager.add(proc)

    # Start Streamlit
    if start_ui:
        print_success()

        # Open browser
        if not args.no_browser:
            webbrowser.open('http://localhost:8501')

        # Run Streamlit in foreground (blocks)
        run_streamlit()

        # Cleanup when Streamlit exits
        manager.cleanup()


if __name__ == "__main__":
    main()
