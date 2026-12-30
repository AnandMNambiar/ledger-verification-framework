"""
Seeded defect tester - evaluates test suites against intentionally defective implementations.

This module runs both Suite A and Suite B against each seeded defect to determine
which defects each suite can detect. Uses direct in-process importing with module patching.
"""

import json
import sys
import importlib
from pathlib import Path
from typing import List
from dataclasses import dataclass, field

from config.settings import (
    PROJECT_ROOT,
    AGENT_TESTS_DIR,
    PROPERTY_TESTS_DIR,
    REPORTS_DIR,
)
from mutants.seeded_defects.catalog import list_all_defects


@dataclass
class DefectTestResult:
    """Result of testing a defect with one suite."""
    defect_id: str
    suite_name: str
    total_tests: int
    passed_tests: int
    failed_tests: int
    detected: bool
    failing_tests: List[str] = field(default_factory=list)


@dataclass
class DefectSummary:
    """Summary of a defect across both suites."""
    defect_id: str
    defect_name: str
    description: str
    affected_rule: str
    severity: str
    suite_a_result: DefectTestResult
    suite_b_result: DefectTestResult
    
    @property
    def detection_category(self) -> str:
        """Categorize detection across suites."""
        if self.suite_a_result.detected and self.suite_b_result.detected:
            return "DETECTED_BY_BOTH"
        elif self.suite_a_result.detected:
            return "DETECTED_BY_SUITE_A_ONLY"
        elif self.suite_b_result.detected:
            return "DETECTED_BY_SUITE_B_ONLY"
        else:
            return "DETECTED_BY_NEITHER"



# Global to track test results
class TestResultsPlugin:
    """Pytest plugin to capture test results."""
    def __init__(self):
        self.passed = []
        self.failed = []
    
    def pytest_runtest_logreport(self, report):
        """Called for each test report phase."""
        if report.when == "call":
            if report.passed:
                self.passed.append(report.nodeid)
            elif report.failed:
                self.failed.append(report.nodeid)


def test_defect_with_suite(defect_id: str, suite_path: Path, suite_name: str) -> DefectTestResult:
    """Test a defect with a specific suite using in-process module patching."""
    import pytest
    
    # Map defect IDs to module names
    defect_modules = {
        "001": "mutants.seeded_defects.defect_001_incorrect_balance",
        "002": "mutants.seeded_defects.defect_002_missing_validation",
        "003": "mutants.seeded_defects.defect_003_wrong_transfer_amounts",
        "004": "mutants.seeded_defects.defect_004_no_rollback",
        "005": "mutants.seeded_defects.defect_005_negative_deposits",
        "006": "mutants.seeded_defects.defect_006_reversal_multiply",
        "007": "mutants.seeded_defects.defect_007_duplicate_processing",
        "008": "mutants.seeded_defects.defect_008_float_precision",
    }
    
    if defect_id not in defect_modules:
        return DefectTestResult(defect_id, suite_name, 0, 0, 0, False)
    
    defect_module_path = defect_modules[defect_id]
    
    try:
        # Import the defect ledger
        defect_module = importlib.import_module(defect_module_path)
        DefectLedger = defect_module.DefectLedger
    except Exception as e:
        print(f"    ERROR: Failed to import {defect_module_path}: {e}")
        return DefectTestResult(defect_id, suite_name, 0, 0, 0, False, ["IMPORT_ERROR"])
    
    # Patch sys.modules before importing test modules
    import src.ledger.ledger
    original_ledger = src.ledger.ledger.Ledger
    src.ledger.ledger.Ledger = DefectLedger
    
    try:
        # Clear cached test modules to force reimport with patched Ledger
        modules_to_clear = [
            m for m in list(sys.modules.keys())
            if m.startswith('tests.')
        ]
        for m in modules_to_clear:
            del sys.modules[m]
        
        # Create plugin to capture results
        plugin = TestResultsPlugin()
        
        # Run pytest with the patched implementation
        result_code = pytest.main([
            str(suite_path),
            '-v',
            '--tb=line',
        ], plugins=[plugin])
        
        # Build result object from plugin data
        total = len(plugin.passed) + len(plugin.failed)
        failing_test_names = [t.split("::")[-1] for t in plugin.failed]
        
        return DefectTestResult(
            defect_id=defect_id,
            suite_name=suite_name,
            total_tests=total,
            passed_tests=len(plugin.passed),
            failed_tests=len(plugin.failed),
            detected=len(plugin.failed) > 0,
            failing_tests=failing_test_names,
        )
    except Exception as e:
        print(f"    ERROR during test execution: {type(e).__name__}: {e}")
        return DefectTestResult(defect_id, suite_name, 0, 0, 0, False, [str(type(e).__name__)])
    finally:
        # Restore original Ledger
        src.ledger.ledger.Ledger = original_ledger


