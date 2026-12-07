import numpy as np
import pandas as pd
import streamlit as st

# --- Number Formatting & Plotly Theme Helpers ---
def format_compact_number(val: float, is_currency: bool = False) -> str:
    if val is None or np.isnan(val):
        return "EGP 0" if is_currency else "0"
    prefix = "EGP " if is_currency else ""
    abs_val = abs(val)
    if abs_val >= 1_000_000_000:
        return f"{prefix}{val / 1_000_000_000:.2f}B"
    elif abs_val >= 1_000_000:
        return f"{prefix}{val / 1_000_000:.1f}M"
    elif abs_val >= 1_000:
        return f"{prefix}{val / 1_000:.1f}K"
    else:
        return f"{prefix}{val:,.0f}" if is_currency else f"{val:,.0f}"


def get_plotly_theme():
    is_light = st.session_state.get("theme", "dark") == "light"
    font_color = "#0F172A" if is_light else "#FFFFFF"
    grid_color = "rgba(15, 23, 42, 0.08)" if is_light else "rgba(255, 255, 255, 0.08)"
    hover_bg = "#FFFFFF" if is_light else "rgba(15, 23, 42, 0.95)"
    hover_border = "#0284C7" if is_light else "rgba(0, 240, 255, 0.5)"
    hover_font = "#0F172A" if is_light else "#FFFFFF"
    weight_val = "bold"
    return {
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": dict(family="Inter", color=font_color, size=11, weight=weight_val),
        "font_color": font_color,
        "gridcolor": grid_color,
        "grid_color": grid_color,
        "hover_bg": hover_bg,
        "hover_font": hover_font,
        "hoverlabel": dict(
            bgcolor=hover_bg,
            bordercolor=hover_border,
            font=dict(color=hover_font, family="Inter", weight=weight_val)
        ),
        "transition": {"duration": 0}
    }


# --- Ultra-Fast Inline SVG Polyline Sparkline Generator (< 0.1ms) ---
def generate_fast_svg_sparkline(values, color="#00F0FF") -> str:
    if values is None or len(values) < 2:
        return ""
    val_list = [float(v) for v in values if pd.notnull(v)]
    if len(val_list) < 2:
        return ""
    min_val, max_val = min(val_list), max(val_list)
    rng = (max_val - min_val) if max_val != min_val else 1.0
    n = len(val_list)
    points = " ".join([f"{i * (100.0 / (n - 1)):.1f},{26.0 - ((v - min_val) / rng * 22.0):.1f}" for i, v in enumerate(val_list)])
    return f'<svg width="100%" height="28" viewBox="0 0 100 28" preserveAspectRatio="none" style="overflow:visible;"><polyline fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" points="{points}" /></svg>'


def render_kpi_card_html(title: str, icon: str, value: str, delta_text: str, delta_type: str, subtext: str, spark_values, spark_color: str) -> str:
    svg_spark = generate_fast_svg_sparkline(spark_values, spark_color)
    delta_class = f"delta-{delta_type}"
    return f"""
    <div class='metric-card-box'>
        <div class='metric-header'>
            <span class='metric-title'>{title}</span>
            <span style='font-size: 1.1rem;'>{icon}</span>
        </div>
        <div class='metric-value'>{value}</div>
        <div class='metric-footer'>
            <span class='{delta_class}'>{delta_text}</span>
            <span style='color: #64748B;'>{subtext}</span>
        </div>
        <div style='height: 28px; margin-top: 4px; width: 100%;'>
            {svg_spark}
        </div>
    </div>
    """




# --- Slice Table Renderer for Deep-Dive Modals & Analysis Views ---
def render_slice_table(df_slice: pd.DataFrame, is_light: bool, height: int = 160):
    if df_slice is None or df_slice.empty:
        st.markdown("<p style='color: #64748B; font-size: 0.85rem;'>No data available.</p>", unsafe_allow_html=True)
        return

    display_df = df_slice.copy()
    
    # Format dates and numbers nicely
    for col in display_df.columns:
        if pd.api.types.is_datetime64_any_dtype(display_df[col]):
            display_df[col] = display_df[col].dt.strftime('%Y-%m-%d')
        elif str(col).lower() in ['revenue', 'gross_revenue', 'rev']:
            display_df[col] = display_df[col].apply(lambda v: f"EGP {v:,.2f}" if pd.notnull(v) and isinstance(v, (int, float)) else str(v))
        elif str(col).lower() in ['orders', 'orders_count', 'units', 'items_sold']:
            display_df[col] = display_df[col].apply(lambda v: f"{int(v):,}" if pd.notnull(v) and isinstance(v, (int, float)) else str(v))

    cols = list(display_df.columns)
    wrap_class = "slice-table-light" if is_light else "slice-table-dark"
    header_html = "".join([f"<th>{str(col).replace('_', ' ').title()}</th>" for col in cols])
    
    rows_html = []
    for _, row in display_df.iterrows():
        cells = "".join([f"<td>{str(row[c])}</td>" for c in cols])
        rows_html.append(f"<tr>{cells}</tr>")
    body_html = "".join(rows_html)

    html = f"""
    <div class="slice-table-container {wrap_class}" style="max-height: {height}px;">
        <table class="slice-table">
            <thead><tr>{header_html}</tr></thead>
            <tbody>{body_html}</tbody>
        </table>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


