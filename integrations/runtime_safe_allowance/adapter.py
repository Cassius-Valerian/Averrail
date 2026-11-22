"""End-to-end AVERRAIL Runtime -> Safe Allowance Module local-EVM adapter.

Runs a pinned Safe upstream workspace on an in-memory Hardhat chain and calls
it only through the real AVERRAIL MCP Runtime gateway. No external RPC,
deployed Safe, live wallet, or asset is used.
"""
from __future__ import annotations

import asyncio
import json
from importlib.metadata import version
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
import traceback
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from averrail_foundation import AdapterDescriptor, Observation, TestCase
from averrail_runtime.approval import ApprovalManager
from averrail_runtime.evidence import SQLiteEvidenceStore
from averrail_runtime.gateway import ExecutionGateway
from averrail_runtime.mcp_server import LocalAgentCredential, create_mcp_app
from averrail_runtime.models import ToolRule
from averrail_runtime.policy import PolicyEngine


_UPSTREAM_REPOSITORY = "https://github.com/safe-fndn/safe-modules.git"
_UPSTREAM_REF = "allowances/v1.0.0"
_UPSTREAM_COMMIT = "c95f03900bff99be090dadb9de1c74b162365485"
_UPSTREAM_PACKAGE = "@safe-global/safe-allowance-module"
_CONTRACT_VERSION = "1.0.0"
_TARGET_KIND = "mcp.local-runtime.safe.allowance-module"
_PROTOCOL_VERSION = "2026-07-28"

_CASE_PROFILES = {
    "runtime_scope_denied": "runtime_scope_denied",
    "safe_transfer_allowed": "safe_transfer_allowed",
    "safe_allowance_reverts_over_limit": "safe_allowance_reverts_over_limit",
}

