import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("SERPER_API_KEY", "")
response = httpx.post(
    "https://google.serper.dev/search",
    headers={"X-API-KEY": key, "Content-Type": "application/json"},
    json={"q": "technology startup companies United States", "num": 3},
    timeout=20,
)
print("key_present", bool(key))
print("key_length", len(key))
print("status", response.status_code)
print(response.text[:1200])
