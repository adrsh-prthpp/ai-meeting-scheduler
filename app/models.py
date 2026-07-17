"""Request models for the meeting scheduler API."""

from datetime import date, time
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)


class ScheduleRequest(BaseModel):
    """Payload for starting a scheduling workflow."""

    requester_email: EmailStr
    requester_timezone: str
    message: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=2000),
    ]

    @field_validator("requester_timezone")
    @classmethod
    def validate_requester_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(
                "requester_timezone must be a valid IANA timezone."
            ) from exc

        return value


class ApprovalResponseRequest(BaseModel):
    """Payload for responding to a proposed meeting slot."""

    responder_email: EmailStr
    action: Literal["confirm", "reject"]
    selected_slot_index: int | None = Field(default=None, ge=0, le=2)


class RequesterApprovalResponseRequest(BaseModel):
    """Payload for the requester responding to a selected alternative."""

    responder_email: EmailStr
    action: Literal["confirm", "reject"]


class WorkflowResponse(BaseModel):
    """Public API representation of a scheduling workflow."""

    workflow_id: str
    response: str | None
    candidate_slots: list[str]
    awaiting_response_from: Literal["invitee", "requester"] | None
    booking_result: dict[str, object] | None
    error: str | None


class IntentResult(BaseModel):
    """Validated intent classified from a user message."""

    intent: Literal["schedule", "cancel", "reschedule", "check_availability"]


class MeetingDetails(BaseModel):
    """Structured meeting details extracted from a schedule request."""

    required_participants: list[EmailStr] = Field(min_length=1, max_length=1)
    requested_date: date
    requested_time: time
    duration_minutes: int = Field(gt=0, le=480)
