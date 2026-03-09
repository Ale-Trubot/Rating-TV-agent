#!/usr/bin/env python3
"""
Bot de Telegram para Rating TV Agent - Versión Claude AI
El bot solicita análisis al agente OpenClaw main que tiene acceso a Claude
Soporta texto y mensajes de voz
"""

import os
import sys
import json
import time
import subprocess
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from openai import OpenAI

# Token del bot
BOT_TOKEN = "8650276655:AAHn6Th0KEPgu-F8VKsyCenQawvELdJ1yNc"

# OpenAI client para Whisper
openai_client = OpenAI()

# Paths
BASE_DIR = os.path.expanduser("~/.openclaw/workspace/rating-tv-agent")
REQUEST_DIR = f"{BASE_DIR}/requests"
os.makedirs(REQUEST_DIR, exist_ok=True)


def consultar_agente_openclaw(pregunta: str, timeout: int = 45) -> str:
    """
    Envia pregunta al agente OpenClaw via mensaje de session
    El agente procesa con Claude y responde
    """
    
    # Crear archivo de request con timestamp
    request_id = str(int(time.time() * 1000))
    request_file = f"{REQUEST_DIR}/query_{request_id}.txt"
    response_file = f"{REQUEST_DIR}/response_{request_id}.txt"
    
    # Escribir request
    with open(request_file, 'w') as f:
        f.write(pregunta)
    
    # Notificar al agente (via archivo especial que monitorea)
    notify_file = f"{REQUEST_DIR}/_PENDING.json"
    with open(notify_file, 'w') as f:
        json.dump({
            "request_id": request_id,
            "timestamp": time.time(),
            "pregunta": pregunta[:100]  # Preview
        }, f)
    
    # Esperar respuesta
    start_time = time.time()
    while (time.time() - start_time) < timeout:
        if os.path.exists(response_file):
            with open(response_file, 'r') as f:
                respuesta = f.read()
            
            # Limpiar archivos
            try:
                os.remove(request_file)
                os.remove(response_file)
                if os.path.exists(notify_file):
                    os.remove(notify_file)
            except:
                pass
            
            return respuesta
        
        time.sleep(0.5)
    
    # Timeout
    return "⏰ Timeout esperando al agente de análisis. Intenta de nuevo en unos segundos."


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /start"""
    welcome_msg = """
👋 ¡Hola! Soy el *Rating TV Agent* 🤖

Análisis de rating con *inteligencia artificial* (GPT-4 + Whisper)

📊 *Datos disponibles:*
• 20-24 febrero 2026 (5 días)
• TVN, Mega, CHV, Canal 13, TV+
• Target: HM 25++ AMB

💬 *Pregúntame lo que sea:*
• "¿Qué pasó el lunes a las 22?"
• "Analiza el desempeño de TVN"
• "¿Cuándo fue el peak de Mega?"
• "Dame insights del fin de semana"

📝 Escribe texto *o* 🎤 envía mensaje de voz

Uso lenguaje natural, yo entiendo 🧠
    """
    await update.message.reply_text(welcome_msg, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /help"""
    help_msg = """
📖 *Rating TV Agent - IA*

🤖 Powered by GPT-4 (OpenAI) + Whisper

*Capacidades:*
✅ Entiende preguntas en lenguaje natural
✅ Genera SQL automáticamente
✅ Análisis contextual e insights
✅ 🎤 Reconoce mensajes de voz (Whisper)
✅ Respuestas adaptadas a tu pregunta

*Comandos:*
/start - Inicio
/help - Esta ayuda
/stats - Estadísticas

*Formas de preguntar:*
📝 Escribe texto normal
🎤 Envía mensaje de voz (lo transcribiré)

*Ejemplos:*
• "¿Qué fue lo más visto el sábado?"
• "Compara TVN con Mega en prime time"
• "¿Cuándo bajó el rating de CHV?"
• "Dame un resumen ejecutivo del período"

Pregunta como prefieras 💬 o 🎤
    """
    await update.message.reply_text(help_msg, parse_mode='Markdown')


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para /stats"""
    stats_msg = """
📈 *Rating TV Agent Stats*

📅 Período: 20-24 feb 2026 (5 días)
📺 Canales: 5 (TVN, Mega, CHV, C13, TV+)
📊 Registros: 4.39M minutos
🎯 Target: HM 25++ AMB (adultos 25+)

🧠 *Motor de IA:*
• Claude Sonnet 4 (Anthropic)
• Text-to-SQL generation
• Análisis contextual automático

