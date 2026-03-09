#!/bin/bash
# Script para iniciar y mantener vivo todo el sistema Rating TV Agent

BASE_DIR="$HOME/.openclaw/workspace/rating-tv-agent"
LOG_DIR="$BASE_DIR/logs"
PID_DIR="$BASE_DIR/pids"

mkdir -p "$LOG_DIR" "$PID_DIR"

# Cargar variables de entorno desde .env
if [ -f "$BASE_DIR/.env" ]; then
    export $(cat "$BASE_DIR/.env" | xargs)
    echo "📋 Variables cargadas desde .env"
fi

echo "🚀 Iniciando Rating TV Agent - Sistema Completo"
echo "================================================"
echo ""

# Función para matar procesos anteriores
cleanup() {
    echo "🧹 Limpiando procesos anteriores..."
    
    if [ -f "$PID_DIR/ai_processor.pid" ]; then
        kill $(cat "$PID_DIR/ai_processor.pid") 2>/dev/null
        rm "$PID_DIR/ai_processor.pid"
    fi
    
    if [ -f "$PID_DIR/telegram_bot.pid" ]; then
        kill $(cat "$PID_DIR/telegram_bot.pid") 2>/dev/null
        rm "$PID_DIR/telegram_bot.pid"
    fi
    
    if [ -f "$PID_DIR/web_app.pid" ]; then
        kill $(cat "$PID_DIR/web_app.pid") 2>/dev/null
        rm "$PID_DIR/web_app.pid"
    fi
}

# Limpiar al recibir Ctrl+C
trap cleanup EXIT

cleanup

echo "1️⃣  Iniciando AI Processor (GPT-4)..."
cd "$BASE_DIR/scripts"
python3 ai_processor.py > "$LOG_DIR/ai_processor.log" 2>&1 &
echo $! > "$PID_DIR/ai_processor.pid"
echo "   ✅ PID: $(cat $PID_DIR/ai_processor.pid)"

sleep 2

echo "2️⃣  Iniciando Bot de Telegram..."
python3 telegram_bot_claude.py > "$LOG_DIR/telegram_bot.log" 2>&1 &
echo $! > "$PID_DIR/telegram_bot.pid"
echo "   ✅ PID: $(cat $PID_DIR/telegram_bot.pid)"

sleep 2

echo "3️⃣  Iniciando Interfaz Web..."
cd "$BASE_DIR/web"
python3 app.py > "$LOG_DIR/web_app.log" 2>&1 &
echo $! > "$PID_DIR/web_app.pid"
echo "   ✅ PID: $(cat $PID_DIR/web_app.pid)"

echo ""
echo "================================================"
echo "✅ Sistema completo iniciado"
echo ""
echo "📱 Bot Telegram: Busca @RatingBot (o tu username)"
echo "🌐 Interfaz Web: http://localhost:5001"
echo "🌍 Red local: http://192.168.68.108:5001"
echo ""
echo "📋 Logs en: $LOG_DIR/"
echo "   - tail -f $LOG_DIR/ai_processor.log"
echo "   - tail -f $LOG_DIR/telegram_bot.log"
echo "   - tail -f $LOG_DIR/web_app.log"
echo ""
echo "⏹️  Para detener: Ctrl+C o ejecuta ./stop_all.sh"
echo ""

# Mantener script vivo
echo "🔄 Monitoreando procesos..."
while true; do
    # Verificar AI Processor
    if ! kill -0 $(cat "$PID_DIR/ai_processor.pid" 2>/dev/null) 2>/dev/null; then
        echo "⚠️  AI Processor caído, reiniciando..."
        cd "$BASE_DIR/scripts"
        python3 ai_processor.py > "$LOG_DIR/ai_processor.log" 2>&1 &
        echo $! > "$PID_DIR/ai_processor.pid"
    fi
    
    # Verificar Telegram Bot
    if ! kill -0 $(cat "$PID_DIR/telegram_bot.pid" 2>/dev/null) 2>/dev/null; then
        echo "⚠️  Telegram Bot caído, reiniciando..."
        cd "$BASE_DIR/scripts"
        python3 telegram_bot_claude.py > "$LOG_DIR/telegram_bot.log" 2>&1 &
        echo $! > "$PID_DIR/telegram_bot.pid"
    fi
    
    # Verificar Web App
    if ! kill -0 $(cat "$PID_DIR/web_app.pid" 2>/dev/null) 2>/dev/null; then
        echo "⚠️  Web App caída, reiniciando..."
        cd "$BASE_DIR/web"
        python3 app.py > "$LOG_DIR/web_app.log" 2>&1 &
        echo $! > "$PID_DIR/web_app.pid"
    fi
    
    sleep 10
done
