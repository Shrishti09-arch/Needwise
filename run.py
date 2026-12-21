"""
NeedWise - Enterprise Server Launcher
Runs the full-stack FastAPI + Modern Web App
"""

import sys
import uvicorn
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

def main():
    print("=" * 68)
    print("  💎 NEEDWISE — Purpose-Based Money Management System Enterprise")
    print("=" * 68)
    print("  🚀 Local Web App:     http://localhost:8000")
    print("  📖 Interactive Docs:  http://localhost:8000/docs")
    print("  📑 ReDoc API Specs:   http://localhost:8000/redoc")
    print("=" * 68)
    print("  Press Ctrl+C to terminate the server.\n")

    uvicorn.run(
        "backend.app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    main()
