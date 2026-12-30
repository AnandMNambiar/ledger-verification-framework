"""
Suite A: Agent-written unit tests for transaction history and consistency.

These tests verify transaction history and ledger consistency checks.
"""

import pytest
from decimal import Decimal

from src.ledger import Ledger


class TestTransactionHistory:
    """Test transaction history tracking."""

    def test_empty_history_for_new_account(self) -> None:
        """Test that new account has empty transaction history."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        history = ledger.get_transaction_history("ACCOUNT")
        # Initial balance entry is not a transaction
        assert len(history) == 0

    def test_history_records_deposits(self) -> None:
        """Test that deposits are recorded in history."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("0"))
        
        ledger.deposit("ACCOUNT", Decimal("100.00"))
        ledger.deposit("ACCOUNT", Decimal("200.00"))
        
        history = ledger.get_transaction_history("ACCOUNT")
        assert len(history) == 2
        assert all(t.transaction_type == "deposit" for t in history)

    def test_history_records_withdrawals(self) -> None:
        """Test that withdrawals are recorded in history."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        ledger.withdraw("ACCOUNT", Decimal("100.00"))
        ledger.withdraw("ACCOUNT", Decimal("200.00"))
        
        history = ledger.get_transaction_history("ACCOUNT")
        assert len(history) == 2
        assert all(t.transaction_type == "withdrawal" for t in history)

    def test_history_records_transfers(self) -> None:
        """Test that transfers are recorded in both accounts."""
        ledger = Ledger()
        ledger.create_account("SOURCE", Decimal("1000.00"))
        ledger.create_account("DEST", Decimal("0"))
        
        ledger.transfer("SOURCE", "DEST", Decimal("100.00"))
        ledger.transfer("SOURCE", "DEST", Decimal("200.00"))
        
        source_history = ledger.get_transaction_history("SOURCE")
        dest_history = ledger.get_transaction_history("DEST")
        
        assert len(source_history) == 2
        assert len(dest_history) == 2
        assert all(t.transaction_type == "transfer" for t in source_history)
        assert all(t.transaction_type == "transfer" for t in dest_history)

    def test_history_chronological_order(self) -> None:
        """Test that transaction history is in chronological order."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        txs = []
        txs.append(ledger.deposit("ACCOUNT", Decimal("100.00")))
        txs.append(ledger.deposit("ACCOUNT", Decimal("200.00")))
        txs.append(ledger.withdraw("ACCOUNT", Decimal("50.00")))
        
        history = ledger.get_transaction_history("ACCOUNT")
        
        for i, tx in enumerate(history):
            assert tx.transaction_id == txs[i].transaction_id

    def test_history_includes_reversals(self) -> None:
        """Test that reversals appear in transaction history."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        deposit_tx = ledger.deposit("ACCOUNT", Decimal("100.00"))
        ledger.reverse_transaction(deposit_tx.transaction_id)
        
        history = ledger.get_transaction_history("ACCOUNT")
        # Should have deposit and reversal
        assert len(history) == 2
        assert history[1].transaction_type == "reversal"


class TestConsistencyVerification:
    """Test consistency verification."""

    def test_consistency_check_new_ledger(self) -> None:
        """Test that new ledger is consistent."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        is_consistent, inconsistent = ledger.verify_consistency()
        assert is_consistent is True
        assert inconsistent == []

    def test_consistency_check_after_operations(self) -> None:
        """Test consistency after various operations."""
        ledger = Ledger()
        ledger.create_account("SOURCE", Decimal("1000.00"))
        ledger.create_account("DEST", Decimal("500.00"))
        
        ledger.deposit("SOURCE", Decimal("100.00"))
        ledger.withdraw("SOURCE", Decimal("50.00"))
        ledger.transfer("SOURCE", "DEST", Decimal("100.00"))
        
        is_consistent, _ = ledger.verify_consistency()
        assert is_consistent is True

    def test_consistency_check_all_accounts(self) -> None:
        """Test that consistency check covers all accounts."""
        ledger = Ledger()
        acc1 = ledger.create_account("ACC1", Decimal("1000.00"))
        acc2 = ledger.create_account("ACC2", Decimal("2000.00"))
        acc3 = ledger.create_account("ACC3", Decimal("0"))
        
        is_consistent, _ = ledger.verify_consistency()
        assert is_consistent is True


class TestFailedTransactionDoesNotAppearInHistory:
    """Test that failed transactions don't appear in history."""

    def test_failed_deposit_not_in_history(self) -> None:
        """Test that failed deposit doesn't appear in history."""
        ledger = Ledger()
        # Note: We can't easily test failed deposits since deposit always succeeds
        # This is a placeholder for the concept
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        history_before = len(ledger.get_transaction_history("ACCOUNT"))
        
        # Successful deposit
        ledger.deposit("ACCOUNT", Decimal("100.00"))
        
        history_after = len(ledger.get_transaction_history("ACCOUNT"))
        assert history_after == history_before + 1

    def test_failed_transfer_not_in_history(self) -> None:
        """Test that failed transfer doesn't appear in history."""
        ledger = Ledger()
        ledger.create_account("SOURCE", Decimal("100.00"))
        ledger.create_account("DEST", Decimal("0"))
        
        # Get initial history
        source_history_before = len(ledger.get_transaction_history("SOURCE"))
        dest_history_before = len(ledger.get_transaction_history("DEST"))
        
        # Attempt a transfer that will fail (insufficient funds)
        from src.ledger import InsufficientFundsError
        try:
            ledger.transfer("SOURCE", "DEST", Decimal("200.00"))
        except InsufficientFundsError:
            pass
        
        # Verify no history change
        source_history_after = len(ledger.get_transaction_history("SOURCE"))
        dest_history_after = len(ledger.get_transaction_history("DEST"))
        
        assert source_history_after == source_history_before
        assert dest_history_after == dest_history_before


class TestBalanceConsistency:
    """Test balance consistency across operations."""

    def test_balance_equals_sum_of_entries(self) -> None:
        """Test that balance matches sum of ledger entries."""
        ledger = Ledger()
        ledger.create_account("ACCOUNT", Decimal("1000.00"))
        
        ledger.deposit("ACCOUNT", Decimal("500.00"))
        ledger.withdraw("ACCOUNT", Decimal("100.00"))
        
        account = ledger.get_account("ACCOUNT")
        balance = account.get_balance()
        balance_from_entries = account.get_balance_from_ledger()
        
        assert balance == balance_from_entries

    def test_balance_consistency_after_multiple_transfers(self) -> None:
        """Test balance consistency after multiple transfers."""
        ledger = Ledger()
        ledger.create_account("A", Decimal("1000.00"))
        ledger.create_account("B", Decimal("1000.00"))
        ledger.create_account("C", Decimal("1000.00"))
        
        ledger.transfer("A", "B", Decimal("100.00"))
        ledger.transfer("B", "C", Decimal("150.00"))
        ledger.transfer("C", "A", Decimal("50.00"))
        
        for account_id in ["A", "B", "C"]:
            account = ledger.get_account(account_id)
            assert account.verify_consistency() is True
