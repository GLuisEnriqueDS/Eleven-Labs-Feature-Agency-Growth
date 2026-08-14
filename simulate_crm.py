import argparse
import httpx

API_BASE = "http://localhost:8000"


def trigger_twilio(customer_id: int):
    print(f"\n[CRM] Disparando llamada de VOZ vía Twilio para cliente ID={customer_id}...")
    try:
        response = httpx.post(f"{API_BASE}/schedule_call", json={"customer_id": customer_id}, timeout=20)
        #http://localhost:8000/schedule_call
        #@app.post("/schedule_call")
        data = response.json()
    except httpx.ConnectError:
        print("[ERROR] No se pudo conectar a la API.")
        return

    if data.get("success"):
        print(f"[CRM] Llamada iniciada correctamente.")
        print(f"      Cliente   : {data.get('customer')}")
        print(f"      Número    : {data.get('to_number')}")
        print(f"      call_id   : {data.get('call_id')}")
        print(f"      ElevenLabs: {data.get('elevenlabs')}")
    else:
        print(f"[CRM] Error: {data.get('error')}")


def main():
    parser = argparse.ArgumentParser(description="Simula el CRM disparando una llamada outbound vía Twilio.")
    parser.add_argument("--customer_id", type=int, required=True, help="ID del cliente")
    args = parser.parse_args()

    try:
        trigger_twilio(args.customer_id)
    except KeyboardInterrupt:
        print("\n[CRM] Sesión terminada.")


if __name__ == "__main__":
    main()
