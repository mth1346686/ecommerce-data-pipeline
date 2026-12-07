import base64
from pathlib import Path
import streamlit as st

# --- Path & Asset Constants ---
BASE_DIR = Path(__file__).resolve().parent
SIGNAL_FILE_PATH = BASE_DIR.parents[1] / "data" / ".pipeline_signal.json"
ASSETS_DIR = BASE_DIR / "assets"
LOGIN_BG_PATH = ASSETS_DIR / "login_bg.jpg"
LOADING_BG_PATH = ASSETS_DIR / "loading_bg.jpg"

# --- Authentication Token & Session Persistence ---
AUTH_TOKEN = "ecom_auth_session_8f93a1c"


# --- Helper: Base64 Asset Loader ---
@st.cache_data
def get_asset_base64(path: Path) -> str:
    if path.exists():
        return base64.b64encode(path.read_bytes()).decode("utf-8")
    return ""


# --- Session State Initialization ---
def init_session_state():
    # Ensure explicit logout always takes precedence over query-param session restore
    if st.session_state.get("just_logged_out", False):
        st.session_state.authenticated = False
        st.session_state.logging_in = False
        if "session" in st.query_params:
            del st.query_params["session"]
    elif st.query_params.get("session") == AUTH_TOKEN and not st.session_state.get("logging_in", False):
        st.session_state.authenticated = True

    doc_param = st.query_params.get("doc")
    if doc_param in ("roadmap", "star_schema", "presentation"):
        st.session_state.doc_view = doc_param
    elif doc_param == "close":
        st.session_state.doc_view = None
        del st.query_params["doc"]

    defaults = {
        "authenticated": False,
        "logging_in": False,
        "just_logged_out": False,
        "doc_view": None,
        "selected_run_id": "store_v1",
        "theme": "dark",
        "last_signal_mtime": None,
        "date_preset": "All Time",
        "selected_dates": None,
        "selected_categories": None,
        "selected_statuses": None,
        "selected_payments": None,
        "filter_version": 0,
        "confirm_logout": False,
        "pending_auto_download": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val
