"""LangGraph state for the meeting scheduler."""

from typing import Literal, TypedDict

from app.models import (
    ApprovalResponseRequest,
    IntentResult,
    MeetingDetails,
    RequesterApprovalResponseRequest,
    ScheduleRequest,
)


class MeetingSchedulerState(TypedDict):
    """Shared workflow state passed between scheduler nodes."""

    message: str
    requester_email: str | None
    requester_timezone: str | None
    intent_result: IntentResult | None
    meeting_details: MeetingDetails | None
    invitee_email: str | None
    duration_minutes: int | None
    requested_date: str | None
    requested_time: str | None
    availability_result: dict[str, object] | None
    candidate_slots: list[str]
    proposal_type: Literal["original", "alternative"] | None
    responder_email: str | None
    approval_action: Literal["confirm", "reject"] | None
    approval_validated: bool
    submitted_slot_index: int | None
    selected_slot_index: int | None
    awaiting_response_from: Literal["invitee", "requester"] | None
    booking_result: dict[str, object] | None
    response: str | None
    error: str | None


def create_initial_state(request: ScheduleRequest) -> MeetingSchedulerState:
    """Create consistent initial state for a scheduling request."""

    return {
        "message": request.message,
        "requester_email": str(request.requester_email),
        "requester_timezone": request.requester_timezone,
        "intent_result": None,
        "meeting_details": None,
        "invitee_email": None,
        "duration_minutes": None,
        "requested_date": None,
        "requested_time": None,
        "availability_result": None,
        "candidate_slots": [],
        "proposal_type": None,
        "responder_email": None,
        "approval_action": None,
        "approval_validated": False,
        "submitted_slot_index": None,
        "selected_slot_index": None,
        "awaiting_response_from": None,
        "booking_result": None,
        "response": None,
        "error": None,
    }


def apply_invitee_response(
    state: MeetingSchedulerState,
    request: ApprovalResponseRequest,
) -> MeetingSchedulerState:
    """Apply untrusted invitee response data to a copy of workflow state."""

    updated_state = state.copy()
    updated_state["responder_email"] = str(request.responder_email)
    updated_state["approval_action"] = request.action
    updated_state["submitted_slot_index"] = request.selected_slot_index
    updated_state["approval_validated"] = False
    updated_state["response"] = None
    updated_state["error"] = None
    return updated_state


def apply_requester_response(
    state: MeetingSchedulerState,
    request: RequesterApprovalResponseRequest,
) -> MeetingSchedulerState:
    """Apply requester response data without replacing B's selected slot."""

    updated_state = state.copy()
    updated_state["responder_email"] = str(request.responder_email)
    updated_state["approval_action"] = request.action
    updated_state["approval_validated"] = False
    updated_state["response"] = None
    updated_state["error"] = None
    return updated_state
