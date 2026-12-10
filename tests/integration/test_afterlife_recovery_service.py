"""Integration tests for AFTERLIFE recovery assessment synthesis."""

import pytest

from reexist.afterlife.archaeology import (
    ParsedManifest,
    RepositoryStructure,
    TechnicalArchaeologyAssessment,
)
from reexist.afterlife.archaeology import (
    TestAndCIAssessment as RepositoryTestAndCIAssessment,
)
from reexist.afterlife.demand import DemandAssessment, DemandStatus
from reexist.afterlife.dormancy import DormancyAssessment, MaintenanceSignals
from reexist.afterlife.licensing import LicenseAssessment, LicenseEligibilityStatus
from reexist.afterlife.recovery import assess_recovery
from reexist.models import ConfidenceLevel, FeasibilityStatus, MaintenanceStatus


@pytest.mark.integration
def test_assess_recovery_synthesizes_findings_and_adapts_to_shared_contract() -> None:
    """Synthesizes dormancy, demand, archaeology, and license into RecoveryAssessment."""
    dormancy = DormancyAssessment(
        repository="org/tool",
        status=MaintenanceStatus.POTENTIALLY_DORMANT,
        confidence=ConfidenceLevel.MODERATE,
        signals=MaintenanceSignals(repository="org/tool", days_since_last_commit=500),
    )
    demand = DemandAssessment(
        repository="org/tool",
        status=DemandStatus.DEMONSTRATED,
        confidence=ConfidenceLevel.MODERATE,
    )
    archaeology = TechnicalArchaeologyAssessment(
        repository="org/tool",
        commit_sha="1234567",
        structure=RepositoryStructure(layout_style="src_layout", total_files_in_tree=5),
        manifests=[ParsedManifest(file_path="pyproject.toml", format="pyproject.toml")],
        testing_ci=RepositoryTestAndCIAssessment(
            tests_presence="present", ci_presence="absent_in_scope"
        ),
    )
    lic = LicenseAssessment(
        repository="org/tool",
        status=LicenseEligibilityStatus.PERMISSIVE_COMPATIBLE,
        spdx_id="MIT",
        permission_to_modify=True,
        permission_to_redistribute=True,
    )

    recovery = assess_recovery(
        "org/tool",
        dormancy=dormancy,
        demand=demand,
        archaeology=archaeology,
        license_assessment=lic,
    )
    assert recovery.feasibility_status == FeasibilityStatus.CONDITIONALLY_FEASIBLE
    assert recovery.is_license_compatible is True
    assert recovery.modernization_tasks
    shared = recovery.to_shared_feasibility()
    assert shared.status == FeasibilityStatus.CONDITIONALLY_FEASIBLE
    assert shared.license_name == "MIT"
