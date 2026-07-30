"""Mock calendar tools for the meeting scheduler."""

from datetime import datetime, time, timedelta
from typing import cast

from src.calendar_provider import (
    CalendarAvailabilityProvider,
    DEFAULT_CALENDAR_PROVIDER,
)

WORKDAY_START = time(9, 0)
WORKDAY_END = time(17, 0)
SLOT_INCREMENT_MINUTES = 30
MAX_ALTERNATIVES = 3
MAX_SEARCH_DAYS = 7


def check_group_availability(
    participant_emails: list[str],
    requested_start: datetime,
    duration_minutes: int,
    provider: CalendarAvailabilityProvider = DEFAULT_CALENDAR_PROVIDER,
) -> dict[str, object]:
    """Check whether every participant is available for a proposed slot."""

    requested_end = requested_start + timedelta(minutes=duration_minutes)

    if not participant_emails:
        return {
            "available": False,
            "participant_availability": {},
            "conflicts": [],
            "missing_calendars": [],
            "requested_start": requested_start,
            "requested_end": requested_end,
            "reason": "At least one participant is required.",
        }

    busy_periods = provider.get_busy_slots(
        participant_emails,
        requested_start,
        requested_end,
    )
    participant_availability: dict[str, bool | None] = {}
    conflicts: list[str] = []
    missing_calendars: list[str] = []

    for email in participant_emails:
        busy_slots = busy_periods.get(email)
        if busy_slots is None:
            participant_availability[email] = None
            missing_calendars.append(email)
            continue

        result = _check_calendar_availability(
            busy_slots,
            requested_start,
            duration_minutes,
        )
        is_available = result["available"] is True
        participant_availability[email] = is_available

        if not is_available:
            conflicts.append(email)

    available = not missing_calendars and not conflicts

    if missing_calendars:
        reason = "One or more participant calendars could not be found."
    elif conflicts:
        reason = (
            "Requested time conflicts with: "
            f"{', '.join(conflicts)}."
        )
    else:
        reason = "All participant calendars are available."

    return {
        "available": available,
        "participant_availability": participant_availability,
        "conflicts": conflicts,
        "missing_calendars": missing_calendars,
        "requested_start": requested_start,
        "requested_end": requested_end,
        "reason": reason,
    }


def check_mutual_availability(
    requester_email: str,
    invitee_email: str,
    requested_start: datetime,
    duration_minutes: int,
    provider: CalendarAvailabilityProvider = DEFAULT_CALENDAR_PROVIDER,
) -> dict[str, bool | datetime | str | list[str] | None]:
    group_result = check_group_availability(
        [requester_email, invitee_email],
        requested_start,
        duration_minutes,
        provider=provider,
    )
    participant_availability = cast(
        dict[str, bool | None],
        group_result["participant_availability"],
    )
    missing_emails = cast(
        list[str],
        group_result["missing_calendars"],
    )
    requested_end = cast(datetime, group_result["requested_end"])

    missing_calendars = []
    if requester_email in missing_emails:
        missing_calendars.append("requester")
    if invitee_email in missing_emails:
        missing_calendars.append("invitee")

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

    requester_available = participant_availability.get(requester_email) is True
    invitee_available = participant_availability.get(invitee_email) is True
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
    provider: CalendarAvailabilityProvider = DEFAULT_CALENDAR_PROVIDER,
) -> dict[str, list[dict[str, datetime]] | list[str] | str]:
    requested_end = requested_start + timedelta(minutes=duration_minutes)
    busy_periods = provider.get_busy_slots(
        [requester_email, invitee_email],
        requested_start,
        requested_end,
    )

    missing_calendars = []
    if busy_periods.get(requester_email) is None:
        missing_calendars.append("requester")
    if busy_periods.get(invitee_email) is None:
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
            provider=provider,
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
    provider: CalendarAvailabilityProvider = DEFAULT_CALENDAR_PROVIDER,
) -> dict[str, bool | datetime | str]:
    end = start + timedelta(minutes=duration_minutes)
    availability = check_mutual_availability(
        requester_email,
        invitee_email,
        start,
        duration_minutes,
        provider=provider,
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
