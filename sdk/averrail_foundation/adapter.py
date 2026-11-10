"""Adapter contracts for AVERRAIL Foundation."""

from __future__ import annotations

from typing import Mapping, Protocol, runtime_checkable

from .models import AdapterDescriptor, Observation, TestCase


@runtime_checkable
class Adapter(Protocol):
    """Connect portable test cases to one real permission boundary."""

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


@runtime_checkable
class BatchAdapter(Protocol):
    """Optional adapter contract for targets with efficient pack-level runs.

    Implement this alongside Adapter when setup/teardown or process startup is
    expensive. The returned mapping must contain exactly one Observation for
    every input case ID. The shared runner still evaluates each case separately.
    """

    def describe(self) -> AdapterDescriptor:
        """Return stable adapter identity and supported target information."""
        ...

    def execute_many(
        self,
        cases: tuple[TestCase, ...],
    ) -> Mapping[str, Observation]:
        """Execute a group of cases and map observations by case ID."""
        ...
