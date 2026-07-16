"""Mock calendar tools for the meeting scheduler."""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo


WORKDAY_START = time(9, 0)
WORKDAY_END = time(17, 0)
SLOT_INCREMENT_MINUTES = 30
MAX_ALTERNATIVES = 3
MAX_SEARCH_DAYS = 7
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


def check_mutual_availability(
    requester_email: str,
    invitee_email: str,
    requested_start: datetime,
    duration_minutes: int,
) -> dict[str, bool | datetime | str | list[str] | None]:
    requester_busy_slots = MOCK_CALENDARS.get(requester_email)
    invitee_busy_slots = MOCK_CALENDARS.get(invitee_email)

    missing_calendars = []
    if requester_busy_slots is None:
        missing_calendars.append("requester")
    if invitee_busy_slots is None:
        missing_calendars.append("invitee")

    requested_end = requested_start + timedelta(minutes=duration_minutes)

    if missing_calendars:
        return {
            "available": False,
            "requester_available": None,
            "invitee_available": None,
            "conflicts": [],
            "missing_calendars": missing_calendars,
            "requested_start": requested_start,
            "requested_end": requested_end,
            "reason": "One or more mock calendars could not be found.",
        }

    requester_result = _check_calendar_availability(
        requester_busy_slots,
        requested_start,
        duration_minutes,
    )
    invitee_result = _check_calendar_availability(
        invitee_busy_slots,
        requested_start,
        duration_minutes,
    )

    requester_available = requester_result["available"] is True
    invitee_available = invitee_result["available"] is True
    conflicts = []

    if not requester_available:
        conflicts.append("requester")
    if not invitee_available:
        conflicts.append("invitee")

    available = requester_available and invitee_available
    reason = "Both calendars are available."
    if not available:
        reason = f"Requested time conflicts with: {', '.join(conflicts)}."

    return {
        "available": available,
        "requester_available": requester_available,
        "invitee_available": invitee_available,
        "conflicts": conflicts,
        "missing_calendars": [],
        "requested_start": requested_start,
        "requested_end": requested_end,
        "reason": reason,
    }


def _check_calendar_availability(
    busy_slots: list[dict[str, datetime]],
    requested_start: datetime,
    duration_minutes: int,
) -> dict[str, bool | datetime | str]:
    requested_end = requested_start + timedelta(minutes=duration_minutes)

    for busy_slot in busy_slots:
        busy_start = busy_slot["start"]
        busy_end = busy_slot["end"]

        if requested_start < busy_end and requested_end > busy_start:
            return {
                "available": False,
                "requested_start": requested_start,
                "requested_end": requested_end,
                "reason": "Requested time overlaps with an existing meeting.",
            }

    return {
        "available": True,
        "requested_start": requested_start,
        "requested_end": requested_end,
        "reason": "Requested time is available.",
    }


def find_mutual_alternative_slots(
    requester_email: str,
    invitee_email: str,
    requested_start: datetime,
    duration_minutes: int,
    now: datetime | None = None,
) -> dict[str, list[dict[str, datetime]] | list[str] | str]:
    missing_calendars = []
    if requester_email not in MOCK_CALENDARS:
        missing_calendars.append("requester")
    if invitee_email not in MOCK_CALENDARS:
        missing_calendars.append("invitee")

    if missing_calendars:
        return {
            "alternatives": [],
            "missing_calendars": missing_calendars,
            "reason": "One or more mock calendars could not be found.",
        }

    now = now or datetime.now(requested_start.tzinfo)
    alternatives = []
    candidate_start = _round_up_to_increment(
        max(requested_start + timedelta(minutes=SLOT_INCREMENT_MINUTES), now)
    )
    search_until = candidate_start + timedelta(days=MAX_SEARCH_DAYS)

    while len(alternatives) < MAX_ALTERNATIVES and candidate_start < search_until:
        candidate_start = _move_into_workday(candidate_start)
        candidate_end = candidate_start + timedelta(minutes=duration_minutes)

        if candidate_end.time() > WORKDAY_END:
            candidate_start = _next_workday_start(candidate_start)
            continue

        availability = check_mutual_availability(
            requester_email,
            invitee_email,
            candidate_start,
            duration_minutes,
        )
        if availability["available"] is True:
            alternatives.append(
                {
                    "start": candidate_start,
                    "end": candidate_end,
                }
            )

        candidate_start += timedelta(minutes=SLOT_INCREMENT_MINUTES)

    reason = "Found mutually available alternative slots."
    if not alternatives:
        reason = "No mutually available alternative slots found."

    return {
        "alternatives": alternatives,
        "missing_calendars": [],
        "reason": reason,
    }


def book_meeting(
    requester_email: str,
    invitee_email: str,
    start: datetime,
    duration_minutes: int,
) -> dict[str, bool | datetime | str]:
    end = start + timedelta(minutes=duration_minutes)
    availability = check_mutual_availability(
        requester_email,
        invitee_email,
        start,
        duration_minutes,
    )

    if availability["available"] is not True:
        return {
            "booked": False,
            "requester_email": requester_email,
            "invitee_email": invitee_email,
            "start": start,
            "end": end,
            "reason": f"Meeting not booked. {availability['reason']}",
        }

    return {
        "booked": True,
        "requester_email": requester_email,
        "invitee_email": invitee_email,
        "start": start,
        "end": end,
        "reason": "Meeting booked successfully.",
    }


def _round_up_to_increment(value: datetime) -> datetime:
    minute = (value.minute // SLOT_INCREMENT_MINUTES) * SLOT_INCREMENT_MINUTES
    rounded = value.replace(minute=minute, second=0, microsecond=0)

    if rounded < value:
        rounded += timedelta(minutes=SLOT_INCREMENT_MINUTES)

    return rounded


def _move_into_workday(value: datetime) -> datetime:
    if value.time() < WORKDAY_START:
        return datetime.combine(
            value.date(),
            WORKDAY_START,
            tzinfo=value.tzinfo,
        )
    if value.time() >= WORKDAY_END:
        return _next_workday_start(value)

    return value


def _next_workday_start(value: datetime) -> datetime:
    return datetime.combine(
        value.date() + timedelta(days=1),
        WORKDAY_START,
        tzinfo=value.tzinfo,
    )
