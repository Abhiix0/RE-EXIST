# RE:EXIST

> Before the first commit. Beyond the last.

**Product Requirements Document | Version 1.0 | Status: Pre-development**

| Property | Definition |
|---|---|
| Product | RE:EXIST |
| Foundations | BEFORELIFE and AFTERLIFE |
| Category | Agentic software opportunity intelligence |
| Architecture | Single agent, dual investigation strategies |
| Distribution | Proposed free and open source |
| Deployment | Proposed local-first, CLI-first |
| Infrastructure target | ₹0 mandatory expenditure |
| Team | Two developers |

## 1. Executive summary

RE:EXIST investigates what software deserves to be created, revived, extended or abandoned. BEFORELIFE discovers unresolved problems and evaluates new software opportunities. AFTERLIFE discovers dormant open-source projects and evaluates revival opportunities. A shared intelligence engine compares creation, recovery and extension strategies using verifiable evidence.

RE:EXIST is not a generic idea generator. It identifies projects worth investing engineering effort in.

## 2. Vision and mission

**Software should earn its existence.** Reduce wasted engineering effort through autonomous research, technical investigation and evidence-based reasoning.

The product answers whether a problem matters, whether a suitable solution exists, whether a dormant implementation can be recovered, and whether building, reviving, extending or doing nothing is the best approach.

## 3. Problem statement

Developers frequently choose projects based on trends, generic ideas and incomplete research. They may overlook existing solutions, underestimate technical complexity, reinvent recoverable software or build products without validating demand. Dormant software with surviving value is difficult to distinguish from obsolete or stable software.

## 4. Target audience

Primary: software engineering students, independent developers, open-source contributors, indie hackers and developers seeking meaningful portfolio projects.

Secondary: maintainers, technical founders, researchers, innovation teams and hackathon participants.

## 5. Goals

- G01: Discover genuine unresolved software problems.
- G02: Identify dormant software with surviving value.
- G03: Validate opportunities using verifiable evidence.
- G04: Compare creation, revival and extension strategies.
- G05: Evaluate technical and practical feasibility.
- G06: Produce actionable engineering recommendations.
- G07: Reduce unnecessary project development.
- G08: Operate without mandatory paid infrastructure.

## 6. Non-goals

No automatic product generation, repository forks, source modifications, issue submissions or pull requests. No execution of untrusted repository code, guaranteed commercial success, replacement of legal or security review, general-purpose assistant, multi-agent orchestration or mandatory cloud dashboard.

## 7. Product architecture

One reasoning agent uses two investigation strategies and shared deterministic tools. BEFORELIFE and AFTERLIFE are modules, not independent autonomous agents.

```mermaid
flowchart TD
    U[Developer objective] --> A[Single reasoning agent]
    A --> B[BEFORELIFE: Creation intelligence]
    A --> C[AFTERLIFE: Revival intelligence]
    B --> D[Cross-lifecycle comparison]
    C --> D
    D --> E[Evidence, scoring and confidence]
    E --> F[Verdict and dossier]
    F --> G[Local memory and feedback]
```

Shared responsibilities: planning, tool selection, evidence collection, source verification, feasibility, confidence, opportunity comparison, verdicts and persistent investigation memory.

## 8. BEFORELIFE requirements

| ID | Requirement | Expected behavior |
|---|---|---|
| BL-01 | Problem discovery | Discover recurring technical frustrations, workflow limitations and unmet needs from public issues, discussions, forums, documentation and feature requests. |
| BL-02 | Problem clustering | Group related complaints; deduplicate reports and avoid counting copied reports as independent evidence. |
| BL-03 | Demand validation | Assess recurrence, independent reports, recency, severity, workarounds and continued relevance; distinguish demonstrated demand from speculation. |
| BL-04 | Solution discovery | Identify maintained, discontinued and experimental direct and indirect alternatives. |
| BL-05 | Gap analysis | Document limitations, missing capabilities and adoption barriers. |
| BL-06 | Adversarial validation | Search for reasons not to build: adequate alternatives, weak demand, complexity, costs, restrictions or weak differentiation. |
| BL-07 | Technical feasibility | Investigate technologies, APIs, dependencies, infrastructure and implementation constraints. |
| BL-08 | MVP definition | Propose the smallest useful product, exclusions, technologies, effort range, risks and assumptions. |
| BL-09 | Creation dossier | Produce a structured, evidence-backed recommendation. |

## 9. AFTERLIFE requirements

