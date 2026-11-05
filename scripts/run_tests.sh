#!/usr/bin/env bash
# ==============================================================================
# Tanit-Sense Comprehensive Local Test Runner
# ==============================================================================
set -euo pipefail

echo "============================================="
echo "Running Tanit-Sense Quality & Test Suite"
echo "============================================="

echo "[1/4] Running Ruff linter..."
ruff check .

echo "[2/4] Checking code formatting..."
ruff format --check .

echo "[3/4] Running Mypy type checks..."
mypy src

echo "[4/4] Executing Pytest test suite with coverage..."
pytest --cov=src/tanit_sense --cov-report=term-missing tests/

echo "============================================="
echo "All quality gates PASSED successfully!"
echo "============================================="
