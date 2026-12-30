"""
Run test suites with a specific defect injected.

Usage: python run_tests_with_defect.py <defect_number> <suite_a|suite_b>
"""

import sys
import subprocess
from pathlib import Path

if len(sys.argv) < 3:
    print("Usage: python run_tests_with_defect.py <defect_number> <suite_a|suite_b>")
    sys.exit(1)

defect_num = sys.argv[1]
suite = sys.argv[2].lower()

workspace_root = Path(__file__).parent.parent

defect_mapping = {
    "001": "defect_001_incorrect_balance",
    "002": "defect_002_missing_validation",
    "003": "defect_003_wrong_transfer_amounts",
    "004": "defect_004_no_rollback",
    "005": "defect_005_negative_deposits",
    "006": "defect_006_reversal_multiply",
    "007": "defect_007_duplicate_processing",
    "008": "defect_008_float_precision",
}

if defect_num not in defect_mapping:
    print(f"Invalid defect number: {defect_num}")
    sys.exit(1)

defect_name = defect_mapping[defect_num]

# Create test script
test_script = f"""
import sys
sys.path.insert(0, r'{str(workspace_root)}')

from mutants.seeded_defects.{defect_name} import DefectLedger
import src.ledger
src.ledger.Ledger = DefectLedger

import pytest

if '{suite}' == 'suite_a':
    sys.exit(pytest.main([
        r'{str(workspace_root / "tests" / "agent_tests" / "test_defect_activation.py")}',
        '-v', '--tb=line', '-q'
    ]))
else:
    sys.exit(pytest.main([
        r'{str(workspace_root / "tests" / "property_tests" / "test_defect_activation.py")}',
        '-v', '--tb=line', '-q'
    ]))
"""

# Run the test
result = subprocess.run(
    [sys.executable, "-c", test_script],
    cwd=str(workspace_root),
    timeout=60,
)

sys.exit(result.returncode)
