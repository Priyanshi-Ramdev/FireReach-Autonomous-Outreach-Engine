import os
import asyncio
import httpx
from dotenv import load_dotenv
from database import ensure_database_ready, get_workspace_settings

load_dotenv()

async def main():
    await ensure_database_ready()
    ws = await get_workspace_settings()
    key = ws.get("hunter_api_key") or os.getenv("HUNTER_API_KEY", "")
    print("key_present", bool(key), "key_source", "workspace" if ws.get("hunter_api_key") else "env")
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get("https://api.hunter.io/v2/domain-search", params={"domain":"datadog.com","api_key":key,"limit":30,"type":"personal"})
    print("status", r.status_code)
    print("body", r.text[:1500])
    data = r.json()
    contacts = data.get("data", {}).get("emails", [])
    print("contacts", len(contacts))
    print([(c.get("first_name"), c.get("last_name"), c.get("position"), c.get("value"), c.get("verification")) for c in contacts[:10]])

asyncio.run(main())
