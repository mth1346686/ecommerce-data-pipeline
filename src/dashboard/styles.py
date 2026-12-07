import streamlit as st
from config import LOGIN_BG_PATH, LOADING_BG_PATH, get_asset_base64

def apply_custom_styles(view_mode: str = "dashboard"):
    current_theme = st.session_state.get("theme", "dark")
    is_light = current_theme == "light"

    overflow_rule = "overflow: hidden !important;" if view_mode in ("login", "loading") else ""
    header_display = "display: none !important;" if view_mode in ("login", "loading") else "background: transparent !important;"
    sidebar_display = "display: none !important;" if view_mode in ("login", "loading") else ""

    app_view_bg = "#050811 !important;"
    if view_mode == "login":
        app_view_bg = (
            "radial-gradient(circle at 15% 15%, rgba(0, 240, 255, 0.12) 0%, transparent 40%), "
            "radial-gradient(circle at 85% 85%, rgba(168, 85, 247, 0.14) 0%, transparent 45%), "
            "radial-gradient(circle at 50% 20%, rgba(14, 165, 233, 0.08) 0%, transparent 50%), "
            "linear-gradient(rgba(0, 240, 255, 0.035) 1px, transparent 1px) 0 0 / 48px 48px, "
            "linear-gradient(90deg, rgba(0, 240, 255, 0.035) 1px, transparent 1px) 0 0 / 48px 48px, "
            "linear-gradient(180deg, #060B19 0%, #030611 100%) !important;"
        )
    elif view_mode == "loading":
        app_view_bg = "#02040A !important;"
    elif view_mode == "dashboard":
        app_view_bg = "#F1F5F9 !important;" if is_light else "#050811 !important;"

    # Theme Variables
    body_bg = "#F1F5F9" if is_light else "#050811"
    body_color = "#0F172A" if is_light else "#E2E8F0"
    sidebar_bg = "#FFFFFF" if is_light else "rgba(8, 12, 24, 0.95)"
    sidebar_border = "1px solid #CBD5E1" if is_light else "1px solid rgba(0, 240, 255, 0.15)"
    card_bg = "#FFFFFF" if is_light else "rgba(14, 21, 38, 0.72)"
    card_border = "1px solid #CBD5E1" if is_light else "1px solid rgba(0, 240, 255, 0.22)"
    card_shadow = "0 4px 16px rgba(15, 23, 42, 0.06), 0 1px 3px rgba(15, 23, 42, 0.04)" if is_light else "0 8px 32px 0 rgba(0, 240, 255, 0.06), inset 0 0 15px rgba(121, 40, 202, 0.05)"
    title_gradient = "linear-gradient(135deg, #0284C7 0%, #1D4ED8 100%)" if is_light else "linear-gradient(135deg, #00F0FF 0%, #38BDF8 50%, #A855F7 100%)"
    subtitle_color = "#475569" if is_light else "#94A3B8"
    metric_title_color = "#475569" if is_light else "#94A3B8"
    metric_val_gradient = "linear-gradient(135deg, #0F172A 0%, #1E293B 100%)" if is_light else "linear-gradient(135deg, #FFFFFF 30%, #38BDF8 100%)"
    chart_title_color = "#0369A1" if is_light else "#00F0FF"
    filter_chip_bg = "#E0F2FE" if is_light else "rgba(0, 240, 255, 0.1)"
    filter_chip_border = "1px solid #7DD3FC" if is_light else "1px solid rgba(0, 240, 255, 0.3)"
    filter_chip_color = "#0284C7" if is_light else "#00F0FF"

    main_container_css = ""
    if view_mode == "login":
        main_container_css = """
        [data-testid="stMainBlockContainer"] {
            min-height: 100vh !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            align-items: center !important;
            padding: 1rem !important;
            max-width: 100vw !important;
            overflow: hidden !important;
        }
        """
    elif view_mode == "loading":
        main_container_css = """
        [data-testid="stMainBlockContainer"] {
            padding: 0 !important;
            margin: 0 !important;
            max-width: 100vw !important;
            max-height: 100vh !important;
            overflow: hidden !important;
        }
        iframe {
            position: fixed !important;
            top: 0 !important;
            left: 0 !important;
            width: 100vw !important;
            height: 100vh !important;
            z-index: 999999 !important;
            border: none !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
        }
        """

    css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;800;900&family=Rajdhani:wght@500;600;700&family=Inter:wght@300;400;500;600;700&display=swap');

    html, body {{
        background: {body_bg} !important;
        color: {body_color} !important;
        font-family: 'Inter', sans-serif !important;
        {overflow_rule}
    }}

    [data-testid="stAppViewContainer"] {{
        background: {app_view_bg}
        color: {body_color} !important;
        font-family: 'Inter', sans-serif !important;
        {overflow_rule}
    }}

    [data-testid="stHeader"] {{
        {header_display}
    }}

    [data-testid="stSidebar"] {{
        background: {sidebar_bg} !important;
        backdrop-filter: blur(25px) !important;
        border-right: {sidebar_border} !important;
        {sidebar_display}
    }}

    [data-testid="stSidebarCollapseButton"] {{
        {sidebar_display}
    }}

    {main_container_css}

    /* --- LOGIN VIEWPORT STYLES (ULTRA-FAST CYBER THEME) --- */
    [data-testid="stForm"] {{
        background: rgba(9, 14, 28, 0.85) !important;
        backdrop-filter: blur(30px) saturate(160%) !important;
        -webkit-backdrop-filter: blur(30px) saturate(160%) !important;
        border: 1px solid rgba(0, 240, 255, 0.22) !important;
        border-top: 2px solid #00F0FF !important;
        border-radius: 22px !important;
        padding: 2.2rem 2.2rem 2rem 2.2rem !important;
        box-shadow: 0 0 50px rgba(0, 240, 255, 0.14), 0 25px 50px -12px rgba(0, 0, 0, 0.75), inset 0 1px 0 rgba(255, 255, 255, 0.1) !important;
        width: 100% !important;
        max-width: 440px !important;
        margin: auto !important;
        position: relative !important;
    }}

    .login-status-pill {{
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 4px 14px;
        background: rgba(0, 240, 255, 0.08);
        border: 1px solid rgba(0, 240, 255, 0.3);
        border-radius: 9999px;
        font-family: 'Rajdhani', sans-serif;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 2.2px;
        color: #00F0FF;
        margin: 0 auto 1.1rem auto;
        box-shadow: 0 0 12px rgba(0, 240, 255, 0.2);
    }}
    .login-status-dot {{
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #00F0FF;
        box-shadow: 0 0 8px #00F0FF;
        display: inline-block;
        animation: pulseStatus 2s infinite ease-in-out;
    }}
    @keyframes pulseStatus {{
        0%, 100% {{ opacity: 1; transform: scale(1); }}
        50% {{ opacity: 0.35; transform: scale(0.8); }}
    }}

    .login-cyber-shield {{
        position: relative;
        width: 72px;
        height: 72px;
        margin: 0 auto 1.1rem auto;
        display: flex;
        align-items: center;
        justify-content: center;
    }}
    .login-cyber-ring {{
        position: absolute;
        inset: 0;
        border-radius: 50%;
        border: 1.5px dashed rgba(0, 240, 255, 0.45);
        animation: rotateRing 14s linear infinite;
    }}
    @keyframes rotateRing {{
        from {{ transform: rotate(0deg); }}
        to {{ transform: rotate(360deg); }}
    }}
    .login-cyber-inner {{
        width: 60px;
        height: 60px;
        border-radius: 50%;
        background: radial-gradient(circle, rgba(0, 240, 255, 0.22) 0%, rgba(121, 40, 202, 0.12) 65%, transparent 100%);
        border: 1px solid rgba(0, 240, 255, 0.4);
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 0 20px rgba(0, 240, 255, 0.35);
    }}

    .login-title-text {{
        font-family: 'Orbitron', sans-serif;
        font-size: 1.5rem;
        font-weight: 900;
        letter-spacing: 3px;
        color: #FFFFFF;
        text-align: center;
        margin: 0 0 0.35rem 0;
        background: linear-gradient(135deg, #FFFFFF 30%, #00F0FF 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-shadow: 0 0 25px rgba(0, 240, 255, 0.45);
    }}

    .login-subtitle-text {{
        font-family: 'Rajdhani', sans-serif;
        font-size: 0.85rem;
        font-weight: 700;
        letter-spacing: 2.8px;
        text-transform: uppercase;
        color: #38BDF8;
        text-align: center;
        margin-bottom: 1.6rem;
    }}

    /* Interactive Inputs with Multi-Layer Neon Cyan Focus Glow */
    .stTextInput input {{
        background: rgba(6, 11, 24, 0.9) !important;
        border: 1px solid rgba(0, 240, 255, 0.22) !important;
        border-radius: 12px !important;
        color: #F8FAFC !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-size: 1rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.8px !important;
        padding: 0.7rem 1rem !important;
        transition: all 0.25s ease !important;
    }}
    .stTextInput input:focus {{
        border-color: #00F0FF !important;
        background: rgba(8, 16, 36, 0.95) !important;
        box-shadow: 0 0 20px rgba(0, 240, 255, 0.45), inset 0 0 10px rgba(0, 240, 255, 0.15) !important;
    }}

    /* Full-width Gradient Action Button (Cyan to Electric Violet) */
    .login-btn-container .stButton>button {{
        background: linear-gradient(135deg, #00F0FF 0%, #0284C7 50%, #7928CA 100%) !important;
        color: #FFFFFF !important;
        font-family: 'Orbitron', sans-serif !important;
        font-weight: 800 !important;
        font-size: 0.95rem !important;
        letter-spacing: 2.5px !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 0.75rem 1.5rem !important;
        box-shadow: 0 0 28px rgba(0, 240, 255, 0.42), 0 4px 15px rgba(2, 132, 199, 0.35) !important;
        transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }}
    .login-btn-container .stButton>button:hover {{
        transform: translateY(-1.5px) !important;
        box-shadow: 0 0 38px rgba(0, 240, 255, 0.7), 0 8px 24px rgba(121, 40, 202, 0.5) !important;
    }}
    .login-btn-container .stButton>button:active {{
        transform: translateY(1px) !important;
    }}

    .login-footer-security {{
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 6px;
        margin-top: 1.4rem;
        font-family: 'Rajdhani', sans-serif;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 1.8px;
        color: #64748B;
        text-align: center;
    }}
    .login-footer-security span.sec-lock {{
        color: #00F0FF;
    }}

    /* --- DASHBOARD VIEWPORT STYLES --- */
    .portal-title {{
        font-family: 'Orbitron', sans-serif;
        font-size: 1.75rem;
        font-weight: 900;
        letter-spacing: 1.5px;
        background: {title_gradient};
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        display: flex;
        align-items: center;
        gap: 12px;
        margin: 0;
    }}

    .portal-subtitle {{
        font-family: 'Rajdhani', sans-serif;
        font-size: 0.92rem;
        font-weight: 600;
        letter-spacing: 2px;
        text-transform: uppercase;
        color: {subtitle_color};
        margin: 2px 0 0 0;
    }}

    .header-cart-icon {{
        font-size: 1.7rem;
        filter: drop-shadow(0 0 8px {"#0284C7" if is_light else "#00F0FF"});
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }}

    /* Strictly Equal Unified Metric Cards - Responsive & Anti-Clipping */
    .metric-card-box {{
        background: {card_bg} !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        border: {card_border} !important;
        border-radius: 12px !important;
        padding: 0.75rem 0.85rem 0.45rem 0.85rem !important;
        min-height: 136px !important;
        box-sizing: border-box !important;
        box-shadow: {card_shadow} !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: space-between !important;
        overflow: visible !important;
    }}
    .metric-card-box:hover {{
        border-color: {"rgba(2, 132, 199, 0.5)" if is_light else "rgba(0, 240, 255, 0.45)"} !important;
    }}

    .metric-header {{
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}
    .metric-title {{
        font-family: 'Rajdhani', sans-serif;
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        color: {metric_title_color};
    }}
    .metric-value {{
        font-family: 'Rajdhani', 'Inter', -apple-system, sans-serif !important;
        font-size: clamp(1.15rem, 1.8vw, 1.6rem) !important;
        font-weight: 700 !important;
        margin: 0.1rem 0 !important;
        background: {metric_val_gradient};
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: clip !important;
        line-height: 1.25 !important;
    }}
    .metric-footer {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.74rem;
        font-weight: 600;
    }}
    .delta-up {{ color: #10B981; display: flex; align-items: center; gap: 3px; }}
    .delta-down {{ color: #EF4444; display: flex; align-items: center; gap: 3px; }}
    .delta-neutral {{ color: {subtitle_color}; display: flex; align-items: center; gap: 3px; }}

    /* Filter Chips */
    .filter-chip {{
        display: inline-flex;
        align-items: center;
        background: {filter_chip_bg};
        border: {filter_chip_border};
        color: {filter_chip_color};
        padding: 3px 10px;
        border-radius: 9999px;
        font-size: 0.78rem;
        font-family: 'Rajdhani', sans-serif;
        font-weight: 600;
        margin-right: 6px;
    }}

    /* General Glass Card for Charts - Instant Static Render */
    .glass-card {{
        background: {card_bg} !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        border: {card_border} !important;
        border-radius: 14px !important;
        padding: 1.1rem !important;
        box-shadow: {card_shadow} !important;
        position: relative !important;
        margin-bottom: 0.4rem !important;
    }}
    .glass-card:hover {{
        border-color: {"rgba(2, 132, 199, 0.5)" if is_light else "rgba(0, 240, 255, 0.45)"} !important;
    }}

    .chart-card-title {{
        font-family: 'Orbitron', sans-serif;
        font-size: 0.95rem;
        font-weight: 700;
        color: {"#0F172A" if is_light else "#00F0FF"};
        margin: 0;
    }}

    /* Deep Dive Action Pill Button */
    [data-testid="column"]:has(.chart-deepdive-btn) {{
        min-width: 95px !important;
    }}
    [data-testid="column"]:has(.chart-deepdive-btn) button,
    div:has(.chart-deepdive-btn) + div button,
    .chart-deepdive-btn .stButton>button {{
        height: 32px !important;
        min-height: 32px !important;
        max-height: 32px !important;
        padding: 0 6px !important;
        border-radius: 6px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-weight: 700 !important;
        font-size: clamp(0.72rem, 0.95vw, 0.84rem) !important;
        letter-spacing: 0.2px !important;
        white-space: nowrap !important;
        overflow: visible !important;
        width: 100% !important;
        background: {"#FFFFFF" if is_light else "rgba(0, 240, 255, 0.12)"} !important;
        border: {"1px solid #CBD5E1" if is_light else "1px solid rgba(0, 240, 255, 0.4)"} !important;
        color: {"#0284C7" if is_light else "#00F0FF"} !important;
        -webkit-text-fill-color: {"#0284C7" if is_light else "#00F0FF"} !important;
        box-shadow: {"0 1px 4px rgba(15, 23, 42, 0.08)" if is_light else "0 0 10px rgba(0, 240, 255, 0.2)"} !important;
        transition: all 0.2s ease !important;
    }}
    .chart-deepdive-btn .stButton>button p,
    .chart-deepdive-btn .stButton>button span,
    [data-testid="column"]:has(.chart-deepdive-btn) button p,
    [data-testid="column"]:has(.chart-deepdive-btn) button span,
    div:has(.chart-deepdive-btn) + div button p,
    div:has(.chart-deepdive-btn) + div button span {{
        white-space: nowrap !important;
        overflow: visible !important;
        text-overflow: clip !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-weight: 700 !important;
        font-size: clamp(0.72rem, 0.95vw, 0.84rem) !important;
        margin: 0 auto !important;
        padding: 0 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        line-height: 1 !important;
    }}
    [data-testid="column"]:has(.chart-deepdive-btn) button:hover,
    div:has(.chart-deepdive-btn) + div button:hover,
    .chart-deepdive-btn .stButton>button:hover {{
        background: {"#E0F2FE" if is_light else "rgba(0, 240, 255, 0.25)"} !important;
        border-color: {"#0284C7" if is_light else "#00F0FF"} !important;
        color: {"#0369A1" if is_light else "#FFFFFF"} !important;
        -webkit-text-fill-color: {"#0369A1" if is_light else "#FFFFFF"} !important;
        box-shadow: {"0 2px 8px rgba(2, 132, 199, 0.2)" if is_light else "0 0 15px rgba(0, 240, 255, 0.4)"} !important;
    }}

    /* Sidebar Red Accent Logout Button */
    div:has(.logout-btn-container) + div button,
    .logout-btn-container .stButton>button {{
        background: {"#FEF2F2" if is_light else "linear-gradient(135deg, rgba(239, 68, 68, 0.25) 0%, rgba(220, 38, 38, 0.6) 100%)"} !important;
        color: {"#DC2626" if is_light else "#FCA5A5"} !important;
        -webkit-text-fill-color: {"#DC2626" if is_light else "#FCA5A5"} !important;
        border: {"1px solid #F87171" if is_light else "1px solid #EF4444"} !important;
        box-shadow: {"0 1px 4px rgba(239, 68, 68, 0.15)" if is_light else "0 0 15px rgba(239, 68, 68, 0.3)"} !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: 1.5px !important;
        border-radius: 8px !important;
    }}
    div:has(.logout-btn-container) + div button:hover,
    .logout-btn-container .stButton>button:hover {{
        background: {"#FEE2E2" if is_light else "rgba(239, 68, 68, 0.4)"} !important;
        border-color: #EF4444 !important;
        color: {"#B91C1C" if is_light else "#FFFFFF"} !important;
        -webkit-text-fill-color: {"#B91C1C" if is_light else "#FFFFFF"} !important;
        box-shadow: {"0 2px 8px rgba(239, 68, 68, 0.25)" if is_light else "0 0 25px rgba(239, 68, 68, 0.6)"} !important;
    }}

    /* Header Top Right Buttons & Modal Buttons Unified Alignment & Dimensions */
    .theme-toggle-btn, .header-download-btn {{
        display: flex !important;
        align-items: center !important;
        justify-content: flex-end !important;
        height: 38px !important;
        margin: 0 !important;
        padding: 0 !important;
    }}
    .theme-toggle-btn .stButton, .header-download-btn .stButton {{
        width: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
    }}
    [data-testid="column"]:has(.theme-toggle-btn) button,
    div:has(.theme-toggle-btn) + div button,
    .theme-toggle-btn .stButton>button,
    [data-testid="column"]:has(.header-download-btn) button,
    div:has(.header-download-btn) + div button,
    .header-download-btn .stButton>button,
    div[data-testid="stDialog"] .stButton>button,
    div[data-testid="stDialog"] .stDownloadButton>button {{
        height: 38px !important;
        min-height: 38px !important;
        max-height: 38px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        padding: 0 14px !important;
        margin: 0 !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        letter-spacing: 0.8px !important;
        border-radius: 8px !important;
        box-sizing: border-box !important;
        vertical-align: middle !important;
        text-align: center !important;
    }}
    div[data-testid="stDialog"] .stButton>button p,
    div[data-testid="stDialog"] .stButton>button span,
    div[data-testid="stDialog"] .stDownloadButton>button p,
    div[data-testid="stDialog"] .stDownloadButton>button span {{
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        line-height: 1 !important;
        margin: 0 auto !important;
        padding: 0 !important;
    }}

    /* Theme Toggle Button Specific Style */
    [data-testid="column"]:has(.theme-toggle-btn) button,
    div:has(.theme-toggle-btn) + div button,
    .theme-toggle-btn .stButton>button {{
        background: {"#FFFFFF" if is_light else "rgba(0, 240, 255, 0.12)"} !important;
        background-color: {"#FFFFFF" if is_light else "rgba(0, 240, 255, 0.12)"} !important;
        border: {"1px solid #CBD5E1" if is_light else "1px solid rgba(0, 240, 255, 0.35)"} !important;
        color: {"#0F172A" if is_light else "#00F0FF"} !important;
        -webkit-text-fill-color: {"#0F172A" if is_light else "#00F0FF"} !important;
        box-shadow: {"0 1px 4px rgba(15, 23, 42, 0.08)" if is_light else "0 0 10px rgba(0, 240, 255, 0.2)"} !important;
    }}
    .theme-toggle-btn .stButton>button p,
    .theme-toggle-btn .stButton>button span,
    [data-testid="column"]:has(.theme-toggle-btn) button p,
    [data-testid="column"]:has(.theme-toggle-btn) button span {{
        white-space: nowrap !important;
        overflow: visible !important;
        text-overflow: clip !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-weight: 700 !important;
        font-size: 0.90rem !important;
        margin: 0 auto !important;
        padding: 0 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        line-height: 1 !important;
    }}
    [data-testid="column"]:has(.theme-toggle-btn) button:hover,
    div:has(.theme-toggle-btn) + div button:hover,
    .theme-toggle-btn .stButton>button:hover {{
        background: {"#F0F9FF" if is_light else "rgba(0, 240, 255, 0.25)"} !important;
        background-color: {"#F0F9FF" if is_light else "rgba(0, 240, 255, 0.25)"} !important;
        border-color: {"#0284C7" if is_light else "#00F0FF"} !important;
        color: {"#0284C7" if is_light else "#FFFFFF"} !important;
        -webkit-text-fill-color: {"#0284C7" if is_light else "#FFFFFF"} !important;
    }}

    /* Header Download Report Button Style */
    [data-testid="column"]:has(.header-download-btn) {{
        min-width: 135px !important;
    }}
    [data-testid="column"]:has(.header-download-btn) button,
    div:has(.header-download-btn) + div button,
    .header-download-btn .stButton>button {{
        white-space: nowrap !important;
        overflow: visible !important;
        min-width: 125px !important;
        width: 100% !important;
        padding: 0 8px !important;
        background: {"linear-gradient(135deg, #0284C7 0%, #0369A1 100%)" if is_light else "linear-gradient(135deg, rgba(0, 240, 255, 0.2) 0%, rgba(56, 189, 248, 0.4) 100%)"} !important;
        background-color: {"#0284C7" if is_light else "transparent"} !important;
        border: {"1px solid #0284C7" if is_light else "1px solid #00F0FF"} !important;
        color: {"#FFFFFF" if is_light else "#00F0FF"} !important;
        -webkit-text-fill-color: {"#FFFFFF" if is_light else "#00F0FF"} !important;
        box-shadow: {"0 2px 10px rgba(2, 132, 199, 0.25)" if is_light else "0 0 15px rgba(0, 240, 255, 0.35)"} !important;
    }}
    .header-download-btn .stButton>button p,
    .header-download-btn .stButton>button span,
    [data-testid="column"]:has(.header-download-btn) button p,
    [data-testid="column"]:has(.header-download-btn) button span,
    div:has(.header-download-btn) + div button p,
    div:has(.header-download-btn) + div button span {{
        white-space: nowrap !important;
        overflow: visible !important;
        text-overflow: clip !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-weight: 700 !important;
        font-size: clamp(0.76rem, 1.0vw, 0.90rem) !important;
        margin: 0 auto !important;
        padding: 0 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        line-height: 1 !important;
    }}
    [data-testid="column"]:has(.header-download-btn) button:hover,
    div:has(.header-download-btn) + div button:hover,
    .header-download-btn .stButton>button:hover {{
        opacity: 0.92 !important;
        box-shadow: {"0 4px 16px rgba(2, 132, 199, 0.35)" if is_light else "0 0 22px rgba(0, 240, 255, 0.6)"} !important;
    }}

    /* Universal Button Truncation Fix across all devices (Mobile, Tablet, Desktop) */
    .stButton, .stButton > button {{
        overflow: visible !important;
    }}
    .stButton > button p,
    .stButton > button span {{
        text-overflow: clip !important;
        overflow: visible !important;
        white-space: nowrap !important;
    }}

    /* Responsive adjustments for action buttons across tablet and mobile */
    @media (max-width: 1024px) {{
        [data-testid="column"]:has(.chart-deepdive-btn) {{
            min-width: 85px !important;
        }}
        .chart-deepdive-btn .stButton>button {{
            padding: 0 4px !important;
            font-size: clamp(0.68rem, 0.9vw, 0.78rem) !important;
            min-width: 90px !important;
            height: 30px !important;
            min-height: 30px !important;
        }}
        .chart-deepdive-btn .stButton>button p,
        .chart-deepdive-btn .stButton>button span {{
            font-size: 0.80rem !important;
        }}
        [data-testid="column"]:has(.header-download-btn) {{
            min-width: 130px !important;
        }}
        .header-download-btn .stButton>button {{
            padding: 0 8px !important;
            font-size: 0.82rem !important;
            min-width: 125px !important;
        }}
        .header-download-btn .stButton>button p,
        .header-download-btn .stButton>button span {{
            font-size: 0.82rem !important;
        }}
    }}
    @media (max-width: 768px) {{
        [data-testid="column"]:has(.chart-deepdive-btn) {{
            min-width: 85px !important;
        }}
        .chart-deepdive-btn .stButton>button {{
            padding: 0 4px !important;
            font-size: 0.74rem !important;
            min-width: 80px !important;
            height: 28px !important;
            min-height: 28px !important;
        }}
        .chart-deepdive-btn .stButton>button p,
        .chart-deepdive-btn .stButton>button span {{
            font-size: 0.74rem !important;
        }}
        [data-testid="column"]:has(.header-download-btn) {{
            min-width: 115px !important;
        }}
        .header-download-btn .stButton>button {{
            padding: 0 6px !important;
            font-size: 0.76rem !important;
            min-width: 110px !important;
        }}
        .header-download-btn .stButton>button p,
        .header-download-btn .stButton>button span {{
            font-size: 0.76rem !important;
        }}
    }}

    /* Streamlit Bordered Container Wrapper for Chart Cards */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {card_bg} !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        border: {card_border} !important;
        border-radius: 14px !important;
        box-shadow: {card_shadow} !important;
        padding: 0.85rem 1.1rem !important;
        margin-bottom: 0.8rem !important;
    }}
    [data-testid="stVerticalBlockBorderWrapper"]:hover {{
        border-color: {"rgba(2, 132, 199, 0.5)" if is_light else "rgba(0, 240, 255, 0.45)"} !important;
    }}

    /* Sidebar Reset All Filters Button */
    div:has(.reset-btn-container) + div button,
    .reset-btn-container .stButton>button {{
        background: {"#FFFFFF" if is_light else "linear-gradient(135deg, rgba(0, 240, 255, 0.22) 0%, rgba(56, 189, 248, 0.4) 100%)"} !important;
        background-color: {"#FFFFFF" if is_light else "transparent"} !important;
        color: {"#0F172A" if is_light else "#FFFFFF"} !important;
        -webkit-text-fill-color: {"#0F172A" if is_light else "#FFFFFF"} !important;
        border: {"1px solid #CBD5E1" if is_light else "1px solid #00F0FF"} !important;
        box-shadow: {"0 2px 8px rgba(15, 23, 42, 0.06)" if is_light else "0 0 18px rgba(0, 240, 255, 0.4)"} !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: 1px !important;
        border-radius: 8px !important;
        font-size: 0.92rem !important;
    }}
    div:has(.reset-btn-container) + div button:hover,
    .reset-btn-container .stButton>button:hover {{
        background: {"#F0F9FF" if is_light else "linear-gradient(135deg, rgba(0, 240, 255, 0.35) 0%, rgba(56, 189, 248, 0.6) 100%)"} !important;
        background-color: {"#F0F9FF" if is_light else "transparent"} !important;
        border-color: {"#0284C7" if is_light else "#00F0FF"} !important;
        color: {"#0284C7" if is_light else "#FFFFFF"} !important;
        -webkit-text-fill-color: {"#0284C7" if is_light else "#FFFFFF"} !important;
        box-shadow: {"0 4px 14px rgba(2, 132, 199, 0.25)" if is_light else "0 0 25px rgba(0, 240, 255, 0.7)"} !important;
    }}

    /* High-contrast visibility in Light Mode */
    {"[data-testid='stAppViewContainer'] .metric-title { color: #0F172A !important; font-weight: 700 !important; font-size: 0.84rem !important; }" if is_light else ""}
    {"[data-testid='stAppViewContainer'] .metric-value { background: none !important; -webkit-text-fill-color: #0F172A !important; color: #0F172A !important; font-weight: 800 !important; }" if is_light else ""}
    {"[data-testid='stAppViewContainer'] .metric-footer span { color: #334155 !important; font-weight: 600 !important; }" if is_light else ""}
    {"[data-testid='stAppViewContainer'] .metric-card-box { background: #FFFFFF !important; border: 1px solid #CBD5E1 !important; box-shadow: 0 3px 12px rgba(15, 23, 42, 0.07) !important; }" if is_light else ""}
    {"[data-testid='stAppViewContainer'] .chart-card-title { color: #0F172A !important; font-weight: 800 !important; }" if is_light else ""}

    /* Universal Secondary Buttons in Light Mode */
    {"[data-testid='stAppViewContainer'] button[kind='secondary'], [data-testid='stAppViewContainer'] button[data-testid*='stBaseButton-secondary'], [data-testid='stAppViewContainer'] .stButton > button:not([kind='primary']) { background: #FFFFFF !important; background-color: #FFFFFF !important; color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; border: 1px solid #CBD5E1 !important; font-weight: 700 !important; border-radius: 8px !important; box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08) !important; }" if is_light else ""}
    {"[data-testid='stAppViewContainer'] button[kind='secondary']:hover, [data-testid='stAppViewContainer'] button[data-testid*='stBaseButton-secondary']:hover, [data-testid='stAppViewContainer'] .stButton > button:not([kind='primary']):hover { background: #F0F9FF !important; background-color: #F0F9FF !important; color: #0284C7 !important; -webkit-text-fill-color: #0284C7 !important; border-color: #0284C7 !important; box-shadow: 0 2px 8px rgba(2, 132, 199, 0.2) !important; }" if is_light else ""}
    {"[data-testid='stAppViewContainer'] button[kind='secondary'] p, [data-testid='stAppViewContainer'] button[kind='secondary'] span, [data-testid='stAppViewContainer'] .stButton > button:not([kind='primary']) p, [data-testid='stAppViewContainer'] .stButton > button:not([kind='primary']) span { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; font-weight: 700 !important; }" if is_light else ""}
    {"[data-testid='stAppViewContainer'] button[kind='secondary']:hover p, [data-testid='stAppViewContainer'] button[kind='secondary']:hover span, [data-testid='stAppViewContainer'] .stButton > button:not([kind='primary']):hover p, [data-testid='stAppViewContainer'] .stButton > button:not([kind='primary']):hover span { color: #0284C7 !important; -webkit-text-fill-color: #0284C7 !important; }" if is_light else ""}

    /* Horizontal quick preset buttons */
    {"[data-testid='stHorizontalBlock'] .stButton>button { background: #FFFFFF !important; background-color: #FFFFFF !important; color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; border: 1px solid #CBD5E1 !important; font-weight: 700 !important; border-radius: 8px !important; box-shadow: 0 1px 4px rgba(15, 23, 42, 0.06) !important; }" if is_light else ""}
    {"[data-testid='stHorizontalBlock'] .stButton>button:hover { background: #E0F2FE !important; background-color: #E0F2FE !important; color: #0284C7 !important; -webkit-text-fill-color: #0284C7 !important; border-color: #0284C7 !important; }" if is_light else ""}

    /* Sidebar Headings, Labels, and General Text in Light Mode */
    {"[data-testid='stSidebar'] p, [data-testid='stSidebar'] span, [data-testid='stSidebar'] label, [data-testid='stSidebar'] label p, [data-testid='stSidebar'] label span, [data-testid='stSidebar'] .stMarkdown p, [data-testid='stSidebar'] .stMarkdown span, [data-testid='stSidebar'] h1, [data-testid='stSidebar'] h2, [data-testid='stSidebar'] h3, [data-testid='stSidebar'] h4 { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; }" if is_light else ""}

    /* Date Inputs (From Date & To Date) in Light Mode */
    {"[data-testid='stDateInput'], [data-testid='stDateInput'] > div, [data-testid='stDateInput'] div, [data-testid='stDateInputField'], [data-testid='stDateInputFieldsScroller'], [data-testid='stSidebar'] [data-testid='stDateInput'], [data-testid='stSidebar'] [data-testid='stDateInputField'], [data-testid='stSidebar'] [data-testid='stDateInput'] div { background: #FFFFFF !important; background-color: #FFFFFF !important; }" if is_light else ""}
    {"[data-testid='stDateInputField'], [data-testid='stDateInput'] [data-baseweb='input'], [data-testid='stSidebar'] [data-testid='stDateInputField'] { border: 1px solid #CBD5E1 !important; border-radius: 8px !important; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05) !important; background: #FFFFFF !important; }" if is_light else ""}
    {"[data-testid='stDateInputField']:focus-within { border-color: #0284C7 !important; box-shadow: 0 0 0 2px rgba(2, 132, 199, 0.2) !important; }" if is_light else ""}
    {"[data-testid='stDateInput'] input, [data-testid='stSidebar'] [data-testid='stDateInput'] input, [data-testid='stDateInputField'] input, [data-testid='stDateInputField'] span { background: transparent !important; background-color: transparent !important; color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; font-weight: 600 !important; font-size: 0.92rem !important; border: none !important; }" if is_light else ""}
    {"[data-testid='stDateInput'] label, [data-testid='stDateInput'] label p, [data-testid='stSidebar'] [data-testid='stDateInput'] label, [data-testid='stSidebar'] [data-testid='stDateInput'] label p { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; font-weight: 700 !important; font-family: 'Rajdhani', sans-serif !important; }" if is_light else ""}

    /* SVG Icons Transparency & Rendering in Light Mode */
    {"[data-testid='stSidebar'] svg path[fill='none'], [data-testid='stDateInput'] svg path[fill='none'], [data-testid='stMultiSelect'] svg path[fill='none'], div[data-baseweb='calendar'] svg path[fill='none'], div[data-baseweb='popover'] svg path[fill='none'], svg path[fill='none'] { fill: none !important; display: none !important; }" if is_light else ""}
    {"[data-testid='stSidebar'] svg, [data-testid='stDateInput'] svg, [data-testid='stMultiSelect'] svg, div[data-baseweb='calendar'] svg, div[data-baseweb='popover'] svg { color: #0F172A !important; fill: currentColor !important; }" if is_light else ""}
    {"[data-testid='stSidebar'] svg path:not([fill='none']), [data-testid='stDateInput'] svg path:not([fill='none']), [data-testid='stMultiSelect'] svg path:not([fill='none']), div[data-baseweb='calendar'] svg path:not([fill='none']), div[data-baseweb='popover'] svg path:not([fill='none']) { fill: #0F172A !important; }" if is_light else ""}

    /* Calendar Button on the right of Date Input */
    {"[data-testid='stDateInputCalendarButton'], [data-testid='stDateInput'] [data-testid='stDateInputCalendarButton'], [data-testid='stSidebar'] [data-testid='stDateInputCalendarButton'], [data-testid='stDateInput'] button[aria-label*='date' i], [data-testid='stSidebar'] button[aria-label*='date' i], [data-testid='stDateInputClearButton'], [data-testid='stDateInput'] [data-baseweb='base-input'] > div, [data-testid='stDateInput'] [role='button'], [data-testid='stDateInput'] button { background: transparent !important; background-color: transparent !important; border: none !important; box-shadow: none !important; color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; }" if is_light else ""}

    /* Multiselect Outer Box & Inner Container in Light Mode */
    {"[data-testid='stMultiSelect'], [data-testid='stMultiSelect'] > div, [data-testid='stMultiSelect'] > div > div, [data-testid='stMultiSelectTagsContainer'], [data-testid='stSidebar'] [data-testid='stMultiSelect'], [data-testid='stSidebar'] [data-testid='stMultiSelect'] > div, [data-testid='stSidebar'] [data-testid='stMultiSelect'] > div > div, [data-testid='stSidebar'] [data-testid='stMultiSelectTagsContainer'], [data-testid='stMultiSelect'] [data-baseweb='select'], [data-testid='stMultiSelect'] [data-baseweb='select'] > div { background: #FFFFFF !important; background-color: #FFFFFF !important; color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; border-color: #CBD5E1 !important; }" if is_light else ""}
    {"[data-testid='stMultiSelect'] > div:first-of-type, [data-testid='stSidebar'] [data-testid='stMultiSelect'] > div:first-of-type, [data-testid='stMultiSelect'] [data-baseweb='select'] > div { border: 1px solid #CBD5E1 !important; border-radius: 8px !important; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05) !important; background: #FFFFFF !important; }" if is_light else ""}
    {"[data-testid='stMultiSelect'] input, [data-testid='stSidebar'] [data-testid='stMultiSelect'] input { background: transparent !important; background-color: transparent !important; color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; }" if is_light else ""}
    {"[data-testid='stMultiSelect'] button:not([data-tag] button), [data-testid='stSidebar'] [data-testid='stMultiSelect'] button:not([data-tag] button) { background: transparent !important; background-color: transparent !important; border: none !important; color: #0F172A !important; }" if is_light else ""}

    /* Chosen Chips / Tags in Multiselect: Light Background, Dark Text, Dark Buttons & Icons */
    {"[data-tag], span[data-tag], div[data-tag], [data-tag-index], [data-testid='stMultiSelect'] [data-tag], [data-testid='stSidebar'] [data-tag], [data-baseweb='tag'], [data-testid='stSidebar'] [data-baseweb='tag'], [data-testid='stMultiSelect'] [data-baseweb='tag'], [data-testid='stDialog'] [data-baseweb='tag'] { background-color: #F1F5F9 !important; background: #F1F5F9 !important; border: 1px solid #CBD5E1 !important; border-radius: 6px !important; box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05) !important; color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; }" if is_light else ""}
    {"[data-tag] span, span[data-tag] span, [data-tag] p, [data-baseweb='tag'] span, [data-testid='stSidebar'] [data-baseweb='tag'] span, [data-testid='stMultiSelect'] [data-baseweb='tag'] span, [data-testid='stDialog'] [data-baseweb='tag'] span { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; font-weight: 700 !important; }" if is_light else ""}
    {"[data-tag] button, span[data-tag] button, [data-baseweb='tag'] [role='button'], [data-baseweb='tag'] button { background: transparent !important; background-color: transparent !important; color: #0F172A !important; border: none !important; }" if is_light else ""}
    {"[data-tag] button:hover, span[data-tag] button:hover, [data-baseweb='tag'] [role='button']:hover, [data-baseweb='tag'] button:hover { background-color: #E2E8F0 !important; border-radius: 4px !important; }" if is_light else ""}
    {"[data-tag] button:hover svg path:not([fill='none']), span[data-tag] button:hover svg path:not([fill='none']), [data-baseweb='tag'] [role='button']:hover svg path:not([fill='none']) { fill: #DC2626 !important; color: #DC2626 !important; }" if is_light else ""}

    /* Sidebar Secondary Buttons (Select All) in Light Mode */
    {"[data-testid='stSidebar'] .stButton > button { background: #FFFFFF !important; background-color: #FFFFFF !important; color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; border: 1px solid #CBD5E1 !important; font-weight: 700 !important; border-radius: 8px !important; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06) !important; }" if is_light else ""}
    {"[data-testid='stSidebar'] .stButton > button:hover { background: #F0F9FF !important; background-color: #F0F9FF !important; color: #0284C7 !important; -webkit-text-fill-color: #0284C7 !important; border-color: #0284C7 !important; box-shadow: 0 2px 8px rgba(2, 132, 199, 0.2) !important; }" if is_light else ""}
    {"[data-testid='stSidebar'] .stButton > button p, [data-testid='stSidebar'] .stButton > button span { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; font-weight: 700 !important; }" if is_light else ""}
    {"[data-testid='stSidebar'] .stButton > button:hover p, [data-testid='stSidebar'] .stButton > button:hover span { color: #0284C7 !important; -webkit-text-fill-color: #0284C7 !important; }" if is_light else ""}

    /* Sidebar Expander and Checkbox in Light Mode */
    {"[data-testid='stSidebar'] [data-testid='stExpander'] { background: #FFFFFF !important; border: 1px solid #CBD5E1 !important; border-radius: 8px !important; color: #0F172A !important; }" if is_light else ""}
    {"[data-testid='stSidebar'] [data-testid='stExpander'] summary, [data-testid='stSidebar'] [data-testid='stExpander'] summary p, [data-testid='stSidebar'] [data-testid='stExpander'] summary span { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; font-weight: 700 !important; }" if is_light else ""}
    {"[data-testid='stSidebar'] [data-testid='stExpander'] summary svg { fill: #0F172A !important; }" if is_light else ""}
    {"[data-testid='stSidebar'] [data-testid='stCheckbox'] label, [data-testid='stSidebar'] [data-testid='stCheckbox'] label span, [data-testid='stSidebar'] [data-testid='stCheckbox'] label p { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; font-weight: 600 !important; }" if is_light else ""}

    /* Global Calendar Popover & Dropdown Menus in Light Mode */
    {"[data-testid='stMultiSelectDropdown'], [data-testid='stMultiSelectDropdown'] *, [data-testid='stDateInputCalendar'], [data-testid='stDateInputCalendar'] *, div[data-baseweb='popover'], div[data-baseweb='popover'] > div, div[data-baseweb='menu'], ul[role='listbox'], div[data-baseweb='calendar'], #stFloatingOverlayPortal * { background-color: #FFFFFF !important; background: #FFFFFF !important; color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; }" if is_light else ""}
    {"[data-testid='stMultiSelectDropdown'], div[data-baseweb='popover'] { border: 1px solid #CBD5E1 !important; border-radius: 8px !important; box-shadow: 0 10px 25px rgba(15, 23, 42, 0.12) !important; }" if is_light else ""}
    {"[data-testid='stMultiSelectDropdown'] [role='option']:hover, [data-testid='stMultiSelectDropdown'] [aria-selected='true'], ul[role='listbox'] li:hover, li[role='option']:hover, div[data-baseweb='menu'] li:hover, li[role='option'][aria-selected='true'] { background-color: #F1F5F9 !important; background: #F1F5F9 !important; color: #0284C7 !important; -webkit-text-fill-color: #0284C7 !important; }" if is_light else ""}
    {"[data-testid='stDateInputCalendar'] button[aria-selected='true'], div[data-baseweb='calendar'] [aria-selected='true'], div[data-baseweb='calendar'] button[aria-selected='true'] { background-color: #0284C7 !important; background: #0284C7 !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; border-radius: 6px !important; }" if is_light else ""}
    {"[data-testid='stDateInputCalendar'] button:hover, div[data-baseweb='calendar'] button:hover { background-color: #E0F2FE !important; color: #0284C7 !important; -webkit-text-fill-color: #0284C7 !important; border-radius: 6px !important; }" if is_light else ""}
    {"[data-testid='stDateInputCalendar'] svg, div[data-baseweb='calendar'] svg, div[data-baseweb='popover'] svg { color: #0F172A !important; fill: currentColor !important; }" if is_light else ""}
    {"[data-testid='stDateInputCalendar'] svg path:not([fill='none']), div[data-baseweb='calendar'] svg path:not([fill='none']), div[data-baseweb='popover'] svg path:not([fill='none']) { fill: #0F172A !important; }" if is_light else ""}

    /* Global Deep Dive Modal Dialog (@st.dialog) in Light Mode */
    {"div[data-testid='stDialog'] > div, div[data-testid='stDialog'] [role='dialog'], div[data-testid='stDialog'] [role='dialog'] > div, div[role='dialog'] { background-color: #FFFFFF !important; background: #FFFFFF !important; border: 1px solid #CBD5E1 !important; border-radius: 16px !important; box-shadow: 0 25px 50px -12px rgba(15, 23, 42, 0.25) !important; color: #0F172A !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] h2, div[data-testid='stDialog'] [role='dialog'] h2, div[data-testid='stDialog'] [role='dialog'] > div:first-child, div[data-testid='stDialog'] [role='dialog'] header { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; font-family: 'Orbitron', sans-serif !important; font-weight: 800 !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] button[aria-label='Close'], div[data-testid='stDialog'] button[aria-label='Close'] svg, div[data-testid='stDialog'] button[aria-label='Close'] svg path { color: #0F172A !important; stroke: #0F172A !important; fill: none !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] button[aria-label='Close']:hover { background-color: #F1F5F9 !important; border-radius: 6px !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] [role='dialog'] p, div[data-testid='stDialog'] [role='dialog'] span, div[data-testid='stDialog'] [role='dialog'] label, div[data-testid='stDialog'] [role='dialog'] div { color: #0F172A !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] [data-testid='stRadio'] label, div[data-testid='stDialog'] [data-testid='stRadio'] label span, div[data-testid='stDialog'] [data-testid='stRadio'] label p { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; font-weight: 600 !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] [data-testid='stRadio'] div[role='radiogroup'] > label > div:first-child { border-color: #94A3B8 !important; background-color: #FFFFFF !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] [data-testid='stRadio'] div[role='radiogroup'] > label[data-checked='true'] > div:first-child { border-color: #0284C7 !important; background-color: #0284C7 !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] [data-testid='stMultiSelect'] > div, div[data-testid='stDialog'] [data-testid='stMultiSelectTagsContainer'] { background-color: #FFFFFF !important; border: 1px solid #CBD5E1 !important; border-radius: 8px !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] [data-tag], div[data-testid='stDialog'] span[data-tag] { background-color: #F1F5F9 !important; border: 1px solid #CBD5E1 !important; color: #0F172A !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] [data-tag] span { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] .stDownloadButton > button, div[data-testid='stDialog'] .stDownloadButton button { background: linear-gradient(135deg, #0284C7 0%, #0369A1 100%) !important; background-color: #0284C7 !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; border: none !important; border-radius: 8px !important; font-weight: 700 !important; box-shadow: 0 4px 12px rgba(2, 132, 199, 0.25) !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] .stDownloadButton > button:hover, div[data-testid='stDialog'] .stDownloadButton button:hover { background: linear-gradient(135deg, #0369A1 0%, #075985 100%) !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] .stDownloadButton > button p, div[data-testid='stDialog'] .stDownloadButton button span { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] [data-testid='stDataFrame'] { border: 1px solid #CBD5E1 !important; border-radius: 8px !important; background-color: #FFFFFF !important; }" if is_light else ""}
    {"div[data-testid='stDialog'] .js-plotly-plot .xtick text, div[data-testid='stDialog'] .js-plotly-plot .ytick text, div[data-testid='stDialog'] .js-plotly-plot .y2tick text, div[data-testid='stDialog'] .js-plotly-plot .legendtext, div[data-testid='stDialog'] .js-plotly-plot .g-xtitle text, div[data-testid='stDialog'] .js-plotly-plot .g-ytitle text, div[data-testid='stDialog'] .js-plotly-plot .g-y2title text { fill: #0F172A !important; color: #0F172A !important; font-weight: 700 !important; }" if is_light else ""}
    {".js-plotly-plot .xtick text, .js-plotly-plot .ytick text, .js-plotly-plot .y2tick text, .js-plotly-plot .legendtext, .js-plotly-plot .g-xtitle text, .js-plotly-plot .g-ytitle text, .js-plotly-plot .g-y2title text { fill: #0F172A !important; color: #0F172A !important; font-weight: 700 !important; }" if is_light else ""}

    /* Slice Table Container & Styling */
    .slice-table-container {{ width: 100%; overflow-y: auto; overflow-x: auto; border-radius: 8px; margin-top: 6px; }}
    .slice-table-light {{ background-color: #FFFFFF !important; border: 1px solid #CBD5E1 !important; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05) !important; }}
    .slice-table-dark {{ background-color: #0B1120 !important; border: 1px solid rgba(0, 240, 255, 0.2) !important; }}
    .slice-table {{ width: 100%; border-collapse: collapse; font-family: 'Inter', sans-serif; font-size: 0.83rem; text-align: left; }}
    .slice-table-light th {{ background-color: #F1F5F9 !important; color: #0F172A !important; font-weight: 800 !important; border-bottom: 2px solid #CBD5E1 !important; padding: 8px 12px; position: sticky; top: 0; z-index: 2; }}
    .slice-table-dark th {{ background-color: #111C35 !important; color: #00F0FF !important; font-weight: 800 !important; border-bottom: 2px solid rgba(0, 240, 255, 0.3) !important; padding: 8px 12px; position: sticky; top: 0; z-index: 2; }}
    .slice-table-light td {{ background-color: #FFFFFF; color: #0F172A !important; font-weight: 700 !important; border-bottom: 1px solid #E2E8F0 !important; padding: 7px 12px; white-space: nowrap; }}
    .slice-table-light tr:nth-child(even) td {{ background-color: #F8FAFC !important; }}
    .slice-table-light tr:hover td {{ background-color: #E0F2FE !important; }}
    .slice-table-dark td {{ background-color: #0B1120; color: #E2E8F0 !important; font-weight: 600 !important; border-bottom: 1px solid rgba(255, 255, 255, 0.06) !important; padding: 7px 12px; white-space: nowrap; }}
    .slice-table-dark tr:nth-child(even) td {{ background-color: rgba(15, 23, 42, 0.6) !important; }}
    .slice-table-dark tr:hover td {{ background-color: rgba(0, 240, 255, 0.1) !important; }}

    {"[data-testid='stAppViewContainer'] .metric-value { color: #FFFFFF !important; text-shadow: 0 0 10px rgba(0, 240, 255, 0.35) !important; }" if not is_light else ""}

    /* --- Deep Blurred Backdrop & Glassmorphic Modal Dialogs --- */
    div[data-testid="stDialog"] {{
        background-color: {"rgba(255, 255, 255, 0.65)" if is_light else "rgba(2, 6, 23, 0.82)"} !important;
        backdrop-filter: blur(20px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(20px) saturate(180%) !important;
        transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }}
    div[data-testid="stDialog"] div[role="dialog"] {{
        background: {"#FFFFFF" if is_light else "linear-gradient(145deg, rgba(15, 23, 42, 0.96), rgba(6, 11, 25, 0.98))"} !important;
        border: 1px solid {"rgba(2, 132, 199, 0.25)" if is_light else "rgba(0, 229, 255, 0.25)"} !important;
        border-radius: 20px !important;
        box-shadow: 0 30px 70px -15px rgba(0, 0, 0, 0.7), 0 0 45px {"rgba(2, 132, 199, 0.12)" if is_light else "rgba(0, 229, 255, 0.18)"} !important;
        backdrop-filter: blur(25px) !important;
        -webkit-backdrop-filter: blur(25px) !important;
        padding: 1.6rem !important;
    }}

    /* Dialog Container Width & Spacing */
    /* Completely suppress and dismiss any legacy stuck full-screen overlay */
    #central_export_overlay,
    .central-export-overlay {{
        display: none !important;
        opacity: 0 !important;
        visibility: hidden !important;
        pointer-events: none !important;
        z-index: -9999 !important;
    }}

    /* Hidden 1x1 Execution iframes - Positioned offscreen so scripts execute reliably across all browsers */
    iframe[height="1"], iframe[width="1"],
    div[data-testid="stCustomComponentV1"]:has(iframe[height="1"]) {{
        position: fixed !important;
        top: -9999px !important;
        left: -9999px !important;
        width: 1px !important;
        height: 1px !important;
        opacity: 0 !important;
        pointer-events: none !important;
        border: none !important;
        visibility: visible !important;
        display: block !important;
    }}

    /* Modal Dialog Container Styling */
    div[data-testid="stDialog"] div[role="dialog"] {{
        max-width: 800px !important;
        width: 92vw !important;
    }}

    /* Modal Format Selection Cards - Symmetrical & Generously Spaced Dimensions */
    .export-card-box {{
        background: {"#FFFFFF" if is_light else "rgba(15, 23, 42, 0.94)"} !important;
        border: 1px solid {"#CBD5E1" if is_light else "rgba(0, 229, 255, 0.35)"} !important;
        border-radius: 16px !important;
        padding: 1.4rem 1.25rem 1.5rem 1.25rem !important;
        min-height: 310px !important;
        height: auto !important;
        box-sizing: border-box !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: flex-start !important;
        gap: 0.75rem !important;
        box-shadow: {"0 4px 14px rgba(15, 23, 42, 0.06)" if is_light else "0 8px 24px rgba(0, 0, 0, 0.45), inset 0 0 15px rgba(0, 229, 255, 0.05)"} !important;
        transition: transform 0.2s ease, border-color 0.2s ease !important;
        overflow: visible !important;
    }}
    .export-card-box:hover {{
        transform: translateY(-2px);
        border-color: {"#0284C7" if is_light else "#00E5FF"} !important;
    }}
    .export-card-title,
    div[data-testid="stDialog"] .export-card-title {{
        font-family: 'Rajdhani', sans-serif !important;
        font-weight: 700 !important;
        font-size: 1.15rem !important;
        color: {"#0F172A" if is_light else "#FFFFFF"} !important;
        -webkit-text-fill-color: {"#0F172A" if is_light else "#FFFFFF"} !important;
        margin-bottom: 0.25rem !important;
        display: flex !important;
        align-items: center !important;
        gap: 8px !important;
        min-height: 28px !important;
    }}
    .export-card-desc,
    div[data-testid="stDialog"] .export-card-desc {{
        font-size: 0.85rem !important;
        color: {"#334155" if is_light else "#CBD5E1"} !important;
        -webkit-text-fill-color: {"#334155" if is_light else "#CBD5E1"} !important;
        line-height: 1.5 !important;
        margin-bottom: 0.35rem !important;
        min-height: 44px !important;
    }}
    .export-badge-list {{
        list-style: none !important;
        padding: 0 !important;
        margin: 0.25rem 0 0 0 !important;
        display: flex !important;
        flex-direction: column !important;
        gap: 10px !important;
    }}
    .export-badge-item,
    div[data-testid="stDialog"] .export-badge-item {{
        font-size: 0.84rem !important;
        font-weight: 600 !important;
        line-height: 1.4 !important;
        color: {"#1E293B" if is_light else "#F8FAFC"} !important;
        -webkit-text-fill-color: {"#1E293B" if is_light else "#F8FAFC"} !important;
        display: flex !important;
        align-items: flex-start !important;
        gap: 10px !important;
        word-break: normal !important;
    }}
    .export-badge-item .badge-icon {{
        flex-shrink: 0 !important;
        font-size: 0.95rem !important;
        line-height: 1.3 !important;
    }}
    div[data-testid="stDialog"] .export-card-box p,
    div[data-testid="stDialog"] .export-card-box span,
    div[data-testid="stDialog"] .export-card-box li,
    div[data-testid="stDialog"] .export-card-box div {{
        color: {"#1E293B" if is_light else "#FFFFFF"} !important;
        -webkit-text-fill-color: {"#1E293B" if is_light else "#FFFFFF"} !important;
    }}

    /* Cancel Button in Loading Overlay */
    .cancel-export-btn {{
        margin-top: 1.35rem !important;
        padding: 7px 22px !important;
        background: rgba(239, 68, 68, 0.12) !important;
        border: 1px solid rgba(239, 68, 68, 0.45) !important;
        border-radius: 8px !important;
        color: #F87171 !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-weight: 700 !important;
        font-size: 0.90rem !important;
        letter-spacing: 0.8px !important;
        cursor: pointer !important;
        transition: all 0.2s ease !important;
        outline: none !important;
    }}
    .cancel-export-btn:hover {{
        background: rgba(239, 68, 68, 0.3) !important;
        border-color: #EF4444 !important;
        color: #FFFFFF !important;
        box-shadow: 0 0 14px rgba(239, 68, 68, 0.45) !important;
    }}

    /* Progress Bar and Counter Styling */
    .prep-progress-wrapper {{
        width: 100%;
        max-width: 380px;
        display: flex;
        align-items: center;
        gap: 12px;
        margin: 0.4rem 0 0.2rem;
    }}
    .prep-bar-track {{
        flex: 1;
        height: 8px;
        background: {"rgba(203, 213, 225, 0.5)" if is_light else "rgba(255, 255, 255, 0.12)"};
        border-radius: 999px;
        overflow: hidden;
        position: relative;
    }}
    .prep-bar-fill {{
        width: 0%;
        height: 100%;
        background: linear-gradient(90deg, #00E5FF 0%, #38BDF8 60%, #10B981 100%);
        border-radius: 999px;
        box-shadow: 0 0 10px rgba(0, 229, 255, 0.8);
        transition: width 0.15s ease-out;
    }}
    .prep-counter {{
        font-family: 'Orbitron', monospace;
        font-weight: 800;
        font-size: 0.95rem;
        color: {"#0284C7" if is_light else "#00E5FF"};
        min-width: 45px;
        text-align: right;
    }}
    
    /* Centralized Export Overlay with 60-70% Backdrop Blur */
    .central-export-overlay {{
        position: fixed !important;
        inset: 0 !important;
        width: 100vw !important;
        height: 100vh !important;
        z-index: 99999999 !important;
        background: {"rgba(241, 245, 249, 0.68)" if is_light else "rgba(2, 6, 23, 0.65)"} !important;
        backdrop-filter: blur(18px) saturate(160%) !important;
        -webkit-backdrop-filter: blur(18px) saturate(160%) !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        pointer-events: all !important;
        animation: fadeInOverlay 0.2s ease-out forwards;
    }}
    @keyframes fadeInOverlay {{
        from {{ opacity: 0; }}
        to {{ opacity: 1; }}
    }}
    .central-export-card {{
        background: {"#FFFFFF" if is_light else "linear-gradient(145deg, rgba(15, 23, 42, 0.96), rgba(6, 11, 25, 0.98))"} !important;
        border: 1px solid {"rgba(2, 132, 199, 0.35)" if is_light else "rgba(0, 229, 255, 0.35)"} !important;
        border-radius: 22px !important;
        box-shadow: 0 30px 80px -15px rgba(0, 0, 0, 0.85), 0 0 50px {"rgba(2, 132, 199, 0.2)" if is_light else "rgba(0, 229, 255, 0.2)"} !important;
        padding: 2.2rem 2.6rem !important;
        text-align: center !important;
        max-width: 460px !important;
        width: 90% !important;
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
    }}
    .central-export-card-light {{
        background: #FFFFFF !important;
        border: 1px solid rgba(2, 132, 199, 0.35) !important;
        box-shadow: 0 25px 60px -12px rgba(15, 23, 42, 0.25) !important;
    }}

    /* Smart Animated Preparing Loader Inside Modal */
    .prep-export-container {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 1.5rem 1rem 1rem;
        margin-bottom: 0.8rem;
    }}
    .prep-cart-orbit {{
        position: relative;
        width: 72px;
        height: 72px;
        margin: 0 auto 1rem;
        display: flex;
        align-items: center;
        justify-content: center;
    }}
    .prep-pulse-aura {{
        position: absolute;
        inset: 0;
        border-radius: 50%;
        background: radial-gradient(circle, {"rgba(2, 132, 199, 0.35)" if is_light else "rgba(0, 229, 255, 0.35)"} 0%, transparent 70%);
        animation: pulsePrepAura 2s infinite ease-in-out;
    }}
    @keyframes pulsePrepAura {{
        0%, 100% {{ transform: scale(0.9); opacity: 0.5; }}
        50% {{ transform: scale(1.3); opacity: 0.9; }}
    }}
    .prep-cart-bounce {{
        font-size: 2.3rem;
        z-index: 2;
        animation: bounceCartPrep 1.1s infinite ease-in-out;
        filter: drop-shadow(0 0 12px {"rgba(2, 132, 199, 0.6)" if is_light else "rgba(0, 229, 255, 0.8)"});
    }}
    @keyframes bounceCartPrep {{
        0%, 100% {{ transform: translateY(0) scale(1); }}
        50% {{ transform: translateY(-12px) scale(1.08); }}
    }}
    .prep-status-title {{
        font-family: 'Rajdhani', sans-serif;
        font-weight: 700;
        font-size: 1.3rem;
        letter-spacing: 0.5px;
        color: {"#0F172A" if is_light else "#FFFFFF"};
        margin-bottom: 0.3rem;
    }}
    .prep-status-sub {{
        font-size: 0.86rem;
        color: {"#64748B" if is_light else "#94A3B8"};
        margin-bottom: 1.2rem;
        max-width: 440px;
        line-height: 1.4;
    }}
    .prep-bar-track {{
        width: 100%;
        max-width: 380px;
        height: 7px;
        background: {"rgba(203, 213, 225, 0.5)" if is_light else "rgba(255, 255, 255, 0.08)"};
        border-radius: 999px;
        overflow: hidden;
        position: relative;
    }}
    .prep-bar-shimmer {{
        width: 45%;
        height: 100%;
        background: linear-gradient(90deg, transparent, {"#0284C7" if is_light else "#00E5FF"}, {"#38BDF8" if is_light else "#A855F7"}, transparent);
        border-radius: 999px;
        animation: prepShimmerSlide 1.3s infinite ease-in-out;
    }}
    @keyframes prepShimmerSlide {{
        0% {{ transform: translateX(-100%); }}
        100% {{ transform: translateX(300%); }}
    }}
    .export-ready-alert {{
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 0.85rem 1.1rem;
        border-radius: 10px;
        background: {"rgba(16, 185, 129, 0.12)" if is_light else "rgba(16, 185, 129, 0.18)"};
        border: 1px solid {"rgba(16, 185, 129, 0.35)" if is_light else "rgba(16, 185, 129, 0.45)"};
        color: {"#065F46" if is_light else "#6EE7B7"};
        margin-bottom: 1rem;
    }}
    @media (max-width: 1024px) {{
        [data-testid="stHorizontalBlock"] {{
            flex-wrap: wrap !important;
            gap: 0.75rem !important;
        }}
        [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
            min-width: 46% !important;
            flex: 1 1 46% !important;
        }}
    }}
    @media (max-width: 640px) {{
        html, body, [data-testid="stAppViewContainer"] {{
            overflow-x: hidden !important;
        }}
        .block-container {{
            padding: 0.75rem 0.55rem 2rem 0.55rem !important;
        }}
        [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
            min-width: 100% !important;
            flex: 1 1 100% !important;
        }}
        .metric-card-box {{
            padding: 0.85rem !important;
        }}
        .metric-value {{
            font-size: 1.45rem !important;
        }}
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

