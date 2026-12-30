"""
Quick validation: Test each defect by direct import and simple test execution.
"""

import sys
from pathlib import Path
from decimal import Decimal

# Add workspace to path
workspace_root = Path(__file__).parent.parent
sys.path.insert(0, str(workspace_root))

from src.ledger import Ledger, InvalidAmountError, InsufficientFundsError, DuplicateAccountError
from mutants.seeded_defects.defect_001_incorrect_balance import DefectLedger as Defect001
from mutants.seeded_defects.defect_002_missing_validation import DefectLedger as Defect002
from mutants.seeded_defects.defect_003_wrong_transfer_amounts import DefectLedger as Defect003
from mutants.seeded_defects.defect_004_no_rollback import DefectLedger as Defect004
from mutants.seeded_defects.defect_005_negative_deposits import DefectLedger as Defect005
from mutants.seeded_defects.defect_006_reversal_multiply import DefectLedger as Defect006
from mutants.seeded_defects.defect_007_duplicate_processing import DefectLedger as Defect007
from mutants.seeded_defects.defect_008_float_precision import DefectLedger as Defect008


def test_defect(defect_class, defect_num: str):
    """Test a defect by attempting operations that should fail."""
    print(f"\nDefect #{defect_num}: {defect_class.__module__.split('.')[-1]}")
    print("-" * 60)
    
    detected = False
    detection_reason = ""
    
    try:
        if defect_num == "001":
            # Test: Balance check off by 1 - should allow overdraft by 1
            ledger = defect_class()
            ledger.create_account("A", Decimal("100.00"))
            # Try to withdraw 100.01 (1 cent more than available)
            # Should fail but defect allows it
            try:
                ledger.withdraw("A", Decimal("100.01"))
                detected = True
                detection_reason = "Allowed overdraft by 1 cent (balance check off by 1)"
            except InsufficientFundsError:
                detected = False
                detection_reason = "Correctly rejected overdraft"
        
        elif defect_num == "002":
            # Test: Missing duplicate account validation
            ledger = defect_class()
            ledger.create_account("ACCT", Decimal("100.00"))
            # Try to create duplicate - should fail but defect allows it
            try:
                ledger.create_account("ACCT", Decimal("200.00"))
                detected = True
                detection_reason = "Allowed duplicate account creation"
            except DuplicateAccountError:
                detected = False
                detection_reason = "Correctly rejected duplicate account"
        
        elif defect_num == "003":
            # Test: Transfer amounts asymmetric
            ledger = defect_class()
            ledger.create_account("A", Decimal("1000.00"))
            ledger.create_account("B", Decimal("0.00"))
            # Try transfer - defect adds 10 to destination
            try:
                ledger.transfer("A", "B", Decimal("100.00"))
                # Check if amounts are asymmetric
                if ledger.get_balance("A") != Decimal("900.00") or ledger.get_balance("B") != Decimal("100.00"):
                    detected = True
                    detection_reason = f"Asymmetric transfer: A={ledger.get_balance('A')}, B={ledger.get_balance('B')}"
                else:
                    detected = False
                    detection_reason = "Transfer amounts are symmetric"
            except Exception as e:
                detected = True
                detection_reason = f"Transfer validation caught asymmetry: {type(e).__name__}"
        
        elif defect_num == "004":
            # Test: No rollback on failure - partial state remains
            ledger = defect_class()
            ledger.create_account("A", Decimal("100.00"))
            ledger.create_account("B", Decimal("50.00"))
            # We can't easily trigger a mid-transaction failure, so check if atomicity works
            try:
                # Try a transfer that fails
                ledger.transfer("A", "B", Decimal("150.00"))
                detected = False
                detection_reason = "Transfer with insufficient funds incorrectly allowed"
            except InsufficientFundsError:
                # Check balances - should be unchanged
                if ledger.get_balance("A") == Decimal("100.00") and ledger.get_balance("B") == Decimal("50.00"):
                    detected = False
                    detection_reason = "Atomicity preserved correctly"
                else:
                    detected = True
                    detection_reason = "Atomicity broken: balances changed despite failure"
        
        elif defect_num == "005":
            # Test: Negative deposits allowed
            ledger = defect_class()
            ledger.create_account("A", Decimal("100.00"))
            # Try negative deposit - should fail but defect allows it
            try:
                ledger.deposit("A", Decimal("-50.00"))
                detected = True
                detection_reason = "Allowed negative deposit"
            except InvalidAmountError:
                detected = False
                detection_reason = "Correctly rejected negative deposit"
        
        elif defect_num == "006":
            # Test: Reversal uses same amount instead of negating
            ledger = defect_class()
            ledger.create_account("A", Decimal("200.00"))
            ledger.create_account("B", Decimal("100.00"))
            # Transfer then reverse
            tx = ledger.transfer("A", "B", Decimal("50.00"))
            original_a = Decimal("200.00")
            original_b = Decimal("100.00")
            after_transfer_a = ledger.get_balance("A")
            after_transfer_b = ledger.get_balance("B")
            
            ledger.reverse_transaction(tx.transaction_id)
            
            if ledger.get_balance("A") == original_a and ledger.get_balance("B") == original_b:
                detected = False
                detection_reason = "Reversal correctly restores balances"
            else:
                detected = True
                detection_reason = f"Reversal failed to restore: A was {original_a}, now {ledger.get_balance('A')}; B was {original_b}, now {ledger.get_balance('B')}"
        
        elif defect_num == "007":
            # Test: Transactions applied twice
            ledger = defect_class()
            ledger.create_account("A", Decimal("100.00"))
            # Deposit should double the amount due to defect
            ledger.deposit("A", Decimal("50.00"))
            if ledger.get_balance("A") == Decimal("200.00"):
                detected = True
                detection_reason = "Deposit applied twice (balance = 100 + 50 + 50)"
            elif ledger.get_balance("A") == Decimal("150.00"):
                detected = False
                detection_reason = "Deposit applied once (correct)"
            else:
                detected = True
                detection_reason = f"Unexpected balance: {ledger.get_balance('A')}"
        
        elif defect_num == "008":
            # Test: Float precision loss
            ledger = defect_class()
            ledger.create_account("A", Decimal("0.00"))
            # Many small deposits that cause float rounding
            for _ in range(10):
                ledger.deposit("A", Decimal("0.10"))
            # Should be 1.00 exactly, but float might have errors
            if ledger.get_balance("A") == Decimal("1.00"):
                detected = False
                detection_reason = "Decimal precision maintained"
            else:
                detected = True
                detection_reason = f"Precision loss: expected 1.00, got {ledger.get_balance('A')}"
    
    except Exception as e:
        detected = True
        detection_reason = f"Exception during test: {type(e).__name__}: {str(e)[:60]}"
    
    status = "✓ DETECTED" if detected else "✗ NOT DETECTED"
    print(f"{status}")
    print(f"Reason: {detection_reason}")
    
    return detected


if __name__ == "__main__":
    print("=" * 70)
    print("QUICK DEFECT DETECTION VALIDATION")
    print("=" * 70)
    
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
    
    detected_count = 0
    
    for defect_num, defect_class in defects:
        if test_defect(defect_class, defect_num):
            detected_count += 1
    
    print("\n" + "=" * 70)
    print(f"DETECTION SUMMARY: {detected_count}/8 defects detected via direct test")
    print("=" * 70)