def run_seeded_defect_comparison() -> List[DefectSummary]:
    """Run all implemented seeded defects and compare detection rates."""
    print("\n" + "=" * 70)
    print("MUTATION TESTING: SEEDED DEFECTS")
    print("=" * 70)
    
    results = []
    all_defects = list_all_defects()
    
    for defect_info in all_defects:
        
        print(f"\n[Defect #{defect_info.defect_id}] {defect_info.name}")
        print(f"  Description: {defect_info.description}")
        print(f"  Severity: {defect_info.severity}")
        print(f"  Affected Rule: {defect_info.affected_rule}")
        print("-" * 70)
        
        print(f"  Running Suite A...")
        suite_a_result = test_defect_with_suite(defect_info.defect_id, AGENT_TESTS_DIR, "Suite A")
        print(f"    Result: {suite_a_result.passed_tests}/{suite_a_result.total_tests} passed")
        print(f"    Detected: {suite_a_result.detected}")
        
        print(f"  Running Suite B...")
        suite_b_result = test_defect_with_suite(defect_info.defect_id, PROPERTY_TESTS_DIR, "Suite B")
        print(f"    Result: {suite_b_result.passed_tests}/{suite_b_result.total_tests} passed")
        print(f"    Detected: {suite_b_result.detected}")
        
        summary = DefectSummary(
            defect_id=defect_info.defect_id,
            defect_name=defect_info.name,
            description=defect_info.description,
            affected_rule=defect_info.affected_rule,
            severity=defect_info.severity,
            suite_a_result=suite_a_result,
            suite_b_result=suite_b_result,
        )
        
        print(f"  Category: {summary.detection_category}")
        results.append(summary)
    
    return results


def save_defect_results(results: List[DefectSummary]) -> None:
    """Save defect testing results to JSON."""
    output_file = REPORTS_DIR / "seeded_defects_results.json"
    
    total_defects = len(results)
    detected_by_a_only = sum(1 for r in results if r.detection_category == "DETECTED_BY_SUITE_A_ONLY")
    detected_by_b_only = sum(1 for r in results if r.detection_category == "DETECTED_BY_SUITE_B_ONLY")
    detected_by_both = sum(1 for r in results if r.detection_category == "DETECTED_BY_BOTH")
    detected_by_neither = sum(1 for r in results if r.detection_category == "DETECTED_BY_NEITHER")
    
    suite_a_detected = sum(1 for r in results if r.suite_a_result.detected)
    suite_b_detected = sum(1 for r in results if r.suite_b_result.detected)
    
    results_dict = {
        "metadata": {
            "framework": "Proof Over Tests - Mutation Testing",
            "implementation_type": "Actual Execution",
            "note": "Tests executed with sys.modules patched to use DefectLedger implementations",
        },
        "summary": {
            "total_implemented_defects": total_defects,
            "detected_by_suite_a_only": detected_by_a_only,
            "detected_by_suite_b_only": detected_by_b_only,
            "detected_by_both": detected_by_both,
            "detected_by_neither": detected_by_neither,
            "suite_a_total_detection_count": suite_a_detected,
            "suite_b_total_detection_count": suite_b_detected,
            "suite_a_detection_rate": f"{(suite_a_detected / total_defects * 100):.1f}%" if total_defects > 0 else "N/A",
            "suite_b_detection_rate": f"{(suite_b_detected / total_defects * 100):.1f}%" if total_defects > 0 else "N/A",
        },
        "defects": [
            {
                "defect_id": r.defect_id,
                "defect_name": r.defect_name,
                "description": r.description,
                "affected_rule": r.affected_rule,
                "severity": r.severity,
                "suite_a": {
                    "total_tests": r.suite_a_result.total_tests,
                    "passed": r.suite_a_result.passed_tests,
                    "failed": r.suite_a_result.failed_tests,
                    "detected": r.suite_a_result.detected,
                    "failing_tests": r.suite_a_result.failing_tests,
                },
                "suite_b": {
                    "total_tests": r.suite_b_result.total_tests,
                    "passed": r.suite_b_result.passed_tests,
                    "failed": r.suite_b_result.failed_tests,
                    "detected": r.suite_b_result.detected,
                    "failing_tests": r.suite_b_result.failing_tests,
                },
                "detection_category": r.detection_category,
            }
            for r in results
        ],
    }
    
    with open(output_file, "w") as f:
        json.dump(results_dict, f, indent=2)
    
    print(f"\n[OK] Mutation testing results saved to: {output_file}")


if __name__ == "__main__":
    results = run_seeded_defect_comparison()
    save_defect_results(results)
    print("\n" + "=" * 70)
    print("MUTATION TESTING COMPLETE")
    print("=" * 70)