📡 Fuente: Kantar Ibope Media
    """
    await update.message.reply_text(stats_msg, parse_mode='Markdown')


def transcribir_voz(file_path: str) -> str:
    """Transcribe audio usando Whisper de OpenAI"""
    try:
        with open(file_path, 'rb') as audio_file:
            transcript = openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="es"  # Español
            )
        return transcript.text
    except Exception as e:
        return f"[Error transcribiendo: {str(e)}]"


async def voice_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para mensajes de voz"""
    
    # Typing indicator
    await update.message.chat.send_action(action="typing")
    
    try:
        # Descargar archivo de voz
        voice = update.message.voice
        voice_file = await voice.get_file()
        
        # Guardar temporalmente
        temp_dir = f"{REQUEST_DIR}/temp"
        os.makedirs(temp_dir, exist_ok=True)
        temp_path = f"{temp_dir}/voice_{update.message.message_id}.ogg"
        
        await voice_file.download_to_drive(temp_path)
        
        # Transcribir con Whisper
        await update.message.reply_text("🎤 Transcribiendo audio...")
        pregunta = transcribir_voz(temp_path)
        
        # Limpiar archivo temporal
        try:
            os.remove(temp_path)
        except:
            pass
        
        # Mostrar transcripción (sin markdown para evitar errores)
        await update.message.reply_text(f"📝 Escuché: {pregunta}")
        
        # Procesar como query normal
        respuesta = consultar_agente_openclaw(pregunta, timeout=45)
        
        # Enviar respuesta (intentar con markdown, fallback sin markdown)
        try:
            if len(respuesta) > 4000:
                partes = [respuesta[i:i+4000] for i in range(0, len(respuesta), 4000)]
                for parte in partes:
                    await update.message.reply_text(parte, parse_mode='Markdown')
            else:
                await update.message.reply_text(respuesta, parse_mode='Markdown')
        except Exception as e:
            # Si falla markdown, enviar sin formato
            print(f"  ⚠️  Error en markdown: {e}, enviando texto plano")
            # Limpiar markdown básico
            respuesta_limpia = respuesta.replace('*', '').replace('_', '').replace('`', '')
            if len(respuesta_limpia) > 4000:
                partes = [respuesta_limpia[i:i+4000] for i in range(0, len(respuesta_limpia), 4000)]
                for parte in partes:
                    await update.message.reply_text(parte)
            else:
                await update.message.reply_text(respuesta_limpia)
        
    except Exception as e:
        error_msg = f"❌ Error procesando voz: {str(e)}"
        await update.message.reply_text(error_msg)


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler para preguntas - usa IA real"""
    user_message = update.message.text
    
    # Sanitizar mensaje (normalizar caracteres)
    import unicodedata
    user_message = unicodedata.normalize('NFKD', user_message)
    
    # Typing indicator
    await update.message.chat.send_action(action="typing")
    
    try:
        # Consultar agente con Claude
        respuesta = consultar_agente_openclaw(user_message, timeout=45)
        
        # Enviar respuesta (intentar con markdown, fallback sin markdown)
        try:
            if len(respuesta) > 4000:
                partes = [respuesta[i:i+4000] for i in range(0, len(respuesta), 4000)]
                for parte in partes:
                    await update.message.reply_text(parte, parse_mode='Markdown')
            else:
                await update.message.reply_text(respuesta, parse_mode='Markdown')
        except Exception as markdown_error:
            # Si falla markdown, enviar sin formato
            print(f"  ⚠️  Error en markdown: {markdown_error}, enviando texto plano")
            respuesta_limpia = respuesta.replace('*', '').replace('_', '').replace('`', '')
            if len(respuesta_limpia) > 4000:
                partes = [respuesta_limpia[i:i+4000] for i in range(0, len(respuesta_limpia), 4000)]
                for parte in partes:
                    await update.message.reply_text(parte)
            else:
                await update.message.reply_text(respuesta_limpia)
        
    except Exception as e:
        error_msg = f"❌ Error: {str(e)}"
        await update.message.reply_text(error_msg)


def main():
    """Función principal"""
    print("🤖 Iniciando Rating TV Bot (Claude AI Edition)...")
    print(f"📁 Request dir: {REQUEST_DIR}")
    print(f"🔗 OpenClaw agent: required\n")
    print("⚠️  El agente OpenClaw debe estar monitoreando requests")
    print("   (se iniciará automáticamente en paralelo)\n")
    
    # Crear aplicación
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Registrar handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(MessageHandler(filters.VOICE, voice_handler))  # Mensajes de voz
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    
    # Iniciar bot
    print("✅ Bot iniciado. Esperando consultas...\n")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
