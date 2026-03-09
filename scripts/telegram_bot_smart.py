#!/usr/bin/env python3
"""
Bot de Telegram para Rating TV Agent - Versión Smart
Usa Smart SQL Generator para entender preguntas complejas
"""

import os
import sys
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import duckdb
import pandas as pd

# Importar generador inteligente
from smart_sql_generator import SmartSQLGenerator

# Token del bot
BOT_TOKEN = "8650276655:AAHn6Th0KEPgu-F8VKsyCenQawvELdJ1yNc"

# Ruta a la base de datos
DB_PATH = os.path.expanduser("~/.openclaw/workspace/rating-tv-agent/data/rating_tv.db")

# Verificar DB
if not os.path.exists(DB_PATH):
    print(f"❌ Error: Base de datos no encontrada en {DB_PATH}")
    sys.exit(1)

# Conectar a DuckDB
conn = duckdb.connect(DB_PATH, read_only=True)

# Inicializar generador SQL
sql_gen = SmartSQLGenerator()


def formatear_respuesta(pregunta: str, datos_df: pd.DataFrame, query_type: str, metadata: dict) -> str:
    """
    Formatea resultados según el tipo de query
    """
    
    if len(datos_df) == 0:
        return "📊 No encontré datos para esa consulta. Intenta reformular la pregunta."
    
    # Mapeo de nombres de canal (cortos)
    def canal_corto(nombre):
        return (nombre
                .replace('Television Nacional CH7', 'TVN')
                .replace('Mega CH9', 'Mega')
                .replace('Chilevision CH11', 'CHV')
                .replace('Canal 13', 'Canal 13')
                .replace('TV+', 'TV+'))
    
    # Mapeo de días en español
    dias_es = {
        'Monday': 'Lunes',
        'Tuesday': 'Martes',
        'Wednesday': 'Miércoles',
        'Thursday': 'Jueves',
        'Friday': 'Viernes',
        'Saturday': 'Sábado',
        'Sunday': 'Domingo'
    }
    
    # Formatear según tipo
    
    if query_type == 'dia_hora':
        dia = metadata.get('dia', '')
        hora = metadata.get('hora', '')
        respuesta = f"📅 *{dia} a las {hora}:00*\n\n"
        
        emojis = ['🥇', '🥈', '🥉', '📺', '📺']
        for i, row in datos_df.head(5).iterrows():
            emoji = emojis[i] if i < len(emojis) else '📺'
            canal = canal_corto(row['canal'])
            rating = row['rating_promedio']
            respuesta += f"{emoji} *{canal}*: {rating} pts\n"
        
        # Insight
        if len(datos_df) > 0:
            ganador = canal_corto(datos_df.iloc[0]['canal'])
            respuesta += f"\n💡 *{ganador}* lideró en ese horario"
        
        return respuesta
    
    elif query_type == 'cambio_temporal':
        canal = canal_corto(metadata.get('canal', ''))
        respuesta = f"📊 *Evolución {canal}* (20-23h)\n\n"
        
        for _, row in datos_df.head(10).iterrows():
            fecha = row['fecha'].strftime('%d-%b')
            hora = int(row['hora'])
            rating = row['rating_promedio']
            respuesta += f"• {fecha} {hora}:00 → {rating} pts\n"
        
        # Detectar caídas
        if len(datos_df) >= 2:
            ratings = datos_df['rating_promedio'].tolist()
            max_rating = max(ratings)
            min_rating = min(ratings)
            if max_rating - min_rating > 0.5:
                respuesta += f"\n💡 Variación de {max_rating - min_rating:.1f} pts entre máximo y mínimo"
        
        return respuesta
    
    elif query_type == 'resumen_periodo':
        canal = canal_corto(metadata.get('canal', ''))
        respuesta = f"📅 *Resumen {canal}* (semana)\n\n"
        
        for _, row in datos_df.iterrows():
            dia = dias_es.get(row['dia_semana'], row['dia_semana'])
            fecha = row['fecha'].strftime('%d-%b')
            rating_prom = row['rating_promedio']
            rating_peak = row['rating_peak']
            respuesta += f"*{dia} {fecha}*\n  Promedio: {rating_prom} | Peak: {rating_peak}\n\n"
        
        # Stats generales
        if len(datos_df) > 0:
            mejor_dia = datos_df.loc[datos_df['rating_promedio'].idxmax()]
            dia_mejor = dias_es.get(mejor_dia['dia_semana'], mejor_dia['dia_semana'])
            respuesta += f"🎯 Mejor día: *{dia_mejor}* ({mejor_dia['rating_promedio']} pts)"
        
        return respuesta
    
    elif query_type in ['peak_dia', 'peak_periodo']:
        respuesta = "🔥 *Peaks de Rating*\n\n"
        
        for i, row in datos_df.head(5).iterrows():
            canal = canal_corto(row['canal'])
            rating = row['rating_peak']
            
            if 'fecha' in row:
                fecha = row['fecha'].strftime('%d-%b')
                hora = int(row['hora']) if 'hora' in row else ''
                respuesta += f"{i+1}. *{canal}*: {rating} pts ({fecha} {hora}:00)\n"
            else:
                hora = int(row['hora']) if 'hora' in row else ''
                respuesta += f"{i+1}. *{canal}*: {rating} pts ({hora}:00)\n"
        
        return respuesta
    
    elif query_type == 'mejor_dia':
        canal = canal_corto(metadata.get('canal', ''))
        es_prime = metadata.get('prime', False)
        
        titulo = f"📅 *Mejores Días de {canal}*"
        if es_prime:
            titulo += " (Prime Time)"
        respuesta = titulo + "\n\n"
        
        for i, row in datos_df.head(5).iterrows():
            dia = dias_es.get(row['dia_semana'], row['dia_semana'])
            fecha = row['fecha'].strftime('%d-%b')
            rating_prom = row['rating_promedio']
            rating_peak = row['rating_peak']
            
            emoji = ['🥇', '🥈', '🥉'][i] if i < 3 else '📅'
            respuesta += f"{emoji} *{dia} {fecha}*: {rating_prom} pts (peak: {rating_peak})\n"
        
        return respuesta
    
    elif query_type == 'prime_time':
        respuesta = "🌙 *Prime Time* (20:00-23:00)\n\n"
        
        emojis = ['🥇', '🥈', '🥉', '📺', '📺']
        for i, row in datos_df.iterrows():
            emoji = emojis[i] if i < len(emojis) else '📺'
            canal = canal_corto(row['canal'])
            rating_prom = row['rating_promedio']
            rating_peak = row['rating_peak']
            respuesta += f"{emoji} *{canal}*: {rating_prom} pts (peak: {rating_peak})\n"
        
        return respuesta
    
    elif query_type == 'comparacion':
        canales = [canal_corto(c) for c in metadata.get('canales', [])]
        respuesta = f"⚔️ *Comparación*\n\n"
        
        for i, row in datos_df.iterrows():
            canal = canal_corto(row['canal'])
            rating_prom = row['rating_promedio']
            rating_peak = row['rating_peak']
            respuesta += f"*{canal}*\n  Promedio: {rating_prom} pts | Peak: {rating_peak}\n\n"
        
        # Diferencia
        if len(datos_df) == 2:
            dif = abs(datos_df.iloc[0]['rating_promedio'] - datos_df.iloc[1]['rating_promedio'])
            ganador = canal_corto(datos_df.iloc[0]['canal'])
            respuesta += f"💡 *{ganador}* supera por {dif:.2f} puntos"
        
        return respuesta
    
    elif query_type == 'ranking':
        respuesta = "📊 *Ranking de Canales* (período completo)\n\n"
        
        emojis = ['🥇', '🥈', '🥉', '📺', '📺']
        for i, row in datos_df.iterrows():
            emoji = emojis[i] if i < len(emojis) else '📺'
            canal = canal_corto(row['canal'])
            rating_prom = row['rating_promedio']
            rating_peak = row['rating_peak']
            respuesta += f"{emoji} *{canal}*: {rating_prom} pts (peak: {rating_peak})\n"
        
        return respuesta
    
    # Default
    return str(datos_df.to_markdown())


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /start"""
    welcome_msg = """
