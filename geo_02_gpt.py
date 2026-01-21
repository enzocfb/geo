import pandas as pd
import googlemaps
from geopy.distance import geodesic

# ==============================
# CONFIGURACIÓN
# ==============================
GOOGLE_API_KEY = "AIzaSyDRBO-Xk9T0LAlpuIcN0su2SbbNe4_qJQc"

INPUT_FILE = "locales.csv"
OUTPUT_FILE = "auditoria_lista.csv"

gmaps = googlemaps.Client(key=GOOGLE_API_KEY)

# ==============================
# FUNCIONES AUXILIARES
# ==============================
def clasificar_estado(distancia):
    if distancia < 50:
        return "VALIDADO"
    elif distancia < 500:
        return "REVISAR"
    else:
        return "ALERTA"

def geocodificar_direccion(direccion):
    try:
        geocode = gmaps.geocode(direccion)
        if not geocode:
            return None, None, "No se encontró la dirección"
        location = geocode[0]["geometry"]["location"]
        return location["lat"], location["lng"], ""
    except Exception as e:
        return None, None, str(e)

print("Inicio de Auditoría.")
# ==============================
# LECTURA ROBUSTA DEL CSV
# ==============================
df = pd.read_csv(
    INPUT_FILE,
    sep=";",
    encoding="latin-1",
    dtype=str
)

# Convertir lat/lon originales a numérico
df["LATITUD"] = pd.to_numeric(df["LATITUD"], errors="coerce")
df["LONGITUD"] = pd.to_numeric(df["LONGITUD"], errors="coerce")

# Nuevas columnas
df["LAT_CALCULADO"] = None
df["LON_CALCULADO"] = None
df["DISTANCIA_M"] = None
df["ESTADO"] = None
df["OBSERVACIONES"] = ""

# ==============================
# PROCESAMIENTO PRINCIPAL
# ==============================
for idx, row in df.iterrows():

    try:
        # ==============================
        if idx == 100:
            break
        # ==============================
        direccion_completa = f"{row['NOMBRE']}, {row['DIRECCIÓN']}, {row['DISTRITO']}, {row['PROVINCIA']}, {row['DEPARTAMENTO']}, Peru"

        lat_calc, lon_calc, obs = geocodificar_direccion(direccion_completa)

        if lat_calc is None or lon_calc is None:
            df.at[idx, "OBSERVACIONES"] = obs
            continue

        df.at[idx, "LAT_CALCULADO"] = lat_calc
        df.at[idx, "LON_CALCULADO"] = lon_calc

        if pd.isna(row["LATITUD"]) or pd.isna(row["LONGITUD"]):
            df.at[idx, "OBSERVACIONES"] = "Coordenadas originales inválidas"
            continue

        distancia = geodesic(
            (row["LATITUD"], row["LONGITUD"]),
            (lat_calc, lon_calc)
        ).meters

        df.at[idx, "DISTANCIA_METROS"] = round(distancia, 2)
        df.at[idx, "ESTADO"] = clasificar_estado(distancia)

    except Exception as e:
        df.at[idx, "OBSERVACIONES"] = f"Error inesperado: {str(e)}"

# ==============================
# EXPORTACIÓN FINAL
# ==============================
df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8"
)

print("Auditoría completada correctamente.")
