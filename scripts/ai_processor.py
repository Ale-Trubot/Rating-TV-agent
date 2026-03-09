#!/usr/bin/env python3
"""
AI Processor - Procesa requests del bot con GPT-4
Text-to-SQL + Análisis inteligente
"""

import os
import json
import time
import duckdb
from pathlib import Path
from openai import OpenAI
from query_templates import detectar_template

# Paths
BASE_DIR = Path.home() / ".openclaw/workspace/rating-tv-agent"
REQUEST_DIR = BASE_DIR / "requests"
DB_PATH = BASE_DIR / "data/rating_tv.db"

# OpenAI client
client = OpenAI()  # Usa OPENAI_API_KEY del environment

# Schema info
SCHEMA_INFO = """
Tabla: rating_minutal

Columnas:
- fecha: DATE (2026-02-20 a 2026-02-24, actualización diaria)
- canal: VARCHAR (Television Nacional CH7, Mega CH9, Chilevision CH11, Canal 13, TV+)
- target: VARCHAR (HM 25++ AMB = adultos 25+, target principal)
- hora: INTEGER (0-29, formato broadcasting 30h)
- minuto: VARCHAR (00:00 a 29:59)  
- rating: DECIMAL (puntos de rating)
- timestamp: TIMESTAMP
- dia_semana: VARCHAR (Monday-Sunday)

Mapeo canales:
- TVN = Television Nacional CH7
- Mega = Mega CH9
- CHV = Chilevision CH11

Defaults:
- Target: 'HM 25++ AMB' si no se especifica
- Prime time: hora >= 20 AND hora <= 23
- Para promedios: ROUND(AVG(rating), 2)
- Para share: (rating / SUM(rating_total)) * 100
"""


def generar_sql(pregunta: str) -> str:
    """Genera SQL usando GPT-4"""
    
    # Limpiar caracteres problemáticos
    pregunta_limpia = pregunta.replace('¿', '').replace('?', '').strip()
    
    prompt = f"""Eres un experto en SQL para DuckDB (análisis de rating de TV).

SCHEMA:
{SCHEMA_INFO}

PREGUNTA: {pregunta_limpia}

REGLAS CRÍTICAS:
1. TODAS las columnas en SELECT que no estén en funciones agregadas (AVG, MAX, SUM, etc.) DEBEN estar en GROUP BY
2. Si usas fecha en SELECT con agregaciones, DEBES incluirla en GROUP BY
3. Para CTEs (WITH), asegura que las columnas estén correctamente agrupadas
4. Si no se especifica target, usa WHERE target = 'HM 25++ AMB'
5. Para promedios: ROUND(AVG(rating), 2)
6. Ordena con ORDER BY lógico
7. Limita a 20 filas máximo con LIMIT

EJEMPLOS CORRECTOS:

-- Ranking simple
SELECT canal, ROUND(AVG(rating), 2) as avg_rating
FROM rating_minutal
WHERE target = 'HM 25++ AMB'
GROUP BY canal
ORDER BY avg_rating DESC
LIMIT 5;

-- Con fecha (fecha DEBE estar en GROUP BY)
SELECT fecha, canal, ROUND(AVG(rating), 2) as avg_rating
FROM rating_minutal
WHERE target = 'HM 25++ AMB'
GROUP BY fecha, canal
ORDER BY fecha, avg_rating DESC;

RESPONDE SOLO EL SQL, SIN ```sql NI EXPLICACIONES.
"""
    
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "Eres un experto en SQL para análisis de rating de TV."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.1,
        max_tokens=500
    )
    
    sql = response.choices[0].message.content.strip()
    
    # Limpiar markdown si lo incluyó
    sql = sql.replace('```sql', '').replace('```', '').strip()
    
    return sql


def analizar_resultados(pregunta: str, sql: str, datos_df) -> str:
    """Analiza resultados con GPT-4"""
    
    # Formatear datos para GPT
    if len(datos_df) == 0:
        datos_str = "[Sin resultados]"
    elif len(datos_df) <= 20:
        datos_str = datos_df.to_string()
    else:
        datos_str = datos_df.head(20).to_string() + f"\n\n[Mostrando 20 de {len(datos_df)} filas]"
    
    # Detectar si pide análisis/insights explícitamente
    pregunta_lower = pregunta.lower()
    pide_insights = any(palabra in pregunta_lower for palabra in [
        'insight', 'análisis', 'analiza', 'dame', 'contexto', 
        'recomendación', 'evalúa', 'qué opinas', 'resumen ejecutivo'
    ])
    
    if pide_insights:
        # Respuesta completa con análisis
        prompt = f"""Eres un analista de rating de televisión para TVN Chile.

PREGUNTA: {pregunta}
SQL: {sql}
DATOS: {datos_str}

Responde con análisis completo: datos + insights + contexto.
Usa emojis, bullet lists. Máximo 400 palabras."""
    else:
        # Respuesta concisa y directa
        prompt = f"""Eres un analista de rating de televisión para TVN Chile.

PREGUNTA: {pregunta}
SQL: {sql}
DATOS: {datos_str}

IMPORTANTE: Responde SOLO lo que se pregunta. Sin insights adicionales, sin contexto extra, sin recomendaciones.

FORMATO:
- Directo y conciso
- Usa emojis para rankings (🥇🥈🥉📺)
- Bullet list simple
- Máximo 150 palabras
- NO agregues secciones de "Insights" o "Contexto" a menos que se pidan

Ejemplo:
Pregunta: "¿Cuál fue el mejor canal?"
Respuesta: "🥇 Mega: 4.13 pts
🥈 CHV: 2.20 pts  
🥉 Canal 13: 1.63 pts"

Responde SOLO lo preguntado.
"""
    
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "Eres un analista senior de rating de TV con expertise en el mercado chileno."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3,
        max_tokens=800
    )
    
    return response.choices[0].message.content.strip()