| ID | Requirement | Expected behavior |
|---|---|---|
| AL-01 | Repository discovery | Find potentially dormant projects; filter by language, domain, activity, license, size and ecosystem. |
| AL-02 | Dormancy classification | Distinguish active, low activity, stable/complete, potentially dormant, explicitly discontinued, archived and unknown. Inactivity alone is insufficient. |
| AL-03 | Historical investigation | Inspect commits, releases, announcements, discussions, issues and forks; never invent reasons for inactivity. |
| AL-04 | Surviving demand | Investigate recent compatibility requests, downstream dependencies, package usage, forks and discussions; historical popularity alone is insufficient. |
| AL-05 | Alternatives | Identify maintained replacements and remaining differentiation. |
| AL-06 | Technical archaeology | Bounded read-only inspection of architecture, dependencies, builds, tests, CI, deprecated APIs, runtime compatibility, documentation and known vulnerabilities. |
| AL-07 | License eligibility | Identify licensing restrictions; missing or ambiguous licensing prevents unconditional revival recommendations. |
| AL-08 | Recovery planning | Prioritize blockers, migrations, compatibility, tests, security, documentation, effort and uncertainties. |
| AL-09 | Recovery dossier | Produce a structured report on surviving value, technical condition and recovery strategy. |

## 10. Cross-lifecycle intelligence

- CL-01: Match validated problems to existing and dormant implementations.
- CL-02: Match dormant repositories to evidence that their original problems remain relevant.
- CL-03: Compare building, reviving, extending and avoiding investment.
- CL-04: Reconcile contradictory evidence or explicitly report unresolved uncertainty.
- CL-05: Recommend the most defensible strategy based on demand, feasibility, licensing, effort and competition.

## 11. Unified workflow

1. Receive objective and load developer constraints.
2. Select investigation strategy and discover candidates.
3. Apply deterministic eligibility filters.
4. Collect evidence and investigate promising candidates.
5. Analyze technical feasibility and perform cross-lifecycle research.
6. Search for contradictory evidence and compare strategies.
7. Calculate suitability and confidence.
8. Generate actionable dossier and persist findings.
9. Incorporate explicit user feedback.

Repeat investigation steps when justified, within configurable time, token and API request budgets.

## 12. Operating modes

| Mode | Purpose |
|---|---|
| BEFORELIFE | Discover and investigate new software opportunities. |
| AFTERLIFE | Discover and investigate dormant software opportunities. |
| EXPLORE | Combine both foundations autonomously. |
| COMPARE | Compare strategies for a specific opportunity. |

## 13. Developer profile

Optional preferences: languages, interests, experience, learning objectives, available time, team size, budget, complexity, license preferences and excluded domains. Personalization affects suitability, not factual evidence.

## 14. Opportunity scoring

| Dimension | Proposed weight |
|---|---:|
| Evidence of demand | 25% |
| Unmet need | 20% |
| Technical feasibility | 20% |
| Competitive differentiation | 15% |
| Engineering effort feasibility | 10% |
| Long-term usefulness | 10% |
| Total | 100% |

Scores range from 0 to 100 using documented rubrics and evidence. Unknown is not negative. Avoid unsupported precision. Apply legal and technical eligibility gates separately. Confidence is independent of suitability. Weights require empirical calibration.

## 15. Confidence

| Level | Definition |
|---|---|
| High | Multiple reliable sources support major findings. |
| Moderate | Relevant evidence exists but important uncertainties remain. |
| Low | Evidence is limited, indirect or contradictory. |
| Insufficient | A defensible recommendation cannot be produced. |

## 16. Unified verdicts

| Verdict | Meaning |
|---|---|
| BUILD | Develop a new solution. |
| REVIVE | Recover a dormant implementation. |
| MODERNIZE | Update the technical foundation of an existing implementation. |
| REIMAGINE | Retain the concept but redesign the implementation. |
| EXTEND | Improve a maintained solution. |
| PROTOTYPE | Conduct a limited experiment before committing. |
| INVESTIGATE | Gather additional evidence. |
| PRESERVE | Retain software without unnecessary changes. |
| PASS | Do not pursue under current conditions. |

Every verdict includes justification, evidence and uncertainty.

## 17. Dossier specification

Required sections: opportunity ID, mode, executive summary, problem statement, target users, demand evidence, existing solutions, relevant repositories, competitive gaps, technical feasibility, licensing, security, implementation or recovery roadmap, effort range, alternative strategies, risks and assumptions, score, confidence, verdict, evidence references and investigation timestamp.

