import os
import numpy as np 
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
import gspread
from oauth2client.service_account import ServiceAccountCredentials

load_dotenv()

def get_engine():
    url = f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    return create_engine(url)

def transformaciones():
    engine = get_engine()
    print("--- Calculando Métricas de Negocio ---")
    
    transformations = {
        "dm_daily_kpis": {
            "columns": "(trip_date, total_revenue, total_trips, avg_ticket, revenue_per_mile, tip_penetration_rate, credit_card_mix_pct, anomalous_trip_rate)",
            "query": """
                SELECT 
                    DATE(trip_start_timestamp) as trip_date,
                    SUM(trip_total) as total_revenue,
                    COUNT(trip_id) as total_trips,
                    AVG(trip_total) as avg_ticket,
                    -- Métrica 1: Revenue per Mile
                    SUM(fare) / NULLIF(SUM(trip_miles), 0) as revenue_per_mile,
                    -- Métrica 2: Tip Penetration
                    (SUM(tips) / NULLIF(SUM(fare), 0)) * 100 as tip_penetration_rate,
                    -- Métrica 4: Credit Card Mix
                    (COUNT(CASE WHEN payment_type = 'Credit Card' THEN 1 END) / COUNT(*)) * 100 as credit_card_mix_pct,
                    -- Métrica 9: Anomalous Trip Rate (Distancia 0 con cobro o viceversa)
                    (COUNT(CASE WHEN (trip_miles = 0 AND fare > 0) OR (trip_miles > 100) THEN 1 END) / COUNT(*)) * 100 as anomalous_trip_rate
                FROM fact_trips
                GROUP BY 1
            """
        },
        "dm_hourly_kpis": {
            "columns": "(day_of_week, trip_hour, total_trips, avg_velocity_mph, trip_density_index, avg_fare_hourly)",
            "query": """
                SELECT 
                    DAYOFWEEK(trip_start_timestamp) as day_of_week,
                    HOUR(trip_start_timestamp) as trip_hour,
                    COUNT(*) as total_trips,
                    -- Métrica 6: Average Velocity (millas / horas)
                    AVG(trip_miles / NULLIF(trip_seconds / 3600, 0)) as avg_velocity_mph,
                    -- Métrica 5: Trip Density Index (viajes por hora relativo al promedio)
                    COUNT(*) / 24 as trip_density_index,
                    AVG(fare) as avg_fare_hourly
                FROM fact_trips
                GROUP BY 1, 2
            """
        },
        "dm_zone_kpis": {
            "columns": "(community_area, pickup_count, dropoff_count, pickup_dropoff_balance, avg_ticket_zone)",
            "query": """
                SELECT 
                    base.area as community_area,
                    SUM(base.is_pickup) as pickup_count,
                    SUM(base.is_dropoff) as dropoff_count,
                    -- Métrica 7: Pickup-Dropoff Balance
                    SUM(base.is_pickup) / NULLIF(SUM(base.is_dropoff), 0) as pickup_dropoff_balance,
                    AVG(base.total) as avg_ticket_zone
                FROM (
                    SELECT pickup_community_area as area, 1 as is_pickup, 0 as is_dropoff, trip_total as total FROM fact_trips
                    UNION ALL
                    SELECT dropoff_community_area as area, 0 as is_pickup, 1 as is_dropoff, trip_total as total FROM fact_trips
                ) base
                WHERE base.area IS NOT NULL
                GROUP BY 1
            """
        }
    }

    with engine.begin() as connection:
        for table, info in transformations.items():
            print(f"  > Refrescando {table}...")
            connection.execute(text(f"TRUNCATE TABLE {table}"))
            insert_sql = f"INSERT INTO {table} {info['columns']} {info['query']}"
            connection.execute(text(insert_sql))
            
    print(" KPIs de Negocio calculados y listos para Sheets.")

    # 3. Flujos de actualización para Google Sheets
    sheet_id =  os.getenv("SHEET_ID")
    
    print("Sincronizando con Google Sheets...")
    
    # Mapeo de Tablas MySQL a Pestañas de Google Sheets
    
    outputs = [
        {"table": "dm_daily_kpis", "sheet": "Finanzas"},
        {"table": "dm_hourly_kpis", "sheet": "Operaciones"},
        {"table": "dm_zone_kpis", "sheet": "Zona"}
    ]

    for item in outputs:
        df = pd.read_sql(f"SELECT * FROM {item['table']}", engine)
        carga_file_google(df, item['sheet'], sheet_id)

def carga_file_google(df, sheet_name, spreadsheet_id, cred_json="google_creds.json"):
    try:
        # --- LIMPIEZA DE DATOS PARA JSON COMPLIANCE ---
        df_export = df.copy()
        
        # 1. Reemplazar Infinitos por Nulos, y luego Nulos por 0 o string vacío
        
        df_export = df_export.replace([np.inf, -np.inf], np.nan)
        df_export = df_export.fillna(0) 

        # 2. Convertir fechas a string
        for col in df_export.columns:
            if pd.api.types.is_datetime64_any_dtype(df_export[col]) or 'date' in col.lower():
                df_export[col] = df_export[col].astype(str)
        
        # Autenticación
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name(cred_json, scope)
        client = gspread.authorize(creds)

        # Abrir Hoja
        spreadsheet = client.open_by_key(spreadsheet_id)
        sheet = spreadsheet.worksheet(sheet_name)
        sheet.clear()

        # Preparar y subir
        data = [df_export.columns.values.tolist()] + df_export.values.tolist()
        sheet.update(range_name='A1', values=data)
        print(f" Sincronizado correctamente: {sheet_name}")
    
    except Exception as e:
        print(f" Error en Sheets ({sheet_name}): {e}")

if __name__ == "__main__":
    transformaciones()