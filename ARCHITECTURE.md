# Proof Over Tests: Architecture & Design

## Project Overview

**Proof Over Tests** is a comprehensive verification framework demonstrating how independently designed verification systems can identify defects that AI-generated unit tests might miss.

The project compares two testing approaches:
- **Suite A**: Conventional unit tests written alongside the implementation
- **Suite B**: Independently specified property-based tests verifying behavioural invariants

## Architecture

### 1. Core Module: `src/ledger/`

The demonstration subject is a double-entry accounting ledger system.

#### `ledger/exceptions.py`
- Custom exception hierarchy for validation and business logic errors
- `LedgerException` (base)
- `AccountNotFoundError`
- `InsufficientFundsError`
- `InvalidTransactionError`
- `InvalidAmountError`
- `DuplicateAccountError`

#### `ledger/validators.py`
- Pure validation functions independent of the ledger state
- Amount validation (non-zero, non-negative, decimal precision)
- Account identifier validation
- Transaction structure validation

#### `ledger/accounts.py`
- Account class managing individual account state
- Account creation with unique identifiers
- Balance tracking
- Ledger entry recording
- Balance calculation from ledger entries

#### `ledger/transactions.py`
- Transaction class representing debit/credit pairs
- Transaction immutability after creation
- Support for transaction metadata (description, timestamp)
- Transaction ID generation

#### `ledger/ledger.py`
- Core ledger orchestration
- Account management (create, retrieve)
- Transaction execution (deposit, withdraw, transfer)
- Transaction history
- Transaction reversal with state restoration
- Atomic transaction guarantees
- Balance queries

### 2. Specification: `specs/ledger_spec.md`

**15 Explicit Behavioral Rules** (source of truth):

1. Every valid transaction must balance to zero
2. Account balances must never change after a rejected transaction
3. Transfers must debit one account and credit another by exactly equal amounts
4. Transactions involving nonexistent accounts must be rejected
5. Zero-value transactions must be rejected
6. Negative transaction amounts must be rejected
7. An account cannot be overdrawn
8. A transaction must be atomic: either all changes succeed or none do
9. Reversing a transaction must restore the original account balances
10. A transaction cannot be reversed more than once
11. Transaction history must accurately reflect successful transactions
12. Failed transactions must not appear as successful transactions in history
13. Account balances must equal the sum of their recorded ledger entries
14. Transfers between the same account must be rejected
15. Monetary calculations must preserve exact Decimal precision

### 3. Test Suite A: Agent-Written Unit Tests

**Location**: `tests/agent_tests/`

Conventional pytest unit tests covering:
- Account creation
- Deposits (valid and invalid)
- Withdrawals (valid and invalid)
- Transfers (valid and invalid)
- Transaction history
- Transaction reversals
- Edge cases
- Error handling

**Characteristics**:
- Tests implementation details
- May lack independence from code logic
- Covers happy paths and known edge cases
- May not exhaustively verify invariants

### 4. Test Suite B: Independent Property-Based Tests

**Location**: `tests/property_tests/`

Hypothesis-based verification testing behavioral invariants:
- Balance conservation during transfers
- Transaction balancing (zero-sum)
- Atomicity of transactions
- State restoration after reversals
- Consistency between history and balances
- Immutability after rejection
- Precision preservation

**Characteristics**:
- Tests specifications, not implementation
- Generates random valid/invalid inputs
- Verifies invariants across generated sequences
- Independent hypothesis shrinking
- Does NOT import Suite A tests

### 5. Mutation Testing: `tests/mutation_tests/`

**Configuration**:
- `pytest.ini` configured for mutmut integration
- Separate mutation runs for Suite A and Suite B
- Tracks mutation kills and survivors
- Excludes __init__, test files, exceptions

**Workflow**:
```
mutmut run --tests-dir tests/agent_tests --paths-to-mutate src
mutmut run --tests-dir tests/property_tests --paths-to-mutate src
```

### 6. Seeded Defects: `mutants/seeded_defects/`

