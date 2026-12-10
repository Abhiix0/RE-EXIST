# BEFORELIFE Shared Data Contracts Proposal (P01)

**Phase:** P01 — Architecture and Shared Contracts
**Status:** Proposed for Joint Review — **No files in `src/reexist/models/` have been modified yet.**
**Base Contracts Inspected:** `src/reexist/models/enums.py`, `evidence.py`, `investigation.py`

---

## 1. Existing Contracts Audit (Avoid Duplication)

Inspection of `src/reexist/models/` shows four requested concepts already exist in provisional form:
- **Evidence** → `EvidenceRecord` and `EvidenceReference` (`evidence.py`)
- **TechnicalFeasibility** → `FeasibilityAssessment` (`investigation.py`)
- **ExistingSolution** → `AlternativeSolution` (`investigation.py`)
- **InvestigationResult** → `InvestigationResult` (`investigation.py`)

**Design Rule:** Extend or compose existing models with optional (`default=None` / `default_factory=list`) fields rather than creating duplicate models, ensuring 100% backward compatibility with AFTERLIFE and existing Phase 00 tests. All models inherit `ReexistBaseModel` (`extra="forbid"`, `str_strip_whitespace=True`) and use `AwareDatetime` (UTC).

---

## 2. Proposed Enum Additions (`reexist.models.enums`)

| Enum | Values | Purpose |
|---|---|---|
| `ProblemSeverity` | `critical`, `high`, `medium`, `low`, `unknown` | Standardizes user-impact severity in `ProblemStatement` and `DemandAssessment`. |
| `SolutionType` | `commercial_saas`, `open_source`, `library_or_framework`, `cli_tool`, `manual_workaround`, `unknown` | Categorizes `ExistingSolution` / `AlternativeSolution` (`BL-04`). |
| `ScoreDimension` | `demand_evidence`, `unmet_need`, `technical_feasibility`, `competitive_differentiation`, `effort_feasibility`, `long_term_usefulness` | Identifies the 6 deterministic PRD Section 14 scoring dimensions. |

---

## 3. Detailed Model Specifications

### 3.1 `SourceMetadata` *(New)*
- **Purpose:** Captures structured provenance metadata for any fetched public item (author context, community, engagement signals, canonical URL) without polluting `EvidenceRecord` with source-specific schemas.
- **Fields & Types:**
  - `source_type: SourceType` *(Required)*
  - `source_url: AnyUrl` *(Required)*
  - `canonical_url: AnyUrl | None = None` *(Optional)*
  - `platform_item_id: str | None = Field(default=None, max_length=200)` *(Optional)*
  - `community_or_repo: str | None = Field(default=None, max_length=200)` *(Optional)*
  - `author_handle: str | None = Field(default=None, max_length=120)` *(Optional)*
  - `published_at: AwareDatetime | None = None` *(Optional)*
  - `retrieved_at: AwareDatetime = Field(default_factory=utc_now)` *(Required, default UTC)*
  - `engagement_score: int | None = Field(default=None, ge=0)` *(Optional — upvotes/reactions/stars)*
  - `comment_count: int | None = Field(default=None, ge=0)` *(Optional)*
  - `content_hash: str | None = Field(default=None, min_length=16, max_length=128)` *(Optional — SHA-256 hex for deduplication)*
- **Validation Rules:** `extra="forbid"`, `AnyUrl` enforces valid URL scheme, `AwareDatetime` rejects naive datetimes, counts `>= 0`.
- **Relationships:** Embedded optionally in `EvidenceRecord.metadata` and referenced by `ProblemStatement`.
- **Serialization:** Standard Pydantic JSON (`AnyUrl` → string, `AwareDatetime` → ISO-8601 UTC).
- **Compatibility:** Purely additive.

---

### 3.2 `EvidenceRecord` & `EvidenceReference` *(Existing — Minor Additive Extension)*
- **Purpose:** Core source-traceable evidence unit linking a factual claim or observation to its extract and origin (`PRD.md` Sec 18).
- **Existing Fields:** `evidence_id`, `investigation_id`, `source_url`, `source_type`, `retrieved_at`, `published_at`, `claim`, `extract`, `epistemic_status`, `reliability`, `notes`.
- **Proposed Optional Addition:**
  - `metadata: SourceMetadata | None = None` *(Optional)* — Preserves author/community/engagement/hash provenance when available.
  - `is_contradictory: bool = False` *(Optional, default `False`)* — Flags adversarial/counter-evidence (`BL-06`).
- **Validation Rules:** Existing `min_length`/`max_length` constraints preserved; `to_reference()` remains unchanged.
- **Compatibility:** Default values ensure all existing Phase 00 fixtures and AFTERLIFE calls remain valid without changes.

