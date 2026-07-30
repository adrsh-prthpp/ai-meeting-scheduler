from datetime import date, time

import pytest
from pydantic import ValidationError

from app.models import MeetingDetails


@pytest.mark.parametrize(
    "required_participants",
    [
        [],
        ["person-b@example.com", "person-c@example.com"],
    ],
)
def test_meeting_details_requires_one_participant(
    required_participants: list[str],
):
    with pytest.raises(ValidationError):
        MeetingDetails(
            required_participants=required_participants,
            requested_date=date(2026, 7, 20),
            requested_time=time(9, 0),
            duration_minutes=30,
        )
