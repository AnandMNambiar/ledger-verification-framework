"""
Suite A: Targeted tests to activate seeded defects.

These tests are specifically designed to catch each of the 8 seeded defects
through example-based testing. Each test targets a specific violation identified
in the specification.
"""

import pytest
from decimal import Decimal

from src.ledger import (
    Ledger,
    InvalidAmountError,
    AccountNotFoundError,
    InsufficientFundsError,
    InvalidTransactionError,
    DuplicateAccountError,
)


class TestDefect001IncorrectBalance:
    """
    Defect #001: Incorrect Balance Calculation (Off by 1)
    
    The balance check subtracts 1 before comparing, allowing overdrafts that
    should fail. This test verifies exact boundary conditions.
    """

    def test_reject_withdrawal_at_exact_balance_boundary(self) -> None:
        """Test that withdrawing exactly the balance amount succeeds."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        # Should succeed: withdrawing exactly the balance
        transaction = ledger.withdraw("ACCOUNT", Decimal("100.00"))
        assert transaction.transaction_type == "withdrawal"
        assert ledger.get_balance("ACCOUNT") == Decimal("0.00")

    def test_reject_withdrawal_one_cent_over_balance(self) -> None:
        """Test that withdrawing 1 cent more than balance fails."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        # Should fail: balance is exactly 100.00, withdrawing 100.01
        with pytest.raises(InsufficientFundsError):
            ledger.withdraw("ACCOUNT", Decimal("100.01"))
        
        # Balance must remain unchanged
        assert ledger.get_balance("ACCOUNT") == Decimal("100.00")

    def test_reject_withdrawal_one_unit_over_balance(self) -> None:
        """Test that withdrawing 1.00 more than balance fails."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("99.99"))
        
        # Should fail: balance is 99.99, cannot withdraw 100.99
        with pytest.raises(InsufficientFundsError):
            ledger.withdraw("ACCOUNT", Decimal("100.99"))
        
        # Balance must remain unchanged
        assert ledger.get_balance("ACCOUNT") == Decimal("99.99")

    def test_allow_withdrawal_one_cent_under_balance(self) -> None:
        """Test that withdrawing 1 cent less than balance succeeds."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        # Should succeed: balance is 100.00, withdrawing 99.99
        transaction = ledger.withdraw("ACCOUNT", Decimal("99.99"))
        assert ledger.get_balance("ACCOUNT") == Decimal("0.01")


class TestDefect002DuplicateAccounts:
    """
    Defect #002: Missing Validation (Duplicate Accounts)
    
    Account creation does not validate for duplicates. This test verifies
    that duplicate account creation is rejected.
    """

    def test_create_duplicate_account_fails(self) -> None:
        """Test that creating a duplicate account is rejected."""
        ledger = Ledger()
        ledger.create_account("ACCT", Decimal("100.00"))
        
        # Should raise DuplicateAccountError
        with pytest.raises(DuplicateAccountError):
            ledger.create_account("ACCT", Decimal("200.00"))

    def test_duplicate_check_preserves_original_balance(self) -> None:
        """Test that failed duplicate creation doesn't modify original account."""
        ledger = Ledger()
        ledger.create_account("ACCT", Decimal("100.00"))
        original_balance = ledger.get_balance("ACCT")
        
        # Attempt duplicate creation
        try:
            ledger.create_account("ACCT", Decimal("200.00"))
        except DuplicateAccountError:
            pass
        
        # Original account balance must not change
        assert ledger.get_balance("ACCT") == original_balance

    def test_multiple_duplicates_all_rejected(self) -> None:
        """Test that all subsequent duplicate attempts are rejected."""
        ledger = Ledger()
        ledger.create_account("ACCT", Decimal("100.00"))
        
        for i in range(3):
            with pytest.raises(DuplicateAccountError):
                ledger.create_account("ACCT", Decimal("50.00") * (i + 1))


