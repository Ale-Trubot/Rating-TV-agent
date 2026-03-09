#!/usr/bin/env python3
"""
Smart SQL Generator - Convierte preguntas a SQL sin Claude API
Usa pattern matching inteligente + NLP básico
"""

import re
from datetime import datetime, timedelta

class SmartSQLGenerator:
    
    def __init__(self):
        # Mapeo de canales
        self.canales = {
            'tvn': 'Television Nacional CH7',
            'mega': 'Mega CH9',
            'chv': 'Chilevision CH11',
            'chilevision': 'Chilevision CH11',
            'canal 13': 'Canal 13',
            '13': 'Canal 13',
            'tv+': 'TV+',
            'tv mas': 'TV+'
        }
        
        # Mapeo de días
        self.dias = {
            'lunes': '2026-02-24',
            'viernes': '2026-02-21',
            'sabado': '2026-02-22',
            'sábado': '2026-02-22',
            'domingo': '2026-02-23',
            'jueves': '2026-02-20'
        }
        
        self.dias_semana_en = {
            'lunes': 'Monday',
            'martes': 'Tuesday',
            'miercoles': 'Wednesday',
            'miércoles': 'Wednesday',
            'jueves': 'Thursday',
            'viernes': 'Friday',
            'sabado': 'Saturday',
            'sábado': 'Saturday',
            'domingo': 'Sunday'
        }
    
    def generate(self, pregunta: str) -> tuple:
        """
        Genera SQL a partir de pregunta
        Retorna: (sql_query, query_type, metadata)
        """
        pregunta_lower = pregunta.lower()
        
        # Detectar tipo de query
        
        # 1. Consulta específica de día + hora
        if re.search(r'(lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo).*(a las|las) (\d{1,2})', pregunta_lower):
            return self._query_dia_hora(pregunta_lower)
        
        # 2. "Cuándo bajó/subió" (busca cambios/tendencias)
        if re.search(r'cu[aá]ndo.*(baj[oó]|sub.*|empez.*|termin.*)', pregunta_lower):
            return self._query_cuando_cambio(pregunta_lower)
        
        # 3. "Cómo le fue esta semana/período"
        if re.search(r'c[oó]mo.*(esta semana|este per.*odo|estos d.*as)', pregunta_lower):
            return self._query_resumen_periodo(pregunta_lower)
        
        # 4. Peak/máximo de un período
        if re.search(r'(peak|pico|m[aá]ximo|mejor momento).*(s[aá]bado|domingo|lunes|fin de semana)', pregunta_lower):
            return self._query_peak_periodo(pregunta_lower)
        
        # 5. Mejor día de un canal
        if re.search(r'(mejor d.*a|qu[eé] d.*a.*mejor|cu[aá]ndo.*mejor)', pregunta_lower):
            return self._query_mejor_dia(pregunta_lower)
        
        # 6. Prime time
        if 'prime' in pregunta_lower or '21' in pregunta or '22' in pregunta:
            return self._query_prime_time(pregunta_lower)
        
        # 7. Comparación canales
        if ' vs ' in pregunta_lower or 'versus' in pregunta_lower or 'comparar' in pregunta_lower:
            return self._query_comparacion(pregunta_lower)
        
        # 8. Ranking/Mejor canal
        if re.search(r'(mejor canal|qui[eé]n gan[oó]|l.*der|ranking)', pregunta_lower):
            return self._query_ranking_canales(pregunta_lower)
        
        # Default: ranking general
        return self._query_ranking_canales(pregunta_lower)
    
    def _extraer_canal(self, texto: str) -> str:
        """Extrae nombre de canal del texto"""
        for key, nombre in self.canales.items():
            if key in texto:
                return nombre
        return 'Television Nacional CH7'  # Default TVN
    
    def _extraer_dia(self, texto: str) -> str:
        """Extrae fecha del texto"""
        for dia, fecha in self.dias.items():
            if dia in texto:
                return fecha
        return None
    
    def _extraer_hora(self, texto: str) -> int:
        """Extrae hora del texto"""
        match = re.search(r'(\d{1,2})\s*(horas?|hs?|:)?', texto)
        if match:
            return int(match.group(1))
        return None
    
    def _query_dia_hora(self, pregunta: str) -> tuple:
        """Query para día y hora específicos"""
        dia = self._extraer_dia(pregunta)
        hora = self._extraer_hora(pregunta)
        
        if not dia or hora is None:
            return self._query_ranking_canales(pregunta)
        
        sql = f"""
        SELECT 
            canal,
            hora,
            ROUND(AVG(rating), 2) as rating_promedio,
            ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE fecha = '{dia}'
          AND hora = {hora}
          AND target = 'HM 25++ AMB'
        GROUP BY canal, hora
        ORDER BY rating_promedio DESC
        LIMIT 5;
        """
        
        return (sql, 'dia_hora', {'dia': dia, 'hora': hora})
    
    def _query_cuando_cambio(self, pregunta: str) -> tuple:
        """Query para detectar cuándo cambió el rating"""
        canal = self._extraer_canal(pregunta)
        
        # Buscar patrón temporal alrededor de noticias (21:00 típicamente)
        sql = f"""
        SELECT 
            fecha,
            hora,
            ROUND(AVG(rating), 2) as rating_promedio
        FROM rating_minutal
        WHERE canal = '{canal}'
          AND target = 'HM 25++ AMB'
          AND hora BETWEEN 20 AND 23
        GROUP BY fecha, hora
        ORDER BY fecha, hora;
        """
        
        return (sql, 'cambio_temporal', {'canal': canal})
    
    def _query_resumen_periodo(self, pregunta: str) -> tuple:
        """Query para resumen del período"""
        canal = self._extraer_canal(pregunta)
        
        sql = f"""
        SELECT 
            fecha,
            dia_semana,
            ROUND(AVG(rating), 2) as rating_promedio,
            ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE canal = '{canal}'
          AND target = 'HM 25++ AMB'
        GROUP BY fecha, dia_semana
        ORDER BY fecha;
        """
        
        return (sql, 'resumen_periodo', {'canal': canal})
    
    def _query_peak_periodo(self, pregunta: str) -> tuple:
        """Query para peak de un período"""
        dia = self._extraer_dia(pregunta)
        
        if dia:
            sql = f"""
            SELECT 
                canal,
                hora,
                ROUND(MAX(rating), 2) as rating_peak,
                minuto
            FROM rating_minutal
            WHERE fecha = '{dia}'
              AND target = 'HM 25++ AMB'
            GROUP BY canal, hora, minuto
            ORDER BY rating_peak DESC
            LIMIT 10;
            """
            return (sql, 'peak_dia', {'dia': dia})
        else:
            # Peak de todo el período
            sql = """
            SELECT 
                canal,
                fecha,
                hora,
                ROUND(MAX(rating), 2) as rating_peak
            FROM rating_minutal
            WHERE target = 'HM 25++ AMB'
            GROUP BY canal, fecha, hora
            ORDER BY rating_peak DESC
            LIMIT 10;
            """
            return (sql, 'peak_periodo', {})
    
    def _query_mejor_dia(self, pregunta: str) -> tuple:
        """Query para mejor día de un canal"""
        canal = self._extraer_canal(pregunta)
        
        # Detectar si es prime time
        es_prime = 'prime' in pregunta or 'horario estelar' in pregunta or 'noche' in pregunta
        
        if es_prime:
            sql = f"""
            SELECT 
                fecha,
                dia_semana,
                ROUND(AVG(rating), 2) as rating_promedio,
                ROUND(MAX(rating), 2) as rating_peak
            FROM rating_minutal
            WHERE canal = '{canal}'
              AND target = 'HM 25++ AMB'
              AND hora >= 20 AND hora <= 23
            GROUP BY fecha, dia_semana
            ORDER BY rating_promedio DESC
            LIMIT 5;
            """
        else:
            sql = f"""
            SELECT 
                fecha,
                dia_semana,
                ROUND(AVG(rating), 2) as rating_promedio,
                ROUND(MAX(rating), 2) as rating_peak
            FROM rating_minutal
            WHERE canal = '{canal}'
              AND target = 'HM 25++ AMB'
            GROUP BY fecha, dia_semana
            ORDER BY rating_promedio DESC
            LIMIT 5;
            """
        
        return (sql, 'mejor_dia', {'canal': canal, 'prime': es_prime})
    
    def _query_prime_time(self, pregunta: str) -> tuple:
        """Query para prime time"""
        sql = """
        SELECT 
            canal,
            ROUND(AVG(rating), 2) as rating_promedio,
            ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE hora >= 20 AND hora <= 23
          AND target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC
        LIMIT 5;
        """
        
        return (sql, 'prime_time', {})
    
    def _query_comparacion(self, pregunta: str) -> tuple:
        """Query para comparación entre canales"""
        # Extraer canales mencionados
        canales_encontrados = []
        for key, nombre in self.canales.items():
            if key in pregunta:
                canales_encontrados.append(nombre)
        
        if len(canales_encontrados) < 2:
            # Agregar TVN por default si solo se mencionó un canal
            if 'Television Nacional CH7' not in canales_encontrados:
                canales_encontrados.insert(0, 'Television Nacional CH7')
            if len(canales_encontrados) < 2:
                canales_encontrados.append('Mega CH9')
        
        canales_str = "', '".join(canales_encontrados[:2])
        
        sql = f"""
        SELECT 
            canal,
            ROUND(AVG(rating), 2) as rating_promedio,
            ROUND(MAX(rating), 2) as rating_peak,
            COUNT(*) as minutos_medidos
        FROM rating_minutal
        WHERE canal IN ('{canales_str}')
          AND target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC;
        """
        
        return (sql, 'comparacion', {'canales': canales_encontrados})
    
    def _query_ranking_canales(self, pregunta: str) -> tuple:
        """Query para ranking de canales"""
        sql = """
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
        
        return (sql, 'ranking', {})


# Test
if __name__ == "__main__":
    gen = SmartSQLGenerator()
    
    tests = [
        "Que fue lo mas visto el lunes a las 22 horas",
        "Cuando bajó el rating de TVN cuando empezaron las noticias",
        "Como le fue a TVN esta semana",
        "Cuál fue el peak del sábado",
        "Qué día tuvo TVN su mejor momento en prime time"
    ]
    
    for pregunta in tests:
        sql, tipo, meta = gen.generate(pregunta)
        print(f"\n📝 Pregunta: {pregunta}")
        print(f"🏷️  Tipo: {tipo}")
        print(f"📊 SQL:\n{sql}")
        print("-" * 80)
