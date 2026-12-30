"""
Phase 3 Validation: Run all test suites against all 8 defects and original.

This script directly tests each defect implementation.
"""

import sys
import subprocess
from pathlib import Path
from decimal import Decimal


def run_command(cmd: list, cwd: str = None) -> tuple:
    """Run a command and return (returncode, stdout, stderr)."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=180,
            cwd=cwd or str(Path.cwd()),
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "TIMEOUT"
    except Exception as e:
        return -2, "", str(e)


def extract_test_counts(output: str) -> tuple:
    """Extract passed and failed test counts from pytest output."""
    # Look for "X passed" and "Y failed"
    passed = 0
    failed = 0
    
    if " passed" in output:
        try:
            parts = output.split(" passed")[0].split()
            passed = int(parts[-1])
        except:
            pass
    
    if " failed" in output:
        try:
            parts = output.split(" failed")[0].split()
            # Find the number before "failed"
            for i, part in enumerate(parts):
                if part.isdigit():
                    failed = int(part)
        except:
            pass
    
    return passed, failed


def main():
    workspace_root = Path(__file__).parent.parent
    
    print("=" * 80)
    print("PHASE 3: COMPREHENSIVE MUTATION TESTING VALIDATION")
    print("=" * 80)
    print()
    
    results = {}
    
    # First, test original implementation
    print("Step 1: Testing ORIGINAL implementation")
    print("-" * 80)
    
    # Suite A
    print("  Testing Suite A (agent tests - targeted defect activation)...")
    code, stdout, stderr = run_command(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests/agent_tests/test_defect_activation.py",
            "-v",
            "--tb=short",
        ],
        cwd=str(workspace_root),
    )
    passed_a_orig, failed_a_orig = extract_test_counts(stdout + stderr)
    print(f"    Result: {passed_a_orig} passed, {failed_a_orig} failed")
    
    # Suite B
    print("  Testing Suite B (property tests - targeted defect activation)...")
    code, stdout, stderr = run_command(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests/property_tests/test_defect_activation.py",
            "-v",
            "--tb=short",
        ],
        cwd=str(workspace_root),
    )
    passed_b_orig, failed_b_orig = extract_test_counts(stdout + stderr)
    print(f"    Result: {passed_b_orig} passed, {failed_b_orig} failed")
    
    results["ORIGINAL"] = {
        "suite_a": {"passed": passed_a_orig, "failed": failed_a_orig},
        "suite_b": {"passed": passed_b_orig, "failed": failed_b_orig},
    }
    
    print()
    print("Step 2: Testing each of the 8 SEEDED DEFECTS")
    print("-" * 80)
    
    defects = [
        ("001", "defect_001_incorrect_balance"),
        ("002", "defect_002_missing_validation"),
        ("003", "defect_003_wrong_transfer_amounts"),
        ("004", "defect_004_no_rollback"),
        ("005", "defect_005_negative_deposits"),
        ("006", "defect_006_reversal_multiply"),
        ("007", "defect_007_duplicate_processing"),
        ("008", "defect_008_float_precision"),
    ]
    
    for defect_num, defect_name in defects:
        print(f"\n  Defect #{defect_num}: {defect_name}")
        print(f"  " + "." * 76)
        
        # Create test script that patches Ledger with DefectLedger
        test_script = f"""
import sys
sys.path.insert(0, r'{str(workspace_root)}')

# Import and patch
from mutants.seeded_defects.{defect_name} import DefectLedger
import src.ledger
original_ledger = src.ledger.Ledger
src.ledger.Ledger = DefectLedger

# Now run pytest
import pytest
sys.exit(pytest.main([
    r'{str(workspace_root / "tests" / "agent_tests" / "test_defect_activation.py")}',
    '-v', '--tb=line'
]))
"""
        
        # Test Suite A with this defect
        code, stdout, stderr = run_command(
            [sys.executable, "-c", test_script],
            cwd=str(workspace_root),
        )
        passed_a, failed_a = extract_test_counts(stdout + stderr)
        print(f"    Suite A: {passed_a} passed, {failed_a} failed", end="")
        if failed_a > 0:
            print(" ✓ DETECTED")
        else:
            print(" ✗ not detected")
        
        # Test Suite B with this defect
        test_script_b = f"""
import sys
sys.path.insert(0, r'{str(workspace_root)}')

# Import and patch
from mutants.seeded_defects.{defect_name} import DefectLedger
import src.ledger
original_ledger = src.ledger.Ledger
src.ledger.Ledger = DefectLedger

# Now run pytest
import pytest
sys.exit(pytest.main([
    r'{str(workspace_root / "tests" / "property_tests" / "test_defect_activation.py")}',
    '-v', '--tb=line'
]))
"""
        
        code, stdout, stderr = run_command(
            [sys.executable, "-c", test_script_b],
            cwd=str(workspace_root),
        )
        passed_b, failed_b = extract_test_counts(stdout + stderr)
        print(f"    Suite B: {passed_b} passed, {failed_b} failed", end="")
        if failed_b > 0:
            print(" ✓ DETECTED")
        else:
            print(" ✗ not detected")
        
        results[f"DEFECT_{defect_num}"] = {
            "suite_a": {"passed": passed_a, "failed": failed_a},
            "suite_b": {"passed": passed_b, "failed": failed_b},
        }
    
    # Print summary
    print()
    print("=" * 80)
    print("FINAL RESULTS SUMMARY")
    print("=" * 80)
    
    print("\nOriginal Implementation (should all pass):")
    print(f"  Suite A: {results['ORIGINAL']['suite_a']['passed']} passed, {results['ORIGINAL']['suite_a']['failed']} failed")
    print(f"  Suite B: {results['ORIGINAL']['suite_b']['passed']} passed, {results['ORIGINAL']['suite_b']['failed']} failed")
    
    print("\nMutation Detection Results:")
    print("Defect# | Suite A Result | Suite B Result | Both Detected?")
    print("-" * 60)
    
    detected_by_a = 0
    detected_by_b = 0
    detected_by_both = 0
    detected_by_either = 0
    
    for defect_num, _ in defects:
        key = f"DEFECT_{defect_num}"
        a_failed = results[key]["suite_a"]["failed"]
        b_failed = results[key]["suite_b"]["failed"]
        
        a_status = "DETECTED" if a_failed > 0 else "MISSED"
        b_status = "DETECTED" if b_failed > 0 else "MISSED"
        both_status = "✓" if (a_failed > 0 and b_failed > 0) else "✗"
        
        print(f"  #{defect_num}  | {a_status:14} | {b_status:14} | {both_status}")
        
        if a_failed > 0:
            detected_by_a += 1
        if b_failed > 0:
            detected_by_b += 1
        if a_failed > 0 and b_failed > 0:
            detected_by_both += 1
        if a_failed > 0 or b_failed > 0:
            detected_by_either += 1
    
    print("-" * 60)
    print(f"\nDetection Rates:")
    print(f"  Suite A: {detected_by_a}/8 ({100*detected_by_a//8}%)")
    print(f"  Suite B: {detected_by_b}/8 ({100*detected_by_b//8}%)")
    print(f"  Both:    {detected_by_both}/8 ({100*detected_by_both//8}%)")
    print(f"  Either:  {detected_by_either}/8 ({100*detected_by_either//8}%)")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()
