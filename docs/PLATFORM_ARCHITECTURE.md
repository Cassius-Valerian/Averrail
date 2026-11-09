# AVERRAIL Product Architecture

**Product and technical boundaries · Draft v0.2 · 9 November 2026**

## One-sentence definition

**AVERRAIL is a conformance-testing toolkit for permission enforcement around agent-authorized actions.**

It turns permission expectations into executable tests and produces evidence that developers can reproduce.

## The one core workflow

~~~text
Developer defines expected permission behavior
                   |
                   v
               Test pack
                   |
                   v
      Adapter connects the real target
                   |
                   v
       Runner executes controlled tests
                   |
                   v
      Report records results + provenance
~~~

The product should be built around this workflow. Do not turn each future opportunity into a separate product before the core is useful.

## Four components

### 1. Test packs

A test pack expresses expected behavior:
- actions that should be allowed;
- actions that should be rejected;
- malformed or boundary inputs;
- the assumptions and upstream versions relevant to each test.

AVR-001 is the first test pack.

### 2. Adapters

An adapter connects the common test workflow to a real permission implementation.

| Adapter | Status | Purpose |
|---|---|---|
| Local EVM / MetaMask <code>AllowedTargetsEnforcer</code> | **Implemented in AVR-001** | Test an actual Solidity permission enforcer |
| MCP tool-permission adapter | Planned | Test policies around tools exposed by an MCP server |
| A2A handoff/delegation adapter | Long-term evaluation | Test policy evidence around work delegated between agents |

A new adapter must have a real target implementation, explicit assumptions, positive and negative tests, and a reproducible environment.

### 3. Runner

The runner:
- prepares the target implementation;
- applies the test pack;
- runs the cases in a controlled environment;
- captures individual results;
- cleans up temporary resources.

The current Foundry runner operates locally and does not connect to a live wallet or broadcast transactions.

### 4. Evidence report

Each report should identify:
- AVERRAIL commit and test pack;
- upstream repository, ref, and resolved commit;
- input scenario file and digest, when applicable;
- toolchain version;
- total, passed, failed, and skipped test counts;
- per-test outcomes;
- limitations of the test.

A report describes observed test behavior. It must never silently become a broad “safe” badge.

## How AVERRAIL relates to MCP and A2A

AVERRAIL should integrate with existing standards rather than compete with them.

- **MCP** is the tool/resource interaction layer between AI applications and servers. Its HTTP authorization flow is defined by the MCP specification.
- **A2A** is the agent-to-agent communication standard, including discovery, tasks, messages, and artifacts.
- **AVERRAIL** should test permission enforcement and preserve the evidence around those integrations.

This means AVERRAIL does not need its own transport protocol, agent card format, message model, or task lifecycle. Those would duplicate established standards and make adoption harder.

## Product expansion, in the correct order

1. **Reliable test kit:** prove that developers can reproduce AVR-001 and understand its scope.
2. **Adapter interface:** make a second real permission target straightforward to add.
3. **MCP integration:** test a concrete tool-permission use case against a real local server.
4. **A2A integration:** test permission and delegation boundaries around actual task handoffs.
5. **Extensions and exchange:** only after developers publish useful adapters and there is demonstrated demand for discovery or paid services.

The extension ecosystem and exchange are long-term business hypotheses. They are not MVP deliverables.

## Non-goals for the current MVP

- A universal agent safety score.
- An agent intelligence benchmark.
- A runtime firewall for arbitrary software.
- A new A2A or MCP replacement protocol.
- Wallet custody, secret storage, or transaction broadcasting.
- Hosted agent execution.
- Token issuance, escrow, or payment handling.
- A marketplace or reputation network.

## Design rules

- **Narrow before broad:** support one target correctly before adding another.
- **Test real implementations:** mocks may help unit tests, but cannot be presented as upstream conformance.
- **Least privilege:** permission cases should make scope and limits explicit.
- **Reproducible evidence:** pin dependencies and record resolved versions.
- **Honest result semantics:** permission validation, execution, and postconditions remain separate.
- **Local-first:** the core workflow should remain usable without a paid API or hosted runtime.
- **Standards-first:** reuse MCP and A2A where they already solve communication and lifecycle problems.
- **No premature marketplace:** first prove that developers need and trust the testing layer.

## Current success criterion

A developer who has never contributed to AVERRAIL should be able to clone the repository, run AVR-001 from a clean environment, inspect the report, and explain exactly what a passing result proves—and what it does not.
