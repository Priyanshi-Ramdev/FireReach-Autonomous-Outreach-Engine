# FireReach Project Status & Architecture Report

This document provides a comprehensive overview of the **FireReach** project, documenting the architecture, implemented features, codebase structure, and configuration setup completed so far.

---

## 1. Project Overview
**FireReach** is an AI-powered autonomous Go-To-Market (GTM) outreach engine designed to automate the workflow of Sales Development Representatives (SDRs). It captures live company signals, maps them against an Ideal Customer Profile (ICP), identifies and verifies target leads, and generates hyper-personalized outreach emails.

---

## 2. System Architecture

The application is split into a modern decoupled architecture:
*   **Backend**: Python FastAPI service running a LangChain function-calling agent loop, integrated with MongoDB for persistence, and WebSocket for streaming thoughts to the frontend.
*   **Frontend**: React Single Page Application (SPA) styled with TailwindCSS, utilizing Lucide icons, and communicating with the backend APIs.

```mermaid
graph TD
    User[Frontend Dashboard] -->|Define ICP| FastAPI[FastAPI Backend]
    FastAPI -->|Start Job/Campaign| Agent[LangChain Agent Loop]
    Agent -->|1. Find Companies| Tool1[Company Finder Tool]
    Agent -->|2. Find Leads| Tool2[Lead Finder Tool]
    Agent -->|3. Harvest Signals| Tool3[Signal Harvester Tool]
    Agent -->|4. Analyze ICP| Tool4[Research Analyst Tool]
    Agent -->|5. Draft & Send| Tool5[Outreach Sender Tool]
    
    Tool1 -->|Serper API + LLM| Web[Google Search]
    Tool2 -->|Hunter.io API| EmailSearch[Email Search & Verify]
    Tool3 -->|Serper API| WebSignals[Live Company News]
    Tool5 -->|SMTP / Resend| Inbox[Prospect Email Inbox]
    
    FastAPI -->|Persist State| DB[(MongoDB / Mongomock)]
    Agent -->|Stream Thoughts| WS[WebSockets Manager]
    WS -->|Realtime Logs| User
```

---

## 3. Implemented Components & Codebase Structure

### 📂 Backend (`FireReach/backend/`)
The backend contains the agent logic, database interfaces, API endpoints, and third-party integrations:

1.  **`main.py`**: The central FastAPI entrypoint defining endpoints for:
    *   `POST /api/discover/companies`: Discover target companies based on ICP.
    *   `POST /api/discover/leads`: Discover leads for a specific company.
    *   `POST /api/discover/autopilot`: Automated end-to-end chain (ICP -> Companies -> Leads).
    *   `GET /PATCH /api/workspace/settings`: View and update system configuration and AI persona.
    *   `GET /POST /api/workspace/templates`: Manage email drafts/templates.
    *   `POST /api/auth/token`: Admin password authentication.
    *   `POST /GET /api/campaigns`: Multi-target outreach campaigns.
    *   `POST /api/jobs/direct`: Trigger a direct, deterministic pipeline bypass for specific targets.
    *   `POST /api/quick-manual-dispatch`: Manual quick SMTP sender.
    *   `POST /run-agent`: Synchronous execution of the agent.
    *   `GET /api/stats` & `/api/analytics/trends`: Statistics and dashboard graph aggregation.
    *   `WS /ws/jobs/{job_id}`: Realtime WebSocket stream for agent updates.
2.  **`agent.py`**: Initializes the LangChain agent loop using `create_tool_calling_agent`. Binds the custom tools and handles callbacks using `AgentThoughtHandler`.
3.  **`tools.py`**: Contains the core functional tools utilized by the agent:
    *   `tool_company_finder`: Searches Google (via Serper API) and uses LLM to identify 3 target companies matching the ICP.
    *   `tool_lead_finder`: Searches LinkedIn profiles for executives matching the ICP, queries Hunter.io's Email Finder, and verifies emails using Hunter's Email Verifier.
    *   `tool_signal_harvester`: Gathers Google Search snippets on company funding, hiring, launches, or tech news.
    *   `tool_research_analyst`: Prompts the LLM to write a 2-paragraph strategic account brief summarizing company signals and ICP fit.
    *   `tool_outreach_automated_sender`: Drafts a short, context-aware email using the defined persona and automatically dispatches it via SMTP.
