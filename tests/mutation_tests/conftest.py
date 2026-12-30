"""
Mutation testing configuration and utilities.

This module provides shared configuration and utilities for mutation testing
both Suite A and Suite B.
"""

import pytest
from pathlib import Path


@pytest.fixture
def project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).parent.parent.parent


@pytest.fixture
def src_dir(project_root: Path) -> Path:
    """Return the src directory."""
    return project_root / "src"


@pytest.fixture
def mutants_dir(project_root: Path) -> Path:
    """Return the mutants directory."""
    return project_root / "mutants"
