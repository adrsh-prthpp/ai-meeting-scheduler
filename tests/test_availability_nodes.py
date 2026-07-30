from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from app.models import MeetingDetails
from src.nodes.availability import (
    find_alternative_slots_node,
    request_confirmation_node,
)


TEST_TIMEZONE = ZoneInfo("America/Los_Angeles")


def test_requested_slot_is_marked_as_original():
    requested_start = datetime(
        2026,
        7,
        20,
        9,
        0,
        tzinfo=TEST_TIMEZONE,
    )

    result = request_confirmation_node(
        {"availability_result": {"requested_start": requested_start}}
    )

    assert result["candidate_slots"] == [requested_start.isoformat()]
    assert result["proposal_type"] == "original"
    assert result["awaiting_response_from"] == "invitee"


def test_generated_slots_are_marked_as_alternatives():
    requested_start = datetime(
        2026,
        7,
        20,
        9,
        0,
        tzinfo=TEST_TIMEZONE,
    )
    meeting_details = MeetingDetails(
        required_participants=["person-b@example.com"],
        requested_date=date(2026, 7, 20),
        requested_time=time(9, 0),
        duration_minutes=30,
    )

    result = find_alternative_slots_node(
        {
            "requester_email": "person-a@example.com",
            "requester_timezone": "America/Los_Angeles",
            "meeting_details": meeting_details,
            "availability_result": {"requested_start": requested_start},
        }
    )

    assert result["candidate_slots"]
    assert result["proposal_type"] == "alternative"
    assert result["awaiting_response_from"] == "invitee"
