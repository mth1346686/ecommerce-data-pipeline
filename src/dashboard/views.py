from datetime import datetime, timedelta, date
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from styles import apply_custom_styles
from data import (
    ensure_warehouse_populated,
    get_pipeline_signal_mtime,
    get_live_db_watermark,
    load_aggregated_data,
    load_order_shipping_summary,
    load_location_summary,
    load_incremental_batches,
    get_available_run_ids,
    get_pipeline_metadata,
    format_time_ago,
)
from exports import trigger_background_report_precache
from components import format_compact_number, get_plotly_theme, generate_fast_svg_sparkline, render_kpi_card_html, render_slice_table
from modals import export_report_modal, confirm_logout_dialog, chart_deep_dive_modal

# --- ZERO-WASTE SIGNAL WATCHER (Checks file mtime + 1-row DB watermark every 5s for Local & Streamlit Cloud) ---
@st.fragment(run_every=5)
def watch_pipeline_signal():
    run_id = st.session_state.get("selected_run_id", "store_v1")
    current_sig = f"{get_pipeline_signal_mtime()}|{get_live_db_watermark(run_id)}"
    last_sig = st.session_state.get("last_signal_mtime")

    if last_sig is None:
        st.session_state.last_signal_mtime = current_sig
        return

    if current_sig != last_sig:
        st.session_state.last_signal_mtime = current_sig
        from data import ensure_dashboard_summary_tables
        ensure_dashboard_summary_tables(run_id=run_id, force=False)
        st.session_state.raw_df = load_aggregated_data(current_sig, run_id=run_id)
        st.session_state.order_df = load_order_shipping_summary(current_sig, run_id=run_id)
        # Expand "All Time" date range automatically so newly arrived incremental dates are immediately visible
        if st.session_state.get("date_preset", "All Time") == "All Time":
            st.session_state.selected_dates = None
            st.session_state.date_widget_version = st.session_state.get("date_widget_version", 0) + 1
        st.toast("🚀 Live Sync: New Airflow / Kafka batch detected & loaded!", icon="⚡")
        st.rerun(scope="app")


