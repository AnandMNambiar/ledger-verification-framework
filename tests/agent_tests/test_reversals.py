"""
Suite A: Agent-written unit tests for transaction reversals.

These tests cover reversal operations and state restoration.
"""

import pytest
from decimal import Decimal

from src.ledger import Ledger, InvalidTransactionError


class TestReversals:
    """Test transaction reversal operations."""

    def test_reverse_deposit(self) -> None:
        """Test reversing a deposit."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        # Make a deposit
        deposit_tx = ledger.deposit("ACCOUNT", Decimal("500.00"), "Test deposit")
        assert ledger.get_balance("ACCOUNT") == Decimal("1500.00")
        
        # Reverse it
        reversal_tx = ledger.reverse_transaction(deposit_tx.transaction_id)
        
        # Balance should be restored
        assert ledger.get_balance("ACCOUNT") == Decimal("1000.00")
        assert reversal_tx.transaction_type == "reversal"

    def test_reverse_withdrawal(self) -> None:
        """Test reversing a withdrawal."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        # Make a withdrawal
        withdraw_tx = ledger.withdraw("ACCOUNT", Decimal("300.00"), "Test withdrawal")
        assert ledger.get_balance("ACCOUNT") == Decimal("700.00")
        
        # Reverse it
        reversal_tx = ledger.reverse_transaction(withdraw_tx.transaction_id)
        
        # Balance should be restored
        assert ledger.get_balance("ACCOUNT") == Decimal("1000.00")

    def test_reverse_transfer(self) -> None:
        """Test reversing a transfer."""
        ledger = Ledger()
        ledger.create_account("SOURCE", Decimal("1000.00"))
        ledger.create_account("DEST", Decimal("500.00"))
        
        # Make a transfer
        transfer_tx = ledger.transfer("SOURCE", "DEST", Decimal("200.00"), "Test transfer")
        assert ledger.get_balance("SOURCE") == Decimal("800.00")
        assert ledger.get_balance("DEST") == Decimal("700.00")
        
        # Reverse it
        reversal_tx = ledger.reverse_transaction(transfer_tx.transaction_id)
        
        # Balances should be restored
        assert ledger.get_balance("SOURCE") == Decimal("1000.00")
        assert ledger.get_balance("DEST") == Decimal("500.00")

    def test_cannot_reverse_twice(self) -> None:
        """Test that a transaction cannot be reversed more than once."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        # Make a deposit and reverse it
        deposit_tx = ledger.deposit("ACCOUNT", Decimal("500.00"))
        ledger.reverse_transaction(deposit_tx.transaction_id)
        
        # Try to reverse again - should fail
        with pytest.raises(InvalidTransactionError):
            ledger.reverse_transaction(deposit_tx.transaction_id)

    def test_reverse_nonexistent_transaction(self) -> None:
        """Test that reversing nonexistent transaction fails."""
        ledger = Ledger()
        
        with pytest.raises(InvalidTransactionError):
            ledger.reverse_transaction("FAKE_TX_ID")

    def test_multiple_transactions_then_reverse_one(self) -> None:
        """Test reversing one transaction among many."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        # Make multiple deposits
        tx1 = ledger.deposit("ACCOUNT", Decimal("100.00"))
        tx2 = ledger.deposit("ACCOUNT", Decimal("200.00"))
        tx3 = ledger.deposit("ACCOUNT", Decimal("300.00"))
        
        balance_before_reversal = ledger.get_balance("ACCOUNT")
        assert balance_before_reversal == Decimal("1600.00")
        
        # Reverse middle transaction
        ledger.reverse_transaction(tx2.transaction_id)
        
        # Balance should decrease by the reversed amount
        assert ledger.get_balance("ACCOUNT") == Decimal("1400.00")


class TestReversalMarking:
    """Test that reversals are properly marked."""

    def test_original_transaction_marked_as_reversed(self) -> None:
        """Test that reversing a transaction marks it."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        # Make and reverse a transaction
        tx = ledger.deposit("ACCOUNT", Decimal("100.00"))
        ledger.reverse_transaction(tx.transaction_id)
        
        # Find the transaction and check it's marked as reversed
        all_txs = ledger.get_all_transactions()
        original = next((t for t in all_txs if t.transaction_id == tx.transaction_id), None)
        assert original is not None
        assert original.is_reversed is True


class TestConsistencyAfterReversal:
    """Test that consistency is maintained after reversals."""

    def test_consistency_after_deposit_reversal(self) -> None:
        """Test ledger consistency after deposit reversal."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        deposit_tx = ledger.deposit("ACCOUNT", Decimal("500.00"))
        ledger.reverse_transaction(deposit_tx.transaction_id)
        
        is_consistent, _ = ledger.verify_consistency()
        assert is_consistent is True

    def test_consistency_after_transfer_reversal(self) -> None:
        """Test ledger consistency after transfer reversal."""
        ledger = Ledger()
        ledger.create_account("SOURCE", Decimal("1000.00"))
        ledger.create_account("DEST", Decimal("0"))
        
        transfer_tx = ledger.transfer("SOURCE", "DEST", Decimal("200.00"))
        ledger.reverse_transaction(transfer_tx.transaction_id)
        
        is_consistent, _ = ledger.verify_consistency()
        assert is_consistent is True
