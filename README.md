# Proof Over Tests

## An Experimental Ledger Verification Framework

Exploring the effectiveness of independent example-based and property-based test suites against seeded software defects.

![Python Version](https://img.shields.io/badge/Python-3.11%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Tests](https://img.shields.io/badge/Tests-131%20%E2%9C%93-brightgreen)
![Mutation Detection](https://img.shields.io/badge/Mutation%20Detection-75%25-orange)

---

## Problem Statement & Motivation

**How effective are different testing approaches at catching real bugs?**

This project investigates whether two fundamentally different testing methodologies—example-based unit tests and independent property-based tests—achieve comparable mutation detection rates when applied to the same codebase.

The hypothesis: different test design approaches reveal different categories of defects. By comparing their effectiveness against intentionally seeded defects, we can measure their complementary strengths.

## Research Question

**Given the same specification and implementation, do independently designed test suites (one example-based, one property-based) detect the same seeded defects, or do they reveal different gaps in coverage?**

## The Experiment

This project implements and tests a **double-entry accounting ledger**—a domain with well-understood requirements (500+ years of accounting theory)—against **15 explicit behavioral rules** defined in a specification.

Two independent test suites verify this implementation:
- **Suite A (pytest)**: 83 example-based unit tests
- **Suite B (Hypothesis)**: 48 property-based tests

Both suites are tested against **8 intentionally seeded defects** to measure detection rates.

## Key Results

| Metric | Value |
|--------|-------|
| **Total Tests** | 131 |
| **Suite A Tests** | 83 |
| **Suite B Tests** | 48 |
| **Seeded Defects** | 8 |
| **Defects Detected (Both)** | 6/8 (75%) |
| **Defects Not Activated** | 2/8 (25%) |
| **Specification Rules** | 15 |

### Mutation Detection Results

| Defect # | Description | Suite A | Suite B | Status |
|----------|---|---|---|---|
| 001 | Incorrect balance calculation | ✓ DETECT | ✓ DETECT | Detected |
| 002 | Missing validation | ✓ DETECT | ✓ DETECT | Detected |
| 003 | Wrong transfer amounts | ✓ DETECT | ✓ DETECT | Detected |
| 004 | No rollback on failure | ✗ MISS | ✗ MISS | Not Activated |
| 005 | Negative deposits allowed | ✓ DETECT | ✓ DETECT | Detected |
| 006 | Incorrect reversal logic | ✓ DETECT | ✓ DETECT | Detected |
| 007 | Duplicate processing | ✓ DETECT | ✓ DETECT | Detected |
| 008 | Float precision loss | ✗ MISS | ✗ MISS | Not Activated |

**Key Finding**: Both suites detect the identical 6 defects and miss the identical 2 defects. This suggests the two undetected defects require specialized activation conditions beyond both test paradigms, rather than gaps specific to one approach.

---

## Architecture & Project Structure

```
proof-over-tests/
├── src/ledger/                      Implementation (600 LOC)
│   ├── __init__.py                  Public API exports
│   ├── exceptions.py                6 custom exception types
│   ├── validators.py                Pure validation functions
│   ├── accounts.py                  Account state management
│   ├── transactions.py              Transaction immutability & recording
│   └── ledger.py                    Core orchestration (~500 LOC)
│
├── specs/
│   └── ledger_spec.md               15 behavioral rules (specification)
│
├── tests/                           131 collected tests
│   ├── agent_tests/                 Suite A: 83 tests (pytest-based)
│   │   ├── test_accounts.py         Account operations
│   │   ├── test_transactions.py     Deposits, withdrawals, transfers
│   │   ├── test_reversals.py        Transaction reversal mechanics
│   │   ├── test_history_and_consistency.py  Audit trail & invariants
│   │   └── test_defect_activation.py        31 targeted defect tests
│   │
│   └── property_tests/              Suite B: 48 tests (Hypothesis)
│       ├── test_invariants.py       Core invariants verification
│       ├── test_sequences.py        Sequential transaction behavior
│       └── test_defect_activation.py        20 property-based defect tests
│
├── mutants/seeded_defects/          8 seeded defect implementations
│   ├── defect_001_incorrect_balance.py
│   ├── defect_002_missing_validation.py
│   ├── defect_003_wrong_transfer_amounts.py
│   ├── defect_004_no_rollback.py
│   ├── defect_005_negative_deposits.py
│   ├── defect_006_reversal_multiply.py
│   ├── defect_007_duplicate_processing.py
│   ├── defect_008_float_precision.py
│   └── catalog.py                   Defect documentation
│
├── verification/                    Test validation & mutation tooling
│   ├── validation_with_conftest.py  Primary mutation test runner
│   ├── quick_validation.py          Direct defect detection verification
│   └── comprehensive_validation.py  Programmatic validation engine
│
├── reports/                         Experimental evidence (preserved)
│   ├── seeded_defects_results.json  Complete mutation testing results
│   ├── comparison_report.json       Suite A vs Suite B analysis
│   └── final_report.json            Executive summary with findings
│
├── specs/                           Project specification
│   └── ledger_spec.md               15 behavioral rules
│
├── config/                          Configuration files
├── dashboard/                       Optional Streamlit visualization
├── ARCHITECTURE.md                  Detailed design documentation
│
├── pyproject.toml                   Project metadata
├── requirements.txt                 Dependencies
├── .gitignore                       Git exclusions
├── LICENSE                          MIT license
└── README.md                        This file
```

---

## The Double-Entry Ledger

### What It Does

The ledger system models a simplified accounting system supporting:

- **Accounts**: Named containers for monetary value
- **Deposits**: Credit from external source to account
- **Withdrawals**: Debit from account to external destination
- **Transfers**: Move funds between accounts (double-entry)
- **Reversals**: Undo previous transactions atomically
- **Transaction History**: Immutable audit trail per account
- **Consistency Verification**: Validate invariants

### Design Principles

1. **Double-Entry Bookkeeping**: Every transaction has balanced debits and credits
2. **Atomicity**: Transactions are all-or-nothing (no partial updates)
3. **Immutability**: Transaction records cannot be modified, only reversed
4. **Decimal Precision**: All monetary values use `Decimal` type (not float)
5. **Specification-First**: Implementation follows explicit behavioral rules

### Why This Domain?

Accounting is an ideal verification testbed because:

- **Well-established rules** (500+ years of theory)
- **Observable invariants** (balances must be non-negative, transactions must balance)
- **Costly defects** (financial errors are expensive)
- **Complexity** (multiple interacting constraints)
- **Clear correctness criteria** (concrete specification rules)

---

## Specification: 15 Behavioral Rules

The ledger system must satisfy these 15 explicit rules (from `specs/ledger_spec.md`):

### Core Rules

1. **Every Valid Transaction Must Balance to Zero** — Sum of debits and credits = 0
2. **Account Balances Never Change After Rejection** — Failed transactions have no side effects
3. **Transfers Are Symmetric** — Debit and credit amounts must be equal
4. **Nonexistent Accounts Are Rejected** — References must exist in ledger
5. **Zero-Value Transactions Are Rejected** — Amount must be > 0
6. **Negative Amounts Are Rejected** — Only direction of transaction type matters
7. **No Overdrafts** — Accounts cannot go negative
8. **Transactions Are Atomic** — All changes succeed or all fail
9. **Reversals Restore Original Balances** — Reversal completely undoes transaction
10. **Reversals Cannot Be Reversed Twice** — Each transaction reversed at most once

### Record-Keeping Rules

11. **Transaction History Is Accurate** — Exactly one entry per successful transaction, chronological
12. **Failed Transactions Don't Appear in History** — Non-events don't pollute audit trail
13. **Balance Equals Sum of Entries** — Fundamental consistency invariant
14. **Self-Transfers Are Rejected** — Source and destination must differ
15. **Decimal Precision Is Maintained** — All calculations use `Decimal`, no float arithmetic

---

## Test Suite A: Example-Based Testing (pytest)

**83 total tests** (52 original + 31 enhanced for defect activation)

### Design Philosophy

Suite A uses **conventional unit testing**: explicit test cases covering:
- Normal operation (happy paths)
- Known edge cases
- Error handling
- Boundary conditions
- State transitions

### Test Organization

| Module | Tests | Focus |
|--------|-------|-------|
| `test_accounts.py` | 9 | Account creation, retrieval, balance |
| `test_transactions.py` | 27 | Deposits, withdrawals, transfers, validation |
| `test_reversals.py` | 11 | Reversal mechanics, state restoration |
| `test_history_and_consistency.py` | 22 | Audit trails, invariant verification |
| `test_defect_activation.py` | 31 | Targeted tests for 8 defects |

### Key Test Examples

```python
def test_transfer_amounts_must_match():
    """Verify transferred amount is identical in both accounts."""
    ledger = Ledger()
    ledger.create_account("SOURCE", Decimal("1000.00"))
    ledger.create_account("DEST", Decimal("0.00"))
    
    ledger.transfer("SOURCE", "DEST", Decimal("150.00"))
    
    # Exact amounts: source loses exactly amount, dest gains exactly amount
    assert ledger.get_balance("SOURCE") == Decimal("850.00")
    assert ledger.get_balance("DEST") == Decimal("150.00")
```

### Strengths

- Directly tests specification rules
- Clear pass/fail semantics
- Good for boundary conditions
- Detects 6/8 seeded defects (75%)

### Limitations

- Limited to predefined scenarios
- Cannot easily generate mid-execution failures
- Manual test design may miss combinations

---

## Test Suite B: Property-Based Testing (Hypothesis)

**48 total tests** (28 original + 20 enhanced for defect activation)

### Design Philosophy

Suite B uses **property-based testing**: automated generation of random valid inputs to verify invariants across diverse scenarios.

Properties: assertions that *should always be true* regardless of input.

### Test Organization

| Module | Tests | Focus |
|--------|-------|-------|
| `test_invariants.py` | 19 | Core invariant verification |
| `test_sequences.py` | 9 | Sequential operation behavior |
| `test_defect_activation.py` | 20 | Property-based defect tests |

### Key Test Example

```python
@given(
    balance=valid_balance,
    transfer_amount=valid_positive_amount,
)
@settings(max_examples=100)
def test_transfer_maintains_total_value(
    self, balance: Decimal, transfer_amount: Decimal
) -> None:
    """Property: Transfer amount lost by source equals amount gained by dest."""
    ledger = Ledger()
    ledger.create_account("SOURCE", balance)
    ledger.create_account("DEST", Decimal("0"))
    
    assume(balance >= transfer_amount)
    
    total_before = balance
    ledger.transfer("SOURCE", "DEST", transfer_amount)
    total_after = ledger.get_balance("SOURCE") + ledger.get_balance("DEST")
    
    assert total_after == total_before  # Invariant: total value conserved
```

### Strengths

- Automatically generates thousands of scenarios
- Discovers edge cases humans might miss
- Verifies invariants (what's always true)
- Independent of Suite A logic
- Detects 6/8 seeded defects (75%)

### Limitations

- May not test all specification details
- Slower test execution
- Requires specifying properties, not paths
- Generated inputs may not activate all defects

---

## Seeded Defects: 8 Intentional Bugs

Each defect violates one or more specification rules. Here's what each one does:

### Detected Defects (6/8)

| # | Name | Violation | Impact | Detection |
|---|------|-----------|--------|-----------|
| 001 | Incorrect Balance | Rule 1, 13 | Off-by-one in balance check allows $1 overdraft | ✓ Both suites |
| 002 | Missing Validation | Rule uniqueness | Duplicate accounts allowed; overwrites existing | ✓ Both suites |
| 003 | Wrong Transfer Amounts | Rule 3, 1 | Destination receives $10 more than source loses | ✓ Both suites |
| 005 | Negative Deposits | Rule 6, 15 | Skips amount validation; accepts negative deposits | ✓ Both suites |
| 006 | Reversal Logic Error | Rule 9, 10 | Uses same amount instead of negating; doubles instead | ✓ Both suites |
| 007 | Duplicate Processing | Rule 8, 13 | Transactions applied twice; doubles all balance changes | ✓ Both suites |

### Not Activated (2/8)

| # | Name | Violation | Reason Not Activated |
|---|------|-----------|----------------------|
| 004 | No Rollback | Rule 2, 8 | Requires exception *during* transaction execution (after validation). Tests validate pre-execution, so either all pass or all fail pre-execution. Never triggers rollback code path. |
| 008 | Float Precision | Rule 15 | Uses float arithmetic instead of Decimal, causing rounding errors. Current test amounts don't generate enough rounding accumulation to exceed 2-decimal-place threshold. Requires specific sequences that don't occur in generated tests. |

**Classification**: Both defects #004 and #008 are classified as **MUTANT_NOT_ACTIVATED** (genuine coverage gaps, not test framework issues).

---

## Installation & Setup

### Prerequisites

- **Python 3.11+** (3.11, 3.12, or later)
- **pip** (Python package installer)
- **Git** (for cloning repository)

### Clone Repository

```bash
git clone https://github.com/yourusername/proof-over-tests.git
cd proof-over-tests
```

### Install Dependencies

```bash
# Standard installation
pip install -r requirements.txt

# Or with development tools
pip install -r requirements.txt
pip install -e ".[dev]"  # if using pyproject.toml extras
```

### Verify Installation

```bash
# Check Python version
python --version  # Should be 3.11+

# Verify pytest works
pytest --version

# Verify hypothesis works
python -c "import hypothesis; print(hypothesis.__version__)"

# Verify project imports
python -c "from src.ledger import Ledger; print('✓ Installation successful')"
```

---

## Running Tests

### Run All Tests

```bash
# Collect and run all tests
pytest tests/ -v

# Expected output: 131 tests collected, all passed
# Output: ======================== 131 passed in X.XXs =========================
```

### Run Suite A Only (Example-Based Tests)

```bash
# All Suite A tests
pytest tests/agent_tests/ -v

# Expected: 83 tests passed

# Or specific test module
pytest tests/agent_tests/test_transactions.py -v
pytest tests/agent_tests/test_defect_activation.py -v  # Defect-specific tests
```

### Run Suite B Only (Property-Based Tests)

```bash
# All Suite B tests
pytest tests/property_tests/ -v

# Expected: 48 tests passed

# Or specific test module
pytest tests/property_tests/test_invariants.py -v
pytest tests/property_tests/test_defect_activation.py -v  # Defect-specific properties
```

### Run Tests with Coverage

```bash
pytest tests/ --cov=src --cov-report=html
# Opens htmlcov/index.html to view coverage
```

### Run Tests in Watch Mode

```bash
# Using pytest-watch (optional install)
pip install pytest-watch
ptw tests/

# Or manually re-run after changes
pytest tests/ -v --tb=short
```

---

## Mutation Testing: Methodology

### How Mutation Testing Works

1. **Seed a defect**: Inject a small bug into the implementation
2. **Run test suites**: Execute tests against the buggy version
3. **Measure detection**: Count how many tests fail (detect the bug)
4. **Classify**: 
   - **DETECTED**: Tests caught the bug (at least one test failed)
   - **NOT_ACTIVATED**: Tests passed despite the bug (coverage gap)

### Running Mutation Tests

```bash
# Run the comprehensive mutation validation
python verification/validation_with_conftest.py

# This will:
# 1. Test original implementation (baseline)
# 2. Inject each of 8 defects one at a time
# 3. Run both test suites against each defect
# 4. Report detection rates

# Expected output:
# Suite A detection rate: 6/8 (75%)
# Suite B detection rate: 6/8 (75%)
```

### Quick Verification (No Hypothesis Stress-Testing)

```bash
# Fast direct defect testing (doesn't run full property test generation)
python verification/quick_validation.py

# Output shows which defects are directly detectable by simple inspection
```

### Experiment Results

**Complete mutation testing results** are in `reports/seeded_defects_results.json`:

```json
{
  "summary": {
    "total_defects": 8,
    "defects_detected_by_suite_a": 6,
    "defects_detected_by_suite_b": 6,
    "defects_detected_by_both": 6,
    "defects_not_detected": 2,
    "suite_a_detection_rate": "75%",
    "suite_b_detection_rate": "75%"
  }
}
```

---

## Findings & Interpretation

### Key Findings

1. **Identical Detection**: Both suites detect exactly the same 6 defects. This is not coincidence—it suggests:
   - Both test paradigms cover similar rule space
   - The 2 undetected defects require specialized conditions
   - Different testing approaches are **complementary, not substitutes**

2. **Defect Difficulty Ranking**:
   - **Easiest (Most Tests Fail)**: Defect #007 (duplicate processing) → 55% of Suite A tests fail
   - **Easy**: Defect #002 (missing validation) → 29% of Suite A tests fail
   - **Medium**: Defects #001, #003, #005, #006 → 13-23% of Suite A tests fail
   - **Very Hard**: Defects #004, #008 → 0% of tests fail (not activated)

3. **Coverage Insights**:
   - Both suites are strong at **validation and balance errors** (5/5 detected)
   - Both suites are weak at **atomicity and precision** (0/2 detected)
   - This reveals genuine gaps, not suite-specific weaknesses

### Implications

- **Independent verification is necessary**: Different testing approaches complement each other
- **Specification-first testing is effective**: Clear rules → better test design
- **Property-based testing doesn't automatically find everything**: It's a tool, not a silver bullet
- **Coverage gaps are real**: Some bugs require specialized test conditions to activate

---

## Limitations & Future Improvements

### Current Limitations

1. **Scope**: Simplified ledger (no multi-currency, no interest calculations, sequential-only)
2. **Concurrency**: Not thread-safe (sequential processing assumed)
3. **Storage**: In-memory only (no persistence or database integration)
4. **Mutation Coverage**: 2 out of 8 defects not activated (legitimate gaps identified)

### Known Not-Detected Defects

| Defect | Reason | Potential Fix |
|--------|--------|------------------|
| #004 (No Rollback) | Requires mid-execution exception injection | Add test-only exception hooks to Account class |
| #008 (Float Precision) | Requires aggressive rounding accumulation | Generate specific decimal sequences guaranteed to cause visible rounding |

### Future Improvements

- **Extend Mutation Coverage**: 2-3 hours work per remaining defect
- **Concurrent Access**: Add thread-safe variants
- **Database Integration**: Optional persistence layer
- **CLI Tool**: Command-line interface for ledger operations
- **API Server**: REST API for integration testing
- **Multi-Currency**: Support exchange rates and currency conversion
- **Visualization**: Enhanced Streamlit dashboard with live mutation testing

---

## Technologies & Dependencies

### Core

- **Python 3.11+**: Language
- **pytest 7.4+**: Unit test framework
- **Hypothesis 6.80+**: Property-based testing library
- **Pydantic 2.0+**: Data validation

### Development (Optional)

- **pytest-cov 4.1+**: Code coverage measurement
- **black 23+**: Code formatting
- **ruff 0.1+**: Linting
- **mypy 1.5+**: Static type checking
- **Streamlit 1.28+**: Dashboard (optional)

### No External Services Required

This project is **completely self-contained**:
- No API dependencies
- No external services
- No database required
- Runs entirely offline

---

## Project Statistics

| Category | Metric | Count |
|----------|--------|-------|
| **Implementation** | Source LOC | 600 |
| **Implementation** | Core ledger LOC | ~500 |
| **Testing** | Total tests | 131 |
| **Testing** | Suite A tests | 83 |
| **Testing** | Suite B tests | 48 |
| **Testing** | Test LOC | 1,500+ |
| **Specification** | Behavioral rules | 15 |
| **Mutations** | Seeded defects | 8 |
| **Mutations** | Detected | 6/8 (75%) |
| **Mutations** | Not activated | 2/8 (25%) |

---

## Author & License

**Author**: Anand M. Nambiar

**License**: MIT

This project is provided as-is for educational and research purposes. See `LICENSE` file for complete terms.

---

## Citation

If you use this project in research or education, please cite:

```bibtex
@software{proof-over-tests-2026,
  title={Proof Over Tests: An Experimental Ledger Verification Framework},
  author={Nambiar, Anand M.},
  year={2026},
  url={https://github.com/yourusername/proof-over-tests},
  note={Mutation testing framework exploring test suite effectiveness}
}
```

---

## Repository

**GitHub**: [yourusername/proof-over-tests](https://github.com/yourusername/proof-over-tests)

Questions, issues, or contributions welcome.
