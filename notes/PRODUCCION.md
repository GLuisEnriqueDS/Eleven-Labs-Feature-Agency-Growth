# Guía de Producción — ElevenLabs Outbound Call Agent

## Diferencias clave: Prototipo vs Producción

| | Prototipo | Producción |
|---|---|---|
| Servidor | `uvicorn` local | Cloud Run (Google) |
| URL pública | `ngrok` (temporal) | URL fija de Cloud Run |
| Base de datos | SQLite | Cloud SQL PostgreSQL |
| Trigger de llamadas | `simulate_crm.py` | HTTP POST desde el CRM real |
| Variables de entorno | archivo `.env` | Secret Manager (Google) |

---

## Arquitectura en producción

```
CRM real
    ↓  POST https://claro-agent-xxxx-uc.a.run.app/schedule_call
    ↓  { "customer_id": 2 }
Cloud Run (app.py + Docker)
    ↓  llama ElevenLabs API
ElevenLabs → Twilio → llama al cliente
    ↓  durante la conversación
    GET  /get_customer    →  Cloud Run  →  Cloud SQL
    POST /update_customer →  Cloud Run  →  Cloud SQL
```

---

## Paso 1 — Migrar la base de datos a PostgreSQL

### 1.1 Crear instancia en Cloud SQL

```bash
gcloud sql instances create claro-insurance \
  --database-version=POSTGRES_15 \
  --tier=db-f1-micro \
  --region=us-central1

gcloud sql databases create elevenlabs --instance=claro-insurance

gcloud sql users set-password postgres \
  --instance=claro-insurance \
  --password=TU_PASSWORD_SEGURO
```

### 1.2 Cambios en app.py (SQLite → PostgreSQL)

Reemplazar las importaciones y helpers de conexión:

```python
# Antes (SQLite)
import sqlite3

def get_conn():
    return sqlite3.connect(DB_PATH)

# Después (PostgreSQL)
import psycopg2

def get_conn():
    return psycopg2.connect(os.environ["DATABASE_URL"])
```

Reemplazar `?` por `%s` en todas las queries:

```python
# Antes
cur.execute("SELECT * FROM customers WHERE id = ?", (customer_id,))

# Después
cur.execute("SELECT * FROM customers WHERE id = %s", (customer_id,))
```

### 1.3 Inicializar el schema (una sola vez)

```bash
# Instalar el proxy de Cloud SQL
cloud-sql-proxy TU_PROYECTO:us-central1:claro-insurance &

# Correr el script de creación de tablas
DATABASE_URL="postgresql://postgres:TU_PASSWORD@localhost/elevenlabs" \
  python create_db.py
```

---

## Paso 2 — Dockerizar la aplicación

### 2.1 Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

ENV PORT=8080
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
```

### 2.2 requirements.txt para producción

```txt
fastapi
uvicorn[standard]
psycopg2-binary
httpx
python-dotenv
```

### 2.3 Probar Docker localmente

```bash
docker build -t claro-agent .

docker run -p 8080:8080 \
  -e ELEVENLABS_API_KEY=sk_xxx \
  -e ELEVENLABS_AGENT_ID=agent_xxx \
  -e ELEVENLABS_PHONE_NUMBER_ID=pn_xxx \
  -e DATABASE_URL="postgresql://..." \
  claro-agent
```

---

## Paso 3 — Deploy a Cloud Run

### 3.1 Build y push de la imagen

```bash
gcloud builds submit --tag gcr.io/TU_PROYECTO/claro-agent
```

### 3.2 Deploy

```bash
gcloud run deploy claro-agent \
  --image gcr.io/TU_PROYECTO/claro-agent \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --port 8080 \
  --add-cloudsql-instances TU_PROYECTO:us-central1:claro-insurance \
  --set-env-vars ELEVENLABS_API_KEY=sk_xxx \
  --set-env-vars ELEVENLABS_AGENT_ID=agent_xxx \
  --set-env-vars ELEVENLABS_PHONE_NUMBER_ID=pn_xxx \
  --set-env-vars DATABASE_URL="postgresql://postgres:TU_PASSWORD@/elevenlabs?host=/cloudsql/TU_PROYECTO:us-central1:claro-insurance"
