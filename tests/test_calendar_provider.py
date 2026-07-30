from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from app.models import MeetingDetails
from src.calendar_provider import MockCalendarAvailabilityProvider
from src.graph.workflow import build_approval_response_graph
from src.tools import check_mutual_availability


TEST_TIMEZONE = ZoneInfo("America/Los_Angeles")


def test_mock_provider_returns_only_busy_slots_in_requested_window():
    overlapping_slot = {
        "start": datetime(2026, 7, 20, 9, 0, tzinfo=TEST_TIMEZONE),
        "end": datetime(2026, 7, 20, 10, 0, tzinfo=TEST_TIMEZONE),
    }
    outside_window = {
        "start": datetime(2026, 7, 21, 9, 0, tzinfo=TEST_TIMEZONE),
        "end": datetime(2026, 7, 21, 10, 0, tzinfo=TEST_TIMEZONE),
    }
    provider = MockCalendarAvailabilityProvider(
        {
            "known@example.com": [overlapping_slot, outside_window],
        }
    )

    result = provider.get_busy_slots(
        ["known@example.com", "missing@example.com"],
        datetime(2026, 7, 20, 8, 0, tzinfo=TEST_TIMEZONE),
        datetime(2026, 7, 20, 11, 0, tzinfo=TEST_TIMEZONE),
    )

    assert result["known@example.com"] == [overlapping_slot]
    assert result["missing@example.com"] is None


class EmptyBusyPeriodProvider:
    def __init__(self) -> None:
        self.received_participants: list[str] = []

    def get_busy_slots(
        self,
        participant_emails: list[str],
        window_start: datetime,
        window_end: datetime,
    ) -> dict[str, list[dict[str, datetime]] | None]:
        self.received_participants = participant_emails
        return {email: [] for email in participant_emails}


def test_mutual_availability_uses_supplied_provider():
    provider = EmptyBusyPeriodProvider()

    result = check_mutual_availability(
        "requester@example.com",
        "participant@example.com",
        datetime(2026, 7, 20, 9, 0, tzinfo=TEST_TIMEZONE),
        30,
        provider=provider,
    )

    assert provider.received_participants == [
        "requester@example.com",
        "participant@example.com",
    ]
    assert result["available"] is True


def test_approval_graph_uses_injected_provider_for_booking():
    provider = EmptyBusyPeriodProvider()
    requested_start = datetime(
        2026,
        7,
        20,
        9,
        0,
        tzinfo=TEST_TIMEZONE,
    )
    state = {
        "requester_email": "requester@example.com",
        "requester_timezone": "America/Los_Angeles",
        "meeting_details": MeetingDetails(
            required_participants=["participant@example.com"],
            requested_date=date(2026, 7, 20),
            requested_time=time(9, 0),
            duration_minutes=30,
        ),
        "availability_result": {
            "available": True,
            "requested_start": requested_start,
        },
        "candidate_slots": [requested_start.isoformat()],
        "proposal_type": "original",
        "responder_email": "participant@example.com",
        "approval_action": "confirm",
        "approval_validated": False,
        "submitted_slot_index": 0,
        "selected_slot_index": None,
        "awaiting_response_from": "invitee",
        "booking_result": None,
        "response": None,
        "error": None,
    }

    result = build_approval_response_graph(
        provider=provider,
    ).invoke(state)

    assert result["booking_result"]["booked"] is True
    assert provider.received_participants == [
        "requester@example.com",
        "participant@example.com",
    ]
