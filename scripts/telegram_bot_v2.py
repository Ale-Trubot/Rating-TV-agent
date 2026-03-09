#!/usr/bin/env python3
"""
Bot de Telegram para Rating TV Agent v2
Usa OpenClaw sessions para procesar queries con Claude (Text-to-SQL inteligente)
"""

import os
import sys
import json
import duckdb
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Token del bot
BOT_TOKEN = "8650276655:AAHn6Th0KEPgu-F8VKsyCenQawvELdJ1yNc"

# Ruta a la base de datos
DB_PATH = os.path.expanduser("~/.openclaw/workspace/rating-tv-agent/data/rating_tv.db")

# Archivo de comunicación con OpenClaw agent
REQUEST_FILE = os.path.expanduser("~/.openclaw/workspace/rating-tv-agent/data/query_request.json")
RESPONSE_FILE = os.path.expanduser("~/.openclaw/workspace/rating-tv-agent/data/query_response.json")

# Verificar DB
if not os.path.exists(DB_PATH):
    print(f"❌ Error: Base de datos no encontrada en {DB_PATH}")
    sys.exit(1)

# Conectar a DuckDB para stats
conn = duckdb.connect(DB_PATH, read_only=True)


def solicitar_analisis_openclaw(pregunta: str, timeout: int = 30) -> dict:
    """
    Solicita análisis a OpenClaw agent main vía archivo temporal
    OpenClaw agent monitorea query_request.json y responde en query_response.json
    """
    import time
    
    # Limpiar respuesta anterior
    if os.path.exists(RESPONSE_FILE):
        os.remove(RESPONSE_FILE)
    
    # Escribir request
    request = {
        "pregunta": pregunta,
        "timestamp": time.time(),
        "source": "telegram_bot"
    }
    
    with open(REQUEST_FILE, 'w') as f:
        json.dump(request, f, indent=2)
    
    # Esperar respuesta (polling cada 0.5s)
    start_time = time.time()
    while (time.time() - start_time) < timeout:
        if os.path.exists(RESPONSE_FILE):
            try:
                with open(RESPONSE_FILE, 'r') as f:
                    response = json.load(f)
                
                # Limpiar archivos
                os.remove(REQUEST_FILE)
                os.remove(RESPONSE_FILE)
                
                return response
            except:
                time.sleep(0.5)
                continue
        
        time.sleep(0.5)
    
    # Timeout
    return {
        "error": True,
        "mensaje": "⏰ Timeout esperando respuesta de OpenClaw. ¿Está el agente corriendo?"
    }


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /start"""
    welcome_msg = """
👋 ¡Hola! Soy el *Rating TV Agent* (versión inteligente)

Puedo responder preguntas complejas sobre rating de televisión usando inteligencia artificial.

📊 *Datos disponibles:*
• Período: 20-24 febrero 2026
• Canales: TVN, Mega, CHV, Canal 13, TV+
• Target: HM 25++ AMB (adultos 25+)

💬 *Ejemplos de preguntas:*
• ¿Qué fue lo más visto el lunes a las 22 horas?
• ¿Cuándo bajó el rating de TVN cuando empezaron las noticias?
• ¿Cómo le fue a TVN esta semana comparado con Mega?
• ¿Cuál fue el peak de rating del sábado?
• ¿Qué día y hora tuvo TVN su mejor momento?

Hazme una pregunta sobre rating 👇
    """
    await update.message.reply_text(welcome_msg, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /help"""
    help_msg = """
📖 *Rating TV Agent - Ayuda*

Este bot usa *IA (Claude)* para entender preguntas en lenguaje natural y generar análisis de rating.

*Comandos:*
/start - Iniciar el bot
/help - Ver esta ayuda  
/stats - Estadísticas del dataset

*Tipo de preguntas que entiendo:*

🎯 *Análisis temporal*
• "¿Qué pasó el lunes a las 21 horas?"
• "¿Cuál fue el peak del fin de semana?"
• "¿Cómo estuvo el prime time del viernes?"

📊 *Comparaciones*
• "¿Cómo le fue a TVN vs Mega?"
• "Compara CHV y Canal 13 en prime time"
• "¿Quién ganó el sábado?"

📈 *Tendencias*
• "¿Cuándo tuvo TVN su mejor momento?"
• "¿A qué hora bajó el rating de Mega?"
• "¿Qué día fue mejor para CHV?"

💡 *Insights*
• "Dame insights del período"
• "¿Qué fue lo más destacable?"
• "Analiza el desempeño de TVN"

Solo escribe tu pregunta naturalmente 🗣️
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

🤖 *Modo:* Análisis con IA (Claude Text-to-SQL)
    """
    
    await update.message.reply_text(stats_msg, parse_mode='Markdown')


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para mensajes (preguntas)"""
    user_message = update.message.text
    
    # Typing indicator
    await update.message.chat.send_action(action="typing")
    
    try:
        # Solicitar análisis a OpenClaw
        response = solicitar_analisis_openclaw(user_message, timeout=30)
        
        if response.get('error'):
            error_msg = f"❌ {response.get('mensaje', 'Error desconocido')}"
            await update.message.reply_text(error_msg)
            return
        
        # Formatear respuesta
        respuesta = response.get('respuesta', 'Sin respuesta')
        
        # Opcional: agregar SQL usado (si viene en response)
        if response.get('show_sql') and response.get('sql'):
            respuesta += f"\n\n_SQL: `{response['sql'][:100]}...`_"
        
        # Enviar respuesta
        await update.message.reply_text(respuesta, parse_mode='Markdown')
        
    except Exception as e:
        error_msg = f"❌ Error: {str(e)}\n\nPrueba reformular tu pregunta o usa /help"
        await update.message.reply_text(error_msg)


def main():
    """Función principal"""
    print("🤖 Iniciando Rating TV Bot v2 (OpenClaw-powered)...")
    print(f"📊 Base de datos: {DB_PATH}")
    print(f"📡 Comunicación vía: {REQUEST_FILE}")
    print("⚠️  Requiere que OpenClaw agent esté monitoreando requests\n")
    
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
