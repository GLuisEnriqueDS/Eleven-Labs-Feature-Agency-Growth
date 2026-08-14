# ElevenLabs Outbound Call Agent — Prototipo

Agente de voz con IA que realiza llamadas salientes a clientes para actualizar sus datos de contacto. Disparado desde el CRM, usa ElevenLabs como motor conversacional y Twilio como canal de llamadas.

---

## Arquitectura

```
CRM (simulate_crm.py)
    ↓  POST /schedule_call
API Python (app.py)  →  ElevenLabs API
                              ↓  Twilio
                         Llamada al cliente
                              ↓  durante la conversación
                    GET  /get_customer      → lee datos originales
                    POST /update_customer   → guarda cambios
                              ↓
                         SQLite (customers_updated + call_log)
```

---

## Estructura

```
eleven_labs_v2/
├── app.py              API FastAPI con los 3 endpoints
├── create_db.py        Inicializa la base de datos SQLite
├── simulate_crm.py     Simula el CRM disparando una llamada
├── system_prompt.txt   Prompt del agente (pegar en ElevenLabs)
├── requirements.txt
├── .env.example        Variables de entorno requeridas
└── README.md
```

---

## Base de datos

| Tabla | Descripción |
|---|---|
| `customers` | Datos originales del CRM. Solo lectura. |
| `customers_updated` | Copia del cliente con los cambios aplicados por el agente. |
| `call_log` | Historial de llamadas: estado, campos actualizados, timestamps. |

---

## Requisitos previos

### Twilio
1. Crear cuenta en [twilio.com](https://twilio.com)
2. Adquirir un número de teléfono
3. Copiar **Account SID** y **Auth Token**

### ElevenLabs
1. Crear cuenta en [elevenlabs.io](https://elevenlabs.io)
2. Ir a **Conversational AI → Phone Numbers** → conectar Twilio (Account SID + Auth Token)
3. Registrar el número Twilio → copiar el **Phone Number ID**
4. Ir a **Agents** → crear agente nuevo
   - Voz: español
   - System prompt: pegar el contenido de `system_prompt.txt`
   - Agregar tool `get_customer`: `GET https://TU-URL/get_customer`
   - Agregar tool `update_customer`: `POST https://TU-URL/update_customer`
5. Copiar el **Agent ID**
6. Ir a **Settings → API Keys** → copiar la **API Key**

---

## Instalación

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Configurar variables de entorno
cp .env.example .env
# Editar .env y pegar las credenciales de ElevenLabs

# 3. Inicializar la base de datos
python create_db.py
```

---

## Ejecución

```bash
# Terminal 1 — levantar la API
uvicorn app:app --reload

# Terminal 2 — exponer al internet para que ElevenLabs llegue a tu API local
ngrok http 8000
# Copiar la URL de ngrok (ej: https://xxxx.ngrok-free.app)
# Actualizar las URLs de los tools en ElevenLabs con esa URL

# Terminal 3 — disparar una llamada desde el CRM
python simulate_crm.py --customer_id 2
```

---

## Endpoints

### `POST /schedule_call`
Disparado por el CRM. Registra la llamada y le pide a ElevenLabs que llame al cliente vía Twilio.

```json
// Request
{ "customer_id": 2 }

// Response
{
  "success": true,
  "call_id": 1,
  "customer": "Maria Gomez",
  "to_number": "8095555678"
}
```

### `GET /get_customer?customer_id=2`
ElevenLabs consulta los datos del cliente durante la conversación.

```json
// Response
{
  "id": 2,
  "name": "Maria Gomez",
  "email": "maria.gomez@example.com",
  "phone": "8095555678",
  "address": "Av. Independencia 45, Santiago"
}
```

### `POST /update_customer`
ElevenLabs actualiza los datos que el cliente confirmó durante la llamada.

```json
// Request
{
  "customer_id": 2,
  "email": "maria.nueva@gmail.com",
  "call_id": 1
}

// Response
{ "success": true, "updated_fields": ["email"] }
```

---

## Variables de entorno

| Variable | Origen | Descripción |
|---|---|---|
| `ELEVENLABS_API_KEY` | ElevenLabs → Settings → API Keys | Autenticación con ElevenLabs |
| `ELEVENLABS_AGENT_ID` | ElevenLabs → Agents → tu agente | ID del agente de voz |
| `ELEVENLABS_PHONE_NUMBER_ID` | ElevenLabs → Phone Numbers | ID del número Twilio registrado |
| `DB_PATH` | Local | Ruta al archivo SQLite (default: `customers.db`) |

---

## Migración a producción

Para producción reemplazar:
- **SQLite** → Cloud SQL (PostgreSQL)
- **ngrok** → Cloud Run con URL pública permanente
- **simulate_crm.py** → llamada HTTP real desde el CRM
