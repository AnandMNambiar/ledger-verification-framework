# Ledger Verification Framework

An experimental framework for testing the effectiveness of different test paradigms (example-based vs. property-based) against intentional seeded defects in a double-entry accounting ledger implementation.

**Research Question:** When tested independently against the same specification, do example-based and property-based test suites detect the same defects, or do they reveal different gaps?

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Tests](https://img.shields.io/badge/Tests-131-brightgreen)
![Mutation Score](https://img.shields.io/badge/Mutation%20Score-75%25-orange)

---

## Quick Start

### Prerequisites
- Python 3.11+
- pip

### Installation

```bash
git clone https://github.com/AnandMNambiar/ledger-verification-framework.git
cd ledger-verification-framework
pip install -r requirements.txt
```

### Run Tests

```bash
# Run all tests
pytest

# Run only Suite A (example-based tests)
pytest tests/agent_tests/ -v

# Run only Suite B (property-based tests)
pytest tests/property_tests/ -v

# Run with coverage
pytest --cov=src tests/
```

---

## Research Overview

### The Experiment

This project tests a **double-entry accounting ledger** implementation against two independently designed test suites:

| Metric | Count |
|--------|-------|
| **Suite A (Example-Based)** | 83 pytest tests |
| **Suite B (Property-Based)** | 48 Hypothesis tests |
| **Total Tests** | 131 |
| **Seeded Defects** | 8 |
| **Specification Rules** | 15 |

### Key Finding

**Both test suites detected identical defects at identical rates (75%).**

The 6 detected defects and 2 undetected defects were the same across both paradigms. This suggests:
- The two undetected defects require specialized activation conditions beyond both testing approaches
- Different test design paradigms don't reveal fundamentally different categories of bugs in this domain
- Complementary strengths exist more in test maintainability and execution speed than in coverage uniqueness

### Results Summary

| Defect # | Description | Detected? |
|----------|-------------|-----------|
| 001 | Incorrect balance calculation | ✓ |
| 002 | Missing validation | ✓ |
| 003 | Wrong transfer amounts | ✓ |
| 004 | No rollback on failure | ✗ |
| 005 | Negative deposits allowed | ✓ |
| 006 | Incorrect reversal logic | ✓ |
| 007 | Duplicate processing | ✓ |
| 008 | Float precision loss | ✗ |

**Detection Rate:** 6/8 (75%)

---

## Project Structure

```
src/ledger/
├── __init__.py              Public API exports
├── exceptions.py            6 custom exception types
├── validators.py            Pure validation functions
├── accounts.py              Account state management
├── transactions.py          Transaction immutability & recording
└── ledger.py               Core orchestration (~500 LOC)

tests/
├── agent_tests/            Suite A: 83 example-based tests (pytest)
│   ├── test_accounts.py
│   ├── test_transactions.py
│   ├── test_reversals.py
│   ├── test_history_and_consistency.py
│   └── test_defect_activation.py
│
└── property_tests/         Suite B: 48 property-based tests (Hypothesis)
    ├── test_invariants.py
    ├── test_sequences.py
    └── test_defect_activation.py

specs/
└── ledger_spec.md          15 behavioral specification rules

mutants/seeded_defects/     8 intentionally seeded defect implementations
└── defect_*.py
```

---

## Specification: Double-Entry Accounting Ledger

The implementation must satisfy **15 explicit behavioral rules**:

1. **Accounts exist in isolation** – Each account maintains independent state
2. **Deposits increase balance** – Only positive deposits are allowed
3. **Withdrawals decrease balance** – Only positive, available amounts can be withdrawn
4. **Transfers move value atomically** – All-or-nothing, no partial transfers
5. **Insufficient funds rejected** – Withdrawals and transfers fail if funds unavailable
6. **Transaction history immutable** – Completed transactions cannot be altered
7. **Reversals restore state** – Reversal decrements balance; original transaction remains in history
8. **Account creation succeeds** – New accounts initialized with zero balance
9. **Duplicate transactions blocked** – Identical operations cannot be reapplied
10. **Interest calculation accurate** – Compound interest computed correctly
11. **Account deletion allowed** – Accounts with zero balance can be deleted
12. **Multi-step transfers track correctly** – A→B→C sequence maintains accuracy
13. **Reversal history complete** – Reversals recorded in transaction history
14. **Concurrent safety** – Operations are logically thread-safe
15. **State consistency invariant** – Sum of all balances = zero (double-entry principle)

---

## Test Paradigms

### Suite A: Example-Based Testing (pytest)

**Approach:** Define specific test cases with known inputs and expected outputs.

**Strengths:**
- Clear, explicit test cases
- Easy to understand failure messages
- Deterministic execution
- Good for edge cases and boundary conditions

**Example:**
```python
def test_deposit_increases_balance():
    ledger = Ledger()
    ledger.create_account("acc1")
    ledger.deposit("acc1", 100)
    assert ledger.get_balance("acc1") == 100
```

### Suite B: Property-Based Testing (Hypothesis)

**Approach:** Define invariants (properties) that must hold for all generated inputs.

**Strengths:**
- Discovers edge cases automatically
- High input diversity
- Catches corner cases humans miss
- Excellent for invariant verification

**Example:**
```python
@given(amounts=st.lists(st.integers(min_value=1, max_value=1000)))
def test_deposit_sequence_increases_balance(amounts):
    ledger = Ledger()
    ledger.create_account("acc1")
    for amt in amounts:
        ledger.deposit("acc1", amt)
    assert ledger.get_balance("acc1") == sum(amounts)
```

---

## Methodology

### Test Independence

Both test suites were designed independently:
- **Suite A** author: Writes based on specification, using example-based approach
- **Suite B** author: Writes based on specification, using property-based approach
- **No cross-reference** during design – Each team doesn't see the other's tests

### Defect Activation

Seeded defects were run against both suites and classified as:
- **DETECTED** – At least one test caught the defect
- **NOT ACTIVATED** – No test triggered the defect behavior

### Metrics

```
Mutation Score = (Defects Detected / Total Defects) × 100
               = 6 / 8 × 100
               = 75%
```

---

## Conclusions

### Key Takeaways

1. **Identical Coverage:** Both paradigms detected the same 75% of defects. This suggests test design paradigm matters less than test breadth and thoughtfulness.

2. **Complementary, Not Competing:** Rather than competing to find different bugs, example-based and property-based tests can complement each other through:
   - **Example tests:** Explicit, understandable, easy to debug
   - **Property tests:** Broad input exploration, automated edge case discovery

3. **Undetected Defects Analysis:**
   - Defect #004 (No rollback) and Defect #008 (Float precision) were missed by both
   - These likely require specialized test conditions or domain knowledge beyond specification

4. **Practical Recommendation:**
   - Use **example-based tests** for critical, understandable cases and regression prevention
   - Use **property-based tests** for exploring behavior space and finding emergent properties
   - Both suites together provide stronger assurance than either alone

---

## Files of Interest

- **`src/ledger/ledger.py`** – Core implementation (~500 LOC)
- **`specs/ledger_spec.md`** – 15 explicit behavioral rules
- **`tests/agent_tests/`** – 83 example-based tests
- **`tests/property_tests/`** – 48 property-based tests
- **`mutants/seeded_defects/`** – 8 intentional defect implementations

---

## Running the Full Experiment

```bash
# Run all tests (both suites)
pytest

# Generate a coverage report
pytest --cov=src --cov-report=html tests/

# Run with verbose output
pytest -v

# Run only defect activation tests
pytest tests/agent_tests/test_defect_activation.py tests/property_tests/test_defect_activation.py -v
```

---

## License

MIT License © 2026 Anand M. Nambiar

---

## Questions?

This project explores an interesting intersection of testing philosophy and practical software quality. The findings suggest that test paradigm alone doesn't determine effectiveness—instead, thoroughness of design and breadth of test cases matter more.

For questions, issues, or discussions about the methodology, feel free to open an issue or start a discussion.
