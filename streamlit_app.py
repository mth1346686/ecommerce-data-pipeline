"""Root entry point for Streamlit Community Cloud auto-detection."""
import runpy
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
DASHBOARD_DIR = ROOT_DIR / "src" / "dashboard"

if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

runpy.run_path(str(DASHBOARD_DIR / "app.py"), run_name="__main__")