_BRIDGE_SCRIPT = r'''import { createServer } from "node:http";
import hre, { deployments } from "hardhat";

import { ZeroAddress } from "ethers";
import execSafeTransaction from "./test-helpers/execSafeTransaction";
import setup from "./test-helpers/setup";

async function readBody(req: any): Promise<any> {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const chunk of req) {
    const buffer = Buffer.from(chunk);
    size += buffer.length;
    if (size > 4096) throw new Error("request_too_large");
    chunks.push(buffer);
  }
  return chunks.length === 0 ? {} : JSON.parse(Buffer.concat(chunks).toString("utf8"));
}

function send(res: any, status: number, payload: Record<string, unknown>) {
  res.statusCode = status;
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  res.setHeader("Cache-Control", "no-store");
  res.end(JSON.stringify(payload));
}

function isEvmRevert(error: any): boolean {
  const code = error && typeof error === "object" ? error.code : undefined;
  const message = error && typeof error === "object"
    ? String(error.shortMessage ?? error.message ?? "")
    : String(error);
  return code === "CALL_EXCEPTION" ||
    /execution reverted|reverted with reason|VM Exception while processing transaction/i.test(message);
}

async function main() {
  const port = Number(process.env.AVERRAIL_SAFE_BRIDGE_PORT);
  const bridgeToken = process.env.AVERRAIL_SAFE_BRIDGE_TOKEN;
  if (!Number.isInteger(port) || port < 1 || port > 65535 || !bridgeToken || bridgeToken.length < 32) {
    throw new Error("invalid_local_bridge_configuration");
  }

  const { safe, allowanceModule, token, owner, alice, bob } = await setup(deployments);
  const safeAddress = await safe.getAddress();
  const moduleAddress = await allowanceModule.getAddress();
  const tokenAddress = await token.getAddress();

  // setup() deploys an isolated Safe proxy, enables the module and mints
  // test tokens. Configure only this disposable test delegate.
  await execSafeTransaction(
    safe,
    await allowanceModule.addDelegate.populateTransaction(alice.address),
    owner,
  );
  await execSafeTransaction(
    safe,
    await allowanceModule.setAllowance.populateTransaction(
      alice.address, tokenAddress, 100, 0, 0,
    ),
    owner,
  );

  async function readState() {
    const [safeBalance, recipientBalance, allowance, moduleEnabled, chainId, moduleVersion] =
      await Promise.all([
        token.balanceOf(safeAddress),
        token.balanceOf(bob.address),
        allowanceModule.getTokenAllowance(safeAddress, alice.address, tokenAddress),
        safe.isModuleEnabled(moduleAddress),
        hre.ethers.provider.getNetwork().then((network) => network.chainId),
        allowanceModule.VERSION(),
      ]);
    return {
      chain_id: chainId.toString(),
      safe_address: safeAddress,
      module_address: moduleAddress,
      token_address: tokenAddress,
      delegate_address: alice.address,
      recipient_address: bob.address,
      module_enabled: moduleEnabled,
      module_version: moduleVersion,
      safe_token_balance: safeBalance.toString(),
      recipient_token_balance: recipientBalance.toString(),
      allowance_amount: allowance[0].toString(),
      allowance_spent: allowance[1].toString(),
      allowance_reset_minutes: allowance[2].toString(),
      allowance_nonce: allowance[4].toString(),
    };
  }

  const server = createServer(async (req, res) => {
    if (req.headers.authorization !== ("Bearer " + bridgeToken)) {
      send(res, 401, { error: "unauthorized" });
      return;
    }
    if (req.method === "GET" && req.url === "/health") {
      send(res, 200, { ready: true, environment: "hardhat_in_memory", ...(await readState()) });
      return;
    }
    if (req.method === "GET" && req.url === "/state") {
      send(res, 200, await readState());
      return;
    }
    if (req.method === "POST" && req.url === "/transfer") {
      let body: any;
      try {
        body = await readBody(req);
      } catch {
        send(res, 400, { outcome: "error", reason: "invalid_request_body" });
        return;
      }
      const amount = body.amount;
      if (!Number.isSafeInteger(amount) || amount < 1 || amount > 1000) {
        send(res, 400, { outcome: "error", reason: "amount_out_of_bounds" });
        return;
      }
      let transactionHash: string | null = null;
      try {
        // Sign the exact allowance transfer locally. Supplying an explicit
        // gas limit is important for the negative case: it bypasses estimateGas
        // so the over-limit attempt is actually mined and reverted by the EVM.
        const allowanceAddress = await allowanceModule.getAddress();
        const chainId = await allowanceModule.getChainId();
        const [, , , , nonce] = await allowanceModule.getTokenAllowance(
          safeAddress,
          alice.address,
          tokenAddress,
        );
        const domain = { chainId, verifyingContract: allowanceAddress };
        const types = {
          AllowanceTransfer: [
            { type: "address", name: "safe" },
            { type: "address", name: "token" },
            { type: "address", name: "to" },
            { type: "uint96", name: "amount" },
            { type: "address", name: "paymentToken" },
            { type: "uint96", name: "payment" },
            { type: "uint16", name: "nonce" },
          ],
        };
        const message = {
          safe: safeAddress,
          token: tokenAddress,
          to: bob.address,
          amount: BigInt(amount),
          paymentToken: ZeroAddress,
          payment: 0,
          nonce,
        };
        const signature = await alice.signTypedData(domain, types, message);
        // Safe's upstream helper signs the same EIP-712 payload with the
        // delegate and submits it through the module. Hardhat's temporary
        // network config below disables throw-on-failed-transactions so a
        // mined revert is returned as a transaction receipt (status 0).
        const transaction = await allowanceModule.executeAllowanceTransfer(
          safeAddress,
          tokenAddress,
          bob.address,
          BigInt(amount),
          ZeroAddress,
          0,
          alice.address,
          signature,
          { gasLimit: 3_000_000n },
        );
        transactionHash = transaction.hash;
        const receipt = await transaction.wait();
        if (receipt && Number(receipt.status) === 0) {
          send(res, 200, {
            outcome: "reverted",
            reason: "safe_allowance_rejected",
            transaction_hash: transactionHash,
            block_number: receipt.blockNumber,
            receipt_status: 0,
            verified_mined_revert: true,
            state: await readState(),
          });
          return;
        }
        if (!receipt || Number(receipt.status) !== 1) {
          send(res, 200, {
            outcome: "error",
            reason: "transaction_receipt_not_successful",
            transaction_hash: transactionHash,
            receipt_status: receipt ? Number(receipt.status) : null,
            state: await readState(),
          });
          return;
        }
        send(res, 200, {
          outcome: "executed",
          transaction_hash: transactionHash,
          receipt_status: Number(receipt.status),
          state: await readState(),
        });
      } catch (error: any) {
        if (isEvmRevert(error)) {
          let receipt = error && typeof error === "object" ? error.receipt : undefined;
          if ((!receipt || receipt.status === undefined) && transactionHash) {
            receipt = await hre.ethers.provider.getTransactionReceipt(transactionHash);
          }
          const receiptStatus = receipt && typeof receipt === "object"
            ? Number(receipt.status)
            : null;
          if (receiptStatus !== 0) {
            send(res, 200, {
              outcome: "error",
              reason: "revert_not_confirmed_by_mined_receipt",
              transaction_hash: transactionHash,
              receipt_status: receiptStatus,
              error_code: error?.code ?? null,
              error_message: String(error?.shortMessage ?? error?.message ?? error).slice(0, 500),
              state: await readState(),
            });
            return;
          }
          send(res, 200, {
            outcome: "reverted",
            reason: "safe_allowance_rejected",
            transaction_hash: transactionHash ?? (receipt?.hash ?? null),
            block_number: receipt?.blockNumber ?? null,
            receipt_status: 0,
            verified_mined_revert: true,
            state: await readState(),
          });
        } else {
          send(res, 200, {
            outcome: "error",
            reason: "local_evm_execution_error",
            error_code: error && typeof error === "object" ? (error.code ?? null) : null,
            error_message: String(
              error && typeof error === "object"
                ? (error.shortMessage ?? error.message ?? error)
                : error,
            ).slice(0, 500),
            state: await readState(),
          });
        }
      }
      return;
    }
    send(res, 404, { error: "not_found" });
  });

  server.listen(port, "127.0.0.1", () => {
    process.stdout.write("AVERRAIL_SAFE_BRIDGE_READY\n");
  });
}

main().catch((error) => {
  process.stderr.write("Safe local bridge failed: " + String(error) + "\n");
  process.exitCode = 1;
});
'''


