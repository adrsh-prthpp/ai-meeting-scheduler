from datetime import datetime
from zoneinfo import ZoneInfo

from src.calendar_provider import MockCalendarAvailabilityProvider
from src.tools import check_group_availability


TEST_TIMEZONE = ZoneInfo("America/Los_Angeles")


def test_group_availability_requires_every_participant_to_be_free():
    requested_start = datetime(
        2026,
        7,
        20,
        9,
        0,
        tzinfo=TEST_TIMEZONE,
    )
    provider = MockCalendarAvailabilityProvider(
        {
            "requester@example.com": [],
            "participant-a@example.com": [],
            "participant-b@example.com": [
                {
                    "start": requested_start,
                    "end": datetime(
                        2026,
                        7,
                        20,
                        10,
                        0,
                        tzinfo=TEST_TIMEZONE,
                    ),
                }
            ],
        }
    )

    result = check_group_availability(
        [
            "requester@example.com",
            "participant-a@example.com",
            "participant-b@example.com",
        ],
        requested_start,
        30,
        provider=provider,
    )

    assert result["available"] is False
    assert result["participant_availability"] == {
        "requester@example.com": True,
        "participant-a@example.com": True,
        "participant-b@example.com": False,
    }
    assert result["conflicts"] == ["participant-b@example.com"]


def test_group_availability_marks_missing_participant_calendar():
    requested_start = datetime(
        2026,
        7,
        20,
        9,
        0,
        tzinfo=TEST_TIMEZONE,
    )
    provider = MockCalendarAvailabilityProvider(
        {
            "requester@example.com": [],
        }
    )

    result = check_group_availability(
        [
            "requester@example.com",
            "missing@example.com",
        ],
        requested_start,
        30,
        provider=provider,
    )

    assert result["available"] is False
    assert result["participant_availability"] == {
        "requester@example.com": True,
        "missing@example.com": None,
    }
    assert result["missing_calendars"] == ["missing@example.com"]
