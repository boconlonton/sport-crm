import os

import requests
from dotenv import load_dotenv

load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


def post_chat(message: str, user_id: str, thread_id: str) -> str:
    url = f"{BACKEND_URL}/api/agent/v2/chat"
    payload = {"message": message, "user_id": user_id, "thread_id": thread_id}
    response = requests.post(url, json=payload, timeout=60)
    response.raise_for_status()
    return response.json()["response"]
