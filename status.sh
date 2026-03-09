#!/bin/bash
# Script para verificar el estado del sistema

PID_DIR="$HOME/.openclaw/workspace/rating-tv-agent/pids"

echo "📊 Estado del Rating TV Agent"
echo "=============================="
echo ""

check_process() {
    local name=$1
    local pid_file=$2
    
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if kill -0 "$pid" 2>/dev/null; then
            echo "✅ $name: Activo (PID: $pid)"
            return 0
        else
            echo "❌ $name: Caído (PID stale: $pid)"
            return 1
        fi
    else
        echo "❌ $name: No iniciado"
        return 1
    fi
}

check_process "AI Processor   " "$PID_DIR/ai_processor.pid"
ai_status=$?

check_process "Telegram Bot   " "$PID_DIR/telegram_bot.pid"
bot_status=$?

check_process "Web Interface  " "$PID_DIR/web_app.pid"
web_status=$?

echo ""

if [ $ai_status -eq 0 ] && [ $bot_status -eq 0 ] && [ $web_status -eq 0 ]; then
    echo "🎉 Sistema completamente operacional"
    echo ""
    echo "📱 Bot: Telegram @RatingBot"
    echo "🌐 Web: http://localhost:5001"
    echo "🌍 Red: http://192.168.68.108:5001"
else
    echo "⚠️  Algunos componentes no están funcionando"
    echo ""
    echo "Para reiniciar: ./start_all.sh"
fi
