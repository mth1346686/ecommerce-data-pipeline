"""Build a checked, run-scoped line-grain sales star from the loaded store tables."""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg import sql
from dotenv import dotenv_values

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'/'load'))
from load_store_data import check_database
MODEL_VERSION='1.1.0'


def build(cur,run_id):
    # Same lock as store loader: no overlapping project load/build operations.
    cur.execute("SELECT pg_advisory_xact_lock(hashtextextended('ecommerce_store_loader_v1',0))")
    cur.execute('SELECT manifest_sha256,manifest FROM store.ingestion_runs WHERE run_id=%s FOR SHARE',(run_id,))
    source=cur.fetchone()
    if source is None:
        raise ValueError('Run has not been loaded into store.ingestion_runs')
    source_hash,manifest=source
    print('Checking loaded source tables...',flush=True)
    source_result=check_database(cur,run_id,manifest['expected_counts'])
    cur.execute((ROOT/'sql/005_warehouse_schema.sql').read_text(encoding='utf-8'))
    cur.execute((ROOT/'sql/011_location_reporting.sql').read_text(encoding='utf-8'))
    cur.execute('SELECT source_manifest_sha256,model_version FROM warehouse.build_runs WHERE run_id=%s',(run_id,))
    previous=cur.fetchone()
    if previous and (previous[0].strip()!=source_hash.strip() or previous[1] not in ('1.0.0',MODEL_VERSION)):
        raise ValueError('Existing build uses a different source manifest or model version; migration required')
    cur.execute('CREATE TEMP TABLE _warehouse_context(run_id text PRIMARY KEY) ON COMMIT DROP')
    cur.execute('INSERT INTO _warehouse_context VALUES (%s)',(run_id,))
    print('Building dimensions and FactSales...',flush=True)
    cur.execute((ROOT/'sql/006_build_warehouse.sql').read_text(encoding='utf-8'))
    inserted=[]
    while True:
        inserted.append(cur.rowcount)
        if not cur.nextset():
            break
    if len(inserted)!=5 or any(n<0 for n in inserted):
        raise ValueError('Unexpected transformation SQL result sets')
    added=dict(zip(['dim_date','dim_product','dim_location','dim_customer','fact_sales'],inserted))
    counts={}
    for table,expected_key in [('dim_product','products'),('dim_customer','customers'),('fact_sales','order_items')]:
        cur.execute(sql.SQL('SELECT count(*) FROM warehouse.{} WHERE run_id=%s').format(sql.Identifier(table)),(run_id,))
        counts[table]=cur.fetchone()[0]
        if counts[table]!=manifest['expected_counts'][expected_key]:
            raise ValueError(f'{table}: source/warehouse row counts differ')
    cur.execute('''WITH bounds AS (
        SELECT min((ordered_at_utc AT TIME ZONE 'UTC')::date) lo,
               max((ordered_at_utc AT TIME ZONE 'UTC')::date) hi
        FROM store.orders WHERE run_id=%s
    ) SELECT (SELECT count(*) FROM warehouse.dim_date,bounds WHERE full_date BETWEEN lo AND hi),
             hi-lo+1 FROM bounds''',(run_id,))
    date_count,expected_dates=cur.fetchone()
    if date_count!=expected_dates:
        raise ValueError('Date dimension is not continuous over order date range')
    counts['dim_date_in_run_range']=date_count
    print('Checking dimensions, every fact row and revenue reconciliation...',flush=True)
    cur.execute((ROOT/'sql/007_warehouse_quality.sql').read_text(encoding='utf-8'))
    invalid=dict(zip(['invalid_products','invalid_customers','invalid_sales','invalid_dates'],cur.fetchone()))
    cur.execute("""SELECT count(*) FROM warehouse.dim_customer c
        LEFT JOIN warehouse.dim_location l ON l.location_key=c.location_key
        WHERE c.run_id=%s AND (l.location_key IS NULL OR
        ROW(l.city,l.country) IS DISTINCT FROM ROW(c.city,c.country))""",(run_id,))
    invalid['invalid_locations']=cur.fetchone()[0]
    if any(invalid.values()):
        raise ValueError(f'Warehouse quality failure: {invalid}')
    cur.execute('''SELECT count(*),count(DISTINCT order_id),sum(realized_quantity),sum(realized_net_amount)
                   FROM warehouse.fact_sales WHERE run_id=%s''',(run_id,))
    line_count,order_count,units,revenue=cur.fetchone()
    if order_count!=manifest['expected_counts']['orders']:
        raise ValueError('Warehouse distinct order count mismatch')
    cur.execute('''SELECT coalesce(sum(net_items_amount),0) FROM store.orders
                   WHERE run_id=%s AND order_status='completed' ''',(run_id,))
    source_revenue=cur.fetchone()[0]
    if revenue!=source_revenue:
        raise ValueError('Warehouse realized revenue differs from completed store orders')
    cur.execute('''INSERT INTO warehouse.build_runs(run_id,source_manifest_sha256,model_version)
                   VALUES (%s,%s,%s) ON CONFLICT (run_id) DO UPDATE SET checked_at_utc=CURRENT_TIMESTAMP, model_version=EXCLUDED.model_version''',
                (run_id,source_hash,MODEL_VERSION))
    return dict(run_id=run_id,status='already_built' if previous and not any(added.values()) else 'built',
                rows_added=added,counts=counts,quality=invalid,distinct_orders=order_count,
                realized_units=int(units),realized_item_revenue_egp=str(revenue),
                completed_source_item_revenue_egp=str(source_revenue),revenue_reconciled=True,
                model_version=MODEL_VERSION,source_invalid_orders=source_result['invalid_orders'])


