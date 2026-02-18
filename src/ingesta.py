import os
import json
import pandas as pd
import requests
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()


# Configuración DB & API

user = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")
host = os.getenv("DB_HOST")
port = os.getenv("DB_PORT")
db_name = os.getenv("DB_NAME")

# Cadena de conexión para MySQL
DB_STR = f"mysql+pymysql://{user}:{password}@{host}:{port}/{db_name}"
engine = create_engine(DB_STR)

# Endpoint de la API 

ENDPOINT = os.getenv("ENDPOINT")

# Carpetas locales para raw y staging
RAW_DIR = "data/raw"
STAGING_DIR = "data/staging"
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(STAGING_DIR, exist_ok=True)

# -----------------------
# Función marca de agua (watermark)
# -----------------------
dias=45
def marca_agua():
    """Obtiene el último trip_start_timestamp insertado para carga incremental"""
    try:
        query = "SELECT MAX(trip_start_timestamp) FROM fact_trips"
        result = pd.read_sql(query, engine).iloc[0, 0]
        # Si hay datos, devolvemos la fecha; si no, retrocedemos 45/60 días 
        return result.isoformat() if result and not pd.isna(result) else (datetime.now() - timedelta(days=dias)).isoformat()
    except Exception as e:
        print(f"Aviso: No se pudo obtener el watermark (posible tabla vacía): {e}")
        return (datetime.now() - timedelta(days=dias)).isoformat()

# -----------------------
# Función de ingesta y carga
# -----------------------
def busca_y_carga(batch_size=10000):
    last_timestamp = marca_agua()
    print(f" Iniciando ingesta. Buscando viajes nuevos desde: {last_timestamp}")

    total_inserted = 0
    page = 1
    all_raw_data = []

    while True:
        # Parámetros de la API 
        params = {
            "$where": f"trip_start_timestamp > '{last_timestamp}'",
            "$limit": batch_size,
            "$order": "trip_start_timestamp ASC"
        }

        try:
            response = requests.get(ENDPOINT, params=params, timeout=30)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(f" Error de red o API: {e}")
            break

        raw_data = response.json()
        if not raw_data:
            print(" No quedan registros nuevos por procesar.")
            break

        # Acumular datos para el archivo JSON histórico
        all_raw_data.extend(raw_data)

        # -----------------------
        # Transformación a Staging
        # -----------------------
        df_api = pd.DataFrame(raw_data)
        df_trips = pd.DataFrame()

        # Mapeo y conversión de tipos
        df_trips['trip_id'] = df_api['trip_id'].astype(str)
        df_trips['taxi_id'] = df_api.get('taxi_id', pd.NA)
        df_trips['trip_start_timestamp'] = pd.to_datetime(df_api['trip_start_timestamp'])
        df_trips['trip_end_timestamp'] = pd.to_datetime(df_api['trip_end_timestamp'])
        
        # Numéricos (Segundos y Millas)
        df_trips['trip_seconds'] = pd.to_numeric(df_api.get('trip_seconds'), errors='coerce')
        df_trips['trip_miles'] = pd.to_numeric(df_api.get('trip_miles'), errors='coerce')
        
        # Áreas Geográficas
        df_trips['pickup_census_tract'] = df_api.get('pickup_census_tract', pd.NA)
        df_trips['dropoff_census_tract'] = df_api.get('dropoff_census_tract', pd.NA)
        df_trips['pickup_community_area'] = df_api.get('pickup_community_area', pd.NA)
        df_trips['dropoff_community_area'] = df_api.get('dropoff_community_area', pd.NA)
        
        # Finanzas (Manejo de nulos como 0 para agregaciones)
        df_trips['fare'] = pd.to_numeric(df_api.get('fare'), errors='coerce').fillna(0)
        df_trips['tips'] = pd.to_numeric(df_api.get('tips'), errors='coerce').fillna(0)
        df_trips['tolls'] = pd.to_numeric(df_api.get('tolls'), errors='coerce').fillna(0)
        df_trips['extras'] = pd.to_numeric(df_api.get('extras'), errors='coerce').fillna(0)
        df_trips['trip_total'] = pd.to_numeric(df_api.get('trip_total'), errors='coerce').fillna(0)
        
        # Metadata Adicional
        df_trips['payment_type'] = df_api.get('payment_type', pd.NA)
        df_trips['company'] = df_api.get('company', pd.NA)
        
        # Coordenadas exactas
        df_trips['pickup_latitude'] = pd.to_numeric(df_api.get('pickup_latitude'), errors='coerce')
        df_trips['pickup_longitude'] = pd.to_numeric(df_api.get('pickup_longitude'), errors='coerce')
        df_trips['dropoff_latitude'] = pd.to_numeric(df_api.get('dropoff_latitude'), errors='coerce')
        df_trips['dropoff_longitude'] = pd.to_numeric(df_api.get('dropoff_longitude'), errors='coerce')

        # Limpieza: Eliminar nulos críticos y filtrar errores de tarifa
        df_trips = df_trips.dropna(subset=['trip_id', 'trip_start_timestamp'])
        df_trips = df_trips[df_trips['fare'] >= 0]

        # Guardar capa staging (formato comprimido parquet)
        timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        staging_file = os.path.join(STAGING_DIR, f"staging_p{page}_{timestamp_str}.parquet")
        df_trips.to_parquet(staging_file, index=False)

        # -----------------------
        # Carga Incremental a MySQL
        # -----------------------
        df_trips.to_sql('fact_trips', engine, if_exists='append', index=False, method='multi')
        
        print(f"  Página {page}: procesados {len(df_trips)} registros.")
        
        total_inserted += len(df_trips)
        # Actualizar el timestamp para el siguiente lote
        last_timestamp = df_trips['trip_start_timestamp'].max().isoformat()
        page += 1

    # Guardar archivo RAW acumulado al final del proceso
    if all_raw_data:
        raw_file = os.path.join(RAW_DIR, f"raw_acumulado_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(raw_file, "w", encoding="utf-8") as f:
            json.dump(all_raw_data, f, ensure_ascii=False, indent=2)
        print(f"  Archivo raw acumulado generado en: {raw_file}")

    print(f"  Ingesta completa. Total registros nuevos en DB: {total_inserted}")


if __name__ == "__main__":
    busca_y_carga()