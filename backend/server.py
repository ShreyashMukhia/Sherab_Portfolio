from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import asyncio
import logging
import resend
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Resend email config
resend.api_key = os.environ.get('RESEND_API_KEY')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
CONTACT_NOTIFY_EMAIL = os.environ.get('CONTACT_NOTIFY_EMAIL')


def _build_notification_html(msg) -> str:
    subject = msg.subject or "(no subject)"
    return f"""
    <div style="font-family:Arial,Helvetica,sans-serif;max-width:600px;margin:0 auto;color:#0a0a0a;">
      <div style="background:#0a0a0a;color:#ffffff;padding:24px 28px;">
        <h2 style="margin:0;font-size:20px;letter-spacing:1px;text-transform:uppercase;">New Portfolio Enquiry</h2>
      </div>
      <table style="width:100%;border-collapse:collapse;margin-top:8px;">
        <tr><td style="padding:12px 28px;font-size:12px;text-transform:uppercase;letter-spacing:1px;color:#8a8a8a;">From</td></tr>
        <tr><td style="padding:0 28px 12px;font-size:16px;"><strong>{msg.name}</strong> &lt;{msg.email}&gt;</td></tr>
        <tr><td style="padding:12px 28px;font-size:12px;text-transform:uppercase;letter-spacing:1px;color:#8a8a8a;">Subject</td></tr>
        <tr><td style="padding:0 28px 12px;font-size:16px;">{subject}</td></tr>
        <tr><td style="padding:12px 28px;font-size:12px;text-transform:uppercase;letter-spacing:1px;color:#8a8a8a;">Message</td></tr>
        <tr><td style="padding:0 28px 24px;font-size:15px;line-height:1.6;white-space:pre-wrap;">{msg.message}</td></tr>
      </table>
      <div style="border-top:1px solid #e5e5e5;padding:16px 28px;font-size:12px;color:#8a8a8a;">
        Sent from the Sherab Tamang portfolio contact form.
      </div>
    </div>
    """


async def _send_contact_notification(msg) -> None:
    """Send an email notification for a new contact message. Best-effort; never blocks the API response."""
    if not resend.api_key or not CONTACT_NOTIFY_EMAIL:
        logger.warning("Resend not configured (missing RESEND_API_KEY or CONTACT_NOTIFY_EMAIL); skipping email.")
        return
    params = {
        "from": SENDER_EMAIL,
        "to": [CONTACT_NOTIFY_EMAIL],
        "reply_to": msg.email,
        "subject": f"New enquiry from {msg.name}" + (f" — {msg.subject}" if msg.subject else ""),
        "html": _build_notification_html(msg),
    }
    try:
        result = await asyncio.to_thread(resend.Emails.send, params)
        logger.info(f"Contact notification email sent: {result.get('id') if isinstance(result, dict) else result}")
    except Exception:
        logger.exception("Failed to send contact notification email")



# ---------- Models ----------
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class StatusCheckCreate(BaseModel):
    client_name: str


class ContactMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: EmailStr
    subject: Optional[str] = None
    message: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ContactMessageCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    subject: Optional[str] = Field(default=None, max_length=200)
    message: str = Field(min_length=1, max_length=3000)


# ---------- Routes ----------
@api_router.get("/")
async def root():
    return {"message": "Hello World"}


@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_obj = StatusCheck(**input.model_dump())
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    await db.status_checks.insert_one(doc)
    return status_obj


@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    return status_checks


@api_router.post("/contact", response_model=ContactMessage)
async def create_contact_message(payload: ContactMessageCreate):
    try:
        msg = ContactMessage(**payload.model_dump())
        doc = msg.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.contact_messages.insert_one(doc)
        # Fire off the notification email (best-effort, doesn't block success)
        await _send_contact_notification(msg)
        return msg
    except Exception:
        logger.exception("Failed to save contact message")
        raise HTTPException(status_code=500, detail="Failed to save message")


@api_router.get("/contact", response_model=List[ContactMessage])
async def list_contact_messages():
    messages = await db.contact_messages.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    for m in messages:
        if isinstance(m.get('created_at'), str):
            m['created_at'] = datetime.fromisoformat(m['created_at'])
    return messages


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
