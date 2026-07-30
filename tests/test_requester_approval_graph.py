from datetime import date, time

from app.models import MeetingDetails
from src.graph.workflow import build_requester_response_graph


def _requester_response_state(**overrides):
    state = {
        "requester_email": "person-a@example.com",
        "requester_timezone": "America/Los_Angeles",
        "meeting_details": MeetingDetails(
            required_participants=["person-b@example.com"],
            requested_date=date(2026, 7, 16),
            requested_time=time(8, 0),
            duration_minutes=30,
        ),
        "candidate_slots": ["2026-07-16T09:00:00-07:00"],
        "proposal_type": "alternative",
        "responder_email": "person-a@example.com",
        "approval_action": "confirm",
        "approval_validated": False,
        "submitted_slot_index": 0,
        "selected_slot_index": 0,
        "awaiting_response_from": "requester",
        "booking_result": None,
        "response": None,
        "error": None,
    }
    state.update(overrides)
    return state


def test_requester_confirmation_books_selected_alternative():
    result = build_requester_response_graph().invoke(
        _requester_response_state()
    )

    assert result["approval_validated"] is True
    assert result["booking_result"]["booked"] is True
    assert result["awaiting_response_from"] is None
    assert result["error"] is None


def test_requester_rejection_ends_scheduling_without_booking():
    result = build_requester_response_graph().invoke(
        _requester_response_state(approval_action="reject")
    )

    assert result["approval_validated"] is True
    assert result["selected_slot_index"] == 0
    assert result["booking_result"] is None
    assert result["awaiting_response_from"] is None
    assert result["response"] == (
        "The requester rejected the selected alternative. "
        "Scheduling ended."
    )
    assert result["error"] is None


def test_invitee_cannot_replace_pending_requester_response():
    result = build_requester_response_graph().invoke(
        _requester_response_state(
            responder_email="person-b@example.com",
        )
    )

    assert result["approval_validated"] is False
    assert result["selected_slot_index"] == 0
    assert result["booking_result"] is None
    assert result["awaiting_response_from"] == "requester"
    assert result["error"] == (
        "Only the requester can respond to this alternative."
    )


def test_requester_cannot_respond_during_invitee_stage():
    result = build_requester_response_graph().invoke(
        _requester_response_state(
            awaiting_response_from="invitee",
        )
    )

    assert result["approval_validated"] is False
    assert result["booking_result"] is None
    assert result["awaiting_response_from"] == "invitee"
    assert result["error"] == (
        "The workflow is not waiting for a requester response."
    )


def test_requester_response_requires_invitee_selection():
    result = build_requester_response_graph().invoke(
        _requester_response_state(selected_slot_index=None)
    )

    assert result["approval_validated"] is False
    assert result["booking_result"] is None
    assert result["awaiting_response_from"] == "requester"
    assert result["error"] == (
        "The invitee must select an alternative first."
    )


def test_final_recheck_can_refuse_booking():
    result = build_requester_response_graph().invoke(
        _requester_response_state(
            candidate_slots=["2026-07-16T10:30:00-07:00"],
        )
    )

    assert result["approval_validated"] is True
    assert result["booking_result"]["booked"] is False
    assert result["awaiting_response_from"] is None
    assert result["response"] == (
        "Meeting not booked. Requested time conflicts with: invitee."
    )
    assert result["error"] is None
