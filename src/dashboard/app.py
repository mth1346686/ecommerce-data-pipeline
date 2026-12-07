import sys
from pathlib import Path
import streamlit as st

# Ensure local dashboard directory is in sys.path for robust imports across all runners
DASHBOARD_DIR = Path(__file__).resolve().parent
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

# --- Page Configuration ---
st.set_page_config(
    page_title="E-commerce Analytics Portal | Enterprise Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Modular Architecture Component Imports ---
from config import init_session_state, AUTH_TOKEN
from auth import render_login_screen, render_warp_transition_screen, render_documentation_portal, render_doc_loading_screen
from views import render_main_dashboard

# --- Initialize Global Session State ---
init_session_state()


# --- Application Controller Entry Point ---
def main():
    if st.session_state.get("doc_loading") in ("roadmap", "star_schema", "presentation"):
        render_doc_loading_screen()
    elif st.session_state.get("doc_view") in ("roadmap", "star_schema", "presentation"):
        render_documentation_portal()
    elif st.session_state.get("logging_in", False):
        render_warp_transition_screen()
    elif not st.session_state.authenticated:
        render_login_screen()
    else:
        render_main_dashboard()


if __name__ == "__main__":
    main()
