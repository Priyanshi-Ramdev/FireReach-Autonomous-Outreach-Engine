import os
import re
import httpx
import json
import asyncio
from typing import Optional
from config import settings
from langchain_core.messages import HumanMessage
from database import get_workspace_settings, current_job_id
from llm_factory import get_llm, resilient_ainvoke
from websocket_manager import manager

async def stream_thought(job_id: str, status: str, thought: str):
    if job_id:
        await manager.send_updates(job_id, {"event": "job_update", "updates": {"status": status, "thought": thought}})

async def discover_companies_raw(icp: str, location: Optional[str] = None) -> list:
    job_id = current_job_id.get()
    ws_settings = await get_workspace_settings()
    hunter_key = ws_settings.get("hunter_api_key") or settings.HUNTER_API_KEY
    
    search_term = f"{icp} in {location}" if location else icp
    await stream_thought(job_id, "AI: Mapping Markets", f"Searching for companies matching: {search_term}...")

    icp_text = icp.lower()
    if "e-commerce" in icp_text or "ecommerce" in icp_text or "d2c" in icp_text:
        query = f'D2C ecommerce brands careers official company {location or ""} -wikipedia -letter -amazon -flipkart'
    elif "artificial intelligence" in icp_text or "machine learning" in icp_text or " ai " in f" {icp_text} ":
        query = f'AI machine learning startups careers official company {location or ""} -wikipedia -what-is'
    elif location:
        query = f'("{icp.strip()}" OR {icp.strip()}) company headquarters hiring careers {location.strip()}'
    else:
        query = f'("{icp.strip()}" OR {icp.strip()}) company headquarters hiring careers'

    # 2. Live search fallback (Serper or Bing RSS)
    serper_api_key = ws_settings.get("serper_api_key") or settings.SERPER_API_KEY
    if not serper_api_key:
        await stream_thought(job_id, "AI: Live Search", "Using live web search fallback.")
        organic = await _duckduckgo_company_results(query)
        return _serper_company_fallback(organic)

    url = "https://google.serper.dev/search"
        
    payload = json.dumps({"q": query, "num": 10})
    headers = {'X-API-KEY': serper_api_key, 'Content-Type': 'application/json'}

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(url, headers=headers, content=payload)
            data = r.json()
            if r.status_code >= 400 or not data.get("organic"):
                data = {"organic": await _duckduckgo_company_results(query)}
        organic = data.get("organic", [])
        deterministic = _serper_company_fallback(organic)

        _, llms = await get_llm(ws_settings, model_type="instant")
        context = "\n".join([
            f"- {item.get('title')} | URL: {item.get('link')} | {item.get('snippet')}" 
            for item in data.get('organic', [])[:30]
        ])
        
        prompt = (
            f"Based on these results, identify all unique, matching real companies (up to 15) that match the ICP: {icp}" + (f" and location: {location}" if location else "") + ".\n"
            "For each company, extract its name, its primary website domain (e.g. stripe.com), and a brief description/industry.\n"
            "CRITICAL: The domain MUST be the official website domain of the company (e.g. 'companyname.com'). Do NOT use directory domains like dnb.com, zaubacorp.com, indiamart.com, linkedin.com, local registries, or yellowpages. If the official website is not present in the results for a company, set the domain to 'unknown'.\n"
            "Output ONLY a valid JSON array of objects with NO extra text. Format:\n"
            '[{"name": "Company Name", "domain": "domain.com", "description": "brief industry/description"}, ...]\n\n'
            f"Results:\n{context}"
        )

        try:
            res = await resilient_ainvoke(llms, [HumanMessage(content=prompt)], job_id=job_id)
            content = res.content.strip()
        except Exception:
            return deterministic or []

        if "```" in content: content = content.split("```")[1].replace("json", "").strip()
        
        try:
            parsed = json.loads(content)
            if isinstance(parsed, list):
                seen = set()
                deduped = []
                for item in parsed:
                    name = item.get("name")
                    if not name:
                        continue
                    name_clean = name.strip().lower()
                    domain_clean = item.get("domain", "").strip().lower()
                    
                    if name_clean not in seen:
                        seen.add(name_clean)
                        if domain_clean and domain_clean not in ["", "unknown", "none"]:
                            seen.add(domain_clean)
                        deduped.append(item)
                if deduped:
                    return deduped
        except Exception:
            pass
        organic = data.get("organic", [])
        deterministic = _serper_company_fallback(organic)
        return deterministic or []
    except Exception as e:
        await stream_thought(job_id, "AI: Discovery Failed", f"Live company discovery failed: {str(e)[:120]}")
        return []

