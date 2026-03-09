# 📊 Rating TV Agent - MVP Funcional

Agente conversacional para análisis de rating de televisión en Chile, con datos reales de Kantar.

## 📁 Datos

- **Fuente:** Kantar Ibope Media (Megasuite)
- **Período:** 20-24 febrero 2026 (5 días)
- **Filas:** 4,392,000 registros
- **Canales:** 5 canales de TV abierta chilena
- **Targets:** 122 segmentos demográficos

### Canales Incluidos

1. **Television Nacional CH7** (TVN)
2. **Mega CH9** (Mega)
3. **Chilevision CH11** (CHV)
4. **Canal 13**
5. **TV+**

### Targets Principales

- **HM 25++ AMB**: Adultos 25+ (ambos sexos)
- **HM 18-49 AMB**: Adultos 18-49
- **DDC AMB**: Derechohabientes (target comercial)

---

## 🚀 Instalación

### 1. Estructura de archivos

```bash
rating-tv-agent/
├── data/
│   ├── kantar_raw.csv (271 MB)
│   └── rating_tv.db (DuckDB)
├── scripts/
│   ├── create_schema.sql
│   ├── load_data.py
│   ├── rating_agent.py (requiere API de Claude)
│   └── rating_agent_simple.py (sin dependencias de API)
├── queries/
├── reports/
└── README.md
```

### 2. Cargar datos

```bash
cd ~/.openclaw/workspace/rating-tv-agent
python3 scripts/load_data.py
```

**Tiempo estimado:** 2-3 minutos

### 3. Ejecutar agente

```bash
# Versión simplificada (sin API externa)
python3 scripts/rating_agent_simple.py
```

---

## 🎯 Uso del Agente

### Ejemplos de Preguntas

**Rating por canal:**
- "¿Cuál fue el canal con mejor rating promedio el 23 de febrero?"
- "¿Cuál fue el mejor canal en todo el período?"

**Comparaciones:**
- "¿Cómo le fue a TVN vs Mega el lunes 24 de febrero?"
- "Compara CHV vs Canal 13"

**Análisis temporal:**
- "¿Qué día tuvo TVN su mejor rating en prime time?"
- "¿Cuál fue el mejor día de Mega?"

**Prime Time:**
- "¿Cuál fue el mejor canal en prime time?"
- "Analiza el rating de TVN en horario estelar"

### Ejemplo de Salida

```
🔍 Pregunta: ¿Cuál fue el canal con mejor rating promedio el 23 de febrero?

📊 Resultados de Rating:

🥇 Mega CH9: 4.94 pts (peak: 15.6 pts)
🥈 Chilevision CH11: 2.48 pts (peak: 8.04 pts)
🥉 Canal 13: 1.83 pts (peak: 3.65 pts)
📺 Television Nacional CH7: 1.29 pts (peak: 3.47 pts)
📺 TV+: 0.07 pts (peak: 0.43 pts)

💡 Insight: El líder supera al segundo lugar por 2.46 puntos de rating.
```

---

## 🗃️ Estructura de Base de Datos

### Tabla: `rating_minutal`

| Columna        | Tipo          | Descripción                                    |
|----------------|---------------|------------------------------------------------|
| fecha          | DATE          | Fecha de medición (2026-02-20 a 2026-02-24)   |
| canal          | VARCHAR(100)  | Nombre del canal                               |
| codigo_canal   | INTEGER       | Código numérico del canal                      |
| target         | VARCHAR(50)   | Segmento demográfico                           |
| muestra        | VARCHAR(50)   | Tamaño de muestra                              |
| minuto         | VARCHAR(10)   | Minuto de medición (formato 30h: 00:00-29:59) |
| rating         | DECIMAL(10,6) | Rating punto                                   |
| timestamp      | TIMESTAMP     | Fecha + hora (timestamp real)                  |
| hora           | INTEGER       | Hora en formato 30h (0-29)                     |
| dia_semana     | VARCHAR(10)   | Día de la semana (Monday, Tuesday, etc.)       |

### Índices

- `idx_fecha_canal`: (fecha, canal)
- `idx_timestamp`: (timestamp)
- `idx_target`: (target)
- `idx_canal_hora`: (canal, hora)

---

## 📈 Queries SQL de Ejemplo

### Rating promedio por canal

```sql
SELECT 
    canal,
    ROUND(AVG(rating), 2) as rating_promedio,
    ROUND(MAX(rating), 2) as rating_peak
FROM rating_minutal
WHERE target = 'HM 25++ AMB'
GROUP BY canal
ORDER BY rating_promedio DESC;
```

### Comparación TVN vs Mega en fecha específica