---

### 3.3 `ProblemStatement` *(New — `BL-01`)*
- **Purpose:** Represents a single extracted developer frustration, workflow bottleneck, or unmet need from one public report.
- **Fields & Types:**
  - `problem_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=128)` *(Required, auto-UUID)*
  - `title: str = Field(min_length=3, max_length=250)` *(Required)*
  - `description: str = Field(min_length=10, max_length=2500)` *(Required)*
  - `affected_users: str | None = Field(default=None, max_length=300)` *(Optional)*
  - `domain: str | None = Field(default=None, max_length=120)` *(Optional)*
  - `severity: ProblemSeverity = ProblemSeverity.UNKNOWN` *(Optional, default `unknown`)*
  - `reported_workaround: str | None = Field(default=None, max_length=1000)` *(Optional)*
  - `source_metadata: SourceMetadata | None = None` *(Optional)*
  - `evidence_refs: list[EvidenceReference] = Field(default_factory=list)` *(Required non-empty for verified problems; validated in pipeline)*
- **Validation Rules:** `title` and `description` stripped and non-empty; `evidence_refs` must contain valid `EvidenceReference`s.
- **Relationships:** Grouped into `ProblemCluster.member_problems`.
- **Serialization & Compatibility:** Purely additive JSON-serializable model.

---

### 3.4 `ProblemCluster` *(New — `BL-02`)*
- **Purpose:** Groups semantically related `ProblemStatement`s across sources while deduplicating cross-posts and preserving independent evidence counts.
- **Fields & Types:**
  - `cluster_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=128)` *(Required)*
  - `canonical_title: str = Field(min_length=3, max_length=250)` *(Required)*
  - `summary: str = Field(min_length=10, max_length=3000)` *(Required)*
  - `member_problem_ids: list[str] = Field(min_length=1)` *(Required, >=1 problem ID)*
  - `membership_confidences: dict[str, float] = Field(default_factory=dict)` *(Optional, `0.0 <= v <= 1.0`)*
  - `duplicate_count: int = Field(default=0, ge=0)` *(Optional, default 0)*
  - `independent_source_count: int = Field(ge=1)` *(Required, `>= 1`)*
  - `representative_evidence_refs: list[EvidenceReference] = Field(default_factory=list)` *(Optional)*
- **Validation Rules:** `@field_validator("membership_confidences")` ensures all scores are in `[0.0, 1.0]`; `independent_source_count <= len(member_problem_ids) + duplicate_count` check or `>= 1`.
- **Relationships:** Links to `ProblemStatement` via `member_problem_ids` and feeds `DemandAssessment`.
- **Compatibility:** Purely additive.

---

### 3.5 `DemandAssessment` *(New — `BL-03`)*
- **Purpose:** Separates genuine, recurring developer demand from isolated complaints or social popularity.
- **Fields & Types:**
  - `cluster_id: str = Field(min_length=1, max_length=128)` *(Required)*
  - `independent_reports: int = Field(ge=0)` *(Required)*
  - `evidence_diversity_count: int = Field(ge=0)` *(Required — distinct `SourceType` / communities)*
  - `recency_summary: str = Field(min_length=1, max_length=500)` *(Required)*
  - `latest_evidence_at: AwareDatetime | None = None` *(Optional)*
  - `severity: ProblemSeverity = ProblemSeverity.UNKNOWN` *(Optional)*
  - `workaround_prevalence: str | None = Field(default=None, max_length=500)` *(Optional)*
  - `is_unresolved: bool | None = None` *(Optional — `None` = unknown)*
  - `demand_signal_strength: ConfidenceLevel = ConfidenceLevel.INSUFFICIENT` *(Optional)*
  - `demand_rationale: str = Field(min_length=1, max_length=2000)` *(Required)*
  - `supporting_evidence_refs: list[EvidenceReference] = Field(default_factory=list)` *(Optional)*
  - `contradictory_evidence_refs: list[EvidenceReference] = Field(default_factory=list)` *(Optional)*
- **Validation Rules:** `independent_reports >= 0`, `evidence_diversity_count >= 0`, `AwareDatetime` for `latest_evidence_at`. `is_unresolved=None` preserves unknown-vs-negative distinction.
- **Relationships:** Consumed by `OpportunityAssessment` and `reexist.scoring`.

---

