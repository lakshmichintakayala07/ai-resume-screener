"""
One-Command Local Runner for AI Resume Screening & Job Recommendation System.
Seeds CSV datasets into SQLite, starts FastAPI via Uvicorn, and opens the browser
(set NO_BROWSER=1 to skip auto-opening the browser during automated tests).
"""

import os
import sys
import threading
import time
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import uvicorn
from backend.app.config import HOST, PORT
from data.generate_sample_data import seed_database_and_resumes


def _open_browser_later(url: str) -> None:
    time.sleep(1.5)
    webbrowser.open(url)


def main() -> None:
    url = f"http://{HOST}:{PORT}"
    print("=" * 72)
    print("  AI RESUME SCREENING & JOB RECOMMENDATION SYSTEM")
    print("  B.Tech Final-Year Artificial Intelligence Project")
    print("=" * 72)
    print("\n[1/2] Initializing database from data/jobs.csv & data/skills.csv...")
    seed_database_and_resumes()

    print(f"[2/2] Starting FastAPI server at {url} (Press CTRL+C to stop)\n")
    if os.getenv("NO_BROWSER", "0") != "1" and HOST in ("127.0.0.1", "localhost"):
        threading.Thread(target=_open_browser_later, args=(url,), daemon=True).start()

    uvicorn.run("backend.app.main:app", host=HOST, port=PORT, reload=False)


if __name__ == "__main__":
    main()
