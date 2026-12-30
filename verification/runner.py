"""
Verification runner orchestrating test execution and result collection.

This module runs Suite A and Suite B independently and collects results
for comparison and reporting.
"""

import subprocess
import json
from pathlib import Path
from typing import Dict, Any, List
from dataclasses import dataclass, asdict
from decimal import Decimal

from config.settings import (
    PROJECT_ROOT,
    AGENT_TESTS_DIR,
    PROPERTY_TESTS_DIR,
    SUITE_A_RESULTS_FILE,
    SUITE_B_RESULTS_FILE,
    REPORTS_DIR,
)


@dataclass
class TestResults:
    """Container for test execution results."""

    suite_name: str
    total_tests: int
    passed_tests: int
    failed_tests: int
    test_names: List[str]
    failed_names: List[str]
    duration_seconds: float
    success_rate: float

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


def run_suite_a() -> TestResults:
    """Run Suite A (agent-written unit tests) and collect results.

    Returns:
        TestResults object with execution metrics.
    
    Raises:
        RuntimeError: If pytest execution fails (non-zero return code).
    """
    print("\n" + "=" * 70)
    print("RUNNING SUITE A: Agent-Written Unit Tests")
    print("=" * 70)

    result = subprocess.run(
        ["python", "-m", "pytest", str(AGENT_TESTS_DIR), "-v", "--tb=short"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )

    output = result.stdout + result.stderr

    # Check for pytest execution failure (exit code != 0)
    if result.returncode != 0 and "passed" not in output:
        print(f"\n[FAILED] Suite A FAILED: pytest exited with code {result.returncode}")
        print(f"Output:\n{output}")
        raise RuntimeError(f"Suite A execution failed with return code {result.returncode}")

    # Parse results from output
    lines = output.split("\n")
    test_names = []
    failed_names = []
    passed = 0
    failed = 0
    duration_seconds = 0.0

    # Extract individual test results (look for "PASSED" and "FAILED" in verbose output)
    for line in lines:
        if " PASSED" in line:
            # Extract test name from line like: "tests/agent_tests/test_accounts.py::test_create_account PASSED"
            parts = line.split(" PASSED")[0].strip()
            if parts:
                test_names.append(parts)
            passed += 1
        elif " FAILED" in line:
            # Extract failed test name
            parts = line.split(" FAILED")[0].strip()
            if parts:
                failed_names.append(parts)
            failed += 1

    # Extract duration (look for "X.XXs" at end of summary line)
    for line in lines:
        if "passed" in line and "s" in line:
            # Look for pattern like "52 passed in 2.34s"
            import re
            match = re.search(r'(\d+\.\d+)s', line)
            if match:
                duration_seconds = float(match.group(1))
                break

    total = passed + failed
    success_rate = (passed / total * 100) if total > 0 else 0.0

    results = TestResults(
        suite_name="Suite A",
        total_tests=total,
        passed_tests=passed,
        failed_tests=failed,
        test_names=test_names,
        failed_names=failed_names,
        duration_seconds=duration_seconds,
        success_rate=success_rate,
    )

    print(f"\n[OK] Suite A Results:")
    print(f"  Total Tests: {results.total_tests}")
    print(f"  Passed: {results.passed_tests}")
    print(f"  Failed: {results.failed_tests}")
    print(f"  Duration: {results.duration_seconds:.2f}s")
    print(f"  Success Rate: {results.success_rate:.1f}%")

    return results


def run_suite_b() -> TestResults:
    """Run Suite B (property-based tests) and collect results.

    Returns:
        TestResults object with execution metrics.
    
    Raises:
        RuntimeError: If pytest execution fails (non-zero return code).
    """
    print("\n" + "=" * 70)
    print("RUNNING SUITE B: Independent Property-Based Tests")
    print("=" * 70)

    result = subprocess.run(
        ["python", "-m", "pytest", str(PROPERTY_TESTS_DIR), "-v", "--tb=short"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )

    output = result.stdout + result.stderr

    # Check for pytest execution failure (exit code != 0)
    if result.returncode != 0 and "passed" not in output:
        print(f"\n[FAILED] Suite B FAILED: pytest exited with code {result.returncode}")
        print(f"Output:\n{output}")
        raise RuntimeError(f"Suite B execution failed with return code {result.returncode}")

    # Parse results from output
    lines = output.split("\n")
    test_names = []
    failed_names = []
    passed = 0
    failed = 0
    duration_seconds = 0.0

    # Extract individual test results (look for "PASSED" and "FAILED" in verbose output)
    for line in lines:
        if " PASSED" in line:
            # Extract test name from line like: "tests/property_tests/test_invariants.py::test_rule_1_balance PASSED"
            parts = line.split(" PASSED")[0].strip()
            if parts:
                test_names.append(parts)
            passed += 1
        elif " FAILED" in line:
            # Extract failed test name
            parts = line.split(" FAILED")[0].strip()
            if parts:
                failed_names.append(parts)
            failed += 1

    # Extract duration (look for "X.XXs" at end of summary line)
    for line in lines:
        if "passed" in line and "s" in line:
            # Look for pattern like "28 passed in 1.23s"
            import re
            match = re.search(r'(\d+\.\d+)s', line)
            if match:
                duration_seconds = float(match.group(1))
                break

    total = passed + failed
    success_rate = (passed / total * 100) if total > 0 else 0.0

    results = TestResults(
        suite_name="Suite B",
        total_tests=total,
        passed_tests=passed,
        failed_tests=failed,
        test_names=test_names,
        failed_names=failed_names,
        duration_seconds=duration_seconds,
        success_rate=success_rate,
    )

    print(f"\n[OK] Suite B Results:")
    print(f"  Total Tests: {results.total_tests}")
    print(f"  Passed: {results.passed_tests}")
    print(f"  Failed: {results.failed_tests}")
    print(f"  Duration: {results.duration_seconds:.2f}s")
    print(f"  Success Rate: {results.success_rate:.1f}%")

    return results


def save_results(suite_a: TestResults, suite_b: TestResults) -> None:
    """Save test results to JSON files.

    Args:
        suite_a: Suite A results.
        suite_b: Suite B results.
    """
    # Save individual results
    with open(SUITE_A_RESULTS_FILE, "w") as f:
        json.dump(suite_a.to_dict(), f, indent=2)

    with open(SUITE_B_RESULTS_FILE, "w") as f:
        json.dump(suite_b.to_dict(), f, indent=2)

    print(f"\n[OK] Results saved to:")
    print(f"  {SUITE_A_RESULTS_FILE}")
    print(f"  {SUITE_B_RESULTS_FILE}")


def run_all_tests() -> Dict[str, TestResults]:
    """Run all test suites and return results.

    Returns:
        Dictionary mapping suite names to TestResults.
    """
    print("\n" + "=" * 70)
    print("PROOF OVER TESTS: VERIFICATION FRAMEWORK")
    print("=" * 70)

    # Run both suites
    suite_a = run_suite_a()
    suite_b = run_suite_b()

    # Save results
    save_results(suite_a, suite_b)

    # Print summary
    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY")
    print("=" * 70)
    print(f"\nSuite A (Agent-Written Tests):")
    print(f"  {suite_a.passed_tests}/{suite_a.total_tests} tests passed ({suite_a.success_rate:.1f}%)")
    print(f"\nSuite B (Property-Based Tests):")
    print(f"  {suite_b.passed_tests}/{suite_b.total_tests} tests passed ({suite_b.success_rate:.1f}%)")

    return {
        "Suite A": suite_a,
        "Suite B": suite_b,
    }


if __name__ == "__main__":
    results = run_all_tests()
