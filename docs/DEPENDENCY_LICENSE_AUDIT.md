# AVERRAIL dependency and license audit

**Audit snapshot:** 25 November 2026  
**Scope:** direct Python dependencies, resolved Python CI environment, Safe Allowance Module's temporary Node workspace, upstream source test targets, and GitHub Actions used by CI.

This is an engineering inventory, not legal advice or a substitute for counsel's review of a distribution. A license label from package metadata is a discovery signal; release obligations must be checked against the actual license text and the way a dependency is used.

## Direct Python dependencies

| Component | Declared dependency | Pinned / selected by the current CI snapshot | Published license metadata | Use |
|---|---|---:|---|---|
| Runtime | `mcp==2.3.0` | 2.3.0 | MIT | Runtime MCP server and client |
| Runtime | `httpx2>=2.10.0` | 2.16.2 | BSD-3-Clause | HTTPX-compatible transport used by MCP 2.x |
| Runtime | `uvicorn>=0.30,<1.0` | 0.54.0 | BSD-3-Clause | Local ASGI server |
| A2A adapter | `a2a-sdk[http-server]==1.3.0` | 1.3.0 | Apache-2.0 | Local A2A receiver fixture |
| A2A adapter | `httpx>=0.28,<1` | 0.28.1 | BSD-3-Clause | Local HTTP test transport |

The selected version set above was resolved by the passing Ubuntu / CPython 3.12.16 GitHub Actions run on 25 November 2026. See `requirements/ci-python312.constraints.txt` for exact constraints used in the CI verification job. Those constraints are a platform-specific version snapshot, not a hash-locked, cross-platform release lockfile.

A newer A2A SDK patch release (1.3.1) was already available during this audit. AVERRAIL remains on the tested 1.3.0 pin until 1.3.1 is deliberately updated and the adapter suite passes against it.

## Upstream test sources

| Upstream | Pinned source | License metadata | How AVERRAIL uses it |
|---|---|---|---|
| MetaMask Delegation Framework | tag `v1.3.0`, commit `bfbdf9795a976833ed2fa000baf42fbb83958b03` | Dual-licensed under MIT and Apache-2.0 (upstream license files) | Cloned temporarily by AVR-001; local Foundry conformance tests run against `AllowedTargetsEnforcer`. Upstream Solidity source is not copied into the AVERRAIL repository. |
| Safe Modules / Allowance Module | tag `allowances/v1.0.0`, commit `c95f03900bff99be090dadb9de1c74b162365485` | LGPL-3.0-only (upstream root and module package metadata) | Cloned temporarily and used to run selected Hardhat regression tests on a disposable local EVM. Upstream contracts are not copied into AVERRAIL. |

The Safe Allowance Module package and workspace both declare `LGPL-3.0-only`. This is a material copyleft license and must remain clearly attributed. The current integration tests execute the upstream package from a temporary checkout; AVERRAIL does not vendor or redistribute that source. Revisit this analysis if upstream code is copied, modified, linked into a distributed binary, or otherwise redistributed.

## CI actions and tools

GitHub Actions dependencies in the repository workflows are pinned to immutable commit SHAs. The main preview gate also uses:
- Gitleaks 8.30.1, downloaded from its upstream release and checked against a recorded SHA-256 before execution;
- Foundry toolchain action at a fixed commit and Foundry v1.9.0;
- Node.js 22 and pnpm 9.15.4 for the Safe test workspace;
- Python 3.12 for the Python test and Runtime suites.

The action source licenses and exact commit references should be retained with this audit snapshot. Pinning prevents a tag from silently moving, but does not prove an action's code is safe.

## Automated checks added

The Preview Release Gate now:
1. constrains the resolved Python 3.12 CI dependency set to the versions recorded in the passing CI run;
2. runs `pip check` to detect incompatible installed requirements;
3. runs `pip-audit` against the installed Python dependency environment and fails the gate on known vulnerabilities or dependency collection errors;
4. exports a machine-readable Python license inventory using `pip-licenses`;
5. exports the full resolved Python package list;
6. clones the pinned Safe Allowance Module upstream workspace, installs it with its frozen pnpm lockfile, and inventories all installed Node package licenses from package metadata.

The current audit job installs `pip-audit==2.9.0` and `pip-licenses==5.0.0` as CI audit tools. Their versions are explicit so a later tool release cannot silently change the audit behavior.

The complete license inventories and audit reports are uploaded as workflow evidence. A package whose license metadata is blank or unknown must be manually reviewed; the inventory is not an automatic legal approval.

## Findings and follow-up

- The direct Python packages reviewed above publish permissive licenses (MIT, BSD-3-Clause, or Apache-2.0).
- Safe's upstream Allowance Module is LGPL-3.0-only and is handled as a temporary test dependency, not bundled AVERRAIL source.
- The current Python requirements declare bounded ranges for selected packages. The CI constraints snapshot now makes the tested Python 3.12 CI resolution explicit, but it is not yet a complete hash-locked multi-platform dependency solution.
- The dependency security audit is performed at CI time against advisory data. A passing audit means no matching known advisory was returned at that time; it is not proof that dependencies are vulnerability-free.
- Transitive licenses and security advisories can change. Review the generated artifact on every release candidate and when changing an upstream tag or dependency.
- Any unknown license, non-SPDX expression, or non-permissive license in a generated inventory requires maintainer review before public distribution.

## References

- [MCP 2.3.0 on PyPI](https://pypi.org/project/mcp/2.3.0/)
- [httpx2 2.10.0 on PyPI](https://pypi.org/project/httpx2/2.10.0/)
- [Uvicorn on PyPI](https://pypi.org/project/uvicorn/)
- [A2A SDK 1.3.0 on PyPI](https://pypi.org/project/a2a-sdk/1.3.0/)
- [HTTPX on PyPI](https://pypi.org/project/httpx/)
- [Safe Modules source and license](https://github.com/safe-fndn/safe-modules)
- [Safe Allowance Module 1.0.0 release](https://github.com/safe-fndn/safe-modules/releases/tag/allowances/v1.0.0)
- [MetaMask Delegation Framework 1.3.0 release](https://github.com/MetaMask/delegation-framework/releases/tag/v1.3.0)
- [pip-audit documentation](https://github.com/pypa/pip-audit)
- [pip-licenses documentation](https://pypi.org/project/pip-licenses/5.5.5/)