```sql
SELECT 
    canal,
    ROUND(AVG(rating), 2) as rating_promedio,
    COUNT(*) as minutos_medidos
FROM rating_minutal
WHERE canal IN ('Television Nacional CH7', 'Mega CH9')
  AND fecha = '2026-02-24'
  AND target = 'HM 25++ AMB'
GROUP BY canal
ORDER BY rating_promedio DESC;
```

### Mejor día de TVN en prime time

```sql
SELECT 
    fecha,
    dia_semana,
    ROUND(AVG(rating), 2) as rating_promedio,
    ROUND(MAX(rating), 2) as rating_peak
FROM rating_minutal
WHERE canal = 'Television Nacional CH7'
  AND target = 'HM 25++ AMB'
  AND hora >= 20 AND hora <= 23
GROUP BY fecha, dia_semana
ORDER BY rating_promedio DESC
LIMIT 5;
```

### Share por canal (participación de mercado)

```sql
WITH totales AS (
    SELECT 
        fecha,
        hora,
        SUM(rating) as rating_total
    FROM rating_minutal
    WHERE target = 'HM 25++ AMB'
    GROUP BY fecha, hora
)
SELECT 
    r.canal,
    ROUND(AVG(r.rating / t.rating_total * 100), 2) as share_promedio
FROM rating_minutal r
JOIN totales t ON r.fecha = t.fecha AND r.hora = t.hora
WHERE r.target = 'HM 25++ AMB'
GROUP BY r.canal
ORDER BY share_promedio DESC;
```

---

## 🔧 Tecnologías

- **Python 3.9+**
- **DuckDB**: Base de datos analítica embebida
- **Pandas**: Manipulación de datos
- **Anthropic Claude** (opcional): Para generación de SQL con NLP

---

## 📊 Hallazgos Clave (Período 20-24 Feb 2026)

### Ranking General (Target HM 25++ AMB)

1. 🥇 **Mega CH9**: 4.13 pts promedio
2. 🥈 **Chilevision CH11**: 2.20 pts promedio
3. 🥉 **Canal 13**: 1.63 pts promedio
4. **Television Nacional CH7**: 1.13 pts promedio
5. **TV+**: 0.05 pts promedio

### Mejor Día por Canal

- **Mega**: Lunes 24-feb con 5.13 pts
- **CHV**: Domingo 23-feb con 2.48 pts
- **TVN**: Martes 24-feb (prime time) con 2.53 pts

### Observaciones

- Mega lidera cómodamente con 1.93 pts de ventaja sobre el segundo lugar
- TVN tiene su mejor desempeño en prime time del martes 24
- TV+ tiene muy baja participación (0.05 pts promedio)

---

## 🚧 Próximos Pasos (Roadmap)

### FASE 1: Mejoras al Agente ✅

- [x] Base de datos DuckDB funcional
- [x] Agente conversacional básico
- [x] Queries de análisis predefinidas
- [ ] Integración con Claude API para NLP avanzado

### FASE 2: Visualizaciones

- [ ] Gráficos de rating por hora
- [ ] Comparaciones visuales entre canales
- [ ] Heatmaps de performance por día/hora

### FASE 3: Bot Telegram

- [ ] Integración con Telegram Bot API
- [ ] Comandos interactivos
- [ ] Notificaciones de insights

### FASE 4: Análisis Avanzados

- [ ] Detección de programas (clustering por rating)
- [ ] Predicción de rating (ML)
- [ ] Análisis de share por franja

---

## 📝 Notas Técnicas

### Formato de Hora 30h

El CSV usa formato de hora de broadcasting (00:00 a 29:59), donde:
- `00:00` a `23:59`: Mismo día
- `24:00` a `29:59`: Día siguiente (madrugada)

El script de carga convierte esto a timestamp real.

### Performance

- Carga inicial: ~2-3 minutos (4.3M filas)
- Queries típicas: <100ms (gracias a índices)
- Base de datos: ~150 MB comprimida en DuckDB

---

## 🤝 Contribuir

Este es un MVP funcional. Sugerencias de mejora:

1. **NLP mejorado**: Usar LangChain o similares para mejor comprensión de preguntas
2. **Más targets**: Incluir análisis por NSE, género, edad
3. **Exportación**: PDF reports, Excel, etc.
4. **API REST**: Endpoint HTTP para consultas remotas
5. **Dashboard web**: Visualización interactiva

---

## 📄 Licencia

Uso interno para análisis de rating TV. Datos propiedad de Kantar Ibope Media.

---

**Creado:** 27 febrero 2026  
**Autor:** OpenClaw Rating TV Agent  
**Versión:** 1.0.0 (MVP)
