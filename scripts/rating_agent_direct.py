#!/usr/bin/env python3
"""
Rating Agent - Procesa queries con análisis SQL directo
Este script será llamado por el agente OpenClaw con cada pregunta
"""

import sys
import duckdb
import json

DB_PATH = "/Users/aleminimac/.openclaw/workspace/rating-tv-agent/data/rating_tv.db"

def procesar_query(pregunta: str) -> dict:
    """
    Procesa una query de rating.
    El agente OpenClaw llamará esta función con Claude para generar SQL y analizar.
    
    Returns:
        dict con 'sql', 'datos' (json), 'filas'
    """
    
    # El agente OpenClaw generará el SQL usando Claude
    # Este es solo el wrapper de ejecución
    
    return {
        "pregunta": pregunta,
        "db_path": DB_PATH,
        "schema": {
            "tabla": "rating_minutal",
            "fechas": "2026-02-20 a 2026-02-24",
            "canales": ["Television Nacional CH7", "Mega CH9", "Chilevision CH11", "Canal 13", "TV+"],
            "target_principal": "HM 25++ AMB",
            "prime_time": "hora >= 20 AND hora <= 23"
        }
    }

def ejecutar_sql(sql: str) -> dict:
    """Ejecuta SQL y retorna resultados"""
    try:
        conn = duckdb.connect(DB_PATH, read_only=True)
        resultado = conn.execute(sql).fetchall()
        columnas = [desc[0] for desc in conn.description] if conn.description else []
        conn.close()
        
        return {
            "ok": True,
            "columnas": columnas,
            "datos": resultado,
            "filas": len(resultado)
        }
    except Exception as e:
        return {
            "ok": False,
            "error": str(e)
        }

if __name__ == "__main__":
    if len(sys.argv) > 1:
        pregunta = " ".join(sys.argv[1:])
        info = procesar_query(pregunta)
        print(json.dumps(info, indent=2, ensure_ascii=False))