```

> La conexión a Cloud SQL usa Unix socket (`?host=/cloudsql/...`), no TCP. Es más segura y no requiere IP pública.

### 3.3 Obtener la URL pública

```bash
gcloud run services describe claro-agent \
  --region us-central1 \
  --format='value(status.url)'

# Resultado: https://claro-agent-xxxx-uc.a.run.app
```

---

## Paso 4 — Actualizar ElevenLabs con la URL de producción

En el dashboard de ElevenLabs, actualizar las URLs de los tools:

| Tool | URL |
|---|---|
| `get_customer` | `https://claro-agent-xxxx-uc.a.run.app/get_customer` |
| `update_customer` | `https://claro-agent-xxxx-uc.a.run.app/update_customer` |

Esta URL es permanente. No necesitas ngrok en producción.

---

## Paso 5 — Integrar el CRM real

En producción, `simulate_crm.py` es reemplazado por una llamada HTTP desde tu CRM.

El CRM solo necesita hacer esto cuando quiera disparar una llamada:

```
POST https://claro-agent-xxxx-uc.a.run.app/schedule_call
Content-Type: application/json

{ "customer_id": 2 }
```

### Ejemplo en distintos lenguajes

**Python (desde el CRM):**
```python
import httpx

httpx.post(
    "https://claro-agent-xxxx-uc.a.run.app/schedule_call",
    json={"customer_id": 2}
)
```

**JavaScript:**
```javascript
fetch("https://claro-agent-xxxx-uc.a.run.app/schedule_call", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ customer_id: 2 })
})
```

**cURL (para pruebas):**
```bash
curl -X POST https://claro-agent-xxxx-uc.a.run.app/schedule_call \
  -H "Content-Type: application/json" \
  -d '{"customer_id": 2}'
```

---

## Paso 6 — Seguridad (recomendado)

En producción no es ideal tener el endpoint `/schedule_call` abierto al público.

### Opción A — API Key propia
Agregar un header de autenticación que el CRM debe enviar:

```python
# app.py
from fastapi import Header, HTTPException

@app.post("/schedule_call")
async def schedule_call(
    request: Request,
    x_api_key: str = Header(None)
):
    if x_api_key != os.environ["API_SECRET_KEY"]:
        raise HTTPException(status_code=401, detail="Unauthorized")
    ...
```

```bash
# El CRM envía:
curl -X POST https://claro-agent-xxxx-uc.a.run.app/schedule_call \
  -H "x-api-key: TU_SECRET_KEY" \
  -d '{"customer_id": 2}'
```

### Opción B — Cloudflare (opcional)
Poner Cloudflare delante de Cloud Run para WAF, rate limiting y dominio propio:

```
CRM → api.claro-insurance.com (Cloudflare) → Cloud Run
```

```bash
# Mapear dominio en Cloud Run
gcloud run domain-mappings create \
  --service claro-agent \
  --domain api.claro-insurance.com \
  --region us-central1
```

En Cloudflare: agregar CNAME apuntando a `ghs.googlehosted.com` con proxy activo.

---

## Costos estimados (uso bajo)

| Servicio | Costo/mes |
|---|---|
| Cloud Run | ~$0 (2M requests gratis) |
| Cloud SQL `db-f1-micro` | ~$8 |
| Cloudflare | $0 (plan Free) |
| ElevenLabs | según plan contratado |
| Twilio | según minutos de llamada |

---

## Checklist de deploy

- [ ] Cloud SQL creada e inicializada con el schema
- [ ] `app.py` migrado a PostgreSQL (`psycopg2`, `%s`)
- [ ] `Dockerfile` creado
- [ ] Imagen subida a `gcr.io`
- [ ] Cloud Run desplegado con variables de entorno
- [ ] URL de Cloud Run actualizada en los tools de ElevenLabs
- [ ] CRM configurado para hacer POST a `/schedule_call`
- [ ] Autenticación en `/schedule_call` activada
