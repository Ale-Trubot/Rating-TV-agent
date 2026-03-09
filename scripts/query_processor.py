#!/usr/bin/env python3
"""
Query Processor - Monitorea requests del bot y responde con análisis IA
Este script lo ejecuta el agente OpenClaw main (tiene acceso a Claude)
"""

import os
import json
import time
import duckdb
from pathlib import Path

# Paths
BASE_DIR = Path.home() / ".openclaw/workspace/rating-tv-agent"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "rating_tv.db"
REQUEST_FILE = DATA_DIR / "query_request.json"
RESPONSE_FILE = DATA_DIR / "query_response.json"

# Asegurar que existe el directorio
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Conectar a DuckDB
conn = duckdb.connect(str(DB_PATH), read_only=True)

# Schema info para Claude
SCHEMA_INFO = """
Base de datos: rating_minutal
- fecha: DATE (2026-02-20 a 2026-02-24)
- canal: VARCHAR (Television Nacional CH7, Mega CH9, Chilevision CH11, Canal 13, TV+)
- target: VARCHAR (HM 25++ AMB = adultos 25+)
- hora: INTEGER (0-29, formato 30h broadcasting)
- rating: DECIMAL (puntos de rating)
- timestamp: TIMESTAMP
- dia_semana: VARCHAR (Monday-Sunday)

Canales:
- TVN = Television Nacional CH7
- Mega = Mega CH9  
- CHV = Chilevision CH11

Prime time: hora >= 20 AND hora <= 23
Target principal: 'HM 25++ AMB'
"""


def generar_sql_con_claude(pregunta: str) -> str:
    """
    Genera SQL usando Claude (via prompt a OpenClaw agent)
    Este es un placeholder - el agente OpenClaw lo reemplazará con llamada real
    """
    # Este archivo será ejecutado POR el agente OpenClaw
    # que tiene acceso directo a Claude
    # Por ahora, retorno un placeholder que el agente reemplazará
    return "__CLAUDE_SQL_GENERATION__"


def analizar_con_claude(pregunta: str, sql: str, datos_df) -> str:
    """
    Análisis de resultados con Claude
    Placeholder - el agente OpenClaw lo reemplazará
    """
    return "__CLAUDE_ANALYSIS__"


def procesar_query(pregunta: str) -> dict:
    """
    Procesa una query: genera SQL, ejecuta, analiza
    """
    
    try:
        # NOTA: Estas funciones serán reemplazadas cuando el agente OpenClaw
        # ejecute este script, usando sus propias capacidades de Claude
        
        # 1. Generar SQL (el agente reemplazará esto)
        sql_query = generar_sql_simple(pregunta)
        
        # 2. Ejecutar
        resultado = conn.execute(sql_query).df()
        
        # 3. Analizar (el agente reemplazará esto) 
        respuesta = analizar_resultados_simple(pregunta, sql_query, resultado)
        
        return {
            "error": False,
            "pregunta": pregunta,
            "sql": sql_query,
            "respuesta": respuesta,
            "filas": len(resultado)
        }
        
    except Exception as e:
        return {
            "error": True,
            "mensaje": f"Error procesando query: {str(e)}",
            "pregunta": pregunta
        }


def generar_sql_simple(pregunta: str) -> str:
    """
    Fallback: genera SQL con reglas simples
    El agente OpenClaw reemplazará esto con Claude
    """
    pregunta_lower = pregunta.lower()
    
    # Mejor canal del período
    if any(palabra in pregunta_lower for palabra in ['mejor canal', 'quién ganó', 'líder']):
        return """
        SELECT 
            canal,
            ROUND(AVG(rating), 2) as rating_promedio,
            ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC
        LIMIT 5;
        """
    
    # TVN vs otro canal
    elif 'tvn' in pregunta_lower and ('vs' in pregunta_lower or 'versus' in pregunta_lower or 'comparar' in pregunta_lower):
        canal2 = 'Mega CH9'
        if 'chv' in pregunta_lower:
            canal2 = 'Chilevision CH11'
        elif '13' in pregunta_lower:
            canal2 = 'Canal 13'
            
        return f"""
        SELECT 
            canal,
            ROUND(AVG(rating), 2) as rating_promedio,
            ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE canal IN ('Television Nacional CH7', '{canal2}')
          AND target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC;
        """
    
    # Prime time
    elif 'prime' in pregunta_lower or '21' in pregunta_lower or '22' in pregunta_lower:
        return """
        SELECT 
            canal,
            ROUND(AVG(rating), 2) as rating_promedio,
            ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE hora >= 20 AND hora <= 23
          AND target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC;
        """
    
    # Default: ranking general
    else:
        return """
        SELECT 
            canal,
            ROUND(AVG(rating), 2) as rating_promedio
        FROM rating_minutal
        WHERE target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC
        LIMIT 5;
        """


def analizar_resultados_simple(pregunta: str, sql: str, datos_df) -> str:
    """
    Fallback: análisis simple de resultados
    El agente OpenClaw reemplazará esto con Claude
    """
    if len(datos_df) == 0:
        return "📊 No encontré datos para esa consulta."
    
    # Formatear resultados
    respuesta = "📊 *Resultados:*\n\n"
    
    for idx, row in datos_df.head(5).iterrows():
        canal = str(row['canal']).replace('Television Nacional CH7', 'TVN').replace('Mega CH9', 'Mega').replace('Chilevision CH11', 'CHV')
        
        if 'rating_promedio' in row:
            rating = row['rating_promedio']
            respuesta += f"• *{canal}*: {rating} pts"
            
            if 'rating_peak' in row:
                respuesta += f" (peak: {row['rating_peak']})"
            
            respuesta += "\n"
    
    return respuesta


def monitor_requests():
    """
    Monitorea archivo de requests y procesa queries
    """
    print("🔍 Query Processor iniciado")
    print(f"📂 Monitoreando: {REQUEST_FILE}")
    print(f"📊 Base de datos: {DB_PATH}\n")
    
    last_processed_time = 0
    
    while True:
        try:
            if REQUEST_FILE.exists():
                # Leer request
                with open(REQUEST_FILE, 'r') as f:
                    request = json.load(f)
                
                request_time = request.get('timestamp', 0)
                
                # Evitar procesar el mismo request múltiples veces
                if request_time > last_processed_time:
                    pregunta = request.get('pregunta', '')
                    print(f"📥 Nueva query: {pregunta}")
                    
                    # Procesar
                    response = procesar_query(pregunta)
                    
                    # Escribir respuesta
                    with open(RESPONSE_FILE, 'w') as f:
                        json.dump(response, f, indent=2)
                    
                    print(f"✅ Respuesta enviada ({response.get('filas', 0)} filas)\n")
                    
                    last_processed_time = request_time
            
            time.sleep(0.5)
            
        except KeyboardInterrupt:
            print("\n⏹️  Deteniendo monitor...")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            time.sleep(1)


if __name__ == "__main__":
    monitor_requests()