# --- ISOLATED DASHBOARD FRAGMENTS (ZERO-LATENCY SUB-TREE UPDATES) ---
@st.fragment
def render_metrics_cards(filtered_df: pd.DataFrame, order_filtered_df: pd.DataFrame, daily_spark: pd.DataFrame, spark_accent: str):
    curr_rev = filtered_df['gross_revenue'].sum()
    curr_items = filtered_df['items_sold'].sum()
    curr_discount = filtered_df['total_discount'].sum() if 'total_discount' in filtered_df.columns else 0.0

    # Use order-grain summary to avoid category fan-out on orders & shipping
    if order_filtered_df is not None and not order_filtered_df.empty:
        curr_orders = int(order_filtered_df['orders_count'].sum())
        completed_orders = int(order_filtered_df[order_filtered_df['order_status'] == 'completed']['orders_count'].sum())
        churn_orders = int(order_filtered_df[order_filtered_df['order_status'].isin(['cancelled', 'payment_failed'])]['orders_count'].sum())
        curr_shipping = float(order_filtered_df['total_shipping'].sum())
    else:
        curr_orders = int(filtered_df['orders_count'].sum())
        completed_orders = int(filtered_df[filtered_df['order_status'] == 'completed']['orders_count'].sum())
        churn_orders = int(filtered_df[filtered_df['order_status'].isin(['cancelled', 'payment_failed'])]['orders_count'].sum())
        curr_shipping = 0.0

    curr_aov = (curr_rev / completed_orders) if completed_orders > 0 else 0.0
    fulfill_rate = (completed_orders / curr_orders * 100) if curr_orders > 0 else 0.0
    churn_rate = (churn_orders / curr_orders * 100) if curr_orders > 0 else 0.0
    items_per_order = (curr_items / curr_orders) if curr_orders > 0 else 0.0

    spark_rev = daily_spark['rev'].tail(14).tolist()
    spark_orders = daily_spark['orders'].tail(14).tolist()
    spark_items = daily_spark['items'].tail(14).tolist()
    spark_aov = (daily_spark['rev'] / daily_spark['orders'].replace(0, 1)).tail(14).tolist()
    spark_fulfill = daily_spark['fulfill_rate'].tail(14).tolist()
    spark_churn = daily_spark['churn_rate'].tail(14).tolist()
    spark_shipping = daily_spark['shipping'].tail(14).tolist()
    spark_discount = daily_spark['discount'].tail(14).tolist()

    is_light = st.session_state.get("theme", "dark") == "light"
    c_rev = "#0284C7" if is_light else spark_accent
    c_orders = "#0369A1" if is_light else "#38BDF8"
    c_items = "#7C3AED" if is_light else "#A855F7"
    c_aov = "#0284C7" if is_light else spark_accent
    c_fulfill = "#059669" if is_light else "#10B981"
    c_churn = "#DC2626" if is_light else "#EF4444"
    c_shipping = "#D97706" if is_light else "#F59E0B"
    c_ipo = "#2563EB" if is_light else "#38BDF8"

    # --- UNIFIED STRICTLY EQUAL METRIC CARDS (ROW 1: FINANCIAL) ---
    kpi_r1_c1, kpi_r1_c2, kpi_r1_c3, kpi_r1_c4 = st.columns(4)
    with kpi_r1_c1:
        st.markdown(render_kpi_card_html("Realized Item Revenue", "💰", format_compact_number(curr_rev, is_currency=True), "Completed orders", "up", "EGP Net", spark_rev, c_rev), unsafe_allow_html=True)
    with kpi_r1_c2:
        st.markdown(render_kpi_card_html("Total Store Orders", "📦", format_compact_number(curr_orders), f"{format_compact_number(completed_orders)} completed", "up", "Order grain", spark_orders, c_orders), unsafe_allow_html=True)
    with kpi_r1_c3:
        st.markdown(render_kpi_card_html("Units Ordered", "🏷️", format_compact_number(curr_items), f"{items_per_order:.1f} items/order", "up", "Line items", spark_items, c_items), unsafe_allow_html=True)
    with kpi_r1_c4:
        st.markdown(render_kpi_card_html("Average Order Value", "💳", f"EGP {curr_aov:,.0f}", "Per completed order", "up", "Realized AOV", spark_aov, c_aov), unsafe_allow_html=True)

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # --- UNIFIED STRICTLY EQUAL METRIC CARDS (ROW 2: OPERATIONAL & DISCOUNTS) ---
    kpi_r2_c1, kpi_r2_c2, kpi_r2_c3, kpi_r2_c4 = st.columns(4)
    with kpi_r2_c1:
        st.markdown(render_kpi_card_html("Order Completion Rate", "🚀", f"{fulfill_rate:.1f}%", "Completed status", "up", "Fulfillment", spark_fulfill, c_fulfill), unsafe_allow_html=True)
    with kpi_r2_c2:
        st.markdown(render_kpi_card_html("Cancel & Failed Rate", "⚠️", f"{churn_rate:.1f}%", "Cancelled + Failed", "down", "Non-realized", spark_churn, c_churn), unsafe_allow_html=True)
    with kpi_r2_c3:
        st.markdown(render_kpi_card_html("Shipping Collected", "🚚", format_compact_number(curr_shipping, is_currency=True), "Order-grain sum", "up", "Logistics EGP", spark_shipping, c_shipping), unsafe_allow_html=True)
    with kpi_r2_c4:
        st.markdown(render_kpi_card_html("Total Discount Savings", "🎟️", format_compact_number(curr_discount, is_currency=True), "0%–15% promos", "neutral", "Line discounts", spark_discount, c_ipo), unsafe_allow_html=True)

    st.markdown("<div style='height: 22px;'></div>", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def compute_chart_aggregations(
    signal_mtime: float,
    run_id: str,
    start_d: str,
    end_d: str,
    cats: tuple,
    statuses: tuple,
    payments: tuple,
    _filtered_df: pd.DataFrame,
):
    """A2: Cache chart-level groupby aggregations so button clicks never recompute 43K rows."""
    daily_agg = _filtered_df.groupby(_filtered_df['full_date'].dt.floor('D')).agg(
        Revenue=('gross_revenue', 'sum'),
        Orders=('orders_count', 'sum')
    ).reset_index()
    status_counts = _filtered_df.groupby('order_status')['orders_count'].sum().reset_index()
    cat_agg = _filtered_df.groupby('category').agg(
        revenue=('gross_revenue', 'sum'),
        units=('items_sold', 'sum')
    ).sort_values(by='revenue', ascending=True).tail(8).reset_index()
    pay_agg = _filtered_df.groupby('payment_method')['orders_count'].sum().reset_index()
    days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    dow_agg = _filtered_df.groupby('day_name')['gross_revenue'].sum().reindex(days_order).fillna(0.0).reset_index()
    dow_agg.columns = ['Day', 'Revenue']
    return daily_agg, status_counts, cat_agg, pay_agg, dow_agg


@st.fragment
def render_charts_grid(filtered_df: pd.DataFrame, spark_accent: str, plotly_theme: dict):
    is_light = st.session_state.get("theme", "dark") == "light"
    axis_font_color = "#0F172A" if is_light else "#FFFFFF"
    axis_tick_font = dict(family="Inter", size=11, color=axis_font_color, weight="bold")
    legend_font = dict(family="Inter", size=11, color=axis_font_color, weight="bold")

    run_id = st.session_state.get("selected_run_id", "store_v1")
    signal_mtime = f"{get_pipeline_signal_mtime()}|{get_live_db_watermark(run_id)}"
    s_d, e_d = st.session_state.selected_dates
    daily_agg, status_counts, cat_agg, pay_agg, dow_agg = compute_chart_aggregations(
        signal_mtime,
        run_id,
        str(min(s_d, e_d)),
        str(max(s_d, e_d)),
        tuple(st.session_state.selected_categories or ()),
        tuple(st.session_state.selected_statuses or ()),
        tuple(st.session_state.selected_payments or ()),
        filtered_df,
    )

    # --- ASYMMETRICAL CHART GRID (ROW 1: DUAL-AXIS TREND + ORDER STATUS) ---
    grid_r1_c1, grid_r1_c2 = st.columns([7.8, 4.2])

    with grid_r1_c1:
        with st.container(border=True):
            h_col, b_col = st.columns([7.2, 4.8])
            with h_col:
                st.markdown("<p class='chart-card-title'>📈 Daily Dual-Axis Sales & Orders Trajectory</p>", unsafe_allow_html=True)
            with b_col:
                st.markdown("<div class='chart-deepdive-btn'>", unsafe_allow_html=True)
                if st.button("🔍 Deep Dive", key="btn_deep_trend", help="Deep Dive Daily Trend", width="stretch"):
                    chart_deep_dive_modal("daily_trend", filtered_df)
                st.markdown("</div>", unsafe_allow_html=True)

            # Cached daily_agg used directly from compute_chart_aggregations
            rev_max = float(daily_agg['Revenue'].max()) if not daily_agg.empty else 1.0
            ord_max = float(daily_agg['Orders'].max()) if not daily_agg.empty else 1.0
            rev_p95 = float(daily_agg['Revenue'].quantile(0.95)) if len(daily_agg) >= 10 else rev_max
            ord_p95 = float(daily_agg['Orders'].quantile(0.95)) if len(daily_agg) >= 10 else ord_max
            has_spike = len(daily_agg) >= 10 and rev_p95 > 0 and rev_max > rev_p95 * 2.5

            if has_spike:
                y1_top = max(rev_p95 * 1.45, 1.0)
                y2_top = max(ord_p95 * 1.45, 1.0)
            else:
                y1_top = rev_max * 1.15
                y2_top = ord_max * 1.20

            fig_dual = go.Figure()
            fig_dual.add_trace(go.Scatter(
                x=daily_agg['full_date'], y=daily_agg['Revenue'],
                name='Revenue (EGP)', mode='lines',
                line=dict(color=spark_accent, width=2.8, shape='spline'),
                fill='tozeroy', fillcolor=f"rgba({int(spark_accent[1:3],16)}, {int(spark_accent[3:5],16)}, {int(spark_accent[5:7],16)}, 0.12)",
                hovertemplate="<b>%{x}</b><br><span style='color:" + spark_accent + ";'>● Revenue:</span> EGP %{y:,.2f}<extra></extra>"
            ))
            fig_dual.add_trace(go.Scatter(
                x=daily_agg['full_date'], y=daily_agg['Orders'],
                name='Orders (#)', mode='lines', yaxis='y2',
                line=dict(color='#7C3AED' if is_light else '#A855F7', width=2.2, shape='spline'),
                hovertemplate="<b>%{x}</b><br><span style='color:#A855F7;'>● Orders:</span> %{y:,}<extra></extra>"
            ))
            fig_dual.update_layout(
                paper_bgcolor=plotly_theme['paper_bgcolor'], plot_bgcolor=plotly_theme['plot_bgcolor'],
                font=plotly_theme['font'], transition=plotly_theme['transition'],
                xaxis=dict(showgrid=True, gridcolor=plotly_theme['gridcolor'], title=None, tickfont=axis_tick_font, automargin=True),
                yaxis=dict(showgrid=True, gridcolor=plotly_theme['gridcolor'], tickprefix="EGP ", range=[0, y1_top], title=None, tickfont=axis_tick_font, automargin=True),
                yaxis2=dict(overlaying='y', side='right', showgrid=False, range=[0, y2_top], title=dict(text="Orders", font=dict(color="#7C3AED" if is_light else "#A855F7", family="Inter", size=11, weight="bold")), tickfont=dict(color="#7C3AED" if is_light else "#A855F7", family="Inter", size=11, weight="bold"), automargin=True),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=legend_font),
                hoverlabel=plotly_theme['hoverlabel'],
                margin=dict(l=95, r=85, t=35, b=65), height=330
            )
            st.plotly_chart(fig_dual, width="stretch", theme=None, config={'displayModeBar': False, 'responsive': True})

    with grid_r1_c2:
        with st.container(border=True):
            h_col, b_col = st.columns([5.0, 7.0])
            with h_col:
                st.markdown("<p class='chart-card-title'>📦 Order Status</p>", unsafe_allow_html=True)
            with b_col:
                st.markdown("<div class='chart-deepdive-btn'>", unsafe_allow_html=True)
                if st.button("🔍 Deep Dive", key="btn_deep_status", help="Deep Dive Order Status", width="stretch"):
                    chart_deep_dive_modal("order_status", filtered_df)
                st.markdown("</div>", unsafe_allow_html=True)

            # Cached status_counts used directly from compute_chart_aggregations
            status_colors = {'completed': '#10B981', 'cancelled': '#EF4444', 'payment_failed': '#F59E0B'}
            slice_border = "#FFFFFF" if is_light else "#0F172A"

            fig_status = go.Figure(go.Pie(
                labels=status_counts['order_status'],
                values=status_counts['orders_count'],
                hole=0.60,
                rotation=90,
                pull=[0.02] * len(status_counts),
                marker=dict(
                    colors=[status_colors.get(s, '#38BDF8') for s in status_counts['order_status']],
                    line=dict(color=slice_border, width=2),
                ),
                textinfo='percent',
                textposition='inside',
                insidetextorientation='horizontal',
                textfont=dict(color="#FFFFFF", family="Inter", size=12, weight="bold"),
                hovertemplate="<b>%{label}</b><br>Orders: %{value:,} (%{percent})<extra></extra>"
            ))
            fig_status.update_layout(
                paper_bgcolor=plotly_theme['paper_bgcolor'], plot_bgcolor=plotly_theme['plot_bgcolor'],
                font=plotly_theme['font'], transition=plotly_theme['transition'],
                legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5, font=legend_font),
                hoverlabel=plotly_theme['hoverlabel'],
                margin=dict(l=20, r=20, t=20, b=65), height=330
            )
            st.plotly_chart(fig_status, width="stretch", theme=None, config={'displayModeBar': False, 'responsive': True})

    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)

    # --- ASYMMETRICAL CHART GRID (ROW 2: CATEGORY PERFORMANCE + PAYMENT METHODS) ---
    grid_r2_c1, grid_r2_c2 = st.columns([7.8, 4.2])

    with grid_r2_c1:
        with st.container(border=True):
            h_col, b_col = st.columns([7.2, 4.8])
            with h_col:
                st.markdown("<p class='chart-card-title'>🏆 Category Performance & Volume Share</p>", unsafe_allow_html=True)
            with b_col:
                st.markdown("<div class='chart-deepdive-btn'>", unsafe_allow_html=True)
                if st.button("🔍 Deep Dive", key="btn_deep_cat", help="Deep Dive Categories", width="stretch"):
                    chart_deep_dive_modal("category_perf", filtered_df)
                st.markdown("</div>", unsafe_allow_html=True)

            # Cached cat_agg used directly from compute_chart_aggregations

            cat_colorscale = [[0, '#0284C7'], [0.5, '#0369A1'], [1, '#0F172A']] if is_light else [[0, '#7928CA'], [0.5, '#00B4D8'], [1, '#00F0FF']]

            fig_cat = go.Figure(go.Bar(
                x=cat_agg['revenue'],
                y=cat_agg['category'],
                orientation='h',
                marker=dict(
                    color=cat_agg['units'],
                    colorscale=cat_colorscale,
                    line=dict(color=spark_accent, width=1),
                    colorbar=dict(title=dict(text="Units", font=dict(color=axis_font_color, family="Inter", weight="bold")), tickfont=axis_tick_font, thickness=12)
                ),
                hovertemplate="<b>%{y}</b><br>Revenue: EGP %{x:,.2f}<br>Units: %{marker.color:,}<extra></extra>"
            ))
            fig_cat.update_layout(
                paper_bgcolor=plotly_theme['paper_bgcolor'], plot_bgcolor=plotly_theme['plot_bgcolor'],
                font=plotly_theme['font'], transition=plotly_theme['transition'],
                xaxis=dict(showgrid=True, gridcolor=plotly_theme['gridcolor'], tickprefix="EGP ", title=None, tickfont=axis_tick_font, automargin=True),
                yaxis=dict(showgrid=False, title=None, tickfont=dict(color="#0F172A" if is_light else "#FFFFFF", size=11, family="Inter", weight="bold"), automargin=True),
                hoverlabel=plotly_theme['hoverlabel'],
                margin=dict(l=195, r=45, t=30, b=60), height=330
            )
            st.plotly_chart(fig_cat, width="stretch", theme=None, config={'displayModeBar': False, 'responsive': True})

    with grid_r2_c2:
        with st.container(border=True):
            h_col, b_col = st.columns([5.0, 7.0])
            with h_col:
                st.markdown("<p class='chart-card-title'>💳 Payment Gateways</p>", unsafe_allow_html=True)
            with b_col:
                st.markdown("<div class='chart-deepdive-btn'>", unsafe_allow_html=True)
                if st.button("🔍 Deep Dive", key="btn_deep_pay", help="Deep Dive Payment Gateways", width="stretch"):
                    chart_deep_dive_modal("payment_method", filtered_df)
                st.markdown("</div>", unsafe_allow_html=True)

            # Cached pay_agg used directly from compute_chart_aggregations

            pay_colors = ['#0284C7', '#7C3AED', '#059669', '#D97706', '#DC2626'] if is_light else ['#00F0FF', '#A855F7', '#10B981', '#F59E0B', '#F43F5E']
            slice_border = "#FFFFFF" if is_light else "#0F172A"

            fig_pay = go.Figure(go.Pie(
                labels=pay_agg['payment_method'],
                values=pay_agg['orders_count'],
                hole=0.60,
                rotation=90,
                pull=[0.02] * len(pay_agg),
                marker=dict(colors=pay_colors[:len(pay_agg)], line=dict(color=slice_border, width=2)),
                textinfo='percent',
                textposition='inside',
                insidetextorientation='horizontal',
                textfont=dict(color="#FFFFFF", family="Inter", size=12, weight="bold"),
                hovertemplate="<b>%{label}</b><br>Transactions: %{value:,} (%{percent})<extra></extra>"
            ))
            fig_pay.update_layout(
                paper_bgcolor=plotly_theme['paper_bgcolor'], plot_bgcolor=plotly_theme['plot_bgcolor'],
                font=plotly_theme['font'], transition=plotly_theme['transition'],
                legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5, font=legend_font),
                hoverlabel=plotly_theme['hoverlabel'],
                margin=dict(l=20, r=20, t=20, b=65), height=330
            )
            st.plotly_chart(fig_pay, width="stretch", theme=None, config={'displayModeBar': False, 'responsive': True})

    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)

    # --- ROW 3: DAY-OF-WEEK PURCHASING ACTIVITY (FULL-WIDTH CONTAINER) ---
    with st.container(border=True):
        h_col, b_col = st.columns([8.0, 4.0])
        with h_col:
            st.markdown("<p class='chart-card-title'>📅 Day-of-Week Purchasing Velocity & Peak Activity</p>", unsafe_allow_html=True)
        with b_col:
            st.markdown("<div class='chart-deepdive-btn'>", unsafe_allow_html=True)
            if st.button("🔍 Deep Dive", key="btn_deep_dow", help="Deep Dive Day-of-Week", width="stretch"):
                chart_deep_dive_modal("day_of_week", filtered_df)
            st.markdown("</div>", unsafe_allow_html=True)

        # Cached dow_agg used directly from compute_chart_aggregations

        peak_rev = dow_agg['Revenue'].max()
        if is_light:
            dow_colors = ["#0284C7" if r == peak_rev else "#CBD5E1" for r in dow_agg['Revenue']]
        else:
            dow_colors = [spark_accent if r == peak_rev else (f"rgba({int(spark_accent[1:3],16)}, {int(spark_accent[3:5],16)}, {int(spark_accent[5:7],16)}, 0.35)") for r in dow_agg['Revenue']]

        fig_dow = go.Figure(go.Bar(
            x=dow_agg['Day'], y=dow_agg['Revenue'],
            marker=dict(color=dow_colors, line=dict(color=spark_accent, width=1)),
            hovertemplate="<b>%{x}</b><br>Revenue: EGP %{y:,.2f}<extra></extra>"
        ))
        dow_max = float(dow_agg['Revenue'].max()) if not dow_agg.empty else 1.0
        fig_dow.update_layout(
            paper_bgcolor=plotly_theme['paper_bgcolor'], plot_bgcolor=plotly_theme['plot_bgcolor'],
            font=plotly_theme['font'], transition=plotly_theme['transition'],
            xaxis=dict(showgrid=False, title=dict(text="Day of Week", font=dict(color=axis_font_color, family="Inter", size=12, weight="bold"), standoff=22), tickfont=dict(color="#0F172A" if is_light else "#FFFFFF", size=11, family="Inter", weight="bold"), automargin=True),
            yaxis=dict(showgrid=True, gridcolor=plotly_theme['gridcolor'], tickprefix="EGP ", range=[0, dow_max * 1.15], title=dict(text="Realized Revenue (EGP)", font=dict(color=axis_font_color, family="Inter", size=12, weight="bold"), standoff=16), tickfont=axis_tick_font, automargin=True),
            hoverlabel=plotly_theme['hoverlabel'],
            margin=dict(l=95, r=35, t=30, b=65), height=280
        )
        st.plotly_chart(fig_dow, width="stretch", theme=None, config={'displayModeBar': False, 'responsive': True})

    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)

    # --- ROW 4: TOP CITIES (dim_location) & COMPACT INCREMENTAL BATCH LEDGER ---
    run_id = st.session_state.get("selected_run_id", "store_v1")
    signal_mtime = f"{get_pipeline_signal_mtime()}|{get_live_db_watermark(run_id)}"
    s_d, e_d = st.session_state.selected_dates
    loc_df = load_location_summary(
        signal_mtime,
        run_id=run_id,
        start_date=str(min(s_d, e_d)),
        end_date=str(max(s_d, e_d)),
        categories=tuple(st.session_state.selected_categories or ()),
        statuses=tuple(st.session_state.selected_statuses or ()),
        payments=tuple(st.session_state.selected_payments or ()),
    )
    batch_df = load_incremental_batches(signal_mtime, run_id=run_id)
    meta = get_pipeline_metadata(signal_mtime, run_id=run_id)

    geo_col, batch_col = st.columns([1.2, 1.0])
    with geo_col:
        with st.container(border=True):
            gh_col, gb_col = st.columns([6.8, 5.2])
            with gh_col:
                st.markdown("<p class='chart-card-title'>🌍 Top Cities by Realized Revenue (DimLocation)</p>", unsafe_allow_html=True)
            with gb_col:
                st.markdown("<div class='chart-deepdive-btn'>", unsafe_allow_html=True)
                if st.button("🔍 Deep Dive", key="btn_deep_top_cities", help="Deep Dive Top Cities by Realized Revenue", width="stretch"):
                    chart_deep_dive_modal("top_cities", loc_df if loc_df is not None else pd.DataFrame())
                st.markdown("</div>", unsafe_allow_html=True)
            if loc_df is not None and not loc_df.empty:
                top_cities = loc_df.head(10).sort_values("realized_revenue", ascending=True)
                fig_loc = go.Figure(go.Bar(
                    x=top_cities["realized_revenue"],
                    y=top_cities["city"],
                    orientation="h",
                    marker=dict(color=spark_accent, opacity=0.88),
                    hovertemplate="<b>%{y}</b><br>Revenue: EGP %{x:,.2f}<extra></extra>",
                ))
                fig_loc.update_layout(
                    paper_bgcolor=plotly_theme['paper_bgcolor'], plot_bgcolor=plotly_theme['plot_bgcolor'],
                    font=plotly_theme['font'], transition=plotly_theme['transition'],
                    xaxis=dict(showgrid=True, gridcolor=plotly_theme['gridcolor'], tickprefix="EGP ", tickfont=axis_tick_font),
                    yaxis=dict(showgrid=False, tickfont=axis_tick_font, automargin=True),
                    hoverlabel=plotly_theme['hoverlabel'],
                    margin=dict(l=20, r=20, t=15, b=35), height=300,
                )
                st.plotly_chart(fig_loc, width="stretch", theme=None, config={'displayModeBar': False, 'responsive': True})
            else:
                st.info("No city records match the current filter selection.")

    with batch_col:
        with st.container(border=True):
            bh_col, bb_col = st.columns([6.8, 5.2])
            with bh_col:
                st.markdown("<p class='chart-card-title'>⚡ Airflow &amp; Kafka Incremental Batch Ledger</p>", unsafe_allow_html=True)
            with bb_col:
                st.markdown("<div class='chart-deepdive-btn'>", unsafe_allow_html=True)
                if st.button("🔍 Deep Dive", key="btn_deep_batch_ledger", help="Deep Dive Incremental Batch Ledger", width="stretch"):
                    chart_deep_dive_modal("batch_ledger", filtered_df)
                st.markdown("</div>", unsafe_allow_html=True)
            card_bg = "#F8FAFC" if is_light else "rgba(15, 23, 42, 0.72)"
            card_bd = "#CBD5E1" if is_light else "rgba(0, 240, 255, 0.22)"
            lbl_col = "#475569" if is_light else "#94A3B8"
            val_col = "#0F172A" if is_light else "#F8FAFC"
            st.markdown(f"""
            <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(110px, 1fr)); gap:8px; margin-bottom:12px; width:100%; box-sizing:border-box;">
              <div style="padding:10px; border-radius:10px; background:{card_bg}; border:1px solid {card_bd}; min-width:0; overflow:hidden;">
                <div style="font-size:10.5px; font-weight:700; color:{lbl_col}; text-transform:uppercase; line-height:1.25;">Warehouse Status</div>
                <div style="font-size:13.5px; font-weight:800; color:#10B981; margin-top:4px; word-break:break-word;">● {meta.get('status', 'ACTIVE')}</div>
              </div>
              <div style="padding:10px; border-radius:10px; background:{card_bg}; border:1px solid {card_bd}; min-width:0; overflow:hidden;">
                <div style="font-size:10.5px; font-weight:700; color:{lbl_col}; text-transform:uppercase; line-height:1.25;">Fact Rows</div>
                <div style="font-size:14.5px; font-weight:800; color:{val_col}; margin-top:4px;">{meta.get('records_processed', 0):,}</div>
              </div>
              <div style="padding:10px; border-radius:10px; background:{card_bg}; border:1px solid {card_bd}; min-width:0; overflow:hidden;">
                <div style="font-size:10.5px; font-weight:700; color:{lbl_col}; text-transform:uppercase; line-height:1.25;">Committed Batches</div>
                <div style="font-size:14.5px; font-weight:800; color:{val_col}; margin-top:4px;">{meta.get('batch_count', 0):,}</div>
              </div>
            </div>
            """, unsafe_allow_html=True)
            if batch_df is not None and not batch_df.empty:
                st.dataframe(batch_df, use_container_width=True, height=215, hide_index=True)
            else:
                st.info("Baseline loaded. Trigger Airflow incremental DAG or Kafka consumer to stream new batches here.")


