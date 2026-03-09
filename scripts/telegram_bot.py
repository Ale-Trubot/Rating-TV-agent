#!/usr/bin/env python3
"""
Bot de Telegram para Rating TV Agent
Interfaz conversacional para consultar rating de televisión
"""

import os
import sys
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import duckdb
from datetime import datetime

# Token del bot (hardcoded por ahora, luego mover a .env)
BOT_TOKEN = "8650276655:AAHn6Th0KEPgu-F8VKsyCenQawvELdJ1yNc"

# Ruta a la base de datos
DB_PATH = os.path.expanduser("~/.openclaw/workspace/rating-tv-agent/data/rating_tv.db")

# Verificar que existe la base de datos
if not os.path.exists(DB_PATH):
    print(f"❌ Error: Base de datos no encontrada en {DB_PATH}")
    print("Ejecuta primero: python3 scripts/load_data.py")
    sys.exit(1)

# Conectar a DuckDB
conn = duckdb.connect(DB_PATH, read_only=True)

def query_rating(pregunta: str) -> str:
    """
    Procesa una pregunta sobre rating y devuelve la respuesta
    Usa template-based SQL (versión simplificada sin Claude API)
    """
    
    pregunta_lower = pregunta.lower()
    
    # 1. Mejor canal del período
    if any(palabra in pregunta_lower for palabra in ['mejor canal', 'canal líder', 'quién ganó']):
        query = """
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
        
        result = conn.execute(query).fetchall()
        
        response = "📊 *Ranking de Canales* (20-24 feb)\n\n"
        emojis = ['🥇', '🥈', '🥉', '📺', '📺']
        
        for i, (canal, avg_rating, peak) in enumerate(result):
            emoji = emojis[i] if i < len(emojis) else '📺'
            canal_corto = canal.replace('Television Nacional CH7', 'TVN').replace('Mega CH9', 'Mega').replace('Chilevision CH11', 'CHV')
            response += f"{emoji} *{canal_corto}*: {avg_rating} pts (peak: {peak})\n"
        
        return response
    
    # 2. Comparación TVN vs otro canal
    elif 'tvn' in pregunta_lower and ('vs' in pregunta_lower or 'versus' in pregunta_lower or 'mega' in pregunta_lower or 'chv' in pregunta_lower):
        # Extraer el canal a comparar
        canal_comparar = 'Mega CH9'
        if 'chv' in pregunta_lower or 'chilevision' in pregunta_lower:
            canal_comparar = 'Chilevision CH11'
        elif 'canal 13' in pregunta_lower or '13' in pregunta_lower:
            canal_comparar = 'Canal 13'
        
        query = f"""
        SELECT 
            canal,
            ROUND(AVG(rating), 2) as rating_promedio,
            ROUND(MAX(rating), 2) as rating_peak,
            COUNT(*) as minutos
        FROM rating_minutal
        WHERE canal IN ('Television Nacional CH7', '{canal_comparar}')
          AND target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC;
        """
        
        result = conn.execute(query).fetchall()
        
        canal_comp_corto = canal_comparar.replace('Mega CH9', 'Mega').replace('Chilevision CH11', 'CHV').replace('Canal 13', 'Canal 13')
        response = f"⚔️ *TVN vs {canal_comp_corto}* (período completo)\n\n"
        
        for canal, avg_rating, peak, mins in result:
            canal_corto = canal.replace('Television Nacional CH7', 'TVN').replace(canal_comparar, canal_comp_corto)
            response += f"*{canal_corto}*: {avg_rating} pts promedio (peak: {peak})\n"
        
        if len(result) == 2:
            diferencia = abs(result[0][1] - result[1][1])
            ganador = result[0][0].replace('Television Nacional CH7', 'TVN').replace(canal_comparar, canal_comp_corto)
            response += f"\n💡 {ganador} supera por *{diferencia} puntos*"
        
        return response
    
    # 3. Prime time
    elif 'prime' in pregunta_lower or 'horario estelar' in pregunta_lower:
        query = """
        SELECT 
            canal,
            ROUND(AVG(rating), 2) as rating_promedio,
            ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE target = 'HM 25++ AMB'
          AND hora >= 20 AND hora <= 23
        GROUP BY canal
        ORDER BY rating_promedio DESC
        LIMIT 5;
        """
        
        result = conn.execute(query).fetchall()
        
        response = "🌙 *Rating Prime Time* (20:00-23:00)\n\n"
        emojis = ['🥇', '🥈', '🥉', '📺', '📺']
        
        for i, (canal, avg_rating, peak) in enumerate(result):
            emoji = emojis[i] if i < len(emojis) else '📺'
            canal_corto = canal.replace('Television Nacional CH7', 'TVN').replace('Mega CH9', 'Mega').replace('Chilevision CH11', 'CHV')
            response += f"{emoji} *{canal_corto}*: {avg_rating} pts (peak: {peak})\n"
        
        return response
    
    # 4. Mejor día de un canal
    elif any(palabra in pregunta_lower for palabra in ['mejor día', 'mejor fecha', 'cuándo le fue mejor']):
        # Determinar qué canal
        canal_nombre = 'Television Nacional CH7'  # Default TVN
        if 'mega' in pregunta_lower:
            canal_nombre = 'Mega CH9'
        elif 'chv' in pregunta_lower or 'chilevision' in pregunta_lower:
            canal_nombre = 'Chilevision CH11'
        elif 'canal 13' in pregunta_lower or '13' in pregunta_lower:
            canal_nombre = 'Canal 13'
        
        query = f"""
        SELECT 
            fecha,
            dia_semana,
            ROUND(AVG(rating), 2) as rating_promedio,
            ROUND(MAX(rating), 2) as rating_peak
        FROM rating_minutal
        WHERE canal = '{canal_nombre}'
          AND target = 'HM 25++ AMB'
        GROUP BY fecha, dia_semana
        ORDER BY rating_promedio DESC
        LIMIT 3;
        """
        
        result = conn.execute(query).fetchall()
        
        canal_corto = canal_nombre.replace('Television Nacional CH7', 'TVN').replace('Mega CH9', 'Mega').replace('Chilevision CH11', 'CHV')
        response = f"📅 *Mejores Días de {canal_corto}*\n\n"
        
        dias_es = {
            'Monday': 'Lunes',
            'Tuesday': 'Martes',
            'Wednesday': 'Miércoles',
            'Thursday': 'Jueves',
            'Friday': 'Viernes',
            'Saturday': 'Sábado',
            'Sunday': 'Domingo'
        }
        
        for fecha, dia, avg_rating, peak in result:
            dia_nombre = dias_es.get(dia, dia)
            fecha_str = fecha.strftime('%d-%b')
            response += f"*{dia_nombre} {fecha_str}*: {avg_rating} pts (peak: {peak})\n"
        
        return response
    
    # Default: stats generales
    else:
        query = """
        SELECT 
            canal,
            ROUND(AVG(rating), 2) as rating_promedio
        FROM rating_minutal
        WHERE target = 'HM 25++ AMB'
        GROUP BY canal
        ORDER BY rating_promedio DESC
        LIMIT 3;
        """
        
        result = conn.execute(query).fetchall()
        
        response = "📊 *Rating Promedio* (período completo)\n\n"
        for canal, avg_rating in result:
            canal_corto = canal.replace('Television Nacional CH7', 'TVN').replace('Mega CH9', 'Mega').replace('Chilevision CH11', 'CHV')
            response += f"*{canal_corto}*: {avg_rating} pts\n"
        
        response += "\n💬 *Prueba preguntar:*\n"
        response += "• ¿Cuál fue el mejor canal?\n"
        response += "• ¿Cómo le fue a TVN vs Mega?\n"
        response += "• ¿Cuál fue el mejor día de TVN?\n"
        response += "• ¿Cómo estuvo el prime time?"
        
        return response


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /start"""
    welcome_msg = """
👋 ¡Hola! Soy el *Rating TV Agent*

Puedo responder preguntas sobre rating de televisión en Chile.

📊 *Datos disponibles:*
• Período: 20-24 febrero 2026
• Canales: TVN, Mega, CHV, Canal 13, TV+
• Target: HM 25++ AMB (adultos 25+)

💬 *Ejemplos de preguntas:*
• ¿Cuál fue el mejor canal?
• ¿Cómo le fue a TVN vs Mega?
• ¿Cuál fue el mejor día de TVN?
• ¿Cómo estuvo el prime time?

Hazme una pregunta sobre rating 👇
    """
    await update.message.reply_text(welcome_msg, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /help"""
    help_msg = """
📖 *Comandos Disponibles*

/start - Iniciar el bot
/help - Ver esta ayuda
/stats - Ver estadísticas del período

💬 *Preguntas que puedo responder:*

1️⃣ *Ranking de canales*
   "¿Cuál fue el mejor canal?"

2️⃣ *Comparaciones*
   "¿Cómo le fue a TVN vs Mega?"
   "Compara CHV con Canal 13"

3️⃣ *Prime Time*
   "¿Cómo estuvo el prime time?"
   "¿Quién ganó en horario estelar?"

4️⃣ *Mejor día*
   "¿Cuál fue el mejor día de TVN?"
   "¿Cuándo le fue mejor a Mega?"

Solo escribe tu pregunta y te responderé 📊
    """
    await update.message.reply_text(help_msg, parse_mode='Markdown')


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /stats - muestra estadísticas del período"""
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

Target: HM 25++ AMB (adultos 25+)
Fuente: Kantar Ibope Media
    """
    
    await update.message.reply_text(stats_msg, parse_mode='Markdown')


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para mensajes de texto (preguntas)"""
    user_message = update.message.text
    
    # Mostrar typing indicator
    await update.message.chat.send_action(action="typing")
    
    try:
        # Procesar pregunta
        response = query_rating(user_message)
        
        # Enviar respuesta
        await update.message.reply_text(response, parse_mode='Markdown')
        
    except Exception as e:
        error_msg = f"❌ Error procesando tu pregunta:\n`{str(e)}`\n\nPrueba reformulando tu pregunta o usa /help"
        await update.message.reply_text(error_msg, parse_mode='Markdown')


def main():
    """Función principal del bot"""
    print("🤖 Iniciando Rating TV Bot...")
    print(f"📊 Base de datos: {DB_PATH}")
    
    # Crear aplicación
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Registrar handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    
    # Iniciar bot
    print("✅ Bot iniciado. Presiona Ctrl+C para detener.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
