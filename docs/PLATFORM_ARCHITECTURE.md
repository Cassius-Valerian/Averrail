# AVERRAIL Platform Architecture

**Draft v0.1 · 9 November 2026**

## Product thesis

AVERRAIL should not stop at a one-off agent diagnostic tool. The long-term product is a trust and coordination foundation on which developers and independent builders can create, publish, test, and eventually monetize agent capabilities.

The entry point is a practical promise:

> Before an agent is trusted with a task, make its identity, authority, boundaries, and evidence inspectable.

AVERRAIL is not proposing to replace agent runtimes, wallets, MCP, or established agent-to-agent transport standards. It aims to provide the portable trust layer around them.

## Four product surfaces

| Surface | User value | Initial status |
|---|---|---|
| **Check** | Inspect an agent's declared capabilities and permissions; run reproducible conformance tests; review execution evidence | Existing AVR-001 is the first narrow test kit |
| **Build** | SDK, schemas, validators, adapters, and extension points so third parties can build their own checks and tools | Start with a versioned task manifest and local validator |
| **Protocol** | Portable identity references, scoped authorization, delegation context, task lifecycle, and verifiable evidence for agent-to-agent work | Draft contract only; no network protocol implementation yet |
| **Exchange** | Discover agents and extensions, request work, compare evidence, and coordinate paid or unpaid tasks | Later stage; no payments or marketplace custody in MVP |

These are product surfaces, not four separate products. They share one Trust Core.

## Shared Trust Core

The Trust Core has six concepts:

1. **Identity** — who is requesting or providing a capability; identifiers are references, not proof by themselves.
2. **Capability** — what an agent or extension claims it can do, with a version and machine-readable input/output contract.
3. **Permission** — what a specific task authorizes, including tools, resources, limits, and expiry.
4. **Delegation** — whether authority was passed from another actor, with a traceable parent reference and bounded scope.
5. **Evidence** — what was actually checked or executed, which version was tested, and what the result does and does not prove.
6. **Reputation** — later, an evidence-backed history of task outcomes and independent checks; never a score based only on self-asserted claims.

A trust decision should be explainable. A single green “safe” badge is not an acceptable substitute for showing the exact checks, policy scope, test conditions, and limitations.

## First buildable foundation: Task Manifest v0.1

The first shared contract is a JSON task manifest. It describes a proposed agent-to-agent task without executing it.

It includes:
- protocol and task identifiers;
- creation and expiry timestamps;
- requester and provider identity references;
- a versioned capability name;
- a typed input payload;
- explicit permission scope;
- optional delegation context;
- required evidence categories.

The manifest is declarative data. It is not executable code, a transaction, proof of identity, or proof that the provider is trustworthy.

The first implementation is deliberately local:
- validate the manifest against a strict schema;
- reject unknown fields and malformed or expired scopes;
- produce a deterministic validation result;
- add unit tests and examples;
- keep the validator dependency-free.

See:
- [Task Manifest schema](../protocol/v0.1/task-manifest.schema.json)
- [Example manifest](../examples/task-manifest.v0.1.json)
- [Local validator](../scripts/validate_task_manifest.py)

## How the ecosystem can grow

### 1. Independent extensions

Third parties should be able to publish:
- new conformance test packs;
- capability adapters;
- policy templates;
- evidence exporters;
- monitoring and debugging tools;
- domain-specific agent connectors.

An extension must declare its version, supported interfaces, permissions it needs, and evidence it produces. AVERRAIL should validate extension metadata and compatibility before presenting it as verified.

### 2. Agent-to-agent task coordination

The long-term flow is:

1. A requester describes a task and selects a capability.
2. The requester creates a bounded task manifest.
3. A provider reviews the task and explicitly accepts or declines.
4. The provider executes within the accepted scope.
5. The provider returns structured evidence and a result.
6. The requester verifies the evidence and records the outcome.

Transport can be supplied by existing A2A-compatible infrastructure or adapters. AVERRAIL's contribution is the shared trust contract: identity references, permissions, delegation, lifecycle, and evidence.

### 3. Exchange and monetization

Only after task manifests, permission checks, and evidence are reliable should AVERRAIL add discovery and an exchange.

Potential models include paid task fulfilment, paid extensions, hosted team workspaces, and enterprise policy tooling. These are hypotheses, not current features. The early project should not introduce custody, escrow, token issuance, or payment handling.

## MVP boundaries

**Build now**
- AVR-001 reproducibility and scenario validation.
- Task Manifest v0.1 schema.
- Local manifest validator and tests.
- Clear result semantics and extension contract documentation.

**Do not build yet**
- Agent discovery network.
- Hosted execution or cloud runtime.
- Payment rails, escrow, or token systems.
- Universal agent identity or reputation scoring.
- Automatic delegation of real-world or financial actions.
- A new transport protocol competing with existing standards.

## Design rules

- **Local-first:** the core validator must run without a hosted service or paid API.
- **Least authority:** each task receives only the scope it needs, for a limited time.
- **Explicit consent:** providers accept tasks; manifests do not silently authorize execution.
- **Evidence over claims:** distinguish declared capability from tested behavior and observed outcomes.
- **Version everything:** schemas, extensions, test packs, and reports have explicit versions.
- **Fail closed:** invalid, ambiguous, expired, or over-broad manifests are rejected.
- **Composable:** third parties can build extensions without needing permission to change the core.
- **Interoperable:** integrate with existing agent communication standards rather than inventing a transport layer prematurely.

## Success criteria

The first meaningful success is not marketplace traffic. It is an independent developer being able to:
1. clone AVERRAIL;
2. validate the example task manifest locally;
3. modify the manifest and see invalid permissions rejected;
4. run AVR-001 and inspect its evidence report;
5. build a small extension using documented interfaces.

That is the minimum proof that AVERRAIL is becoming a usable foundation rather than only a concept.
