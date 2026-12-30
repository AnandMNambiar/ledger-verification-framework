"""
Suite B: Property-based tests to activate seeded defects.

These tests use Hypothesis to generate varied scenarios that target
each of the 8 seeded defects. They are designed independently to avoid
copying implementation logic and to verify specification compliance.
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
    DuplicateAccountError,
)


# Custom strategies for property-based testing

valid_account_id = st.text(
    alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    min_size=1,
    max_size=10
)

valid_positive_amount = st.decimals(
    min_value=Decimal("0.01"),
    max_value=Decimal("99999.99"),
    places=2
)

valid_balance = st.decimals(
    min_value=Decimal("0"),
    max_value=Decimal("99999.99"),
    places=2
)

negative_amount = st.decimals(
    min_value=Decimal("-99999.99"),
    max_value=Decimal("-0.01"),
    places=2
)

zero_or_negative = st.one_of(
    st.just(Decimal("0")),
    negative_amount
)


class TestDefect001BoundaryWithdrawals:
    """
    Property: Withdrawal amount validation must be exact (not off by 1).
    
    This tests that the balance check is performed correctly, without
    off-by-one errors.
    """

    @given(
        balance=valid_balance,
        withdrawal_percent=st.floats(min_value=0.0, max_value=1.0),
    )
    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    def test_withdrawal_at_boundary_conditions(
        self, balance: Decimal, withdrawal_percent: float
    ) -> None:
        """Property: Exact balance withdrawal succeeds, over-limit fails."""
        ledger = Ledger()
        ledger.create_account("ACCT", balance)

        # Calculate withdrawal amount as a percentage of balance
        withdrawal_amount = (balance * Decimal(str(withdrawal_percent))).quantize(
            Decimal("0.01")
        )
        assume(withdrawal_amount > Decimal("0"))
        assume(balance >= withdrawal_amount)

        # Withdrawal within limit should succeed
        ledger.withdraw("ACCT", withdrawal_amount)
        remaining = ledger.get_balance("ACCT")

        # Try to withdraw the remaining amount - should succeed
        if remaining > Decimal("0"):
            ledger.withdraw("ACCT", remaining)
            assert ledger.get_balance("ACCT") == Decimal("0")

    @given(balance=valid_balance, excess=valid_positive_amount)
    @settings(max_examples=100)
    def test_withdrawal_rejection_at_exact_overdraft(
        self, balance: Decimal, excess: Decimal
    ) -> None:
        """Property: Withdrawal amount > balance must be rejected."""
        ledger = Ledger()
        ledger.create_account("ACCT", balance)

        withdrawal_amount = balance + excess
        balance_before = ledger.get_balance("ACCT")

        with pytest.raises(InsufficientFundsError):
            ledger.withdraw("ACCT", withdrawal_amount)

        # Balance must not change
        assert ledger.get_balance("ACCT") == balance_before


class TestDefect002DuplicateAccounts:
    """
    Property: Account IDs must be unique within a ledger.
    
    This property verifies that attempting to create duplicate accounts
    is always rejected.
    """

    @given(
        account_id=valid_account_id,
        balance1=valid_balance,
        balance2=valid_balance,
    )
    @settings(max_examples=50)
    def test_duplicate_account_creation_always_rejected(
        self, account_id: str, balance1: Decimal, balance2: Decimal
    ) -> None:
        """Property: Second creation of same account ID is rejected."""
        ledger = Ledger()
        ledger.create_account(account_id, balance1)

        # Attempting to create duplicate should raise error
        with pytest.raises(DuplicateAccountError):
            ledger.create_account(account_id, balance2)

    @given(
        accounts=st.lists(
            st.tuples(valid_account_id, valid_balance),
            min_size=2,
            max_size=10,
            unique_by=lambda x: x[0],
        ),
    )
    @settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow])
    def test_many_unique_accounts_all_created(self, accounts) -> None:
        """Property: All unique account IDs can be created."""
        ledger = Ledger()

        for account_id, balance in accounts:
            ledger.create_account(account_id, balance)

        # All accounts should exist with correct balances
        for account_id, balance in accounts:
            assert ledger.account_exists(account_id)
            assert ledger.get_balance(account_id) == balance

        # Total account count should match
        assert len(ledger.get_all_accounts()) == len(accounts)


class TestDefect003TransferSymmetry:
    """
    Property: Transfers must maintain symmetry - source loses X, dest gains X.
    
    This verifies the fundamental double-entry bookkeeping principle.
    """

    @given(
        source_balance=valid_balance,
        dest_balance=valid_balance,
        transfer_amount=valid_positive_amount,
    )
    @settings(max_examples=100)
    def test_transfer_maintains_total_value(
        self, source_balance: Decimal, dest_balance: Decimal, transfer_amount: Decimal
    ) -> None:
        """Property: Transfer amount lost by source equals amount gained by dest."""
        ledger = Ledger()
        ledger.create_account("SOURCE", source_balance)
        ledger.create_account("DEST", dest_balance)

        assume(source_balance >= transfer_amount)

        total_before = source_balance + dest_balance

        ledger.transfer("SOURCE", "DEST", transfer_amount)

        total_after = ledger.get_balance("SOURCE") + ledger.get_balance("DEST")

        # Total value must be conserved
        assert total_after == total_before

    @given(
        source_balance=valid_balance,
        dest_balance=valid_balance,
        transfer_amount=valid_positive_amount,
    )
    @settings(max_examples=100)
    def test_transfer_amounts_are_symmetric(
        self, source_balance: Decimal, dest_balance: Decimal, transfer_amount: Decimal
    ) -> None:
        """Property: Source decreases by X, destination increases by X."""
        ledger = Ledger()
        ledger.create_account("A", source_balance)
        ledger.create_account("B", dest_balance)

        assume(source_balance >= transfer_amount)

        ledger.transfer("A", "B", transfer_amount)

        # Source loses exactly amount
        assert ledger.get_balance("A") == source_balance - transfer_amount

        # Destination gains exactly amount
        assert ledger.get_balance("B") == dest_balance + transfer_amount


class TestDefect004Atomicity:
    """
    Property: Failed transactions must not modify any account balance.
    
    This verifies that transactions are atomic - either all succeed or none.
    """

    @given(
        balance1=valid_balance,
        balance2=valid_balance,
        invalid_amount=zero_or_negative,
    )
    @settings(max_examples=50)
    def test_failed_deposit_leaves_balance_unchanged(
        self, balance1: Decimal, balance2: Decimal, invalid_amount: Decimal
    ) -> None:
        """Property: Invalid deposit never changes account balance."""
        ledger = Ledger()
        ledger.create_account("ACCT", balance1)

        balance_before = ledger.get_balance("ACCT")

        try:
            ledger.deposit("ACCT", invalid_amount)
        except (InvalidAmountError, ValueError):
            pass

        balance_after = ledger.get_balance("ACCT")
        assert balance_after == balance_before

    @given(
        source_balance=valid_balance,
        dest_balance=valid_balance,
        excess=valid_positive_amount,
    )
    @settings(max_examples=50)
    def test_failed_transfer_leaves_both_unchanged(
        self, source_balance: Decimal, dest_balance: Decimal, excess: Decimal
    ) -> None:
        """Property: Failed transfer leaves both accounts unchanged."""
        ledger = Ledger()
        ledger.create_account("SOURCE", source_balance)
        ledger.create_account("DEST", dest_balance)

        source_before = ledger.get_balance("SOURCE")
        dest_before = ledger.get_balance("DEST")

        # Attempt transfer exceeding source balance
        try:
            ledger.transfer("SOURCE", "DEST", source_balance + excess)
        except InsufficientFundsError:
            pass

        assert ledger.get_balance("SOURCE") == source_before
        assert ledger.get_balance("DEST") == dest_before


class TestDefect005NegativeAmountValidation:
    """
    Property: All transaction types must reject negative amounts.
    
    This verifies that negative amounts are caught during validation.
    """

    @given(
        balance=valid_balance,
        negative_amount=negative_amount,
    )
    @settings(max_examples=50)
    def test_deposit_rejects_all_negative_amounts(
        self, balance: Decimal, negative_amount: Decimal
    ) -> None:
        """Property: Negative deposit amounts always rejected."""
        ledger = Ledger()
        ledger.create_account("ACCT", balance)

        with pytest.raises(InvalidAmountError):
            ledger.deposit("ACCT", negative_amount)

    @given(
        balance=valid_balance,
        negative_amount=negative_amount,
    )
    @settings(max_examples=50)
    def test_withdrawal_rejects_all_negative_amounts(
        self, balance: Decimal, negative_amount: Decimal
    ) -> None:
        """Property: Negative withdrawal amounts always rejected."""
        ledger = Ledger()
        ledger.create_account("ACCT", balance)

        with pytest.raises(InvalidAmountError):
            ledger.withdraw("ACCT", negative_amount)

    @given(
        source_balance=valid_balance,
        dest_balance=valid_balance,
        negative_amount=negative_amount,
    )
    @settings(max_examples=50)
    def test_transfer_rejects_all_negative_amounts(
        self, source_balance: Decimal, dest_balance: Decimal, negative_amount: Decimal
    ) -> None:
        """Property: Negative transfer amounts always rejected."""
        ledger = Ledger()
        ledger.create_account("SOURCE", source_balance)
        ledger.create_account("DEST", dest_balance)

        with pytest.raises(InvalidAmountError):
            ledger.transfer("SOURCE", "DEST", negative_amount)


class TestDefect006ReversalRestoration:
    """
    Property: Reversing a transaction restores exact original balances.
    
    This verifies that reversals completely undo the effects of transactions.
    """

    @given(
        source_balance=valid_balance,
        dest_balance=valid_balance,
        transfer_amount=valid_positive_amount,
    )
    @settings(max_examples=100)
    def test_reversal_restores_exact_original_state(
        self, source_balance: Decimal, dest_balance: Decimal, transfer_amount: Decimal
    ) -> None:
        """Property: After reversal, balances equal original values."""
        ledger = Ledger()
        ledger.create_account("A", source_balance)
        ledger.create_account("B", dest_balance)

        assume(source_balance >= transfer_amount)

        # Execute transfer
        transaction = ledger.transfer("A", "B", transfer_amount)

        # Reverse it
        ledger.reverse_transaction(transaction.transaction_id)

        # Balances must be restored exactly
        assert ledger.get_balance("A") == source_balance
        assert ledger.get_balance("B") == dest_balance

    @given(
        balance=valid_balance,
        deposit_amount=valid_positive_amount,
    )
    @settings(max_examples=100)
    def test_deposit_reversal_restores_balance(
        self, balance: Decimal, deposit_amount: Decimal
    ) -> None:
        """Property: Reversing deposit restores original balance."""
        ledger = Ledger()
        ledger.create_account("ACCT", balance)

        transaction = ledger.deposit("ACCT", deposit_amount)
        ledger.reverse_transaction(transaction.transaction_id)

        assert ledger.get_balance("ACCT") == balance

    @given(
        balance=valid_balance,
        withdrawal_percent=st.floats(min_value=0.0, max_value=1.0),
    )
    @settings(max_examples=100)
    def test_withdrawal_reversal_restores_balance(
        self, balance: Decimal, withdrawal_percent: float
    ) -> None:
        """Property: Reversing withdrawal restores original balance."""
        ledger = Ledger()
        ledger.create_account("ACCT", balance)

        withdrawal_amount = (balance * Decimal(str(withdrawal_percent))).quantize(
            Decimal("0.01")
        )
        assume(withdrawal_amount > Decimal("0"))

        transaction = ledger.withdraw("ACCT", withdrawal_amount)
        ledger.reverse_transaction(transaction.transaction_id)

        assert ledger.get_balance("ACCT") == balance


class TestDefect007ExactBalanceChanges:
    """
    Property: Operations must change balance by exactly the specified amount.
    
    This verifies that operations produce exact expected results, not duplicated.
    """

    @given(
        balance=valid_balance,
        deposit_amount=valid_positive_amount,
    )
    @settings(max_examples=100)
    def test_deposit_increases_balance_exactly(
        self, balance: Decimal, deposit_amount: Decimal
    ) -> None:
        """Property: Deposit increases balance by exactly amount."""
        ledger = Ledger()
        ledger.create_account("ACCT", balance)

        ledger.deposit("ACCT", deposit_amount)

        expected = balance + deposit_amount
        assert ledger.get_balance("ACCT") == expected

    @given(
        balance=valid_balance,
        withdrawal_percent=st.floats(min_value=0.0, max_value=1.0),
    )
    @settings(max_examples=100)
    def test_withdrawal_decreases_balance_exactly(
        self, balance: Decimal, withdrawal_percent: float
    ) -> None:
        """Property: Withdrawal decreases balance by exactly amount."""
        ledger = Ledger()
        ledger.create_account("ACCT", balance)

        withdrawal_amount = (balance * Decimal(str(withdrawal_percent))).quantize(
            Decimal("0.01")
        )
        assume(withdrawal_amount > Decimal("0"))

        ledger.withdraw("ACCT", withdrawal_amount)

        expected = balance - withdrawal_amount
        assert ledger.get_balance("ACCT") == expected

    @given(
        amounts=st.lists(
            valid_positive_amount,
            min_size=1,
            max_size=20,
        ),
    )
    @settings(max_examples=50)
    def test_sequential_deposits_sum_correctly(self, amounts) -> None:
        """Property: Sequential deposits sum to expected total."""
        ledger = Ledger()
        ledger.create_account("ACCT", Decimal("0"))

        for amount in amounts:
            ledger.deposit("ACCT", amount)

        expected_total = sum(amounts, Decimal("0"))
        assert ledger.get_balance("ACCT") == expected_total


class TestDefect008DecimalPrecision:
    """
    Property: All monetary values must maintain exact Decimal precision.
    
    This verifies that operations don't lose precision through float arithmetic.
    """

    @given(
        amounts=st.lists(
            st.decimals(
                min_value=Decimal("0.01"),
                max_value=Decimal("99999.99"),
                places=2,
            ),
            min_size=1,
            max_size=50,
        ),
    )
    @settings(max_examples=100)
    def test_many_deposits_maintain_precision(self, amounts) -> None:
        """Property: Many deposits with cents maintain exact precision."""
        ledger = Ledger()
        ledger.create_account("ACCT", Decimal("0"))

        for amount in amounts:
            ledger.deposit("ACCT", amount)

        # Must equal exactly, not rounded
        expected = sum(amounts, Decimal("0"))
        actual = ledger.get_balance("ACCT")

        assert actual == expected
        assert isinstance(actual, Decimal)

    @given(
        balance=valid_balance,
        withdrawals=st.lists(
            valid_positive_amount,
            min_size=1,
            max_size=20,
        ),
    )
    @settings(max_examples=100)
    def test_many_withdrawals_maintain_precision(
        self, balance: Decimal, withdrawals
    ) -> None:
        """Property: Many withdrawals with cents maintain precision."""
        ledger = Ledger()
        ledger.create_account("ACCT", balance)

        total_withdrawal = sum(withdrawals, Decimal("0"))
        assume(balance >= total_withdrawal)

        for amount in withdrawals:
            ledger.withdraw("ACCT", amount)

        expected = balance - total_withdrawal
        actual = ledger.get_balance("ACCT")

        assert actual == expected
        assert isinstance(actual, Decimal)

    @given(
        source_balance=valid_balance,
        dest_balance=valid_balance,
        transfers=st.lists(
            valid_positive_amount,
            min_size=1,
            max_size=10,
        ),
    )
    @settings(max_examples=50)
    def test_multiple_transfers_maintain_precision(
        self, source_balance: Decimal, dest_balance: Decimal, transfers
    ) -> None:
        """Property: Multiple transfers maintain precision."""
        ledger = Ledger()
        ledger.create_account("SOURCE", source_balance)
        ledger.create_account("DEST", dest_balance)

        total_transfer = sum(transfers, Decimal("0"))
        assume(source_balance >= total_transfer)

        for amount in transfers:
            ledger.transfer("SOURCE", "DEST", amount)

        expected_source = source_balance - total_transfer
        expected_dest = dest_balance + total_transfer

        assert ledger.get_balance("SOURCE") == expected_source
        assert ledger.get_balance("DEST") == expected_dest
