import asyncio
import traceback
import httpx
import json
from discover import discover_companies_raw
from database import current_job_id, get_workspace_settings
from config import settings
from llm_factory import get_llm

async def test_run():
    current_job_id.set("test-job-id-12345")
    icp = "textile companies"
    location = "Panipat"
    print(f"Running discovery for '{icp}' in '{location}'...")
    
    # Let's inspect the Serper request directly first
    ws_settings = await get_workspace_settings()
    serper_api_key = ws_settings.get("serper_api_key") or settings.SERPER_API_KEY
    print(f"Using Serper Key: {serper_api_key[:10]}...")
    
    url = "https://google.serper.dev/search"
    query = f"{icp} in {location} official website -site:indiamart.com -site:dnb.com -site:zaubacorp.com -site:justdial.com -site:linkedin.com -site:zoominfo.com -site:yellowpages.com -site:facebook.com -site:instagram.com -site:wikipedia.org"
    payload = json.dumps({"q": query, "num": 10})
    headers = {'X-API-KEY': serper_api_key, 'Content-Type': 'application/json'}
    
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(url, headers=headers, content=payload)
            print(f"Serper Response Status: {r.status_code}")
            data = r.json()
            organic = data.get("organic", [])
            print(f"Serper returned {len(organic)} organic results.")
            if organic:
                print(f"First result: {organic[0].get('title')} | URL: {organic[0].get('link')}")
    except Exception as e:
        print("Failed direct Serper call:")
        traceback.print_exc()

    # Now run the actual function
    try:
        companies = await discover_companies_raw(icp, location)
        print(f"\nSUCCESS! Found {len(companies)} companies:")
        for idx, comp in enumerate(companies, 1):
            print(f"{idx}. {comp.get('name')} | Domain: {comp.get('domain')} | Description: {comp.get('description')}")
    except Exception as e:
        print(f"Error occurred during discovery:")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_run())