def _serper_company_fallback(items: list) -> list:
    from urllib.parse import urlparse
    import re

    directory_hosts = {"linkedin.com", "crunchbase.com", "techcrunch.com", "dnb.com", "zaubacorp.com", "indiamart.com", "yellowpages.com", "facebook.com", "instagram.com", "wikipedia.org", "netflix.com", "imdb.com", "justwatch.com", "rottentomatoes.com", "streamfind.com", "zee5.com", "microsoft.com", "justanswer.com", "reddit.com", "quora.com", "stackoverflow.com", "github.com", "youtube.com"}
    invalid_title_patterns = ("watch", "series", "tv shows", "movies", "streaming", "episode", "top 100", "top 250", "login", "password", "troubleshooting", "how to", "outlook", "frequent prompts", "what is", "definition", "learn", "explained", "guide", "best ", "top ", "letter e", "wikipedia", "github topics")
    fallback = []
    seen = set()
    for item in items:
        link = item.get("link") or ""
        title = (item.get("title") or "").strip()
        snippet = (item.get("snippet") or "").strip()
        if not link or not title:
            continue
        host = urlparse(link).hostname or ""
        if host.startswith("www."):
            host = host[4:]
        if any(host == d or host.endswith("." + d) for d in directory_hosts):
            continue
        if any(re.search(pattern, title, re.I) for pattern in invalid_title_patterns):
            continue
        relevance_text = f"{title} {snippet}".lower()
        relevant_terms = ("saas", "software", "technology", "startup", "funding", "engineer", "b2b", "cloud", "platform", "hiring", "series b", "ecommerce", "e-commerce", "d2c", "retail", "marketing", "artificial intelligence", "machine learning", "data science", "customer")
        if not any(term in relevance_text for term in relevant_terms):
            continue
        name = re.split(r"\s+(?:-|—|\|)\s+", title)[0].strip()
        name = re.sub(r"\s+(Official|Official Website|Homepage)$", "", name, flags=re.I).strip()
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        fallback.append({"name": name, "domain": host or "unknown", "description": snippet[:220] or "Live search result"})
    return fallback[:15]

