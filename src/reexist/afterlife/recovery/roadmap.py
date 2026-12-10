"""Evidence-backed modernization roadmap builder for AFTERLIFE."""

from __future__ import annotations

from reexist.afterlife.archaeology import TechnicalArchaeologyAssessment
from reexist.afterlife.dependencies import (
    DependencyHealthAssessment,
    DependencyHealthStatus,
    VulnerabilityAssessment,
    VulnerabilityExposureStatus,
)
from reexist.afterlife.history import HistoricalAssessment
from reexist.afterlife.recovery.models import ModernizationCategory, ModernizationTask
from reexist.models import SourceType


def build_modernization_roadmap(
    *,
    archaeology: TechnicalArchaeologyAssessment | None = None,
    dependency_health: DependencyHealthAssessment | None = None,
    vulnerabilities: VulnerabilityAssessment | None = None,
    history: HistoricalAssessment | None = None,
) -> list[ModernizationTask]:
    """Construct prioritized, read-only modernization tasks from technical findings."""
    tasks: list[ModernizationTask] = []
    idx = 1

    def next_id() -> str:
        nonlocal idx
        tid = f"mod-{idx:02d}"
        idx += 1
        return tid

    if vulnerabilities is not None:
        affected = [
            item.dependency.normalized_name
            for item in vulnerabilities.items
            if item.status
            in {
                VulnerabilityExposureStatus.CONFIRMED_AFFECTED,
                VulnerabilityExposureStatus.POTENTIALLY_AFFECTED_UNRESOLVED,
            }
        ]
        if affected:
            tasks.append(
                ModernizationTask(
                    task_id=next_id(),
                    category=ModernizationCategory.SECURITY_REMEDIATION,
                    priority=1,
                    title="Remediate OSV-flagged dependency advisories",
                    supporting_finding=f"OSV advisories found for: {', '.join(affected[:5])}.",
                    expected_outcome="Dependencies upgraded to non-vulnerable versions.",
                    validation_criteria="Clean OSV query on updated lockfile.",
                    effort_uncertainty="moderate",
                    evidence_refs=[record.to_reference() for record in vulnerabilities.evidence],
                )
            )

    if dependency_health is not None:
        blocked = [
            item.dependency.normalized_name
            for item in dependency_health.items
            if item.status
            in {
                DependencyHealthStatus.UNSUPPORTED_PYTHON,
                DependencyHealthStatus.POTENTIALLY_DISCONTINUED,
            }
        ]
        if blocked:
            tasks.append(
                ModernizationTask(
                    task_id=next_id(),
                    category=ModernizationCategory.DEPENDENCY_REPLACEMENT,
                    priority=1,
                    title="Replace or upgrade incompatible/stale dependencies",
                    supporting_finding=(
                        f"Incompatible or stale dependencies: {', '.join(blocked[:5])}."
                    ),
                    expected_outcome="All runtime dependencies support target Python 3.12+.",
                    validation_criteria="Dependency resolution succeeds on target Python.",
                    effort_uncertainty="high",
                    evidence_refs=[
                        record.to_reference()
                        for record in dependency_health.evidence
                        if record.source_type == SourceType.PYPI_PACKAGE
                    ],
                )
            )

    if archaeology is not None:
        legacy_manifests = [
            m.file_path for m in archaeology.manifests if m.format in {"setup.py", "setup.cfg"}
        ]
        has_pyproject = any(m.format == "pyproject.toml" for m in archaeology.manifests)
        if legacy_manifests and not has_pyproject:
            tasks.append(
                ModernizationTask(
                    task_id=next_id(),
                    category=ModernizationCategory.PACKAGING_MODERNIZATION,
                    priority=2,
                    title="Migrate legacy packaging to PEP 621 pyproject.toml",
                    supporting_finding=f"Legacy manifests detected: {', '.join(legacy_manifests)}.",
                    expected_outcome="Declarative pyproject.toml with reproducible lockfile.",
                    validation_criteria="Wheel and sdist build cleanly via PEP 517 backend.",
                    effort_uncertainty="low",
                    evidence_refs=archaeology.evidence_refs,
                )
            )

        obsolete_files = [pf.file_path for pf in archaeology.python_files if pf.obsolete_constructs]
        parse_failed = [
            pf.file_path for pf in archaeology.python_files if not pf.parsed_successfully
        ]
        if obsolete_files or parse_failed:
            tasks.append(
                ModernizationTask(
                    task_id=next_id(),
                    category=ModernizationCategory.RUNTIME_MODERNIZATION,
                    priority=2,
                    title="Modernize obsolete Python constructs and syntax",
                    supporting_finding=(
                        f"Obsolete/unparsed Python files: "
                        f"{', '.join((obsolete_files + parse_failed)[:5])}."
                    ),
                    expected_outcome="Source parses and runs cleanly on Python 3.12+.",
                    validation_criteria="AST/linter checks and test suite pass on target Python.",
                    effort_uncertainty="moderate",
                    evidence_refs=archaeology.evidence_refs,
                )
            )

        if archaeology.testing_ci is not None:
            if archaeology.testing_ci.tests_presence == "absent_in_scope":
                tasks.append(
                    ModernizationTask(
                        task_id=next_id(),
                        category=ModernizationCategory.TEST_RESTORATION,
                        priority=2,
                        title="Establish automated test suite",
                        supporting_finding="No test directory or test files detected in scope.",
                        expected_outcome="Baseline pytest regression suite covering core paths.",
                        validation_criteria="All tests pass in isolated environment.",
                        effort_uncertainty="high",
                        evidence_refs=archaeology.evidence_refs,
                    )
                )
            elif archaeology.testing_ci.tests_presence == "present":
                tasks.append(
                    ModernizationTask(
                        task_id=next_id(),
                        category=ModernizationCategory.COMPATIBILITY_INVESTIGATION,
                        priority=3,
                        title="Verify existing test suite in isolated sandbox",
                        supporting_finding="Tests exist in repository; runtime status is unknown.",
                        expected_outcome="Confirmed baseline test pass/fail status.",
                        validation_criteria="Sandboxed test run report.",
                        effort_uncertainty="low",
                        evidence_refs=archaeology.evidence_refs,
                    )
                )

            if archaeology.testing_ci.ci_presence == "absent_in_scope":
                tasks.append(
                    ModernizationTask(
                        task_id=next_id(),
                        category=ModernizationCategory.CI_RESTORATION,
                        priority=3,
                        title="Add GitHub Actions CI verification workflow",
                        supporting_finding="No CI workflow configuration detected.",
                        expected_outcome="Automated lint, type-check, and test CI pipeline.",
                        validation_criteria="CI workflow passes on pull requests.",
                        effort_uncertainty="low",
                        evidence_refs=archaeology.evidence_refs,
                    )
                )

    if history is not None and history.lifecycle.stated_purpose is None:
        tasks.append(
            ModernizationTask(
                task_id=next_id(),
                category=ModernizationCategory.DOCUMENTATION_RECOVERY,
                priority=4,
                title="Recover README usage and architecture documentation",
                supporting_finding="Stated project purpose could not be verified from README.",
                expected_outcome="Clear README with installation and scope documentation.",
                validation_criteria="Documentation review complete.",
                effort_uncertainty="low",
            )
        )

    tasks.sort(key=lambda t: (t.priority, t.task_id))
    return tasks
