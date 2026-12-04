import asyncio
from discover import _duckduckgo_company_results

async def main():
    for query in (
        "D2C ecommerce brands careers official company India",
        "AI machine learning startups careers official company United States",
    ):
        print("QUERY", query)
        print(await _duckduckgo_company_results(query))

asyncio.run(main())
