"""Shared pytest fixtures for RE:EXIST test suites."""

import pytest

from reexist.models import (
    EvidenceRecord,
    InvestigationBudget,
    InvestigationMode,
    InvestigationRequest,
    InvestigationResult,
)
from tests.fixtures import (
    make_budget,
    make_completed_result,
    make_evidence_record,
    make_partial_result,
    make_request,
)


@pytest.fixture
def sample_budget() -> InvestigationBudget:
    """Return a default valid investigation budget."""
    return make_budget()


@pytest.fixture
def sample_beforelife_request() -> InvestigationRequest:
    """Return a valid BEFORELIFE investigation request."""
    return make_request(mode=InvestigationMode.BEFORELIFE)


@pytest.fixture
def sample_afterlife_request() -> InvestigationRequest:
    """Return a valid AFTERLIFE investigation request."""
    return make_request(mode=InvestigationMode.AFTERLIFE)


@pytest.fixture
def sample_evidence_record() -> EvidenceRecord:
    """Return a valid, source-traceable evidence record."""
    return make_evidence_record()


@pytest.fixture
def sample_completed_result() -> InvestigationResult:
    """Return a valid completed investigation result."""
    return make_completed_result()


@pytest.fixture
def sample_partial_result() -> InvestigationResult:
    """Return a valid partial investigation result."""
    return make_partial_result()

