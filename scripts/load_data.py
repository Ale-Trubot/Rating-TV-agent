#!/usr/bin/env python3
"""
Script de carga de datos Kantar a DuckDB
"""
import duckdb
import pandas as pd
from datetime import datetime
import os

def main():
    # Paths
    base_path = os.path.expanduser('~/.openclaw/workspace/rating-tv-agent')
    db_path = f'{base_path}/data/rating_tv.db'
    csv_path = f'{base_path}/data/kantar_raw.csv'
    schema_path = f'{base_path}/scripts/create_schema.sql'
    
    print("🔌 Conectando a DuckDB...")
    conn = duckdb.connect(db_path)
    
    # Ejecutar schema
    print("📋 Creando schema...")
    with open(schema_path) as f:
        schema_sql = f.read()
        # Ejecutar cada statement por separado
        for statement in schema_sql.split(';'):
            if statement.strip():
                conn.execute(statement)
    
    print("📊 Cargando CSV (271 MB)...")
    print("   (Esto puede tomar unos minutos...)")
    
    # Leer CSV con pandas (maneja encoding mejor)
    df = pd.read_csv(csv_path, 
                     encoding='latin-1',
                     thousands='.',
                     decimal=',')
    
    # Renombrar columnas (asumo orden estándar Kantar)
    df.columns = ['fecha', 'canal', 'codigo_canal', 'target', 'muestra', 'minuto', 'rating']
    
    print(f"   Filas leídas: {len(df):,}")
    
    # Limpiar datos
    print("🧹 Limpiando datos...")
    df['fecha'] = pd.to_datetime(df['fecha'], format='%d/%m/%Y')
    
    # Limpiar rating (puede venir como string con coma)
    if df['rating'].dtype == 'object':
        df['rating'] = df['rating'].str.replace(',', '.')
    df['rating'] = pd.to_numeric(df['rating'], errors='coerce')
    
    # Campos derivados
    print("⚙️  Generando campos derivados...")
    
    # Manejar formato 30h (24:00, 25:00, etc.)
    # Convertir minuto a hora y minutos
    def parse_30h_time(fecha, minuto_str):
        """Convierte fecha + minuto en formato 30h a timestamp"""
        try:
            hora, minuto = map(int, str(minuto_str).split(':'))
            # Si hora >= 24, es del día siguiente
            if hora >= 24:
                return pd.Timestamp(fecha) + pd.Timedelta(hours=hora, minutes=minuto)
            else:
                return pd.Timestamp(f"{fecha} {hora:02d}:{minuto:02d}")
        except:
            return pd.NaT
    
    df['timestamp'] = df.apply(lambda row: parse_30h_time(row['fecha'], row['minuto']), axis=1)
    df['hora'] = df['minuto'].astype(str).str.split(':').str[0].astype(int)
    
    # Día semana desde el timestamp
    df['dia_semana'] = df['timestamp'].dt.day_name()
    
    # Cargar a DuckDB (batch para performance)
    print(f"📥 Insertando {len(df):,} filas en DuckDB...")
    conn.execute("DELETE FROM rating_minutal")  # Limpiar primero
    conn.execute("INSERT INTO rating_minutal SELECT * FROM df")
    
    # Stats finales
    print("\n✅ Datos cargados exitosamente!")
    
    stats = conn.execute("""
        SELECT 
            COUNT(*) as total_filas,
            COUNT(DISTINCT fecha) as dias,
            COUNT(DISTINCT canal) as canales,
            COUNT(DISTINCT target) as targets,
            MIN(fecha) as fecha_inicio,
            MAX(fecha) as fecha_fin
        FROM rating_minutal
    """).fetchone()
    
    print(f"   Total filas: {stats[0]:,}")
    print(f"   Período: {stats[4]} a {stats[5]}")
    print(f"   Canales: {stats[2]}")
    print(f"   Targets: {stats[3]}")
    
    # Mostrar canales
    canales = conn.execute("""
        SELECT DISTINCT canal 
        FROM rating_minutal 
        ORDER BY canal
    """).fetchall()
    
    print(f"\n📺 Canales en la base:")
    for canal in canales:
        print(f"   • {canal[0]}")
    
    conn.close()
    print("\n🎉 Carga completada!")

if __name__ == "__main__":
    main()
