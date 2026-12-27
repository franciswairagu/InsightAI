import os
import requests

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000/api/v1"
).rstrip("/")


def authenticate_with_google(id_token: str) -> dict:
    response = requests.post(
        f"{API_BASE_URL}/auth/google",
        json={"id_token": id_token},
        timeout=15,
    )

    response.raise_for_status()
    return response.json()