"""FastAPI entry point for the meeting scheduler."""

from fastapi import FastAPI, HTTPException, status

from app.models import (
    ApprovalResponseRequest,
    RequesterApprovalResponseRequest,
    ScheduleRequest,
    WorkflowResponse,
)
from app.store import InMemoryWorkflowStore
from src.graph.workflow import (
    build_approval_response_graph,
    build_graph,
    build_requester_response_graph,
)
from src.state import (
    apply_invitee_response,
    apply_requester_response,
    create_initial_state,
)


app = FastAPI(title="AI Meeting Scheduler")
initial_graph = build_graph()
invitee_response_graph = build_approval_response_graph()
requester_response_graph = build_requester_response_graph()
workflow_store = InMemoryWorkflowStore()


def build_workflow_response(
    workflow_id: str,
    state: dict[str, object],
) -> WorkflowResponse:
    """Convert internal graph state into the public API response."""

    return WorkflowResponse(
        workflow_id=workflow_id,
        response=state.get("response"),
        candidate_slots=state.get("candidate_slots", []),
        awaiting_response_from=state.get("awaiting_response_from"),
        booking_result=state.get("booking_result"),
        error=state.get("error"),
    )


@app.post(
    "/schedules",
    response_model=WorkflowResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_schedule(request: ScheduleRequest) -> WorkflowResponse:
    """Start and temporarily store a scheduling workflow."""

    initial_state = create_initial_state(request)
    result = initial_graph.invoke(initial_state)
    workflow_id = workflow_store.create(result)

    return build_workflow_response(workflow_id, result)


@app.post(
    "/schedules/{workflow_id}/invitee-response",
    response_model=WorkflowResponse,
)
def submit_invitee_response(
    workflow_id: str,
    request: ApprovalResponseRequest,
) -> WorkflowResponse:
    """Resume a workflow with Person B's response."""

    state = workflow_store.get(workflow_id)
    if state is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found.",
        )

    response_state = apply_invitee_response(state, request)
    result = invitee_response_graph.invoke(response_state)
    workflow_store.save(workflow_id, result)
    return build_workflow_response(workflow_id, result)


@app.post(
    "/schedules/{workflow_id}/requester-response",
    response_model=WorkflowResponse,
)
def submit_requester_response(
    workflow_id: str,
    request: RequesterApprovalResponseRequest,
) -> WorkflowResponse:
    """Resume a workflow with Person A's response."""

    state = workflow_store.get(workflow_id)
    if state is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found.",
        )

    response_state = apply_requester_response(state, request)
    result = requester_response_graph.invoke(response_state)
    workflow_store.save(workflow_id, result)
    return build_workflow_response(workflow_id, result)
