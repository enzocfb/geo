import sqlite3
import pandas as pd

conn = sqlite3.connect("geocoding_cache.db")
cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM geocoding_cache")
total = cursor.fetchone()[0]

cursor.execute("""
SELECT source, COUNT(*) 
FROM geocoding_cache 
GROUP BY source
""")

por_fuente = cursor.fetchall()

print("Registros procesados:", total)
print("Detalle por fuente:")
for f in por_fuente:
    print(f)

df = pd.read_sql_query("SELECT * FROM geocoding_cache", conn)
# print(df.head(20))

df.to_csv("geocoding_cache.csv", index=False, encoding="utf-8")
# print("Archivo geocoding_cache.csv generado correctamente")
conn.close()

