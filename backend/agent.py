from langgraph.graph import StateGraph, START, END
from typing import TypedDict, List, Dict, Any, Optional
from prompts import SYSTEM_PROMPT
from tools import (
    tool_signal_harvester,
    tool_research_analyst,
    tool_outreach_automated_sender,
    tool_company_finder,
    tool_lead_finder
)
from database import current_job_id, update_job_state, get_job_state, get_workspace_settings
from config import settings
from websocket_manager import manager
from llm_factory import get_llm
import json
import asyncio

# 1. State Definition
class AgentState(TypedDict):
    job_id: str
    icp: str
    company: Optional[str]
    domain: Optional[str]
    email: Optional[str]
    signals: Optional[str]
    research: Optional[str]
    lead_name: Optional[str]
    lead_title: Optional[str]
    email_draft: Optional[str]
    status: Optional[str]
    error: Optional[str]

# 2. Graph Node Implementations

async def company_discovery_node(state: AgentState) -> Dict[str, Any]:
    job_id = state.get("job_id")
    current_job_id.set(job_id)
    
    if state.get("company"):
        return {} # Already provided, skip discovery
        
    await update_job_state(job_id, {"status": "finding_companies", "thought": "LangGraph: Discovering companies matching ICP..."})
    
    try:
        res = await tool_company_finder.ainvoke({"icp": state["icp"]})
        companies = json.loads(res)
        if isinstance(companies, list) and companies:
            top_company = companies[0]
            name = top_company.get("name", "")
            domain = top_company.get("domain", "")
            
            # Persist company name to DB immediately
            await update_job_state(job_id, {"target_company": name})
            return {"company": name, "domain": domain}
        else:
            raise ValueError(f"No company matched the ICP criteria: {res}")
    except Exception as e:
        error_msg = f"Company discovery failed: {str(e)}"
        await update_job_state(job_id, {"status": "failed", "error": error_msg})
        return {"status": "failed", "error": error_msg}

async def lead_discovery_node(state: AgentState) -> Dict[str, Any]:
    job_id = state.get("job_id")
    current_job_id.set(job_id)
    
    if state.get("email") and "@" in state.get("email", ""):
        return {} # Email already provided, skip discovery
        
    company = state.get("company")
    domain = state.get("domain", "")
    if not company:
        error_msg = "Lead finder skipped: company missing"
        await update_job_state(job_id, {"status": "failed", "error": error_msg})
        return {"status": "failed", "error": error_msg}
        
    await update_job_state(job_id, {"status": "finding_leads", "thought": f"LangGraph: Discovering decision makers at {company}..."})
    
    try:
        res = await tool_lead_finder.ainvoke({
            "company": company,
            "domain": domain,
            "icp": state["icp"]
        })
        lead_info = json.loads(res)
        
        # If it fallback-returned a list of dicts, get first
        if isinstance(lead_info, list) and lead_info:
            lead_info = lead_info[0]
            
        if isinstance(lead_info, dict):
            email = lead_info.get("email", "")
            name = lead_info.get("name", "")
            title = lead_info.get("title", "")
            
            # Check if email is empty or invalid
            if not email or "lookup-needed" in email:
                email = f"lookup-needed@{domain}" if domain else "lookup-needed@company.com"
            
            # Persist lead coordinates to DB
            await update_job_state(job_id, {
                "target_email": email,
                "lead_name": name,
                "lead_title": title,
                "lead_confidence": lead_info.get("confidence", 0)
            })
            return {
                "email": email,
                "lead_name": name,
                "lead_title": title
            }
        else:
            raise ValueError(f"Invalid lead finder result format: {res}")
    except Exception as e:
        error_msg = f"Lead discovery failed: {str(e)}"
        await update_job_state(job_id, {"status": "failed", "error": error_msg})
        return {"status": "failed", "error": error_msg}

async def signal_harvesting_node(state: AgentState) -> Dict[str, Any]:
    job_id = state.get("job_id")
    current_job_id.set(job_id)
    
    company = state.get("company")
    if not company:
        error_msg = "Signal harvester skipped: company missing"
        await update_job_state(job_id, {"status": "failed", "error": error_msg})
        return {"status": "failed", "error": error_msg}
        
    await update_job_state(job_id, {"status": "harvesting_signals", "thought": f"LangGraph: Searching live news and buying signals for {company}..."})
    
    try:
        res = await tool_signal_harvester.ainvoke({"company": company})
        # The tool automatically updates the job state database
        return {"signals": res}
    except Exception as e:
        error_msg = f"Signal harvesting failed: {str(e)}"
        await update_job_state(job_id, {"status": "failed", "error": error_msg})
        return {"status": "failed", "error": error_msg}