Outputs: terminal summary, Markdown and structured JSON.

## 18. Evidence management

Each evidence record contains a unique ID, source URL, source type, retrieval timestamp, publication timestamp when available, supported claim, relevant extract, reliability assessment and investigation ID.

Major factual claims must be traceable to evidence. Distinguish verified observations, reasonable inferences, user-provided information, unverified assumptions and missing information.

## 19. Persistent memory

Store developer preferences, investigated opportunities, evidence, dossiers, repository assessments, feedback, history and cached research locally. Users can inspect, export and delete stored data. Memory reduces repeated research and improves discovery through explicit feedback.

## 20. Proposed technical architecture

| Component | Technology |
|---|---|
| Language | Python |
| Agent framework | PydanticAI |
| Inference | Groq / Ollama |
| Validation | Pydantic |
| HTTP | HTTPX |
| Repository intelligence | GitHub REST and GraphQL |
| Package intelligence | PyPI |
| Dependency intelligence | deps.dev |
| Vulnerabilities | OSV |
| Static analysis | Python AST / Tree-sitter |
| Web extraction | Trafilatura |
| Database | SQLite |
| CLI | Typer / Rich |
| Tests | pytest |
| Quality | Ruff / mypy |
| CI | GitHub Actions |
| Distribution | PyPI |

Web discovery provider remains unresolved. Architecture principles: typed tool contracts, structured outputs, deterministic filtering and scoring, bounded research, provider independence, read-only research, local persistence and independently testable modules.

## 21. Proposed repository structure

```text
reexist/
├── src/reexist/
│   ├── agent/
│   ├── beforelife/
│   ├── afterlife/
│   ├── intelligence/
│   ├── tools/
│   ├── evidence/
│   ├── scoring/
│   ├── memory/
│   ├── dossiers/
│   ├── models/
│   ├── config/
│   └── cli/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── evaluation/
│   └── fixtures/
├── docs/
├── examples/
├── .github/
├── pyproject.toml
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
└── LICENSE
```

## 22. CLI requirements

Brand: RE:EXIST. Proposed executable: `reexist` (avoids colon restrictions).

```bash
reexist init
reexist beforelife discover --domain devtools
reexist beforelife inspect "Local development portability"
reexist afterlife discover --language python
reexist afterlife inspect owner/repository
reexist explore --domain backend
reexist compare <opportunity-id>
reexist dossiers list
reexist dossiers show <id>
reexist export <id> --format markdown
reexist feedback <id>
reexist config
```

Provide understandable progress, actionable errors and graceful handling of incomplete investigations.

## 23. Security requirements

Treat external content as untrusted data; prevent prompt injection from overriding tool permissions. Never automatically execute downloaded code. Keep secrets outside source control and redact credentials from logs and exports. Restrict network operations, validate tool arguments and responses, enforce timeouts and budgets, respect access policies and rate limits, avoid unauthorized personal information collection and sanitize exports.

## 24. Non-functional requirements

| Category | Requirement |
|---|---|
| Reliability | Preserve valid partial findings on failure. |
| Explainability | Provide evidence and reasoning summaries. |
| Maintainability | Clear interfaces and responsibilities. |
| Portability | Target Windows, Linux and macOS. |
| Privacy | Local configuration and memory by default; disclose external inference data transfers. |
| Cost | No mandatory paid infrastructure for supported MVP workflow. |
| Performance | Bounded requests, caching and configurable budgets. |
| Reproducibility | Record inputs, timestamps and model configuration. |
| Extensibility | Replace or add research providers without redesign. |
| Testability | Deterministic fixtures and mocked external services. |

## 25. MVP scope

Initial proposed domain: Python open-source developer tools.

Included: profile, GitHub discovery, public problem discovery, both investigation strategies, basic technical archaeology, alternatives research, cross-lifecycle comparison, scoring, verdicts, local persistence, CLI, Markdown/JSON dossiers and real-world evaluation.

Deferred: dashboard, desktop application, autonomous code changes, deep multi-language analysis, background monitoring, multi-user collaboration, cloud sync, automated outreach and commercial forecasting.

## 26. Development roadmap

| Phase | Deliverable |
|---|---|
| P00 | Competitive research, feasibility and scope validation |
| P01 | Foundation, architecture and shared data contracts |
| P02 | Research tools, evidence storage and provider integrations |
| P03-A | BEFORELIFE module |
| P03-B | AFTERLIFE module |
| P04 | Single-agent orchestration and investigation controls |
| P05 | Cross-lifecycle intelligence and strategy comparison |
| P06 | Scoring, confidence and dossiers |
| P07 | CLI, persistence and feedback |
| P08 | Security hardening and real-world evaluation |
| P09 | Documentation, packaging and initial release |

