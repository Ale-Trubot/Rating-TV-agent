# ⚡ Quick Start - Rating TV Agent

**Tiempo estimado:** 5 minutos

---

## 🚀 Inicio Rápido

### 1. Verificar que los datos están cargados

```bash
cd ~/.openclaw/workspace/rating-tv-agent

# Verificar que existe la base de datos
ls -lh data/rating_tv.db

# Debería mostrar: ~150 MB
```

### 2. Ejecutar el agente interactivo

```bash
python3 scripts/query_interactiva.py
```

### 3. Hacer preguntas

Ejemplos:
```
🔍 Pregunta: ¿Cuál fue el mejor canal el 23 de febrero?
🔍 Pregunta: ¿Cómo le fue a TVN vs Mega?
🔍 Pregunta: ¿Qué día tuvo Mega su mejor rating?
```

---

## 📊 Queries Rápidas con DuckDB

```bash
# Conectar a la base de datos
duckdb data/rating_tv.db

# Ejecutar queries
```

### Ranking de canales

```sql
SELECT 
    canal,
    ROUND(AVG(rating), 2) as rating_promedio
FROM rating_minutal
WHERE target = 'HM 25++ AMB'
GROUP BY canal
ORDER BY rating_promedio DESC;
```

### TVN vs Mega

```sql
SELECT 
    canal,
    ROUND(AVG(rating), 2) as rating_promedio
FROM rating_minutal
WHERE canal IN ('Television Nacional CH7', 'Mega CH9')
  AND target = 'HM 25++ AMB'
GROUP BY canal;
```

### Mejor momento de rating

```sql
SELECT 
    fecha,
    canal,
    minuto,
    rating
FROM rating_minutal
WHERE target = 'HM 25++ AMB'
ORDER BY rating DESC
LIMIT 5;
```

---

## 🐍 Uso desde Python

```python
from scripts.rating_agent_simple import RatingAgentSimple

# Inicializar agente
agent = RatingAgentSimple()

# Hacer consulta
resultado = agent.query("¿Cuál fue el mejor canal?")

# Ver respuesta
print(resultado['respuesta'])

# Ver datos crudos
print(resultado['datos'])

# Ver SQL generado
print(resultado['sql'])

# Cerrar conexión
agent.close()
```

---

## 📁 Archivos Importantes

```
rating-tv-agent/
├── README.md                    ← Documentación completa
├── QUICK_START.md               ← Este archivo
├── PROYECTO_COMPLETADO.md       ← Resumen del proyecto
│
├── scripts/
│   ├── query_interactiva.py     ← Interfaz CLI (usar esto)
│   └── rating_agent_simple.py   ← Agente (importar desde Python)
│
├── queries/
│   └── ejemplos.sql             ← 25+ queries SQL de ejemplo
│
└── reports/
    └── reporte_ejecutivo.md     ← Insights del período
```

---

## 💡 Preguntas que Puedes Hacer

### Comparaciones
- "¿Cómo le fue a TVN vs Mega?"
- "Compara CHV y Canal 13"
- "TVN vs Mega el lunes 24"

### Ranking
- "¿Cuál fue el mejor canal?"
- "¿Cuál fue el canal con mejor rating el 23 de febrero?"
- "¿Cuál fue el mejor canal en todo el período?"

### Temporal
- "¿Qué día tuvo TVN su mejor rating?"
- "¿Qué día tuvo Mega su mejor rating en prime time?"
- "¿Cuál fue el mejor día de Canal 13?"

### Prime Time
- "¿Cuál fue el mejor canal en prime time?"
- "Analiza el rating de TVN en horario estelar"

---

## 🔧 Solución de Problemas

### Error: "No module named 'rating_agent_simple'"

**Solución:** Ejecutar desde el directorio correcto
```bash
cd ~/.openclaw/workspace/rating-tv-agent
python3 scripts/query_interactiva.py
```

### Error: "Database not found"

**Solución:** Cargar los datos primero
```bash
python3 scripts/load_data.py
```

### Error: "No module named 'duckdb'"

**Solución:** Instalar dependencias
```bash
pip3 install duckdb pandas --user
```

---

## 📖 Más Información

- **Documentación completa:** `README.md`
- **Queries SQL:** `queries/ejemplos.sql`
- **Reporte ejecutivo:** `reports/reporte_ejecutivo.md`
- **Estado del proyecto:** `PROYECTO_COMPLETADO.md`

---

**¡Listo para analizar rating! 📊**
