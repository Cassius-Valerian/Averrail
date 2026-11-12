"""AVERRAIL Foundation SDK — experimental v0.1."""

from .adapter import Adapter, AdapterDescriptor, BatchAdapter
from .models import (
    AuthorizationRequest,
    CaseResult,
    Observation,
    RunReport,
    TestCase,
    TestPack,
)
from .packs import PackValidationError, load_pack, validate_pack
from .runner import run_pack

__all__ = [
    "Adapter",
    "AdapterDescriptor",
    "BatchAdapter",
    "AuthorizationRequest",
    "CaseResult",
    "Observation",
    "PackValidationError",
    "RunReport",
    "TestCase",
    "TestPack",
    "load_pack",
    "run_pack",
    "validate_pack",
]

__version__ = "0.1.0"
