import base64
import json
import time
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

from config import AUTH_TOKEN
from styles import apply_custom_styles
from data import get_pipeline_signal_mtime, load_aggregated_data, get_pipeline_metadata, PROJECT_ROOT


def _load_airflow_credentials() -> dict[str, str]:
    """Read Airflow SimpleAuthManager credentials so dashboard login matches Airflow UI."""
    creds_path = PROJECT_ROOT / "airflow" / "config" / "simple_auth_passwords.json"
    try:
        if creds_path.exists():
            data = json.loads(creds_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data:
                return {str(k): str(v) for k, v in data.items()}
    except Exception:
        pass
    return {"admin": "admin123"}

def _start_doc_transition(mode: str):
    st.session_state.doc_view = mode
    st.session_state.doc_loading = None


def render_doc_loading_screen():
    """Dedicated full-viewport loading screen while preparing Presentation Course / Docs (zero Sign-In flash)."""
    mode = st.session_state.get("doc_loading", "presentation")
    label = "Loading Presentation Course..." if mode == "presentation" else "Loading Project Documentation..."
    st.markdown(f"""
    <style>
      header, [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer {{ display: none !important; }}
      .block-container {{ padding: 0 !important; margin: 0 !important; max-width: 100% !important; }}
    </style>
    <div style="position:fixed;inset:0;z-index:999999;background:radial-gradient(circle at 50% 45%,rgba(0,168,232,0.18),#020817 72%);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;">
      <div style="width:56px;height:56px;border-radius:50%;border:3.5px solid rgba(56,189,248,0.20);border-top-color:#00E5FF;border-right-color:#A855F7;animation:spinDoc 0.8s linear infinite;box-shadow:0 0 28px rgba(0,229,255,0.35);"></div>
      <div style="color:#38BDF8;font-family:Inter,sans-serif;font-size:16px;font-weight:800;letter-spacing:0.1em;text-transform:uppercase;">{label}</div>
      <div style="color:#94A3B8;font-family:Inter,sans-serif;font-size:13px;">Preparing interactive slides &amp; visuals...</div>
      <style>@keyframes spinDoc{{to{{transform:rotate(360deg);}}}}</style>
    </div>
    """, unsafe_allow_html=True)
    if mode == "presentation":
        _load_presentation_slide_uris()
    st.session_state.doc_view = mode
    st.session_state.doc_loading = None
    st.rerun()


# --- FULL-VIEWPORT ULTRA-FAST LOGIN SCREEN ---
def render_login_screen():
    apply_custom_styles(view_mode="login")

    # Native Streamlit buttons styled as floating top-left (Presentation Course) & top-right (Project Roadmap) pills
    # (Works 100% reliably on Streamlit Community Cloud without target="_top" iframe navigation blocks)
    st.markdown("""
    <style>
      .st-key-login_pres_btn, .st-key-login_road_btn {
        position: fixed !important;
        top: 22px !important;
        z-index: 9999 !important;
        width: auto !important;
      }
      .st-key-login_pres_btn { left: 26px !important; }
      .st-key-login_road_btn { right: 26px !important; }

      .st-key-login_pres_btn button, .st-key-login_road_btn button {
        border-radius: 999px !important;
        padding: 9px 18px !important;
        background: rgba(15, 23, 42, 0.78) !important;
        backdrop-filter: blur(14px) !important;
        color: #E2E8F0 !important;
        font-family: 'Inter', sans-serif !important;
        font-size: 13.5px !important;
        font-weight: 700 !important;
        transition: all 0.25s ease !important;
        width: auto !important;
        min-height: 0 !important;
      }
      .st-key-login_pres_btn button {
        border: 1.5px solid rgba(168, 85, 247, 0.58) !important;
        box-shadow: 0 0 22px rgba(168, 85, 247, 0.26) !important;
      }
      .st-key-login_pres_btn button:hover {
        transform: translateY(-2px) !important;
        border-color: #A855F7 !important;
        color: #FFFFFF !important;
        box-shadow: 0 0 30px rgba(168, 85, 247, 0.52) !important;
      }
      .st-key-login_road_btn button {
        border: 1.5px solid rgba(0, 240, 255, 0.50) !important;
        box-shadow: 0 0 22px rgba(0, 240, 255, 0.24) !important;
      }
      .st-key-login_road_btn button:hover {
        transform: translateY(-2px) !important;
        border-color: #00F0FF !important;
        color: #FFFFFF !important;
        box-shadow: 0 0 30px rgba(0, 240, 255, 0.50) !important;
      }
      @media (max-width: 768px) {
        html, body, [data-testid="stAppViewContainer"], [data-testid="stMainBlockContainer"] {
          overflow-y: auto !important;
          overflow-x: hidden !important;
          height: auto !important;
          min-height: 100dvh !important;
          justify-content: flex-start !important;
          padding: 1rem 0.75rem 1.5rem 0.75rem !important;
        }
        [data-testid="stForm"] {
          padding: 1.35rem 1.15rem 1.15rem 1.15rem !important;
          max-width: 440px !important;
          margin: 0 auto !important;
        }
        .login-cyber-shield {
          width: 54px !important;
          height: 54px !important;
          margin: 6px auto 10px auto !important;
        }
        .login-title-text {
          font-size: 1.3rem !important;
        }
        .st-key-login_pres_btn, .st-key-login_road_btn {
          position: static !important;
          top: auto !important;
          left: auto !important;
          right: auto !important;
          width: 100% !important;
          max-width: 440px !important;
          margin: 10px auto 0 auto !important;
          display: block !important;
        }
        .st-key-login_pres_btn button, .st-key-login_road_btn button {
          width: 100% !important;
          padding: 11px 16px !important;
          font-size: 13.5px !important;
          justify-content: center !important;
        }
      }
    </style>
    """, unsafe_allow_html=True)

    # Centered Form Container
    with st.form("login_form", clear_on_submit=False):
        st.markdown("""
        <div style="text-align: center;">
            <div class="login-status-pill">
                <span class="login-status-dot"></span>
                <span>SECURE GATEWAY</span>
            </div>
            <div class="login-cyber-shield">
                <div class="login-cyber-ring"></div>
                <div class="login-cyber-inner">
                    <svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#00F0FF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <circle cx="9" cy="21" r="1.5"></circle>
                        <circle cx="20" cy="21" r="1.5"></circle>
                        <path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"></path>
                        <path d="M12 9l2 2 4-4" stroke="#A855F7" stroke-width="2.2"></path>
                    </svg>
                </div>
            </div>
            <h1 class="login-title-text">E-COMMERCE ANALYSIS</h1>
            <p class="login-subtitle-text">ENTERPRISE ANALYTICS PORTAL</p>
        </div>
        """, unsafe_allow_html=True)

        username = st.text_input("Username", placeholder="Username", label_visibility="collapsed")
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        password = st.text_input("Password", type="password", placeholder="Password", label_visibility="collapsed")
        st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
        st.markdown("<div class='login-btn-container'>", unsafe_allow_html=True)
        submitted = st.form_submit_button("SIGN IN", width="stretch")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("""
        <div class="login-footer-security">
            <span class="sec-lock">🔒</span>
            <span>256-BIT ENCRYPTION</span>
        </div>
        """, unsafe_allow_html=True)

        if submitted:
            creds = _load_airflow_credentials()
            if username in creds and creds[username] == password:
                st.session_state.just_logged_out = False
                st.session_state.logging_in = True
                st.session_state.authenticated = False
                if "session" in st.query_params:
                    del st.query_params["session"]
                st.rerun()
            else:
                st.toast("⚠️ Invalid credentials. Use your Airflow UI username & password.", icon="🔒")

    st.button("🎓 Presentation Course", key="login_pres_btn", on_click=_start_doc_transition, args=("presentation",))
    st.button("📖 Project Roadmap & Docs", key="login_road_btn", on_click=_start_doc_transition, args=("roadmap",))

    if st.session_state.get("just_logged_out", False):
        st.session_state.just_logged_out = False

    # Client-side 0ms instant hide of Sign-In elements + loading overlay (re-bound cleanly on every render)
    components.html("""
    <script>
      (function() {
        try {
          const pDoc = window.parent.document;
          const oldOverlay = pDoc.getElementById('instantDocLoader');
          if (oldOverlay) oldOverlay.remove();

          if (pDoc.__docLoaderHandler) {
            pDoc.removeEventListener('pointerdown', pDoc.__docLoaderHandler, true);
            pDoc.removeEventListener('click', pDoc.__docLoaderHandler, true);
          }

          pDoc.__docLoaderHandler = function(e) {
            const t = e.target;
            if (!t || !t.closest) return;
            let label = null;
            if (t.closest('.st-key-login_pres_btn')) label = 'Loading Presentation Course...';
            else if (t.closest('.st-key-login_road_btn')) label = 'Loading Project Documentation...';
            if (!label) return;

            if (!pDoc.getElementById('instantDocLoader')) {
              const div = pDoc.createElement('div');
              div.id = 'instantDocLoader';
              div.style.cssText = 'position:fixed;inset:0;z-index:2147483647;background:radial-gradient(circle at 50% 45%,rgba(0,168,232,0.18),#020817 72%);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;font-family:Inter,sans-serif;';
              div.innerHTML = '<div style="width:56px;height:56px;border-radius:50%;border:3.5px solid rgba(56,189,248,0.22);border-top-color:#00E5FF;border-right-color:#A855F7;animation:spinDocFast 0.8s linear infinite;box-shadow:0 0 28px rgba(0,229,255,0.35);"></div>' +
                '<div style="color:#38BDF8;font-size:16px;font-weight:800;letter-spacing:0.1em;text-transform:uppercase;">' + label + '</div>' +
                '<div style="color:#94A3B8;font-size:13px;">Preparing interactive slides &amp; visuals...</div>' +
                '<style>@keyframes spinDocFast{to{transform:rotate(360deg);}}</style>';
              pDoc.body.appendChild(div);
            }

            // Defer hiding the clicked button until after React processes the click event
            setTimeout(() => {
              const form = pDoc.querySelector('[data-testid="stForm"]');
              if (form) form.style.setProperty('display', 'none', 'important');
              const pBtn = pDoc.querySelector('.st-key-login_pres_btn');
              const rBtn = pDoc.querySelector('.st-key-login_road_btn');
              if (pBtn) pBtn.style.setProperty('display', 'none', 'important');
              if (rBtn) rBtn.style.setProperty('display', 'none', 'important');
            }, 60);
          };

          pDoc.addEventListener('click', pDoc.__docLoaderHandler, true);
        } catch (e) {}
      })();
    </script>
    """, height=1)


# --- HOLOGRAPHIC SEGMENTED LOADING SCREEN ---
def generate_warp_transition_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Enterprise Logistics Loading Screen</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;700;800;900&family=Rajdhani:wght@600;700&display=swap');
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    background: radial-gradient(circle at 50% 40%, rgba(0, 240, 255, 0.08) 0%, transparent 70%), #02040A;
    font-family: 'Rajdhani', sans-serif;
    position: relative;
  }}

  /* --- 4 CORNER HUD BRACKETS --- */
  .hud-bracket {{
    position: absolute;
    width: 32px;
    height: 32px;
    z-index: 10;
    pointer-events: none;
    box-shadow: 0 0 10px rgba(0, 240, 255, 0.4);
  }}
  .bracket-tl {{ top: 22px; left: 22px; border-top: 3.5px solid #00F0FF; border-left: 3.5px solid #00F0FF; }}
  .bracket-tr {{ top: 22px; right: 22px; border-top: 3.5px solid #00F0FF; border-right: 3.5px solid #00F0FF; }}
  .bracket-bl {{ bottom: 22px; left: 22px; border-bottom: 3.5px solid #00F0FF; border-left: 3.5px solid #00F0FF; }}
  .bracket-br {{ bottom: 22px; right: 22px; border-bottom: 3.5px solid #00F0FF; border-right: 3.5px solid #00F0FF; }}

  /* --- LEFT SCALE MARKINGS --- */
  .hud-left-scale {{
    position: absolute;
    left: 24px;
    top: 48%;
    transform: translateY(-50%);
    display: flex;
    flex-direction: column;
    gap: 24px;
    font-family: 'Rajdhani', monospace;
    font-size: 0.72rem;
    font-weight: 700;
    color: #475569;
    letter-spacing: 1px;
    border-left: 1px dashed rgba(0, 240, 255, 0.35);
    padding-left: 8px;
    pointer-events: none;
    z-index: 8;
  }}
  .hud-left-scale div span {{
    color: #00F0FF;
    margin-right: 4px;
  }}

  /* --- BOTTOM-LEFT TELEMETRY BOX --- */
  .hud-bl-box {{
    position: absolute;
    bottom: 38px;
    left: 36px;
    font-family: 'Rajdhani', monospace;
    font-size: 0.65rem;
    color: #475569;
    line-height: 1.4;
    border-left: 2px solid rgba(0, 240, 255, 0.5);
    padding-left: 8px;
    pointer-events: none;
    z-index: 8;
    letter-spacing: 1px;
  }}
  .hud-bl-box span {{
    color: #00F0FF;
    font-weight: 700;
  }}

  /* --- BOTTOM-RIGHT MINI SPARKLINE --- */
  .hud-br-chart {{
    position: absolute;
    bottom: 38px;
    right: 36px;
    pointer-events: none;
    z-index: 8;
    opacity: 0.85;
  }}

  /* --- CENTER-BOTTOM LOADING HUD --- */
  .hud-center-container {{
    position: absolute;
    bottom: 2.8rem;
    left: 50%;
    transform: translateX(-50%);
    width: 92%;
    max-width: 580px;
    z-index: 15;
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    pointer-events: none;
  }}

  .loading-title {{
    font-family: 'Orbitron', sans-serif;
    font-size: 1.15rem;
    font-weight: 800;
    letter-spacing: 3.5px;
    color: #FFFFFF;
    text-shadow: 0 0 16px rgba(0, 240, 255, 0.85);
    margin-bottom: 0.75rem;
  }}

  /* Segmented Capsule Progress Bar Frame */
  .segmented-bar-frame {{
    width: 100%;
    height: 42px;
    background: rgba(8, 14, 28, 0.88);
    border: 2px solid rgba(0, 240, 255, 0.65);
    border-radius: 12px;
    box-shadow: 0 0 28px rgba(0, 240, 255, 0.4), inset 0 0 16px rgba(0, 240, 255, 0.18);
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 5px 7px;
    margin-bottom: 0.55rem;
    box-sizing: border-box;
  }}

  .segment-pill {{
    flex: 1;
    height: 26px;
    margin: 0 2px;
    border-radius: 4px;
    background: rgba(0, 240, 255, 0.08);
    border: 1px solid rgba(0, 240, 255, 0.18);
    transition: background 0.05s ease, box-shadow 0.05s ease, border-color 0.05s ease;
  }}

  .segment-pill.active {{
    background: linear-gradient(180deg, #00F0FF 0%, #0284C7 50%, #0066FF 100%);
    border-color: #00F0FF;
    box-shadow: 0 0 12px rgba(0, 240, 255, 0.9), 0 0 4px #FFFFFF;
  }}

  /* Telemetry Info Row */
  .telemetry-row {{
    width: 100%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 1.2px;
    color: #64748B;
    margin-bottom: 0.45rem;
    padding: 0 4px;
  }}
  .telemetry-row .tel-item span {{
    color: #00F0FF;
  }}
  .telemetry-counter {{
    font-family: 'Orbitron', sans-serif;
    font-size: 1.45rem;
    font-weight: 900;
    color: #00F0FF;
    text-shadow: 0 0 16px rgba(0, 240, 255, 0.95);
    letter-spacing: 1px;
  }}

  /* Status Caption */
  .status-caption {{
    font-family: 'Rajdhani', sans-serif;
    font-size: 0.92rem;
    font-weight: 700;
    letter-spacing: 2.2px;
    text-transform: uppercase;
    color: #38BDF8;
    text-shadow: 0 0 10px rgba(56, 189, 248, 0.7);
  }}

  /* Smooth Radial Transition Flash */
  .radial-flash {{
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: radial-gradient(circle at center, rgba(255,255,255,1) 0%, rgba(0,240,255,0.85) 40%, rgba(6,11,25,0.98) 85%);
    opacity: 0;
    z-index: 30;
    pointer-events: none;
    transition: opacity 0.35s ease-out;
  }}

  /* Center Holographic Stage with Smart Bouncing Shopping Cart */
  .center-stage-container {{
    position: absolute;
    top: 45%;
    left: 50%;
    transform: translate(-50%, -50%);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    pointer-events: none;
    z-index: 12;
  }}
  .bouncing-cart-wrapper {{
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    animation: smartCartBounce 2.2s cubic-bezier(0.28, 0.84, 0.42, 1) infinite;
  }}
  .hologram-cart-icon {{
    font-size: 4.2rem;
    line-height: 1;
    filter: drop-shadow(0 0 16px #00F0FF) drop-shadow(0 0 36px rgba(0, 240, 255, 0.85)) drop-shadow(0 0 60px rgba(121, 40, 202, 0.6));
    animation: hologramCartPulse 2.2s ease-in-out infinite alternate;
  }}
  .cart-ground-glow {{
    position: absolute;
    bottom: -16px;
    width: 80px;
    height: 16px;
    background: radial-gradient(ellipse at center, rgba(0, 240, 255, 0.85) 0%, rgba(0, 240, 255, 0.25) 50%, transparent 80%);
    border-radius: 50%;
    animation: groundGlowScale 2.2s cubic-bezier(0.28, 0.84, 0.42, 1) infinite;
  }}

  @keyframes smartCartBounce {{
    0%, 100% {{
      transform: translateY(0) scale(1, 1);
    }}
    30% {{
      transform: translateY(-24px) scale(0.96, 1.06);
    }}
    50% {{
      transform: translateY(-28px) scale(0.98, 1.04);
    }}
    75% {{
      transform: translateY(0) scale(1.08, 0.92);
    }}
    85% {{
      transform: translateY(-6px) scale(0.99, 1.01);
    }}
    92% {{
      transform: translateY(0) scale(1.02, 0.98);
    }}
  }}

  @keyframes hologramCartPulse {{
    0% {{
      filter: drop-shadow(0 0 14px rgba(0, 240, 255, 0.6)) drop-shadow(0 0 28px rgba(0, 240, 255, 0.4));
      transform: rotate(0deg);
    }}
    50% {{
      filter: drop-shadow(0 0 24px #00F0FF) drop-shadow(0 0 48px rgba(0, 240, 255, 0.9)) drop-shadow(0 0 70px rgba(121, 40, 202, 0.7));
      transform: rotate(-3deg);
    }}
    100% {{
      filter: drop-shadow(0 0 32px #00F0FF) drop-shadow(0 0 56px rgba(0, 240, 255, 1)) drop-shadow(0 0 80px rgba(121, 40, 202, 0.85));
      transform: rotate(3deg);
    }}
  }}

  @keyframes groundGlowScale {{
    0%, 100% {{
      transform: scale(1);
      opacity: 0.85;
    }}
    30%, 50% {{
      transform: scale(0.45);
      opacity: 0.25;
    }}
    75% {{
      transform: scale(1.3);
      opacity: 0.95;
    }}
    85% {{
      transform: scale(0.85);
      opacity: 0.65;
    }}
  }}
</style>
</head>
<body>
  <!-- Corner Brackets -->
  <div class="hud-bracket bracket-tl"></div>
  <div class="hud-bracket bracket-tr"></div>
  <div class="hud-bracket bracket-bl"></div>
  <div class="hud-bracket bracket-br"></div>

  <!-- Center Holographic Stage with Smart Bouncing Shopping Cart -->
  <div class="center-stage-container">
    <div class="bouncing-cart-wrapper">
      <div class="hologram-cart-icon">🛒</div>
      <div class="cart-ground-glow"></div>
    </div>
  </div>

  <!-- Radial Flash for Seamless Hand-off -->
  <div class="radial-flash" id="flashOverlay"></div>

  <!-- Center HUD Loading Elements -->
  <div class="hud-center-container" id="hudOverlay">
    <div class="loading-title">AUTHENTICATING & ENTERING...</div>
    <div class="segmented-bar-frame" id="segmentedBar">
      <!-- 24 Segment Capsules rendered dynamically -->
    </div>
    <div class="telemetry-counter" id="pctCounter" style="margin: 0.35rem 0 0.45rem;">0%</div>
    <div class="status-caption" id="statusCaption">INITIALIZING SECURE SESSION...</div>
  </div>

  <script>
    const totalSegments = 24;
    const barFrame = document.getElementById('segmentedBar');
    const pills = [];

    // Create 24 Capsule Segments
    for (let i = 0; i < totalSegments; i++) {{
      const pill = document.createElement('div');
      pill.className = 'segment-pill';
      barFrame.appendChild(pill);
      pills.push(pill);
    }}

    const pctCounter = document.getElementById('pctCounter');
    const statusCaption = document.getElementById('statusCaption');
    const flashOverlay = document.getElementById('flashOverlay');
    const hudOverlay = document.getElementById('hudOverlay');

    const phases = [
      {{ threshold: 0.25, text: "AUTHENTICATING CREDENTIALS..." }},
      {{ threshold: 0.50, text: "CONNECTING TO DATA WAREHOUSE..." }},
      {{ threshold: 0.75, text: "LOADING ANALYTICS ENGINE..." }},
      {{ threshold: 0.90, text: "PREPARING EXECUTIVE DASHBOARD..." }},
      {{ threshold: 1.00, text: "AUTHENTICATION COMPLETE. ENTERING..." }}
    ];

    const START_TIME = performance.now();
    const TOTAL_DURATION = 4200; // 4.2 seconds smooth load

    function animate(now) {{
      const elapsed = now - START_TIME;
      let progress = Math.min(elapsed / TOTAL_DURATION, 1.0);

      // Smooth Cubic Progress Easing
      const easedProgress = Math.min(1.0, progress * (1.1 - 0.1 * progress));

      // Light up segmented capsules
      const activePills = Math.floor(easedProgress * totalSegments);
      for (let i = 0; i < totalSegments; i++) {{
        if (i < activePills) {{
          pills[i].classList.add('active');
        }} else {{
          pills[i].classList.remove('active');
        }}
      }}

      // Update Percentage Display
      const currentPct = Math.min(100, Math.floor(easedProgress * 100));
      pctCounter.textContent = `${{currentPct}}%`;



      // Update Captions
      for (let ph of phases) {{
        if (easedProgress <= ph.threshold) {{
          statusCaption.textContent = ph.text;
          break;
        }}
      }}

      // Smooth Flash at Hand-off
      if (progress > 0.88) {{
        const flashProgress = (progress - 0.88) / 0.12;
        flashOverlay.style.opacity = Math.pow(flashProgress, 1.8);
      }}

      if (progress > 0.94) {{
        hudOverlay.style.opacity = 1 - ((progress - 0.94) / 0.06);
      }}

      if (progress < 1.0) {{
        requestAnimationFrame(animate);
      }}
    }}
    requestAnimationFrame(animate);
  </script>
</body>
</html>
"""


def render_warp_transition_screen():
    apply_custom_styles(view_mode="loading")
    # 1. Embed the Holographic Segmented Loading Screen (Animated Cart & Segmented Bar)
    warp_html = generate_warp_transition_html()
    st.iframe(warp_html, height=1000)

    # 2. Ensure warehouse is populated & pre-fetch cached datasets for instant dashboard transition
    t_start = time.time()
    run_id = st.session_state.get("selected_run_id", "store_v1")
    from data import ensure_warehouse_populated, load_order_shipping_summary, load_location_summary
    ensure_warehouse_populated(run_id=run_id)
    signal_mtime = get_pipeline_signal_mtime()
    st.session_state.raw_df = load_aggregated_data(signal_mtime, run_id=run_id)
    st.session_state.order_df = load_order_shipping_summary(signal_mtime, run_id=run_id)
    st.session_state.last_signal_mtime = signal_mtime
    _ = load_location_summary(signal_mtime, run_id=run_id)
    _ = get_pipeline_metadata(signal_mtime, run_id=run_id)

    # 3. Immediate hand-off once glow animation & data warm-up finish
    target_duration = 0.8
    elapsed = time.time() - t_start
    if elapsed < target_duration:
        time.sleep(target_duration - elapsed)

    st.session_state.authenticated = True
    st.session_state.logging_in = False
    st.query_params["session"] = AUTH_TOKEN
    st.rerun()


@st.cache_data(show_spinner=False)
def _load_presentation_slide_uris() -> list[str]:
    """Load all slide images from assets/Project_Presentation (using pre-built .webp_cache for 6x faster Cloud loads)."""
    import re
    pres_dir = Path(__file__).resolve().parent / "assets" / "Project_Presentation"
    if not pres_dir.exists():
        return []
    cache_dir = pres_dir / ".webp_cache"
    mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
    files = [f for f in pres_dir.iterdir() if f.is_file() and f.suffix.lower() in mime_map]

    def _nat_key(p: Path):
        m = re.match(r"^(\d+)", p.stem)
        return (0, int(m.group(1)), p.name) if m else (1, 0, p.name)

    files.sort(key=_nat_key)
    uris = []
    for img_path in files:
        webp_path = cache_dir / f"{img_path.stem}_slide.webp"
        if webp_path.exists():
            b64 = base64.b64encode(webp_path.read_bytes()).decode("ascii")
            uris.append(f"data:image/webp;base64,{b64}")
        else:
            b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
            uris.append(f"data:{mime_map[img_path.suffix.lower()]};base64,{b64}")
    return uris


def render_documentation_portal():
    """Render the interactive DEPI Project Roadmap and Animated Snowflake Schema as one continuous scrollable page."""
    doc_mode = st.session_state.get("doc_view", "roadmap")
    is_auth = st.session_state.get("authenticated", False)
    back_label = "← Back to Dashboard" if is_auth else "← Back to Sign In"

    # Full-width continuous scrollable layout (no clipped 100vh lock, no bottom footer)
    st.markdown("""
    <style>
      header, [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer {
        display: none !important;
      }
      .block-container {
        padding: 12px 24px 24px 24px !important;
        margin: 0 auto !important;
        max-width: 100% !important;
      }
      iframe {
        display: block !important;
        width: 100% !important;
        border: none !important;
      }
      @media (max-width: 768px) {
        .block-container {
          padding: 8px 8px 18px 8px !important;
        }
        [data-testid="stHorizontalBlock"] {
          flex-wrap: wrap !important;
          gap: 6px !important;
        }
        [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
          min-width: 47% !important;
          flex: 1 1 47% !important;
        }
        [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {
          display: none !important;
        }
        [data-testid="stHorizontalBlock"] button {
          padding: 6px 8px !important;
          font-size: 12px !important;
        }
        iframe[height="840"] {
          height: 76dvh !important;
          min-height: 460px !important;
          max-height: 76dvh !important;
        }
      }
    </style>
    """, unsafe_allow_html=True)

    # 100% reliable native Streamlit navigation bar (Presentation Course on left, Roadmap on right)
    nav_left, nav_mid1, nav_mid2, nav_mid3, nav_spacer = st.columns([1.6, 1.9, 1.7, 2.0, 2.8])
    with nav_left:
        if st.button(back_label, key="doc_nav_back", use_container_width=True):
            st.session_state.doc_view = None
            if "doc" in st.query_params:
                del st.query_params["doc"]
            st.rerun()
    with nav_mid1:
        if st.button("🎓 Presentation Course", key="doc_nav_pres", type="primary" if doc_mode == "presentation" else "secondary", use_container_width=True):
            st.session_state.doc_view = "presentation"
            st.query_params["doc"] = "presentation"
            st.rerun()
    with nav_mid2:
        if st.button("🗺️ Project Roadmap", key="doc_nav_roadmap", type="primary" if doc_mode == "roadmap" else "secondary", use_container_width=True):
            st.session_state.doc_view = "roadmap"
            st.query_params["doc"] = "roadmap"
            st.rerun()
    with nav_mid3:
        if st.button("⭐ Explore Snowflake Schema", key="doc_nav_star", type="primary" if doc_mode == "star_schema" else "secondary", use_container_width=True):
            st.session_state.doc_view = "star_schema"
            st.query_params["doc"] = "star_schema"
            st.rerun()

    file_map = {
        "star_schema": PROJECT_ROOT / "docs" / "depi_star_schema.html",
        "presentation": PROJECT_ROOT / "docs" / "depi_presentation_deck.html",
        "roadmap": PROJECT_ROOT / "docs" / "depi_project_roadmap_slide.html",
    }
    target_file = file_map.get(doc_mode, file_map["roadmap"])
    if target_file.exists():
        html_src = target_file.read_text(encoding="utf-8")
        if doc_mode == "presentation":
            slide_uris = _load_presentation_slide_uris()
            if slide_uris:
                html_src = html_src.replace(
                    "/* __SLIDES_DATA__ */",
                    f"window.__INJECTED_SLIDES__ = {json.dumps(slide_uris)};",
                    1,
                )
        if doc_mode != "presentation":
            html_src = html_src.replace(
                "</body>",
                "<script>try{const p=window.parent.document;const e=p.getElementById('instantDocLoader');if(e)e.remove();}catch(err){}</script></body>",
                1,
            )
        # Hide duplicate standalone header links when embedded under native Streamlit nav bar
        embed_css = "<style>.star-cta, .nav-btn { display: none !important; }</style></head>"
        html_src = html_src.replace("</head>", embed_css, 1)
        frame_height = 840 if doc_mode in ("star_schema", "presentation") else 1320
        components.html(html_src, height=frame_height, scrolling=(doc_mode == "roadmap"))
    else:
        st.error(f"Documentation file not found: {target_file}")


