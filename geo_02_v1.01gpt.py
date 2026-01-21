import pandas as pd
import googlemaps
import math
import time

# =====================================================
# CONFIGURACIÓN
# =====================================================
GOOGLE_API_KEY = "AIzaSyDRBO-Xk9T0LAlpuIcN0su2SbbNe4_qJQc"
INPUT_FILE = "LOCALES.csv"
OUTPUT_FILE = "auditoria_lista.csv"

gmaps = googlemaps.Client(key=GOOGLE_API_KEY)

# =====================================================
# FUNCIONES AUXILIARES
# =====================================================
def distancia_m(lat1, lon1, lat2, lon2):
    R = 6371000  # metros
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2

    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def clasificar_estado(distancia):
    if distancia < 50:
        return "VALIDADO"
    elif distancia < 500:
        return "REVISAR"
    else:
        return "ALERTA"


def geocodificar_mejorado(texto_busqueda):
    try:
        resultados = gmaps.geocode(
            texto_busqueda,
            region="pe",
            components={"country": "PE"}
        )

        if not resultados:
            return None, None, None, "No encontrado"

        # Priorizar ROOFTOP
        for r in resultados:
            if r["geometry"]["location_type"] == "ROOFTOP":
                loc = r["geometry"]["location"]
                return loc["lat"], loc["lng"], "ROOFTOP", ""

        # Fallback al primer resultado
        loc = resultados[0]["geometry"]["location"]
        tipo = resultados[0]["geometry"]["location_type"]
        return loc["lat"], loc["lng"], tipo, "Resultado aproximado"

    except Exception as e:
        return None, None, None, str(e)


print("Inicio de Proceso de auditoría geoespacial.")

# =====================================================
# LECTURA DEL CSV
# =====================================================
df = pd.read_csv(
    INPUT_FILE,
    sep=";",
    encoding="latin-1",
    dtype=str
)

df["LATITUD"] = pd.to_numeric(df["LATITUD"], errors="coerce")
df["LONGITUD"] = pd.to_numeric(df["LONGITUD"], errors="coerce")

# Nuevas columnas
df["LAT_CALCULADO"] = None
df["LON_CALCULADO"] = None
df["DISTANCIA_M"] = None
df["ESTADO"] = None
df["PRECISION_GOOGLE"] = None
df["OBSERVACIONES"] = ""

# =====================================================
# PROCESAMIENTO PRINCIPAL
# =====================================================
for i, (idx, row) in enumerate(df.iterrows()):

    # --- limitar para pruebas ---
    # if i == 100:
    #     break

    try:
        
        #--- limitar para pruebas ---
        # if i == 100:
        #     break
        # Estrategia de búsqueda (de más a menos precisa)
        estrategias = [
            f"{row['NOMBRE']}, {row['DISTRITO']}, {row['PROVINCIA']}, {row['DEPARTAMENTO']}, Peru",
            f"{row['NOMBRE']}, {row['REFERENCIA']}, {row['DISTRITO']}, {row['PROVINCIA']}, {row['DEPARTAMENTO']}, Peru",
            f"{row['DIRECCIÓN']}, {row['DISTRITO']}, {row['PROVINCIA']}, {row['DEPARTAMENTO']}, Peru"
        ]

        lat_calc = lon_calc = precision = None
        obs = ""

        for texto in estrategias:
            lat_calc, lon_calc, precision, obs = geocodificar_mejorado(texto)
            if lat_calc is not None:
                break

        if lat_calc is None:
            df.at[idx, "OBSERVACIONES"] = obs
            continue

        df.at[idx, "LAT_CALCULADO"] = lat_calc
        df.at[idx, "LON_CALCULADO"] = lon_calc
        df.at[idx, "PRECISION_GOOGLE"] = precision

        if pd.isna(row["LATITUD"]) or pd.isna(row["LONGITUD"]):
            df.at[idx, "OBSERVACIONES"] = "Coordenadas originales inválidas"
            continue

        distancia = distancia_m(
            row["LATITUD"],
            row["LONGITUD"],
            lat_calc,
            lon_calc
        )

        df.at[idx, "DISTANCIA_METROS"] = round(distancia, 2)
        df.at[idx, "ESTADO"] = clasificar_estado(distancia)

        if precision != "ROOFTOP":
            df.at[idx, "OBSERVACIONES"] = "Precisión Google no exacta"

        # Evitar saturar la API
        time.sleep(0.1)

    except Exception as e:
        df.at[idx, "OBSERVACIONES"] = f"Error inesperado: {str(e)}"

# =====================================================
# EXPORTACIÓN FINAL
# =====================================================
df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8"
)

print("Proceso de auditoría geoespacial finalizado correctamente.")
