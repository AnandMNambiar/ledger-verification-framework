"""
Phase 3: Validation script to test all 8 defects against both suites.

This script:
1. Runs Suite A and Suite B against the original implementation
2. Runs Suite A and Suite B against each of the 8 seeded defects
3. Captures pass/fail counts for each defect
4. Generates a comprehensive results JSON file
"""

import sys
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple
from decimal import Decimal


def run_pytest(test_path: str, python_path: str = None) -> Tuple[int, int, str]:
    """
    Run pytest and capture results.
    
    Returns: (passed, failed, output)
    """
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        test_path,
        "-v",
        "--tb=short",
        "--quiet",
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
            cwd=str(Path(__file__).parent.parent),
        )
        output = result.stdout + result.stderr
        
        # Parse pytest output for pass/fail counts
        passed = output.count(" PASSED")
        failed = output.count(" FAILED")
        
        return passed, failed, output
    except subprocess.TimeoutExpired:
        return 0, 0, "TIMEOUT"
    except Exception as e:
        return 0, 0, f"ERROR: {str(e)}"


def inject_defect(defect_number: int) -> None:
    """Temporarily inject a seeded defect by modifying sys.modules."""
    import importlib
    from mutants.seeded_defects import catalog
    
    # This is handled by the test runner via environment modification
    pass


def run_validation() -> Dict:
    """Run validation against all defects."""
    
    results = {
        "timestamp": str(Path.cwd()),
        "original_implementation": {
            "suite_a": {"passed": 0, "failed": 0, "tests": "tests/agent_tests/test_defect_activation.py"},
            "suite_b": {"passed": 0, "failed": 0, "tests": "tests/property_tests/test_defect_activation.py"},
        },
        "defects": {}
    }
    
    # Test original implementation
    print("=" * 70)
    print("PHASE 3: MUTATION TESTING VALIDATION")
    print("=" * 70)
    print("\n[1/10] Testing ORIGINAL implementation with Suite A...")
    
    passed_a, failed_a, output_a = run_pytest("tests/agent_tests/test_defect_activation.py")
    results["original_implementation"]["suite_a"]["passed"] = passed_a
    results["original_implementation"]["suite_a"]["failed"] = failed_a
    print(f"       Suite A: {passed_a} passed, {failed_a} failed")
    
    print("[2/10] Testing ORIGINAL implementation with Suite B...")
    passed_b, failed_b, output_b = run_pytest("tests/property_tests/test_defect_activation.py")
    results["original_implementation"]["suite_b"]["passed"] = passed_b
    results["original_implementation"]["suite_b"]["failed"] = failed_b
    print(f"       Suite B: {passed_b} passed, {failed_b} failed")
    
    # Test each of the 8 defects
    defects = [
        "defect_001_incorrect_balance",
        "defect_002_missing_validation",
        "defect_003_wrong_transfer_amounts",
        "defect_004_no_rollback",
        "defect_005_negative_deposits",
        "defect_006_reversal_multiply",
        "defect_007_duplicate_processing",
        "defect_008_float_precision",
    ]
    
    for idx, defect_name in enumerate(defects, start=3):
        defect_num = defect_name.split("_")[1]
        
        print(f"\n[{idx}/10] Testing DEFECT #{defect_num}: {defect_name}...")
        print(f"        Injecting defect...")
        
        results["defects"][defect_name] = {
            "defect_num": defect_num,
            "suite_a": {"passed": 0, "failed": 0},
            "suite_b": {"passed": 0, "failed": 0},
        }
        
        # Create a test runner that imports the defect
        test_runner_a = f"""
import sys
import pytest
from decimal import Decimal
from mutants.seeded_defects import catalog
from mutants.seeded_defects.{defect_name} import DefectLedger

# Replace Ledger with DefectLedger in sys.modules
import src.ledger as ledger_module
original_ledger = ledger_module.Ledger
ledger_module.Ledger = DefectLedger

# Run tests
sys.exit(pytest.main([
    'tests/agent_tests/test_defect_activation.py',
    '-v', '--tb=short', '--quiet'
]))
"""
        
        test_runner_b = f"""
import sys
import pytest
from decimal import Decimal
from mutants.seeded_defects import catalog
from mutants.seeded_defects.{defect_name} import DefectLedger

# Replace Ledger with DefectLedger in sys.modules
import src.ledger as ledger_module
original_ledger = ledger_module.Ledger
ledger_module.Ledger = DefectLedger

# Run tests
sys.exit(pytest.main([
    'tests/property_tests/test_defect_activation.py',
    '-v', '--tb=short', '--quiet'
]))
"""
        
        # Run Suite A with defect
        try:
            result_a = subprocess.run(
                [sys.executable, "-c", test_runner_a],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=str(Path(__file__).parent.parent),
            )
            output_a = result_a.stdout + result_a.stderr
            passed_a = output_a.count(" PASSED")
            failed_a = output_a.count(" FAILED")
        except Exception as e:
            passed_a = 0
            failed_a = 0
            output_a = f"ERROR: {str(e)}"
        
        results["defects"][defect_name]["suite_a"]["passed"] = passed_a
        results["defects"][defect_name]["suite_a"]["failed"] = failed_a
        print(f"        Suite A: {passed_a} passed, {failed_a} failed")
        
        # Run Suite B with defect
        try:
            result_b = subprocess.run(
                [sys.executable, "-c", test_runner_b],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=str(Path(__file__).parent.parent),
            )
            output_b = result_b.stdout + result_b.stderr
            passed_b = output_b.count(" PASSED")
            failed_b = output_b.count(" FAILED")
        except Exception as e:
            passed_b = 0
            failed_b = 0
            output_b = f"ERROR: {str(e)}"
        
        results["defects"][defect_name]["suite_b"]["passed"] = passed_b
        results["defects"][defect_name]["suite_b"]["failed"] = failed_b
        print(f"        Suite B: {passed_b} passed, {failed_b} failed")
    
    return results


if __name__ == "__main__":
    results = run_validation()
    
    print("\n" + "=" * 70)
    print("VALIDATION COMPLETE")
    print("=" * 70)
    
    # Save results
    output_path = Path(__file__).parent.parent / "reports" / "defect_validation_results.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\nResults saved to: {output_path}")
    
    # Print summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    
    orig_a = results["original_implementation"]["suite_a"]
    orig_b = results["original_implementation"]["suite_b"]
    
    print(f"\nORIGINAL Implementation:")
    print(f"  Suite A: {orig_a['passed']} passed, {orig_a['failed']} failed")
    print(f"  Suite B: {orig_b['passed']} passed, {orig_b['failed']} failed")
    
    print(f"\nDEFECT Detection Summary:")
    for defect_name, defect_results in results["defects"].items():
        defect_num = defect_results["defect_num"]
        a = defect_results["suite_a"]
        b = defect_results["suite_b"]
        
        a_detected = "YES" if a["failed"] > 0 else "NO"
        b_detected = "YES" if b["failed"] > 0 else "NO"
        
        print(f"  Defect #{defect_num}: Suite A={a_detected} ({a['failed']} failures), Suite B={b_detected} ({b['failed']} failures)")
