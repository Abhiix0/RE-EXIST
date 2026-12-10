# AFTERLIFE Dormancy Classification Policy (`reexist.afterlife.dormancy`)

## Policy Principles

1. **Inactivity alone never proves abandonment.** A repository with old commits is classified as `POTENTIALLY_DORMANT`, not confirmed abandoned, unless an explicit maintainer discontinuation or archive signal is observed.
2. **Explicit maintainer statements outweigh activity heuristics.** `ARCHIVED`, `EXPLICITLY_DISCONTINUED`, `MOVED_TO_SUCCESSOR`, and `STABLE_COMPLETE` statements take precedence over commit timestamps.
3. **Metadata updates are not maintenance.** `GitHubRepository.updated_at` changes on stars or description edits and is never used as a code-maintenance signal; `pushed_at` and meaningful commits are used instead.
4. **Automated commits are separated.** Dependency bot commits (`dependabot`, `renovate`, `github-actions`, `chore(deps):`) are tracked separately from meaningful maintainer commits.
5. **Unknowns remain explicit.** Missing metadata or history produces `MaintenanceStatus.UNKNOWN` with `ConfidenceLevel.INSUFFICIENT`.

## Provisional Thresholds (`DormancyThresholds`)

Thresholds (`active_commit_days=90`, `low_activity_commit_days=365`, `dormant_commit_days=365`) are marked `is_provisional=True` and require empirical calibration against the Phase A12 evaluation dataset.

## Known Limitations

- Keyword detection for explicit lifecycle statements inspects repository descriptions, READMEs, and maintainer-authored issues; statements in external blogs or wikis require Phase A05/A13 web integration.
- `maintainer_issue_responses_180d` uses issue author/updater attribution from sampled issues; deep comment-thread inspection is bounded by request budgets.

