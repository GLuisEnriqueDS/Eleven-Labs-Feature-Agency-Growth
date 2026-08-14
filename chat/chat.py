import os
import sys
import sqlite3
import threading
import time
import argparse
from pathlib import Path
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs
from elevenlabs.conversational_ai.conversation import Conversation, ConversationInitiationData

load_dotenv(Path(__file__).parent.parent / ".env")

DB_PATH    = Path(__file__).parent.parent / os.getenv("DB_PATH", "db/customers.db")
elevenlabs = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))
agent_id   = os.getenv("ELEVENLABS_AGENT_ID_CHAT")


def fetch_policy(customer_id: int):
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    cur.execute(
        "SELECT id, name, agency_name, policy_type, days_to_expire FROM customer_policy WHERE id = ?",
        (customer_id,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "name": row[1], "agency_name": row[2], "policy_type": row[3], "days_to_expire": row[4]}


def start_chat(customer_id: int = None):
    config = None

    if customer_id:
        policy = fetch_policy(customer_id)
        if not policy:
            print(f"[ERROR] Cliente {customer_id} no encontrado en la BD.")
            sys.exit(1)
        print(f"\n[CRM] Iniciando chat outbound para: {policy['name']} (ID: {policy['id']})")
        config = ConversationInitiationData(
            dynamic_variables={
                "customer_name": policy["name"],
                "customer_id":   str(policy["id"]),
                "agency_name":   policy["agency_name"],
                "policy_type":   policy["policy_type"],
                "days":          str(policy["days_to_expire"]),
            }
        )

    conversation = Conversation(
        elevenlabs,
        agent_id,
        requires_auth=True,
        audio_interface=None,
        config=config,
        callback_agent_response=lambda r: print(f"\nAgente: {r}\nTú: ", end="", flush=True),
        callback_user_transcript=lambda t: None,
    )

    def input_loop():
        time.sleep(3)
        print("\nEscribe tu mensaje y presiona Enter. Escribe 'salir' para terminar.\n")
        print("Tú: ", end="", flush=True)
        while True:
            try:
                user_input = input()
                if user_input.strip().lower() in ("salir", "exit", "quit"):
                    print("\nTerminando conversación...")
                    conversation.end_session()
                    break
                if user_input.strip():
                    conversation.send_user_message(user_input.strip())
                    print("Tú: ", end="", flush=True)
            except (KeyboardInterrupt, EOFError):
                conversation.end_session()
                break

    threading.Thread(target=input_loop, daemon=True).start()
    conversation.start_session()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chat con Agente Claro Insurance")
    parser.add_argument("--customer_id", type=int, help="ID del cliente (outbound)")
    args = parser.parse_args()

    start_chat(customer_id=args.customer_id)
