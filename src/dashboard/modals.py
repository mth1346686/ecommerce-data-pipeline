import base64
from datetime import datetime
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from components import render_slice_table, get_plotly_theme
from exports import generate_excel_report, generate_pdf_report, get_precached_report


def render_export_loading_card(format_name: str, is_light: bool = False) -> str:
    title_color = "#0369A1" if is_light else "#00F0FF"
    subtitle = (
        "Compiling Star Schema dimensions, formulas & dynamic charts..."
        if format_name == "Excel"
        else "Rendering vector charts, KPI telemetry & executive layout..."
    )

    return f"""
    <div class="prep-export-container">
        <div class="prep-cart-orbit">
            <div class="prep-pulse-aura"></div>
            <div class="prep-cart-bounce">🛒</div>
        </div>
        <div class="prep-status-title" style="color: {title_color};">
            Generating Executive {format_name} Report...
        </div>
        <div class="prep-status-sub">
            {subtitle}
        </div>
        <div class="prep-bar-track">
            <div class="prep-bar-shimmer"></div>
        </div>
    </div>
    """


# --- Modal Dialog for Format Selection with Baseline-Aligned Action Buttons ---
@st.dialog("📥 Executive Analytics Report Export", width="large")
def export_report_modal(df: pd.DataFrame, is_full_slice: bool = False):
    is_light = st.session_state.get("theme", "dark") == "light"

    st.markdown("""
    <p style='color: #64748B; font-size: 0.92rem; margin-bottom: 1.25rem; line-height: 1.5;'>
        Select your preferred export format below. Your report is pre-compiled in the background for zero-latency download.
    </p>
    """, unsafe_allow_html=True)

    c1, c2 = st.columns(2)

    with c1:
        st.markdown("""
        <div class="export-card-box">
            <div class="export-card-title">📊 Excel Dashboard (.xlsx)</div>
            <div class="export-card-desc">Interactive multi-tab workbook with Star Schema models and native AutoFilter controls.</div>
            <ul class="export-badge-list">
                <li class="export-badge-item"><span class="badge-icon">⚡</span><span>4 Native Dynamic Visual Charts</span></li>
                <li class="export-badge-item"><span class="badge-icon">☑️</span><span>AutoFilter & Slicer Controls</span></li>
                <li class="export-badge-item"><span class="badge-icon">💎</span><span>4 Star Schema Dimension Sheets</span></li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="export-card-box">
            <div class="export-card-title">📄 Executive Report (.pdf)</div>
            <div class="export-card-desc">Print-ready executive summary with high-resolution vector visuals and KPI telemetry.</div>
            <ul class="export-badge-list">
                <li class="export-badge-item"><span class="badge-icon">📑</span><span>C-Suite Presentation Layout</span></li>
                <li class="export-badge-item"><span class="badge-icon">📈</span><span>High-DPI Vector Chart Visuals</span></li>
                <li class="export-badge-item"><span class="badge-icon">🛡️</span><span>Audited Star Schema Telemetry</span></li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    # Dedicated Button Row: Instant Generation & Guaranteed Direct Download
    export_cycle = st.session_state.get('export_cycle', 0)
    b1, b2 = st.columns(2)
    with b1:
        gen_excel_clicked = st.button("⚡ Generate Excel", key=f"btn_trigger_gen_excel_{export_cycle}", type="primary", width="stretch")
    with b2:
        gen_pdf_clicked = st.button("⚡ Generate PDF", key=f"btn_trigger_gen_pdf_{export_cycle}", type="primary", width="stretch")

    feedback_slot = st.empty()

    if gen_excel_clicked:
        loading_slot = st.empty()
        loading_slot.markdown(render_export_loading_card("Excel", is_light), unsafe_allow_html=True)
        try:
            # Check precached background report first (instant 0s)
            precached = get_precached_report("excel") if is_full_slice else None
            if precached is not None:
                file_bytes = precached
            else:
                file_bytes = generate_excel_report(df)

            file_name = f"sales_dashboard_excel_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.xlsx"
            mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

            loading_slot.empty()
            st.toast(f"✅ {file_name} compiled! Ready to download.", icon="🎉")
            with feedback_slot.container():
                st.success(f"🎉 **{file_name}** is ready ({len(file_bytes) / 1024:.1f} KB)! Click below to download:")
                st.download_button(
                    label="📥 Save Excel File (.xlsx)",
                    data=file_bytes,
                    file_name=file_name,
                    mime=mime_type,
                    type="primary",
                    width="stretch",
                    key=f"btn_dl_excel_{export_cycle}"
                )
        except Exception as e:
            loading_slot.empty()
            err_msg = str(e)[:90]
            st.toast(f"❌ Excel export failed: {err_msg}", icon="⚠️")
            with feedback_slot.container():
                st.error(f"⚠️ Failed to generate Excel report: {str(e)}")

    elif gen_pdf_clicked:
        loading_slot = st.empty()
        loading_slot.markdown(render_export_loading_card("PDF", is_light), unsafe_allow_html=True)
        try:
            # Check precached background report first (instant 0s)
            precached = get_precached_report("pdf") if is_full_slice else None
            if precached is not None:
                file_bytes = precached
            else:
                file_bytes = generate_pdf_report(df)

            file_name = f"ecommerce_executive_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"
            mime_type = "application/pdf"

            loading_slot.empty()
            st.toast(f"✅ {file_name} compiled! Ready to download.", icon="🎉")
            with feedback_slot.container():
                st.success(f"🎉 **{file_name}** is ready ({len(file_bytes) / 1024:.1f} KB)! Click below to download:")
                st.download_button(
                    label="📥 Save PDF File (.pdf)",
                    data=file_bytes,
                    file_name=file_name,
                    mime=mime_type,
                    type="primary",
                    width="stretch",
                    key=f"btn_dl_pdf_{export_cycle}"
                )
        except Exception as e:
            loading_slot.empty()
            err_msg = str(e)[:90]
            st.toast(f"❌ PDF export failed: {err_msg}", icon="⚠️")
            with feedback_slot.container():
                st.error(f"⚠️ Failed to generate PDF report: {str(e)}")


# --- Modal Dialog for Logout Confirmation ---
@st.dialog("⚠️ Confirm Sign Out")
def confirm_logout_dialog():
    st.markdown("""
    <p style='color: #64748B; font-size: 0.95rem; margin-bottom: 1.2rem; line-height: 1.5;'>
        Are you sure you want to end your executive session and log out of the E-commerce Analytics Portal?
    </p>
    """, unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Cancel", width="stretch", key="btn_cancel_logout"):
            st.rerun()
    with c2:
        if st.button("Confirm Logout", width="stretch", type="primary", key="btn_confirm_logout"):
            st.session_state.authenticated = False
            st.session_state.logging_in = False
            st.session_state.just_logged_out = True
            st.session_state.doc_view = None
            st.session_state.raw_df = None
            st.session_state.order_df = None
            st.query_params.clear()
            st.rerun()




# --- Deep-Dive Modal Architecture (Split Panes) ---
@st.dialog("🔍 Deep-Dive Analytics Inspection", width="large")
def chart_deep_dive_modal(chart_id: str, df: pd.DataFrame):
    is_light = st.session_state.get("theme", "dark") == "light"
    if is_light:
        st.markdown("""
        <style>
        /* Scoped Deep Dive Modal Styling for Light Theme */
        div[data-testid="stDialog"] > div,
        div[data-testid="stDialog"] [role="dialog"],
        div[data-testid="stDialog"] [role="dialog"] > div,
        div[role="dialog"] {
            background-color: #FFFFFF !important;
            background: #FFFFFF !important;
            color: #0F172A !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 16px !important;
            box-shadow: 0 25px 50px -12px rgba(15, 23, 42, 0.25) !important;
        }
        div[data-testid="stDialog"] h2,
        div[data-testid="stDialog"] [role="dialog"] h2,
        div[data-testid="stDialog"] [role="dialog"] > div:first-child,
        div[data-testid="stDialog"] [role="dialog"] header {
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
            font-family: 'Orbitron', sans-serif !important;
            font-weight: 800 !important;
        }
        div[data-testid="stDialog"] button[aria-label="Close"],
        div[data-testid="stDialog"] button[aria-label="Close"] svg,
        div[data-testid="stDialog"] button[aria-label="Close"] svg path {
            color: #0F172A !important;
            stroke: #0F172A !important;
            fill: none !important;
        }
        div[data-testid="stDialog"] button[aria-label="Close"]:hover {
            background-color: #F1F5F9 !important;
            border-radius: 6px !important;
        }
        div[data-testid="stDialog"] [role="dialog"] p,
        div[data-testid="stDialog"] [role="dialog"] span,
        div[data-testid="stDialog"] [role="dialog"] label,
        div[data-testid="stDialog"] [role="dialog"] div {
            color: #0F172A !important;
        }
        div[data-testid="stDialog"] [data-testid="stRadio"] label,
        div[data-testid="stDialog"] [data-testid="stRadio"] label p,
        div[data-testid="stDialog"] [data-testid="stRadio"] label span {
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
            font-weight: 700 !important;
        }
        div[data-testid="stDialog"] [data-testid="stRadio"] div[role="radiogroup"] > label > div:first-child {
            border-color: #94A3B8 !important;
            background-color: #FFFFFF !important;
        }
        div[data-testid="stDialog"] [data-testid="stRadio"] div[role="radiogroup"] > label[data-checked="true"] > div:first-child {
            border-color: #0284C7 !important;
            background-color: #0284C7 !important;
        }
        div[data-testid="stDialog"] [data-testid="stMultiSelect"] > div,
        div[data-testid="stDialog"] [data-testid="stMultiSelectTagsContainer"] {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 8px !important;
        }
        div[data-testid="stDialog"] [data-tag],
        div[data-testid="stDialog"] span[data-tag] {
            background-color: #F1F5F9 !important;
            border: 1px solid #CBD5E1 !important;
            color: #0F172A !important;
            font-weight: 700 !important;
        }
        div[data-testid="stDialog"] [data-tag] span {
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
            font-weight: 700 !important;
        }
        div[data-testid="stDialog"] .stDownloadButton button {
            background: linear-gradient(135deg, #0284C7 0%, #0369A1 100%) !important;
            background-color: #0284C7 !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
            box-shadow: 0 4px 12px rgba(2, 132, 199, 0.25) !important;
        }
        div[data-testid="stDialog"] .stDownloadButton button:hover {
            background: linear-gradient(135deg, #0369A1 0%, #075985 100%) !important;
        }
        div[data-testid="stDialog"] .stDownloadButton button p,
        div[data-testid="stDialog"] .stDownloadButton button span {
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
        }
        /* Ensure Plotly Text is Dark and Bold in Light Mode */
        div[data-testid="stDialog"] .js-plotly-plot .xtick text,
        div[data-testid="stDialog"] .js-plotly-plot .ytick text,
        div[data-testid="stDialog"] .js-plotly-plot .y2tick text,
        div[data-testid="stDialog"] .js-plotly-plot .legendtext,
        div[data-testid="stDialog"] .js-plotly-plot .g-xtitle text,
        div[data-testid="stDialog"] .js-plotly-plot .g-ytitle text,
        div[data-testid="stDialog"] .js-plotly-plot .g-y2title text {
            fill: #0F172A !important;
            color: #0F172A !important;
            font-weight: 700 !important;
        }
        </style>
        """, unsafe_allow_html=True)

    pt = get_plotly_theme()
    axis_font_color = "#0F172A" if is_light else "#FFFFFF"
    axis_tick_font = dict(family="Inter", size=11, color=axis_font_color, weight="bold")
    legend_font = dict(family="Inter", size=11, color=axis_font_color, weight="bold")

    left_pane, right_pane = st.columns([3, 7])

    controls_title_color = "#0F172A" if is_light else "#00F0FF"
    snapshot_color = "#0F172A" if is_light else "#94A3B8"

    with left_pane:
        st.markdown(f"<h4 style='font-family: Orbitron; font-size: 1rem; color: {controls_title_color}; margin-bottom: 0.5rem; font-weight: 800;'>⚡ Slice Controls</h4>", unsafe_allow_html=True)

        if chart_id == "top_cities":
            city_metric_choice = st.radio(
                "City Metric",
                options=["Realized Revenue (EGP)", "Orders Count (#)", "Realized Units (#)"],
                index=0,
                key="dd_city_metric"
            )
            city_metric_map = {
                "Realized Revenue (EGP)": ("realized_revenue", "Revenue", "EGP ", ",.2f"),
                "Orders Count (#)": ("orders_count", "Orders", "", ","),
                "Realized Units (#)": ("realized_units", "Units", "", ","),
            }
            c_col, c_label, c_prefix, c_fmt = city_metric_map[city_metric_choice]
            all_cities = sorted(df['city'].dropna().unique().tolist()) if (df is not None and not df.empty and 'city' in df.columns) else []
            top_n_choice = st.radio(
                "Top Cities Shown",
                options=[5, 10, 15],
                index=1,
                horizontal=True,
                key="dd_city_top_n"
            )
            selected_cities = st.multiselect(
                "Filter Cities",
                options=all_cities,
                default=all_cities,
                key="dd_city_filter"
            )
            city_slice = df[df['city'].isin(selected_cities)].copy() if (all_cities and selected_cities) else (df.copy() if df is not None else pd.DataFrame())
            if not city_slice.empty:
                city_slice = city_slice.sort_values(c_col, ascending=False).head(top_n_choice)

            st.markdown("<br>", unsafe_allow_html=True)
            st.download_button(
                label="📥 Export Slice (CSV)",
                data=city_slice.to_csv(index=False).encode('utf-8'),
                file_name=f"deep_dive_{chart_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv",
                width="stretch",
                key=f"btn_dl_csv_{chart_id}"
            )

        elif chart_id == "batch_ledger":
            from data import get_pipeline_signal_mtime, get_live_db_watermark, load_incremental_batches, get_pipeline_metadata
            run_id = st.session_state.get("selected_run_id", "store_v1")
            sig = f"{get_pipeline_signal_mtime()}|{get_live_db_watermark(run_id)}"
            b_df = load_incremental_batches(sig, run_id=run_id)
            b_meta = get_pipeline_metadata(sig, run_id=run_id)

            source_filter = st.radio(
                "Pipeline Source",
                options=["All Sources", "Airflow", "Kafka"],
                index=0,
                key="dd_batch_source"
            )
            if b_df is not None and not b_df.empty and 'source_pipeline' in b_df.columns:
                if source_filter == "Kafka":
                    batch_slice = b_df[b_df['source_pipeline'].str.contains('Kafka', case=False, na=False)].copy()
                elif source_filter == "Airflow":
                    batch_slice = b_df[~b_df['source_pipeline'].str.contains('Kafka', case=False, na=False)].copy()
                else:
                    batch_slice = b_df.copy()
            else:
                batch_slice = b_df.copy() if b_df is not None else pd.DataFrame()

            st.markdown("<br>", unsafe_allow_html=True)
            st.download_button(
                label="📥 Export Slice (CSV)",
                data=batch_slice.to_csv(index=False).encode('utf-8'),
                file_name=f"deep_dive_{chart_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv",
                width="stretch",
                key=f"btn_dl_csv_{chart_id}"
            )

        else:
            default_metric_idx = 1 if chart_id in ("order_status", "payment_method") else 0
            metric_radio_label = "Breakdown Metric" if chart_id in ("order_status", "payment_method") else "Primary Metric"
            metric_choice = st.radio(
                metric_radio_label,
                options=["Revenue ($)", "Orders Count (#)", "Units Sold (#)"],
                index=default_metric_idx,
                key=f"dd_metric_{chart_id}"
            )
            metric_map = {
                "Revenue ($)": ("gross_revenue", "Revenue", "$", ",.2f"),
                "Orders Count (#)": ("orders_count", "Orders", "", ","),
                "Units Sold (#)": ("items_sold", "Units", "", ",")
            }
            metric_col, metric_label, metric_prefix, metric_fmt = metric_map[metric_choice]

            cats = sorted(df['category'].dropna().unique().tolist())
            selected_modal_cats = st.multiselect(
                "Filter Categories",
                options=cats,
                default=cats[:min(len(cats), 6)],
                key=f"dd_cats_{chart_id}"
            )

            modal_slice = df[df['category'].isin(selected_modal_cats)] if selected_modal_cats else df

            st.markdown("<br>", unsafe_allow_html=True)
            csv_data = modal_slice.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Export Slice (CSV)",
                data=csv_data,
                file_name=f"deep_dive_{chart_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv",
                width="stretch",
                key=f"btn_dl_csv_{chart_id}"
            )

    with right_pane:
        if chart_id == "daily_trend":
            trend_title_color = "#0F172A" if is_light else "#38BDF8"
            st.markdown(f"<h3 style='font-family: Orbitron; font-size: 1.15rem; color: {trend_title_color}; font-weight: 800;'>📈 Daily {metric_label} Trajectory</h3>", unsafe_allow_html=True)
            daily = modal_slice.groupby(modal_slice['full_date'].dt.floor('D')).agg(
                Revenue=('gross_revenue', 'sum'),
                Orders=('orders_count', 'sum'),
                Units=('items_sold', 'sum')
            ).reset_index()

            line_color = '#0284C7' if is_light else '#00F0FF'
            fill_color = 'rgba(2, 132, 199, 0.12)' if is_light else 'rgba(0, 240, 255, 0.1)'
            sec_color = '#7C3AED' if is_light else '#A855F7'
            sec_label = 'Revenue ($)' if metric_label == 'Orders' else 'Orders'
            sec_col = 'Revenue' if metric_label == 'Orders' else 'Orders'
            sec_prefix = '$' if sec_col == 'Revenue' else ''
            sec_fmt = ',.2f' if sec_col == 'Revenue' else ','

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=daily['full_date'], y=daily[metric_label],
                name=f"{metric_label} ({metric_prefix.strip() or '#'})", mode='lines',
                line=dict(color=line_color, width=3, shape='spline'),
                fill='tozeroy', fillcolor=fill_color,
                hovertemplate=f"<b>%{{x}}</b><br><span style='color:{line_color};'>● {metric_label}:</span> {metric_prefix}%{{y:{metric_fmt}}}<extra></extra>"
            ))
            fig.add_trace(go.Scatter(
                x=daily['full_date'], y=daily[sec_col],
                name=sec_label, mode='lines', yaxis='y2',
                line=dict(color=sec_color, width=2.5, shape='spline'),
                hovertemplate=f"<b>%{{x}}</b><br><span style='color:{sec_color};'>● {sec_col}:</span> {sec_prefix}%{{y:{sec_fmt}}}<extra></extra>"
            ))
            fig.update_layout(
                paper_bgcolor=pt['paper_bgcolor'], plot_bgcolor=pt['plot_bgcolor'],
                font=dict(family='Inter', color=axis_font_color, weight="bold" if is_light else "normal"),
                transition=pt['transition'],
                xaxis=dict(showgrid=True, gridcolor=pt['grid_color'], tickfont=axis_tick_font, automargin=True),
                yaxis=dict(showgrid=True, gridcolor=pt['grid_color'], tickprefix=metric_prefix, title=dict(text=metric_label, font=dict(color=line_color, size=12, family="Inter", weight="bold")), tickfont=axis_tick_font, automargin=True),
                yaxis2=dict(
                    overlaying='y', side='right', showgrid=False, tickprefix=sec_prefix,
                    title=dict(text=sec_col, font=dict(color=sec_color, size=12, family="Inter", weight="bold")),
                    tickfont=dict(color=sec_color, size=11, family="Inter", weight="bold" if is_light else "normal"),
                    automargin=True
                ),
                legend=dict(
                    orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                    font=legend_font,
                    bgcolor="rgba(255, 255, 255, 0.9)" if is_light else "rgba(15, 23, 42, 0.85)",
                    bordercolor="#CBD5E1" if is_light else "rgba(0, 240, 255, 0.2)",
                    borderwidth=1
                ),
                hoverlabel=dict(bgcolor=pt['hover_bg'], bordercolor="rgba(2, 132, 199, 0.5)" if is_light else "rgba(0, 240, 255, 0.5)", font=dict(color=pt['hover_font'])),
                margin=dict(l=95, r=85, t=35, b=65), height=380
            )
            st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False, "staticPlot": False})

            st.markdown(f"<p style='font-size: 0.85rem; color: {snapshot_color}; margin-top: 6px; font-weight: 700;'>Active Slice Snapshot:</p>", unsafe_allow_html=True)
            render_slice_table(daily.tail(15), is_light, height=160)

        elif chart_id == "category_perf":
            cat_title_color = "#0F172A" if is_light else "#7928CA"
            st.markdown(f"<h3 style='font-family: Orbitron; font-size: 1.15rem; color: {cat_title_color}; font-weight: 800;'>🏆 Category Performance & Volume Share ({metric_label})</h3>", unsafe_allow_html=True)
            cat_data = modal_slice.groupby('category').agg(
                Revenue=('gross_revenue', 'sum'),
                Units=('items_sold', 'sum'),
                Orders=('orders_count', 'sum')
            ).sort_values(by=metric_label, ascending=True).reset_index()

            cat_colorscale = [[0, '#0284C7'], [0.5, '#0369A1'], [1, '#0F172A']] if is_light else [[0, '#7928CA'], [0.5, '#00B4D8'], [1, '#00F0FF']]
            fig = go.Figure(go.Bar(
                x=cat_data[metric_label],
                y=cat_data['category'],
                orientation='h',
                marker=dict(
                    color=cat_data[metric_label],
                    colorscale=cat_colorscale,
                    line=dict(color='rgba(2, 132, 199, 0.6)' if is_light else 'rgba(0, 240, 255, 0.4)', width=1)
                ),
                hovertemplate=f"<b>%{{y}}</b><br>{metric_label}: {metric_prefix}%{{x:{metric_fmt}}}<extra></extra>"
            ))
            fig.update_layout(
                paper_bgcolor=pt['paper_bgcolor'], plot_bgcolor=pt['plot_bgcolor'],
                font=dict(family='Inter', color=axis_font_color, weight="bold"),
                transition=pt['transition'],
                xaxis=dict(showgrid=True, gridcolor=pt['grid_color'], tickprefix=metric_prefix, tickfont=axis_tick_font, automargin=True),
                yaxis=dict(showgrid=False, tickfont=axis_tick_font, automargin=True),
                hoverlabel=dict(bgcolor=pt['hover_bg'], bordercolor="rgba(2, 132, 199, 0.5)" if is_light else "rgba(0, 240, 255, 0.5)", font=dict(color=pt['hover_font'])),
                margin=dict(l=195, r=45, t=30, b=60), height=380
            )
            st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False, "staticPlot": False})
            st.markdown(f"<p style='font-size: 0.85rem; color: {snapshot_color}; margin-top: 6px; font-weight: 700;'>Active Slice Snapshot:</p>", unsafe_allow_html=True)
            render_slice_table(cat_data, is_light, height=160)

        elif chart_id == "order_status":
            st_title_color = "#0F172A" if is_light else "#38BDF8"
            st.markdown(f"<h3 style='font-family: Orbitron; font-size: 1.15rem; color: {st_title_color}; font-weight: 800;'>📦 Fulfillment & Cancellation Breakdown ({metric_label})</h3>", unsafe_allow_html=True)
            status_df = modal_slice.groupby('order_status').agg(
                Revenue=('gross_revenue', 'sum'),
                Orders=('orders_count', 'sum'),
                Units=('items_sold', 'sum')
            ).sort_values(by=metric_label, ascending=False).reset_index()
            status_colors = {'Delivered': '#10B981', 'completed': '#10B981', 'Cancelled': '#EF4444', 'cancelled': '#EF4444', 'Returned': '#F59E0B', 'payment_failed': '#F59E0B'}

            fig = go.Figure(go.Pie(
                labels=status_df['order_status'],
                values=status_df[metric_label],
                hole=0.6,
                marker=dict(colors=[status_colors.get(s, '#0284C7' if is_light else '#38BDF8') for s in status_df['order_status']]),
                textinfo='label+percent',
                textfont=dict(color="#0F172A" if is_light else "#FFFFFF", family="Inter", size=12, weight="bold"),
                hovertemplate=f"<b>%{{label}}</b><br>{metric_label}: {metric_prefix}%{{value:{metric_fmt}}} (%{{percent}})<extra></extra>"
            ))
            fig.update_layout(
                paper_bgcolor=pt['paper_bgcolor'], plot_bgcolor=pt['plot_bgcolor'],
                font=dict(family='Inter', color=axis_font_color, weight="bold"),
                transition=pt['transition'],
                legend=dict(
                    orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5,
                    font=legend_font,
                    bgcolor="rgba(255, 255, 255, 0.9)" if is_light else "rgba(15, 23, 42, 0.85)",
                    bordercolor="#CBD5E1" if is_light else "rgba(0, 240, 255, 0.2)",
                    borderwidth=1
                ),
                margin=dict(l=35, r=35, t=25, b=55), height=380
            )
            st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False, "staticPlot": False})
            st.markdown(f"<p style='font-size: 0.85rem; color: {snapshot_color}; margin-top: 6px; font-weight: 700;'>Active Slice Snapshot:</p>", unsafe_allow_html=True)
            render_slice_table(status_df, is_light, height=160)

        elif chart_id == "payment_method":
            pay_title_color = "#0F172A" if is_light else "#EC4899"
            st.markdown(f"<h3 style='font-family: Orbitron; font-size: 1.15rem; color: {pay_title_color}; font-weight: 800;'>💳 Payment Gateway Distribution ({metric_label})</h3>", unsafe_allow_html=True)
            pay_df = modal_slice.groupby('payment_method').agg(
                Revenue=('gross_revenue', 'sum'),
                Orders=('orders_count', 'sum'),
                Units=('items_sold', 'sum')
            ).sort_values(by=metric_label, ascending=False).reset_index()
            pie_palette = ['#0284C7', '#4338CA', '#06B6D4', '#DB2777', '#10B981'] if is_light else ['#00F0FF', '#7928CA', '#38BDF8', '#EC4899', '#10B981']
            fig_pay = go.Figure(go.Pie(
                labels=pay_df['payment_method'],
                values=pay_df[metric_label],
                hole=0.6,
                rotation=90,
                marker=dict(colors=pie_palette),
                textinfo='label+percent',
                textfont=dict(color="#0F172A" if is_light else "#FFFFFF", family="Inter", size=12, weight="bold"),
                hovertemplate=f"<b>%{{label}}</b><br>{metric_label}: {metric_prefix}%{{value:{metric_fmt}}} (%{{percent}})<extra></extra>"
            ))
            fig_pay.update_layout(
                paper_bgcolor=pt['paper_bgcolor'], plot_bgcolor=pt['plot_bgcolor'],
                font=dict(family='Inter', color=axis_font_color, weight="bold"),
                transition=pt['transition'],
                legend=dict(
                    orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5,
                    font=legend_font,
                    bgcolor="rgba(255, 255, 255, 0.9)" if is_light else "rgba(15, 23, 42, 0.85)",
                    bordercolor="#CBD5E1" if is_light else "rgba(0, 240, 255, 0.2)",
                    borderwidth=1
                ),
                margin=dict(l=35, r=35, t=25, b=55), height=380
            )
            st.plotly_chart(fig_pay, width="stretch", theme=None, config={"displayModeBar": False, "staticPlot": False})
            st.markdown(f"<p style='font-size: 0.85rem; color: {snapshot_color}; margin-top: 6px; font-weight: 700;'>Active Slice Snapshot:</p>", unsafe_allow_html=True)
            render_slice_table(pay_df, is_light, height=160)

        elif chart_id == "day_of_week":
            dow_title_color = "#0F172A" if is_light else "#00F0FF"
            st.markdown(f"<h3 style='font-family: Orbitron; font-size: 1.15rem; color: {dow_title_color}; font-weight: 800;'>📅 Day-of-Week Purchasing Velocity ({metric_label})</h3>", unsafe_allow_html=True)
            days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            dow_df = modal_slice.groupby('day_name').agg(
                Revenue=('gross_revenue', 'sum'),
                Orders=('orders_count', 'sum'),
                Units=('items_sold', 'sum')
            ).reindex(days_order).fillna(0).reset_index()
            dow_df = dow_df.rename(columns={'day_name': 'Day'})

            max_val = dow_df[metric_label].max()
            peak_c = '#0284C7' if is_light else '#00F0FF'
            muted_c = '#CBD5E1' if is_light else 'rgba(0, 240, 255, 0.35)'
            colors_list = [peak_c if r == max_val else muted_c for r in dow_df[metric_label]]

            fig = go.Figure(go.Bar(
                x=dow_df['Day'], y=dow_df[metric_label],
                marker=dict(color=colors_list, line=dict(color=peak_c, width=1)),
                hovertemplate=f"<b>%{{x}}</b><br>{metric_label}: {metric_prefix}%{{y:{metric_fmt}}}<extra></extra>"
            ))
            fig.update_layout(
                paper_bgcolor=pt['paper_bgcolor'], plot_bgcolor=pt['plot_bgcolor'],
                font=dict(family='Inter', color=axis_font_color, weight="bold"),
                transition=pt['transition'],
                xaxis=dict(showgrid=False, title=dict(text="Day of Week", font=dict(color=axis_font_color, family="Inter", size=12, weight="bold"), standoff=22), tickfont=axis_tick_font, automargin=True),
                yaxis=dict(showgrid=True, gridcolor=pt['grid_color'], tickprefix=metric_prefix, title=dict(text=metric_choice, font=dict(color=axis_font_color, family="Inter", size=12, weight="bold"), standoff=16), tickfont=axis_tick_font, automargin=True),
                hoverlabel=dict(bgcolor=pt['hover_bg'], font=dict(color=pt['hover_font'])),
                margin=dict(l=85, r=35, t=30, b=65), height=380
            )
            st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False, "staticPlot": False})
            st.markdown(f"<p style='font-size: 0.85rem; color: {snapshot_color}; margin-top: 6px; font-weight: 700;'>Active Slice Snapshot:</p>", unsafe_allow_html=True)
            render_slice_table(dow_df, is_light, height=160)

        elif chart_id == "top_cities":
            city_title_color = "#0F172A" if is_light else "#38BDF8"
            st.markdown(f"<h3 style='font-family: Orbitron; font-size: 1.15rem; color: {city_title_color}; font-weight: 800;'>🌍 Top Cities by {c_label} (DimLocation)</h3>", unsafe_allow_html=True)
            if not city_slice.empty:
                plot_cities = city_slice.sort_values(c_col, ascending=True)
                city_colorscale = [[0, '#0284C7'], [0.5, '#0369A1'], [1, '#0F172A']] if is_light else [[0, '#0EA5E9'], [0.5, '#38BDF8'], [1, '#00F0FF']]
                fig_city = go.Figure(go.Bar(
                    x=plot_cities[c_col],
                    y=plot_cities['city'],
                    orientation='h',
                    marker=dict(
                        color=plot_cities[c_col],
                        colorscale=city_colorscale,
                        line=dict(color='rgba(2, 132, 199, 0.6)' if is_light else 'rgba(0, 240, 255, 0.45)', width=1)
                    ),
                    hovertemplate=f"<b>%{{y}}</b><br>{c_label}: {c_prefix}%{{x:{c_fmt}}}<extra></extra>"
                ))
                fig_city.update_layout(
                    paper_bgcolor=pt['paper_bgcolor'], plot_bgcolor=pt['plot_bgcolor'],
                    font=dict(family='Inter', color=axis_font_color, weight="bold"),
                    transition=pt['transition'],
                    xaxis=dict(showgrid=True, gridcolor=pt['grid_color'], tickprefix=c_prefix, tickfont=axis_tick_font, automargin=True),
                    yaxis=dict(showgrid=False, tickfont=axis_tick_font, automargin=True),
                    hoverlabel=dict(bgcolor=pt['hover_bg'], bordercolor="rgba(2, 132, 199, 0.5)" if is_light else "rgba(0, 240, 255, 0.5)", font=dict(color=pt['hover_font'])),
                    margin=dict(l=140, r=35, t=25, b=55), height=380
                )
                st.plotly_chart(fig_city, width="stretch", theme=None, config={"displayModeBar": False, "staticPlot": False})
                st.markdown(f"<p style='font-size: 0.85rem; color: {snapshot_color}; margin-top: 6px; font-weight: 700;'>Active Slice Snapshot:</p>", unsafe_allow_html=True)
                render_slice_table(city_slice, is_light, height=160)
            else:
                st.info("No city records match the current selection.")

        elif chart_id == "batch_ledger":
            title_col = "#0F172A" if is_light else "#00F0FF"
            st.markdown(f"<h3 style='font-family: Orbitron; font-size: 1.15rem; color: {title_col}; font-weight: 800;'>⚡ Airflow & Kafka Incremental Batch Ledger</h3>", unsafe_allow_html=True)

            total_b = len(batch_slice) if batch_slice is not None else 0
            kafka_b = int(batch_slice['source_pipeline'].str.contains('Kafka', case=False, na=False).sum()) if (batch_slice is not None and not batch_slice.empty and 'source_pipeline' in batch_slice.columns) else 0
            airflow_b = total_b - kafka_b

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Warehouse Status", b_meta.get("status", "ACTIVE"))
            c2.metric("Total Fact Rows", f"{b_meta.get('records_processed', 0):,}")
            c3.metric("Airflow Batches", f"{airflow_b:,}")
            c4.metric("Kafka Stream Batches", f"{kafka_b:,}")

            if batch_slice is not None and not batch_slice.empty:
                st.markdown(f"<p style='font-size: 0.85rem; color: {snapshot_color}; margin-top: 8px; font-weight: 700;'>Committed Batches ({source_filter}):</p>", unsafe_allow_html=True)
                render_slice_table(batch_slice, is_light, height=300)
            else:
                st.info("No incremental batches match the selected pipeline source.")


