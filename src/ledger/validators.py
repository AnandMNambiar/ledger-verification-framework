"""
Pure validation functions for the ledger system.

These validators are independent of ledger state and can be tested in isolation.
"""

from decimal import Decimal
from typing import Optional

from .exceptions import InvalidAmountError, InvalidTransactionError


def validate_account_id(account_id: str) -> None:
    """Validate that an account ID is well-formed.

    Args:
        account_id: The account identifier to validate.

    Raises:
        InvalidTransactionError: If account_id is empty or invalid.
    """
    if not account_id or not isinstance(account_id, str):
        raise InvalidTransactionError("Account ID must be a non-empty string")
    if len(account_id.strip()) == 0:
        raise InvalidTransactionError("Account ID cannot be whitespace only")


def validate_amount(amount: Decimal, context: str = "transaction", max_value: Optional[Decimal] = None) -> None:
    """Validate that a transaction amount is valid.

    Valid amounts must be:
    - Positive (> 0)
    - Non-zero
    - Decimal type with max 2 decimal places
    - Not infinity or NaN
    - Within reasonable bounds

    Args:
        amount: The amount to validate.
        context: Description of context (for error messages).
        max_value: Maximum allowed amount (default: Decimal("999999.99")).

    Raises:
        InvalidAmountError: If amount is invalid.
    """
    # Type check
    if not isinstance(amount, Decimal):
        raise InvalidAmountError(amount, "Must be Decimal type, not " + type(amount).__name__)

    # NaN and Infinity check
    if amount.is_nan():
        raise InvalidAmountError(amount, "Cannot be NaN")
    if amount.is_infinite():
        raise InvalidAmountError(amount, "Cannot be infinite")

    # Zero check (Rule 5)
    if amount == Decimal("0"):
        raise InvalidAmountError(amount, "Cannot be zero")

    # Negative check (Rule 6)
    if amount < 0:
        raise InvalidAmountError(amount, "Cannot be negative")

    # Maximum value check
    if max_value is None:
        max_value = Decimal("999999.99")
    if amount > max_value:
        raise InvalidAmountError(
            amount, f"Cannot exceed maximum amount {max_value}"
        )

    # Check decimal places (must be <= 2 for financial values)
    sign, digits, exponent = amount.as_tuple()
    if exponent < -2:
        raise InvalidAmountError(
            amount, f"Cannot have more than 2 decimal places (got {-exponent})"
        )


def validate_different_accounts(
    source_account_id: str, destination_account_id: str
) -> None:
    """Validate that source and destination accounts are different.

    Args:
        source_account_id: ID of source account.
        destination_account_id: ID of destination account.

    Raises:
        InvalidTransactionError: If accounts are the same (Rule 14).
    """
    if source_account_id == destination_account_id:
        raise InvalidTransactionError(
            f"Cannot transfer between the same account: {source_account_id}"
        )


def validate_description(description: Optional[str], max_length: int = 500) -> None:
    """Validate that a transaction description is well-formed.

    Args:
        description: The description to validate.
        max_length: Maximum allowed length.

    Raises:
        InvalidTransactionError: If description is invalid.
    """
    if description is not None:
        if not isinstance(description, str):
            raise InvalidTransactionError("Description must be string or None")
        if len(description) > max_length:
            raise InvalidTransactionError(
                f"Description too long ({len(description)} > {max_length})"
            )


def validate_initial_balance(initial_balance: Decimal) -> None:
    """Validate that an initial account balance is valid.

    Valid initial balances must be:
    - Decimal type (not float, int, or string)
    - Non-negative (>= 0, can be zero)
    - At most 2 decimal places
    - Not NaN or infinity
    - Within reasonable bounds

    Args:
        initial_balance: The initial balance to validate.

    Raises:
        InvalidAmountError: If initial_balance is invalid.
    """
    # Type check: must be Decimal, not float
    if isinstance(initial_balance, float):
        raise InvalidAmountError(
            initial_balance, 
            f"Initial balance must be Decimal type, not float. Use Decimal('{initial_balance}') instead."
        )
    if not isinstance(initial_balance, Decimal):
        raise InvalidAmountError(
            initial_balance, 
            f"Initial balance must be Decimal type, not {type(initial_balance).__name__}"
        )

    # NaN and Infinity check
    if initial_balance.is_nan():
        raise InvalidAmountError(initial_balance, "Initial balance cannot be NaN")
    if initial_balance.is_infinite():
        raise InvalidAmountError(initial_balance, "Initial balance cannot be infinite")

    # Negative check: initial balance must be >= 0
    if initial_balance < 0:
        raise InvalidAmountError(
            initial_balance, 
            "Initial balance cannot be negative"
        )

    # Decimal places check: must be <= 2 for financial values
    sign, digits, exponent = initial_balance.as_tuple()
    if exponent < -2:
        raise InvalidAmountError(
            initial_balance, 
            f"Initial balance cannot have more than 2 decimal places (got {-exponent})"
        )

    # Maximum value check
    max_value = Decimal("999999.99")
    if initial_balance > max_value:
        raise InvalidAmountError(
            initial_balance, 
            f"Initial balance cannot exceed {max_value}"
        )
