#!/usr/bin/env python3
"""
Rating TV Agent - Versión simplificada con reglas SQL
"""
import duckdb
import os
import re
from datetime import datetime

class RatingAgentSimple:
    def __init__(self):
        base_path = os.path.expanduser('~/.openclaw/workspace/rating-tv-agent')
        self.db_path = f'{base_path}/data/rating_tv.db'
        self.conn = duckdb.connect(self.db_path, read_only=True)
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
        
        return {
            'stats': stats,
            'canales': [c[0] for c in canales],
            'canal_map': {
                'tvn': 'Television Nacional CH7',
                'mega': 'Mega CH9',
                'chv': 'Chilevision CH11',
                'canal 13': 'Canal 13',
                'tv+': 'TV+',
            }
        }
    
    def query(self, pregunta: str, verbose: bool = True) -> dict:
        """
        Procesa pregunta y genera respuesta
        """
        if verbose:
            print(f"\n🔍 Pregunta: {pregunta}\n")
        
        # Generar SQL usando templates
        sql = self._generate_sql(pregunta)
        if verbose:
            print(f"📝 SQL generado:\n{sql}\n")
        
        # Ejecutar query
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
        
        # Generar respuesta textual
        respuesta = self._format_response(pregunta, sql, resultado)
        
        return {
            'pregunta': pregunta,
            'sql': sql,
            'datos': resultado,
            'respuesta': respuesta
        }
    
    def _generate_sql(self, pregunta: str) -> str:
        """Genera SQL usando reglas y templates"""
        pregunta_lower = pregunta.lower()
        
        # Target por defecto
        target = "'HM 25++ AMB'"
        
        # Detectar fecha
        fecha_filter = ""
        if '23 de febrero' in pregunta_lower or '23-02' in pregunta_lower:
            fecha_filter = "WHERE fecha = '2026-02-23'"
        elif '24 de febrero' in pregunta_lower or '24-02' in pregunta_lower or 'lunes' in pregunta_lower:
            fecha_filter = "WHERE fecha = '2026-02-24'"
        elif '20 de febrero' in pregunta_lower or '20-02' in pregunta_lower or 'jueves' in pregunta_lower:
            fecha_filter = "WHERE fecha = '2026-02-20'"
        elif '21 de febrero' in pregunta_lower or '21-02' in pregunta_lower or 'viernes' in pregunta_lower:
            fecha_filter = "WHERE fecha = '2026-02-21'"
        elif '22 de febrero' in pregunta_lower or '22-02' in pregunta_lower or 'sábado' in pregunta_lower or 'sabado' in pregunta_lower:
            fecha_filter = "WHERE fecha = '2026-02-22'"
        
        # Detectar canales específicos
        canales_mencionados = []
        for key, value in self.schema['canal_map'].items():
            if key in pregunta_lower:
                canales_mencionados.append(value)
        
        # Prime time
        prime_time_filter = ""
        if 'prime' in pregunta_lower or 'horario estelar' in pregunta_lower:
            prime_time_filter = "AND hora >= 20 AND hora <= 23"
        
        # Queries predefinidas
        
        # Rating promedio por canal
        if 'mejor rating promedio' in pregunta_lower or 'mejor canal' in pregunta_lower:
            canal_filter = ""
            if canales_mencionados:
                canal_list = "', '".join(canales_mencionados)
                canal_filter = f"AND canal IN ('{canal_list}')"
            
            where_clause = f"{fecha_filter if fecha_filter else 'WHERE'}"
            if fecha_filter:
                where_clause += f" AND target = {target}"
            else:
                where_clause += f" target = {target}"
            
            if canal_filter:
                where_clause = where_clause.replace(f"target = {target}", "")
                where_clause += f" {canal_filter} AND target = {target}"
            
            return f"""
SELECT 
    canal,
    ROUND(AVG(rating), 2) as rating_promedio,
    ROUND(MIN(rating), 2) as rating_min,
    ROUND(MAX(rating), 2) as rating_max
FROM rating_minutal
{where_clause}
{prime_time_filter}
GROUP BY canal
ORDER BY rating_promedio DESC
"""
        
        # Comparación entre canales
        elif ('vs' in pregunta_lower or 'comparar' in pregunta_lower or 'compara' in pregunta_lower) and len(canales_mencionados) >= 2:
            canal_list = "', '".join(canales_mencionados)
            return f"""
SELECT 
    canal,
    ROUND(AVG(rating), 2) as rating_promedio,
    COUNT(*) as minutos_medidos
FROM rating_minutal
WHERE canal IN ('{canal_list}')
{f"AND {fecha_filter.replace('WHERE ', '')}" if fecha_filter else ""}
AND target = {target}
{prime_time_filter}
GROUP BY canal
ORDER BY rating_promedio DESC
"""
        
        # Mejor día de un canal
        elif 'mejor día' in pregunta_lower or 'qué día' in pregunta_lower:
            canal_filter = ""
            if canales_mencionados:
                canal_filter = f"AND canal = '{canales_mencionados[0]}'"
            
            return f"""
SELECT 
    fecha,
    dia_semana,
    canal,
    ROUND(AVG(rating), 2) as rating_promedio,
    ROUND(MAX(rating), 2) as rating_peak
FROM rating_minutal
WHERE target = {target}
{canal_filter}
{prime_time_filter}
GROUP BY fecha, dia_semana, canal
ORDER BY rating_promedio DESC
LIMIT 5
"""
        
        # Default: top canales en período completo
        else:
            return f"""
SELECT 
    canal,
    ROUND(AVG(rating), 2) as rating_promedio,
    COUNT(DISTINCT fecha) as dias_medidos
FROM rating_minutal
WHERE target = {target}
{prime_time_filter}
GROUP BY canal
ORDER BY rating_promedio DESC
"""
    
    def _format_response(self, pregunta, sql, datos):
        """Formatea respuesta en texto"""
        if len(datos) == 0:
            return "❌ No se encontraron datos para esta consulta."
        
        # Construir respuesta según tipo de datos
        response_lines = []
        
        if 'canal' in datos.columns:
            if 'rating_promedio' in datos.columns:
                response_lines.append("📊 **Resultados de Rating:**\n")
                for idx, row in datos.iterrows():
                    canal = row['canal']
                    rating = row['rating_promedio']
                    
                    # Emoji según posición
                    emoji = "🥇" if idx == 0 else "🥈" if idx == 1 else "🥉" if idx == 2 else "📺"
                    
                    line = f"{emoji} **{canal}**: {rating} pts"
                    
                    if 'rating_max' in row:
                        line += f" (peak: {row['rating_max']} pts)"
                    
                    response_lines.append(line)
        
        if 'fecha' in datos.columns and 'dia_semana' in datos.columns:
            response_lines.append("\n📅 **Por Fecha:**\n")
            for idx, row in datos.iterrows():
                fecha = row['fecha']
                dia = row['dia_semana']
                rating = row['rating_promedio']
                
                emoji = "🥇" if idx == 0 else "📅"
                response_lines.append(f"{emoji} {dia} {fecha}: {rating} pts")
        
        # Insights básicos
        if len(datos) >= 2:
            top = datos.iloc[0]
            segundo = datos.iloc[1]
            
            if 'rating_promedio' in datos.columns:
                diff = top['rating_promedio'] - segundo['rating_promedio']
                response_lines.append(f"\n💡 **Insight:** El líder supera al segundo lugar por {diff:.2f} puntos de rating.")
        
        return "\n".join(response_lines)
    
    def close(self):
        """Cierra conexión a BD"""
        self.conn.close()


def main():
    """Tests del agente"""
    print("🤖 Rating TV Agent - Tests (Versión Simplificada)\n")
    
    agent = RatingAgentSimple()
    
    # Queries de prueba
    tests = [
        "¿Cuál fue el canal con mejor rating promedio el 23 de febrero?",
        "¿Cómo le fue a TVN vs Mega el lunes 24 de febrero?",
        "¿Qué día tuvo TVN su mejor rating en prime time?",
        "¿Cuál fue el mejor canal en todo el período?",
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
