"""
Global configuration for proof-over-tests framework.
"""

import os
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).parent.parent

# Source code
SRC_DIR = PROJECT_ROOT / "src"
LEDGER_DIR = SRC_DIR / "ledger"

# Tests
TESTS_DIR = PROJECT_ROOT / "tests"
AGENT_TESTS_DIR = TESTS_DIR / "agent_tests"
PROPERTY_TESTS_DIR = TESTS_DIR / "property_tests"
MUTATION_TESTS_DIR = TESTS_DIR / "mutation_tests"

# Specifications
SPECS_DIR = PROJECT_ROOT / "specs"
LEDGER_SPEC_FILE = SPECS_DIR / "ledger_spec.md"

# Mutations and defects
MUTANTS_DIR = PROJECT_ROOT / "mutants"
SEEDED_DEFECTS_DIR = MUTANTS_DIR / "seeded_defects"

# Verification
VERIFICATION_DIR = PROJECT_ROOT / "verification"

# Dashboard
DASHBOARD_DIR = PROJECT_ROOT / "dashboard"

# Reports and output
REPORTS_DIR = PROJECT_ROOT / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

# Testing configuration
PYTEST_TIMEOUT = 60
HYPOTHESIS_MAX_EXAMPLES = 1000
HYPOTHESIS_DEADLINE = None  # No deadline for financial tests
MUTMUT_TIMEOUT = 10

# Decimal precision for monetary values
DECIMAL_PLACES = 2

# Output file paths
SUITE_A_RESULTS_FILE = REPORTS_DIR / "suite_a_results.json"
SUITE_B_RESULTS_FILE = REPORTS_DIR / "suite_b_results.json"
MUTATION_RESULTS_FILE = REPORTS_DIR / "mutation_results.json"
SEEDED_DEFECTS_RESULTS_FILE = REPORTS_DIR / "seeded_defects_results.json"
COMPARISON_REPORT_FILE = REPORTS_DIR / "comparison_report.json"
FINAL_REPORT_FILE = REPORTS_DIR / "final_report.json"

# Ensure all required directories exist
for directory in [
    SRC_DIR, LEDGER_DIR, TESTS_DIR, AGENT_TESTS_DIR, PROPERTY_TESTS_DIR,
    MUTATION_TESTS_DIR, SPECS_DIR, MUTANTS_DIR, SEEDED_DEFECTS_DIR,
    VERIFICATION_DIR, DASHBOARD_DIR, REPORTS_DIR
]:
    directory.mkdir(parents=True, exist_ok=True)
