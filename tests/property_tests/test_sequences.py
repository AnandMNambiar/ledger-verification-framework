"""
Suite B: Property-based tests for transaction sequences.

These tests generate sequences of random operations and verify invariants
hold across the entire sequence.
"""

from decimal import Decimal
from hypothesis import given, strategies as st, assume, settings, HealthCheck
import pytest

from src.ledger import (
    Ledger,
    InvalidAmountError,
    AccountNotFoundError,
    InsufficientFundsError,
    InvalidTransactionError,
)


initial_balance = st.decimals(
    min_value=Decimal("100"),
    max_value=Decimal("10000"),
    places=2
)

small_amount = st.decimals(
    min_value=Decimal("1.00"),
    max_value=Decimal("100.00"),
    places=2
)


class TestSequentialOperations:
    """Property: Ledger maintains invariants across sequential operations."""

    @given(
        initial_balance_a=initial_balance,
        initial_balance_b=initial_balance,
        amounts=st.lists(small_amount, min_size=1, max_size=20),
    )
    def test_sequential_transfers_maintain_total_value(
        self,
        initial_balance_a: Decimal,
        initial_balance_b: Decimal,
        amounts: list,
    ) -> None:
        """Property: Total value is preserved across sequential transfers."""
        ledger = Ledger()
        ledger.create_account("A", initial_balance_a)
        ledger.create_account("B", initial_balance_b)

        total_before = initial_balance_a + initial_balance_b

        # Perform transfers
        for amount in amounts:
            assume(ledger.get_balance("A") >= amount)
            try:
                ledger.transfer("A", "B", amount)
            except (InsufficientFundsError, InvalidTransactionError):
                break

        total_after = ledger.get_balance("A") + ledger.get_balance("B")

        assert total_after == total_before

    @given(
        initial_balance=initial_balance,
        amounts=st.lists(small_amount, min_size=1, max_size=15),
    )
    def test_deposit_then_withdraw_sequence(
        self,
        initial_balance: Decimal,
        amounts: list,
    ) -> None:
        """Property: Deposit-withdraw sequences maintain balance invariant."""
        ledger = Ledger()
        ledger.create_account("account", initial_balance)

        # Deposits
        for amount in amounts[:len(amounts) // 2]:
            ledger.deposit("account", amount)

        # Withdrawals
        for amount in amounts[len(amounts) // 2:]:
            current_balance = ledger.get_balance("account")
            assume(current_balance >= amount)
            try:
                ledger.withdraw("account", amount)
            except (InsufficientFundsError, InvalidTransactionError):
                break

        # Verify consistency
        is_consistent, _ = ledger.verify_consistency()
        assert is_consistent is True


class TestTransactionAtomicity:
    """Property: Transactions are atomic (Rule 8)."""

    @given(
        initial_balance=st.decimals(
            min_value=Decimal("1.00"),
            max_value=Decimal("50.00"),
            places=2
        ),
        transfer_amount=st.decimals(
            min_value=Decimal("100.00"),
            max_value=Decimal("200.00"),
            places=2
        ),
    )
    def test_failed_transfer_has_no_side_effects(
        self,
        initial_balance: Decimal,
        transfer_amount: Decimal,
    ) -> None:
        """Property: Failed transfers don't partially update state."""
        ledger = Ledger()
        ledger.create_account("source", initial_balance)
        ledger.create_account("dest", Decimal("100"))

        source_before = ledger.get_balance("source")
        dest_before = ledger.get_balance("dest")

        # Attempt a transfer that will fail (insufficient funds guaranteed)
        try:
            ledger.transfer("source", "dest", transfer_amount)
        except InsufficientFundsError:
            pass

        # Verify no changes occurred
        assert ledger.get_balance("source") == source_before
        assert ledger.get_balance("dest") == dest_before


class TestHistoryAccuracy:
    """Property: Transaction history accurately reflects operations (Rules 11, 12)."""

    @given(
        initial_balance=initial_balance,
        num_transactions=st.integers(min_value=1, max_value=20),
    )
    def test_history_matches_successful_transactions(
        self,
        initial_balance: Decimal,
        num_transactions: int,
    ) -> None:
        """Property: Every successful transaction appears in history."""
        ledger = Ledger()
        ledger.create_account("account", initial_balance)

        successful_count = 0
        for i in range(num_transactions):
            amount = Decimal(str((i % 10) + 1)) * Decimal("10.00")
            try:
                ledger.deposit("account", amount)
                successful_count += 1
            except (InvalidAmountError, InvalidTransactionError):
                pass

        history = ledger.get_transaction_history("account")

        assert len(history) == successful_count

    @given(
        initial_balance=initial_balance,
        amounts=st.lists(small_amount, min_size=1, max_size=10),
    )
    def test_history_excludes_failed_transactions(
        self,
        initial_balance: Decimal,
        amounts: list,
    ) -> None:
        """Property: Failed transactions don't appear in history."""
        ledger = Ledger()
        ledger.create_account("account", initial_balance)

        history_before = len(ledger.get_transaction_history("account"))

        # Attempt a failed withdrawal
        overdraft_amount = initial_balance + Decimal("100.00")

        try:
            ledger.withdraw("account", overdraft_amount)
        except InsufficientFundsError:
            pass

        history_after = len(ledger.get_transaction_history("account"))

        # History should not have changed
        assert history_after == history_before


class TestDecimalPrecision:
    """Property: Decimal precision is maintained (Rule 15)."""

    @given(
        balance=st.decimals(
            min_value=Decimal("1.00"),
            max_value=Decimal("999.99"),
            places=2,
        ),
        amount=st.decimals(
            min_value=Decimal("0.01"),
            max_value=Decimal("999.99"),
            places=2,
        ),
    )
    def test_deposit_preserves_decimal_precision(
        self,
        balance: Decimal,
        amount: Decimal,
    ) -> None:
        """Property: Deposits maintain exact decimal precision."""
        ledger = Ledger()
        ledger.create_account("account", balance)

        ledger.deposit("account", amount)

        final_balance = ledger.get_balance("account")

        # Balance should be exactly calculable with Decimal
        expected = balance + amount
        assert final_balance == expected
        assert isinstance(final_balance, Decimal)

    @given(
        balance=st.decimals(
            min_value=Decimal("100.00"),
            max_value=Decimal("999.99"),
            places=2,
        ),
        amount=st.decimals(
            min_value=Decimal("0.01"),
            max_value=Decimal("99.99"),
            places=2,
        ),
    )
    def test_withdrawal_preserves_decimal_precision(
        self,
        balance: Decimal,
        amount: Decimal,
    ) -> None:
        """Property: Withdrawals maintain exact decimal precision."""
        ledger = Ledger()
        ledger.create_account("account", balance)

        assume(balance >= amount)

        ledger.withdraw("account", amount)

        final_balance = ledger.get_balance("account")

        # Balance should be exactly calculable with Decimal
        expected = balance - amount
        assert final_balance == expected
        assert isinstance(final_balance, Decimal)

    @given(
        source_balance=st.decimals(
            min_value=Decimal("100.00"),
            max_value=Decimal("999.99"),
            places=2,
        ),
        dest_balance=st.decimals(
            min_value=Decimal("1.00"),
            max_value=Decimal("999.99"),
            places=2,
        ),
        amount=st.decimals(
            min_value=Decimal("0.01"),
            max_value=Decimal("99.99"),
            places=2,
        ),
    )
    def test_transfer_preserves_decimal_precision(
        self,
        source_balance: Decimal,
        dest_balance: Decimal,
        amount: Decimal,
    ) -> None:
        """Property: Transfers maintain exact decimal precision."""
        ledger = Ledger()
        ledger.create_account("source", source_balance)
        ledger.create_account("dest", dest_balance)

        assume(source_balance >= amount)

        ledger.transfer("source", "dest", amount)

        source_final = ledger.get_balance("source")
        dest_final = ledger.get_balance("dest")

        # Balances should be exactly calculable
        expected_source = source_balance - amount
        expected_dest = dest_balance + amount

        assert source_final == expected_source
        assert dest_final == expected_dest
        assert isinstance(source_final, Decimal)
        assert isinstance(dest_final, Decimal)


class TestMultiAccountConsistency:
    """Property: Consistency is maintained across all accounts."""

    @given(
        num_accounts=st.integers(min_value=2, max_value=10),
        num_operations=st.integers(min_value=1, max_value=20),
    )
    def test_multi_account_consistency(
        self,
        num_accounts: int,
        num_operations: int,
    ) -> None:
        """Property: Consistency held across multiple accounts and operations."""
        ledger = Ledger()

        # Create accounts
        accounts = [f"ACC_{i}" for i in range(num_accounts)]
        for acc in accounts:
            ledger.create_account(acc, Decimal("1000.00"))

        # Perform random operations
        for _ in range(num_operations):
            try:
                acc = accounts[_ % len(accounts)]
                ledger.deposit(acc, Decimal("10.00"))
            except (InvalidAmountError, AccountNotFoundError):
                pass

        # Verify all accounts are consistent
        is_consistent, inconsistent = ledger.verify_consistency()
        assert is_consistent is True
        assert inconsistent == []