class TestDefect003WrongTransferAmounts:
    """
    Defect #003: Wrong Transfer Amounts (Asymmetric)
    
    Transfer credits destination with more than it debits source, violating
    double-entry principle. This test verifies transfer amount symmetry.
    """

    def test_transfer_amounts_must_match(self) -> None:
        """Test that transferred amount is same in both accounts."""
        ledger = Ledger()
        ledger.create_account("SOURCE", Decimal("1000.00"))
        ledger.create_account("DEST", Decimal("0.00"))
        
        transfer_amount = Decimal("150.00")
        ledger.transfer("SOURCE", "DEST", transfer_amount)
        
        # Verify exact amounts: source loses exactly amount, dest gains exactly amount
        assert ledger.get_balance("SOURCE") == Decimal("850.00")
        assert ledger.get_balance("DEST") == Decimal("150.00")

    def test_transfer_preserves_total_ledger_value(self) -> None:
        """Test that total value across all accounts is conserved."""
        ledger = Ledger()
        ledger.create_account("A", Decimal("500.00"))
        ledger.create_account("B", Decimal("300.00"))
        ledger.create_account("C", Decimal("200.00"))
        
        total_before = Decimal("1000.00")
        
        ledger.transfer("A", "B", Decimal("100.00"))
        ledger.transfer("B", "C", Decimal("50.00"))
        
        total_after = (
            ledger.get_balance("A") +
            ledger.get_balance("B") +
            ledger.get_balance("C")
        )
        
        assert total_after == total_before

    def test_multiple_transfers_maintain_symmetry(self) -> None:
        """Test that multiple transfers each maintain symmetry."""
        ledger = Ledger()
        ledger.create_account("A", Decimal("1000.00"))
        ledger.create_account("B", Decimal("0.00"))
        
        transfers = [Decimal("100.00"), Decimal("50.50"), Decimal("25.25")]
        expected_a = Decimal("1000.00")
        expected_b = Decimal("0.00")
        
        for amount in transfers:
            ledger.transfer("A", "B", amount)
            expected_a -= amount
            expected_b += amount
            
            assert ledger.get_balance("A") == expected_a
            assert ledger.get_balance("B") == expected_b


class TestDefect004NoRollback:
    """
    Defect #004: No Rollback on Failure (Atomicity)
    
    Failed transactions leave partial state changes. This test verifies that
    failed transactions completely restore original state.
    """

    def test_failed_deposit_restores_balance(self) -> None:
        """Test that failed deposit doesn't change balance."""
        ledger = Ledger()
        ledger.create_account("ACCT", Decimal("100.00"))
        original_balance = ledger.get_balance("ACCT")
        
        # Attempt invalid deposit (negative amount)
        try:
            ledger.deposit("ACCT", Decimal("-50.00"))
        except (InvalidAmountError, ValueError):
            pass
        
        # Balance must not change
        assert ledger.get_balance("ACCT") == original_balance

    def test_failed_withdrawal_restores_balance(self) -> None:
        """Test that failed withdrawal doesn't change balance."""
        ledger = Ledger()
        ledger.create_account("ACCT", Decimal("100.00"))
        original_balance = ledger.get_balance("ACCT")
        
        # Attempt invalid withdrawal (overdraft)
        try:
            ledger.withdraw("ACCT", Decimal("200.00"))
        except InsufficientFundsError:
            pass
        
        # Balance must not change
        assert ledger.get_balance("ACCT") == original_balance

    def test_failed_transfer_restores_both_balances(self) -> None:
        """Test that failed transfer doesn't change either account."""
        ledger = Ledger()
        ledger.create_account("SOURCE", Decimal("100.00"))
        ledger.create_account("DEST", Decimal("50.00"))
        
        source_original = ledger.get_balance("SOURCE")
        dest_original = ledger.get_balance("DEST")
        
        # Attempt invalid transfer (source insufficient)
        try:
            ledger.transfer("SOURCE", "DEST", Decimal("200.00"))
        except InsufficientFundsError:
            pass
        
        # Both balances must not change
        assert ledger.get_balance("SOURCE") == source_original
        assert ledger.get_balance("DEST") == dest_original

    def test_failed_transaction_no_history_entry(self) -> None:
        """Test that failed transaction creates no history entry."""
        ledger = Ledger()
        ledger.create_account("ACCT", Decimal("100.00"))
        
        history_before = len(ledger.get_transaction_history("ACCT"))
        
        # Attempt invalid operation
        try:
            ledger.deposit("ACCT", Decimal("0.00"))
        except InvalidAmountError:
            pass
        
        # History length must not change
        assert len(ledger.get_transaction_history("ACCT")) == history_before