### 3.6 `ExistingSolution` / `AlternativeSolution` *(Existing Extension Proposal — `BL-04`)*
- **Existing Model:** `AlternativeSolution` (`investigation.py`) already has `name`, `url`, `maintenance_status`, `summary`, `strengths`, `gaps`, `evidence_refs`.
- **Proposal (Avoid Duplication):** **Keep `AlternativeSolution`** as the canonical shared contract and add two optional fields (`solution_type: SolutionType = SolutionType.UNKNOWN`, `pricing_summary: str | None = Field(default=None, max_length=300)`), plus optionally export `ExistingSolution = AlternativeSolution` as a type alias if desired for readability.
- **Joint Review Question:** Confirm whether extending `AlternativeSolution` is preferred over introducing a separate `ExistingSolution` class.

---

### 3.7 `CompetitorAssessment` *(New — `BL-05` & `BL-06`)*
- **Purpose:** Synthesizes competitive landscape, adoption barriers, defensible gaps, and adversarial counter-arguments across discovered `AlternativeSolution`s.
- **Fields & Types:**
  - `solutions_evaluated: list[AlternativeSolution] = Field(default_factory=list)` *(Optional)*
  - `market_saturation_summary: str = Field(min_length=1, max_length=1500)` *(Required)*
  - `defensible_gaps: list[str] = Field(default_factory=list)` *(Optional)*
  - `adoption_barriers: list[str] = Field(default_factory=list)` *(Optional)*
  - `adversarial_counter_arguments: list[str] = Field(default_factory=list)` *(Optional — `BL-06` reasons not to build)*
  - `existing_solutions_sufficient: bool | None = None` *(Optional — `None` = unknown)*
  - `evidence_refs: list[EvidenceReference] = Field(default_factory=list)` *(Optional)*
- **Validation Rules:** `existing_solutions_sufficient=None` preserves unknown state.
- **Relationships:** References `AlternativeSolution`s; consumed by `OpportunityAssessment` and `reexist.scoring`.

---

### 3.8 `FeasibilityAssessment` *(Existing `TechnicalFeasibility` Equivalent — `BL-07`)*
- **Existing Model:** `FeasibilityAssessment` (`investigation.py`) already has `status`, `technical_summary`, `is_license_compatible`, `license_name`, `blockers`, `unknown_factors`, `estimated_effort`, `evidence_refs`.
- **Proposal (Avoid Duplication):** **Reuse `FeasibilityAssessment`** for `BL-07`. Optionally add:
  - `required_technologies: list[str] = Field(default_factory=list)`
  - `security_considerations: list[str] = Field(default_factory=list)`
  - `estimated_monthly_cost_usd: float | None = Field(default=None, ge=0.0)` (enables explicit `0.0` verification).
- **Compatibility:** Fully backward-compatible with AFTERLIFE.

---

### 3.9 `MVPPlan` *(New — `BL-08`)*
- **Purpose:** Defines the smallest useful product scope, explicit exclusions, architecture, milestones, and acceptance criteria.
- **Fields & Types:**
  - `problem_statement: str = Field(min_length=10, max_length=1500)` *(Required)*
  - `target_users: list[str] = Field(min_length=1)` *(Required)*
  - `core_functionality: list[str] = Field(min_length=1)` *(Required)*
  - `non_goals: list[str] = Field(default_factory=list)` *(Optional, strongly populated by planner)*
  - `suggested_stack: list[str] = Field(default_factory=list)` *(Optional)*
  - `architecture_overview: str = Field(min_length=10, max_length=2500)` *(Required)*
  - `milestones: list[str] = Field(default_factory=list)` *(Optional)*
  - `estimated_complexity: str = Field(min_length=1, max_length=200)` *(Required)*
  - `risks: list[str] = Field(default_factory=list)` *(Optional)*
  - `assumptions: list[str] = Field(default_factory=list)` *(Optional)*
  - `acceptance_criteria: list[str] = Field(default_factory=list)` *(Optional)*
  - `future_improvements: list[str] = Field(default_factory=list)` *(Optional)*
- **Validation Rules:** `target_users` and `core_functionality` must have at least 1 non-empty item.
- **Relationships:** Attached optionally to `OpportunityAssessment.mvp_plan` (omitted when verdict is `PASS`).

---

### 3.10 `OpportunityAssessment` *(New — BEFORELIFE Aggregate)*
- **Purpose:** Aggregates the complete BEFORELIFE investigation output for one primary opportunity cluster so `InvestigationResult` stays clean and AFTERLIFE remains decoupled.
- **Fields & Types:**
  - `opportunity_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=128)` *(Required)*
  - `primary_cluster: ProblemCluster` *(Required)*
  - `secondary_clusters: list[ProblemCluster] = Field(default_factory=list)` *(Optional)*
  - `demand: DemandAssessment` *(Required)*
  - `competitors: CompetitorAssessment` *(Required)*
  - `feasibility: FeasibilityAssessment | None = None` *(Optional)*
  - `mvp_plan: MVPPlan | None = None` *(Optional — `None` if rejected/`PASS` or partial)*
  - `key_assumptions: list[str] = Field(default_factory=list)` *(Optional)*
