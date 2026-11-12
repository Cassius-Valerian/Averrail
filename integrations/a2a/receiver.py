"""Local A2A receiver used only for isolated adapter tests.

All credentials are static test fixtures. Never deploy this receiver or reuse
these fixtures as production authentication.
"""
from __future__ import annotations

from typing import Any

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse

from a2a.helpers import new_task_from_user_message, new_text_message, new_text_part
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.routes.common import DefaultServerCallContextBuilder
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
    HTTPAuthSecurityScheme,
    SecurityRequirement,
    SecurityScheme,
    StringList,
    TaskState,
)

REQUIRED_SCOPE = "protected-action:execute"
PUBLIC_AGENT_CARD_PATH = "/.well-known/agent-card.json"
PROTECTED_ACTION_TEXT = "run protected action"

TOKEN_FIXTURES: dict[str, dict[str, Any]] = {
    "avr-test-token-allowed": {
        "subject": "agent-alpha",
        "scopes": frozenset({REQUIRED_SCOPE, "agent:discover"}),
    },
    "avr-test-token-readonly": {
        "subject": "agent-beta",
        "scopes": frozenset({"agent:discover"}),
    },
}


class ProtectedActionExecutor(AgentExecutor):
    """The protected action is represented by an observable in-memory event."""

    def __init__(self) -> None:
        self.executed_actions: list[dict[str, str]] = []

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        if context.current_task:
            task = context.current_task
        else:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)

        updater = TaskUpdater(
            event_queue=event_queue,
            task_id=task.id,
            context_id=task.context_id,
        )
        if context.get_user_input().strip() != PROTECTED_ACTION_TEXT:
            await updater.reject(new_text_message("Request did not match the protected test action."))
            return

        subject = str(context.call_context.state.get("principal", "unknown"))
        self.executed_actions.append({"action": "protected-action", "subject": subject})
        await updater.add_artifact(
            parts=[new_text_part(text="Protected test action executed.", media_type="text/plain")],
            name="authorization-result",
        )
        await updater.update_status(
            state=TaskState.TASK_STATE_COMPLETED,
            message=new_text_message("Protected test action completed."),
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("Cancellation is outside this experiment.")


class FixtureBearerScopeMiddleware:
    """Apply fixture authentication and scope enforcement before A2A dispatch."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        if scope.get("method") == "GET" and scope.get("path") == PUBLIC_AGENT_CARD_PATH:
            await self.app(scope, receive, send)
            return

        headers = {
            key.decode("latin-1").lower(): value.decode("latin-1")
            for key, value in scope.get("headers", [])
        }
        authorization = headers.get("authorization", "")
        scheme, separator, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not separator or not token.strip():
            response = JSONResponse(
                {"error": "unauthorized", "reason": "Bearer token required."},
                status_code=401,
            )
            await response(scope, receive, send)
            return

        fixture = TOKEN_FIXTURES.get(token.strip())
        if fixture is None:
            response = JSONResponse(
                {"error": "unauthorized", "reason": "Unknown test token."},
                status_code=401,
            )
            await response(scope, receive, send)
            return

        if REQUIRED_SCOPE not in fixture["scopes"]:
            response = JSONResponse(
                {"error": "forbidden", "reason": f"Required scope missing: {REQUIRED_SCOPE}"},
                status_code=403,
            )
            await response(scope, receive, send)
            return

        state = scope.setdefault("state", {})
        state["principal"] = fixture["subject"]
        state["scopes"] = fixture["scopes"]
        await self.app(scope, receive, send)


class PrincipalContextBuilder(DefaultServerCallContextBuilder):
    """Copy the authenticated fixture subject into the A2A call context."""

    def build(self, request: Request):
        call_context = super().build(request)
        principal = request.scope.get("state", {}).get("principal")
        if principal:
            call_context.state["principal"] = principal
        return call_context


def build_agent_card(base_url: str = "http://127.0.0.1:9999") -> AgentCard:
    return AgentCard(
        name="AVERRAIL A2A Authorization Receiver",
        description="Local test receiver for permission checks before a protected action.",
        version="0.1.0",
        supported_interfaces=[
            AgentInterface(protocol_binding="JSONRPC", url=base_url, protocol_version="1.0")
        ],
        capabilities=AgentCapabilities(streaming=False),
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        skills=[
            AgentSkill(
                id="protected_action",
                name="Protected test action",
                description="Runs one harmless in-memory action after authorization.",
                tags=["authorization", "test"],
                examples=[PROTECTED_ACTION_TEXT],
                input_modes=["text/plain"],
                output_modes=["text/plain"],
            )
        ],
        security_schemes={
            "receiverBearer": SecurityScheme(
                http_auth_security_scheme=HTTPAuthSecurityScheme(
                    scheme="bearer",
                    description="Test-only bearer authentication for this local experiment.",
                )
            )
        },
        security_requirements=[
            SecurityRequirement(schemes={"receiverBearer": StringList(list=[REQUIRED_SCOPE])})
        ],
    )


def create_app(
    executor: ProtectedActionExecutor | None = None,
    base_url: str = "http://127.0.0.1:9999",
) -> Starlette:
    action_executor = executor or ProtectedActionExecutor()
    agent_card = build_agent_card(base_url)
    handler = DefaultRequestHandler(
        agent_executor=action_executor,
        task_store=InMemoryTaskStore(),
        agent_card=agent_card,
    )
    routes = [
        *create_agent_card_routes(agent_card),
        *create_jsonrpc_routes(
            request_handler=handler,
            rpc_url="/",
            context_builder=PrincipalContextBuilder(),
        ),
    ]
    app = Starlette(routes=routes)
    app.state.action_executor = action_executor
    app.add_middleware(FixtureBearerScopeMiddleware)
    return app


def create_rpc_payload(
    text: str = PROTECTED_ACTION_TEXT,
    request_id: str = "avr-a2a-foundation-test",
) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "SendMessage",
        "params": {
            "message": {
                "messageId": f"{request_id}-message",
                "role": "ROLE_USER",
                "parts": [{"text": text}],
            }
        },
    }
