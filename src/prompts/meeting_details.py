"""Prompt text for meeting detail extraction."""


def build_meeting_details_prompt(
    message: str,
    current_date: str,
    requester_timezone: str,
) -> str:
    return (
        f"Today is {current_date}.\n\n"
        f"Interpret requested times in {requester_timezone}.\n\n"
        "Extract the meeting details from the user's scheduling request.\n"
        "Resolve relative dates like tomorrow or next Tuesday using today's "
        "date.\n"
        "Extract only these fields: invitee_email, requested_date, "
        "requested_time, and duration_minutes.\n"
        "Do not guess missing details.\n\n"
        f"User message: {message}"
    )
