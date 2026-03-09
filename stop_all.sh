#!/bin/bash
# Script para detener todo el sistema

PID_DIR="$HOME/.openclaw/workspace/rating-tv-agent/pids"

echo "⏹️  Deteniendo Rating TV Agent..."

if [ -f "$PID_DIR/ai_processor.pid" ]; then
    echo "   Deteniendo AI Processor..."
    kill $(cat "$PID_DIR/ai_processor.pid") 2>/dev/null
    rm "$PID_DIR/ai_processor.pid"
fi

if [ -f "$PID_DIR/telegram_bot.pid" ]; then
    echo "   Deteniendo Telegram Bot..."
    kill $(cat "$PID_DIR/telegram_bot.pid") 2>/dev/null
    rm "$PID_DIR/telegram_bot.pid"
fi

if [ -f "$PID_DIR/web_app.pid" ]; then
    echo "   Deteniendo Web App..."
    kill $(cat "$PID_DIR/web_app.pid") 2>/dev/null
    rm "$PID_DIR/web_app.pid"
fi

echo "✅ Sistema detenido"
