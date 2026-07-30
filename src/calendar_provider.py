"""Calendar availability provider interfaces and mock implementation."""

from datetime import datetime
from typing import Protocol
from zoneinfo import ZoneInfo


BusySlot = dict[str, datetime]


class CalendarAvailabilityProvider(Protocol):
    """Retrieve busy periods without owning scheduling policy."""

    def get_busy_slots(
        self,
        participant_emails: list[str],
        window_start: datetime,
        window_end: datetime,
    ) -> dict[str, list[BusySlot] | None]:
        ...


MOCK_TIMEZONE = ZoneInfo("America/Los_Angeles")

MOCK_CALENDARS = {
    "person-a@example.com": [
        {
            "start": datetime(2026, 7, 15, 10, 0, tzinfo=MOCK_TIMEZONE),
            "end": datetime(2026, 7, 15, 11, 0, tzinfo=MOCK_TIMEZONE),
        },
        {
            "start": datetime(2026, 7, 16, 15, 0, tzinfo=MOCK_TIMEZONE),
            "end": datetime(2026, 7, 16, 16, 0, tzinfo=MOCK_TIMEZONE),
        },
    ],
    "person-b@example.com": [
        {
            "start": datetime(2026, 7, 15, 9, 0, tzinfo=MOCK_TIMEZONE),
            "end": datetime(2026, 7, 15, 9, 30, tzinfo=MOCK_TIMEZONE),
        },
        {
            "start": datetime(2026, 7, 15, 13, 0, tzinfo=MOCK_TIMEZONE),
            "end": datetime(2026, 7, 15, 14, 0, tzinfo=MOCK_TIMEZONE),
        },
        {
            "start": datetime(2026, 7, 16, 10, 30, tzinfo=MOCK_TIMEZONE),
            "end": datetime(2026, 7, 16, 11, 30, tzinfo=MOCK_TIMEZONE),
        },
    ],
}


class MockCalendarAvailabilityProvider:
    """Retrieve busy periods from in-memory mock calendars."""

    def __init__(self, calendars: dict[str, list[BusySlot]]) -> None:
        self._calendars = calendars

    def get_busy_slots(
        self,
        participant_emails: list[str],
        window_start: datetime,
        window_end: datetime,
    ) -> dict[str, list[BusySlot] | None]:
        busy_periods: dict[str, list[BusySlot] | None] = {}

        for email in participant_emails:
            calendar = self._calendars.get(email)
            if calendar is None:
                busy_periods[email] = None
                continue

            busy_periods[email] = [
                slot
                for slot in calendar
                if slot["start"] < window_end
                and slot["end"] > window_start
            ]

        return busy_periods


DEFAULT_CALENDAR_PROVIDER = MockCalendarAvailabilityProvider(MOCK_CALENDARS)