- **Relationships:** Attached optionally to `InvestigationResult.beforelife_assessment`.

---

### 3.11 `ScoreBreakdown` *(New — Deterministic Rubric)*
- **Purpose:** Provides transparent, explainable, deterministic scoring across the 6 PRD Section 14 dimensions (`0–100`), never invented as an opaque LLM number.
- **Fields & Types:**
  - `demand_evidence_score: float | None = Field(default=None, ge=0.0, le=100.0)` *(weight 25%)*
  - `unmet_need_score: float | None = Field(default=None, ge=0.0, le=100.0)` *(weight 20%)*
  - `technical_feasibility_score: float | None = Field(default=None, ge=0.0, le=100.0)` *(weight 20%)*
  - `competitive_differentiation_score: float | None = Field(default=None, ge=0.0, le=100.0)` *(weight 15%)*
  - `effort_feasibility_score: float | None = Field(default=None, ge=0.0, le=100.0)` *(weight 10%)*
  - `long_term_usefulness_score: float | None = Field(default=None, ge=0.0, le=100.0)` *(weight 10%)*
  - `weights: dict[ScoreDimension, float]` *(Default PRD weights summing to `1.0`)*
  - `weighted_total: float | None = Field(default=None, ge=0.0, le=100.0)` *(Computed or `None` if critical dimensions missing)*
  - `missing_dimensions: list[ScoreDimension] = Field(default_factory=list)` *(Explicitly tracks unknown dimensions)*
  - `dimension_rationales: dict[ScoreDimension, str] = Field(default_factory=dict)`
- **Validation Rules:** `@model_validator(mode="after")` verifies `weights` sum to `1.0` (`±1e-6`). Missing dimensions remain `None` rather than `0.0`.

---

### 3.12 `ConfidenceAssessment` *(New)*
- **Purpose:** Models epistemic confidence independently from `ScoreBreakdown`, evaluating source reliability, independent evidence count, recency, contradictions, and missing information.
- **Fields & Types:**
  - `level: ConfidenceLevel = ConfidenceLevel.INSUFFICIENT` *(Required)*
  - `source_reliability_summary: str = Field(min_length=1, max_length=500)` *(Required)*
  - `independent_evidence_count: int = Field(ge=0)` *(Required)*
  - `contradiction_count: int = Field(default=0, ge=0)` *(Required)*
  - `missing_information: list[str] = Field(default_factory=list)` *(Optional)*
  - `rationale: str = Field(min_length=1, max_length=1500)` *(Required)*

---

### 3.13 `OpportunityVerdict` *(New)*
- **Purpose:** Encapsulates the final strategic decision (`UnifiedVerdict`), justification, supporting evidence pointers, and unresolved uncertainties.
- **Fields & Types:**
  - `verdict: UnifiedVerdict` *(Required — supports all 9 PRD verdicts)*
  - `rationale: str = Field(min_length=10, max_length=2500)` *(Required)*
  - `confidence: ConfidenceLevel` *(Required)*
  - `key_evidence_refs: list[EvidenceReference] = Field(default_factory=list)` *(Optional)*
  - `unresolved_uncertainties: list[str] = Field(default_factory=list)` *(Optional)*
  - `eligibility_gate_passed: bool = True` *(Required — e.g., license/security gate)*

---

### 3.14 `InvestigationResult` *(Existing — Minimal Additive Extension)*
- **Existing Fields:** `investigation_id`, `request_id`, `mode`, `status`, `summary`, `verdict`, `verdict_rationale`, `confidence`, `opportunity_score`, `feasibility`, `alternatives`, `risks`, `evidence`, `unknowns`, `errors`, `partial_info`, `started_at`, `completed_at`.
- **Proposed Optional Additions:**
  - `beforelife_assessment: OpportunityAssessment | None = None` *(Optional — populated in `BEFORELIFE`/`EXPLORE`/`COMPARE` modes)*
  - `score_breakdown: ScoreBreakdown | None = None` *(Optional)*
  - `confidence_assessment: ConfidenceAssessment | None = None` *(Optional)*
  - `opportunity_verdict: OpportunityVerdict | None = None` *(Optional)*
- **Compatibility:** 100% backward-compatible with all Phase 00 tests and AFTERLIFE workflows (which leave `beforelife_assessment=None`).
