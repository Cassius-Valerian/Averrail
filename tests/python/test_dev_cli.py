from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import unittest

MODULE_PATH = Path(__file__).resolve().parents[2] / "scripts" / "averrail_dev.py"
SPEC = importlib.util.spec_from_file_location("averrail_dev", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
averrail_dev = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = averrail_dev
SPEC.loader.exec_module(averrail_dev)


class DeveloperEntrypointTests(unittest.TestCase):
    def test_default_test_suite_is_core(self) -> None:
        args = averrail_dev.build_parser().parse_args(["test"])
        self.assertEqual(args.command, "test")
        self.assertEqual(args.suite, "core")

    def test_all_suite_covers_every_component(self) -> None:
        args = averrail_dev.build_parser().parse_args(["test", "--suite", "all"])
        self.assertEqual(args.suite, "all")
        self.assertEqual(
            averrail_dev.SUITES,
            ("core", "runtime", "runtime-safe", "a2a", "mcp", "metamask", "safe"),
        )

    def test_pythonpath_is_rooted_at_repository_and_preserves_existing_value(self) -> None:
        original = averrail_dev.os.environ.get("PYTHONPATH")
        try:
            averrail_dev.os.environ["PYTHONPATH"] = "existing-entry"
            entries = averrail_dev.build_pythonpath("sdk", "runtime").split(averrail_dev.os.pathsep)
            self.assertEqual(entries[0], str(averrail_dev.ROOT / "sdk"))
            self.assertEqual(entries[1], str(averrail_dev.ROOT / "runtime"))
            self.assertEqual(entries[2], "existing-entry")
        finally:
            if original is None:
                averrail_dev.os.environ.pop("PYTHONPATH", None)
            else:
                averrail_dev.os.environ["PYTHONPATH"] = original

    def test_core_plan_contains_local_dependency_free_test_commands(self) -> None:
        plan = averrail_dev.build_suite_plan("core")
        commands = [item.command for item in plan if item.command is not None]
        self.assertTrue(commands)
        self.assertTrue(all(command[0] == averrail_dev.PYTHON for command in commands))
        self.assertTrue(any("tests/community" in command for command in commands))
        self.assertTrue(any(item.command is None for item in plan))
        self.assertIn("Validate every bundled Test Pack", [item.label for item in plan])


    def test_runtime_and_mcp_require_httpx2_from_mcp_v2(self) -> None:
        original = averrail_dev.module_available
        try:
            averrail_dev.module_available = lambda name: name in {"mcp", "httpx2"}
            self.assertEqual(averrail_dev.check_prerequisites("runtime"), [])
            self.assertEqual(averrail_dev.check_prerequisites("mcp"), [])

            averrail_dev.module_available = lambda name: name in {"mcp", "httpx"}
            self.assertIn(
                "httpx2 is missing",
                " ".join(averrail_dev.check_prerequisites("runtime")),
            )

            averrail_dev.module_available = lambda name: name in {"a2a", "httpx"}
            self.assertEqual(averrail_dev.check_prerequisites("a2a"), [])
        finally:
            averrail_dev.module_available = original

    def test_safe_toolchain_version_parser(self) -> None:
        self.assertEqual(averrail_dev.major_version("v22.12.0"), 22)
        self.assertEqual(averrail_dev.major_version("9.15.2"), 9)
        self.assertIsNone(averrail_dev.major_version(None))

    def test_each_integration_has_an_explicit_plan(self) -> None:
        for suite in ("runtime", "runtime-safe", "a2a", "mcp", "metamask", "safe"):
            with self.subTest(suite=suite):
                self.assertTrue(averrail_dev.build_suite_plan(suite))

    def test_runtime_safe_suite_runs_the_ordered_local_evm_test_pack(self) -> None:
        plan = averrail_dev.build_suite_plan("runtime-safe")
        commands = [" ".join(item.command) for item in plan if item.command is not None]
        self.assertEqual(len(commands), 1)
        self.assertIn("integrations/runtime_safe_allowance/test-pack.json", commands[0])
        self.assertIn("RuntimeSafeAllowanceAdapter", commands[0])

    def test_runtime_safe_prerequisites_check_node_and_pnpm(self) -> None:
        original_which = averrail_dev.shutil.which
        original_version = averrail_dev.command_output
        original_module = averrail_dev.module_available
        try:
            averrail_dev.module_available = lambda name: name in {"mcp", "httpx2"}
            averrail_dev.shutil.which = lambda name: "/usr/bin/" + name if name in {"git", "node", "pnpm"} else None
            averrail_dev.command_output = lambda name: {
                "node": "v22.12.0",
                "pnpm": "9.15.4",
            }.get(name)
            self.assertEqual(averrail_dev.check_prerequisites("runtime-safe"), [])
            averrail_dev.command_output = lambda name: {
                "node": "v20.19.0",
                "pnpm": "8.15.0",
            }.get(name)
            errors = " ".join(averrail_dev.check_prerequisites("runtime-safe"))
            self.assertIn("requires Node.js 22", errors)
            self.assertIn("requires pnpm 9", errors)
        finally:
            averrail_dev.shutil.which = original_which
            averrail_dev.command_output = original_version
            averrail_dev.module_available = original_module

    def test_runtime_suite_runs_the_erc7715_bridge_foundation_pack(self) -> None:
        plan = averrail_dev.build_suite_plan("runtime")
        commands = [" ".join(item.command) for item in plan if item.command is not None]
        self.assertTrue(
            any(
                "integrations/runtime_erc7715/test-pack.json" in command
                and "RuntimeERC7715BridgeConformanceAdapter" in command
                for command in commands
            )
        )

    def test_unknown_suite_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            averrail_dev.build_suite_plan("unknown")


if __name__ == "__main__":
    unittest.main()
