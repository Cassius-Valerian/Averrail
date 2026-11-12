from __future__ import annotations

import contextlib
import importlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from averrail_foundation.cli import main


PACK = {
    "schema_version": "averrail.test-pack.v0.1",
    "id": "example.cli-pack",
    "version": "0.1.0",
    "title": "CLI test pack",
    "target_kind": "example.authorization-boundary",
    "adapter_id": "example.cli-adapter",
    "cases": [
        {
            "id": "allow-read",
            "description": "Allow an authorized read.",
            "request": {
                "principal": "agent-a",
                "action": "read",
                "resource": "records",
                "context": {},
            },
            "expected": {"decision": "allow", "enforcement": "allowed"},
        }
    ],
}


class FoundationCliTests(unittest.TestCase):
    def test_init_creates_declarative_test_pack(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "packs" / "example.json"
            with contextlib.redirect_stdout(io.StringIO()):
                code = main([
                    "init",
                    "--id", "example.cli-pack",
                    "--title", "CLI test pack",
                    "--target-kind", "example.authorization-boundary",
                    "--adapter-id", "example.cli-adapter",
                    "--output", str(output),
                ])
            self.assertEqual(code, 0)
            data = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(data["id"], "example.cli-pack")
            self.assertEqual(len(data["cases"]), 2)

    def test_adapter_init_creates_non_executable_scaffold(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "adapter.py"
            with contextlib.redirect_stdout(io.StringIO()):
                code = main([
                    "adapter-init",
                    "--id", "example.cli-adapter",
                    "--target-kind", "example.authorization-boundary",
                    "--class-name", "ExampleAdapter",
                    "--output", str(output),
                ])
            self.assertEqual(code, 0)
            source = output.read_text(encoding="utf-8")
            self.assertIn("class ExampleAdapter", source)
            self.assertIn("NotImplementedError", source)

    def test_run_loads_only_explicit_adapter_and_writes_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pack_path = root / "pack.json"
            pack_path.write_text(json.dumps(PACK), encoding="utf-8")

            module_path = root / "local_adapter.py"
            module_path.write_text(
                """
from averrail_foundation import AdapterDescriptor, Observation

class LocalAdapter:
    def describe(self):
        return AdapterDescriptor(
            id="example.cli-adapter",
            version="0.1.0",
            target_kind="example.authorization-boundary",
            display_name="Local adapter",
            description="A test-only local adapter.",
        )

    def execute(self, case):
        return Observation(
            decision="allow",
            enforcement="allowed",
            details="Observed by CLI test.",
        )
""",
                encoding="utf-8",
            )
            report_path = root / "reports" / "run.json"
            sys.path.insert(0, directory)
            importlib.invalidate_caches()
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    code = main([
                        "run",
                        str(pack_path),
                        "--adapter", "local_adapter:LocalAdapter",
                        "--output", str(report_path),
                    ])
            finally:
                sys.path.remove(directory)
                sys.modules.pop("local_adapter", None)
                importlib.invalidate_caches()

            self.assertEqual(code, 0)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["passed"], 1)
            self.assertEqual(report["summary"]["failed"], 0)
            self.assertEqual(report["pack"]["id"], "example.cli-pack")

    def test_adapter_init_refuses_to_overwrite_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "adapter.py"
            output.write_text("# keep me\n", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                code = main([
                    "adapter-init",
                    "--id", "example.adapter",
                    "--target-kind", "example.target",
                    "--output", str(output),
                ])
            self.assertEqual(code, 2)
            self.assertEqual(output.read_text(encoding="utf-8"), "# keep me\n")


if __name__ == "__main__":
    unittest.main()
