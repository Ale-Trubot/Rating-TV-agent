"""
Query templates predefinidas para queries comunes
Fallback cuando GPT-4 genera SQL defectuoso
"""

TEMPLATES = {
    'mejor_canal': """
        SELECT canal, 
               ROUND(AVG(rating), 2) as rating_promedio,
               ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC
        LIMIT 5;
    """,
    
    'tvn_vs_mega': """
        SELECT canal,
               ROUND(AVG(rating), 2) as rating_promedio,
               ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE canal IN ('Television Nacional CH7', 'Mega CH9')
          AND target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC;
    """,
    
    'prime_time': """
        SELECT canal,
               ROUND(AVG(rating), 2) as rating_promedio,
               ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE hora >= 20 AND hora <= 23
          AND target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC
        LIMIT 5;
    """,
    
    'peak_dia': """
        SELECT canal,
               fecha,
               hora,
               ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE target = 'HM 25++ AMB'
        GROUP BY canal, fecha, hora
        ORDER BY rating_peak DESC
        LIMIT 10;
    """,
    
    'mejor_dia_tvn': """
        SELECT fecha,
               dia_semana,
               ROUND(AVG(rating), 2) as rating_promedio,
               ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE canal = 'Television Nacional CH7'
          AND target = 'HM 25++ AMB'
        GROUP BY fecha, dia_semana
        ORDER BY rating_promedio DESC
        LIMIT 5;
    """
}

def detectar_template(pregunta: str) -> str:
    """
    Detecta si la pregunta coincide con un template común
    """
    pregunta_lower = pregunta.lower()
    
    # Mejor canal
    if any(palabra in pregunta_lower for palabra in ['mejor canal', 'quien gano', 'lider', 'ranking']):
        return TEMPLATES['mejor_canal']
    
    # TVN vs Mega
    if 'tvn' in pregunta_lower and 'mega' in pregunta_lower:
        return TEMPLATES['tvn_vs_mega']
    
    # Prime time
    if 'prime' in pregunta_lower or 'horario estelar' in pregunta_lower:
        return TEMPLATES['prime_time']
    
    # Peak/máximo
    if any(palabra in pregunta_lower for palabra in ['peak', 'pico', 'maximo']):
        return TEMPLATES['peak_dia']
    
    # Mejor día TVN
    if 'tvn' in pregunta_lower and any(palabra in pregunta_lower for palabra in ['mejor dia', 'mejor fecha']):
        return TEMPLATES['mejor_dia_tvn']
    
    return None
