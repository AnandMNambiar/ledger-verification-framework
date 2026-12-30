"""
Suite A: Agent-written unit tests for transaction operations.

These tests cover deposits, withdrawals, and transfers.
"""

import pytest
from decimal import Decimal

from src.ledger import Ledger, InvalidAmountError, AccountNotFoundError, InsufficientFundsError


class TestDeposits:
    """Test deposit operations."""

    def test_deposit_to_account(self) -> None:
        """Test making a deposit."""
        ledger = Ledger()
        ledger.create_account("CHECKING", Decimal("1000.00"))
        
        transaction = ledger.deposit("CHECKING", Decimal("500.00"), "Test deposit")
        
        assert transaction.transaction_type == "deposit"
        assert ledger.get_balance("CHECKING") == Decimal("1500.00")

    def test_deposit_with_description(self) -> None:
        """Test deposit with description."""
        ledger = Ledger()
        ledger.create_account("SAVINGS", Decimal("0"))
        
        transaction = ledger.deposit("SAVINGS", Decimal("100.00"), "Monthly contribution")
        
        assert transaction.description == "Monthly contribution"
        assert ledger.get_balance("SAVINGS") == Decimal("100.00")

    def test_multiple_deposits(self) -> None:
        """Test multiple sequential deposits."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        ledger.deposit("ACCOUNT", Decimal("50.00"))
        ledger.deposit("ACCOUNT", Decimal("75.00"))
        
        assert ledger.get_balance("ACCOUNT") == Decimal("225.00")

    def test_deposit_to_nonexistent_account(self) -> None:
        """Test that deposit to nonexistent account fails."""
        ledger = Ledger()
        
        with pytest.raises(AccountNotFoundError):
            ledger.deposit("FAKE", Decimal("100.00"))


class TestWithdrawals:
    """Test withdrawal operations."""

    def test_withdraw_from_account(self) -> None:
        """Test making a withdrawal."""
        ledger = Ledger()
        ledger.create_account("CHECKING", Decimal("1000.00"))
        
        transaction = ledger.withdraw("CHECKING", Decimal("300.00"), "Cash withdrawal")
        
        assert transaction.transaction_type == "withdrawal"
        assert ledger.get_balance("CHECKING") == Decimal("700.00")

    def test_withdraw_with_description(self) -> None:
        """Test withdrawal with description."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("500.00"))
        
        transaction = ledger.withdraw("ACCOUNT", Decimal("100.00"), "ATM withdrawal")
        
        assert transaction.description == "ATM withdrawal"
        assert ledger.get_balance("ACCOUNT") == Decimal("400.00")

    def test_multiple_withdrawals(self) -> None:
        """Test multiple sequential withdrawals."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        ledger.withdraw("ACCOUNT", Decimal("200.00"))
        ledger.withdraw("ACCOUNT", Decimal("150.00"))
        
        assert ledger.get_balance("ACCOUNT") == Decimal("650.00")

    def test_withdraw_insufficient_funds(self) -> None:
        """Test that overdraft is prevented."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("100.00"))
        
        with pytest.raises(InsufficientFundsError):
            ledger.withdraw("ACCOUNT", Decimal("200.00"))

    def test_withdraw_to_nonexistent_account(self) -> None:
        """Test that withdrawal from nonexistent account fails."""
        ledger = Ledger()
        
        with pytest.raises(AccountNotFoundError):
            ledger.withdraw("FAKE", Decimal("100.00"))


