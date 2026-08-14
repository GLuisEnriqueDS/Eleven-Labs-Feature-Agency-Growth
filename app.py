import os
import json
import sqlite3
import httpx
from datetime import datetime
from fastapi import FastAPI, Request
from dotenv import load_dotenv

load_dotenv()
app = FastAPI()

DB_PATH                = os.getenv("DB_PATH", "db/customers.db")
ELEVENLABS_API_KEY     = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_AGENT_ID    = os.getenv("ELEVENLABS_AGENT_ID")
PHONE_NUMBER_ID        = os.getenv("ELEVENLABS_PHONE_NUMBER_ID")

UPDATABLE_FIELDS = ("zip_code", "state", "address", "annual_income", "household_size")

POLICY_COLUMNS = (
    "id", "name", "email", "phone", "agency_name", "policy_type",
    "zip_code", "state", "address", "annual_income", "household_size", "days_to_expire",
)


def get_conn():
    return sqlite3.connect(DB_PATH)


def fetch_policy(customer_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(f"SELECT {', '.join(POLICY_COLUMNS)} FROM customer_policy WHERE id = ?", (customer_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return dict(zip(POLICY_COLUMNS, row))


def log_call(customer_id: int) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO call_log (customer_id, status) VALUES (?, 'initiated')",
        (customer_id,),
    )
    call_id = cur.lastrowid
    conn.commit()
    conn.close()
    return call_id


def complete_log(call_id: int, updated_fields: list):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "UPDATE call_log SET status = 'completed', updated_fields = ?, completed_at = ? WHERE id = ?",
        (json.dumps(updated_fields), datetime.utcnow().isoformat(), call_id),
    )
    conn.commit()
    conn.close()


@app.post("/schedule_call")
async def schedule_call(request: Request):
    body = await request.json()

    customer_id = body.get("customer_id")
    if not customer_id:
        return {"success": False, "error": "customer_id is required"}

    policy = fetch_policy(int(customer_id))
    if not policy:
        return {"success": False, "error": "customer not found"}

    call_id = log_call(policy["id"])

    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.elevenlabs.io/v1/convai/twilio/outbound-call",
            headers={"xi-api-key": ELEVENLABS_API_KEY},
            json={
                "agent_id": ELEVENLABS_AGENT_ID,
                "agent_phone_number_id": PHONE_NUMBER_ID,
                "to_number": policy["phone"],
                "conversation_initiation_client_data": {
                    "dynamic_variables": {
                        "customer_name": policy["name"],
                        "customer_id":   str(policy["id"]),
                        "agency_name":   policy["agency_name"],
                        "policy_type":   policy["policy_type"],
                        "days":          str(policy["days_to_expire"]),
                    }
                },
            },
            timeout=15,
        )

    el_data = response.json()
    print(f"[ElevenLabs] Respuesta: {el_data}")

    return {
        "success": True,
        "call_id": call_id,
        "customer": policy["name"],
        "to_number": policy["phone"],
        "elevenlabs": el_data,
    }

@app.get("/get_policy")
async def get_policy(customer_id: int):
    policy = fetch_policy(customer_id)
    if not policy:
        return {"error": "customer not found"}
    print(f"[get_policy] Datos enviados a ElevenLabs: {policy}")
    return policy

@app.post("/update_policy")
async def update_policy(request: Request):
    body = await request.json()
    print(f"[update_policy] Payload recibido: {body}")

    customer_id = body.get("customer_id")
    if not customer_id:
        return {"success": False, "error": "customer_id is required"}

    try:
        customer_id = int(customer_id)
    except (TypeError, ValueError):
        return {"success": False, "error": "customer_id must be a number"}

    policy = fetch_policy(customer_id)
    if not policy:
        return {"success": False, "error": "customer not found"}

    updates = {f: body[f] for f in UPDATABLE_FIELDS if body.get(f) is not None}

    conn = get_conn()
    cur = conn.cursor()

    # Si es la primera actualización, crear el draft copiando la póliza activa
    cur.execute("SELECT id FROM customer_policy_updated WHERE id = ?", (customer_id,))
    if cur.fetchone() is None:
        cur.execute(
            "INSERT INTO customer_policy_updated SELECT * FROM customer_policy WHERE id = ?",
            (customer_id,),
        )

    if updates:
        set_clause = ", ".join(f"{f} = ?" for f in updates)
        cur.execute(
            f"UPDATE customer_policy_updated SET {set_clause} WHERE id = ?",
            [*updates.values(), customer_id],
        )

    conn.commit()
    conn.close()

    # Cerrar el call_log si viene call_id
    call_id = body.get("call_id")
    if call_id:
        complete_log(int(call_id), list(updates.keys()))

    print(f"[update_policy] Campos actualizados en draft: {list(updates.keys())}")
    return {"success": True, "updated_fields": list(updates.keys())}