👋 ¡Hola! Soy el *Rating TV Agent* (Smart Edition)

Entiendo preguntas complejas sobre rating de televisión gracias a procesamiento inteligente de lenguaje natural.

📊 *Datos disponibles:*
• Período: 20-24 febrero 2026
• Canales: TVN, Mega, CHV, Canal 13, TV+
• Target: HM 25++ AMB (adultos 25+)

💬 *Pregúntame cosas como:*
• "¿Qué fue lo más visto el lunes a las 22?"
• "¿Cuándo bajó el rating de TVN?"
• "¿Cómo le fue a Mega esta semana?"
• "¿Cuál fue el peak del sábado?"

Solo escribe tu pregunta 👇
    """
    await update.message.reply_text(welcome_msg, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /help"""
    help_msg = """
📖 *Ayuda - Rating TV Agent*

*Comandos:*
/start - Mensaje de bienvenida
/help - Esta ayuda  
/stats - Estadísticas del dataset
/ejemplos - Ver ejemplos de preguntas

*Tipo de consultas que entiendo:*

📅 *Día + Hora específica*
• "¿Qué fue lo más visto el lunes a las 22?"
• "Rating del sábado a las 21 horas"

📊 *Tendencias temporales*
• "¿Cuándo bajó el rating de TVN?"
• "¿Cómo le fue a Mega esta semana?"

🔥 *Peaks y máximos*
• "¿Cuál fue el peak del domingo?"
• "¿Qué día tuvo TVN su mejor momento?"

⚔️ *Comparaciones*
• "TVN vs Mega"
• "¿Cómo le fue a CHV comparado con Canal 13?"

🌙 *Prime Time*
• "¿Cómo estuvo el prime time?"
• "Mejor canal en horario estelar"

Solo pregunta naturalmente 🗣️
    """
    await update.message.reply_text(help_msg, parse_mode='Markdown')


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /stats"""
    query = """
    SELECT 
        COUNT(DISTINCT fecha) as dias,
        COUNT(DISTINCT canal) as canales,
        COUNT(*) as registros,
        MIN(fecha) as fecha_inicio,
        MAX(fecha) as fecha_fin
    FROM rating_minutal;
    """
    
    result = conn.execute(query).fetchone()
    dias, canales, registros, fecha_inicio, fecha_fin = result
    
    stats_msg = f"""