def procesar_request(request_id: str, pregunta: str) -> str:
    """Procesa un request completo con retry y fallback a templates"""
    
    # Intentar con template predefinido primero
    template_sql = detectar_template(pregunta)
    if template_sql:
        try:
            print(f"  📋 Usando template predefinido...")
            conn = duckdb.connect(str(DB_PATH), read_only=True)
            resultado = conn.execute(template_sql.strip()).df()
            conn.close()
            print(f"  ✅ Template ejecutado: {len(resultado)} filas")
            
            respuesta = analizar_resultados(pregunta, template_sql, resultado)
            return respuesta
        except Exception as e:
            print(f"  ⚠️  Template falló: {e}, intentando con GPT-4...")
    
    # Si no hay template o falló, intentar con GPT-4
    max_intentos = 2
    
    for intento in range(max_intentos):
        try:
            print(f"  📝 Generando SQL con GPT-4 (intento {intento+1}/{max_intentos})...")
            sql = generar_sql(pregunta)
            print(f"  ✅ SQL: {sql[:100]}...")
            
            print(f"  🔍 Ejecutando query...")
            conn = duckdb.connect(str(DB_PATH), read_only=True)
            resultado = conn.execute(sql).df()
            conn.close()
            print(f"  ✅ Resultado: {len(resultado)} filas")
            
            print(f"  🤖 Analizando con GPT-4...")
            respuesta = analizar_resultados(pregunta, sql, resultado)
            print(f"  ✅ Análisis completado")
            
            return respuesta
            
        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ Error en intento {intento+1}: {error_msg[:100]}...")
            
            # Si es el último intento, devolver error amigable
            if intento == max_intentos - 1:
                # Analizar tipo de error
                if "Binder Error" in error_msg or "GROUP BY" in error_msg:
                    return "❌ No pude generar una consulta SQL válida para esa pregunta.\n\n💡 Intenta reformularla de forma más simple, por ejemplo:\n• \"¿Mejor canal el lunes?\"\n• \"Rating de TVN vs Mega\"\n• \"Peak del sábado\""
                elif "Parser Error" in error_msg:
                    return "❌ Hubo un problema interpretando tu pregunta.\n\n💡 Intenta usar texto simple sin caracteres especiales."
                else:
                    return f"❌ Error técnico: {error_msg[:200]}\n\nIntenta reformular la pregunta."
            
            # Esperar un poco antes del retry
            import time
            time.sleep(1)


def monitor_requests():
    """Monitorea requests del bot"""
    
    print("🤖 AI Processor iniciado")
    print(f"📂 Request dir: {REQUEST_DIR}")
    print(f"📊 Database: {DB_PATH}")
    print(f"🧠 AI: GPT-4o (OpenAI)")
    print("")
    
    REQUEST_DIR.mkdir(parents=True, exist_ok=True)
    
    last_processed = {}
    
    while True:
        try:
            pending_file = REQUEST_DIR / "_PENDING.json"
            
            if pending_file.exists():
                # Leer pending
                with open(pending_file, 'r') as f:
                    pending = json.load(f)
                
                request_id = pending.get('request_id')
                
                # Evitar procesar duplicados
                if request_id and request_id not in last_processed:
                    request_file = REQUEST_DIR / f"query_{request_id}.txt"
                    
                    if request_file.exists():
                        # Leer pregunta
                        with open(request_file, 'r') as f:
                            pregunta = f.read().strip()
                        
                        print(f"\n📥 Request #{request_id}")
                        print(f"  ❓ {pregunta}")
                        
                        # Procesar
                        respuesta = procesar_request(request_id, pregunta)
                        
                        # Escribir respuesta
                        response_file = REQUEST_DIR / f"response_{request_id}.txt"
                        with open(response_file, 'w') as f:
                            f.write(respuesta)
                        
                        print(f"  ✅ Respuesta enviada al bot\n")
                        
                        # Marcar como procesado
                        last_processed[request_id] = time.time()
                        
                        # Limpiar pending
                        pending_file.unlink()
                        
                        # Limpiar cache viejo (>5min)
                        current_time = time.time()
                        last_processed = {
                            rid: ts for rid, ts in last_processed.items()
                            if current_time - ts < 300
                        }
            
            time.sleep(0.5)
            
        except KeyboardInterrupt:
            print("\n⏹️  Deteniendo AI Processor...")
            break
        except Exception as e:
            print(f"❌ Error en monitor: {e}")
            time.sleep(2)


if __name__ == "__main__":
    monitor_requests()