def emit_dashboard_signal(result):
    """Update the lightweight dashboard signal file (in writable data/) when warehouse data changes."""
    signal_path=ROOT/'data'/'.pipeline_signal.json'
    rows_added=sum((result.get('rows_added') or {}).values())
    if result.get('status')!='built' and rows_added==0 and signal_path.exists():
        return
    try:
        signal_path.parent.mkdir(parents=True,exist_ok=True)
        payload={
            'run_id':result.get('run_id'),
            'status':result.get('status'),
            'rows_added':rows_added,
            'fact_rows':(result.get('counts') or {}).get('fact_sales',0),
            'realized_item_revenue_egp':result.get('realized_item_revenue_egp'),
            'updated_at_utc':datetime.now(timezone.utc).isoformat(),
        }
        signal_path.write_text(json.dumps(payload,indent=2),encoding='utf-8')
    except OSError:
        pass


def build_incremental(cur,run_id,first_order_id,last_order_id):
    """Fast-path incremental warehouse build and verification scoped to one order_id range."""
    cur.execute("SELECT pg_advisory_xact_lock(hashtextextended('ecommerce_store_loader_v1',0))")
    cur.execute('SELECT manifest_sha256,manifest FROM store.ingestion_runs WHERE run_id=%s FOR SHARE',(run_id,))
    source=cur.fetchone()
    if source is None:
        raise ValueError('Run has not been loaded into store.ingestion_runs')
    source_hash,manifest=source
    cur.execute((ROOT/'sql/005_warehouse_schema.sql').read_text(encoding='utf-8'))
    cur.execute((ROOT/'sql/011_location_reporting.sql').read_text(encoding='utf-8'))
    cur.execute('SELECT source_manifest_sha256,model_version FROM warehouse.build_runs WHERE run_id=%s',(run_id,))
    previous=cur.fetchone()
    if previous is None:
        return build(cur,run_id)
    if previous[0].strip()!=source_hash.strip() or previous[1] not in ('1.0.0',MODEL_VERSION):
        raise ValueError('Existing build uses a different source manifest or model version; migration required')

    print(f'Incremental fast-path build for orders {first_order_id}..{last_order_id}...',flush=True)
    added={}

    cur.execute('''INSERT INTO warehouse.dim_date
        (date_key,full_date,calendar_year,calendar_quarter,month_number,month_name,
         day_of_month,iso_day_of_week,day_name,iso_week,iso_year)
        SELECT extract(year FROM d)::integer*10000+extract(month FROM d)::integer*100+extract(day FROM d)::integer,
               d::date,extract(year FROM d)::smallint,extract(quarter FROM d)::smallint,extract(month FROM d)::smallint,
               (ARRAY['January','February','March','April','May','June','July','August','September','October','November','December'])[extract(month FROM d)::integer],
               extract(day FROM d)::smallint,extract(isodow FROM d)::smallint,
               (ARRAY['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'])[extract(isodow FROM d)::integer],
               extract(week FROM d)::smallint,extract(isoyear FROM d)::smallint
        FROM generate_series(
            (SELECT min((ordered_at_utc AT TIME ZONE 'UTC')::date)::timestamp FROM store.orders WHERE run_id=%s AND order_id BETWEEN %s AND %s),
            (SELECT max((ordered_at_utc AT TIME ZONE 'UTC')::date)::timestamp FROM store.orders WHERE run_id=%s AND order_id BETWEEN %s AND %s),
            interval '1 day') AS days(d)
        WHERE NOT EXISTS (SELECT 1 FROM warehouse.dim_date x WHERE x.full_date=d::date)
        ON CONFLICT (full_date) DO NOTHING''',(run_id,first_order_id,last_order_id,run_id,first_order_id,last_order_id))
    added['dim_date']=cur.rowcount

    cur.execute('''INSERT INTO warehouse.dim_product
        (run_id,asin,product_name,category,observed_price,observed_currency,observed_rating,observed_ratings_count,
         simulation_anchor_price,simulation_anchor_method)
        SELECT DISTINCT p.run_id,p.asin,p.product_name,p.category,p.source_price,p.source_currency,p.source_rating,p.source_ratings_count,
               p.anchor_price,p.anchor_method
        FROM store.order_items i
        JOIN store.products p ON p.run_id=i.run_id AND p.asin=i.asin
        WHERE i.run_id=%s AND i.order_id BETWEEN %s AND %s
        AND NOT EXISTS (SELECT 1 FROM warehouse.dim_product d WHERE d.run_id=p.run_id AND d.asin=p.asin)
        ON CONFLICT (run_id,asin) DO NOTHING''',(run_id,first_order_id,last_order_id))
    added['dim_product']=cur.rowcount

    cur.execute('''INSERT INTO warehouse.dim_location (city,country)
        SELECT DISTINCT c.city,c.country
        FROM store.orders o
        JOIN store.customers c ON c.run_id=o.run_id AND c.customer_id=o.customer_id
        WHERE o.run_id=%s AND o.order_id BETWEEN %s AND %s
        ORDER BY c.country,c.city
        ON CONFLICT (country,city) DO NOTHING''',(run_id,first_order_id,last_order_id))
    added['dim_location']=cur.rowcount

    cur.execute('''INSERT INTO warehouse.dim_customer
        (run_id,customer_id,customer_name,email,city,country,registered_at_utc,is_synthetic,location_key)
        SELECT DISTINCT c.run_id,c.customer_id,c.customer_name,c.email,c.city,c.country,c.registered_at_utc,c.is_synthetic,l.location_key
        FROM store.orders o
        JOIN store.customers c ON c.run_id=o.run_id AND c.customer_id=o.customer_id
        JOIN warehouse.dim_location l ON l.city=c.city AND l.country=c.country
        WHERE o.run_id=%s AND o.order_id BETWEEN %s AND %s
        AND NOT EXISTS (SELECT 1 FROM warehouse.dim_customer d WHERE d.run_id=c.run_id AND d.customer_id=c.customer_id)
        ON CONFLICT (run_id,customer_id) DO NOTHING''',(run_id,first_order_id,last_order_id))
    added['dim_customer']=cur.rowcount

    cur.execute('''INSERT INTO warehouse.fact_sales
        (run_id,order_id,line_number,product_key,customer_key,date_key,ordered_at_utc,order_status,payment_status,
         quantity,realized_quantity,unit_price,discount_percent,gross_amount,discount_amount,net_amount,
         realized_net_amount,currency,price_method,is_synthetic)
        SELECT i.run_id,i.order_id,i.line_number,p.product_key,c.customer_key,
               extract(year FROM o.ordered_at_utc AT TIME ZONE 'UTC')::integer*10000+
               extract(month FROM o.ordered_at_utc AT TIME ZONE 'UTC')::integer*100+
               extract(day FROM o.ordered_at_utc AT TIME ZONE 'UTC')::integer,
               o.ordered_at_utc,o.order_status,pay.payment_status,i.quantity,
               CASE WHEN o.order_status='completed' THEN i.quantity ELSE 0 END,
               i.unit_price,i.discount_percent,i.gross_amount,i.discount_amount,i.net_amount,
               CASE WHEN o.order_status='completed' THEN i.net_amount ELSE 0 END,
               i.currency,i.price_method,i.is_synthetic
        FROM store.order_items i
        JOIN store.orders o ON o.run_id=i.run_id AND o.order_id=i.order_id
        JOIN store.payments pay ON pay.run_id=o.run_id AND pay.order_id=o.order_id
        JOIN warehouse.dim_product p ON p.run_id=i.run_id AND p.asin=i.asin
        JOIN warehouse.dim_customer c ON c.run_id=o.run_id AND c.customer_id=o.customer_id
        WHERE i.run_id=%s AND i.order_id BETWEEN %s AND %s
        AND NOT EXISTS (SELECT 1 FROM warehouse.fact_sales f WHERE f.run_id=i.run_id AND f.order_id=i.order_id AND f.line_number=i.line_number)
        ON CONFLICT (run_id,order_id,line_number) DO NOTHING''',(run_id,first_order_id,last_order_id))
    added['fact_sales']=cur.rowcount

    print('Checking incremental batch rows, locations and revenue reconciliation...',flush=True)
    cur.execute('''SELECT count(*) FROM warehouse.fact_sales f
        JOIN warehouse.dim_product p ON p.run_id=f.run_id AND p.product_key=f.product_key
        JOIN warehouse.dim_customer c ON c.run_id=f.run_id AND c.customer_key=f.customer_key
        JOIN warehouse.dim_date d ON d.date_key=f.date_key
        JOIN store.order_items i ON i.run_id=f.run_id AND i.order_id=f.order_id AND i.line_number=f.line_number
        JOIN store.orders o ON o.run_id=i.run_id AND o.order_id=i.order_id
        JOIN store.payments pay ON pay.run_id=o.run_id AND pay.order_id=o.order_id
        WHERE f.run_id=%s AND f.order_id BETWEEN %s AND %s
        AND ROW(p.asin,c.customer_id,d.full_date,f.ordered_at_utc,f.order_status,f.payment_status,
                f.quantity,f.realized_quantity,f.unit_price,f.discount_percent,f.gross_amount,f.discount_amount,
                f.net_amount,f.realized_net_amount,f.currency,f.price_method,f.is_synthetic)
            IS DISTINCT FROM ROW(i.asin,o.customer_id,(o.ordered_at_utc AT TIME ZONE 'UTC')::date,o.ordered_at_utc,o.order_status,pay.payment_status,
                                 i.quantity,CASE WHEN o.order_status='completed' THEN i.quantity ELSE 0 END,
                                 i.unit_price,i.discount_percent,i.gross_amount,i.discount_amount,i.net_amount,
                                 CASE WHEN o.order_status='completed' THEN i.net_amount ELSE 0 END,i.currency,i.price_method,i.is_synthetic)''',
                (run_id,first_order_id,last_order_id))
    invalid_sales=cur.fetchone()[0]
    if invalid_sales:
        raise ValueError(f'Incremental warehouse quality failure: invalid_sales={invalid_sales}')

    cur.execute('''SELECT count(*),count(DISTINCT order_id),coalesce(sum(realized_quantity),0),coalesce(sum(realized_net_amount),0)
                   FROM warehouse.fact_sales WHERE run_id=%s AND order_id BETWEEN %s AND %s''',
                (run_id,first_order_id,last_order_id))
    batch_lines,batch_orders,batch_units,batch_revenue=cur.fetchone()
    cur.execute('''SELECT count(*) FROM store.order_items WHERE run_id=%s AND order_id BETWEEN %s AND %s''',
                (run_id,first_order_id,last_order_id))
    expected_batch_lines=cur.fetchone()[0]
    if batch_lines!=expected_batch_lines:
        raise ValueError('Incremental batch fact_sales/order_items row count mismatch')
    cur.execute('''SELECT count(*),coalesce(sum(net_items_amount) FILTER (WHERE order_status='completed'),0)
                   FROM store.orders WHERE run_id=%s AND order_id BETWEEN %s AND %s''',
                (run_id,first_order_id,last_order_id))
    expected_batch_orders,source_batch_revenue=cur.fetchone()
    if batch_orders!=expected_batch_orders:
        raise ValueError('Incremental batch distinct order count mismatch')
    if batch_revenue!=source_batch_revenue:
        raise ValueError('Incremental batch realized revenue differs from completed store orders')

    cur.execute('''INSERT INTO warehouse.build_runs(run_id,source_manifest_sha256,model_version)
                   VALUES (%s,%s,%s) ON CONFLICT (run_id) DO UPDATE SET checked_at_utc=CURRENT_TIMESTAMP, model_version=EXCLUDED.model_version''',
                (run_id,source_hash,MODEL_VERSION))
    return dict(run_id=run_id,mode='incremental',order_range=[first_order_id,last_order_id],
                status='already_built' if not any(added.values()) else 'built',
                rows_added=added,counts=dict(fact_sales=manifest['expected_counts']['order_items'],batch_fact_sales=batch_lines),
                quality=dict(invalid_sales=invalid_sales),distinct_orders=batch_orders,
                realized_units=int(batch_units),realized_item_revenue_egp=str(batch_revenue),
                completed_source_item_revenue_egp=str(source_batch_revenue),revenue_reconciled=True,
                model_version=MODEL_VERSION)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-id',required=True)
    p.add_argument('--first-order-id',default=None)
    p.add_argument('--last-order-id',default=None)
    args=p.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}',args.run_id):
        raise ValueError('Invalid run-id')
    if bool(args.first_order_id)!=bool(args.last_order_id):
        raise ValueError('Both --first-order-id and --last-order-id must be provided together')
    config={**dotenv_values(ROOT/'.env'),**os.environ}
    for key in ['POSTGRES_DB','POSTGRES_USER','POSTGRES_PASSWORD']:
        if not config.get(key):raise ValueError(f'Missing configuration: {key}')
    with psycopg.connect(host=config.get('POSTGRES_HOST','127.0.0.1'),port=int(config.get('POSTGRES_PORT','5433')),
                         dbname=config['POSTGRES_DB'],user=config['POSTGRES_USER'],password=config['POSTGRES_PASSWORD'],
                         connect_timeout=10) as conn:
        with conn.cursor() as cur:
            if args.first_order_id and args.last_order_id:
                result=build_incremental(cur,args.run_id,args.first_order_id,args.last_order_id)
            else:
                result=build(cur,args.run_id)
    result['committed']=True
    emit_dashboard_signal(result)
    print(json.dumps(result,indent=2))
    print('Warehouse build committed successfully.')

if __name__=='__main__':
    main()