async def discover_leads_raw(company: str, domain: str, icp: str) -> list:
    job_id = current_job_id.get()
    ws_settings = await get_workspace_settings()
    serper_api_key = ws_settings.get("serper_api_key") or settings.SERPER_API_KEY
    hunter_key = ws_settings.get("hunter_api_key") or settings.HUNTER_API_KEY

    await stream_thought(job_id, "AI: Searching Leadership", f"Finding real decision-makers at {company}...")

    verified_leads = []

    # Hunter is authoritative for this step: domain + real employee/role data.
    if hunter_key and domain and domain not in ("unknown", "none", ""):
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(
                    "https://api.hunter.io/v2/domain-search",
                    params={"domain": domain, "api_key": hunter_key, "limit": 10, "type": "personal"},
                )
                data = response.json()

            contacts = data.get("data", {}).get("emails", []) if data.get("data") else []
            priority_roles = ("cto", "chief", "vp", "vice president", "head", "director", "founder", "president", "engineering", "technology", "marketing", "growth")

            def lead_priority(contact):
                title = (contact.get("position") or "").lower()
                verification = (contact.get("verification") or {}).get("status")
                confidence = contact.get("confidence") or 0
                role_score = sum(10 for role in priority_roles if role in title)
                verification_score = 40 if verification == "valid" else (20 if (contact.get("confidence") or 0) >= 70 else 0)
                decision_score = 20 if contact.get("decision_maker") else 0
                return role_score + verification_score + decision_score + confidence

            contacts.sort(key=lead_priority, reverse=True)

            for contact in contacts:
                first = (contact.get("first_name") or "").strip()
                last = (contact.get("last_name") or "").strip()
                email = (contact.get("value") or "").strip()
                title = (contact.get("position") or "Decision Maker").strip()
                verification = (contact.get("verification") or {}).get("status")
                confidence = contact.get("confidence") or 0

                if not first or not last or not email:
                    continue
                if f"{first} {last}".strip().lower() in ("jane doe", "john doe", "unknown unknown"):
                    continue
                if not title or title.lower() in ("decision maker", "unknown", "executive"):
                    if not contact.get("decision_maker"):
                        continue

                verified_leads.append({
                    "first_name": first,
                    "last_name": last,
                    "title": title,
                    "email": email,
                    "confidence": confidence if verification == "valid" else max(confidence, 40),
                    "status": "found" if verification == "valid" or confidence >= 70 else "unverified",
                    "source": "Hunter.io",
                })

                if len(verified_leads) >= 8:
                    break
        except Exception as exc:
            await stream_thought(job_id, "AI: Hunter Search", f"Hunter lookup unavailable: {str(exc)[:80]}")

    if verified_leads:
        return verified_leads

    # Optional live-search fallback for a profile-only result. It never invents names or emails.
    if serper_api_key:
        try:
            import re
            words = [word for word in re.findall(r"\b\w+\b", icp.lower()) if len(word) > 3]
            query = f'{company} CTO OR VP OR director OR founder {" ".join(words[:5])} LinkedIn'
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(
                    "https://google.serper.dev/search",
                    headers={"X-API-KEY": serper_api_key, "Content-Type": "application/json"},
                    content=json.dumps({"q": query, "num": 10}),
                )
                data = response.json()

            if response.status_code < 400:
                _, llms = await get_llm(ws_settings, model_type="instant")
                context = "\n".join([
                    f"- {item.get('title')} | {item.get('snippet')} | {item.get('link')}"
                    for item in data.get("organic", [])[:10]
                ])
                prompt = (
                    f"Extract only real decision-makers who work at {company} from these live search results. "
                    f"ICP context: {icp}. Return ONLY a JSON array, with first_name, last_name, title, "
                    f"and email (empty string if unknown). Never invent people. Format: "
                    f'[{{"first_name":"Jane","last_name":"Doe","title":"VP Engineering","email":""}}]\n\nResults:\n{context}'
                )
                try:
                    result = await resilient_ainvoke(llms, [HumanMessage(content=prompt)], job_id=job_id)
                    content = result.content.strip()
                    if "```" in content:
                        content = content.split("```")[1].replace("json", "").strip()
                    candidates = json.loads(content)
                    if not isinstance(candidates, list):
                        candidates = []
                    for candidate in candidates:
                        first = (candidate.get("first_name") or "").strip()
                        last = (candidate.get("last_name") or "").strip()
                        if not first or not last or first.lower() in ("unknown", "general"):
                            continue
                        verified_leads.append({
                            "first_name": first,
                            "last_name": last,
                            "title": candidate.get("title") or "Decision Maker",
                            "email": candidate.get("email") or "",
                            "confidence": 35,
                            "status": "unverified",
                            "source": "Live search profile",
                        })
                        if len(verified_leads) >= 6:
                            break
                except Exception:
                    pass
        except Exception:
            pass

    return verified_leads[:8]

async def _duckduckgo_company_results(query: str) -> list:
    import xml.etree.ElementTree as ET

    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as client:
            r = await client.get("https://www.bing.com/search", params={"q": query, "format": "rss", "count": 10})
        root = ET.fromstring(r.text)
        items = []
        for node in root.findall(".//item"):
            title = (node.findtext("title") or "").strip()
            link = (node.findtext("link") or "").strip()
            snippet = (node.findtext("description") or "").strip()
            if title and link.startswith("http"):
                items.append({"title": title, "link": link, "snippet": snippet or "Result discovered through live web search"})
        return items[:10]
    except Exception:
        return []
