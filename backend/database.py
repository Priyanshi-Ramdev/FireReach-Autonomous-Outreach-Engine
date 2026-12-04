from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
import os
import contextvars
import asyncio
import logging

load_dotenv(dotenv_path=Path(__file__).parent / ".env")

logger = logging.getLogger(__name__)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")

client = None
db = None
jobs_collection = None
campaigns_collection = None
settings_collection = None
templates_collection = None


def _build_mock_client():
    from mongomock_motor import AsyncMongoMockClient as MockAsyncIOMotorClient
    mock_client = MockAsyncIOMotorClient()
    mock_client._fire_reach_mock = True
    return mock_client


async def ensure_database_ready():
    global client, db, jobs_collection, campaigns_collection, settings_collection, templates_collection

    if db is not None and jobs_collection is not None and campaigns_collection is not None:
        try:
            if client is not None and not getattr(client, "_fire_reach_mock", False):
                await client.admin.command("ping")
            return
        except Exception:
            logger.warning("Mongo ping failed; switching to in-memory fallback.")

    try:
        if "localhost:27017" in MONGO_URI:
            raise RuntimeError("Using local MongoDB fallback")

        logger.info(f"Connecting to live MongoDB at {MONGO_URI}...")
        candidate = AsyncIOMotorClient(MONGO_URI, serverSelectionTimeoutMS=2000, tlsAllowInvalidCertificates=True)
        await candidate.admin.command("ping")
        client = candidate
        logger.info("Connected to MongoDB successfully.")
    except Exception as exc:
        logger.warning(f"MongoDB unavailable ({exc}). Falling back to mongomock (in-memory) to prevent crash.")
        client = _build_mock_client()

    db = client.firereach_db
    jobs_collection = db.get_collection("jobs")
    campaigns_collection = db.get_collection("campaigns")
    settings_collection = db.get_collection("settings")
    templates_collection = db.get_collection("templates")


current_job_id = contextvars.ContextVar('current_job_id', default=None)

async def get_workspace_settings():
    settings = await settings_collection.find_one({"_id": "default_settings"})
    if not settings:
        # Create default from env if not in DB
        from models import WorkspaceSettings
        default = WorkspaceSettings(
            groq_api_key=os.getenv("GROQ_API_KEY"),
            serper_api_key=os.getenv("SERPER_API_KEY"),
            hunter_api_key=os.getenv("HUNTER_API_KEY"),
            smtp_user=os.getenv("SMTP_USER", ""),
            smtp_password=os.getenv("SMTP_PASSWORD", "")
        )
        await settings_collection.insert_one(default.dict(by_alias=True))
        return default.dict(by_alias=True)
    return settings

async def update_workspace_settings(updates: dict):
    await settings_collection.update_one({"_id": "default_settings"}, {"$set": updates}, upsert=True)


async def get_db():
    return db

async def update_job_state(job_id: str, updates: dict):
    if not job_id:
        return
    await jobs_collection.update_one({"_id": job_id}, {"$set": updates}, upsert=True)
    
    # Broadcast to frontend via websockets
    try:
        from websocket_manager import manager
        await manager.send_updates(job_id, {"event": "job_update", "updates": updates})
    except Exception as e:
        logger.error(f"Failed to broadcast ws: {e}")

async def get_job_state(job_id: str):
    if not job_id:
        return {}
    return await jobs_collection.find_one({"_id": job_id})

async def update_campaign_state(campaign_id: str, updates: dict):
    if not campaign_id:
        return
    await campaigns_collection.update_one({"_id": campaign_id}, {"$set": updates})

async def get_campaign_state(campaign_id: str):
    if not campaign_id:
        return {}
    return await campaigns_collection.find_one({"_id": campaign_id})

async def add_job_to_campaign(campaign_id: str, job_id: str):
    if not campaign_id or not job_id:
        return
    await campaigns_collection.update_one({"_id": campaign_id}, {"$push": {"job_ids": job_id}})

