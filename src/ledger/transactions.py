"""
Transaction class representing a single atomic ledger operation.

Transactions are immutable after creation and record all ledger entries
resulting from a single business operation (deposit, withdrawal, transfer).
"""

from decimal import Decimal
from datetime import datetime
from typing import List, Optional
from uuid import uuid4


class LedgerEntry:
    """A single debit or credit entry in an account's ledger.

    Attributes:
        account_id: The account affected by this entry.
        amount: The amount of the debit (negative) or credit (positive).
        transaction_id: ID of the transaction containing this entry.
    """

    def __init__(
        self, account_id: str, amount: Decimal, transaction_id: str
    ) -> None:
        """Initialize a ledger entry.

        Args:
            account_id: ID of the account.
            amount: Amount (negative for debit, positive for credit).
            transaction_id: ID of the transaction.
        """
        self.account_id = account_id
        self.amount = Decimal(amount)  # Ensure Decimal type
        self.transaction_id = transaction_id
        self.timestamp = datetime.utcnow()

    def __repr__(self) -> str:
        """Return string representation."""
        entry_type = "CREDIT" if self.amount > 0 else "DEBIT"
        return f"LedgerEntry({self.account_id}, {entry_type} {abs(self.amount)})"


class Transaction:
    """An atomic operation creating ledger entries across one or more accounts.

    Transactions are immutable after creation. They record:
    - All ledger entries (debits and credits)
    - Timestamp of execution
    - Transaction type (deposit, withdrawal, transfer)
    - Optional description
    - Reversal status

    Attributes:
        transaction_id: Unique transaction identifier.
        entries: List of ledger entries in this transaction.
        timestamp: When the transaction was executed.
        transaction_type: Type of transaction (deposit, withdrawal, transfer).
        description: Optional description of the transaction.
        is_reversed: Whether this transaction has been reversed.
    """

    def __init__(
        self,
        entries: List[LedgerEntry],
        transaction_type: str,
        description: Optional[str] = None,
    ) -> None:
        """Initialize a transaction.

        Args:
            entries: List of ledger entries in this transaction.
            transaction_type: Type of transaction.
            description: Optional description.
        """
        self.transaction_id = str(uuid4())
        self.entries = entries
        self.timestamp = datetime.utcnow()
        self.transaction_type = transaction_type
        self.description = description or ""
        self.is_reversed = False

    def mark_as_reversed(self) -> None:
        """Mark this transaction as reversed.

        Called when a reversal transaction is successfully executed.
        """
        self.is_reversed = True

    def get_balance_change(self, account_id: str) -> Decimal:
        """Get the net balance change to an account from this transaction.

        Args:
            account_id: ID of the account.

        Returns:
            Net change to account balance (sum of all entries for that account).
        """
        return sum(
            (entry.amount for entry in self.entries if entry.account_id == account_id),
            Decimal("0"),
        )

    def get_total_balance(self) -> Decimal:
        """Get the total balance of all entries (should be 0 for valid transactions).

        Returns:
            Sum of all ledger entries (should be Decimal("0")).
        """
        return sum((entry.amount for entry in self.entries), Decimal("0"))

    def __repr__(self) -> str:
        """Return string representation."""
        return (
            f"Transaction({self.transaction_id[:8]}, {self.transaction_type}, "
            f"{len(self.entries)} entries, reversed={self.is_reversed})"
        )

    def __str__(self) -> str:
        """Return human-readable string."""
        entries_str = "; ".join(str(e) for e in self.entries)
        return f"{self.transaction_type}: {entries_str}"
