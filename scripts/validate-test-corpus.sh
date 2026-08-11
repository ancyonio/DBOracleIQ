#!/usr/bin/env bash
# Guard against the failure mode this repository shipped with: a correctly
# wired CI job that silently skipped because there was nothing to run, so a
# green badge meant "no tests" rather than "tests passed".
#
# Fails (exit 1) unless the utPLSQL corpus exists and is genuinely populated.
# Run from the repo root.
set -uo pipefail

TEST_DIR="sql/tests"
APP_DIR="sql/app"
MIN_SUITES=1
MIN_TESTS=8

fail=0

if [ ! -d "$TEST_DIR" ]; then
  echo "::error::$TEST_DIR does not exist — the utPLSQL corpus is missing."
  exit 1
fi

shopt -s nullglob
specs=("$TEST_DIR"/*.pks "$TEST_DIR"/*.sql)
bodies=("$TEST_DIR"/*.pkb)

if [ "${#specs[@]}" -eq 0 ]; then
  echo "::error::no test package specifications found under $TEST_DIR"
  exit 1
fi

# --%suite is what makes a package visible to ut.run(). A spec without one is
# dead code that will never execute.
suites=$(grep -rhoE '^\s*--%suite\b' "$TEST_DIR" | wc -l | tr -d ' ')
tests=$(grep -rhoE '^\s*--%test\b' "$TEST_DIR" | wc -l | tr -d ' ')

if [ "$suites" -lt "$MIN_SUITES" ]; then
  echo "::error::found $suites --%suite annotation(s); at least $MIN_SUITES required"
  fail=1
fi

if [ "$tests" -lt "$MIN_TESTS" ]; then
  echo "::error::found $tests --%test annotation(s); at least $MIN_TESTS required"
  fail=1
fi

# Every spec needs a body, or installation fails at run time rather than here.
for spec in "$TEST_DIR"/*.pks; do
  base="$(basename "$spec" .pks)"
  if [ ! -f "$TEST_DIR/$base.pkb" ]; then
    echo "::error file=$spec::no package body $TEST_DIR/$base.pkb for this specification"
    fail=1
  fi
done

# The corpus is worthless if there is nothing under test.
if [ ! -d "$APP_DIR" ] || [ -z "$(ls -A "$APP_DIR" 2>/dev/null)" ]; then
  echo "::error::$APP_DIR is empty — there is no application code for the tests to exercise."
  fail=1
fi

# A rewrite must be proven equivalent to what it replaces, not merely to itself.
if ! grep -rqiE 'matches_legacy|equivalen' "$TEST_DIR"; then
  echo "::warning::no equivalence test found. A refactor without a legacy-comparison"
  echo "::warning::test cannot demonstrate preserved business behaviour (AGENTS.md)."
fi

if [ "$fail" -eq 0 ]; then
  echo "OK: utPLSQL corpus present — $suites suite(s), $tests test(s), ${#bodies[@]} body/bodies."
fi
exit "$fail"
