"""
Streamlit dashboard for Proof Over Tests verification framework.

Displays comprehensive verification results, comparisons, and metrics.
"""

import streamlit as st
import json
from pathlib import Path
from typing import Dict, Any

# Configure page
st.set_page_config(
    page_title="Proof Over Tests Dashboard",
    page_icon="✓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Add custom styling
st.markdown("""
    <style>
    .main {
        padding-top: 2rem;
    }
    .metric-box {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 20px;
        margin: 10px 0;
    }
    </style>
    """, unsafe_allow_html=True)


def load_json_file(file_path: Path) -> Dict[str, Any]:
    """Load JSON file safely.

    Args:
        file_path: Path to JSON file.

    Returns:
        Dictionary, or empty dict if file not found.
    """
    if not file_path.exists():
        return {}
    try:
        with open(file_path, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def render_header() -> None:
    """Render page header."""
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.title("✓ Proof Over Tests")
        st.subtitle("Independent Verification Framework for AI-Generated Code")


def render_executive_summary(final_report: Dict[str, Any]) -> None:
    """Render executive summary section.

    Args:
        final_report: Final report data.
    """
    st.header("📋 Executive Summary")

    if final_report and "executive_summary" in final_report:
        summary = final_report["executive_summary"]
        st.markdown(f"**Overview:** {summary.get('overview', 'N/A')}")

        st.markdown("**Key Findings:**")
        for finding in summary.get("key_findings", []):
            st.markdown(f"• {finding}")


def render_test_results(final_report: Dict[str, Any]) -> None:
    """Render test results section.

    Args:
        final_report: Final report data.
    """
    st.header("🧪 Test Results")

    if final_report and "test_results" in final_report:
        col1, col2 = st.columns(2)

        suite_a = final_report["test_results"].get("suite_a", {})
        suite_b = final_report["test_results"].get("suite_b", {})

        with col1:
            st.subheader("Suite A: Agent-Written Tests")
            st.metric(
                "Total Tests",
                suite_a.get("total_tests", 0),
                delta=f"{suite_a.get('passed', 0)} passed"
            )
            st.metric(
                "Pass Rate",
                suite_a.get("pass_rate", "N/A")
            )
            st.info(f"**Description:** {suite_a.get('description', 'N/A')}")

        with col2:
            st.subheader("Suite B: Property-Based Tests")
            st.metric(
                "Total Tests",
                suite_b.get("total_tests", 0),
                delta=f"{suite_b.get('passed', 0)} passed"
            )
            st.metric(
                "Pass Rate",
                suite_b.get("pass_rate", "N/A")
            )
            st.info(f"**Description:** {suite_b.get('description', 'N/A')}")


def render_methodology(final_report: Dict[str, Any]) -> None:
    """Render methodology section.

    Args:
        final_report: Final report data.
    """
    st.header("🔬 Methodology")

    if final_report and "methodology" in final_report:
        methodology = final_report["methodology"]

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Approach")
            st.markdown(f"**Specification-Driven:** {methodology.get('specification_driven', 'N/A')}")
            st.markdown(f"**Independence:** {methodology.get('independence', 'N/A')}")
            st.markdown(f"**Coverage:** {methodology.get('coverage', 'N/A')}")

        with col2:
            st.subheader("Key Invariants")
            if "invariants_verified" in methodology:
                for i, invariant in enumerate(methodology["invariants_verified"], 1):
                    st.markdown(f"{i}. {invariant}")


def render_artifacts(final_report: Dict[str, Any]) -> None:
    """Render artifacts section.

    Args:
        final_report: Final report data.
    """
    st.header("📁 Project Artifacts")

    if final_report and "artifact_locations" in final_report:
        artifacts = final_report["artifact_locations"]

        col1, col2, col3 = st.columns(3)

        with col1:
            st.subheader("Source Code")
            st.markdown(f"**Specification:** `{artifacts.get('specification', 'N/A')}`")
            st.markdown(f"**Implementation:** `{artifacts.get('implementation', 'N/A')}`")

        with col2:
            st.subheader("Tests")
            st.markdown(f"**Suite A:** `{artifacts.get('suite_a_tests', 'N/A')}`")
            st.markdown(f"**Suite B:** `{artifacts.get('suite_b_tests', 'N/A')}`")

        with col3:
            st.subheader("Verification")
            st.markdown(f"**Seeded Defects:** `{artifacts.get('seeded_defects', 'N/A')}`")
            st.markdown(f"**Tools:** `{artifacts.get('verification_tools', 'N/A')}`")


def render_conclusion(final_report: Dict[str, Any]) -> None:
    """Render conclusion section.

    Args:
        final_report: Final report data.
    """
    st.header("✨ Conclusion & Recommendations")

    if final_report and "conclusion" in final_report:
        conclusion = final_report["conclusion"]

        st.success(conclusion.get("summary", "N/A"))

        st.info(f"**Recommendation:** {conclusion.get('recommendation', 'N/A')}")


def render_comparison_metrics(comparison_report: Dict[str, Any]) -> None:
    """Render comparison metrics section.

    Args:
        comparison_report: Comparison report data.
    """
    st.header("📊 Suite Comparison")

    if comparison_report and "metrics" in comparison_report:
        metrics = comparison_report["metrics"]

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Test Coverage")
            st.metric("Suite A Tests", metrics.get("suite_a_tests", 0))
            st.metric("Suite B Tests", metrics.get("suite_b_tests", 0))

        with col2:
            st.subheader("Pass Rates")
            st.metric("Suite A", metrics.get("suite_a_pass_rate", "N/A"))
            st.metric("Suite B", metrics.get("suite_b_pass_rate", "N/A"))


def render_sidebar() -> None:
    """Render sidebar with navigation and information."""
    st.sidebar.title("Navigation")

    page = st.sidebar.radio(
        "Select Page",
        ["Overview", "Test Results", "Methodology", "Artifacts", "Comparison"],
    )

    st.sidebar.markdown("---")
    st.sidebar.title("About This Framework")
    st.sidebar.markdown("""
    **Proof Over Tests** demonstrates how independently designed verification
    systems can identify defects that AI-generated unit tests might miss.

    **Key Concept:** Compare two testing approaches:
    - Suite A: Conventional unit tests (agent-written)
    - Suite B: Property-based tests (independent verification)
    """)

    st.sidebar.markdown("---")
    st.sidebar.title("Resources")
    st.sidebar.markdown("""
    - [Specification](specs/ledger_spec.md)
    - [Implementation](src/ledger/)
    - [Tests](tests/)
    - [Reports](reports/)
    """)

    return page


def main() -> None:
    """Main application entry point."""
    # Load data
    reports_dir = Path(__file__).parent.parent / "reports"

    final_report = load_json_file(reports_dir / "final_report.json")
    comparison_report = load_json_file(reports_dir / "comparison_report.json")
    suite_a_results = load_json_file(reports_dir / "suite_a_results.json")
    suite_b_results = load_json_file(reports_dir / "suite_b_results.json")

    # Render sidebar and get page selection
    page = render_sidebar()

    # Render header
    render_header()

    # Render selected page
    if page == "Overview":
        render_executive_summary(final_report)
        render_comparison_metrics(comparison_report)
        render_conclusion(final_report)

    elif page == "Test Results":
        render_test_results(final_report)

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Suite A Detailed Results")
            if suite_a_results:
                st.json(suite_a_results)
            else:
                st.info("No Suite A results available")

        with col2:
            st.subheader("Suite B Detailed Results")
            if suite_b_results:
                st.json(suite_b_results)
            else:
                st.info("No Suite B results available")

    elif page == "Methodology":
        render_methodology(final_report)

    elif page == "Artifacts":
        render_artifacts(final_report)

    elif page == "Comparison":
        render_comparison_metrics(comparison_report)

        st.subheader("Full Comparison Report")
        if comparison_report:
            st.json(comparison_report)
        else:
            st.info("No comparison report available")

    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: #888; font-size: 0.9em;'>
        <p>Proof Over Tests Framework v1.0.0</p>
        <p>Independent Verification Framework for AI-Generated Code</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