📈 *Estadísticas del Dataset*

📅 Período: {fecha_inicio.strftime('%d-%b')} a {fecha_fin.strftime('%d-%b')} ({dias} días)
📺 Canales: {canales}
📊 Registros: {registros:,}

🎯 Target: HM 25++ AMB (adultos 25+)
📡 Fuente: Kantar Ibope Media

🧠 *Modo:* Smart SQL (NLP pattern matching)
    """
    
    await update.message.reply_text(stats_msg, parse_mode='Markdown')


async def ejemplos_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Muestra ejemplos de preguntas"""
    ejemplos_msg = """
💬 *Ejemplos de Preguntas*

📅 *Consultas específicas:*
• ¿Qué fue lo más visto el lunes a las 22?
• Rating del sábado a las 21 horas
• ¿Cuál fue el mejor canal el domingo a las 20?

📊 *Análisis temporal:*
• ¿Cuándo bajó el rating de TVN?
• ¿Cómo le fue a Mega esta semana?
• Resumen de CHV en el período

🔥 *Peaks:*
• ¿Cuál fue el peak del sábado?
• ¿Qué día tuvo TVN su mejor momento?
• Mejor momento de Mega en prime time

⚔️ *Comparaciones:*
• TVN vs Mega
• Compara CHV con Canal 13
• ¿Cómo le fue a TVN vs la competencia?

🌙 *Prime Time:*
• ¿Cómo estuvo el prime time?
• Mejor canal en horario estelar
• ¿Quién ganó en la noche?

Prueba cualquiera de estas o inventa la tuya 🚀
    """
    await update.message.reply_text(ejemplos_msg, parse_mode='Markdown')


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para preguntas"""
    user_message = update.message.text
    
    # Typing indicator
    await update.message.chat.send_action(action="typing")
    
    try:
        # 1. Generar SQL con smart generator
        sql_query, query_type, metadata = sql_gen.generate(user_message)
        
        # 2. Ejecutar query
        resultado = conn.execute(sql_query).df()
        
        # 3. Formatear respuesta
        respuesta = formatear_respuesta(user_message, resultado, query_type, metadata)
        
        # 4. Enviar
        await update.message.reply_text(respuesta, parse_mode='Markdown')
        
    except Exception as e:
        error_msg = f"❌ Error procesando tu pregunta:\n`{str(e)}`\n\nPrueba reformular o usa /help"
        await update.message.reply_text(error_msg, parse_mode='Markdown')


def main():
    """Función principal"""
    print("🤖 Iniciando Rating TV Bot (Smart Edition)...")
    print(f"📊 Base de datos: {DB_PATH}")
    print(f"🧠 Engine: Smart SQL Generator\n")
    
    # Crear aplicación
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Registrar handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(CommandHandler("ejemplos", ejemplos_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    
    # Iniciar bot
    print("✅ Bot iniciado. Presiona Ctrl+C para detener.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
