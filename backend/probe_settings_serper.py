import asyncio
import os
from dotenv import load_dotenv
from database import ensure_database_ready, get_workspace_settings

load_dotenv()

async def main():
    await ensure_database_ready()
    ws = await get_workspace_settings()
    env_key = os.getenv("SERPER_API_KEY", "")
    ws_key = ws.get("serper_api_key") or ""
    print("env_key_length", len(env_key))
    print("workspace_key_length", len(ws_key))
    print("keys_match", bool(env_key and ws_key and env_key == ws_key))

asyncio.run(main())
