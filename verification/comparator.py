"""
Comparison engine - analyzes and compares results from Suite A and Suite B.

This module provides metrics and analysis of how the two test approaches
compare in their ability to detect defects and verify correctness.
"""

import json
from pathlib import Path
from typing import Dict, Any
from dataclasses import dataclass

from config.settings import (
    SUITE_A_RESULTS_FILE,
    SUITE_B_RESULTS_FILE,
    COMPARISON_REPORT_FILE,
)


@dataclass
class ComparisonMetrics:
    """Metrics comparing two test suites."""

    suite_a_tests: int
    suite_b_tests: int
    suite_a_pass_rate: float
    suite_b_pass_rate: float
    suite_a_mutation_kills: int = 0
    suite_b_mutation_kills: int = 0
    total_mutants: int = 0
    exclusive_to_a: int = 0
    exclusive_to_b: int = 0
    detected_by_both: int = 0
    missed_by_both: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "suite_a_tests": self.suite_a_tests,
            "suite_b_tests": self.suite_b_tests,
            "suite_a_pass_rate": self.suite_a_pass_rate,
            "suite_b_pass_rate": self.suite_b_pass_rate,
            "suite_a_mutation_kill_rate": (
                f"{self.suite_a_mutation_kills / self.total_mutants * 100:.1f}%"
                if self.total_mutants > 0
                else "N/A"
            ),
            "suite_b_mutation_kill_rate": (
                f"{self.suite_b_mutation_kills / self.total_mutants * 100:.1f}%"
                if self.total_mutants > 0
                else "N/A"
            ),
            "defects_exclusive_to_a": self.exclusive_to_a,
            "defects_exclusive_to_b": self.exclusive_to_b,
            "defects_detected_by_both": self.detected_by_both,
            "defects_missed_by_both": self.missed_by_both,
        }


def load_suite_results(results_file: Path) -> Dict[str, Any]:
    """Load test results from JSON file.

    Args:
        results_file: Path to the results JSON file.

    Returns:
        Dictionary of results, or empty dict if file doesn't exist.
    """
    if not results_file.exists():
        return {}

    with open(results_file, "r") as f:
        return json.load(f)


def compare_suites() -> ComparisonMetrics:
    """Compare Suite A and Suite B results.

    Returns:
        ComparisonMetrics with detailed comparison.
    """
    # Load results
    suite_a_data = load_suite_results(SUITE_A_RESULTS_FILE)
    suite_b_data = load_suite_results(SUITE_B_RESULTS_FILE)

    # Extract metrics
    suite_a_total = suite_a_data.get("total_tests", 0)
    suite_a_passed = suite_a_data.get("passed_tests", 0)
    suite_a_pass_rate = (
        (suite_a_passed / suite_a_total * 100) if suite_a_total > 0 else 0.0
    )

    suite_b_total = suite_b_data.get("total_tests", 0)
    suite_b_passed = suite_b_data.get("passed_tests", 0)
    suite_b_pass_rate = (
        (suite_b_passed / suite_b_total * 100) if suite_b_total > 0 else 0.0
    )

    return ComparisonMetrics(
        suite_a_tests=suite_a_total,
        suite_b_tests=suite_b_total,
        suite_a_pass_rate=suite_a_pass_rate,
        suite_b_pass_rate=suite_b_pass_rate,
    )


def save_comparison_report(metrics: ComparisonMetrics) -> None:
    """Save comparison report to JSON.

    Args:
        metrics: ComparisonMetrics object.
    """
    report = {
        "timestamp": "",
        "methodology": "Proof Over Tests: Independent Verification Framework",
        "metrics": metrics.to_dict(),
        "analysis": {
            "suite_a": {
                "name": "Agent-Written Unit Tests",
                "total_tests": metrics.suite_a_tests,
                "pass_rate": f"{metrics.suite_a_pass_rate:.1f}%",
                "approach": "Conventional pytest unit tests covering normal operations, edge cases, and error handling",
            },
            "suite_b": {
                "name": "Independent Property-Based Tests",
                "total_tests": metrics.suite_b_tests,
                "pass_rate": f"{metrics.suite_b_pass_rate:.1f}%",
                "approach": "Hypothesis-based testing verifying behavioral invariants from specification",
            },
        },
    }

    with open(COMPARISON_REPORT_FILE, "w") as f:
        json.dump(report, f, indent=2)

    print(f"✓ Comparison report saved to: {COMPARISON_REPORT_FILE}")


def print_comparison_summary(metrics: ComparisonMetrics) -> None:
    """Print a summary of the comparison.

    Args:
        metrics: ComparisonMetrics object.
    """
    print("\n" + "=" * 70)
    print("SUITE COMPARISON SUMMARY")
    print("=" * 70)

    print(f"\nSuite A (Agent-Written Unit Tests):")
    print(f"  Total Tests: {metrics.suite_a_tests}")
    print(f"  Pass Rate: {metrics.suite_a_pass_rate:.1f}%")

    print(f"\nSuite B (Property-Based Tests):")
    print(f"  Total Tests: {metrics.suite_b_tests}")
    print(f"  Pass Rate: {metrics.suite_b_pass_rate:.1f}%")

    if metrics.total_mutants > 0:
        print(f"\nMutation Testing Results:")
        print(f"  Total Mutants: {metrics.total_mutants}")
        print(
            f"  Suite A Mutation Kill Rate: {metrics.suite_a_mutation_kills}/{metrics.total_mutants} "
            f"({metrics.suite_a_mutation_kills / metrics.total_mutants * 100:.1f}%)"
        )
        print(
            f"  Suite B Mutation Kill Rate: {metrics.suite_b_mutation_kills}/{metrics.total_mutants} "
            f"({metrics.suite_b_mutation_kills / metrics.total_mutants * 100:.1f}%)"
        )

        print(f"\nDefect Detection Distribution:")
        print(f"  Detected by Suite A only: {metrics.exclusive_to_a}")
        print(f"  Detected by Suite B only: {metrics.exclusive_to_b}")
        print(f"  Detected by both suites: {metrics.detected_by_both}")
        print(f"  Missed by both suites: {metrics.missed_by_both}")


if __name__ == "__main__":
    metrics = compare_suites()
    save_comparison_report(metrics)
    print_comparison_summary(metrics)
