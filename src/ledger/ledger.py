"""
Core ledger orchestration and transaction management.

The Ledger class manages:
- Account creation and retrieval
- Transaction execution (deposits, withdrawals, transfers)
- Transaction history
- Transaction reversal
- Consistency verification
"""

from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from .accounts import Account
from .transactions import Transaction, LedgerEntry
from .validators import (
    validate_account_id,
    validate_amount,
    validate_different_accounts,
    validate_description,
    validate_initial_balance,
)
from .exceptions import (
    AccountNotFoundError,
    InsufficientFundsError,
    InvalidTransactionError,
    DuplicateAccountError,
)


class Ledger:
    """A double-entry accounting ledger managing accounts and transactions.

    The ledger maintains:
    - All accounts in the system
    - Complete transaction history
    - Reversal tracking
    - Consistency invariants

    All transactions are atomic: either all updates succeed or all rollback.
    """

    def __init__(self) -> None:
        """Initialize an empty ledger."""
        self.accounts: Dict[str, Account] = {}
        self.transactions: List[Transaction] = []
        self.reversed_transactions: set[str] = set()

    # Account Management

    def create_account(
        self, account_id: str, initial_balance: Decimal = Decimal("0")
    ) -> Account:
        """Create a new account in the ledger.

        Args:
            account_id: Unique identifier for the account.
            initial_balance: Initial balance (default 0). Must be Decimal type with max 2 decimal places.

        Returns:
            The created Account object.

        Raises:
            DuplicateAccountError: If account already exists.
            InvalidTransactionError: If account_id is invalid.
            InvalidAmountError: If initial_balance is invalid (must be Decimal, non-negative, 2 decimal places max).
        """
        validate_account_id(account_id)
        validate_initial_balance(initial_balance)

        if account_id in self.accounts:
            raise DuplicateAccountError(account_id)

        account = Account(account_id, initial_balance)
        self.accounts[account_id] = account
        return account

    def get_account(self, account_id: str) -> Account:
        """Retrieve an account by ID.

        Args:
            account_id: The account identifier.

        Returns:
            The Account object.

        Raises:
            AccountNotFoundError: If account does not exist.
        """
        if account_id not in self.accounts:
            raise AccountNotFoundError(account_id)
        return self.accounts[account_id]

    def account_exists(self, account_id: str) -> bool:
        """Check if an account exists.

        Args:
            account_id: The account identifier.

        Returns:
            True if account exists, False otherwise.
        """
        return account_id in self.accounts

    def get_all_accounts(self) -> List[Account]:
        """Get all accounts in the ledger.

        Returns:
            List of all Account objects.
        """
        return list(self.accounts.values())

    # Transaction Operations

    def deposit(
        self, account_id: str, amount: Decimal, description: Optional[str] = None
    ) -> Transaction:
        """Deposit funds into an account (externally sourced).

        A deposit is modeled as:
        - Credit to the target account
        - Corresponding debit to an external source

        Args:
            account_id: The account to deposit into.
            amount: The amount to deposit.
            description: Optional transaction description.

        Returns:
            The executed Transaction object.

        Raises:
            AccountNotFoundError: If account does not exist (Rule 4).
            InvalidAmountError: If amount is invalid (Rules 5, 6, 15).
            InvalidTransactionError: If transaction is otherwise invalid.
        """
        # Validate inputs
        validate_account_id(account_id)
        validate_amount(amount)
        validate_description(description)

        # Check account exists (Rule 4)
        if not self.account_exists(account_id):
            raise AccountNotFoundError(account_id)

        # Create transaction with two entries
        # Debit external source, credit target account
        transaction = Transaction([], "deposit", description)

        external_entry = LedgerEntry(
            "_external_source", Decimal(-amount), transaction.transaction_id
        )
        deposit_entry = LedgerEntry(account_id, amount, transaction.transaction_id)

        transaction.entries = [external_entry, deposit_entry]

        # Verify balance (Rule 1)
        if transaction.get_total_balance() != Decimal("0"):
            raise InvalidTransactionError("Transaction does not balance to zero")

        # Execute atomically
        self._execute_transaction(transaction, [account_id])

        return transaction

    def withdraw(
        self, account_id: str, amount: Decimal, description: Optional[str] = None
    ) -> Transaction:
        """Withdraw funds from an account (externally disbursed).

        A withdrawal is modeled as:
        - Debit to the source account
        - Corresponding credit to an external destination

        Args:
            account_id: The account to withdraw from.
            amount: The amount to withdraw.
            description: Optional transaction description.

        Returns:
            The executed Transaction object.

        Raises:
            AccountNotFoundError: If account does not exist (Rule 4).
            InvalidAmountError: If amount is invalid (Rules 5, 6, 15).
            InsufficientFundsError: If account cannot be overdrawn (Rule 7).
            InvalidTransactionError: If transaction is otherwise invalid.
        """
        # Validate inputs
        validate_account_id(account_id)
        validate_amount(amount)
        validate_description(description)

        # Check account exists (Rule 4)
        if not self.account_exists(account_id):
            raise AccountNotFoundError(account_id)

        # Check sufficient funds (Rule 7)
        account = self.get_account(account_id)
        if account.get_balance() < amount:
            raise InsufficientFundsError(account_id, account.get_balance(), amount)

        # Create transaction
        transaction = Transaction([], "withdrawal", description)

        withdraw_entry = LedgerEntry(account_id, Decimal(-amount), transaction.transaction_id)
        external_entry = LedgerEntry(
            "_external_destination", amount, transaction.transaction_id
        )

        transaction.entries = [withdraw_entry, external_entry]

        # Verify balance (Rule 1)
        if transaction.get_total_balance() != Decimal("0"):
            raise InvalidTransactionError("Transaction does not balance to zero")

        # Execute atomically
        self._execute_transaction(transaction, [account_id])

        return transaction

    def transfer(
        self,
        source_account_id: str,
        destination_account_id: str,
        amount: Decimal,
        description: Optional[str] = None,
    ) -> Transaction:
        """Transfer funds between two accounts.

        A transfer is modeled as:
        - Debit from source account
        - Credit to destination account

        Args:
            source_account_id: ID of account to transfer from.
            destination_account_id: ID of account to transfer to.
            amount: The amount to transfer.
            description: Optional transaction description.

        Returns:
            The executed Transaction object.

        Raises:
            AccountNotFoundError: If either account does not exist (Rule 4).
            InvalidAmountError: If amount is invalid (Rules 5, 6, 15).
            InsufficientFundsError: If source account cannot be overdrawn (Rule 7).
            InvalidTransactionError: If accounts are same (Rule 14) or otherwise invalid.
        """
        # Validate inputs
        validate_account_id(source_account_id)
        validate_account_id(destination_account_id)
        validate_amount(amount)
        validate_description(description)

        # Check different accounts (Rule 14)
        validate_different_accounts(source_account_id, destination_account_id)

        # Check both accounts exist (Rule 4)
        if not self.account_exists(source_account_id):
            raise AccountNotFoundError(source_account_id)
        if not self.account_exists(destination_account_id):
            raise AccountNotFoundError(destination_account_id)

        # Check sufficient funds (Rule 7)
        source_account = self.get_account(source_account_id)
        if source_account.get_balance() < amount:
            raise InsufficientFundsError(
                source_account_id, source_account.get_balance(), amount
            )

        # Create transaction
        transaction = Transaction([], "transfer", description)

        source_entry = LedgerEntry(source_account_id, Decimal(-amount), transaction.transaction_id)
        dest_entry = LedgerEntry(destination_account_id, amount, transaction.transaction_id)

        transaction.entries = [source_entry, dest_entry]

        # Verify balance (Rule 1) and equal amounts (Rule 3)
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

        # Execute atomically
        self._execute_transaction(transaction, [source_account_id, destination_account_id])

        return transaction

    # Transaction History and Reversal

    def reverse_transaction(self, transaction_id: str) -> Transaction:
        """Reverse a previously executed transaction.

        Reversal creates a new transaction that undoes the effects of the original.
        The original transaction is marked as reversed (Rule 10).

        Args:
            transaction_id: ID of the transaction to reverse.

        Returns:
            The reversal Transaction object.

        Raises:
            InvalidTransactionError: If transaction cannot be reversed.
        """
        # Find the original transaction
        original_tx = None
        for tx in self.transactions:
            if tx.transaction_id == transaction_id:
                original_tx = tx
                break

        if original_tx is None:
            raise InvalidTransactionError(f"Transaction {transaction_id} not found")

        # Check if already reversed (Rule 10)
        if original_tx.is_reversed:
            raise InvalidTransactionError(
                f"Transaction {transaction_id} has already been reversed"
            )

        # Create reversal transaction with opposite entries
        reversal_tx = Transaction([], "reversal", f"Reversal of {transaction_id}")

        for entry in original_tx.entries:
            # Create opposite entry
            opposite_amount = -entry.amount
            reversal_entry = LedgerEntry(entry.account_id, opposite_amount, reversal_tx.transaction_id)
            reversal_tx.entries.append(reversal_entry)

        # Execute reversal (Rule 9)
        affected_accounts = list(set(e.account_id for e in original_tx.entries))
        affected_accounts = [
            acc for acc in affected_accounts if acc != "_external_source" and acc != "_external_destination"
        ]

        self._execute_transaction(reversal_tx, affected_accounts)

        # Mark original as reversed (Rule 10)
        original_tx.mark_as_reversed()
        self.reversed_transactions.add(transaction_id)

        return reversal_tx

    def _execute_transaction(
        self, transaction: Transaction, affected_accounts: List[str]
    ) -> None:
        """Execute a transaction atomically.

        If any step fails, the entire transaction is rolled back.
        This ensures atomicity (Rule 8).

        Args:
            transaction: The transaction to execute.
            affected_accounts: List of account IDs affected by the transaction.

        Raises:
            Various exceptions if validation fails (causes rollback).
        """
        # Store original balances for rollback (Rule 2)
        original_balances: Dict[str, Decimal] = {}
        for acc_id in affected_accounts:
            if acc_id in self.accounts:
                original_balances[acc_id] = self.accounts[acc_id].get_balance()

        try:
            # Apply all entries
            for entry in transaction.entries:
                # Only add to real accounts (not external sources/destinations)
                if entry.account_id in self.accounts:
                    account = self.accounts[entry.account_id]
                    account.add_ledger_entry(entry)
                    account.add_transaction(transaction)

            # Record transaction in ledger history
            self.transactions.append(transaction)

        except Exception as e:
            # Rollback: restore original balances (Rule 2, Rule 8)
            for acc_id, original_balance in original_balances.items():
                account = self.accounts[acc_id]
                # Clear entries added in this failed transaction
                account.ledger_entries = [
                    e for e in account.ledger_entries
                    if e.transaction_id != transaction.transaction_id
                ]
                account.transactions = [
                    t for t in account.transactions
                    if t.transaction_id != transaction.transaction_id
                ]
                account.balance = original_balance

            # Re-raise the exception
            raise

    # Query and Reporting

    def get_transaction_history(self, account_id: str) -> List[Transaction]:
        """Get transaction history for a specific account.

        Returns only successful transactions (Rule 11, Rule 12).

        Args:
            account_id: The account ID.

        Returns:
            List of transactions affecting the account.

        Raises:
            AccountNotFoundError: If account does not exist.
        """
        account = self.get_account(account_id)
        return account.get_transaction_history()

    def get_all_transactions(self) -> List[Transaction]:
        """Get all transactions in the ledger.

        Returns:
            List of all transactions.
        """
        return list(self.transactions)

    def get_balance(self, account_id: str) -> Decimal:
        """Get the current balance of an account.

        Args:
            account_id: The account ID.

        Returns:
            The account balance.

        Raises:
            AccountNotFoundError: If account does not exist.
        """
        account = self.get_account(account_id)
        return account.get_balance()

    def verify_consistency(self) -> Tuple[bool, List[str]]:
        """Verify that the entire ledger is consistent (Rule 13).

        Checks that for each account, balance = sum of ledger entries.

        Returns:
            Tuple of (is_consistent, list_of_inconsistent_accounts).
        """
        inconsistent = []
        for account in self.accounts.values():
            if not account.verify_consistency():
                inconsistent.append(account.account_id)
        return len(inconsistent) == 0, inconsistent

    def __repr__(self) -> str:
        """Return string representation."""
        return f"Ledger({len(self.accounts)} accounts, {len(self.transactions)} transactions)"
