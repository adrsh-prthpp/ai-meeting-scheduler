from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from app.models import MeetingDetails
from src.graph.workflow import build_approval_response_graph


TEST_TIMEZONE = ZoneInfo("America/Los_Angeles")


def _approval_state(**overrides):
    state = {
        "requester_email": "person-a@example.com",
        "requester_timezone": "America/Los_Angeles",
        "meeting_details": MeetingDetails(
            required_participants=["person-b@example.com"],
            requested_date=date(2026, 7, 16),
            requested_time=time(9, 0),
            duration_minutes=30,
        ),
        "availability_result": {
            "available": True,
            "requested_start": datetime(
                2026,
                7,
                16,
                9,
                0,
                tzinfo=TEST_TIMEZONE,
            ),
        },
        "candidate_slots": ["2026-07-16T09:00:00-07:00"],
        "proposal_type": "original",
        "responder_email": "person-b@example.com",
        "approval_action": "confirm",
        "approval_validated": False,
        "submitted_slot_index": 0,
        "selected_slot_index": None,
        "awaiting_response_from": "invitee",
        "booking_result": None,
        "response": None,
        "error": None,
    }
    state.update(overrides)
    return state


def test_valid_invitee_confirmation_books_original_slot():
    result = build_approval_response_graph().invoke(_approval_state())

    assert result["approval_validated"] is True
    assert result["selected_slot_index"] == 0
    assert result["booking_result"]["booked"] is True
    assert result["awaiting_response_from"] is None
    assert result["error"] is None


def test_invitee_selected_alternative_waits_for_requester():
    result = build_approval_response_graph().invoke(
        _approval_state(
            candidate_slots=[
                "2026-07-16T11:30:00-07:00",
                "2026-07-16T12:00:00-07:00",
            ],
            proposal_type="alternative",
            submitted_slot_index=1,
        )
    )

    assert result["approval_validated"] is True
    assert result["selected_slot_index"] == 1
    assert result["booking_result"] is None
    assert result["awaiting_response_from"] == "requester"
    assert result["response"] == (
        "The invitee selected 2026-07-16T12:00:00-07:00. "
        "Waiting for requester confirmation."
    )
    assert result["error"] is None


def test_invitee_rejection_of_original_generates_alternatives():
    result = build_approval_response_graph().invoke(
        _approval_state(approval_action="reject", submitted_slot_index=None)
    )

    assert result["approval_validated"] is True
    assert result["booking_result"] is None
    assert result["candidate_slots"]
    assert result["proposal_type"] == "alternative"
    assert result["awaiting_response_from"] == "invitee"
    assert result["response"] == (
        "The invitee rejected the original slot. Here are some alternatives."
    )
    assert result["error"] is None


def test_invitee_rejection_of_alternatives_ends_scheduling():
    result = build_approval_response_graph().invoke(
        _approval_state(
            approval_action="reject",
            proposal_type="alternative",
            submitted_slot_index=None,
        )
    )

    assert result["approval_validated"] is True
    assert result["booking_result"] is None
    assert result["awaiting_response_from"] is None
    assert result["response"] == (
        "The invitee rejected the alternatives. Scheduling ended."
    )
    assert result["error"] is None


def test_no_alternatives_after_original_rejection_ends_scheduling(monkeypatch):
    monkeypatch.setattr(
        "src.nodes.availability.find_mutual_alternative_slots",
        lambda *args, **kwargs: {
            "alternatives": [],
            "missing_calendars": [],
            "reason": "No mutually available alternative slots found.",
        },
    )

    result = build_approval_response_graph().invoke(
        _approval_state(approval_action="reject", submitted_slot_index=None)
    )

    assert result["approval_validated"] is True
    assert result["candidate_slots"] == []
    assert result["booking_result"] is None
    assert result["awaiting_response_from"] is None
    assert result["response"] == (
        "The invitee rejected the original slot, and no mutually "
        "available alternatives were found."
    )
    assert result["error"] is None


def test_unexpected_responder_cannot_replace_committed_selection():
    result = build_approval_response_graph().invoke(
        _approval_state(
            candidate_slots=[
                "2026-07-16T09:00:00-07:00",
                "2026-07-16T09:30:00-07:00",
            ],
            responder_email="person-a@example.com",
            submitted_slot_index=1,
            selected_slot_index=0,
        )
    )

    assert result["approval_validated"] is False
    assert result["selected_slot_index"] == 0
    assert result["booking_result"] is None
    assert result["awaiting_response_from"] == "invitee"
    assert result["error"] == (
        "Only the invited participant can respond to this proposal."
    )


def test_confirmation_requires_a_valid_candidate_index():
    result = build_approval_response_graph().invoke(
        _approval_state(submitted_slot_index=1)
    )

    assert result["approval_validated"] is False
    assert result["booking_result"] is None
    assert result["awaiting_response_from"] == "invitee"
    assert result["error"] == "Selected slot index is out of range."
