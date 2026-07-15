"""Mock calendar tools for the meeting scheduler."""

from datetime import datetime, time, timedelta


WORKDAY_START = time(9, 0)
WORKDAY_END = time(17, 0)
SLOT_INCREMENT_MINUTES = 30
MAX_ALTERNATIVES = 3
MAX_SEARCH_DAYS = 7


MOCK_BUSY_SLOTS = [
    {
        "start": datetime(2026, 7, 15, 9, 0),
        "end": datetime(2026, 7, 15, 9, 30),
    },
    {
        "start": datetime(2026, 7, 15, 13, 0),
        "end": datetime(2026, 7, 15, 14, 0),
    },
    {
        "start": datetime(2026, 7, 16, 10, 30),
        "end": datetime(2026, 7, 16, 11, 30),
    },
]


def check_availability(
    requested_start: datetime,
    duration_minutes: int,
) -> dict[str, bool | datetime | str]:
    requested_end = requested_start + timedelta(minutes=duration_minutes)

    for busy_slot in MOCK_BUSY_SLOTS:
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


def find_alternative_slots(
    requested_start: datetime,
    duration_minutes: int,
    now: datetime | None = None,
) -> dict[str, list[dict[str, datetime]] | str]:
    now = now or datetime.now()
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

        availability = check_availability(candidate_start, duration_minutes)
        if availability["available"] is True:
            alternatives.append(
                {
                    "start": candidate_start,
                    "end": candidate_end,
                }
            )

        candidate_start += timedelta(minutes=SLOT_INCREMENT_MINUTES)

    reason = "Found available alternative slots."
    if not alternatives:
        reason = "No available alternative slots found."

    return {
        "alternatives": alternatives,
        "reason": reason,
    }


def book_meeting(
    participant: str,
    start: datetime,
    duration_minutes: int,
) -> dict[str, bool | datetime | str]:
    end = start + timedelta(minutes=duration_minutes)
    availability = check_availability(start, duration_minutes)

    if availability["available"] is not True:
        return {
            "booked": False,
            "participant": participant,
            "start": start,
            "end": end,
            "reason": "Selected slot is no longer available.",
        }

    return {
        "booked": True,
        "participant": participant,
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
        return datetime.combine(value.date(), WORKDAY_START)
    if value.time() >= WORKDAY_END:
        return _next_workday_start(value)

    return value


def _next_workday_start(value: datetime) -> datetime:
    return datetime.combine(value.date() + timedelta(days=1), WORKDAY_START)
