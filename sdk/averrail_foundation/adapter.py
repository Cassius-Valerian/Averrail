"""Adapter contract.

Adapters are trusted Python implementations supplied by the developer.
AVERRAIL does not import or execute adapter code from an untrusted test pack.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import AdapterDescriptor, Observation, TestCase


@runtime_checkable
class Adapter(Protocol):
    """Connect a portable test case to one real permission boundary."""

    def describe(self) -> AdapterDescriptor:
        """Return stable adapter identity and supported target information."""
        ...

    def execute(self, case: TestCase) -> Observation:
        """Execute one case and report what happened at the real boundary.

        Implementations should use an isolated test environment and must not
        perform real-world side effects unless the test owner explicitly
        configures a safe environment for them.
        """
        ...
