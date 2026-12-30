"""
Metrics calculation for verification framework.

Calculates mutation detection rates, comparison statistics, and verification metrics.
"""

from dataclasses import dataclass
from typing import Dict, List, Any
from decimal import Decimal


@dataclass
class MutationMetrics:
    """Metrics for mutation testing."""

    total_mutants: int
    valid_mutants: int
    killed_by_suite_a: int
    killed_by_suite_b: int
    survived: int
    equivalent_mutants: int

    @property
    def suite_a_mutation_score(self) -> float:
        """Calculate Suite A mutation score percentage."""
        if self.valid_mutants == 0:
            return 0.0
        return (self.killed_by_suite_a / self.valid_mutants) * 100.0

    @property
    def suite_b_mutation_score(self) -> float:
        """Calculate Suite B mutation score percentage."""
        if self.valid_mutants == 0:
            return 0.0
        return (self.killed_by_suite_b / self.valid_mutants) * 100.0

    @property
    def exclusive_to_a(self) -> int:
        """Defects detected only by Suite A."""
        return self.killed_by_suite_a - self.detected_by_both

    @property
    def exclusive_to_b(self) -> int:
        """Defects detected only by Suite B."""
        return self.killed_by_suite_b - self.detected_by_both

    @property
    def detected_by_both(self) -> int:
        """Defects detected by both suites."""
        # This is an approximation - would need actual defect-level tracking
        min_kills = min(self.killed_by_suite_a, self.killed_by_suite_b)
        return max(0, min_kills)

    @property
    def missed_by_both(self) -> int:
        """Defects missed by both suites."""
        return self.valid_mutants - self.killed_by_suite_a - self.killed_by_suite_b + self.detected_by_both

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_mutants": self.total_mutants,
            "valid_mutants": self.valid_mutants,
            "equivalent_mutants": self.equivalent_mutants,
            "killed_by_suite_a": self.killed_by_suite_a,
            "killed_by_suite_b": self.killed_by_suite_b,
            "survived": self.survived,
            "suite_a_mutation_score": f"{self.suite_a_mutation_score:.1f}%",
            "suite_b_mutation_score": f"{self.suite_b_mutation_score:.1f}%",
            "exclusive_to_a": self.exclusive_to_a,
            "exclusive_to_b": self.exclusive_to_b,
            "detected_by_both": self.detected_by_both,
            "missed_by_both": self.missed_by_both,
        }


@dataclass
class VerificationMetrics:
    """Overall verification metrics."""

    suite_a_total_tests: int
    suite_a_passed: int
    suite_b_total_tests: int
    suite_b_passed: int
    mutation_metrics: MutationMetrics

    @property
    def suite_a_pass_rate(self) -> float:
        """Suite A pass rate percentage."""
        if self.suite_a_total_tests == 0:
            return 0.0
        return (self.suite_a_passed / self.suite_a_total_tests) * 100.0

    @property
    def suite_b_pass_rate(self) -> float:
        """Suite B pass rate percentage."""
        if self.suite_b_total_tests == 0:
            return 0.0
        return (self.suite_b_passed / self.suite_b_total_tests) * 100.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "unit_testing": {
                "suite_a": {
                    "total_tests": self.suite_a_total_tests,
                    "passed": self.suite_a_passed,
                    "pass_rate": f"{self.suite_a_pass_rate:.1f}%",
                },
                "suite_b": {
                    "total_tests": self.suite_b_total_tests,
                    "passed": self.suite_b_passed,
                    "pass_rate": f"{self.suite_b_pass_rate:.1f}%",
                },
            },
            "mutation_testing": self.mutation_metrics.to_dict(),
        }


def calculate_mutation_detection_rate(
    killed: int, valid_mutants: int
) -> float:
    """Calculate mutation detection rate.

    Formula: (Mutations Killed / Total Valid Mutants) × 100

    Args:
        killed: Number of mutants killed (detected).
        valid_mutants: Total number of valid mutants.

    Returns:
        Detection rate as percentage.
    """
    if valid_mutants == 0:
        return 0.0
    return (killed / valid_mutants) * 100.0


def calculate_comparative_advantage(
    suite_a_kills: int, suite_b_kills: int, total_valid: int
) -> Dict[str, Any]:
    """Calculate comparative advantage between suites.

    Args:
        suite_a_kills: Mutants killed by Suite A.
        suite_b_kills: Mutants killed by Suite B.
        total_valid: Total valid mutants.

    Returns:
        Dictionary with comparative metrics.
    """
    return {
        "suite_a_better": suite_a_kills > suite_b_kills,
        "suite_b_better": suite_b_kills > suite_a_kills,
        "difference": abs(suite_a_kills - suite_b_kills),
        "suite_a_score": calculate_mutation_detection_rate(suite_a_kills, total_valid),
        "suite_b_score": calculate_mutation_detection_rate(suite_b_kills, total_valid),
    }
