#!/usr/bin/env bash
set -Eeuo pipefail

# AVERRAIL AVR-001: run conformance tests against the pinned upstream source.
ROOT_DIR="$(cd -- "$(dirname -- "$0")/.." && pwd)"
UPSTREAM_REPO="https://github.com/MetaMask/delegation-framework.git"
UPSTREAM_REF="v1.3.0"
if [[ -n "${AVERRAIL_UPSTREAM_REF-}" ]]; then UPSTREAM_REF="$AVERRAIL_UPSTREAM_REF"; fi
TEST_FILE="AVERRAILAllowedTargetsEnforcer.t.sol"
REPORT_DIR="$ROOT_DIR/reports"
if [[ -n "${AVERRAIL_REPORT_DIR-}" ]]; then
  REPORT_DIR="$AVERRAIL_REPORT_DIR"
  if [[ "$REPORT_DIR" != /* ]]; then
    REPORT_DIR="$ROOT_DIR/$REPORT_DIR"
  fi
fi
JUNIT_REPORT="$REPORT_DIR/avr-001.junit.xml"
JSON_REPORT="$REPORT_DIR/avr-001-run.json"

for command_name in git forge python3; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    printf "AVERRAIL: required command not found: %s\n" "$command_name" >&2
    case "$command_name" in
      forge) printf "Install Foundry from https://getfoundry.sh/ and ensure forge is on PATH.\n" >&2 ;;
      git) printf "Install Git and try again.\n" >&2 ;;
      python3) printf "Install Python 3; it is used only to write report metadata.\n" >&2 ;;
    esac
    exit 1
  fi
done

SOURCE_TEST="$ROOT_DIR/tests/avr-001/$TEST_FILE"
if [[ ! -f "$SOURCE_TEST" ]]; then
  printf "AVERRAIL: test file not found: %s\n" "$SOURCE_TEST" >&2
  exit 1
fi

mkdir -p "$REPORT_DIR"
WORK_DIR="$(mktemp -d /tmp/averrail-avr-001.XXXXXX)"
cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT
UPSTREAM_DIR="$WORK_DIR/delegation-framework"

printf "\nAVERRAIL AVR-001 — AllowedTargetsEnforcer conformance\n"
printf "Upstream: %s @ %s\n" "$UPSTREAM_REPO" "$UPSTREAM_REF"
printf "Mode: local Foundry EVM; no wallet connection or transaction broadcast\n\n"

git clone --quiet --depth 1 --branch "$UPSTREAM_REF" --recurse-submodules "$UPSTREAM_REPO" "$UPSTREAM_DIR"
UPSTREAM_COMMIT="$(git -C "$UPSTREAM_DIR" rev-parse HEAD)"
AVERRAIL_COMMIT="$(git -C "$ROOT_DIR" rev-parse HEAD 2>/dev/null || printf "unknown")"
FOUNDRY_VERSION="$(forge --version | head -n 1)"
mkdir -p "$UPSTREAM_DIR/test/averrail"
cp "$SOURCE_TEST" "$UPSTREAM_DIR/test/averrail/$TEST_FILE"

RUN_TEST_PATH="test/averrail/$TEST_FILE"
SCENARIOS_INPUT=""
SCENARIO_NAME=""
if [[ -n "${AVERRAIL_SCENARIOS_FILE-}" ]]; then
  SCENARIOS_INPUT="$AVERRAIL_SCENARIOS_FILE"
  if [[ "$SCENARIOS_INPUT" != /* ]]; then
    SCENARIOS_INPUT="$ROOT_DIR/$SCENARIOS_INPUT"
  fi
  if [[ ! -f "$SCENARIOS_INPUT" ]]; then
    printf "AVERRAIL: scenario file not found: %s\n" "$SCENARIOS_INPUT" >&2
    exit 1
  fi

  SCENARIO_NAME="$(basename -- "$SCENARIOS_INPUT")"
  SCENARIO_SNAPSHOT="$WORK_DIR/AVERRAILScenarios.json"
  cp -- "$SCENARIOS_INPUT" "$SCENARIO_SNAPSHOT"
  SCENARIOS_INPUT="$SCENARIO_SNAPSHOT"

  CUSTOM_TEST_FILE="AVERRAILCustomScenarioTest.t.sol"
  python3 "$ROOT_DIR/scripts/build_scenarios.py" \
    --input "$SCENARIOS_INPUT" \
    --output "$UPSTREAM_DIR/test/averrail/$CUSTOM_TEST_FILE"
  RUN_TEST_PATH="test/averrail/$CUSTOM_TEST_FILE"
  printf "Scenario mode: %s\n" "$SCENARIO_NAME"
fi
cd "$UPSTREAM_DIR"
RUN_STARTED_AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
TEST_EXIT_CODE=0
if forge test "$RUN_TEST_PATH" --junit -vvv > "$JUNIT_REPORT"; then
  TEST_EXIT_CODE=0
else
  TEST_EXIT_CODE=$?
fi
RUN_FINISHED_AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

if [[ ! -s "$JUNIT_REPORT" ]]; then
  printf "AVERRAIL: Foundry did not create the expected JUnit report: %s\n" "$JUNIT_REPORT" >&2
  exit 1
fi

python3 "$ROOT_DIR/scripts/write_run_report.py" \
  --junit "$JUNIT_REPORT" \
  --output "$JSON_REPORT" \
  --upstream-ref "$UPSTREAM_REF" \
  --upstream-commit "$UPSTREAM_COMMIT" \
  --averrail-commit "$AVERRAIL_COMMIT" \
  --foundry-version "$FOUNDRY_VERSION" \
  --exit-code "$TEST_EXIT_CODE" \
  --started-at "$RUN_STARTED_AT" \
  --finished-at "$RUN_FINISHED_AT" --scenario-file "$SCENARIOS_INPUT" --scenario-name "$SCENARIO_NAME"

printf "\nAVERRAIL reports:\n  JUnit: %s\n  JSON:  %s\n" "$JUNIT_REPORT" "$JSON_REPORT"
if [[ -n "$SCENARIOS_INPUT" ]]; then
  printf "  Inputs: %s/avr-001-scenarios.json\n" "$REPORT_DIR"
fi
if [[ "$TEST_EXIT_CODE" -ne 0 ]]; then exit "$TEST_EXIT_CODE"; fi
printf "\nAVERRAIL AVR-001 completed successfully.\n"
