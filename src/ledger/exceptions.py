"""
Custom exception hierarchy for the ledger system.

All exceptions inherit from LedgerException, the base exception type.
"""


class LedgerException(Exception):
    """Base exception for all ledger operations."""

    pass


class AccountNotFoundError(LedgerException):
    """Raised when attempting to operate on a nonexistent account."""

    def __init__(self, account_id: str) -> None:
        """Initialize AccountNotFoundError.

        Args:
            account_id: The account identifier that was not found.
        """
        self.account_id = account_id
        super().__init__(f"Account '{account_id}' not found")


class InsufficientFundsError(LedgerException):
    """Raised when attempting a withdrawal or transfer that exceeds account balance."""

    def __init__(self, account_id: str, balance: "Decimal", amount: "Decimal") -> None:
        """Initialize InsufficientFundsError.

        Args:
            account_id: The account with insufficient funds.
            balance: Current account balance.
            amount: Attempted withdrawal/transfer amount.
        """
        self.account_id = account_id
        self.balance = balance
        self.amount = amount
        super().__init__(
            f"Insufficient funds in account '{account_id}': "
            f"balance={balance}, attempted={amount}"
        )


class InvalidAmountError(LedgerException):
    """Raised when a transaction amount is invalid (zero, negative, or malformed)."""

    def __init__(self, amount: "Decimal", reason: str) -> None:
        """Initialize InvalidAmountError.

        Args:
            amount: The invalid amount.
            reason: Description of why the amount is invalid.
        """
        self.amount = amount
        self.reason = reason
        super().__init__(f"Invalid amount {amount}: {reason}")


class InvalidTransactionError(LedgerException):
    """Raised when a transaction violates business rules."""

    def __init__(self, reason: str) -> None:
        """Initialize InvalidTransactionError.

        Args:
            reason: Description of the validation failure.
        """
        self.reason = reason
        super().__init__(f"Invalid transaction: {reason}")


class DuplicateAccountError(LedgerException):
    """Raised when attempting to create an account with a duplicate ID."""

    def __init__(self, account_id: str) -> None:
        """Initialize DuplicateAccountError.

        Args:
            account_id: The account ID that already exists.
        """
        self.account_id = account_id
        super().__init__(f"Account '{account_id}' already exists")