class TestTransfers:
    """Test transfer operations."""

    def test_transfer_between_accounts(self) -> None:
        """Test transferring funds between two accounts."""
        ledger = Ledger()
        ledger.create_account("CHECKING", Decimal("1000.00"))
        ledger.create_account("SAVINGS", Decimal("500.00"))
        
        transaction = ledger.transfer("CHECKING", "SAVINGS", Decimal("200.00"), "Transfer to savings")
        
        assert transaction.transaction_type == "transfer"
        assert ledger.get_balance("CHECKING") == Decimal("800.00")
        assert ledger.get_balance("SAVINGS") == Decimal("700.00")

    def test_transfer_with_description(self) -> None:
        """Test transfer with description."""
        ledger = Ledger()
        ledger.create_account("ACCT_A", Decimal("1000.00"))
        ledger.create_account("ACCT_B", Decimal("0"))
        
        transaction = ledger.transfer("ACCT_A", "ACCT_B", Decimal("100.00"), "Payment")
        
        assert "Payment" in transaction.description

    def test_transfer_insufficient_funds(self) -> None:
        """Test that transfer fails if source has insufficient funds."""
        ledger = Ledger()
        ledger.create_account("SOURCE", Decimal("100.00"))
        ledger.create_account("DEST", Decimal("0"))
        
        with pytest.raises(InsufficientFundsError):
            ledger.transfer("SOURCE", "DEST", Decimal("200.00"))

    def test_transfer_from_nonexistent_source(self) -> None:
        """Test that transfer from nonexistent account fails."""
        ledger = Ledger()
        ledger.create_account("DEST", Decimal("0"))
        
        with pytest.raises(AccountNotFoundError):
            ledger.transfer("FAKE", "DEST", Decimal("100.00"))

    def test_transfer_to_nonexistent_destination(self) -> None:
        """Test that transfer to nonexistent account fails."""
        ledger = Ledger()
        ledger.create_account("SOURCE", Decimal("1000.00"))
        
        with pytest.raises(AccountNotFoundError):
            ledger.transfer("SOURCE", "FAKE", Decimal("100.00"))

    def test_transfer_to_same_account_fails(self) -> None:
        """Test that self-transfer is rejected."""
        ledger = Ledger()
        ledger.create_account("ACCT", Decimal("1000.00"))
        
        from src.ledger import InvalidTransactionError
        with pytest.raises(InvalidTransactionError):
            ledger.transfer("ACCT", "ACCT", Decimal("100.00"))


class TestValidation:
    """Test transaction validation."""

    def test_deposit_zero_amount_fails(self) -> None:
        """Test that zero-amount deposits are rejected."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("0"))
        
        with pytest.raises(InvalidAmountError):
            ledger.deposit("ACCOUNT", Decimal("0.00"))

    def test_withdrawal_zero_amount_fails(self) -> None:
        """Test that zero-amount withdrawals are rejected."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        with pytest.raises(InvalidAmountError):
            ledger.withdraw("ACCOUNT", Decimal("0.00"))

    def test_transfer_zero_amount_fails(self) -> None:
        """Test that zero-amount transfers are rejected."""
        ledger = Ledger()
        ledger.create_account("ACCT_A", Decimal("1000.00"))
        ledger.create_account("ACCT_B", Decimal("0"))
        
        with pytest.raises(InvalidAmountError):
            ledger.transfer("ACCT_A", "ACCT_B", Decimal("0.00"))

    def test_deposit_negative_amount_fails(self) -> None:
        """Test that negative-amount deposits are rejected."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("0"))
        
        with pytest.raises(InvalidAmountError):
            ledger.deposit("ACCOUNT", Decimal("-100.00"))

    def test_withdrawal_negative_amount_fails(self) -> None:
        """Test that negative-amount withdrawals are rejected."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        with pytest.raises(InvalidAmountError):
            ledger.withdraw("ACCOUNT", Decimal("-100.00"))

    def test_transfer_negative_amount_fails(self) -> None:
        """Test that negative-amount transfers are rejected."""
        ledger = Ledger()
        ledger.create_account("ACCT_A", Decimal("1000.00"))
        ledger.create_account("ACCT_B", Decimal("0"))
        
        with pytest.raises(InvalidAmountError):
            ledger.transfer("ACCT_A", "ACCT_B", Decimal("-100.00"))
