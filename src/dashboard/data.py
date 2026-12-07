import csv
import os
import json
import subprocess
import sys
import time
import urllib.parse
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pandas as pd
from dotenv import dotenv_values
from sqlalchemy import create_engine, text
import streamlit as st

from config import SIGNAL_FILE_PATH

PROJECT_ROOT = Path(__file__).resolve().parents[2]


# --- Signal File Helper for Zero-Waste Cache Invalidation ---
def get_pipeline_signal_mtime() -> float:
    """Return mtime of .pipeline_signal.json (fast OS stat, zero DB queries)."""
    try:
        if SIGNAL_FILE_PATH.exists():
            return os.path.getmtime(SIGNAL_FILE_PATH)
    except OSError:
        pass
    return 0.0


def read_pipeline_signal() -> dict:
    """Read metadata from .pipeline_signal.json if present."""
    try:
        if SIGNAL_FILE_PATH.exists():
            return json.loads(SIGNAL_FILE_PATH.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def get_live_db_watermark(run_id: str = "store_v1") -> str:
    """Fast 1-row DB watermark so Streamlit Cloud & local dashboards detect Airflow/Kafka Neon commits."""
    try:
        engine = get_db_engine()
        with engine.connect() as conn:
            val = conn.execute(
                text(
                    "SELECT coalesce((SELECT max(checked_at_utc)::text FROM warehouse.build_runs WHERE run_id = :run_id), '') "
                    "|| '|' || (SELECT count(*)::text FROM store.incremental_batches WHERE run_id = :run_id)"
                ),
                {"run_id": run_id},
            ).scalar()
            return val or ""
    except Exception:
        return ""


# --- Database Connection & Cached Loader ---
@st.cache_resource
def get_db_engine():
    env_cfg = dotenv_values(PROJECT_ROOT / ".env") if (PROJECT_ROOT / ".env").exists() else {}
    secret_cfg = {}
    try:
        secret_cfg = {k: str(v) for k, v in st.secrets.items() if isinstance(v, (str, int, float))}
    except Exception:
        pass
    cfg = {**env_cfg, **secret_cfg, **os.environ}

    db_url = cfg.get("DATABASE_URL", "").strip()
    if db_url:
        if db_url.startswith("postgres://"):
            db_url = "postgresql+psycopg://" + db_url[len("postgres://"):]
        elif db_url.startswith("postgresql://"):
            db_url = "postgresql+psycopg://" + db_url[len("postgresql://"):]
        return create_engine(
            db_url,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 10},
        )

    db_host = cfg.get("POSTGRES_HOST", "127.0.0.1")
    effective_host = "127.0.0.1" if db_host == "localhost" else db_host
    db_port = cfg.get("POSTGRES_PORT", "5433")
    db_user = cfg.get("POSTGRES_USER", "ecommerce_user")
    db_pass = cfg.get("POSTGRES_PASSWORD", "")
    db_name = cfg.get("POSTGRES_DB", "ecommerce")
    sslmode = cfg.get("POSTGRES_SSLMODE") or ("disable" if effective_host in ("127.0.0.1", "localhost") else "require")

    safe_pass = urllib.parse.quote_plus(db_pass)
    database_uri = f"postgresql+psycopg://{db_user}:{safe_pass}@{effective_host}:{db_port}/{db_name}"
    return create_engine(
        database_uri,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 10, "sslmode": sslmode},
    )


def _is_transient_db_error(err: Exception) -> bool:
    msg = str(err).lower()
    return any(
        token in msg
        for token in (
            "recovery mode",
            "starting up",
            "the database system is shutting down",
            "connection refused",
            "timeout expired",
        )
    )


def _wait_until_db_ready(engine, max_wait_s: float = 25.0) -> None:
    """Wait briefly if PostgreSQL is in WAL recovery mode or starting up."""
    deadline = time.monotonic() + max_wait_s
    while True:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except Exception as exc:
            if not _is_transient_db_error(exc) or time.monotonic() >= deadline:
                return
            time.sleep(1.5)


