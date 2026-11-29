"""
Announcement endpoints for the High School Management System API

Announcements are stored in the database. Anyone can read the currently active
announcements; only signed-in teachers can list all or add/modify/delete them.
"""

import logging
import uuid
from datetime import date
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, field_validator, model_validator
from pymongo.errors import PyMongoError

from ..database import announcements_collection, teachers_collection

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)

MAX_MESSAGE_LENGTH = 500


class AnnouncementIn(BaseModel):
    """Payload used to create or update an announcement"""
    message: str = Field(..., max_length=MAX_MESSAGE_LENGTH)
    start_date: Optional[date] = None
    expiration_date: date

    @field_validator("message")
    @classmethod
    def message_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message must not be empty")
        return value

    @model_validator(mode="after")
    def dates_in_order(self):
        if self.start_date and self.start_date > self.expiration_date:
            raise ValueError("Start date must not be after the expiration date")
        return self


def require_teacher(teacher_username: Optional[str]) -> None:
    """Raise 401 unless the request comes from a signed-in teacher"""
    if not teacher_username:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action")

    if not teachers_collection.find_one({"_id": teacher_username}):
        raise HTTPException(
            status_code=401, detail="Invalid teacher credentials")


def serialize(document: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a database document to its API representation"""
    return {
        "id": document["_id"],
        "message": document["message"],
        "start_date": document.get("start_date"),
        "expiration_date": document["expiration_date"],
    }


def to_document(payload: AnnouncementIn) -> Dict[str, Any]:
    """Convert a validated payload to a database document (dates as ISO strings)"""
    return {
        "message": payload.message,
        "start_date": payload.start_date.isoformat() if payload.start_date else None,
        "expiration_date": payload.expiration_date.isoformat(),
    }


def run_db(operation):
    """Run a database operation, logging failures server-side only"""
    try:
        return operation()
    except PyMongoError:
        logger.exception("Database error while handling announcements")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("", response_model=List[Dict[str, Any]])
@router.get("/", response_model=List[Dict[str, Any]])
def get_active_announcements() -> List[Dict[str, Any]]:
    """Get announcements that are currently active (started and not expired)"""
    today = date.today().isoformat()
    query = {
        "expiration_date": {"$gte": today},
        "$or": [{"start_date": None}, {"start_date": {"$lte": today}}],
    }
    documents = run_db(lambda: list(
        announcements_collection.find(query).sort("expiration_date", 1)))
    return [serialize(doc) for doc in documents]


@router.get("/all", response_model=List[Dict[str, Any]])
def get_all_announcements(teacher_username: Optional[str] = Query(None)) -> List[Dict[str, Any]]:
    """Get every announcement, including expired and scheduled ones - requires teacher authentication"""
    require_teacher(teacher_username)
    documents = run_db(lambda: list(
        announcements_collection.find().sort("expiration_date", -1)))
    return [serialize(doc) for doc in documents]


@router.post("", response_model=Dict[str, Any], status_code=201)
def create_announcement(payload: AnnouncementIn, teacher_username: Optional[str] = Query(None)) -> Dict[str, Any]:
    """Create an announcement - requires teacher authentication"""
    require_teacher(teacher_username)
    document = {"_id": str(uuid.uuid4()), **to_document(payload)}
    run_db(lambda: announcements_collection.insert_one(document))
    return serialize(document)


@router.put("/{announcement_id}", response_model=Dict[str, Any])
def update_announcement(announcement_id: str, payload: AnnouncementIn, teacher_username: Optional[str] = Query(None)) -> Dict[str, Any]:
    """Update an announcement - requires teacher authentication"""
    require_teacher(teacher_username)
    result = run_db(lambda: announcements_collection.update_one(
        {"_id": announcement_id}, {"$set": to_document(payload)}))
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")
    return serialize({"_id": announcement_id, **to_document(payload)})


@router.delete("/{announcement_id}")
def delete_announcement(announcement_id: str, teacher_username: Optional[str] = Query(None)) -> Dict[str, str]:
    """Delete an announcement - requires teacher authentication"""
    require_teacher(teacher_username)
    result = run_db(
        lambda: announcements_collection.delete_one({"_id": announcement_id}))
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")
    return {"message": "Announcement deleted"}
