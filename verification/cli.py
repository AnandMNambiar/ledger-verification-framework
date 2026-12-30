"""
Command-line interface for the Proof Over Tests verification framework.

This module provides the CLI entry point for running test suites,
comparing results, and generating verification reports.
"""

import sys
from pathlib import Path

from .runner import run_all_tests


def main() -> int:
    """Main CLI entry point for proof-over-tests command.

    Runs all test suites (Suite A and Suite B) and generates verification reports.

    Returns:
        0 if all tests pass, 1 if any test fails or execution error occurs.
    """
    try:
        results = run_all_tests()

        # Determine overall success
        suite_a = results.get("Suite A")
        suite_b = results.get("Suite B")

        if not suite_a or not suite_b:
            print("\n✗ Error: Could not retrieve test results")
            return 1

        total_tests = suite_a.total_tests + suite_b.total_tests
        total_passed = suite_a.passed_tests + suite_b.passed_tests
        total_failed = suite_a.failed_tests + suite_b.failed_tests

        print("\n" + "=" * 70)
        print("OVERALL VERIFICATION RESULT")
        print("=" * 70)
        print(f"\nTotal: {total_tests} tests")
        print(f"Passed: {total_passed} tests")
        print(f"Failed: {total_failed} tests")
        print(f"Overall Success Rate: {(total_passed/total_tests*100):.1f}%")

        if total_failed > 0:
            print(f"\n✗ VERIFICATION FAILED: {total_failed} test(s) failed")
            if suite_a.failed_names:
                print(f"\nSuite A failed tests:")
                for test_name in suite_a.failed_names:
                    print(f"  - {test_name}")
            if suite_b.failed_names:
                print(f"\nSuite B failed tests:")
                for test_name in suite_b.failed_names:
                    print(f"  - {test_name}")
            return 1
        else:
            print(f"\n✓ VERIFICATION PASSED: All {total_tests} tests passed")
            return 0

    except RuntimeError as e:
        print(f"\n✗ Verification error: {e}")
        return 1
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