class TestDefect005NegativeDeposits:
    """
    Defect #005: Negative Deposits Allowed
    
    Deposit validation is skipped, allowing negative amounts. This test verifies
    that negative deposits are rejected during validation.
    """

    def test_deposit_negative_amount_rejected(self) -> None:
        """Test that negative deposit amounts are rejected."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("0.00"))
        
        with pytest.raises(InvalidAmountError):
            ledger.deposit("ACCOUNT", Decimal("-100.00"))

    def test_deposit_small_negative_rejected(self) -> None:
        """Test that even small negative deposits are rejected."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        with pytest.raises(InvalidAmountError):
            ledger.deposit("ACCOUNT", Decimal("-0.01"))

    def test_deposit_large_negative_rejected(self) -> None:
        """Test that large negative deposits are rejected."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("0.00"))
        
        with pytest.raises(InvalidAmountError):
            ledger.deposit("ACCOUNT", Decimal("-9999.99"))

    def test_negative_deposit_does_not_modify_balance(self) -> None:
        """Test that failed negative deposit doesn't modify balance."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        original_balance = ledger.get_balance("ACCOUNT")
        
        try:
            ledger.deposit("ACCOUNT", Decimal("-50.00"))
        except InvalidAmountError:
            pass
        
        assert ledger.get_balance("ACCOUNT") == original_balance


class TestDefect006ReversalLogic:
    """
    Defect #006: Incorrect Reversal Logic (Multiply Instead of Negate)
    
    Reversal uses same amount/sign instead of negating. This test verifies that
    reversals completely restore original balances.
    """

    def test_reversal_restores_exact_balances(self) -> None:
        """Test that reversal restores exact original balances."""
        ledger = Ledger()
        ledger.create_account("A", Decimal("200.00"))
        ledger.create_account("B", Decimal("100.00"))
        
        balance_a_before = ledger.get_balance("A")
        balance_b_before = ledger.get_balance("B")
        
        # Execute transfer
        transaction = ledger.transfer("A", "B", Decimal("50.00"))
        
        assert ledger.get_balance("A") == Decimal("150.00")
        assert ledger.get_balance("B") == Decimal("150.00")
        
        # Reverse it
        ledger.reverse_transaction(transaction.transaction_id)
        
        # Must restore exact original balances
        assert ledger.get_balance("A") == balance_a_before
        assert ledger.get_balance("B") == balance_b_before

    def test_deposit_reversal_restores_balance(self) -> None:
        """Test that reversing a deposit restores balance."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        transaction = ledger.deposit("ACCOUNT", Decimal("50.00"))
        assert ledger.get_balance("ACCOUNT") == Decimal("150.00")
        
        ledger.reverse_transaction(transaction.transaction_id)
        
        # Must restore to original balance
        assert ledger.get_balance("ACCOUNT") == Decimal("100.00")

    def test_withdrawal_reversal_restores_balance(self) -> None:
        """Test that reversing a withdrawal restores balance."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        transaction = ledger.withdraw("ACCOUNT", Decimal("30.00"))
        assert ledger.get_balance("ACCOUNT") == Decimal("70.00")
        
        ledger.reverse_transaction(transaction.transaction_id)
        
        # Must restore to original balance
        assert ledger.get_balance("ACCOUNT") == Decimal("100.00")

    def test_multiple_reversals_restore_sequence(self) -> None:
        """Test that reversing multiple transactions restores sequence."""
        ledger = Ledger()
        ledger.create_account("A", Decimal("1000.00"))
        ledger.create_account("B", Decimal("0.00"))
        ledger.create_account("C", Decimal("0.00"))
        
        t1 = ledger.transfer("A", "B", Decimal("100.00"))
        t2 = ledger.transfer("B", "C", Decimal("50.00"))
        
        assert ledger.get_balance("A") == Decimal("900.00")
        assert ledger.get_balance("B") == Decimal("50.00")
        assert ledger.get_balance("C") == Decimal("50.00")
        
        # Reverse in reverse order
        ledger.reverse_transaction(t2.transaction_id)
        assert ledger.get_balance("B") == Decimal("100.00")
        assert ledger.get_balance("C") == Decimal("0.00")
        
        ledger.reverse_transaction(t1.transaction_id)
        assert ledger.get_balance("A") == Decimal("1000.00")
        assert ledger.get_balance("B") == Decimal("0.00")


