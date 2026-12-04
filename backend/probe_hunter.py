import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("HUNTER_API_KEY", "")

for url, params in (
    ("https://api.hunter.io/v2/discover", {"query": "AI machine learning startups United States", "api_key": key, "limit": 20}),
    ("https://api.hunter.io/v2/domain-search", {"domain": "datadog.com", "api_key": key, "limit": 5}),
):
    try:
        response = httpx.get(url, params=params, timeout=20)
        print(url, response.status_code)
        print(response.text[:3000])
    except Exception as exc:
        print(url, type(exc).__name__, str(exc))
