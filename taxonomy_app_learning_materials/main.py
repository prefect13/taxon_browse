"""
Entrypoint Application Runner

Citation:
Google DeepMind. (2026). Antigravity [Large language model]. Google.

Note: Code generation and refactoring (including edge-case handling, parameter
validation, and robust exception management) was performed with assistance
from Antigravity (Google DeepMind, 2026) in adherence to Northeastern University
standards for AI usage and APA 7th edition formatting.
"""

import logging
import socket
import threading
import time
import webbrowser

import uvicorn

from api import app as fastapi_app
from layout import app as dash_app
import callbacks  # to ensure callbacks are registered
from photo_crawler import crawl_missing_photos

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global flag to signal background threads to wrap up
shutdown_event = threading.Event()


def free_port(port: int) -> bool:
    """Checks if a port is in use and attempts to kill any process holding it."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        in_use = s.connect_ex(("127.0.0.1", port)) == 0

    if in_use:
        import subprocess

        logger.warning(
            f"Port {port} sits occupied. Attempting to kill orphaned process..."
        )
        subprocess.run(
            ["fuser", "-k", f"{port}/tcp"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        time.sleep(1.0)

        # Verify if it was freed
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return False
    return True


def run_api():
    """Runs the FastAPI server locally."""
    try:
        if not free_port(8000):
            logger.critical(
                "Failed to free port 8000. Clean up orphaned processes before starting."
            )
            return

        logger.info("Starting up backend API server on port 8000...")
        uvicorn.run(fastapi_app, host="127.0.0.1", port=8000, log_level="error")
    except Exception as e:
        logger.critical(f"FastAPI Server crashed safely: {e}")


def run_dash():
    """Runs the Dash frontend globally."""
    try:
        # Delaying dash slightly allows API to start up cleanly
        time.sleep(1)
        if shutdown_event.is_set():
            return

        if not free_port(8050):
            logger.critical("Failed to free port 8050. Dash frontend cannot start.")
            return

        logger.info("Starting up frontend GUI on port 8050...")
        threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:8050")).start()
        dash_app.run(debug=False, host="127.0.0.1", port=8050)
    except Exception as e:
        logger.critical(f"Dash GUI crashed safely: {e}")


def run_crawler():
    """Runs the background photo procurement crawler discreetly."""
    try:
        time.sleep(2)
        if shutdown_event.is_set():
            return
        logger.info("Initializing background photo crawler...")
        crawl_missing_photos(shutdown_event)
    except Exception as e:
        logger.critical(f"Crawler crashed safely: {e}")


if __name__ == "__main__":
    api_thread = threading.Thread(target=run_api, daemon=True)
    dash_thread = threading.Thread(target=run_dash, daemon=True)
    crawler_thread = threading.Thread(target=run_crawler, daemon=True)

    api_thread.start()
    dash_thread.start()
    crawler_thread.start()

    try:
        # Keep the main thread alive robustly so keyboard interrupts cleanly kill daemons
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutdown signal received. Preparing graceful exit...")
        shutdown_event.set()
        logger.info("Application closed safely.")