class TestDefect007DuplicateProcessing:
    """
    Defect #007: Duplicate Transaction Processing
    
    Transactions are applied twice during execution. This test verifies that
    operations produce exact expected balances (not doubled).
    """

    def test_deposit_produces_exact_balance_increase(self) -> None:
        """Test that deposit increases balance by exactly the amount."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        deposit_amount = Decimal("50.00")
        ledger.deposit("ACCOUNT", deposit_amount)
        
        # Must increase by exactly amount, not double
        assert ledger.get_balance("ACCOUNT") == Decimal("150.00")

    def test_withdrawal_produces_exact_balance_decrease(self) -> None:
        """Test that withdrawal decreases balance by exactly the amount."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        withdrawal_amount = Decimal("30.00")
        ledger.withdraw("ACCOUNT", withdrawal_amount)
        
        # Must decrease by exactly amount, not double
        assert ledger.get_balance("ACCOUNT") == Decimal("70.00")

    def test_transfer_produces_exact_amounts(self) -> None:
        """Test that transfer changes balances by exactly the amount."""
        ledger = Ledger()
        ledger.create_account("A", Decimal("1000.00"))
        ledger.create_account("B", Decimal("100.00"))
        
        transfer_amount = Decimal("200.00")
        ledger.transfer("A", "B", transfer_amount)
        
        # Exact amounts: not doubled
        assert ledger.get_balance("A") == Decimal("800.00")
        assert ledger.get_balance("B") == Decimal("300.00")

    def test_sequential_operations_accumulate_correctly(self) -> None:
        """Test that sequential operations accumulate correctly (not doubled each time)."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("0.00"))
        
        amounts = [Decimal("10.00"), Decimal("20.00"), Decimal("15.50")]
        expected_total = sum(amounts)
        
        for amount in amounts:
            ledger.deposit("ACCOUNT", amount)
        
        # Must equal sum of amounts, not any double counting
        assert ledger.get_balance("ACCOUNT") == expected_total


class TestDefect008FloatPrecision:
    """
    Defect #008: Precision Loss - Float Instead of Decimal
    
    Uses float arithmetic causing rounding errors. This test verifies that
    operations with cents precision maintain exact Decimal values.
    """

    def test_decimal_amounts_maintain_precision(self) -> None:
        """Test that amounts with cents are stored exactly."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("0.00"))
        
        # Problematic floats that cause rounding:
        # float(0.1) + float(0.2) != 0.3
        ledger.deposit("ACCOUNT", Decimal("0.10"))
        ledger.deposit("ACCOUNT", Decimal("0.20"))
        
        # Must equal exactly 0.30, not 0.30000000000000004
        assert ledger.get_balance("ACCOUNT") == Decimal("0.30")

    def test_multiple_operations_maintain_precision(self) -> None:
        """Test that multiple operations maintain precision."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        # Many operations with cents
        operations = [
            Decimal("0.11"),
            Decimal("0.22"),
            Decimal("0.33"),
            Decimal("0.14"),  # 0.11 + 0.22 + 0.33 + 0.14 = 0.80
        ]
        
        for amount in operations:
            ledger.deposit("ACCOUNT", amount)
        
        expected = Decimal("100.00") + sum(operations)
        assert ledger.get_balance("ACCOUNT") == expected

    def test_transfer_precision_with_cents(self) -> None:
        """Test that transfers with cents amounts are precise."""
        ledger = Ledger()
        ledger.create_account("A", Decimal("1000.00"))
        ledger.create_account("B", Decimal("0.00"))
        
        # Transfer amount with cents
        transfer_amount = Decimal("333.33")
        ledger.transfer("A", "B", transfer_amount)
        
        # Must be exact, not rounded
        assert ledger.get_balance("A") == Decimal("666.67")
        assert ledger.get_balance("B") == Decimal("333.33")

    def test_many_deposits_precision_maintained(self) -> None:
        """Test that precision is maintained through many deposits."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("0.00"))
        
        # 100 deposits of $0.01
        for i in range(100):
            ledger.deposit("ACCOUNT", Decimal("0.01"))
        
        # Must equal exactly $1.00, not $0.9999... or $1.0001...
        assert ledger.get_balance("ACCOUNT") == Decimal("1.00")

    def test_withdrawal_precision_with_cents(self) -> None:
        """Test that withdrawal with cents maintains precision."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("99.99"))
        
        ledger.withdraw("ACCOUNT", Decimal("33.33"))
        
        # Must be exact
        assert ledger.get_balance("ACCOUNT") == Decimal("66.66")
