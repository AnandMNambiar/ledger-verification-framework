"""
Comprehensive validation: Run test suites against all defects.

This script uses pytest programmatically to run tests with each defect injected.
"""

import sys
import json
from pathlib import Path
from decimal import Decimal
from io import StringIO
from typing import Dict, Tuple

workspace_root = Path(__file__).parent.parent
sys.path.insert(0, str(workspace_root))

import pytest

# Import all defects
from mutants.seeded_defects.defect_001_incorrect_balance import DefectLedger as Defect001
from mutants.seeded_defects.defect_002_missing_validation import DefectLedger as Defect002
from mutants.seeded_defects.defect_003_wrong_transfer_amounts import DefectLedger as Defect003
from mutants.seeded_defects.defect_004_no_rollback import DefectLedger as Defect004
from mutants.seeded_defects.defect_005_negative_deposits import DefectLedger as Defect005
from mutants.seeded_defects.defect_006_reversal_multiply import DefectLedger as Defect006
from mutants.seeded_defects.defect_007_duplicate_processing import DefectLedger as Defect007
from mutants.seeded_defects.defect_008_float_precision import DefectLedger as Defect008

# Import original
import src.ledger

original_ledger_class = src.ledger.Ledger


def run_tests_with_ledger(ledger_class, suite_path: str) -> Tuple[int, int]:
    """
    Run tests with a specific Ledger class substituted.
    
    Returns: (passed, failed)
    """
    # Temporarily replace Ledger
    src.ledger.Ledger = ledger_class
    
    # Capture output
    old_stdout = sys.stdout
    sys.stdout = StringIO()
    
    try:
        # Run pytest
        return_code = pytest.main([
            str(suite_path),
            '-v',
            '--tb=line',
            '-q',
        ])
        
        output = sys.stdout.getvalue()
    finally:
        sys.stdout = old_stdout
        # Restore original
        src.ledger.Ledger = original_ledger_class
    
    # Parse output for counts
    passed = output.count(" PASSED") + output.count(" passed")
    failed = output.count(" FAILED") + output.count(" failed")
    
    # Try to extract from pytest summary line
    if "passed" in output:
        parts = output.split()
        for i, part in enumerate(parts):
            if part == "passed":
                try:
                    passed = int(parts[i-1])
                except:
                    pass
            if part == "failed":
                try:
                    failed = int(parts[i-1])
                except:
                    pass
    
    return passed, failed


def main():
    print("=" * 80)
    print("PHASE 3: COMPREHENSIVE MUTATION TESTING VALIDATION")
    print("=" * 80)
    print()
    
    results = {}
    
    suite_a_path = workspace_root / "tests" / "agent_tests" / "test_defect_activation.py"
    suite_b_path = workspace_root / "tests" / "property_tests" / "test_defect_activation.py"
    
    # Test original
    print("Testing ORIGINAL implementation...")
    orig_a_passed, orig_a_failed = run_tests_with_ledger(original_ledger_class, suite_a_path)
    orig_b_passed, orig_b_failed = run_tests_with_ledger(original_ledger_class, suite_b_path)
    
    print(f"  Suite A: {orig_a_passed} passed, {orig_a_failed} failed")
    print(f"  Suite B: {orig_b_passed} passed, {orig_b_failed} failed")
    
    results["ORIGINAL"] = {
        "suite_a": {"passed": orig_a_passed, "failed": orig_a_failed},
        "suite_b": {"passed": orig_b_passed, "failed": orig_b_failed},
    }
    
    # Test each defect
    defects = [
        ("001", Defect001),
        ("002", Defect002),
        ("003", Defect003),
        ("004", Defect004),
        ("005", Defect005),
        ("006", Defect006),
        ("007", Defect007),
        ("008", Defect008),
    ]
    
    print()
    print("Testing DEFECTS...")
    
    for defect_num, defect_class in defects:
        print(f"\nDefect #{defect_num}...")
        
        # Test Suite A
        a_passed, a_failed = run_tests_with_ledger(defect_class, suite_a_path)
        print(f"  Suite A: {a_passed} passed, {a_failed} failed", end="")
        if a_failed > 0:
            print(" ✓ DETECTED")
        else:
            print(" ✗ MISSED")
        
        # Test Suite B
        b_passed, b_failed = run_tests_with_ledger(defect_class, suite_b_path)
        print(f"  Suite B: {b_passed} passed, {b_failed} failed", end="")
        if b_failed > 0:
            print(" ✓ DETECTED")
        else:
            print(" ✗ MISSED")
        
        results[f"DEFECT_{defect_num}"] = {
            "suite_a": {"passed": a_passed, "failed": a_failed},
            "suite_b": {"passed": b_passed, "failed": b_failed},
        }
    
    # Print summary
    print()
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    
    detected_by_a = 0
    detected_by_b = 0
    detected_by_both = 0
    
    for defect_num, _ in defects:
        key = f"DEFECT_{defect_num}"
        a_failed = results[key]["suite_a"]["failed"]
        b_failed = results[key]["suite_b"]["failed"]
        
        if a_failed > 0:
            detected_by_a += 1
        if b_failed > 0:
            detected_by_b += 1
        if a_failed > 0 and b_failed > 0:
            detected_by_both += 1
    
    print(f"\nSuite A detection rate: {detected_by_a}/8 ({100*detected_by_a//8}%)")
    print(f"Suite B detection rate: {detected_by_b}/8 ({100*detected_by_b//8}%)")
    print(f"Both suites detection rate: {detected_by_both}/8 ({100*detected_by_both//8}%)")
    
    # Save results
    output_file = workspace_root / "reports" / "defect_validation_results.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\nResults saved to: {output_file}")


if __name__ == "__main__":
    main()
