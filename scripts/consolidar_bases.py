#!/usr/bin/env python3
"""
Consolidar múltiples bases de rating Kantar en DuckDB
Elimina duplicados y mantiene cobertura completa
"""

import pandas as pd
import duckdb
from pathlib import Path
import sys

# Paths
BASES_DIR = Path.home() / "Downloads" / "Bases Kantar"
DB_PATH = Path.home() / ".openclaw/workspace/rating-tv-agent/data/rating_tv.db"
BACKUP_PATH = Path.home() / ".openclaw/workspace/rating-tv-agent/data/rating_tv_backup.db"

print("📊 Consolidación de Bases Kantar\n")
print("="*70)

# 1. Backup de la base actual
if DB_PATH.exists():
    print(f"📦 Creando backup de base actual...")
    import shutil
    shutil.copy2(DB_PATH, BACKUP_PATH)
    print(f"   ✅ Backup en: {BACKUP_PATH}\n")

# 2. Leer todos los CSVs
print("📂 Leyendo archivos CSV...")

archivos = sorted(BASES_DIR.glob("*.csv"))
dfs = []

for i, archivo in enumerate(archivos, 1):
    print(f"   [{i}/{len(archivos)}] {archivo.name[:50]}...")
    try:
        df = pd.read_csv(
            archivo,
            encoding='latin-1',
            low_memory=False
        )
        
        # Renombrar columnas primero (son: Fechas, Cadenas, Código de Cadena, Targets, Muestra, Franjas, Rat%)
        df.columns = ['Fecha', 'Canal', 'Codigo_Canal', 'Target', 'Muestra', 'Minuto', 'Rating']
        
        # Parsear fecha chilena
        df['Fecha'] = pd.to_datetime(df['Fecha'], format='%d/%m/%Y')
        
        # Convertir rating (formato chileno con coma) a float
        if df['Rating'].dtype == 'object':
            df['Rating'] = df['Rating'].str.replace(',', '.').astype(float)
        
        dfs.append(df)
        print(f"       ✅ {len(df):,} filas")
        
    except Exception as e:
        print(f"       ❌ Error: {e}")
        continue

print(f"\n✅ {len(dfs)} archivos leídos correctamente\n")

# 3. Concatenar todo
print("🔗 Concatenando datasets...")
df_all = pd.concat(dfs, ignore_index=True)
print(f"   Total filas: {len(df_all):,}\n")

# 4. Eliminar duplicados
print("🧹 Eliminando duplicados...")

# Columnas ya renombradas consistentemente
subset_cols = ['Fecha', 'Canal', 'Target', 'Minuto']

filas_antes = len(df_all)
df_all = df_all.drop_duplicates(subset=subset_cols, keep='first')
filas_despues = len(df_all)
duplicados = filas_antes - filas_despues

print(f"   Duplicados eliminados: {duplicados:,}")
print(f"   Filas únicas: {filas_despues:,}\n")

# 5. Preparar columnas adicionales
print("🔧 Preparando columnas...")

# Extraer hora del minuto (formato 30h)
df_all['hora'] = df_all['Minuto'].str.split(':').str[0].astype(int)

# Crear timestamp real (convirtiendo formato 30h)
def crear_timestamp(row):
    hora = int(row['Minuto'].split(':')[0])
    minuto_parte = row['Minuto'].split(':')[1]
    
    # Si hora >= 24, es del día siguiente
    if hora >= 24:
        fecha_ts = row['Fecha'] + pd.Timedelta(days=1)
        hora_ts = hora - 24
    else:
        fecha_ts = row['Fecha']
        hora_ts = hora
    
    return pd.Timestamp(f"{fecha_ts.date()} {hora_ts:02d}:{minuto_parte}:00")

print("   Generando timestamps...")
df_all['timestamp'] = df_all.apply(crear_timestamp, axis=1)

# Día de la semana
df_all['dia_semana'] = df_all['Fecha'].dt.day_name()

print("   ✅ Columnas preparadas\n")

# 6. Análisis de cobertura
print("📅 Cobertura temporal:")
fechas = df_all['Fecha'].dt.date
print(f"   Desde: {fechas.min()}")
print(f"   Hasta: {fechas.max()}")
print(f"   Días únicos: {fechas.nunique()}\n")

# 7. Cargar a DuckDB
print("💾 Cargando a DuckDB...")

# Renombrar columnas al formato final
df_final = df_all[['Fecha', 'Canal', 'Codigo_Canal', 'Target', 'Muestra', 'Minuto', 'Rating', 'timestamp', 'hora', 'dia_semana']].copy()
df_final.columns = ['fecha', 'canal', 'codigo_canal', 'target', 'muestra', 'minuto', 'rating', 'timestamp', 'hora', 'dia_semana']

# Crear conexión
conn = duckdb.connect(str(DB_PATH))

# Drop tabla si existe
conn.execute("DROP TABLE IF EXISTS rating_minutal")

# Insertar DataFrame directamente
conn.execute("CREATE TABLE rating_minutal AS SELECT * FROM df_final")

print("   ✅ Datos cargados\n")

# 8. Crear índices
print("🔍 Creando índices...")

indices = [
    "CREATE INDEX idx_fecha_canal ON rating_minutal(fecha, canal)",
    "CREATE INDEX idx_timestamp ON rating_minutal(timestamp)",
    "CREATE INDEX idx_target ON rating_minutal(target)",
    "CREATE INDEX idx_canal_hora ON rating_minutal(canal, hora)"
]

for idx in indices:
    try:
        conn.execute(idx)
        print(f"   ✅ {idx.split()[2]}")
    except Exception as e:
        print(f"   ⚠️  {idx.split()[2]}: {e}")

# 9. Stats finales
print("\n" + "="*70)
print("📊 ESTADÍSTICAS FINALES\n")

stats = conn.execute("""
SELECT 
    COUNT(*) as total_filas,
    COUNT(DISTINCT fecha) as dias_unicos,
    COUNT(DISTINCT canal) as canales,
    COUNT(DISTINCT target) as targets,
    MIN(fecha) as fecha_inicio,
    MAX(fecha) as fecha_fin,
    ROUND(pg_size_pretty(pg_database_size(current_database()))) as tamanio_db
FROM rating_minutal
""").fetchone()

print(f"Total filas: {stats[0]:,}")
print(f"Días únicos: {stats[1]}")
print(f"Canales: {stats[2]}")
print(f"Targets: {stats[3]}")
print(f"Período: {stats[4]} → {stats[5]}")
print(f"Tamaño DB: ~{Path(DB_PATH).stat().st_size / (1024**2):.0f} MB")

print("\n✅ Consolidación completada exitosamente!")
print(f"📂 Base de datos: {DB_PATH}")
print(f"💾 Backup anterior: {BACKUP_PATH}")

conn.close()
