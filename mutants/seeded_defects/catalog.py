"""
Catalog of seeded defects with metadata and descriptions.

This module maintains a registry of all seeded defects for systematic testing.
"""

from dataclasses import dataclass
from typing import List


@dataclass
class DefectInfo:
    """Information about a seeded defect."""

    defect_id: str
    name: str
    description: str
    affected_rule: str
    severity: str  # low, medium, high, critical
    detection_difficulty: str  # easy, medium, hard
    expected_suite_a_detection: bool
    expected_suite_b_detection: bool


SEEDED_DEFECTS: List[DefectInfo] = [
    DefectInfo(
        defect_id="001",
        name="Incorrect Balance Calculation",
        description="Balance calculation is off by 1 (adds 1 extra unit to every balance)",
        affected_rule="Rule 1, Rule 13",
        severity="critical",
        detection_difficulty="medium",
        expected_suite_a_detection=True,
        expected_suite_b_detection=True,
    ),
    DefectInfo(
        defect_id="002",
        name="Missing Validation",
        description="Account creation validation is bypassed - allows duplicate accounts",
        affected_rule="Implicit uniqueness",
        severity="high",
        detection_difficulty="medium",
        expected_suite_a_detection=True,
        expected_suite_b_detection=False,
    ),
    DefectInfo(
        defect_id="003",
        name="Wrong Transfer Amounts",
        description="Transfer amounts are asymmetric - debits $X but credits $X+10",
        affected_rule="Rule 3, Rule 1",
        severity="critical",
        detection_difficulty="easy",
        expected_suite_a_detection=True,
        expected_suite_b_detection=True,
    ),
    DefectInfo(
        defect_id="004",
        name="No Rollback on Failure",
        description="Failed transactions don't rollback - partial state changes remain",
        affected_rule="Rule 2, Rule 8",
        severity="critical",
        detection_difficulty="hard",
        expected_suite_a_detection=True,
        expected_suite_b_detection=True,
    ),
    DefectInfo(
        defect_id="005",
        name="Allow Negative Deposits",
        description="Deposit validation is skipped - allows negative amounts",
        affected_rule="Rule 6, Rule 15",
        severity="high",
        detection_difficulty="easy",
        expected_suite_a_detection=True,
        expected_suite_b_detection=True,
    ),
    DefectInfo(
        defect_id="006",
        name="Incorrect Reversal Logic",
        description="Reversal calculation is wrong - multiplies by 2 instead of negating",
        affected_rule="Rule 9, Rule 10",
        severity="high",
        detection_difficulty="medium",
        expected_suite_a_detection=True,
        expected_suite_b_detection=True,
    ),
    DefectInfo(
        defect_id="007",
        name="Duplicate Transaction Processing",
        description="Transactions are applied twice during execution",
        affected_rule="Rule 8, Rule 13",
        severity="critical",
        detection_difficulty="medium",
        expected_suite_a_detection=True,
        expected_suite_b_detection=True,
    ),
    DefectInfo(
        defect_id="008",
        name="Precision Loss - Float Instead of Decimal",
        description="Uses float arithmetic instead of Decimal - causes rounding errors",
        affected_rule="Rule 15",
        severity="high",
        detection_difficulty="hard",
        expected_suite_a_detection=False,
        expected_suite_b_detection=True,
    ),
]


def get_defect_info(defect_id: str) -> DefectInfo:
    """Get information about a defect by ID.

    Args:
        defect_id: The defect ID (e.g., "001").

    Returns:
        DefectInfo object.

    Raises:
        ValueError: If defect not found.
    """
    for defect in SEEDED_DEFECTS:
        if defect.defect_id == defect_id:
            return defect
    raise ValueError(f"Defect {defect_id} not found")


def list_all_defects() -> List[DefectInfo]:
    """Get list of all seeded defects.

    Returns:
        List of DefectInfo objects.
    """
    return SEEDED_DEFECTS