async def research_analysis_node(state: AgentState) -> Dict[str, Any]:
    job_id = state.get("job_id")
    current_job_id.set(job_id)
    
    signals = state.get("signals") or "[]"
    await update_job_state(job_id, {"status": "analyzing_research", "thought": "LangGraph: Analyzing research signals..."})
    
    try:
        res = await tool_research_analyst.ainvoke({
            "signals": signals,
            "icp": state["icp"]
        })
        # The tool automatically updates the job state database
        return {"research": res}
    except Exception as e:
        error_msg = f"Research analysis failed: {str(e)}"
        await update_job_state(job_id, {"status": "failed", "error": error_msg})
        return {"status": "failed", "error": error_msg}

async def email_sender_node(state: AgentState) -> Dict[str, Any]:
    job_id = state.get("job_id")
    current_job_id.set(job_id)
    
    email = state.get("email")
    company = state.get("company")
    research = state.get("research") or ""
    
    if not email:
        error_msg = "Email composer skipped: lead email missing"
        await update_job_state(job_id, {"status": "failed", "error": error_msg})
        return {"status": "failed", "error": error_msg}
    if not company:
        error_msg = "Email composer skipped: company missing"
        await update_job_state(job_id, {"status": "failed", "error": error_msg})
        return {"status": "failed", "error": error_msg}
        
    await update_job_state(job_id, {"status": "generating_draft", "thought": f"LangGraph: Copywriting and dispatching outreach email to {email}..."})
    
    try:
        await tool_outreach_automated_sender.ainvoke({
            "signals": research,
            "icp": state["icp"],
            "company": company,
            "email_address": email
        })
        
        # Read final state written by tool_outreach_automated_sender
        db_state = await get_job_state(job_id)
        return {
            "email_draft": db_state.get("email_draft"),
            "status": db_state.get("status")
        }
    except Exception as e:
        error_msg = f"Email dispatch failed: {str(e)}"
        await update_job_state(job_id, {"status": "failed", "error": error_msg})
        return {"status": "failed", "error": error_msg}

# 3. Conditional routing logic
def check_status(state: AgentState) -> str:
    if state.get("status") == "failed" or state.get("error"):
        return "fail"
    return "next"

# 4. Constructing StateGraph
workflow = StateGraph(AgentState)

workflow.add_node("company_discovery", company_discovery_node)
workflow.add_node("lead_discovery", lead_discovery_node)
workflow.add_node("signal_harvesting", signal_harvesting_node)
workflow.add_node("research_analysis", research_analysis_node)
workflow.add_node("email_sender", email_sender_node)

workflow.add_edge(START, "company_discovery")

workflow.add_conditional_edges(
    "company_discovery",
    check_status,
    {
        "fail": END,
        "next": "lead_discovery"
    }
)
workflow.add_conditional_edges(
    "lead_discovery",
    check_status,
    {
        "fail": END,
        "next": "signal_harvesting"
    }
)
workflow.add_conditional_edges(
    "signal_harvesting",
    check_status,
    {
        "fail": END,
        "next": "research_analysis"
    }
)
workflow.add_conditional_edges(
    "research_analysis",
    check_status,
    {
        "fail": END,
        "next": "email_sender"
    }
)

workflow.add_edge("email_sender", END)

# Compile the graph
langgraph_app = workflow.compile()

# 5. Core Entry point called by main.py campaigns and jobs
async def run_firereach_agent(job_id: str, icp: str, company: str = None, email: str = None):
    current_job_id.set(job_id)
    
    await update_job_state(job_id, {"status": "processing", "thought": "LangGraph: Initializing State Graph workflow..."})
    
    # Load dynamic workspace settings
    ws_settings = await get_workspace_settings()
    llm, _ = await get_llm(ws_settings)
    
    if not llm:
        await update_job_state(job_id, {
            "status": "failed",
            "error": "No Groq or Gemini API key is configured. Add an AI key in Settings."
        })
        await manager.send_updates(job_id, {"event": "job_update", "updates": {
            "status": "failed",
            "error": "No Groq or Gemini API key is configured."
        }})
        return

    # Map inputs to state graph
    initial_state = {
        "job_id": job_id,
        "icp": icp,
        "company": company,
        "domain": "",
        "email": email,
        "signals": "",
        "research": "",
        "lead_name": "",
        "lead_title": "",
        "email_draft": "",
        "status": "processing",
        "error": ""
    }
    
    try:
        await langgraph_app.ainvoke(initial_state)
    except Exception as e:
        import traceback
        with open("error_trace.json", "w") as f:
            json.dump({"trace": traceback.format_exc(), "error": str(e)}, f)
        print(f"LangGraph execution encountered an error: {e}")
        await update_job_state(job_id, {"status": "failed"})
        await manager.send_updates(job_id, {"event": "job_update", "updates": {"status": "failed", "error": str(e)}})
