"""
Crawler Service Entry Point

Standalone service entry point for running the crawler API with uvicorn.
This script initializes the FastAPI application, starts the background
job processor thread, and handles graceful shutdown.

Usage:
    python -m services.crawler.run_service
    
    Or with custom settings:
    python -m services.crawler.run_service --host 0.0.0.0 --port 8001

**Feature: crawler-service-separation**
**Requirements: 3.1, 3.4**
"""

import argparse
import signal
import sys
import os

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import uvicorn

from services.crawler.api import app, start_job_processor, stop_job_processor
from shared.logger import setup_logger


# Global logger
logger = setup_logger('crawler_service')

# Flag for graceful shutdown
_shutdown_requested = False


def signal_handler(signum, frame):
    """
    Handle shutdown signals (SIGINT, SIGTERM).
    
    Initiates graceful shutdown of the service.
    
    **Requirements: 3.4** - Gracefully shutdown browser resources
    """
    global _shutdown_requested
    
    signal_name = signal.Signals(signum).name
    logger.info(f"Received {signal_name} signal, initiating graceful shutdown...")
    
    _shutdown_requested = True
    
    # Stop the job processor
    try:
        stop_job_processor()
        logger.info("Job processor stopped successfully")
    except Exception as e:
        logger.error(f"Error stopping job processor: {e}")
    
    # Exit gracefully
    sys.exit(0)


def setup_signal_handlers():
    """
    Set up signal handlers for graceful shutdown.
    
    Handles SIGINT (Ctrl+C) and SIGTERM signals.
    """
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("Signal handlers configured for graceful shutdown")


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Run the Crawler Service API",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Host address to bind to"
    )
    
    parser.add_argument(
        "--port",
        type=int,
        default=8065,
        help="Port to listen on"
    )
    
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development"
    )
    
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of worker processes (use 1 for Playwright compatibility)"
    )
    
    parser.add_argument(
        "--log-level",
        type=str,
        default="info",
        choices=["debug", "info", "warning", "error", "critical"],
        help="Logging level"
    )
    
    return parser.parse_args()


def main():
    """
    Main entry point for the crawler service.
    
    Initializes the FastAPI app with uvicorn, starts the background
    job processor, and handles graceful shutdown.
    
    **Requirements: 3.1** - Initialize Playwright in its own process
    **Requirements: 3.4** - Gracefully shutdown browser resources
    """
    args = parse_args()
    
    # Print startup banner
    logger.info("=" * 60)
    logger.info("CRAWLER SERVICE STARTING")
    logger.info("=" * 60)
    logger.info(f"Host: {args.host}")
    logger.info(f"Port: {args.port}")
    logger.info(f"Workers: {args.workers}")
    logger.info(f"Log Level: {args.log_level}")
    logger.info(f"Auto-reload: {args.reload}")
    logger.info("=" * 60)
    
    # Set up signal handlers
    setup_signal_handlers()
    
    # Configure uvicorn
    config = uvicorn.Config(
        app="services.crawler.api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        workers=args.workers,
        log_level=args.log_level,
        access_log=True,
    )
    
    # Create and run server
    server = uvicorn.Server(config)
    
    logger.info(f"Starting uvicorn server on http://{args.host}:{args.port}")
    logger.info("Press Ctrl+C to stop the service")
    
    try:
        server.run()
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"Server error: {e}")
        raise
    finally:
        # Ensure cleanup happens
        if not _shutdown_requested:
            logger.info("Performing final cleanup...")
            try:
                stop_job_processor()
            except Exception as e:
                logger.error(f"Error during cleanup: {e}")
        
        logger.info("Crawler service stopped")


if __name__ == "__main__":
    main()
