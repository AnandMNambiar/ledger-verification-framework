"""
Validation using conftest.py patching approach.

This creates temporary conftest files to inject defects at import time.
"""

import sys
import subprocess
import tempfile
from pathlib import Path

workspace_root = Path(__file__).parent.parent

# Template for conftest that patches Ledger
conftest_template = '''
"""Auto-generated conftest to inject defect."""
import sys
sys.path.insert(0, r'{workspace_root}')

from mutants.seeded_defects.{defect_name} import DefectLedger
import src.ledger

# Patch at import time
src.ledger.Ledger = DefectLedger
'''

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

print("=" * 80)
print("COMPREHENSIVE MUTATION TESTING VALIDATION")
print("=" * 80)
print()

# Test original
print("Testing ORIGINAL implementation...")
result = subprocess.run(
    [sys.executable, "-m", "pytest",
     "tests/agent_tests/test_defect_activation.py",
     "-v", "--tb=line", "-q"],
    cwd=str(workspace_root),
    capture_output=True,
    text=True,
    timeout=120,
)
stdout = result.stdout + result.stderr

# Extract counts
orig_a_passed = stdout.count(" PASSED")
orig_a_failed = stdout.count(" FAILED")

result = subprocess.run(
    [sys.executable, "-m", "pytest",
     "tests/property_tests/test_defect_activation.py",
     "-v", "--tb=line", "-q"],
    cwd=str(workspace_root),
    capture_output=True,
    text=True,
    timeout=120,
)
stdout = result.stdout + result.stderr
orig_b_passed = stdout.count(" PASSED")
orig_b_failed = stdout.count(" FAILED")

print(f"  Suite A: {orig_a_passed} passed, {orig_a_failed} failed")
print(f"  Suite B: {orig_b_passed} passed, {orig_b_failed} failed")

print()
print("Testing DEFECTS...")

results = {}
detected_by_a = 0
detected_by_b = 0

for defect_num, defect_name in defects:
    print(f"\nDefect #{defect_num}...")
    
    # Create temporary conftest.py for Suite A
    conftest_content = conftest_template.format(
        workspace_root=str(workspace_root),
        defect_name=defect_name
    )
    
    suite_a_path = workspace_root / "tests" / "agent_tests"
    conftest_path = suite_a_path / "conftest.py"
    
    # Backup existing conftest if it exists
    conftest_backup = None
    if conftest_path.exists():
        conftest_backup = conftest_path.read_text()
    
    try:
        # Write test conftest
        conftest_path.write_text(conftest_content)
        
        # Run Suite A with defect
        result = subprocess.run(
            [sys.executable, "-m", "pytest",
             "tests/agent_tests/test_defect_activation.py",
             "-v", "--tb=line", "-q"],
            cwd=str(workspace_root),
            capture_output=True,
            text=True,
            timeout=60,
        )
        stdout = result.stdout + result.stderr
        a_passed = stdout.count(" PASSED")
        a_failed = stdout.count(" FAILED")
        
        print(f"  Suite A: {a_passed} passed, {a_failed} failed", end="")
        if a_failed > 0:
            print(" ✓ DETECTED")
            detected_by_a += 1
        else:
            print(" ✗ MISSED")
    
    finally:
        # Restore original conftest
        if conftest_backup is not None:
            conftest_path.write_text(conftest_backup)
        elif conftest_path.exists():
            conftest_path.unlink()
    
    # Same for Suite B
    conftest_content_b = conftest_template.format(
        workspace_root=str(workspace_root),
        defect_name=defect_name
    )
    
    suite_b_path = workspace_root / "tests" / "property_tests"
    conftest_path_b = suite_b_path / "conftest.py"
    
    conftest_backup_b = None
    if conftest_path_b.exists():
        conftest_backup_b = conftest_path_b.read_text()
    
    try:
        # Write test conftest
        conftest_path_b.write_text(conftest_content_b)
        
        # Run Suite B with defect
        result = subprocess.run(
            [sys.executable, "-m", "pytest",
             "tests/property_tests/test_defect_activation.py",
             "-v", "--tb=line", "-q"],
            cwd=str(workspace_root),
            capture_output=True,
            text=True,
            timeout=60,
        )
        stdout = result.stdout + result.stderr
        b_passed = stdout.count(" PASSED")
        b_failed = stdout.count(" FAILED")
        
        print(f"  Suite B: {b_passed} passed, {b_failed} failed", end="")
        if b_failed > 0:
            print(" ✓ DETECTED")
            detected_by_b += 1
        else:
            print(" ✗ MISSED")
        
        results[f"DEFECT_{defect_num}"] = {
            "suite_a": {"passed": a_passed, "failed": a_failed},
            "suite_b": {"passed": b_passed, "failed": b_failed},
        }
    
    finally:
        if conftest_backup_b is not None:
            conftest_path_b.write_text(conftest_backup_b)
        elif conftest_path_b.exists():
            conftest_path_b.unlink()

print()
print("=" * 80)
print("SUMMARY")
print("=" * 80)
print(f"\nSuite A detection rate: {detected_by_a}/8 ({100*detected_by_a//8}%)")
print(f"Suite B detection rate: {detected_by_b}/8 ({100*detected_by_b//8}%)")
