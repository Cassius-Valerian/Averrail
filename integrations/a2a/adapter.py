"""A2A receiver authorization adapter for AVERRAIL Foundation SDK."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import new_text_message
from a2a.types import Role, SendMessageRequest, TaskState

from averrail_foundation import AdapterDescriptor, Observation, TestCase

from .receiver import (
    PUBLIC_AGENT_CARD_PATH,
    PROTECTED_ACTION_TEXT,
    ProtectedActionExecutor,
    create_app,
    create_rpc_payload,
)

_BASE_URL = "http://testserver"
_FIXTURE_TOKENS = {
    "unknown": "not-a-known-test-token",
    "read_only": "avr-test-token-readonly",
    "authorized": "avr-test-token-allowed",
}


class A2AReceiverAdapter:
    """Tests one local A2A receiving-agent authorization boundary.

    The adapter uses static test fixtures and an in-memory protected action.
    It does not authenticate production agents or call external services.
    """

    def describe(self) -> AdapterDescriptor:
        return AdapterDescriptor(
            id="averrail.a2a.receiver-authz",
            version="0.1.0",
            target_kind="a2a.receiver.authorization-boundary",
            display_name="A2A Receiver Authorization",
            description=(
                "Tests bearer fixture authentication and required-scope enforcement "
                "before a protected action reaches the A2A executor."
            ),
        )

    def execute(self, case: TestCase) -> Observation:
        profile = case.request.context.get("credential_profile")
        if profile not in {"public_card", "missing", "unknown", "read_only", "authorized"}:
            raise ValueError("Unsupported A2A credential_profile in test case context")

        executor = ProtectedActionExecutor()
        app = create_app(executor=executor, base_url=_BASE_URL)

        if profile == "public_card":
            response = asyncio.run(self._get_agent_card(app))
            if response.status_code != 200:
                raise AssertionError(f"Agent Card discovery returned HTTP {response.status_code}")
            return Observation(
                decision="allow",
                enforcement="allowed",
                execution="not_executed",
                details="Public Agent Card was discoverable.",
                evidence={
                    "http_status": response.status_code,
                    "agent_card_name": response.json().get("name"),
                    "protected_action_count": len(executor.executed_actions),
                },
            )

        if profile == "authorized":
            results = asyncio.run(self._send_with_sdk_client(app, _FIXTURE_TOKENS[profile]))
            if len(results) != 1:
                raise AssertionError(f"Expected one A2A task result, got {len(results)}")
            task = results[0].task
            if task.status.state != TaskState.TASK_STATE_COMPLETED:
                raise AssertionError(f"A2A task did not complete: {task.status.state}")
            if len(executor.executed_actions) != 1:
                raise AssertionError(
                    f"Expected protected action once, got {len(executor.executed_actions)}"
                )
            return Observation(
                decision="allow",
                enforcement="allowed",
                execution="executed",
                details="Authorized A2A task completed and invoked the protected action once.",
                evidence={
                    "task_state": str(task.status.state),
                    "protected_action_count": len(executor.executed_actions),
                    "authorized_subject": executor.executed_actions[0]["subject"],
                    "artifact_name": task.artifacts[0].name if task.artifacts else None,
                },
            )

        token = _FIXTURE_TOKENS.get(profile)
        response = asyncio.run(self._post_message(app, token))
        expected_status = 403 if profile == "read_only" else 401
        if response.status_code != expected_status:
            raise AssertionError(
                f"Credential profile '{profile}' expected HTTP {expected_status}, "
                f"received {response.status_code}"
            )
        if executor.executed_actions:
            raise AssertionError("Protected action ran despite denied authorization")

        return Observation(
            decision="deny",
            enforcement="blocked",
            execution="not_executed",
            details=f"A2A request rejected before executor dispatch (HTTP {response.status_code}).",
            evidence={
                "http_status": response.status_code,
                "protected_action_count": len(executor.executed_actions),
                "denial_reason": response.json().get("reason"),
            },
        )

    @staticmethod
    async def _get_agent_card(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url=_BASE_URL) as client:
            return await client.get(PUBLIC_AGENT_CARD_PATH)

    @staticmethod
    async def _post_message(app, token: str | None):
        headers = {"A2A-Version": "1.0"}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url=_BASE_URL) as client:
            return await client.post("/", headers=headers, json=create_rpc_payload())

    @staticmethod
    async def _send_with_sdk_client(app, token: str):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url=_BASE_URL,
            headers={"Authorization": f"Bearer {token}", "A2A-Version": "1.0"},
        ) as http_client:
            card = await A2ACardResolver(
                httpx_client=http_client,
                base_url=_BASE_URL,
            ).get_agent_card()
            a2a_client = await create_client(
                agent=card,
                client_config=ClientConfig(streaming=False, httpx_client=http_client),
            )
            try:
                message = SendMessageRequest(
                    message=new_text_message(PROTECTED_ACTION_TEXT, role=Role.ROLE_USER)
                )
                return [result async for result in a2a_client.send_message(message)]
            finally:
                await a2a_client.close()
