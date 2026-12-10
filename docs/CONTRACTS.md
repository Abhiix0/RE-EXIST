# Shared Data Contracts (`reexist.models`)

> **Status: Provisional (Phase 00).** These contracts are ready for parallel `BEFORELIFE` and `AFTERLIFE` development and remain provisional until jointly approved by both developers.

## Design Guarantees

1. **Provider Independence**: Contracts use pure Pydantic v2 models and `StrEnum` values with zero coupling to any LLM provider or HTTP client.
2. **Source Traceability**: Records hold validated source URLs, source types, retrieval times, claims and extracts. References carry the originating record ID, URL and source type.
3. **Timezone-Aware Timestamps**: All datetime fields use Pydantic's `AwareDatetime` (defaulting to UTC via `utc_now()`), rejecting naive timestamps.
4. **Unknown vs. Negative Distinction**:
   - `FeasibilityStatus.UNKNOWN` is distinct from `FeasibilityStatus.INFEASIBLE`.
   - `FeasibilityAssessment.is_license_compatible` uses `bool | None` (`None` = unknown, `False` = incompatible, `True` = compatible).
   - `ClaimEpistemicStatus` distinguishes `VERIFIED_OBSERVATION`, `REASONABLE_INFERENCE`, `USER_PROVIDED`, `UNVERIFIED_ASSUMPTION`, and `MISSING_INFORMATION`.
   - `ConfidenceLevel` is modeled independently of `opportunity_score`.
5. **Partial Result Representation**: `InvestigationStatus.PARTIAL` pairs with `PartialResultInfo` and `errors: list[InvestigationError]` so valid partial findings are preserved on budget exhaustion or tool failures.
6. **Strict Validation**: `ReexistBaseModel` sets `extra="forbid"` and `str_strip_whitespace=True`.

## Contract Inventory

### Enums (`reexist.models.enums`)

- `InvestigationMode`: `beforelife`, `afterlife`, `explore`, `compare`
- `InvestigationStatus`: `pending`, `in_progress`, `completed`, `partial`, `failed`, `cancelled`
- `ConfidenceLevel`: `high`, `moderate`, `low`, `insufficient`
- `UnifiedVerdict`: `build`, `revive`, `modernize`, `reimagine`, `extend`, `prototype`, `investigate`, `preserve`, `pass`
- `SourceType`, `ClaimEpistemicStatus`, `EvidenceReliability`, `FeasibilityStatus`, `MaintenanceStatus`, `RiskSeverity`, `ErrorSeverity`

### Core Models (`reexist.models.evidence`, `reexist.models.investigation`)

- `InvestigationBudget`: `max_duration_seconds`, `max_requests`, `max_tokens`, `max_candidates`, `allow_paid_providers`
- `InvestigationRequest`: Input objective, mode, optional `target_repository`, `domain`, `languages`, `constraints`, and `budget`
- `EvidenceRecord` & `EvidenceReference`: Source-traceable claims and lightweight pointers
- `FeasibilityAssessment`: Technical summary, license compatibility (`bool | None`), blockers, and explicit `unknown_factors`
- `AlternativeSolution`: Existing maintained/dormant/discontinued solutions with strengths and gaps
- `Risk`: Categorized risk with severity, mitigation, and blocker flag
- `InvestigationError` & `PartialResultInfo`: Structured error and incomplete-stage metadata
- `InvestigationResult`: Unified output produced by both `BEFORELIFE` and `AFTERLIFE`

AFTERLIFE preserves valid observations on provider failure, budget exhaustion and cancellation. Its adapter emits a partial result when findings do not support a recommendation, because the current shared contract requires a verdict for completed results. Shared scoring and dossier consumers should preserve retrieval timestamps, uncertainty and contradictory observations. [Integration handoff](integration/AFTERLIFE_A15_HANDOFF.md)

## Representative Examples

### 1. Creating an Investigation Request

```python
from reexist.models import InvestigationBudget, InvestigationMode, InvestigationRequest

request = InvestigationRequest(
    mode=InvestigationMode.AFTERLIFE,
    objective="Evaluate whether a dormant Python CLI tool can be safely revived.",
    target_repository="example-org/dormant-cli",
    languages=["python"],
    budget=InvestigationBudget(max_requests=30, allow_paid_providers=False),
)
```

### 2. Recording Traceable Evidence and a Partial Result

```python
from reexist.models import (
    ClaimEpistemicStatus,
    ConfidenceLevel,
    ErrorSeverity,
    EvidenceRecord,
    EvidenceReliability,
    InvestigationError,
    InvestigationMode,
    InvestigationResult,
    InvestigationStatus,
    PartialResultInfo,
    SourceType,
)

record = EvidenceRecord(
    evidence_id="ev-001",
    investigation_id="inv-123",
    source_url="https://github.com/example-org/dormant-cli",
    source_type=SourceType.GITHUB_REPO,
    claim="No commits in the default branch for 28 months.",
    extract="Last commit pushed on 2024-08-10.",
    epistemic_status=ClaimEpistemicStatus.VERIFIED_OBSERVATION,
    reliability=EvidenceReliability.HIGH,
)

partial = InvestigationResult(
    investigation_id="inv-123",
    request_id=request.request_id,
    mode=InvestigationMode.AFTERLIFE,
    status=InvestigationStatus.PARTIAL,
    summary="Repository dormancy verified; dependency vulnerability scan timed out.",
    confidence=ConfidenceLevel.LOW,
    evidence=[record],
    unknowns=["Transitive dependency vulnerability status"],
    errors=[
        InvestigationError(
            code="OSV_TIMEOUT",
            message="OSV API request timed out after 10s.",
            component="intelligence.osv",
            severity=ErrorSeverity.RECOVERABLE,
            retryable=True,
        )
    ],
    partial_info=PartialResultInfo(
        is_partial=True,
        completed_stages=["repository_discovery", "dormancy_classification"],
        incomplete_stages=["vulnerability_scan", "verdict"],
        reason="External OSV timeout",
    ),
)
```

