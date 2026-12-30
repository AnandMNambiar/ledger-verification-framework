# Double-Entry Ledger Specification

**Version**: 1.0.0  
**Purpose**: Source of truth for independent verification of ledger implementation  
**Last Updated**: 2026-12-28

---

## Executive Summary

This specification defines the behavioral contract for a double-entry accounting ledger system. The 15 rules below are the authoritative source of truth for all verification activities, including both agent-written unit tests (Suite A) and independent property-based tests (Suite B).

The specification is intentionally independent of implementation details. All rules describe observable behavior, invariants, and constraints that any correct implementation must satisfy.

---

## Domain Overview

### Core Entities

- **Account**: A named store of monetary value identified by a unique account code
- **Transaction**: An atomic operation transferring value between accounts or between external sources and accounts
- **Ledger Entry**: A single debit or credit recorded against an account as part of a transaction
- **Ledger**: The collection of all accounts and their transaction history

### Monetary Representation

- All monetary values are represented as `Decimal` with exactly 2 decimal places (cents precision)
- Floating-point arithmetic is strictly prohibited
- Rounding must follow standard financial conventions (banker's rounding not permitted)

---

## Behavioral Rules

### Rule 1: Every Valid Transaction Must Balance to Zero

**Rule**: The sum of all debits and credits in any single transaction must equal zero.

**Rationale**: This is the fundamental principle of double-entry bookkeeping. For every unit of value removed from one account, an equal unit must be added to another (or vice versa).

**Examples**:
- A deposit of $100.00 creates: Credit to Cash Account (+$100), Debit to External Source (-$100)
- A transfer of $50.00 creates: Debit to Account A (-$50), Credit to Account B (+$50)

**Verification**: For each executed transaction, sum(debits) + sum(credits) must equal 0

---

### Rule 2: Account Balances Must Never Change After a Rejected Transaction

**Rule**: If a transaction fails validation or execution, the state of all accounts involved must be identical to their state before the transaction was attempted.

**Rationale**: Failed transactions must have no side effects. Users must be able to safely retry without worrying about partial updates.

**Examples**:
- Attempting a withdrawal from an insufficiently funded account must leave all balances unchanged
- Attempting a transfer to a nonexistent account must not modify the source account balance

**Verification**: Compare account balances before and after each rejected transaction; they must be identical.

---

### Rule 3: Transfers Must Debit One Account and Credit Another by Exactly Equal Amounts

**Rule**: A transfer transaction consists of exactly two ledger entries: a debit from one account and a credit to another account, with identical amounts.

**Rationale**: Transfers maintain the invariant that value is conserved across the system.

**Examples**:
- Transfer $75.50 from Account A to Account B: Debit A by $75.50, Credit B by $75.50
- After transfer: Account A balance decreases by $75.50, Account B balance increases by $75.50

**Verification**: For each transfer:
- Exactly 2 ledger entries exist
- One entry is a debit, one is a credit
- Both entries have identical amounts
- Debit account balance decreased by amount
- Credit account balance increased by amount

---

### Rule 4: Transactions Involving Nonexistent Accounts Must Be Rejected

**Rule**: Any transaction referencing an account ID that does not exist in the ledger must be immediately rejected with an `AccountNotFoundError`.

**Rationale**: The ledger must maintain referential integrity. Transactions cannot create accounts implicitly.

**Examples**:
- Deposit to account ID "ACC_999" (does not exist) → rejected
- Transfer from "VALID_ACCOUNT" to "INVALID_ACCOUNT" → rejected
- Withdrawal from nonexistent account → rejected

**Verification**: Attempt transactions involving nonexistent accounts; verify rejection and no state change.

---

### Rule 5: Zero-Value Transactions Must Be Rejected

**Rule**: Any transaction with an amount of exactly $0.00 must be rejected with an `InvalidAmountError`.

**Rationale**: Zero-value transactions create no accounting value and clutter the ledger. They are explicitly forbidden.

**Examples**:
- Deposit of $0.00 → rejected
- Transfer of $0.00 → rejected
- Withdrawal of $0.00 → rejected

**Verification**: Attempt transactions with amount = $0.00; verify rejection.

---

### Rule 6: Negative Transaction Amounts Must Be Rejected

**Rule**: Any transaction specifying a negative amount must be rejected with an `InvalidAmountError`.

**Rationale**: Transaction direction is determined by the transaction type (deposit, withdrawal, transfer), not the sign of the amount. Negative amounts are ambiguous and forbidden.

**Examples**:
- Deposit of -$50.00 → rejected
- Withdrawal of -$100.00 → rejected
- Transfer of -$25.00 → rejected

**Verification**: Attempt transactions with negative amounts; verify rejection.

---

### Rule 7: An Account Cannot Be Overdrawn

**Rule**: A withdrawal or transfer from an account must be rejected if the withdrawal amount exceeds the account's current balance.

**Rationale**: Accounts cannot go negative. This prevents lending or credit scenarios not explicitly modeled in the system.

**Examples**:
- Account A has balance $100.00
- Attempt withdrawal of $150.00 → rejected with `InsufficientFundsError`
- Attempt transfer of $150.00 to Account B → rejected with `InsufficientFundsError`

**Verification**: Verify that account balances never go negative. Verify that overdraft attempts are rejected.

---

### Rule 8: A Transaction Must Be Atomic: Either All Changes Succeed or None Do

**Rule**: If any part of a transaction fails (validation, execution, or recording), the transaction must be treated as if it never occurred. No partial updates to account balances or transaction history are permitted.

**Rationale**: Atomicity ensures that the ledger always remains in a consistent state. Partial updates lead to reconciliation errors and data corruption.

**Examples**:
- A multi-step transfer where step 1 succeeds but step 2 fails → both steps are rolled back
- A transaction where validation fails midway → no ledger entries are recorded

**Verification**: Monitor all state changes during transaction execution. For rejected transactions, verify that no ledger entries were recorded and no balances were modified.

---

### Rule 9: Reversing a Transaction Must Restore the Original Account Balances

**Rule**: When a successfully executed transaction is reversed, the account balances must be identical to what they were immediately before the original transaction executed.

**Rationale**: Reversals are used to correct errors. A reversal of a valid transaction must completely undo its effects.

**Examples**:
- Original transaction: Transfer $50 from A to B
  - Before: A = $200, B = $100
  - After: A = $150, B = $150
- Reverse the transfer:
  - After reversal: A = $200, B = $100 (restored)

**Verification**: For each reversible transaction:
1. Record initial balances
2. Execute transaction
3. Reverse it
4. Verify balances match initial state

---

### Rule 10: A Transaction Cannot Be Reversed More Than Once

**Rule**: Once a transaction has been reversed, any attempt to reverse it again must be rejected with an `InvalidTransactionError`.

**Rationale**: Double-reversal leads to incorrect balances. Each transaction can be reversed at most once.

**Examples**:
- Reverse a transfer successfully → marks transaction as reversed
- Attempt to reverse it again → rejected

**Verification**: Reverse a transaction, then attempt to reverse it again; verify second attempt is rejected.

---

### Rule 11: Transaction History Must Accurately Reflect Successful Transactions

**Rule**: The transaction history of an account must contain exactly one entry for each transaction that successfully modified the account's balance, in the order those transactions were executed.

**Rationale**: The transaction history is the authoritative audit trail. It must be complete and accurate for compliance and reconciliation.

**Examples**:
- If 5 deposits and 3 transfers succeeded on Account A, the history must contain exactly 8 entries
- Entries must be in chronological order of execution

**Verification**: For each account:
- Count successful transactions
- Count entries in transaction history
- Verify counts match
- Verify chronological order

---

### Rule 12: Failed Transactions Must Not Appear as Successful Transactions in History

**Rule**: If a transaction is rejected during validation or execution, no entry for that transaction must appear in any account's transaction history.

**Rationale**: Failed transactions are non-events from an accounting perspective. They must not pollute the audit trail.

**Examples**:
- Reject a deposit due to validation error → no history entry created
- Reject a transfer to nonexistent account → neither account gets a history entry

**Verification**: Attempt a transaction that will fail, then verify no entry appears in transaction histories.

---

### Rule 13: Account Balances Must Equal the Sum of Their Recorded Ledger Entries

**Rule**: For any account at any point in time, the account's current balance must equal the sum of all debit and credit entries recorded in that account's ledger.

**Rationale**: This is the fundamental consistency check for double-entry bookkeeping. If this invariant is violated, the entire ledger is corrupt.

**Examples**:
- Account A with ledger entries: [+$100, -$30, +$50, -$20]
  - Balance must equal: 100 - 30 + 50 - 20 = $100
- If the recorded balance is $110, the ledger is inconsistent

**Verification**: For every account after every transaction:
- Calculate sum(ledger entries)
- Compare to recorded balance
- Must match exactly (within Decimal precision)

---

### Rule 14: Transfers Between the Same Account Must Be Rejected

**Rule**: Any attempt to transfer funds from an account to itself must be rejected with an `InvalidTransactionError`.

**Rationale**: Self-transfers are nonsensical and create spurious ledger entries. They serve no purpose and must be prevented.

**Examples**:
- Transfer from "CHECKING" to "CHECKING" → rejected
- Transfer from account ID "123" to account ID "123" → rejected

**Verification**: Attempt a transfer where source and destination are identical; verify rejection.

---

### Rule 15: Monetary Calculations Must Preserve Exact Decimal Precision

**Rule**: All monetary calculations must use Python's `Decimal` type with exactly 2 decimal places. No floating-point arithmetic is permitted. Calculations must preserve exact precision through all operations.

**Rationale**: Financial systems require exact arithmetic. Floating-point rounding errors accumulate and cause reconciliation failures. Decimal precision must be guaranteed.

**Examples**:
- Balance calculations must use Decimal, not float
- Deposit of $10.11 must be stored as exactly Decimal("10.11"), not approximated
- Sum of multiple amounts must maintain exact precision

**Verification**: 
- Verify all balance values are Decimal type
- Verify all arithmetic operations use Decimal
- Verify no floating-point conversions occur
- Test with amounts that would cause floating-point rounding (e.g., $0.1 + $0.2)

---

## Verification Methodology

### Test Suite A (Agent-Written Tests)

Suite A verifies the specification through conventional unit tests covering:
- Normal operation (deposits, withdrawals, transfers)
- Known edge cases
- Error handling
- Happy paths

### Test Suite B (Independent Property-Based Tests)

Suite B verifies the specification through property-based testing using Hypothesis:
- Generates random account states
- Generates random valid and invalid transaction sequences
- Verifies invariants across all generated inputs
- Uses independent reasoning (does not copy Suite A logic)

### Mutation Testing

Both suites are evaluated against intentionally defective implementations:
- Suite A mutation score: Percentage of injected defects detected
- Suite B mutation score: Percentage of injected defects detected
- Comparison: Which suite detects defects the other misses

---

## Implementation Constraints

1. **Language**: Python 3.11+
2. **Type System**: Type hints required throughout
3. **Decimal Precision**: Exactly 2 decimal places for all monetary values
4. **Error Handling**: Custom exception classes per domain
5. **Modularity**: Separate modules for accounts, transactions, ledger operations, validation
6. **Atomicity**: Transactions must be all-or-nothing
7. **Immutability**: Transaction objects must be immutable after creation
8. **Auditability**: Complete transaction history maintained

---

## Assumptions and Scope

### In Scope
- Double-entry bookkeeping mechanics
- Account management and balance tracking
- Transaction execution and reversal
- Transaction history
- Validation and error handling
- Decimal arithmetic

### Out of Scope
- Multi-currency support
- Concurrent access / thread safety (sequential processing assumed)
- Persistent storage / database integration
- User authentication / authorization
- Complex financial instruments (interest, fees, etc.)
- Tax calculation
- Reporting / analytics beyond basic history

---

## Glossary

| Term | Definition |
|------|-----------|
| **Account** | A named container for monetary value with a unique identifier |
| **Balance** | The current net value in an account (sum of all ledger entries) |
| **Debit** | An entry decreasing an account's balance |
| **Credit** | An entry increasing an account's balance |
| **Ledger Entry** | A single debit or credit recorded as part of a transaction |
| **Transaction** | An atomic operation creating one or more ledger entries |
| **Transaction History** | The sequence of all successful transactions affecting an account |
| **Reversal** | An operation undoing the effects of a previous transaction |
| **Atomicity** | The property that a transaction either fully succeeds or fully fails |
| **Balance Sheet Equation** | Assets = Liabilities + Equity (not modeled here; simplified to account balances) |

---

## Conclusion

These 15 rules form the complete specification for the double-entry ledger system. Any implementation claiming correctness must satisfy all 15 rules. Test Suite A and Test Suite B both verify these rules, but through different methodologies. The comparison of which suite detects which defects provides quantitative evidence of the strengths and weaknesses of different testing approaches.

