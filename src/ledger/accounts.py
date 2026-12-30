"""
Account class managing individual account state and transaction history.

Each account maintains:
- A unique identifier
- Current balance
- Ledger entries (all historical debits and credits)
- Transaction history
"""

from decimal import Decimal
from typing import List, Optional
from datetime import datetime

from .transactions import Transaction, LedgerEntry


class Account:
    """An account holding monetary value and recording its transaction history.

    Attributes:
        account_id: Unique identifier for the account.
        balance: Current account balance.
        ledger_entries: All debit and credit entries for this account.
        transactions: All transactions affecting this account.
    """

    def __init__(self, account_id: str, initial_balance: Decimal = Decimal("0")) -> None:
        """Initialize an account.

        Args:
            account_id: Unique account identifier.
            initial_balance: Initial account balance (default 0).
        """
        self.account_id = account_id
        self.balance = Decimal(initial_balance)
        self.ledger_entries: List[LedgerEntry] = []
        self.transactions: List[Transaction] = []
        self.created_at = datetime.utcnow()
        
        # Create an initial ledger entry for the starting balance
        # This ensures consistency verification works (Rule 13)
        if initial_balance != Decimal("0"):
            initial_entry = LedgerEntry(account_id, Decimal(initial_balance), "initial_balance")
            self.ledger_entries.append(initial_entry)

    def add_ledger_entry(self, entry: LedgerEntry) -> None:
        """Add a ledger entry and update the balance.

        Args:
            entry: The ledger entry to add.
        """
        self.ledger_entries.append(entry)
        self.balance += entry.amount

    def add_transaction(self, transaction: Transaction) -> None:
        """Record a transaction affecting this account.

        Args:
            transaction: The transaction to record.
        """
        self.transactions.append(transaction)

    def get_balance(self) -> Decimal:
        """Get the current balance of the account.

        Returns:
            Current balance as Decimal.
        """
        return self.balance

    def get_balance_from_ledger(self) -> Decimal:
        """Calculate balance from ledger entries (verification method).

        This method recalculates the balance from scratch by summing all
        ledger entries. It should always match the recorded balance if
        the system is consistent (Rule 13).

        Returns:
            Sum of all ledger entries.
        """
        return sum(
            (entry.amount for entry in self.ledger_entries),
            Decimal("0"),
        )

    def get_transaction_history(self) -> List[Transaction]:
        """Get the transaction history for this account.

        Returns:
            List of all transactions affecting this account, in order.
        """
        return list(self.transactions)

    def get_ledger_entries(self) -> List[LedgerEntry]:
        """Get all ledger entries for this account.

        Returns:
            List of all ledger entries.
        """
        return list(self.ledger_entries)

    def verify_consistency(self) -> bool:
        """Verify that balance matches sum of ledger entries (Rule 13).

        Returns:
            True if balance matches ledger sum, False otherwise.
        """
        ledger_sum = self.get_balance_from_ledger()
        return self.balance == ledger_sum

    def __repr__(self) -> str:
        """Return string representation."""
        return f"Account({self.account_id}, balance={self.balance})"

    def __str__(self) -> str:
        """Return human-readable string."""
        return f"Account {self.account_id}: balance={self.balance}"
