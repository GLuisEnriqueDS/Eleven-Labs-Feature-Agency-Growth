import argparse
import os

import httpx
from dotenv import load_dotenv

load_dotenv()
ELEVENLABS_API_KEY  = os.getenv("ELEVENLABS_API_KEY")
TWILIO_ACCOUNT_SID  = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN   = os.getenv("TWILIO_AUTH_TOKEN")

# Números a importar en modo lote (python import_phone_number.py --batch)
# El sid/token de Twilio se toman de las variables de entorno TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN.
PHONE_NUMBERS = [
    {"phone_number": "+17864081421", "label": "Data Science Test4"},
    {"phone_number": "+17865272076", "label": "Data Science Test6"},
]


def import_phone_number(phone_number: str, label: str, sid: str, token: str):
    response = httpx.post(
        "https://api.elevenlabs.io/v1/convai/phone-numbers",
        headers={"xi-api-key": ELEVENLABS_API_KEY},
        json={
            "phone_number": phone_number,
            "provider": "twilio",
            "label": label,
            "sid": sid,
            "token": token,
        },
        timeout=15,
    )
    print(f"Status: {response.status_code}")
    print(response.json())


def import_batch():
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        raise SystemExit("Faltan TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN en el .env")
    for entry in PHONE_NUMBERS:
        import_phone_number(entry["phone_number"], entry["label"], TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def delete_phone_number(phone_number_id: str):
    response = httpx.delete(
        f"https://api.elevenlabs.io/v1/convai/phone-numbers/{phone_number_id}",
        headers={"xi-api-key": ELEVENLABS_API_KEY},
        timeout=15,
    )
    print(f"Status: {response.status_code}")
    if response.text:
        print(response.json())


def main():
    parser = argparse.ArgumentParser(description="Importa uno o varios números de Twilio en ElevenLabs.")
    parser.add_argument("--phone_number", help="Número en formato E.164, ej. +17373613810")
    parser.add_argument("--label", help="Nombre descriptivo para identificar el número")
    parser.add_argument("--sid", help="Twilio Account SID")
    parser.add_argument("--token", help="Twilio Auth Token")
    parser.add_argument("--batch", action="store_true", help="Importa todos los números definidos en PHONE_NUMBERS")
    parser.add_argument("--delete", help="Elimina el número con este phone_number_id (ej. phnum_xxxx)")
    args = parser.parse_args()

    if args.delete:
        delete_phone_number(args.delete)
    elif args.batch:
        import_batch()
    elif args.phone_number and args.label and args.sid and args.token:
        import_phone_number(args.phone_number, args.label, args.sid, args.token)
    else:
        parser.error("Usa --batch para modo lote, --delete <phone_number_id> para eliminar, o --phone_number --label --sid --token para un solo número.")


if __name__ == "__main__":
    main()


