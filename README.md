# ElevenLabs Outbound Renewal Agent — Prototipo

Agente de voz con IA que llama a clientes de Claro Insurance para gestionar la renovación de su póliza y actualizar sus datos (zip code, estado, dirección, ingreso anual, número de dependientes), siguiendo el flujo definido en `notes/system_prompt.txt`. Disparado desde el CRM, usa ElevenLabs Conversational AI como motor y Twilio como canal telefónico.

> Por ahora el proyecto se enfoca únicamente en el canal de llamada telefónica vía Twilio. Los canales de chat de texto y voz local por micrófono (`chat/`) quedan fuera de uso por el momento.

---

## Arquitectura

```
CRM (simulate_crm.py)
    ↓  POST /schedule_call
API Python (app.py)  →  ElevenLabs API
                              ↓  Twilio
                         Llamada al cliente
                              ↓  durante la conversación
                    GET  /get_policy      → lee la póliza activa
                    POST /update_policy   → guarda cambios en un draft
                              ↓
                         SQLite (customer_policy_updated + call_log)
```

---

## Estructura

```
eleven_labs_first_test/
├── app.py                   API FastAPI: /schedule_call, /get_policy, /update_policy
├── simulate_crm.py          Simula el CRM disparando una llamada outbound vía Twilio
├── chat/
│   └── chat.py              (sin uso por ahora) Cliente de chat de texto contra ElevenLabs
├── db/
│   ├── create_db.py         Inicializa la BD SQLite con datos de ejemplo
│   └── customers.db         Base de datos local (no versionada)
├── import_phone_number.py   Registra/elimina números Twilio en ElevenLabs
├── notes/
│   ├── system_prompt.txt    Prompt del agente (pegar en ElevenLabs)
│   ├── get_policy.json      Definición del tool get_policy para ElevenLabs
│   ├── update_policy.json   Definición del tool update_policy para ElevenLabs
│   └── PRODUCCION.md        Guía de migración a producción (Cloud Run + Cloud SQL)
├── .env                     Variables de entorno (no versionado)
└── .gitignore
```

> `update_phone.py` está desactualizado (referencia una tabla `customers` que ya no existe en el schema actual) — no se usa en el flujo actual.

---

## Base de datos

| Tabla | Descripción |
|---|---|
| `customer_policy` | Póliza activa del cliente. Solo lectura desde la API. |
| `customer_policy_updated` | Draft con los cambios confirmados por el cliente durante la llamada/chat. |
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
3. Registrar el número Twilio → copiar el **Phone Number ID** (o usar `import_phone_number.py`)
4. Ir a **Agents** → crear agente nuevo
   - Voz: español
   - System prompt: pegar el contenido de `notes/system_prompt.txt`
   - Agregar tool `get_policy`: importar `notes/get_policy.json` (o crearlo manualmente `GET https://TU-URL/get_policy`)
   - Agregar tool `update_policy`: importar `notes/update_policy.json` (o crearlo manualmente `POST https://TU-URL/update_policy`)
5. Copiar el **Agent ID** (voz y/o chat, según el agente que crees)
6. Ir a **Settings → API Keys** → copiar la **API Key**

---

## Instalación

```bash
# 1. Instalar dependencias
pip install fastapi "uvicorn[standard]" httpx python-dotenv elevenlabs

# 2. Configurar variables de entorno
# Crear un archivo .env en la raíz (ver sección "Variables de entorno" abajo)

# 3. Inicializar la base de datos
python db/create_db.py
```

---

## Ejecución

```bash
# Terminal 1 — levantar la API
uvicorn app:app --reload

# Terminal 2 — exponer al internet para que ElevenLabs llegue a tu API local
ngrok http 8000
# Copiar la URL de ngrok (ej: https://xxxx.ngrok-free.app)
# Actualizar las URLs de los tools get_policy / update_policy en ElevenLabs con esa URL

# Terminal 3 — disparar una llamada desde el CRM simulado
python simulate_crm.py --customer_id 2
```

---

## Endpoints

### `POST /schedule_call`
Disparado por el CRM. Registra la llamada en `call_log` y le pide a ElevenLabs que llame al cliente vía Twilio.

```json
// Request
{ "customer_id": 2 }

// Response
{
  "success": true,
  "call_id": 1,
  "customer": "Maria Gomez",
  "to_number": "8095555678",
  "elevenlabs": { ... }
}
```

### `GET /get_policy?customer_id=2`
ElevenLabs consulta los datos de la póliza activa durante la conversación.

```json
// Response
{
  "id": 2,
  "name": "Maria Gomez",
  "email": "maria.gomez@example.com",
  "phone": "8095555678",
  "agency_name": "Claro Insurance",
  "policy_type": "Salud",
  "zip_code": "00601",
  "state": "PR",
  "address": "Av. Independencia 45, Aguadilla",
  "annual_income": 38000.0,
  "household_size": 2,
  "days_to_expire": 14
}
```

### `POST /update_policy`
ElevenLabs guarda en el draft (`customer_policy_updated`) los campos que el cliente confirmó durante la conversación.

```json
// Request
{
  "customer_id": 2,
  "zip_code": "00602",
  "call_id": 1
}

// Response
{ "success": true, "updated_fields": ["zip_code"] }
```

Campos actualizables: `zip_code`, `state`, `address`, `annual_income`, `household_size`.

---

## Variables de entorno

| Variable | Origen | Descripción |
|---|---|---|
| `ELEVENLABS_API_KEY` | ElevenLabs → Settings → API Keys | Autenticación con ElevenLabs |
| `ELEVENLABS_AGENT_ID` | ElevenLabs → Agents | ID del agente de voz (usado por `app.py`) |
| `ELEVENLABS_PHONE_NUMBER_ID` | ElevenLabs → Phone Numbers | ID del número Twilio registrado |
| `DB_PATH` | Local | Ruta al archivo SQLite (default: `db/customers.db`) |

⚠️ **Nunca subas el archivo `.env` al repositorio** — contiene claves de API en texto plano. Ya está excluido en `.gitignore`.

---

## Migración a producción

Ver [`notes/PRODUCCION.md`](notes/PRODUCCION.md) para la guía completa (SQLite → Cloud SQL PostgreSQL, Docker, Cloud Run, autenticación del endpoint `/schedule_call`).