# --- ENTERPRISE DASHBOARD ---
def render_main_dashboard():
    apply_custom_styles(view_mode="dashboard")
    is_light = st.session_state.get("theme", "dark") == "light"
    plotly_theme = get_plotly_theme()

    # Zero-waste background signal watcher (checks file mtime only, 0 DB load)
    watch_pipeline_signal()

    run_id = st.session_state.get("selected_run_id", "store_v1")
    signal_mtime = f"{get_pipeline_signal_mtime()}|{get_live_db_watermark(run_id)}"

    # 1. In-Memory Session State Storage (st.session_state.raw_df) & Event-Driven Signal Check
    if "raw_df" not in st.session_state or st.session_state.raw_df is None or st.session_state.raw_df.empty:
        ensure_warehouse_populated(run_id=run_id)
        signal_mtime = f"{get_pipeline_signal_mtime()}|{get_live_db_watermark(run_id)}"
        st.session_state.raw_df = load_aggregated_data(signal_mtime, run_id=run_id)
        st.session_state.order_df = load_order_shipping_summary(signal_mtime, run_id=run_id)
        st.session_state.last_signal_mtime = signal_mtime
    else:
        if st.session_state.last_signal_mtime is not None and signal_mtime != st.session_state.last_signal_mtime:
            st.session_state.last_signal_mtime = signal_mtime
            st.session_state.raw_df = load_aggregated_data(signal_mtime, run_id=run_id)
            st.session_state.order_df = load_order_shipping_summary(signal_mtime, run_id=run_id)
            st.toast("🚀 Live Sync: New sales batch loaded seamlessly!", icon="🔔")

    df_raw = st.session_state.raw_df
    order_raw = st.session_state.get("order_df")
    if df_raw is None or df_raw.empty:
        st.warning("No data found in warehouse.fact_sales. Run load_store_data.py and build_warehouse.py first.")
        return

    min_date = df_raw['full_date'].min().date()
    max_date = df_raw['full_date'].max().date()

    all_categories = sorted(df_raw['category'].dropna().unique().tolist())
    all_statuses = sorted(df_raw['order_status'].dropna().unique().tolist())
    all_payments = sorted(df_raw['payment_method'].dropna().unique().tolist())

    if st.session_state.selected_dates is None:
        st.session_state.selected_dates = (min_date, max_date)
    if st.session_state.selected_categories is None:
        st.session_state.selected_categories = all_categories
    if st.session_state.selected_statuses is None:
        st.session_state.selected_statuses = all_statuses
    if st.session_state.selected_payments is None:
        st.session_state.selected_payments = all_payments

    if "date_widget_version" not in st.session_state:
        st.session_state.date_widget_version = 0

    def apply_date_preset(p_start, p_end, p_name):
        st.session_state.selected_dates = (p_start, p_end)
        st.session_state.date_preset = p_name
        st.session_state.date_widget_version += 1

    # --- PERSISTENT GLASSMORPHISM SIDEBAR ---
    with st.sidebar:
        if is_light:
            st.markdown("""
            <style>
            /* Direct Sidebar Light Mode Widget Overrides */
            [data-testid="stSidebar"] [data-testid="stDateInput"] div,
            [data-testid="stSidebar"] [data-testid="stDateInputField"] {
                background-color: #FFFFFF !important;
                background: #FFFFFF !important;
                border-color: #CBD5E1 !important;
            }
            [data-testid="stSidebar"] [data-testid="stDateInputCalendarButton"],
            [data-testid="stSidebar"] [data-testid="stDateInputCalendarButton"] button,
            [data-testid="stSidebar"] [data-testid="stDateInput"] button[aria-label*='date' i] {
                background: transparent !important;
                background-color: transparent !important;
                border: none !important;
                box-shadow: none !important;
            }
            [data-testid="stSidebar"] [data-testid="stMultiSelect"] div,
            [data-testid="stSidebar"] [data-testid="stMultiSelectTagsContainer"],
            [data-testid="stSidebar"] [data-baseweb="select"] div {
                background-color: #FFFFFF !important;
                background: #FFFFFF !important;
                border-color: #CBD5E1 !important;
            }
            [data-testid="stSidebar"] [data-tag],
            [data-testid="stSidebar"] span[data-tag],
            [data-testid="stSidebar"] [data-baseweb="tag"] {
                background-color: #F1F5F9 !important;
                background: #F1F5F9 !important;
                border: 1px solid #CBD5E1 !important;
                border-radius: 6px !important;
                color: #0F172A !important;
            }
            [data-testid="stSidebar"] [data-tag] span,
            [data-testid="stSidebar"] [data-baseweb="tag"] span {
                color: #0F172A !important;
                -webkit-text-fill-color: #0F172A !important;
                font-weight: 700 !important;
            }
            [data-testid="stSidebar"] [data-tag] button,
            [data-testid="stSidebar"] [data-baseweb="tag"] button {
                background: transparent !important;
                border: none !important;
                color: #0F172A !important;
            }
            /* Prevent transparent bounding box path from becoming solid black */
            [data-testid="stSidebar"] svg path[fill="none"] {
                fill: none !important;
                display: none !important;
            }
            [data-testid="stSidebar"] svg {
                color: #0F172A !important;
                fill: currentColor !important;
            }
            [data-testid="stSidebar"] svg path:not([fill="none"]) {
                fill: #0F172A !important;
            }
            [data-testid="stSidebar"] [data-tag] button:hover svg path:not([fill="none"]) {
                fill: #DC2626 !important;
            }
            [data-testid="stSidebar"] [data-testid="stMultiSelect"] button,
            [data-testid="stSidebar"] [data-testid="stDateInputCalendarButton"],
            [data-testid="stSidebar"] [data-testid="stDateInputCalendarButton"] button {
                background: transparent !important;
                border: none !important;
            }
            </style>
            """, unsafe_allow_html=True)

        # Top Sidebar Header with Adjacent LOGOUT button
        top_sb_c1, top_sb_c2 = st.columns([6, 4])
        with top_sb_c1:
            st.markdown(f"""
            <div style='display: flex; align-items: center; gap: 8px; margin-top: 4px;'>
                <span class='header-cart-icon' style='font-size: 1.3rem;'>🛒</span>
                <h3 style='font-family: Orbitron; font-size: 1.05rem; margin: 0; color: {"#0284C7" if is_light else "#00F0FF"};'>Filters</h3>
            </div>
            """, unsafe_allow_html=True)
        with top_sb_c2:
            st.markdown("<div class='logout-btn-container'>", unsafe_allow_html=True)
            if st.button("LOGOUT", key="sb_logout_btn", width="stretch"):
                confirm_logout_dialog()
            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

        # Prominent Reset All Filters Button
        st.markdown("<div class='reset-btn-container'>", unsafe_allow_html=True)
        if st.button("🔄 Reset All Filters", key="btn_reset_all_filters", width="stretch", help="Reset date range, categories, status and payments to show full data"):
            st.session_state.selected_dates = (min_date, max_date)
            st.session_state.date_preset = "All Time"
            st.session_state.selected_categories = list(all_categories)
            for c in all_categories:
                st.session_state[f"cat_cb_{c}"] = True
            st.session_state.selected_statuses = list(all_statuses)
            st.session_state.selected_payments = list(all_payments)
            st.session_state.date_widget_version += 1
            st.session_state.filter_version += 1
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

        # Vertically Stacked Date Range Inputs
        st.markdown(f"<p style='font-family: Rajdhani; font-weight: 700; font-size: 0.9rem; text-transform: uppercase; margin-bottom: 4px; color: {'#0F172A' if is_light else '#00F0FF'};'>📅 Date Range</p>", unsafe_allow_html=True)
        cur_start, cur_end = st.session_state.selected_dates
        cur_v = st.session_state.date_widget_version

        new_start = st.date_input("From Date", value=cur_start, min_value=min_date, max_value=max_date, key=f"sb_start_date_{cur_v}")
        new_end = st.date_input("To Date", value=cur_end, min_value=min_date, max_value=max_date, key=f"sb_end_date_{cur_v}")

        if (new_start, new_end) != (cur_start, cur_end):
            st.session_state.selected_dates = (new_start, new_end)
            st.session_state.date_preset = "Custom"
            st.rerun()

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

        # Power BI-style Compact Checkbox List for Categories
        with st.expander("🏷️ Product Categories", expanded=False):
            if st.button("Select All Categories", key="btn_sel_all_cats", width="stretch"):
                st.session_state.selected_categories = list(all_categories)
                for c in all_categories:
                    st.session_state[f"cat_cb_{c}"] = True
                st.rerun()

            st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)

            new_selected_cats = []
            for cat in all_categories:
                cb_key = f"cat_cb_{cat}"
                if cb_key not in st.session_state:
                    st.session_state[cb_key] = cat in st.session_state.selected_categories
                if st.checkbox(cat, key=cb_key):
                    new_selected_cats.append(cat)

            st.session_state.selected_categories = new_selected_cats

        st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

        # Order Status Filter
        sb_st_col1, sb_st_col2 = st.columns([6, 4])
        with sb_st_col1:
            st.markdown(f"<p style='font-family: Rajdhani; font-weight: 700; font-size: 0.88rem; text-transform: uppercase; margin: 4px 0 0 0; color: {'#0F172A' if is_light else '#00F0FF'};'>📦 Order Status</p>", unsafe_allow_html=True)
        with sb_st_col2:
            if st.button("Select All", key=f"btn_sel_stat_{st.session_state.filter_version}", width="stretch"):
                st.session_state.selected_statuses = list(all_statuses)
                st.session_state.filter_version += 1
                st.rerun()

        st.session_state.selected_statuses = st.multiselect(
            "Order Status",
            options=all_statuses,
            default=st.session_state.selected_statuses,
            key=f"sb_status_{st.session_state.filter_version}",
            label_visibility="collapsed"
        )

        st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

        # Payment Method Filter
        sb_pm_col1, sb_pm_col2 = st.columns([6, 4])
        with sb_pm_col1:
            st.markdown(f"<p style='font-family: Rajdhani; font-weight: 700; font-size: 0.88rem; text-transform: uppercase; margin: 4px 0 0 0; color: {'#0F172A' if is_light else '#00F0FF'};'>💳 Payment Methods</p>", unsafe_allow_html=True)
        with sb_pm_col2:
            if st.button("Select All", key=f"btn_sel_pay_{st.session_state.filter_version}", width="stretch"):
                st.session_state.selected_payments = list(all_payments)
                st.session_state.filter_version += 1
                st.rerun()

        st.session_state.selected_payments = st.multiselect(
            "Payment Methods",
            options=all_payments,
            default=st.session_state.selected_payments,
            key=f"sb_payment_{st.session_state.filter_version}",
            label_visibility="collapsed"
        )

    # In-Memory Fast Vectorized Boolean Filtering (Pure RAM, Zero DB / Disk Calls)
    s_date, e_date = st.session_state.selected_dates
    if s_date > e_date:
        s_date, e_date = e_date, s_date
    start_ts = pd.Timestamp(s_date)
    end_ts = pd.Timestamp(e_date) + pd.Timedelta(days=1)

    selected_cats = st.session_state.selected_categories if st.session_state.selected_categories is not None else []
    selected_statuses = st.session_state.selected_statuses if st.session_state.selected_statuses is not None else []
    selected_payments = st.session_state.selected_payments if st.session_state.selected_payments is not None else []

    filtered_df = df_raw[
        (df_raw['category'].isin(selected_cats)) &
        (df_raw['full_date'] >= start_ts) &
        (df_raw['full_date'] < end_ts) &
        (df_raw['order_status'].isin(selected_statuses)) &
        (df_raw['payment_method'].isin(selected_payments))
    ]

    # --- TOP HEADER ROW (With Neon Cart Icon & Theme Toggle) ---
    h_col1, h_col2 = st.columns([5.0, 5.0])
    with h_col1:
        st.markdown("""
        <div>
            <h2 class='portal-title'><span class='header-cart-icon'>🛒</span> E-commerce Analytics Portal</h2>
            <p class='portal-subtitle'>Enterprise Executive Dashboard & In-Memory Data Engine</p>
        </div>
        """, unsafe_allow_html=True)

    with h_col2:
        top_btn_col1, top_btn_col2 = st.columns([1.6, 2.4])
        with top_btn_col1:
            st.markdown("<div class='theme-toggle-btn'>", unsafe_allow_html=True)
            toggle_label = "☀️ Light" if st.session_state.theme == "dark" else "🌙 Dark"
            if st.button(toggle_label, key="btn_theme_toggle", width="stretch", help="Toggle between Dark Holographic and Corporate Light mode"):
                st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        with top_btn_col2:
            st.markdown("<div class='header-download-btn'>", unsafe_allow_html=True)
            if st.button("📥 Download Report", key="btn_top_report", type="primary", width="stretch"):
                st.session_state['export_cycle'] = st.session_state.get('export_cycle', 0) + 1
                is_full = (len(filtered_df) == len(df_raw))
                export_report_modal(filtered_df, is_full)
            st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # D4: Live Sync Status Strip at top of dashboard (latest Airflow/Kafka batch & time ago)
    _batches_top = load_incremental_batches(signal_mtime, run_id=run_id)
    if _batches_top is not None and not _batches_top.empty:
        _last_b = _batches_top.iloc[0]
        _b_id = _last_b.get("batch_id", "baseline")
        _b_time = format_time_ago(pd.to_datetime(_last_b.get("loaded_at_utc")).to_pydatetime()) if pd.notnull(_last_b.get("loaded_at_utc")) else "Active"
        _sync_text = f"Last Batch: <b>{_b_id}</b> · {_b_time} · Run: <b>{run_id}</b>"
    else:
        _meta_top = get_pipeline_metadata(signal_mtime, run_id=run_id)
        _b_time = format_time_ago(_meta_top.get("last_sync")) if _meta_top else "Active"
        _sync_text = f"Baseline Active: <b>{run_id}</b> · Synced {_b_time}"

    _strip_bg = "#F0F9FF" if is_light else "rgba(15, 23, 42, 0.72)"
    _strip_bd = "#BAE6FD" if is_light else "rgba(0, 240, 255, 0.25)"
    _strip_txt = "#0F172A" if is_light else "#E2E8F0"
    st.markdown(f"""
    <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:6px; padding:8px 14px; margin-bottom:10px;
         border-radius:12px; background:{_strip_bg}; border:1px solid {_strip_bd}; color:{_strip_txt}; font-size:12.5px;">
      <div style="display:flex; align-items:center; gap:8px;">
        <span style="width:9px; height:9px; border-radius:50%; background:#10B981; box-shadow:0 0 8px #10B981; display:inline-block;"></span>
        <span><b>Live Sync Active</b> · {_sync_text}</span>
      </div>
      <span style="font-size:11.5px; color:{'#0369A1' if is_light else '#38BDF8'}; font-weight:700;">Auto-updates on Airflow / Kafka commit</span>
    </div>
    """, unsafe_allow_html=True)

    # --- TOP QUICK-FILTER PRESETS BAR ---
    p_col1, p_col2, p_col3, p_col4, p_col5, p_col6 = st.columns([1, 1, 1, 1, 1.2, 3.8])
    with p_col1:
        if st.button("7D", key="btn_preset_7d", width="stretch"):
            apply_date_preset(max(min_date, max_date - timedelta(days=7)), max_date, "7D")
            st.rerun()
    with p_col2:
        if st.button("30D", key="btn_preset_30d", width="stretch"):
            apply_date_preset(max(min_date, max_date - timedelta(days=30)), max_date, "30D")
            st.rerun()
    with p_col3:
        if st.button("QTD", key="btn_preset_qtd", width="stretch"):
            quarter_month = ((max_date.month - 1) // 3) * 3 + 1
            apply_date_preset(date(max_date.year, quarter_month, 1), max_date, "QTD")
            st.rerun()
    with p_col4:
        if st.button("YTD", key="btn_preset_ytd", width="stretch"):
            apply_date_preset(date(max_date.year, 1, 1), max_date, "YTD")
            st.rerun()
    with p_col5:
        if st.button("All Time", key="btn_preset_all", width="stretch"):
            apply_date_preset(min_date, max_date, "All Time")
            st.rerun()
    with p_col6:
        cat_badge = "All" if len(st.session_state.selected_categories) == len(all_categories) else f"{len(st.session_state.selected_categories)} selected"
        status_badge = "All" if len(st.session_state.selected_statuses) == len(all_statuses) else f"{len(st.session_state.selected_statuses)} selected"
        start_fmt = st.session_state.selected_dates[0].strftime('%Y-%m-%d')
        end_fmt = st.session_state.selected_dates[1].strftime('%Y-%m-%d') if len(st.session_state.selected_dates) > 1 else start_fmt
        st.markdown(f"""
        <div style='display: flex; align-items: center; justify-content: flex-end; height: 100%;'>
            <span style='font-size: 0.78rem; color: #64748B; margin-right: 6px;'>ACTIVE:</span>
            <span class='filter-chip'>📅 {start_fmt} → {end_fmt}</span>
            <span class='filter-chip'>🏷️ {cat_badge}</span>
            <span class='filter-chip'>📦 {status_badge}</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # Filter order-grain summary to match date, status, and payment selections
    order_filtered_df = pd.DataFrame()
    if order_raw is not None and not order_raw.empty:
        order_filtered_df = order_raw[
            (order_raw['full_date'] >= start_ts) &
            (order_raw['full_date'] < end_ts) &
            (order_raw['order_status'].isin(selected_statuses)) &
            (order_raw['payment_method'].isin(selected_payments))
        ]

    # True daily sparkline series (zero artificial multipliers)
    line_daily = filtered_df.groupby(filtered_df['full_date'].dt.floor('D')).agg(
        rev=('gross_revenue', 'sum'),
        items=('items_sold', 'sum'),
        discount=('total_discount', 'sum') if 'total_discount' in filtered_df.columns else ('gross_revenue', lambda s: 0.0),
    )
    if order_filtered_df is not None and not order_filtered_df.empty:
        o_day = order_filtered_df.copy()
        o_day['day'] = o_day['full_date'].dt.floor('D')
        o_day['comp'] = o_day['orders_count'].where(o_day['order_status'] == 'completed', 0)
        o_day['churn'] = o_day['orders_count'].where(o_day['order_status'].isin(['cancelled', 'payment_failed']), 0)
        ord_daily = o_day.groupby('day').agg(
            orders=('orders_count', 'sum'),
            shipping=('total_shipping', 'sum'),
            comp=('comp', 'sum'),
            churn=('churn', 'sum'),
        )
        ord_daily['fulfill_rate'] = (ord_daily['comp'] / ord_daily['orders'].replace(0, 1)) * 100.0
        ord_daily['churn_rate'] = (ord_daily['churn'] / ord_daily['orders'].replace(0, 1)) * 100.0
        daily_spark = line_daily.join(ord_daily, how='left').fillna(0.0).tail(14)
    else:
        daily_spark = line_daily.assign(orders=0, shipping=0.0, fulfill_rate=0.0, churn_rate=0.0).tail(14)

    spark_accent = "#0284C7" if is_light else "#00F0FF"

    # Render isolated fragments
    render_metrics_cards(filtered_df, order_filtered_df, daily_spark, spark_accent)
    render_charts_grid(filtered_df, spark_accent, plotly_theme)


