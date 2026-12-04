import asyncio
from database import ensure_database_ready
from discover import discover_leads_raw

async def main():
    await ensure_database_ready()
    print(await discover_leads_raw("Datadog", "datadog.com", "cloud observability engineering leaders"))

asyncio.run(main())
