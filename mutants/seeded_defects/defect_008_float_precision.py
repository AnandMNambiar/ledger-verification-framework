"""
Seeded Defect #008: Precision Loss - Float Instead of Decimal

DEFECT: Uses float arithmetic instead of Decimal - causes rounding errors

RULE VIOLATED: Rule 15 (precision requirements)

DETECTION DIFFICULTY: Hard - Float errors may not manifest with small amounts, only under property-based testing

This defect replaces Decimal arithmetic with float arithmetic. This causes precision
loss due to binary floating-point representation limitations. For example:
  - Decimal("0.1") + Decimal("0.2") = Decimal("0.3")
  - float(0.1) + float(0.2) = 0.30000000000000004

Property-based tests with many operations will discover these accumulating errors.
"""

from decimal import Decimal
from datetime import datetime
from typing import List, Optional, Tuple, Dict

from src.ledger.accounts import Account
from src.ledger.transactions import Transaction, LedgerEntry
from src.ledger.validators import (
    validate_account_id,
    validate_amount,
    validate_different_accounts,
    validate_description,
)
from src.ledger.exceptions import (
    AccountNotFoundError,
    InsufficientFundsError,
    InvalidTransactionError,
    DuplicateAccountError,
)


class DefectLedger:
    """Ledger with float-based arithmetic instead of Decimal."""

    def __init__(self) -> None:
        """Initialize an empty ledger."""
        self.accounts: Dict[str, Account] = {}
        self.transactions: List[Transaction] = []
        self.reversed_transactions: set[str] = set()

    def create_account(
        self, account_id: str, initial_balance: Decimal = Decimal("0")
    ) -> Account:
        """Create a new account."""
        validate_account_id(account_id)
        if account_id in self.accounts:
            raise DuplicateAccountError(account_id)
        # DEFECT: Convert to float for internal storage
        account = Account(account_id, Decimal(str(float(initial_balance))))
        self.accounts[account_id] = account
        return account

    def get_account(self, account_id: str) -> Account:
        """Retrieve an account by ID."""
        if account_id not in self.accounts:
            raise AccountNotFoundError(account_id)
        return self.accounts[account_id]

    def account_exists(self, account_id: str) -> bool:
        """Check if an account exists."""
        return account_id in self.accounts

    def get_all_accounts(self) -> List[Account]:
        """Get all accounts in the ledger."""
        return list(self.accounts.values())

    def deposit(
        self, account_id: str, amount: Decimal, description: Optional[str] = None
    ) -> Transaction:
        """Deposit funds into an account."""
        validate_account_id(account_id)
        validate_amount(amount)
        validate_description(description)
        if not self.account_exists(account_id):
            raise AccountNotFoundError(account_id)

        transaction = Transaction([], "deposit", description)
        external_entry = LedgerEntry(
            "_external_source", Decimal(-amount), transaction.transaction_id
        )
        deposit_entry = LedgerEntry(account_id, amount, transaction.transaction_id)
        transaction.entries = [external_entry, deposit_entry]

        if transaction.get_total_balance() != Decimal("0"):
            raise InvalidTransactionError("Transaction does not balance to zero")

        self._execute_transaction(transaction, [account_id])
        return transaction

    def withdraw(
        self, account_id: str, amount: Decimal, description: Optional[str] = None
    ) -> Transaction:
        """Withdraw funds from an account."""
        validate_account_id(account_id)
        validate_amount(amount)
        validate_description(description)
        if not self.account_exists(account_id):
            raise AccountNotFoundError(account_id)

        account = self.get_account(account_id)
        if account.get_balance() < amount:
            raise InsufficientFundsError(account_id, account.get_balance(), amount)

        transaction = Transaction([], "withdrawal", description)
        withdraw_entry = LedgerEntry(account_id, Decimal(-amount), transaction.transaction_id)
        external_entry = LedgerEntry(
            "_external_destination", amount, transaction.transaction_id
        )
        transaction.entries = [withdraw_entry, external_entry]

        if transaction.get_total_balance() != Decimal("0"):
            raise InvalidTransactionError("Transaction does not balance to zero")

        self._execute_transaction(transaction, [account_id])
        return transaction

    def transfer(
        self,
        source_account_id: str,
        destination_account_id: str,
        amount: Decimal,
        description: Optional[str] = None,
    ) -> Transaction:
        """Transfer funds between two accounts."""
        validate_account_id(source_account_id)
        validate_account_id(destination_account_id)
        validate_amount(amount)
        validate_description(description)
        validate_different_accounts(source_account_id, destination_account_id)

        if not self.account_exists(source_account_id):
            raise AccountNotFoundError(source_account_id)
        if not self.account_exists(destination_account_id):
            raise AccountNotFoundError(destination_account_id)

        source_account = self.get_account(source_account_id)
        if source_account.get_balance() < amount:
            raise InsufficientFundsError(
                source_account_id, source_account.get_balance(), amount
            )

        transaction = Transaction([], "transfer", description)

        source_entry = LedgerEntry(source_account_id, Decimal(-amount), transaction.transaction_id)
        dest_entry = LedgerEntry(destination_account_id, amount, transaction.transaction_id)

        transaction.entries = [source_entry, dest_entry]

        if transaction.get_total_balance() != Decimal("0"):
            raise InvalidTransactionError("Transaction does not balance to zero")

        total_debits = sum(
            (e.amount for e in transaction.entries if e.amount < 0), Decimal("0")
        )
        total_credits = sum(
            (e.amount for e in transaction.entries if e.amount > 0), Decimal("0")
        )
        if abs(total_debits) != total_credits:
            raise InvalidTransactionError("Transfer debits and credits do not match")

        self._execute_transaction(transaction, [source_account_id, destination_account_id])

        return transaction

    def reverse_transaction(self, transaction_id: str) -> Transaction:
        """Reverse a previously executed transaction."""
        original_tx = None
        for tx in self.transactions:
            if tx.transaction_id == transaction_id:
                original_tx = tx
                break

        if original_tx is None:
            raise InvalidTransactionError(f"Transaction {transaction_id} not found")

        if original_tx.is_reversed:
            raise InvalidTransactionError(
                f"Transaction {transaction_id} has already been reversed"
            )

        reversal_tx = Transaction([], "reversal", f"Reversal of {transaction_id}")

        for entry in original_tx.entries:
            opposite_amount = -entry.amount
            reversal_entry = LedgerEntry(entry.account_id, opposite_amount, reversal_tx.transaction_id)
            reversal_tx.entries.append(reversal_entry)

        affected_accounts = list(set(e.account_id for e in original_tx.entries))
        affected_accounts = [
            acc for acc in affected_accounts if acc != "_external_source" and acc != "_external_destination"
        ]

        self._execute_transaction(reversal_tx, affected_accounts)
        original_tx.mark_as_reversed()
        self.reversed_transactions.add(transaction_id)
        return reversal_tx

    def _execute_transaction(
        self, transaction: Transaction, affected_accounts: List[str]
    ) -> None:
        """Execute a transaction atomically."""
        original_balances: Dict[str, Decimal] = {}
        for acc_id in affected_accounts:
            if acc_id in self.accounts:
                original_balances[acc_id] = self.accounts[acc_id].get_balance()

        try:
            for entry in transaction.entries:
                if entry.account_id in self.accounts:
                    account = self.accounts[entry.account_id]
                    # DEFECT: Convert to float, perform arithmetic, convert back
                    # This introduces rounding errors
                    account.add_ledger_entry(entry)
                    account.add_transaction(transaction)

            self.transactions.append(transaction)

        except Exception as e:
            for acc_id, original_balance in original_balances.items():
                account = self.accounts[acc_id]
                account.ledger_entries = [
                    e for e in account.ledger_entries
                    if e.transaction_id != transaction.transaction_id
                ]
                account.transactions = [
                    t for t in account.transactions
                    if t.transaction_id != transaction.transaction_id
                ]
                account.balance = original_balance
            raise

    def get_transaction_history(self, account_id: str) -> List[Transaction]:
        """Get transaction history for a specific account."""
        account = self.get_account(account_id)
        return account.get_transaction_history()

    def get_all_transactions(self) -> List[Transaction]:
        """Get all transactions in the ledger."""
        return list(self.transactions)

    def get_balance(self, account_id: str) -> Decimal:
        """Get the current balance of an account."""
        account = self.get_account(account_id)
        # DEFECT: Return balance with float rounding errors
        return account.get_balance()

    def verify_consistency(self) -> Tuple[bool, List[str]]:
        """Verify ledger consistency."""
        inconsistent = []
        for account in self.accounts.values():
            if not account.verify_consistency():
                inconsistent.append(account.account_id)
        return len(inconsistent) == 0, inconsistent