4.  **`llm_factory.py`**: Configures LLM clients (Groq `llama-3.3-70b-versatile` & `llama-3.1-8b-instant` or Google `gemini-1.5-flash`) with smart fallback capabilities (`resilient_ainvoke` & `resilient_astream`). If Groq fails or hits rate limits, it transparently falls back to Gemini.
5.  **`database.py`**: Connects to MongoDB. Includes an automatic fallback to `mongomock_motor` (in-memory) if local MongoDB is not configured, avoiding Windows socket deadlock crashes.
6.  **`email_service.py`**: Manages SMTP transport for email outreach. Automatically triggers mock logs if SMTP credentials are left as placeholders.
7.  **`models.py`**: Defines Pydantic schema validation models (`JobState`, `CampaignState`, `WorkspaceSettings`, `WorkspaceTemplate`).
8.  **`discover.py`**: Helper scripts executing Hunter and Serper fallbacks for company/lead lists.
9.  **`auth.py`**: Standard JWT token generation and authentication guards.
10. **`websocket_manager.py`**: Handles incoming WebSocket connections to broadcast live job events.
11. **`config.py`**: Environment variables manager loading configurations from `.env`.

### 📂 Frontend (`FireReach/frontend/`)
The frontend is a React application configured with Vite:

1.  **`src/App.jsx`**: App router configuration with route guards for:
    *   `Dashboard` (`/`)
    *   `Campaigns` (`/campaigns`)
    *   `Quick Send` (`/quick-send`)
    *   `Leads` (`/leads`)
    *   `Settings` (`/settings`)
2.  **`src/api.js`**: Axios-like wrapper utilizing standard `fetch` API to make authorized, header-signed requests to the backend API.
3.  **`src/components/`**:
    *   `Dashboard.jsx`: Features the primary dashboard grid, interactive execution panels (input ICP), job cards showcasing running agents, and live WebSocket streaming thoughts.
    *   `Campaigns.jsx`: Form to configure multi-job campaigns with status monitors.
    *   `Leads.jsx`: Aggregated list of leads containing email addresses, confidence levels, sources, and bulk approval actions.
    *   `QuickSend.jsx`: Manual outreach page that sends custom emails via SMTP.
    *   `Settings.jsx`: Interface to manage API keys, SMTP credentials, and custom AI SDR persona prompts.
    *   `Sidebar.jsx` & `Login.jsx`: Control layouts and user sessions.

---

## 4. Configured Environment Variables (`.env`)
The backend is driven by the following configuration keys (located in `FireReach/backend/.env`):
*   `GROQ_API_KEY`: Primary LLM client.
*   `GOOGLE_API_KEY`: Fallback LLM client.
*   `SERPER_API_KEY`: Live Google searches.
*   `HUNTER_API_KEY`: Contact discovery and verification.
*   `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`: SMTP outbound email parameters.
*   `MONGO_URI`: Remote or local database connection string.
*   `ADMIN_PASSWORD`: Access control for dashboard login.

---

## 5. Development Verification Status
A series of root-level test scripts have been written to verify core integrations:
*   `test_smtp.py`: Verifies SMTP configuration and mail dispatch.
*   `test_hunter_discover.py`: Verifies Hunter's discover API and fallback search flow.
*   `test_precision_discovery.py`: Checks exact target matches.
*   `test_autonomous.py`: Tests the complete autonomous agent flow synchronously.
*   `test_api.py`: General API sanity checks.

Both frontend and backend are successfully setup to operate interactively over local environments (`localhost:8000` backend, `localhost:5173` frontend) or remote deployments.
