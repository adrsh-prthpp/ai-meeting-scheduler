"""Request models for the meeting scheduler API."""

from datetime import date, time
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints


class ScheduleRequest(BaseModel):
    """Payload for starting a scheduling workflow."""

    requester_email: EmailStr
    message: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=2000),
    ]


class ApprovalResponseRequest(BaseModel):
    """Payload for responding to a proposed meeting slot."""

    responder_email: EmailStr
    action: Literal["confirm", "reject"]
    selected_slot_index: int | None = Field(default=None, ge=0, le=2)


class IntentResult(BaseModel):
    """Validated intent classified from a user message."""

    intent: Literal["schedule", "cancel", "reschedule", "check_availability"]


class MeetingDetails(BaseModel):
    """Structured meeting details extracted from a schedule request."""

    invitee_email: EmailStr
    requested_date: date
    requested_time: time
    duration_minutes: int = Field(gt=0, le=480)
