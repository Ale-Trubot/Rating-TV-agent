#!/usr/bin/env python3
"""
Rating TV Agent - Interfaz Web
Flask app con chat estilo IA
"""

from flask import Flask, render_template, request, jsonify
import os
import json
import time
from pathlib import Path

app = Flask(__name__)

# Paths
BASE_DIR = Path(__file__).parent.parent
REQUEST_DIR = BASE_DIR / "requests"
REQUEST_DIR.mkdir(parents=True, exist_ok=True)


def consultar_ai(pregunta: str, timeout: int = 45) -> dict:
    """Consulta al AI Processor (mismo que usa el bot Telegram)"""
    
    request_id = str(int(time.time() * 1000))
    request_file = REQUEST_DIR / f"query_{request_id}.txt"
    response_file = REQUEST_DIR / f"response_{request_id}.txt"
    pending_file = REQUEST_DIR / "_PENDING.json"
    
    try:
        # Escribir pregunta
        with open(request_file, 'w') as f:
            f.write(pregunta)
        
        # Notificar al AI processor
        with open(pending_file, 'w') as f:
            json.dump({
                "request_id": request_id,
                "timestamp": time.time(),
                "pregunta": pregunta[:100],
                "source": "web"
            }, f)
        
        # Esperar respuesta
        start_time = time.time()
        while (time.time() - start_time) < timeout:
            if response_file.exists():
                with open(response_file, 'r') as f:
                    respuesta = f.read()
                
                # Limpiar archivos
                try:
                    request_file.unlink()
                    response_file.unlink()
                    if pending_file.exists():
                        pending_file.unlink()
                except:
                    pass
                
                return {
                    "ok": True,
                    "respuesta": respuesta
                }
            
            time.sleep(0.3)
        
        # Timeout
        return {
            "ok": False,
            "error": "Timeout esperando respuesta del AI. Intenta de nuevo."
        }
        
    except Exception as e:
        return {
            "ok": False,
            "error": f"Error: {str(e)}"
        }


@app.route('/')
def index():
    """Página principal"""
    return render_template('index.html')


@app.route('/api/query', methods=['POST'])
def api_query():
    """Endpoint para consultas"""
    
    data = request.json
    pregunta = data.get('pregunta', '').strip()
    
    if not pregunta:
        return jsonify({
            "ok": False,
            "error": "Pregunta vacía"
        }), 400
    
    # Consultar AI
    resultado = consultar_ai(pregunta, timeout=45)
    
    return jsonify(resultado)


@app.route('/api/status', methods=['GET'])
def api_status():
    """Status del sistema"""
    
    db_path = BASE_DIR / "data/rating_tv.db"
    
    return jsonify({
        "ok": True,
        "sistema": "Rating TV Agent",
        "modelo": "GPT-4o (OpenAI)",
        "db_existe": db_path.exists(),
        "periodo": "20-24 febrero 2026"
    })


if __name__ == '__main__':
    print("🌐 Iniciando Rating TV Agent Web Interface...")
    print(f"📂 Request dir: {REQUEST_DIR}")
    print(f"🔗 URL: http://localhost:5001")
    print(f"🌍 Red local: http://{os.popen('hostname -I 2>/dev/null || ipconfig getifaddr en0 2>/dev/null || echo localhost').read().strip()}:5001")
    print("")
    
    app.run(
        host='0.0.0.0',  # Accesible desde red local
        port=5001,
        debug=True
    )
