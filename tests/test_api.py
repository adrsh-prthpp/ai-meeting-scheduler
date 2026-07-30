from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

import main
from app.models import MeetingDetails, ScheduleRequest
from app.store import InMemoryWorkflowStore
from src.state import create_initial_state


TEST_TIMEZONE = ZoneInfo("America/Los_Angeles")


class FakeInitialGraph:
    def __init__(self) -> None:
        self.received_state = None

    def invoke(self, state):
        self.received_state = state
        return {
            **state,
            "candidate_slots": ["2026-07-20T09:00:00-07:00"],
            "proposal_type": "original",
            "awaiting_response_from": "invitee",
            "response": "That time is available. Confirm option 0 to book it.",
            "error": None,
        }


def _pending_invitee_state():
    state = create_initial_state(
        ScheduleRequest(
            requester_email="person-a@example.com",
            requester_timezone="America/Los_Angeles",
            message="Schedule person-b@example.com.",
        )
    )
    state.update(
        {
            "meeting_details": MeetingDetails(
                required_participants=["person-b@example.com"],
                requested_date=date(2026, 7, 16),
                requested_time=time(8, 0),
                duration_minutes=30,
            ),
            "availability_result": {
                "available": False,
                "requested_start": datetime(
                    2026,
                    7,
                    16,
                    8,
                    0,
                    tzinfo=TEST_TIMEZONE,
                ),
            },
            "candidate_slots": ["2026-07-16T09:00:00-07:00"],
            "proposal_type": "alternative",
            "awaiting_response_from": "invitee",
        }
    )
    return state


def test_start_schedule_invokes_graph_and_stores_state(monkeypatch):
    fake_graph = FakeInitialGraph()
    store = InMemoryWorkflowStore()
    monkeypatch.setattr(main, "initial_graph", fake_graph)
    monkeypatch.setattr(main, "workflow_store", store)
    client = TestClient(main.app)

    response = client.post(
        "/schedules",
        json={
            "requester_email": "person-a@example.com",
            "requester_timezone": "America/Los_Angeles",
            "message": (
                "Schedule person-b@example.com on July 20 at 9 AM "
                "for 30 minutes."
            ),
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["workflow_id"]
    assert body["candidate_slots"] == ["2026-07-20T09:00:00-07:00"]
    assert body["awaiting_response_from"] == "invitee"
    assert "meeting_details" not in body

    assert fake_graph.received_state["requester_email"] == (
        "person-a@example.com"
    )
    assert fake_graph.received_state["requester_timezone"] == (
        "America/Los_Angeles"
    )
    assert fake_graph.received_state["candidate_slots"] == []
    assert fake_graph.received_state["approval_validated"] is False
    assert fake_graph.received_state["submitted_slot_index"] is None

    saved_state = store.get(body["workflow_id"])
    assert saved_state is not None
    assert saved_state["candidate_slots"] == [
        "2026-07-20T09:00:00-07:00"
    ]
    assert saved_state["awaiting_response_from"] == "invitee"


def test_start_schedule_rejects_invalid_input_before_graph(monkeypatch):
    fake_graph = FakeInitialGraph()
    monkeypatch.setattr(main, "initial_graph", fake_graph)
    client = TestClient(main.app)

    response = client.post(
        "/schedules",
        json={
            "requester_email": "not-an-email",
            "requester_timezone": "America/Los_Angeles",
            "message": "   ",
        },
    )

    assert response.status_code == 422
    assert fake_graph.received_state is None


def test_start_schedule_rejects_invalid_timezone_before_graph(monkeypatch):
    fake_graph = FakeInitialGraph()
    monkeypatch.setattr(main, "initial_graph", fake_graph)
    client = TestClient(main.app)

    response = client.post(
        "/schedules",
        json={
            "requester_email": "person-a@example.com",
            "requester_timezone": "Not/A-Timezone",
            "message": "Schedule person-b@example.com tomorrow at 9 AM.",
        },
    )

    assert response.status_code == 422
    assert fake_graph.received_state is None


def test_invitee_response_updates_same_workflow(monkeypatch):
    store = InMemoryWorkflowStore()
    workflow_id = store.create(_pending_invitee_state())
    monkeypatch.setattr(main, "workflow_store", store)
    client = TestClient(main.app)

    response = client.post(
        f"/schedules/{workflow_id}/invitee-response",
        json={
            "responder_email": "person-b@example.com",
            "action": "confirm",
            "selected_slot_index": 0,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["workflow_id"] == workflow_id
    assert body["awaiting_response_from"] == "requester"
    assert body["booking_result"] is None

    saved_state = store.get(workflow_id)
    assert saved_state is not None
    assert saved_state["submitted_slot_index"] == 0
    assert saved_state["selected_slot_index"] == 0
    assert saved_state["approval_validated"] is True
    assert saved_state["awaiting_response_from"] == "requester"


def test_invitee_response_returns_404_for_unknown_workflow(monkeypatch):
    store = InMemoryWorkflowStore()
    monkeypatch.setattr(main, "workflow_store", store)
    client = TestClient(main.app)

    response = client.post(
        "/schedules/missing-workflow/invitee-response",
        json={
            "responder_email": "person-b@example.com",
            "action": "confirm",
            "selected_slot_index": 0,
        },
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Workflow not found."}


def test_invitee_and_requester_complete_same_workflow(monkeypatch):
    store = InMemoryWorkflowStore()
    workflow_id = store.create(_pending_invitee_state())
    monkeypatch.setattr(main, "workflow_store", store)
    client = TestClient(main.app)

    invitee_response = client.post(
        f"/schedules/{workflow_id}/invitee-response",
        json={
            "responder_email": "person-b@example.com",
            "action": "confirm",
            "selected_slot_index": 0,
        },
    )

    assert invitee_response.status_code == 200
    assert invitee_response.json()["workflow_id"] == workflow_id
    assert invitee_response.json()["awaiting_response_from"] == "requester"
    assert invitee_response.json()["booking_result"] is None

    requester_response = client.post(
        f"/schedules/{workflow_id}/requester-response",
        json={
            "responder_email": "person-a@example.com",
            "action": "confirm",
        },
    )

    assert requester_response.status_code == 200
    body = requester_response.json()
    assert body["workflow_id"] == workflow_id
    assert body["awaiting_response_from"] is None
    assert body["booking_result"]["booked"] is True

    saved_state = store.get(workflow_id)
    assert saved_state is not None
    assert saved_state["selected_slot_index"] == 0
    assert saved_state["booking_result"]["booked"] is True
    assert saved_state["awaiting_response_from"] is None


def test_requester_response_returns_404_for_unknown_workflow(monkeypatch):
    store = InMemoryWorkflowStore()
    monkeypatch.setattr(main, "workflow_store", store)
    client = TestClient(main.app)

    response = client.post(
        "/schedules/missing-workflow/requester-response",
        json={
            "responder_email": "person-a@example.com",
            "action": "confirm",
        },
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Workflow not found."}
