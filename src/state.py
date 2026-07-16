"""LangGraph state for the meeting scheduler."""

from typing import Literal, TypedDict

from app.models import IntentResult, MeetingDetails


class MeetingSchedulerState(TypedDict):
    """Shared workflow state passed between scheduler nodes."""

    message: str
    requester_email: str | None
    intent_result: IntentResult | None
    meeting_details: MeetingDetails | None
    invitee_email: str | None
    duration_minutes: int | None
    requested_date: str | None
    requested_time: str | None
    availability_result: dict[str, object] | None
    candidate_slots: list[str]
    selected_slot_index: int | None
    awaiting_response_from: Literal["invitee", "requester"] | None
    booking_result: dict[str, object] | None
    response: str | None
    error: str | None