P03-A and P03-B may run in parallel after shared contracts are stable. Every phase requires explicit acceptance criteria, automated tests and accurate Git commits.

## 27. Team responsibilities

**Developer A (Abhi), AFTERLIFE:** repository discovery, dormancy classification, history, static analysis, dependency/license assessment and recovery planning.

**Developer B, BEFORELIFE:** problem discovery, clustering, demand validation, alternatives, competitive gaps and MVP planning.

**Shared:** architecture, agent orchestration, evidence contracts, integrations, cross-lifecycle intelligence, scoring, verdicts, CLI, testing, documentation and releases. Use shared interfaces and independently testable modules.

## 28. Evaluation and success metrics

| Metric | Measurement |
|---|---|
| Evidence validity | Sampled claims supported by cited sources |
| Dormancy accuracy | Agreement with manually reviewed evidence |
| Problem relevance | Discovered problems judged meaningful |
| Alternative discovery | Identification of known relevant alternatives |
| Technical accuracy | Agreement with manual code review |
| Verdict usefulness | Reviewer assessment of decision support |
| Time savings | Investigation time versus manual research |
| Efficiency | Requests, tokens and execution time |
| Uncertainty handling | Detection of insufficient or contradictory evidence |

Include positive, negative and ambiguous cases. The agent must demonstrate the ability to reject weak opportunities. Numerical thresholds remain to be calibrated.

## 29. MVP acceptance criteria

- [ ] BEFORELIFE discovers and investigates a real problem using evidence.
- [ ] AFTERLIFE discovers and investigates a potentially dormant repository.
- [ ] One shared agent executes both strategies.
- [ ] Cross-lifecycle analysis compares building, reviving and extending.
- [ ] Every major factual claim has supporting evidence or an uncertainty label.
- [ ] Negative and inconclusive verdicts are supported.
- [ ] Configured investigation budgets are respected.
- [ ] External failures do not corrupt local data.
- [ ] Untrusted repository code is never executed.
- [ ] Automated tests cover critical workflows.
- [ ] CLI installation and usage are documented.
- [ ] Real-world evaluation demonstrates useful recommendations.
- [ ] At least one supported end-to-end workflow requires no mandatory paid services.

## 30. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Hallucinated demand | Evidence requirements and verification |
| False abandonment | Multiple signals and uncertainty |
| Incomplete competitor discovery | Multiple strategies and bounded follow-up |
| Rate limits | Caching, backoff and budgets |
| Model inconsistency | Structured outputs, validation and fixtures |
| Prompt injection | Strict permissions and untrusted-content isolation |
| License ambiguity | Eligibility gates and human review |
| Scope creep | Python-first MVP and deferred features |
| Subjective scoring | Documented rubrics and calibration |
| Paid research dependencies | Provider abstraction and feasibility validation |
| Team integration conflicts | Shared contracts, branch discipline and integration tests |

## 31. Future opportunities

Additional ecosystems, scheduled discovery, personalized feeds, interactive dashboards, comparative repository intelligence, collaboration, historical tracking, shareable dossiers, provider plugins and developer tool integrations. Future features must strengthen the core mission.

## 32. Decisions and validation status

**Locked:** RE:EXIST brand, BEFORELIFE and AFTERLIFE foundations, one shared product, single-agent architecture.

**Proposed:** cross-lifecycle intelligence, CLI-first/local-first MVP, Python developer tools, stack, scoring weights, team responsibilities and roadmap.

**Pending:** GitHub/PyPI/trademark availability, competitive differentiation, free research providers and API quotas, model selection, scoring calibration, dormancy thresholds, investigation budgets, open-source license, evaluation dataset and cross-platform feasibility.

This PRD is a product specification, not a verified competitive audit or implementation design. Complete P00 before locking technical choices.

## 33. Definition of success

A developer enters an area of technical interest and receives a small collection of thoroughly investigated opportunities with evidence, feasibility, alternatives and defensible recommendations. RE:EXIST helps developers decide what to build and what not to build. Its value is measured by decision quality, not idea quantity.

---

**BEFORELIFE:** Discover what deserves to exist.

**AFTERLIFE:** Recover what deserves to return.

**RE:EXIST — One agent. Two foundations. Evidence before engineering.**
