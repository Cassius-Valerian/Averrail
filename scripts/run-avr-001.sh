#!/usr/bin/env bash
set -Eeuo pipefail

# AVERRAIL AVR-001: run conformance tests against the pinned upstream source.
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM_REPO="https://github.com/MetaMask/delegation-framework.git"
UPSTREAM_REF="${AVERRAIL_UPSTREAM_REF:-v1.3.0}"
TEST_FILE="AVERRAILAllowedTargetsEnforcer.t.sol"

for command_name in git forge; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    printf 'AVERRAIL: required command not found: %s\n' "$command_name" >&2
    if [[ "$command_name" == "forge" ]]; then
      printf 'Install Foundry from https://getfoundry.sh/ and ensure forge is on PATH.\n' >&2
    else
      printf 'Install Git and try again.\n' >&2
    fi
    exit 1
  fi
done

SOURCE_TEST="$ROOT_DIR/tests/avr-001/$TEST_FILE"
if [[ ! -f "$SOURCE_TEST" ]]; then
  printf 'AVERRAIL: test file not found: %s\n' "$SOURCE_TEST" >&2
  exit 1
fi

WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/averrail-avr-001.XXXXXX")"
cleanup() {
  rm -rf "$WORK_DIR"
}
trap cleanup EXIT

UPSTREAM_DIR="$WORK_DIR/delegation-framework"

printf '\nAVERRAIL AVR-001 — AllowedTargetsEnforcer conformance\n'
printf 'Upstream: %s @ %s\n' "$UPSTREAM_REPO" "$UPSTREAM_REF"
printf 'Mode: local Foundry EVM; no wallet connection or transaction broadcast\n\n'

git clone --quiet --depth 1 --branch "$UPSTREAM_REF" --recurse-submodules \
  "$UPSTREAM_REPO" "$UPSTREAM_DIR"

mkdir -p "$UPSTREAM_DIR/test/averrail"
cp "$SOURCE_TEST" "$UPSTREAM_DIR/test/averrail/$TEST_FILE"

cd "$UPSTREAM_DIR"
forge test --match-path "test/averrail/$TEST_FILE" -vvv

printf '\nAVERRAIL AVR-001 completed successfully.\n'
