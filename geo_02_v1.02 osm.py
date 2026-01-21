import pandas as pd
import sqlite3
import time
import requests
import googlemaps
import numpy as np
import math

from googlemaps.exceptions import ApiError, TransportError, Timeout
import os


# =========================
# CONFIGURACIÓN
# =========================


GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
RATE_LIMIT_SECONDS = 0.3

gmaps = googlemaps.Client(key=GOOGLE_API_KEY)

# =========================
# SQLITE CACHE
# =========================

conn = sqlite3.connect("geocoding_cache.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS geocoding_cache (
    nombre_completo TEXT PRIMARY KEY,
    lat REAL,
    lng REAL,
    source TEXT,
    location_type TEXT,
    lat_calculada REAL, 
    lng_calculada REAL, 
    distancia_metros REAL
)
""")
conn.commit()

def get_from_cache(query):
    cursor.execute(
        "SELECT nombre_completo, lat, lng, source, location_type, lat_calculada,lng_calculada,distancia_metros FROM geocoding_cache WHERE nombre_completo = ?",
        (query,)
    )
    return cursor.fetchone()

def save_to_cache(query, lat, lng, source, location_type, lat_calculada, lng_calculada, distancia_metros):
    cursor.execute("""
        INSERT OR REPLACE INTO geocoding_cache
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (query, lat, lng, source, location_type, lat_calculada, lng_calculada, distancia_metros))
    conn.commit()

# =========================
# GOOGLE GEOCODING
# =========================

def geocode_google(query):
    results = gmaps.geocode(query)
    if not results:
        return None
    
    priority = ["ROOFTOP", "RANGE_INTERPOLATED", "GEOMETRIC_CENTER", "APPROXIMATE"]

    for p in priority:
        for r in results:
            if r["geometry"]["location_type"] == p:
                loc = r["geometry"]["location"]
                return loc["lat"], loc["lng"], p

    loc = results[0]["geometry"]["location"]
    return loc["lat"], loc["lng"], results[0]["geometry"]["location_type"]

# =========================
# OSM FALLBACK
# =========================

def geocode_osm(query):
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": query, "format": "json", "limit": 1}
    headers = {"User-Agent": "ONPE-Geocoder/1.0"}

    r = requests.get(url, params=params, headers=headers, timeout=10)
    if r.status_code != 200:
        return None

    data = r.json()
    if not data:
        return None

    return float(data[0]["lat"]), float(data[0]["lon"])

# =========================
# FUNCIONES AUXILIARES
# =========================

def distancia_metros(lat1, lon1, lat2, lon2):
    R = 6371000  # metros
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2

    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# =========================
# PROCESO PRINCIPAL
# =========================

def process_dataframe(df, start=0, end=None):
    results = []
    count = 0

    if end is None:
        end = len(df)
    
    # Limpieza previa (una sola vez)
    for col in ["LATITUD", "LONGITUD"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    print("inicio de for idx")

    for idx in range(start, min(end, len(df))):
        
        count += 1
        if count % 100 == 0: print("count", count)
        

        nombre = str(df.loc[idx, "NOMBRE"]).strip()
        direccion = str(df.loc[idx, "DIRECCIÓN"]).strip()
        distrito = str(df.loc[idx, "DISTRITO"]).strip()
        provincia = str(df.loc[idx, "PROVINCIA"]).strip()
        departamento = str(df.loc[idx, "DEPARTAMENTO"]).strip()
        observaciones = ""

        lat = df.loc[idx, "LATITUD"]
        lon = df.loc[idx, "LONGITUD"]

        # VALIDACIÓN
        if not nombre or nombre.lower() == "nan":
            results.append(("EMPTY", lat, lon, None,None,None,None,None))
            query, lat, lon, "OSM", "APPROXIMATE", lat_calculada, lng_calculada, distancia
            continue

        if np.isnan(lat) or np.isnan(lon):
            observaciones  = "Coordenadas originales inválidas"
            lat , lon = None, None
            results.append((nombre, lat, lon, None,None,None,None,None))


            continue

        # QUERY COMPLETA
        query = f"{nombre}, {direccion}, {distrito}, {provincia}, {departamento}, Peru"

        # CACHE
        cached = get_from_cache(query)
        if cached:
            results.append(cached)
            continue

        # GOOGLE
        try:
            geo = geocode_google(query)
            if geo:
                lat_calculada, lng_calculada, loc_type = geo
                distancia = distancia_metros(lat, lon,lat_calculada, lng_calculada)
                save_to_cache(query, lat, lon, "GOOGLE", loc_type, lat_calculada, lng_calculada, distancia)
                results.append((query, lat, lon, "GOOGLE", loc_type, lat_calculada, lng_calculada, distancia))
                time.sleep(RATE_LIMIT_SECONDS)
                continue
        except Exception:
            pass

        # OSM
        try:
            geo = geocode_osm(query)
            if geo:
                lat_calculada, lng_calculada = geo
                distancia = distancia_metros(lat, lon, lat_calculada, lng_calculada)
                save_to_cache(query, lat, lon, "OSM", "APPROXIMATE", lat_calculada, lng_calculada, distancia)
                results.append((query, lat, lon, "OSM", "APPROXIMATE", lat_calculada, lng_calculada, distancia))
                continue
        except Exception:
            pass

        results.append((query, lat, lon, "OSM/Google", "FAILED", None,  None, None))


      
     
    return results


# =========================
# EJECUCIÓN
# =========================

if __name__ == "__main__":
    print("Se inicia Proceso correctamente.")
    df = pd.read_csv("locales - 76mas.csv", sep=";", encoding="latin-1")

    geo_results = process_dataframe(df, start=0, end=11000)

    df["query"], df["LAT"], df["LON"], df["FUENTE"], df["LOCATION_TYPE"], df["LAT_CALCULADA"], df["LON_CALCULADA"], df["DISTANCIA_METROS"] = zip(*geo_results)
    df.to_csv("auditoria_lista.csv", index=False, encoding="utf-8")

    print("Proceso finalizado correctamente.")