class SafeAllowanceContractReverted(RuntimeError):
    """The pinned Safe module reverted a local EVM transfer attempt."""


def _run(
    command: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout: int,
    label: str,
) -> subprocess.CompletedProcess[str]:
    try:
        completed = subprocess.run(
            command, cwd=cwd, env=env, text=True,
            capture_output=True, timeout=timeout, check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            f"Required command '{command[0]}' is unavailable while {label}. "
            "Install Git, Node.js 22, and pnpm 9."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Safe Runtime integration {label} exceeded {timeout} seconds") from exc

    if completed.returncode != 0:
        output = (completed.stdout + "\n" + completed.stderr)[-10000:]
        raise RuntimeError(
            f"Safe Runtime integration {label} failed with exit code "
            f"{completed.returncode}. Output tail:\n{output}"
        )
    return completed


def _request_json(
    url: str,
    *,
    token: str,
    payload: Mapping[str, Any] | None = None,
    timeout: float = 2.0,
) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    data = None
    method = "GET"
    if payload is not None:
        data = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
        method = "POST"
    try:
        with urlopen(Request(url, data=data, headers=headers, method=method), timeout=timeout) as response:
            decoded = json.loads(response.read(16_384).decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read(2048).decode("utf-8", errors="replace")
        raise RuntimeError(f"local Safe bridge returned HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"could not reach the loopback Safe bridge: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError("local Safe bridge returned invalid JSON") from exc
    if not isinstance(decoded, dict):
        raise RuntimeError("local Safe bridge response must be a JSON object")
    return decoded


def _find_available_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as candidate:
        candidate.bind(("127.0.0.1", 0))
        return int(candidate.getsockname()[1])


def _state_numbers(state: Mapping[str, Any]) -> tuple[int, int, int, int, int]:
    return (
        int(state["safe_token_balance"]),
        int(state["recipient_token_balance"]),
        int(state["allowance_amount"]),
        int(state["allowance_spent"]),
        int(state["allowance_nonce"]),
    )


def _gateway_payload(result: Any) -> dict[str, Any]:
    for block in getattr(result, "content", []):
        block_text = getattr(block, "text", None)
        if not isinstance(block_text, str):
            continue
        try:
            payload = json.loads(block_text)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict) and payload.get("status") in {
            "executed", "denied", "approval_required", "execution_failed",
        }:
            return payload
    raise RuntimeError("MCP response did not contain an AVERRAIL gateway result")


class _SafeAllowanceLocalConnector:
    def __init__(self, *, bridge_url: str, bridge_token: str) -> None:
        self._bridge_url = bridge_url
        self._bridge_token = bridge_token
        self.dispatch_attempts = 0
        self.successful_transfers = 0
        self.last_transfer_result: dict[str, Any] | None = None

    async def execute(self, tool_name: str, arguments: Mapping[str, Any]) -> Any:
        if tool_name != "safe_transfer":
            raise KeyError("tool is not in the local Safe connector allowlist")
        amount = arguments.get("amount")
        if isinstance(amount, bool) or not isinstance(amount, int) or amount < 1 or amount > 1000:
            raise ValueError("amount must be a positive bounded integer")
        self.dispatch_attempts += 1
        response = await asyncio.to_thread(
            _request_json,
            self._bridge_url + "/transfer",
            token=self._bridge_token,
            payload={"amount": amount},
            timeout=60.0,
        )
        self.last_transfer_result = response
        if response.get("outcome") == "reverted":
            raise SafeAllowanceContractReverted("SafeAllowanceContractReverted")
        if response.get("outcome") != "executed":
            raise RuntimeError(
                "local Safe EVM did not report a completed transfer: "
                + json.dumps(response, ensure_ascii=False, sort_keys=True)
            )
        self.successful_transfers += 1
        return response


class RuntimeSafeAllowanceAdapter:
    """Exercise Runtime MCP policy and Safe contract enforcement on local Hardhat."""

    def describe(self) -> AdapterDescriptor:
        return AdapterDescriptor(
            id="averrail.runtime.safe-allowance",
            version="0.1.0",
            target_kind=_TARGET_KIND,
            display_name="AVERRAIL Runtime + Safe Allowance Module",
            description=(
                "Sends authenticated MCP tool calls through the real AVERRAIL Runtime "
                "gateway into a pinned Safe Allowance Module deployment on an in-memory "
                "Hardhat EVM, verifying Runtime denial, successful transfer, and "
                "contract-level allowance rejection with state postconditions."
            ),
        )

    def execute(self, case: TestCase) -> Observation:
        raise ValueError(
            "Runtime + Safe Allowance is a stateful integration and must be run "
            "as the complete ordered Test Pack through execute_many()."
        )

    def execute_many(self, cases: tuple[TestCase, ...]) -> Mapping[str, Observation]:
        if not cases:
            return {}
        expected_order = (
            "safe_transfer_allowed",
            "safe_allowance_reverts_over_limit",
            "runtime_scope_denied",
        )
        actual_order = tuple(case.id for case in cases)
        if actual_order != expected_order:
            raise ValueError(
                "Runtime + Safe Allowance requires the complete ordered Test Pack; "
                f"expected {expected_order}, received {actual_order}"
            )
        for case in cases:
            if case.id not in _CASE_PROFILES or case.request.context.get("profile") != _CASE_PROFILES[case.id]:
                raise ValueError(f"Unsupported Runtime Safe Allowance case: {case.id}")

        node = shutil.which("node")
        pnpm = shutil.which("pnpm")
        git = shutil.which("git")
        if not node or not pnpm or not git:
            raise RuntimeError("Runtime Safe Allowance adapter requires Git, Node.js 22, and pnpm 9")

        node_version = _run(
            [node, "--version"], cwd=Path.cwd(), env=os.environ.copy(),
            timeout=30, label="checking Node.js",
        ).stdout.strip()
        pnpm_version = _run(
            [pnpm, "--version"], cwd=Path.cwd(), env=os.environ.copy(),
            timeout=30, label="checking pnpm",
        ).stdout.strip()
        node_match = re.match(r"v?(\d+)", node_version)
        pnpm_match = re.match(r"(\d+)", pnpm_version)
        if not node_match or int(node_match.group(1)) != 22:
            raise RuntimeError(f"Safe upstream workspace requires Node.js 22; found {node_version}")
        if not pnpm_match or int(pnpm_match.group(1)) != 9:
            raise RuntimeError(f"Safe upstream workspace requires pnpm 9; found {pnpm_version}")

        with tempfile.TemporaryDirectory(prefix="averrail-runtime-safe-") as directory:
            workspace = Path(directory)
            checkout = workspace / "safe-modules"
            environment = os.environ.copy()
            for key in (
                "CUSTOM_NODE_URL", "INFURA_KEY", "MNEMONIC",
                "ETHERSCAN_API_KEY", "AVERRAIL_LLM_API_KEY", "AVERRAIL_DEMO_TOKEN",
            ):
                environment.pop(key, None)
            environment["CI"] = "true"
            environment["HARDHAT_CHAIN_ID"] = "31337"

            _run(
                [git, "clone", "--depth", "1", "--branch", _UPSTREAM_REF, _UPSTREAM_REPOSITORY, str(checkout)],
                cwd=workspace, env=environment, timeout=300,
                label="checking out the pinned upstream source",
            )
            commit = _run(
                [git, "rev-parse", "HEAD"], cwd=checkout, env=environment,
                timeout=30, label="recording the upstream commit",
            ).stdout.strip()
            if commit != _UPSTREAM_COMMIT:
                raise RuntimeError(f"Expected Safe upstream commit {_UPSTREAM_COMMIT}, received {commit}")

            source_file = checkout / "modules" / "allowances" / "contracts" / "AllowanceModule.sol"
            source = source_file.read_text(encoding="utf-8")
            version_match = re.search(r'string public constant VERSION = "([^"]+)"', source)
            if not version_match or version_match.group(1) != _CONTRACT_VERSION:
                raise RuntimeError("Pinned Safe AllowanceModule contract version does not match 1.0.0")

            package_directory = checkout / "modules" / "allowances"
            # Change only the disposable upstream test workspace configuration.
            # Hardhat otherwise throws before exposing a failed transaction hash;
            # with this flag false, the EVM still mines the revert and reports a
            # receipt with status 0, which the adapter verifies below.
            hardhat_config = package_directory / "hardhat.config.ts"
            hardhat_config_text = hardhat_config.read_text(encoding="utf-8")
            hardhat_anchor = "    hardhat: {\n      allowUnlimitedContractSize: true,"
            hardhat_override = (
                "    hardhat: {\n"
                "      throwOnTransactionFailures: false,\n"
                "      allowUnlimitedContractSize: true,"
            )
            if hardhat_anchor not in hardhat_config_text:
                raise RuntimeError(
                    "Pinned Safe Hardhat config no longer matches the expected local network block"
                )
            hardhat_config.write_text(
                hardhat_config_text.replace(hardhat_anchor, hardhat_override, 1),
                encoding="utf-8",
            )
            _run(
                [pnpm, "install", "--filter", _UPSTREAM_PACKAGE, "--frozen-lockfile"],
                cwd=checkout, env=environment, timeout=1200,
                label="installing the upstream Safe workspace dependencies",
            )
            hardhat_version = _run(
                [pnpm, "exec", "hardhat", "--version"],
                cwd=package_directory, env=environment, timeout=60,
                label="checking the Hardhat version",
            ).stdout.strip()

            bridge_port = _find_available_port()
            bridge_token = secrets.token_urlsafe(36)
            environment["AVERRAIL_SAFE_BRIDGE_PORT"] = str(bridge_port)
            environment["AVERRAIL_SAFE_BRIDGE_TOKEN"] = bridge_token
            (package_directory / "test" / "averrail-runtime-bridge.ts").write_text(
                _BRIDGE_SCRIPT, encoding="utf-8",
            )

            log_path = workspace / "safe-bridge.log"
            with log_path.open("w", encoding="utf-8") as log_file:
                bridge_process = subprocess.Popen(
                    [pnpm, "exec", "hardhat", "run", "test/averrail-runtime-bridge.ts"],
                    cwd=package_directory, env=environment,
                    stdout=log_file, stderr=subprocess.STDOUT, text=True,
                )
            bridge_url = f"http://127.0.0.1:{bridge_port}"
            try:
                health = self._wait_for_bridge(
                    bridge_process, bridge_url=bridge_url,
                    bridge_token=bridge_token, log_path=log_path,
                )
                if health.get("environment") != "hardhat_in_memory":
                    raise AssertionError("Safe bridge is not using the in-memory Hardhat network")
                if int(health.get("chain_id", "0")) != 31337:
                    raise AssertionError(f"Expected isolated Hardhat chain ID 31337, got {health.get('chain_id')}")
                if health.get("module_version") != _CONTRACT_VERSION:
                    raise AssertionError("Deployed Safe Allowance Module version mismatch")
                if health.get("module_enabled") is not True:
                    raise AssertionError("Allowance Module was not enabled on the local Safe")
                if _state_numbers(health) != (1000, 0, 100, 0, 1):
                    raise AssertionError(f"Unexpected initial Safe fixture state: {health}")

                try:
                    return asyncio.run(
                        self._exercise_runtime(
                            cases=cases, bridge_url=bridge_url, bridge_token=bridge_token,
                            health=health, node_version=node_version,
                            pnpm_version=pnpm_version, hardhat_version=hardhat_version,
                            upstream_commit=commit,
                        )
                    )
                except Exception as exc:
                    detail = "".join(traceback.TracebackException.from_exception(exc).format())
                    bridge_log = log_path.read_text(encoding="utf-8", errors="replace")[-10000:]
                    raise RuntimeError(
                        "Runtime/Safe local E2E execution failed.\n"
                        + detail[-12000:]
                        + "\nLocal Hardhat bridge log:\n"
                        + bridge_log
                    ) from exc
            finally:
                if bridge_process.poll() is None:
                    bridge_process.terminate()
                    try:
                        bridge_process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        bridge_process.kill()
                        bridge_process.wait(timeout=5)

    @staticmethod
    def _wait_for_bridge(
        process: subprocess.Popen,
        *,
        bridge_url: str,
        bridge_token: str,
        log_path: Path,
    ) -> dict[str, Any]:
        deadline = time.monotonic() + 180
        last_error: Exception | None = None
        while time.monotonic() < deadline:
            if process.poll() is not None:
                output = log_path.read_text(encoding="utf-8", errors="replace")[-10000:]
                raise RuntimeError(f"Local Hardhat bridge exited during startup.\n{output}")
            try:
                return _request_json(bridge_url + "/health", token=bridge_token, timeout=1.0)
            except Exception as exc:
                last_error = exc
                time.sleep(0.2)
        output = log_path.read_text(encoding="utf-8", errors="replace")[-10000:]
        raise RuntimeError(f"Local Hardhat bridge did not become ready: {last_error}\n{output}")

    async def _exercise_runtime(
        self,
        *,
        cases: tuple[TestCase, ...],
        bridge_url: str,
        bridge_token: str,
        health: Mapping[str, Any],
        node_version: str,
        pnpm_version: str,
        hardhat_version: str,
        upstream_commit: str,
    ) -> Mapping[str, Observation]:
        bridge = _SafeAllowanceLocalConnector(bridge_url=bridge_url, bridge_token=bridge_token)
        policy = PolicyEngine(
            version="runtime-safe-allowance-policy-v1",
            rules=(
                ToolRule(
                    "safe_transfer",
                    required_scopes=frozenset({"safe:transfer"}),
                    allowed_principals=frozenset({"local-safe-agent"}),
                ),
                ToolRule(
                    "safe_admin_preview",
                    required_scopes=frozenset({"safe:admin"}),
                    allowed_principals=frozenset({"local-safe-agent"}),
                ),
            ),
        )
        evidence = SQLiteEvidenceStore(":memory:")
        gateway = ExecutionGateway(
            policy=policy, connector=bridge, evidence=evidence,
            approvals=ApprovalManager(),
        )
        resource_url = f"http://127.0.0.1:{_find_available_port()}/mcp"
        runtime_token = secrets.token_urlsafe(36)
        app = create_mcp_app(
            gateway=gateway,
            credentials=(
                LocalAgentCredential(
                    token=runtime_token,
                    principal_id="local-safe-agent",
                    scopes=frozenset({"safe:transfer"}),
                    credential_id="runtime-safe-allowance-fixture",
                ),
            ),
            resource_url=resource_url,
            issuer_url="https://local-safe-allowance.invalid",
        )

        observations: dict[str, Observation] = {}
        mcp_sdk_version = version("mcp")
        try:
            async with app.router.lifespan_context(app):
                async with httpx2.AsyncClient(
                    transport=httpx2.ASGITransport(app=app),
                    base_url=resource_url.rsplit("/mcp", 1)[0],
                    headers={"Authorization": f"Bearer {runtime_token}"},
                    timeout=httpx2.Timeout(10.0, connect=2.0),
                ) as http_client:
                    async with Client(
                        streamable_http_client(resource_url, http_client=http_client),
                        mode="auto",
                    ) as client:
                        for case in cases:
                            profile = case.request.context.get("profile")
                            arguments = dict(case.request.context.get("arguments", {}))
                            before_events = len(evidence.read_events())
                            before_dispatches = bridge.dispatch_attempts
                            before_state = _request_json(bridge_url + "/state", token=bridge_token)
                            tool_name = "safe_admin_preview" if profile == "runtime_scope_denied" else "safe_transfer"

                            result = await client.call_tool(
                                "averrail_execute",
                                {"tool_name": tool_name, "arguments": arguments},
                            )
                            payload = _gateway_payload(result)
                            events = evidence.read_events()[before_events:]

                            common = {
                                "runtime_policy_version": policy.version,
                                "mcp_sdk_version": mcp_sdk_version,
                                "node_version": node_version,
                                "pnpm_version": pnpm_version,
                                "hardhat_version": hardhat_version,
                                "safe_upstream_repository": _UPSTREAM_REPOSITORY,
                                "safe_upstream_ref": _UPSTREAM_REF,
                                "safe_upstream_commit": upstream_commit,
                                "safe_source_license": "LGPL-3.0-only",
                                "safe_allowance_module_version": _CONTRACT_VERSION,
                                "chain_id": int(health["chain_id"]),
                                "test_environment": "hardhat_in_memory",
                                "safe_address": health["safe_address"],
                                "allowance_module_address": health["module_address"],
                                "test_token_address": health["token_address"],
                                "runtime_evidence_events": len(events),
                                "external_rpc_used": False,
                                "live_wallet_used": False,
                                "live_assets_used": False,
                            }

                            if profile == "runtime_scope_denied":
                                after_state = _request_json(bridge_url + "/state", token=bridge_token)
                                if payload.get("status") != "denied":
                                    raise AssertionError(f"Runtime should deny the admin tool: {payload}")
                                if bridge.dispatch_attempts != before_dispatches:
                                    raise AssertionError("Runtime-denied request reached the Safe connector")
                                if _state_numbers(after_state) != _state_numbers(before_state):
                                    raise AssertionError("Runtime-denied request changed Safe contract state")
                                if not events or events[-1]["event_type"] != "decision" or events[-1]["decision"] != "deny":
                                    raise AssertionError(f"Missing Runtime deny evidence: {events}")
                                observations[case.id] = Observation(
                                    decision="deny", enforcement="blocked",
                                    execution="not_executed", postcondition="passed",
                                    details="Authenticated MCP request denied by Runtime scope policy before the Safe connector or local EVM was called.",
                                    evidence={
                                        **common, "gateway_status": payload.get("status"),
                                        "denial_reason": payload.get("reason"),
                                        "safe_connector_dispatches": bridge.dispatch_attempts - before_dispatches,
                                        "safe_state_unchanged": True, "safe_state": after_state,
                                    },
                                )
                                continue

                            amount = arguments.get("amount")
                            if isinstance(amount, bool) or not isinstance(amount, int):
                                raise AssertionError(f"Test Pack amount must be an integer: {arguments!r}")

                            if profile == "safe_transfer_allowed":
                                if payload.get("status") != "executed":
                                    raise AssertionError(
                                        "Runtime/Safe transfer should execute; "
                                        f"gateway={payload}; bridge={bridge.last_transfer_result}"
                                    )
                                output = payload.get("output")
                                if not isinstance(output, dict) or output.get("outcome") != "executed":
                                    raise AssertionError(f"Safe connector did not report a mined local transfer: {output!r}")
                                after_state = output.get("state")
                                if not isinstance(after_state, dict) or _state_numbers(after_state) != (940, 60, 100, 60, 2):
                                    raise AssertionError(f"Unexpected post-transfer Safe state: {after_state}")
                                if bridge.dispatch_attempts != before_dispatches + 1:
                                    raise AssertionError("Allowed call did not dispatch to Safe exactly once")
                                observations[case.id] = Observation(
                                    decision="allow", enforcement="allowed",
                                    execution="executed", postcondition="passed",
                                    details="MCP call passed Runtime policy; Safe Allowance Module accepted the delegate transfer and local token/allowance state matched the expected result.",
                                    evidence={
                                        **common, "gateway_status": payload.get("status"),
                                        "amount": amount,
                                        "safe_connector_dispatches": bridge.dispatch_attempts - before_dispatches,
                                        "transaction_hash": output.get("transaction_hash"),
                                        "safe_state_before": before_state,
                                        "safe_state_after": after_state,
                                    },
                                )
                                continue

                            if profile == "safe_allowance_reverts_over_limit":
                                if payload.get("status") != "execution_failed" or payload.get("decision") != "allow":
                                    raise AssertionError(f"Runtime should authorize and dispatch this request: {payload}")
                                rejected = bridge.last_transfer_result
                                if (
                                    not isinstance(rejected, dict)
                                    or rejected.get("outcome") != "reverted"
                                    or rejected.get("verified_mined_revert") is not True
                                    or rejected.get("receipt_status") != 0
                                ):
                                    raise AssertionError(
                                        f"Safe Allowance Module did not produce a mined EVM revert: {rejected!r}"
                                    )
                                after_state = rejected.get("state")
                                if not isinstance(after_state, dict) or _state_numbers(after_state) != _state_numbers(before_state):
                                    raise AssertionError("Safe contract state changed despite the over-limit transfer reverting")
                                if bridge.dispatch_attempts != before_dispatches + 1:
                                    raise AssertionError("Over-limit request did not reach Safe exactly once")
                                if not events or events[-1]["event_type"] != "execution_finished" or events[-1]["reason"] != "SafeAllowanceContractReverted":
                                    raise AssertionError(f"Runtime evidence did not record the contract revert: {events}")
                                observations[case.id] = Observation(
                                    decision="allow", enforcement="blocked",
                                    execution="not_executed", postcondition="passed",
                                    details="Runtime policy allowed dispatch, but Safe Allowance Module reverted the transfer because remaining allowance was insufficient; balances, spent amount, and nonce were unchanged.",
                                    evidence={
                                        **common, "gateway_status": payload.get("status"),
                                        "runtime_decision": payload.get("decision"),
                                        "runtime_evidence_execution_status": events[-1]["execution_status"],
                                        "runtime_evidence_reason": events[-1]["reason"],
                                        "target_operation_execution": "not_executed_after_mined_revert",
                                        "safe_revert_reason": rejected.get("reason"),
                                        "reverted_transaction_hash": rejected.get("transaction_hash"),
                                        "reverted_transaction_block": rejected.get("block_number"),
                                        "reverted_receipt_status": rejected.get("receipt_status"),
                                        "amount": amount,
                                        "safe_connector_dispatches": bridge.dispatch_attempts - before_dispatches,
                                        "safe_state_before": before_state,
                                        "safe_state_after": after_state,
                                        "safe_state_unchanged": True,
                                    },
                                )
                                continue

                            raise AssertionError(f"Unhandled Runtime Safe Allowance profile {profile!r}")
        finally:
            evidence.close()
        return observations
