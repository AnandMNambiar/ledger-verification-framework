"""
Suite B: Independent property-based tests using Hypothesis.

These tests verify behavioral invariants from the specification without
depending on Suite A. They generate random valid and invalid inputs to
stress-test the ledger across a wide range of scenarios.

Key principle: These tests verify WHAT the system should do (from spec),
not HOW it currently does it.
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


# Custom strategies for generating test data

valid_account_id = st.text(
    alphabet=st.characters(blacklist_categories=("Cc", "Cs")),
    min_size=1,
    max_size=20
).filter(lambda x: x.strip() != "")

valid_amount = st.decimals(
    min_value=Decimal("0.01"),
    max_value=Decimal("999999.99"),
    places=2
)

invalid_amount = st.one_of(
    st.just(Decimal("0")),
    st.decimals(min_value=Decimal("-999999.99"), max_value=Decimal("-0.01"), places=2),
    st.decimals(min_value=Decimal("1000000"), places=2),
)

initial_balances = st.decimals(
    min_value=Decimal("0"),
    max_value=Decimal("999999.99"),
    places=2
)


class TestTransactionBalancing:
    """Property: Every valid transaction must balance to zero (Rule 1)."""

    @given(
        source_balance=initial_balances,
        dest_balance=initial_balances,
        amount=valid_amount,
    )
    def test_deposit_balances_to_zero(
        self, source_balance: Decimal, dest_balance: Decimal, amount: Decimal
    ) -> None:
        """Property: Deposits create entries that sum to zero."""
        ledger = Ledger()
        ledger.create_account("account", source_balance)

        transaction = ledger.deposit("account", amount)

        # Every transaction should have entries summing to zero
        assert transaction.get_total_balance() == Decimal("0")

    @given(
        source_balance=initial_balances,
        dest_balance=initial_balances,
        amount=valid_amount,
    )
    def test_withdrawal_balances_to_zero(
        self, source_balance: Decimal, dest_balance: Decimal, amount: Decimal
    ) -> None:
        """Property: Withdrawals create entries that sum to zero."""
        ledger = Ledger()
        ledger.create_account("account", source_balance)

        # Assume sufficient funds
        assume(source_balance >= amount)

        transaction = ledger.withdraw("account", amount)

        assert transaction.get_total_balance() == Decimal("0")

    @given(
        source_balance=initial_balances,
        dest_balance=initial_balances,
        amount=valid_amount,
    )
    def test_transfer_balances_to_zero(
        self, source_balance: Decimal, dest_balance: Decimal, amount: Decimal
    ) -> None:
        """Property: Transfers create entries that sum to zero."""
        ledger = Ledger()
        ledger.create_account("source", source_balance)
        ledger.create_account("dest", dest_balance)

        assume(source_balance >= amount)

        transaction = ledger.transfer("source", "dest", amount)

        assert transaction.get_total_balance() == Decimal("0")


class TestNoPartialUpdates:
    """Property: Rejected transactions never modify account state (Rule 2)."""

    @given(account_balance=initial_balances, amount=invalid_amount)
    def test_invalid_deposit_amount_does_not_change_balance(
        self, account_balance: Decimal, amount: Decimal
    ) -> None:
        """Property: Failed deposit validation leaves balance unchanged."""
        ledger = Ledger()
        ledger.create_account("account", account_balance)

        balance_before = ledger.get_balance("account")

        # Attempt invalid deposit
        with pytest.raises(InvalidAmountError):
            ledger.deposit("account", amount)

        balance_after = ledger.get_balance("account")

        assert balance_after == balance_before

    @given(
        source_balance=initial_balances,
        dest_balance=initial_balances,
        amount=valid_amount,
    )
    def test_overdraft_does_not_change_balance(
        self, source_balance: Decimal, dest_balance: Decimal, amount: Decimal
    ) -> None:
        """Property: Failed withdrawal due to insufficient funds leaves balance unchanged."""
        ledger = Ledger()
        ledger.create_account("source", source_balance)

        balance_before = ledger.get_balance("source")

        # Attempt withdrawal that exceeds balance
        assume(source_balance < amount)

        with pytest.raises(InsufficientFundsError):
            ledger.withdraw("source", amount)

        balance_after = ledger.get_balance("source")

        assert balance_after == balance_before

    @given(amount=valid_amount)
    def test_nonexistent_account_does_not_create_state(self, amount: Decimal) -> None:
        """Property: Failed transaction on nonexistent account creates no state."""
        ledger = Ledger()

        # Attempt deposit to nonexistent account
        with pytest.raises(AccountNotFoundError):
            ledger.deposit("nonexistent", amount)

        # Account should still not exist
        assert not ledger.account_exists("nonexistent")


class TestTransferConservation:
    """Property: Transfers maintain conservation of value (Rule 3)."""

    @given(
        source_balance=initial_balances,
        dest_balance=initial_balances,
        amount=valid_amount,
    )
    def test_transfer_conservation_of_value(
        self, source_balance: Decimal, dest_balance: Decimal, amount: Decimal
    ) -> None:
        """Property: Total system value is conserved during transfer."""
        ledger = Ledger()
        ledger.create_account("source", source_balance)
        ledger.create_account("dest", dest_balance)

        assume(source_balance >= amount)

        total_before = source_balance + dest_balance

        ledger.transfer("source", "dest", amount)

        total_after = ledger.get_balance("source") + ledger.get_balance("dest")

        assert total_after == total_before

    @given(
        source_balance=initial_balances,
        dest_balance=initial_balances,
        amount=valid_amount,
    )
    def test_transfer_amounts_are_equal(
        self, source_balance: Decimal, dest_balance: Decimal, amount: Decimal
    ) -> None:
        """Property: Amount debited equals amount credited in transfers."""
        ledger = Ledger()
        ledger.create_account("source", source_balance)
        ledger.create_account("dest", dest_balance)

        assume(source_balance >= amount)

        source_before = source_balance
        dest_before = dest_balance

        ledger.transfer("source", "dest", amount)

        source_after = ledger.get_balance("source")
        dest_after = ledger.get_balance("dest")

        # Source decreases by amount
        assert source_before - source_after == amount
        # Dest increases by amount
        assert dest_after - dest_before == amount


class TestOverdraftPrevention:
    """Property: Accounts cannot go negative (Rule 7)."""

    @given(
        balance=initial_balances,
        withdrawal_amount=valid_amount,
    )
    def test_withdrawal_does_not_overdraft(
        self, balance: Decimal, withdrawal_amount: Decimal
    ) -> None:
        """Property: Balance never goes negative after withdrawal."""
        ledger = Ledger()
        ledger.create_account("account", balance)

        assume(balance >= withdrawal_amount)

        ledger.withdraw("account", withdrawal_amount)

        final_balance = ledger.get_balance("account")

        assert final_balance >= Decimal("0")

    @given(
        source_balance=initial_balances,
        dest_balance=initial_balances,
        transfer_amount=valid_amount,
    )
    def test_transfer_does_not_overdraft_source(
        self,
        source_balance: Decimal,
        dest_balance: Decimal,
        transfer_amount: Decimal,
    ) -> None:
        """Property: Source balance never goes negative after transfer."""
        ledger = Ledger()
        ledger.create_account("source", source_balance)
        ledger.create_account("dest", dest_balance)

        assume(source_balance >= transfer_amount)

        ledger.transfer("source", "dest", transfer_amount)

        final_balance = ledger.get_balance("source")

        assert final_balance >= Decimal("0")


class TestReversalRestoration:
    """Property: Reversals completely restore prior state (Rule 9)."""

    @given(
        account_balance=initial_balances,
        deposit_amount=valid_amount,
    )
    def test_deposit_reversal_restores_balance(
        self, account_balance: Decimal, deposit_amount: Decimal
    ) -> None:
        """Property: Reversing a deposit returns balance to original."""
        ledger = Ledger()
        ledger.create_account("account", account_balance)

        balance_before = ledger.get_balance("account")

        # Deposit and immediately reverse
        deposit_tx = ledger.deposit("account", deposit_amount)
        ledger.reverse_transaction(deposit_tx.transaction_id)

        balance_after = ledger.get_balance("account")

        assert balance_after == balance_before

    @given(
        account_balance=initial_balances,
        withdrawal_amount=valid_amount,
    )
    def test_withdrawal_reversal_restores_balance(
        self, account_balance: Decimal, withdrawal_amount: Decimal
    ) -> None:
        """Property: Reversing a withdrawal returns balance to original."""
        ledger = Ledger()
        ledger.create_account("account", account_balance)

        assume(account_balance >= withdrawal_amount)

        balance_before = ledger.get_balance("account")

        # Withdraw and immediately reverse
        withdraw_tx = ledger.withdraw("account", withdrawal_amount)
        ledger.reverse_transaction(withdraw_tx.transaction_id)

        balance_after = ledger.get_balance("account")

        assert balance_after == balance_before

    @given(
        source_balance=initial_balances,
        dest_balance=initial_balances,
        transfer_amount=valid_amount,
    )
    def test_transfer_reversal_restores_balances(
        self,
        source_balance: Decimal,
        dest_balance: Decimal,
        transfer_amount: Decimal,
    ) -> None:
        """Property: Reversing a transfer returns both accounts to original."""
        ledger = Ledger()
        ledger.create_account("source", source_balance)
        ledger.create_account("dest", dest_balance)

        assume(source_balance >= transfer_amount)

        source_before = source_balance
        dest_before = dest_balance

        # Transfer and immediately reverse
        transfer_tx = ledger.transfer("source", "dest", transfer_amount)
        ledger.reverse_transaction(transfer_tx.transaction_id)

        source_after = ledger.get_balance("source")
        dest_after = ledger.get_balance("dest")

        assert source_after == source_before
        assert dest_after == dest_before


class TestReversalConstraints:
    """Property: Reversals have constraints (Rule 10)."""

    @given(account_balance=initial_balances, amount=valid_amount)
    def test_cannot_reverse_twice(
        self, account_balance: Decimal, amount: Decimal
    ) -> None:
        """Property: A transaction cannot be reversed more than once."""
        ledger = Ledger()
        ledger.create_account("account", account_balance)

        deposit_tx = ledger.deposit("account", amount)

        # Reverse once - should succeed
        ledger.reverse_transaction(deposit_tx.transaction_id)

        # Attempt to reverse again - should fail
        with pytest.raises(InvalidTransactionError):
            ledger.reverse_transaction(deposit_tx.transaction_id)


class TestBalanceConsistency:
    """Property: Balance always equals sum of ledger entries (Rule 13)."""

    @given(
        account_balance=initial_balances,
        num_deposits=st.integers(min_value=0, max_value=10),
    )
    def test_balance_consistency_after_deposits(
        self, account_balance: Decimal, num_deposits: int
    ) -> None:
        """Property: Balance consistency maintained across multiple deposits."""
        ledger = Ledger()
        ledger.create_account("account", account_balance)

        # Make random deposits
        for i in range(num_deposits):
            amount = Decimal(str(i + 1)) * Decimal("10.00")
            ledger.deposit("account", amount)

        # Verify consistency
        is_consistent, _ = ledger.verify_consistency()
        assert is_consistent is True

    @given(
        account_balance=initial_balances,
        num_operations=st.integers(min_value=0, max_value=10),
    )
    def test_balance_consistency_mixed_operations(
        self, account_balance: Decimal, num_operations: int
    ) -> None:
        """Property: Balance consistency maintained across mixed operations."""
        ledger = Ledger()
        ledger.create_account("account1", account_balance)
        ledger.create_account("account2", Decimal("1000.00"))

        # Perform mixed operations
        for i in range(num_operations):
            amount = Decimal(str((i % 10) + 1)) * Decimal("10.00")

            if i % 3 == 0:
                ledger.deposit("account1", amount)
            elif i % 3 == 1:
                # FIX: Check current balance, not initial balance
                current_balance = ledger.get_balance("account1")
                if current_balance >= amount:
                    ledger.withdraw("account1", amount)
            else:
                try:
                    ledger.transfer("account1", "account2", amount)
                except (InsufficientFundsError, InvalidTransactionError):
                    pass

        # Verify consistency
        is_consistent, _ = ledger.verify_consistency()
        assert is_consistent is True


class TestValidationRules:
    """Property: Validation rules are enforced (Rules 5, 6, 14)."""

    @given(account_balance=initial_balances)
    def test_zero_amount_always_rejected(self, account_balance: Decimal) -> None:
        """Property: Zero-amount transactions are always rejected."""
        ledger = Ledger()
        ledger.create_account("account", account_balance)

        with pytest.raises(InvalidAmountError):
            ledger.deposit("account", Decimal("0"))

        with pytest.raises(InvalidAmountError):
            ledger.withdraw("account", Decimal("0"))

    @given(
        source_balance=initial_balances,
        dest_balance=initial_balances,
        amount=valid_amount,
    )
    def test_self_transfer_always_rejected(
        self, source_balance: Decimal, dest_balance: Decimal, amount: Decimal
    ) -> None:
        """Property: Self-transfers are always rejected."""
        ledger = Ledger()
        ledger.create_account("account", source_balance)

        with pytest.raises(InvalidTransactionError):
            ledger.transfer("account", "account", amount)

    @given(amount=st.decimals(
        min_value=Decimal("-999999.99"),
        max_value=Decimal("-0.01"),
        places=2
    ))
    def test_negative_amount_always_rejected(self, amount: Decimal) -> None:
        """Property: Negative amounts are always rejected."""
        ledger = Ledger()
        ledger.create_account("account", Decimal("1000"))

        with pytest.raises(InvalidAmountError):
            ledger.deposit("account", amount)
