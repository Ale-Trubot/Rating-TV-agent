#!/usr/bin/env python3
"""
Rating TV Agent - Agente conversacional para análisis de rating
"""
import duckdb
import anthropic
import os
from datetime import datetime

class RatingAgent:
    def __init__(self):
        base_path = os.path.expanduser('~/.openclaw/workspace/rating-tv-agent')
        self.db_path = f'{base_path}/data/rating_tv.db'
        self.conn = duckdb.connect(self.db_path, read_only=True)
        
        # API key de Claude
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY no está configurada")
        
        self.claude = anthropic.Anthropic(api_key=api_key)
        self.schema = self._get_schema()
    
    def _get_schema(self):
        """Obtiene schema y stats de la BD"""
        stats = self.conn.execute("""
            SELECT 
                COUNT(*) as total_filas,
                COUNT(DISTINCT fecha) as dias,
                COUNT(DISTINCT canal) as canales,
                COUNT(DISTINCT target) as targets,
                MIN(fecha) as fecha_inicio,
                MAX(fecha) as fecha_fin
            FROM rating_minutal
        """).fetchone()
        
        canales = self.conn.execute("""
            SELECT DISTINCT canal 
            FROM rating_minutal 
            ORDER BY canal
        """).fetchall()
        
        targets_top = self.conn.execute("""
            SELECT DISTINCT target 
            FROM rating_minutal 
            ORDER BY target
            LIMIT 10
        """).fetchall()
        
        return {
            'stats': stats,
            'canales': [c[0] for c in canales],
            'targets_ejemplo': [t[0] for t in targets_top],
            'targets_principales': [
                'HM 25++ AMB',  # Adultos 25+ Ambos sexos
                'HM 18-49 AMB',  # Adultos 18-49
                'DDC AMB',  # Derechohabientes (target comercial)
            ]
        }
    
    def query(self, pregunta: str, verbose: bool = True) -> dict:
        """
        Procesa pregunta natural, genera SQL, ejecuta y analiza
        """
        if verbose:
            print(f"\n🔍 Pregunta: {pregunta}\n")
        
        # Paso 1: Natural language → SQL
        sql = self._natural_to_sql(pregunta)
        if verbose:
            print(f"📝 SQL generado:\n{sql}\n")
        
        # Paso 2: Ejecutar query
        try:
            resultado = self.conn.execute(sql).df()
            if verbose:
                print(f"✅ Resultado: {len(resultado)} filas\n")
        except Exception as e:
            return {
                'error': True,
                'mensaje': f"Error ejecutando query: {e}",
                'sql': sql
            }
        
        # Paso 3: Claude analiza
        respuesta = self._analizar_con_claude(pregunta, sql, resultado)
        
        return {
            'pregunta': pregunta,
            'sql': sql,
            'datos': resultado,
            'respuesta': respuesta
        }
    
    def _natural_to_sql(self, pregunta: str) -> str:
        """Convierte pregunta a SQL usando Claude"""
        
        schema_context = f"""
SCHEMA BASE DE DATOS:

Tabla: rating_minutal
Columnas:
  - fecha: DATE (2026-02-20 a 2026-02-24)
  - canal: VARCHAR (valores: {', '.join(self.schema['canales'])})
  - codigo_canal: INTEGER
  - target: VARCHAR (ej: {', '.join(self.schema['targets_principales'])})
  - muestra: VARCHAR
  - minuto: VARCHAR (formato 30h: "00:00" a "29:59")
  - rating: DECIMAL (rating punto)
  - timestamp: TIMESTAMP (fecha + hora real)
  - hora: INTEGER (0-29, formato 30h)
  - dia_semana: VARCHAR (Monday, Tuesday, etc.)

IMPORTANTE:
- Rating es punto de rating (ej: 5.5 = 5.5 puntos)
- Hora usa formato 30h (00:00 a 29:59, cruzando medianoche)
- Para promedios usa AVG(rating)
- Para share: (rating_canal / SUM(rating_todos)) * 100
- Target más usado: 'HM 25++ AMB' (adultos 25+)
- TVN es: 'Television Nacional CH7'
- Prime time: hora >= 20 AND hora <= 23

FECHAS DISPONIBLES: 
- 2026-02-20 (jueves)
- 2026-02-21 (viernes)
- 2026-02-22 (sábado)
- 2026-02-23 (domingo)
- 2026-02-24 (lunes)

EJEMPLOS SQL:
-- Rating promedio por canal
SELECT canal, AVG(rating) as rating_prom
FROM rating_minutal
WHERE target = 'HM 25++ AMB'
GROUP BY canal
ORDER BY rating_prom DESC;

-- Mejor programa de TVN
SELECT fecha, hora, MAX(rating) as rating_peak
FROM rating_minutal
WHERE canal = 'Television Nacional CH7' AND target = 'HM 25++ AMB'
GROUP BY fecha, hora
ORDER BY rating_peak DESC
LIMIT 10;
        """
        
        prompt = f"""{schema_context}

PREGUNTA DEL USUARIO:
{pregunta}

Genera una query SQL (DuckDB syntax) que responda la pregunta.

REGLAS:
1. Usa SOLO columnas que existan en el schema
2. Si no especifican target, usa 'HM 25++ AMB'
3. Para fechas usa formato 'YYYY-MM-DD'
4. Para promedios de rating usa AVG(rating)
5. Ordena resultados de forma lógica
6. Limita a 20 filas si es un ranking
7. Usa nombres de canal exactos del schema

Devuelve SOLO el SQL, sin explicaciones ni markdown.
"""
        
        response = self.claude.messages.create(
            model="claude-sonnet-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000
        )
        
        sql = response.content[0].text.strip()
        # Limpiar markdown si lo incluyó
        sql = sql.replace('```sql', '').replace('```', '').strip()
        return sql
    
    def _analizar_con_claude(self, pregunta, sql, datos):
        """Claude analiza resultados y genera respuesta"""
        
        # Formatear datos para Claude
        if len(datos) <= 30:
            datos_str = datos.to_markdown()
        else:
            datos_str = datos.head(20).to_markdown() + f"\n\n(Mostrando 20 de {len(datos)} filas)"
        
        prompt = f"""Eres un analista de rating de televisión en Chile, trabajando para TVN.

PREGUNTA DEL USUARIO:
{pregunta}

QUERY EJECUTADA:
{sql}

DATOS OBTENIDOS:
{datos_str}

CONTEXTO:
- TVN es nuestro canal (Television Nacional CH7)
- Competencia: Mega, CHV, Canal 13, TV+
- Período: 20-24 febrero 2026 (jueves a lunes)
- Target principal: HM 25++ AMB (adultos 25+)

TAREA:
1. Responde la pregunta de forma ejecutiva y clara
2. Agrega 2-3 insights relevantes o hallazgos interesantes
3. Si ves anomalías, tendencias o datos destacables, menciónalo
4. Usa emojis para visualizar (📊📈📉💡⚠️✅🎯)
5. Si procede, sugiere análisis adicionales

TONO: Profesional pero conversacional. Destinatario: equipo de programación TVN.

FORMATO: 
- Usa bullet lists cuando sea apropiado
- NO uses tablas markdown (solo bullet lists)
- Sé conciso pero informativo
"""
        
        response = self.claude.messages.create(
            model="claude-sonnet-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000
        )
        
        return response.content[0].text
    
    def close(self):
        """Cierra conexión a BD"""
        self.conn.close()


def main():
    """Tests del agente"""
    print("🤖 Rating TV Agent - Tests\n")
    
    agent = RatingAgent()
    
    # Queries de prueba
    tests = [
        "¿Cuál fue el canal con mejor rating promedio el 23 de febrero?",
        "¿Cómo le fue a TVN vs Mega el lunes 24 de febrero?",
        "¿Qué día tuvo TVN su mejor rating en prime time (20-23h)?",
    ]
    
    for i, pregunta in enumerate(tests, 1):
        print(f"\n{'='*80}")
        print(f"TEST {i}/{len(tests)}")
        print(f"{'='*80}")
        
        resultado = agent.query(pregunta, verbose=True)
        
        if not resultado.get('error'):
            print("\n📋 RESPUESTA DEL AGENTE:")
            print("─" * 80)
            print(resultado['respuesta'])
        else:
            print(f"\n❌ ERROR: {resultado['mensaje']}")
        
        print(f"\n{'='*80}\n")
    
    agent.close()
    print("✅ Tests completados!")


if __name__ == "__main__":
    main()
