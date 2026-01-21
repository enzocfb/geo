import pandas as pd
import googlemaps
import time
import os

# --- CONFIGURACIÓN ---
# ¡IMPORTANTE! PEGA AQUÍ TU CLAVE QUE EMPIEZA CON "AIza..."
API_KEY = 'AIzaSyBVWOVH7X3bL8tfkH5PYsvE4T2mr7J3apE' 

# Nombre exacto de tu archivo (asegúrate que esté en la misma carpeta)
input_file = 'LOCALES DE VOTACIÓN EG 2026 13ENE.csv'
output_file = 'resultado_auditoria_google.csv'

def auditar_coordenadas():
    print(f"--- Iniciando Auditoría ---")
    
    # Verificar si existe el archivo
    if not os.path.exists(input_file):
        print(f"ERROR: No encuentro el archivo '{input_file}'")
        print("Asegúrate de que este script y el Excel estén en la misma carpeta.")
        return

    # Conexión a Google
    try:
        gmaps = googlemaps.Client(key=API_KEY)
    except ValueError:
        print("ERROR: La API Key no es válida o está vacía.")
        return

    # Cargar datos
        df = pd.read_csv(input_file, sep=';', encoding='latin-1', engine='python')
        
    except Exception as e_latin:
        print(f"Error con punto y coma: {e_latin}")
        try:
            # Último intento: formato latino pero con comas (a veces pasa)
            df = pd.read_csv(input_file, sep=',', encoding='latin-1', engine='python')
        except Exception as e_final:
            print(f"ERROR CRÍTICO: No se pudo leer el archivo. Detalle: {e_final}")
            return
    # Crear columnas nuevas
    df['LATITUD_GOOGLE'] = 0.0
    df['LONGITUD_GOOGLE'] = 0.0
    df['COMENTARIO_API'] = ""

    # PROCESAMIENTO (Haremos solo los primeros 5 como prueba inicial)
    # Para hacer todos, cambia el 5 por: len(df)
    cantidad_a_procesar = 5 
    
    print(f"Procesando los primeros {cantidad_a_procesar} registros como prueba...")

    for index, row in df.head(cantidad_a_procesar).iterrows():
        address = f"{row['NOMBRE']}, {row['DIRECCIÓN']}, {row['DISTRITO']}, {row['PROVINCIA']}, Peru"
        
        try:
            geocode_result = gmaps.geocode(address)
            
            if geocode_result:
                loc = geocode_result[0]['geometry']['location']
                df.at[index, 'LATITUD_GOOGLE'] = loc['lat']
                df.at[index, 'LONGITUD_GOOGLE'] = loc['lng']
                df.at[index, 'COMENTARIO_API'] = "Encontrado"
                print(f"[{index+1}] OK: {row['NOMBRE']}")
            else:
                df.at[index, 'COMENTARIO_API'] = "No encontrado por Google"
                print(f"[{index+1}] FALLÓ: {row['NOMBRE']}")
                
        except Exception as e:
            print(f"Error en fila {index}: {e}")
            df.at[index, 'COMENTARIO_API'] = f"Error: {e}"

    # Guardar
    df.head(cantidad_a_procesar).to_csv(output_file, index=False)
    print(f"--- Fin. Resultados guardados en {output_file} ---")

if __name__ == "__main__":
    auditar_coordenadas()