def ensure_dashboard_summary_tables(run_id: str = "store_v1", force: bool = False) -> None:
    """Create and populate fast pre-aggregated summary tables for sub-100ms dashboard loads."""
    engine = get_db_engine()
    try:
        with engine.begin() as conn:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS warehouse.dashboard_daily_summary (
                    run_id text NOT NULL,
                    date_id integer NOT NULL,
                    full_date date NOT NULL,
                    category text NOT NULL,
                    payment_method text NOT NULL,
                    order_status text NOT NULL,
                    orders_count integer NOT NULL,
                    items_sold integer NOT NULL,
                    realized_items integer NOT NULL,
                    gross_revenue numeric(18,2) NOT NULL,
                    ordered_net_amount numeric(18,2) NOT NULL,
                    total_discount numeric(18,2) NOT NULL,
                    avg_item_price numeric(14,2) NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_dash_daily_run ON warehouse.dashboard_daily_summary (run_id, full_date);

                CREATE TABLE IF NOT EXISTS warehouse.dashboard_order_summary (
                    run_id text NOT NULL,
                    full_date date NOT NULL,
                    order_status text NOT NULL,
                    payment_method text NOT NULL,
                    orders_count integer NOT NULL,
                    total_shipping numeric(18,2) NOT NULL,
                    realized_item_revenue numeric(18,2) NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_dash_order_run ON warehouse.dashboard_order_summary (run_id, full_date);

                CREATE TABLE IF NOT EXISTS warehouse.dashboard_city_summary (
                    run_id text NOT NULL,
                    full_date date NOT NULL,
                    category text NOT NULL,
                    order_status text NOT NULL,
                    payment_method text NOT NULL,
                    city text NOT NULL,
                    country char(2) NOT NULL,
                    orders_count integer NOT NULL,
                    realized_units integer NOT NULL,
                    realized_revenue numeric(18,2) NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_dash_city_run ON warehouse.dashboard_city_summary (run_id, full_date);

                CREATE TABLE IF NOT EXISTS warehouse.dashboard_sync_meta (
                    run_id text PRIMARY KEY,
                    fact_count bigint NOT NULL,
                    last_max_order_id text,
                    synced_at_utc timestamptz NOT NULL DEFAULT now()
                );
                ALTER TABLE warehouse.dashboard_sync_meta ADD COLUMN IF NOT EXISTS last_max_order_id text;
            """))

            current_fact_count = conn.execute(
                text("SELECT count(*) FROM warehouse.fact_sales WHERE run_id = :run_id"),
                {"run_id": run_id},
            ).scalar() or 0
            current_max_order = conn.execute(
                text("SELECT max(order_id) FROM warehouse.fact_sales WHERE run_id = :run_id"),
                {"run_id": run_id},
            ).scalar()

            has_cached = conn.execute(
                text("SELECT 1 FROM warehouse.dashboard_daily_summary WHERE run_id = :run_id LIMIT 1"),
                {"run_id": run_id},
            ).fetchone()
            meta_row = conn.execute(
                text("SELECT fact_count, last_max_order_id FROM warehouse.dashboard_sync_meta WHERE run_id = :run_id"),
                {"run_id": run_id},
            ).fetchone()
            synced_count = meta_row[0] if meta_row else None
            last_max_order = meta_row[1] if meta_row else None

            if not force and has_cached is not None and synced_count == current_fact_count:
                return

            # Fast <1s incremental summary update when only new orders arrived
            if (
                not force
                and has_cached is not None
                and synced_count is not None
                and current_fact_count > synced_count
                and last_max_order
            ):
                affected_dates = [
                    r[0]
                    for r in conn.execute(
                        text("""
                            SELECT DISTINCT d.full_date
                            FROM warehouse.fact_sales f
                            JOIN warehouse.dim_date d ON d.date_key = f.date_key
                            WHERE f.run_id = :run_id AND f.order_id > :last_oid
                        """),
                        {"run_id": run_id, "last_oid": last_max_order},
                    ).fetchall()
                ]
                if affected_dates:
                    conn.execute(
                        text("DELETE FROM warehouse.dashboard_daily_summary WHERE run_id = :run_id AND full_date = ANY(:dates)"),
                        {"run_id": run_id, "dates": affected_dates},
                    )
                    conn.execute(text("""
                        INSERT INTO warehouse.dashboard_daily_summary
                        SELECT
                            f.run_id, f.date_key AS date_id, d.full_date, p.category,
                            COALESCE(pay.payment_method, 'unknown') AS payment_method, f.order_status,
                            COUNT(DISTINCT f.order_id)::integer AS orders_count,
                            SUM(f.quantity)::integer AS items_sold,
                            SUM(f.realized_quantity)::integer AS realized_items,
                            SUM(f.realized_net_amount) AS gross_revenue,
                            SUM(f.net_amount) AS ordered_net_amount,
                            SUM(f.discount_amount) AS total_discount,
                            AVG(f.unit_price) AS avg_item_price
                        FROM warehouse.fact_sales f
                        JOIN warehouse.dim_date d ON d.date_key = f.date_key
                        JOIN warehouse.dim_product p ON p.run_id = f.run_id AND p.product_key = f.product_key
                        LEFT JOIN store.payments pay ON pay.run_id = f.run_id AND pay.order_id = f.order_id
                        WHERE f.run_id = :run_id AND d.full_date = ANY(:dates)
                        GROUP BY f.run_id, f.date_key, d.full_date, p.category, COALESCE(pay.payment_method, 'unknown'), f.order_status
                    """), {"run_id": run_id, "dates": affected_dates})

                    conn.execute(
                        text("DELETE FROM warehouse.dashboard_order_summary WHERE run_id = :run_id AND full_date = ANY(:dates)"),
                        {"run_id": run_id, "dates": affected_dates},
                    )
                    conn.execute(text("""
                        INSERT INTO warehouse.dashboard_order_summary
                        SELECT
                            o.run_id, (o.ordered_at_utc AT TIME ZONE 'UTC')::date AS full_date, o.order_status,
                            COALESCE(pay.payment_method, 'unknown') AS payment_method,
                            COUNT(*)::integer AS orders_count,
                            SUM(o.shipping_amount) AS total_shipping,
                            SUM(CASE WHEN o.order_status = 'completed' THEN o.net_items_amount ELSE 0 END) AS realized_item_revenue
                        FROM store.orders o
                        LEFT JOIN store.payments pay ON pay.run_id = o.run_id AND pay.order_id = o.order_id
                        WHERE o.run_id = :run_id AND (o.ordered_at_utc AT TIME ZONE 'UTC')::date = ANY(:dates)
                        GROUP BY o.run_id, (o.ordered_at_utc AT TIME ZONE 'UTC')::date, o.order_status, COALESCE(pay.payment_method, 'unknown')
                    """), {"run_id": run_id, "dates": affected_dates})

                    conn.execute(
                        text("DELETE FROM warehouse.dashboard_city_summary WHERE run_id = :run_id AND full_date = ANY(:dates)"),
                        {"run_id": run_id, "dates": affected_dates},
                    )
                    conn.execute(text("""
                        INSERT INTO warehouse.dashboard_city_summary
                        SELECT
                            f.run_id, d.full_date, p.category, f.order_status,
                            COALESCE(pay.payment_method, 'unknown') AS payment_method, l.city, l.country,
                            COUNT(DISTINCT f.order_id)::integer AS orders_count,
                            SUM(f.realized_quantity)::integer AS realized_units,
                            SUM(f.realized_net_amount) AS realized_revenue
                        FROM warehouse.fact_sales f
                        JOIN warehouse.dim_date d ON d.date_key = f.date_key
                        JOIN warehouse.dim_product p ON p.run_id = f.run_id AND p.product_key = f.product_key
                        JOIN warehouse.dim_customer c ON c.run_id = f.run_id AND c.customer_key = f.customer_key
                        JOIN warehouse.dim_location l ON l.location_key = c.location_key
                        LEFT JOIN store.payments pay ON pay.run_id = f.run_id AND pay.order_id = f.order_id
                        WHERE f.run_id = :run_id AND d.full_date = ANY(:dates)
                        GROUP BY f.run_id, d.full_date, p.category, f.order_status, COALESCE(pay.payment_method, 'unknown'), l.city, l.country
                    """), {"run_id": run_id, "dates": affected_dates})

                    conn.execute(text("""
                        INSERT INTO warehouse.dashboard_sync_meta (run_id, fact_count, last_max_order_id, synced_at_utc)
                        VALUES (:run_id, :fact_count, :last_oid, now())
                        ON CONFLICT (run_id) DO UPDATE SET fact_count = EXCLUDED.fact_count, last_max_order_id = EXCLUDED.last_max_order_id, synced_at_utc = now()
                    """), {"run_id": run_id, "fact_count": current_fact_count, "last_oid": current_max_order})
                    return

            fact_cnt = 1 if current_fact_count > 0 else None

            if fact_cnt is not None:
                conn.execute(text("DELETE FROM warehouse.dashboard_daily_summary WHERE run_id = :run_id"), {"run_id": run_id})
                conn.execute(text("""
                    INSERT INTO warehouse.dashboard_daily_summary
                    SELECT
                        f.run_id,
                        f.date_key AS date_id,
                        d.full_date,
                        p.category,
                        COALESCE(pay.payment_method, 'unknown') AS payment_method,
                        f.order_status,
                        COUNT(DISTINCT f.order_id)::integer AS orders_count,
                        SUM(f.quantity)::integer AS items_sold,
                        SUM(f.realized_quantity)::integer AS realized_items,
                        SUM(f.realized_net_amount) AS gross_revenue,
                        SUM(f.net_amount) AS ordered_net_amount,
                        SUM(f.discount_amount) AS total_discount,
                        AVG(f.unit_price) AS avg_item_price
                    FROM warehouse.fact_sales f
                    JOIN warehouse.dim_date d ON d.date_key = f.date_key
                    JOIN warehouse.dim_product p ON p.run_id = f.run_id AND p.product_key = f.product_key
                    LEFT JOIN store.payments pay ON pay.run_id = f.run_id AND pay.order_id = f.order_id
                    WHERE f.run_id = :run_id
                    GROUP BY f.run_id, f.date_key, d.full_date, p.category, COALESCE(pay.payment_method, 'unknown'), f.order_status
                """), {"run_id": run_id})

                conn.execute(text("DELETE FROM warehouse.dashboard_order_summary WHERE run_id = :run_id"), {"run_id": run_id})
                conn.execute(text("""
                    INSERT INTO warehouse.dashboard_order_summary
                    SELECT
                        o.run_id,
                        (o.ordered_at_utc AT TIME ZONE 'UTC')::date AS full_date,
                        o.order_status,
                        COALESCE(pay.payment_method, 'unknown') AS payment_method,
                        COUNT(*)::integer AS orders_count,
                        SUM(o.shipping_amount) AS total_shipping,
                        SUM(CASE WHEN o.order_status = 'completed' THEN o.net_items_amount ELSE 0 END) AS realized_item_revenue
                    FROM store.orders o
                    LEFT JOIN store.payments pay ON pay.run_id = o.run_id AND pay.order_id = o.order_id
                    WHERE o.run_id = :run_id
                    GROUP BY o.run_id, (o.ordered_at_utc AT TIME ZONE 'UTC')::date, o.order_status, COALESCE(pay.payment_method, 'unknown')
                """), {"run_id": run_id})

                conn.execute(text("DELETE FROM warehouse.dashboard_city_summary WHERE run_id = :run_id"), {"run_id": run_id})
                conn.execute(text("""
                    INSERT INTO warehouse.dashboard_city_summary
                    SELECT
                        f.run_id,
                        d.full_date,
                        p.category,
                        f.order_status,
                        COALESCE(pay.payment_method, 'unknown') AS payment_method,
                        l.city,
                        l.country,
                        COUNT(DISTINCT f.order_id)::integer AS orders_count,
                        SUM(f.realized_quantity)::integer AS realized_units,
                        SUM(f.realized_net_amount) AS realized_revenue
                    FROM warehouse.fact_sales f
                    JOIN warehouse.dim_date d ON d.date_key = f.date_key
                    JOIN warehouse.dim_product p ON p.run_id = f.run_id AND p.product_key = f.product_key
                    JOIN warehouse.dim_customer c ON c.run_id = f.run_id AND c.customer_key = f.customer_key
                    JOIN warehouse.dim_location l ON l.location_key = c.location_key
                    LEFT JOIN store.payments pay ON pay.run_id = f.run_id AND pay.order_id = f.order_id
                    WHERE f.run_id = :run_id
                    GROUP BY f.run_id, d.full_date, p.category, f.order_status, COALESCE(pay.payment_method, 'unknown'), l.city, l.country
                """), {"run_id": run_id})
                conn.execute(text("""
                    INSERT INTO warehouse.dashboard_sync_meta (run_id, fact_count, last_max_order_id, synced_at_utc)
                    VALUES (:run_id, :fact_count, :last_oid, now())
                    ON CONFLICT (run_id) DO UPDATE SET fact_count = EXCLUDED.fact_count, last_max_order_id = EXCLUDED.last_max_order_id, synced_at_utc = now()
                """), {"run_id": run_id, "fact_count": current_fact_count, "last_oid": current_max_order})
    except Exception:
        pass


def ensure_warehouse_populated(run_id: str = "store_v1") -> bool:
    """Check if warehouse.fact_sales has rows for run_id; auto-initialize staging/store/warehouse if empty."""
    engine = get_db_engine()
    _wait_until_db_ready(engine, max_wait_s=25.0)
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT 1 FROM warehouse.fact_sales WHERE run_id = :run_id LIMIT 1"),
                {"run_id": run_id},
            ).fetchone()
            if row is not None:
                ensure_dashboard_summary_tables(run_id)
                return True
    except Exception as exc:
        if _is_transient_db_error(exc):
            _wait_until_db_ready(engine, max_wait_s=20.0)
            try:
                with engine.connect() as conn:
                    row = conn.execute(
                        text("SELECT 1 FROM warehouse.fact_sales WHERE run_id = :run_id LIMIT 1"),
                        {"run_id": run_id},
                    ).fetchone()
                    if row is not None:
                        ensure_dashboard_summary_tables(run_id)
                        return True
            except Exception:
                pass

    # Auto-populate staging.products if missing or empty
    try:
        with engine.begin() as conn:
            staging_sql = (PROJECT_ROOT / "sql" / "001_products.sql").read_text(encoding="utf-8")
            conn.execute(text(staging_sql))
            cnt = conn.execute(text("SELECT count(*) FROM staging.products")).scalar() or 0
            if cnt == 0:
                catalog_csv = PROJECT_ROOT / "data" / "product_catalog_full.csv"
                if catalog_csv.exists():
                    with catalog_csv.open(encoding="utf-8-sig", newline="") as f:
                        rows = [
                            {
                                "asin": r["asin"],
                                "product_name": r["product_name"],
                                "price": Decimal(r["price"]) if r["price"] else None,
                                "currency": r["currency"] or None,
                                "price_status": r["price_status"],
                                "rating": Decimal(r["rating"]) if r["rating"] else None,
                                "ratings_count": int(r["ratings_count"]) if r["ratings_count"] else None,
                                "product_url": r["product_url"],
                                "source_file": "data/product_catalog_full.csv",
                                "parsed_at_utc": datetime.now(timezone.utc),
                            }
                            for r in csv.DictReader(f)
                        ]
                    conn.execute(
                        text(
                            """
                            INSERT INTO staging.products
                                (asin, product_name, price, currency, price_status, rating, ratings_count, product_url, source_file, parsed_at_utc)
                            VALUES
                                (:asin, :product_name, :price, :currency, :price_status, :rating, :ratings_count, :product_url, :source_file, :parsed_at_utc)
                            ON CONFLICT (asin) DO NOTHING
                            """
                        ),
                        rows,
                    )
    except Exception as e:
        st.error(f"Failed to initialize staging.products: {e}")
        return False

    # Generate raw run files only if not already present on disk
    raw_manifest = PROJECT_ROOT / "data" / "raw" / "store_runs" / run_id / "manifest.json"
    try:
        if not raw_manifest.exists():
            subprocess.run(
                [sys.executable, str(PROJECT_ROOT / "src" / "generate" / "generate_store_data.py"), "--run-id", run_id],
                cwd=PROJECT_ROOT,
                check=True,
            )
        subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "src" / "load" / "load_store_data.py"), "--run-id", run_id],
            cwd=PROJECT_ROOT,
            check=True,
        )
        subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "src" / "warehouse" / "build_warehouse.py"), "--run-id", run_id],
            cwd=PROJECT_ROOT,
            check=True,
        )
        st.cache_data.clear()
        return True
    except Exception as e:
        st.error(f"Auto-initialization failed while populating warehouse: {e}")
        return False


@st.cache_data
def get_available_run_ids(signal_timestamp: float) -> list[str]:
    """List run_ids built in warehouse.build_runs."""
    engine = get_db_engine()
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text("SELECT run_id FROM warehouse.build_runs ORDER BY checked_at_utc DESC")
            ).fetchall()
        return [r[0] for r in rows] or ["store_v1"]
    except Exception:
        return ["store_v1"]


@st.cache_data
def load_aggregated_data(signal_timestamp: float, run_id: str = "store_v1") -> pd.DataFrame:
    """Query pre-aggregated daily star-schema KPIs from fast summary table (<100ms)."""
    engine = get_db_engine()
    query = """
    SELECT
        date_id,
        full_date,
        category,
        payment_method,
        order_status,
        orders_count,
        items_sold,
        realized_items,
        gross_revenue,
        ordered_net_amount,
        total_discount,
        avg_item_price
    FROM warehouse.dashboard_daily_summary
    WHERE run_id = :run_id
    ORDER BY full_date ASC
    """
    for attempt in range(2):
        try:
            with engine.connect() as conn:
                df = pd.read_sql_query(text(query), con=conn, params={"run_id": run_id})

            if not df.empty:
                df["full_date"] = pd.to_datetime(df["full_date"])
                for col in ("gross_revenue", "ordered_net_amount", "total_discount", "avg_item_price"):
                    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
                for col in ("orders_count", "items_sold", "realized_items"):
                    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
                df["total_shipping"] = 0.0  # Shipping is tracked at order grain in load_order_shipping_summary
                df["day_name"] = df["full_date"].dt.day_name()
            return df
        except Exception as e:
            if attempt == 0 and _is_transient_db_error(e):
                _wait_until_db_ready(engine, max_wait_s=25.0)
                continue
            st.error(f"Failed to query PostgreSQL warehouse: {e}")
            return pd.DataFrame()


@st.cache_data
def load_order_shipping_summary(signal_timestamp: float, run_id: str = "store_v1") -> pd.DataFrame:
    """Query order-grain totals from fast summary table."""
    engine = get_db_engine()
    query = """
    SELECT
        full_date,
        order_status,
        payment_method,
        orders_count,
        total_shipping,
        realized_item_revenue
    FROM warehouse.dashboard_order_summary
    WHERE run_id = :run_id
    ORDER BY full_date ASC
    """
    try:
        with engine.connect() as conn:
            df = pd.read_sql_query(text(query), con=conn, params={"run_id": run_id})
        if not df.empty:
            df["full_date"] = pd.to_datetime(df["full_date"])
            df["total_shipping"] = pd.to_numeric(df["total_shipping"], errors="coerce").fillna(0.0)
            df["realized_item_revenue"] = pd.to_numeric(df["realized_item_revenue"], errors="coerce").fillna(0.0)
            df["orders_count"] = pd.to_numeric(df["orders_count"], errors="coerce").fillna(0).astype(int)
        return df
    except Exception:
        return pd.DataFrame()


@st.cache_data
def load_location_summary(
    signal_timestamp: float,
    run_id: str = "store_v1",
    start_date: str | None = None,
    end_date: str | None = None,
    categories: tuple[str, ...] | None = None,
    statuses: tuple[str, ...] | None = None,
    payments: tuple[str, ...] | None = None,
) -> pd.DataFrame:
    """Query top cities by realized revenue from fast city summary table, respecting global filters."""
    engine = get_db_engine()
    clauses = ["run_id = :run_id"]
    params: dict = {"run_id": run_id}
    if start_date:
        clauses.append("full_date >= :start_date")
        params["start_date"] = start_date
    if end_date:
        clauses.append("full_date <= :end_date")
        params["end_date"] = end_date
    if categories:
        clauses.append("category = ANY(:categories)")
        params["categories"] = list(categories)
    if statuses:
        clauses.append("order_status = ANY(:statuses)")
        params["statuses"] = list(statuses)
    if payments:
        clauses.append("payment_method = ANY(:payments)")
        params["payments"] = list(payments)

    where_sql = " AND ".join(clauses)
    query = f"""
    SELECT
        city,
        country,
        SUM(orders_count) AS orders_count,
        SUM(realized_units) AS realized_units,
        SUM(realized_revenue) AS realized_revenue
    FROM warehouse.dashboard_city_summary
    WHERE {where_sql}
    GROUP BY city, country
    ORDER BY realized_revenue DESC
    LIMIT 15
    """
    try:
        with engine.connect() as conn:
            df = pd.read_sql_query(text(query), con=conn, params=params)
        if not df.empty:
            df["realized_revenue"] = pd.to_numeric(df["realized_revenue"], errors="coerce").fillna(0.0)
            df["orders_count"] = pd.to_numeric(df["orders_count"], errors="coerce").fillna(0).astype(int)
            df["realized_units"] = pd.to_numeric(df["realized_units"], errors="coerce").fillna(0).astype(int)
        return df
    except Exception:
        return pd.DataFrame()


@st.cache_data
def load_incremental_batches(signal_timestamp: float, run_id: str = "store_v1") -> pd.DataFrame:
    """Query recent Airflow/Kafka incremental batches from store.incremental_batches."""
    engine = get_db_engine()
    query = """
    SELECT
        batch_id,
        CASE
            WHEN lower(batch_id) LIKE '%kafka%' THEN '⚡ Kafka Stream'
            ELSE '🌀 Airflow Incremental'
        END AS source_pipeline,
        'committed' AS status,
        counts_after->>'orders' AS total_orders,
        counts_after->>'order_items' AS total_lines,
        watermark_after,
        loaded_at_utc
    FROM store.incremental_batches
    WHERE run_id = :run_id
    ORDER BY loaded_at_utc DESC
    LIMIT 25
    """
    try:
        with engine.connect() as conn:
            return pd.read_sql_query(text(query), con=conn, params={"run_id": run_id})
    except Exception:
        return pd.DataFrame()


@st.cache_data
def get_pipeline_metadata(signal_timestamp: float, run_id: str = "store_v1"):
    """Fetch latest warehouse build & batch metadata."""
    engine = get_db_engine()
    try:
        with engine.connect() as conn:
            res = conn.execute(
                text(
                    """
                    SELECT
                        b.checked_at_utc,
                        b.model_version,
                        (SELECT count(*) FROM warehouse.fact_sales f WHERE f.run_id = :run_id) AS fact_rows,
                        (SELECT count(*) FROM store.incremental_batches ib WHERE ib.run_id = :run_id) AS batch_count
                    FROM warehouse.build_runs b
                    WHERE b.run_id = :run_id
                    """
                ),
                {"run_id": run_id},
            ).fetchone()
            if res:
                return {
                    "last_sync": res[0],
                    "model_version": res[1],
                    "status": "SYNCHRONIZED",
                    "records_processed": int(res[2] or 0),
                    "batch_count": int(res[3] or 0),
                }
    except Exception:
        pass
    sig = read_pipeline_signal()
    return {
        "last_sync": datetime.now(timezone.utc),
        "status": sig.get("status", "ACTIVE").upper(),
        "records_processed": sig.get("fact_rows", 0),
        "batch_count": 0,
    }


def format_time_ago(dt) -> str:
    if dt is None:
        return "Active"
    now = datetime.now(dt.tzinfo) if dt.tzinfo else datetime.utcnow()
    diff = now - dt
    seconds = max(0, int(diff.total_seconds()))
    if seconds < 60:
        return f"{seconds}s ago"
    elif seconds < 3600:
        return f"{seconds // 60}m ago"
    elif seconds < 86400:
        return f"{seconds // 3600}h ago"
    return f"{diff.days}d ago"


@st.cache_resource
def get_cached_warehouse_tables():
    """Return summary snapshots of warehouse tables for fast Excel export."""
    engine = get_db_engine()
    tables = {}
    queries = {
        "dim_product": "SELECT product_key, run_id, asin, product_name, category, simulation_anchor_price FROM warehouse.dim_product LIMIT 5000",
        "dim_location": "SELECT location_key, city, country FROM warehouse.dim_location LIMIT 5000",
        "dim_date": "SELECT date_key, full_date, calendar_year, month_number, month_name FROM warehouse.dim_date ORDER BY date_key LIMIT 5000",
        "fact_sales_sample": "SELECT run_id, order_id, line_number, product_key, customer_key, date_key, order_status, quantity, realized_net_amount FROM warehouse.fact_sales LIMIT 10000",
    }
    try:
        with engine.connect() as conn:
            for name, q in queries.items():
                df_t = pd.read_sql_query(text(q), con=conn)
                tables[name] = (df_t.columns.tolist(), df_t.values.tolist())
    except Exception:
        pass
    return tables
