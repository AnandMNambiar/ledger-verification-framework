"""
Suite A: Agent-written unit tests for account management.

These are conventional pytest unit tests covering normal account operations.
"""

import pytest
from decimal import Decimal

from src.ledger import Account


class TestAccountCreation:
    """Test account creation and initialization."""

    def test_create_account_with_zero_balance(self) -> None:
        """Test creating an account with default zero balance."""
        account = Account("TEST_001")
        assert account.account_id == "TEST_001"
        assert account.get_balance() == Decimal("0")

    def test_create_account_with_initial_balance(self) -> None:
        """Test creating an account with initial balance."""
        account = Account("TEST_002", Decimal("1000.00"))
        assert account.account_id == "TEST_002"
        assert account.get_balance() == Decimal("1000.00")

    def test_account_balance_from_decimal_input(self) -> None:
        """Test that balance is stored as Decimal."""
        account = Account("TEST_003", Decimal("500.50"))
        assert isinstance(account.get_balance(), Decimal)
        assert account.get_balance() == Decimal("500.50")


class TestAccountBalance:
    """Test balance retrieval and verification."""

    def test_get_balance(self) -> None:
        """Test retrieving account balance."""
        account = Account("TEST_004", Decimal("2000.00"))
        assert account.get_balance() == Decimal("2000.00")

    def test_balance_consistency_with_zero_balance(self) -> None:
        """Test consistency check for zero-balance account."""
        account = Account("TEST_005")
        is_consistent = account.verify_consistency()
        assert is_consistent is True

    def test_balance_consistency_with_initial_balance(self) -> None:
        """Test consistency check with initial balance."""
        account = Account("TEST_006", Decimal("750.00"))
        is_consistent = account.verify_consistency()
        assert is_consistent is True


class TestLedgerEntries:
    """Test ledger entry recording."""

    def test_account_starts_with_no_transactions(self) -> None:
        """Test that new account has empty transaction history."""
        account = Account("TEST_007")
        assert len(account.get_transaction_history()) == 0

    def test_get_ledger_entries(self) -> None:
        """Test retrieving ledger entries."""
        account = Account("TEST_008", Decimal("100.00"))
        entries = account.get_ledger_entries()
        assert len(entries) >= 1  # At least the initial balance entry

    def test_account_representation(self) -> None:
        """Test string representation of account."""
        account = Account("TEST_009", Decimal("500.00"))
        repr_str = repr(account)
        assert "TEST_009" in repr_str
        assert "500.00" in repr_str