Deliberately introduced bugs for comparative analysis:

- `defect_001_incorrect_balance.py`: Wrong balance calculation
- `defect_002_missing_validation.py`: Skipped validation checks
- `defect_003_wrong_transfer_amounts.py`: Asymmetric transfer amounts
- `defect_004_no_rollback.py`: Missing transaction rollback
- `defect_005_allow_negative.py`: Negative deposits permitted
- `defect_006_incorrect_reversal.py`: Flawed reversal logic
- `defect_007_duplicate_processing.py`: Double transaction application
- `defect_008_precision_loss.py`: Float instead of Decimal

**Execution**:
- Each defect is a copy of the implementation with one injection
- Both suites run against each defected version
- Results recorded: detected/undetected by each suite

### 7. Verification Engine: `verification/`

#### `verification/runner.py`
- Orchestrates test execution
- Runs Suite A independently
- Runs Suite B independently
- Captures pass/fail results
- Isolates execution contexts

#### `verification/comparator.py`
- Compares results between suites
- Identifies exclusive detections
- Tracks metrics per suite
- Correlates defects to detections

#### `verification/metrics.py`
- Mutation Detection Rate = (Mutations Killed / Total Valid Mutants) × 100
- Test coverage statistics
- Failure rate analysis
- Comparison statistics

#### `verification/reporter.py`
- JSON export of results
- HTML report generation
- Summary tables
- Detailed findings

### 8. Streamlit Dashboard: `dashboard/app.py`

Interactive visualization:
- Overall verification status
- Suite A vs Suite B results
- Mutation detection rates
- Defects by suite
- Surviving mutations
- Test execution summary
- Comparison charts

### 9. Project Configuration: `config/`

#### `config/settings.py`
- Global configuration
- Path definitions
- Test settings
- Mutation settings
- Output paths

## Execution Workflow

```bash
# Install dependencies
pip install -r requirements.txt

# Run Suite A
pytest tests/agent_tests -v

# Run Suite B
pytest tests/property_tests -v

# Run mutation tests
python -m verification.runner --mutate-suite-a
python -m verification.runner --mutate-suite-b

# Run seeded defect comparison
python -m verification.runner --seeded-defects

# Generate comparison report
python -m verification.runner --compare

# Launch dashboard
streamlit run dashboard/app.py

# Full verification pipeline
python -m verification.runner --full
```

## Key Design Principles

1. **Independence**: Suite B does not import or depend on Suite A
2. **Specification-Driven**: All tests derive from explicit behavioral rules
3. **Reproducibility**: All tests are deterministic and can be re-run
4. **Transparency**: All results are computed, not hardcoded
5. **Atomicity**: Transactions succeed or fail completely
6. **Precision**: Decimal arithmetic for all monetary values
7. **Auditability**: Complete transaction history maintained
8. **Isolation**: Test suites run in separate processes
9. **Modularity**: Each component has a single responsibility
10. **Testability**: All components are independently testable

## Data Flow

```
Specification (ledger_spec.md)
    ↓
Implementation (src/ledger/)
    ↓
Suite A (agent_tests)  ←→  Suite B (property_tests)
    ↓
Mutation Testing
    ↓
Seeded Defects
    ↓
Comparison Engine
    ↓
JSON Reports
    ↓
Streamlit Dashboard
```

## Success Criteria

✓ Implementation passes both test suites
✓ Suite B detects defects Suite A misses
✓ Mutation scores calculated accurately
✓ Seeded defects properly categorized
✓ Dashboard displays comparative results
✓ Reports export cleanly to JSON
✓ No hardcoded test results
✓ All processes reproducible

## Next Steps

1. Write ledger specification (15 behavioral rules)
2. Implement ledger module
3. Build Suite A unit tests
4. Build Suite B property-based tests
5. Integrate mutation testing
6. Create seeded defect scenarios
7. Build comparison engine
8. Develop dashboard
9. Document methodology
10. Execute full pipeline

