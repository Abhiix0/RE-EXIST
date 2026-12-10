# AFTERLIFE A15 evaluation

Public repository references were checked on 2026-12-10 UTC. The commit column records the advertised Git HEAD from `git ls-remote` at evaluation time. The expected observations describe what a useful report should substantiate and preserve the limits of the public sources.

| Case | Repository and reference | Expected observations and ambiguities | Sources |
| --- | --- | --- | --- |
| Active | pydantic/pydantic at `84e14d21349f98ac68a3de7d0df7d8904f591b5f` | Recent releases and documented current production support justify active maintenance. Major-version migration needs are separate from dormancy. | [Releases](https://github.com/pydantic/pydantic/releases), [Migration guide](https://github.com/pydantic/pydantic/blob/main/docs/migration.md) |
| Mature, stable scope | pallets/itsdangerous at `672971d66a2ef9f85151e53283113f33d642dabd` | Released signing and serialization library with a stable, narrow purpose. Lower activity alone cannot establish abandonment or feature completeness. | [Repository](https://github.com/pallets/itsdangerous), [Releases](https://github.com/pallets/itsdangerous/releases) |
| Potential dormancy | psf/requests-html at `075ac162dc62fc532037df0d98954ab840a97516` | Long gap in tagged releases and a legacy Python packaging stack warrant review. A release gap supplies no maintainer statement about project status. | [Releases](https://github.com/psf/requests-html/releases), [Pinned packaging file](https://github.com/psf/requests-html/blob/075ac162dc62fc532037df0d98954ab840a97516/setup.py) |
| Archived | atom/atom at `1c3bd35ce238dc0491def9e1780d04748d8e18af` | The owner archive banner and project sunset notice establish archival. A Python-focused inspector has limited coverage of Electron and Node dependencies. | [Archive and README](https://github.com/atom/atom) |
| Explicitly discontinued | python/typed_ast at `567af09d8fc0c3607b90f96fce25b0cfdf25c8ff` | Maintainer documentation announces project end of life and directs supported Python users to the standard library AST. Archive and discontinuation can both be true. | [Pinned maintainer README](https://github.com/python/typed_ast/tree/567af09d8fc0c3607b90f96fce25b0cfdf25c8ff), [Python AST docs](https://docs.python.org/3/library/ast.html) |
| Maintained functional successor | smurfix/flask-script at `f141a3382dd49f53e4e86f7fd0fbcc8b5c0447f4` | Flask's integrated Click CLI now covers the command-extension use case. Compatibility with a particular Flask-Script application needs separate review. | [Original extension](https://github.com/smurfix/flask-script), [Flask CLI](https://flask.palletsprojects.com/en/stable/cli/) |
| Insufficient opportunity evidence | octocat/Hello-World at `7fd1a60b01f91b314f59955a4e4d4e80d8edf11d` | A demonstration repository supplies little evidence of a revival opportunity. Engagement may reflect tutorial activity. | [Repository](https://github.com/octocat/Hello-World) |
| License constraint | octocat/Spoon-Knife at `d0dd1f61b33d64e29d8bc1372a94ef6a2fee76a9` | The pinned demonstration tree has no explicit license file. Treat redistribution rights as unverified. Check applicable terms before reuse. | [Pinned repository tree](https://github.com/octocat/Spoon-Knife/tree/d0dd1f61b33d64e29d8bc1372a94ef6a2fee76a9) |

## Executed checks

- The deterministic evaluation suite passed six tests, with the optional live case skipped. The composed fixtures cover activity, maturity, archival, discontinuation, possible dormancy, an active fork, a license blocker, and a repository missing from the provider.
- A sandboxed invocation of the opt-in live test failed with an empty evidence set. An approved CLI retry of `octocat/Hello-World` with retries disabled reached GitHub at 06:06:31 UTC. GitHub returned a primary rate limit response on the first repository request, with approximately 355 seconds to reset. The pipeline finished in about 0.27 seconds, reported the explicit provider error, preserved incomplete-state metadata, and emitted neither evidence nor a recommendation.
- Initial discovery used one GitHub REST attempt. PyPI, deps.dev, and OSV were never reached in that rate-limited run.
- The reproducible request-count fixture completed both runs. GitHub requests fell from 13 at `699f265` to 10 with snapshot reuse. An independent saved CLI fixture showed that a second invocation required zero deps.dev graph requests after one in the first run, and revalidation preserved the original evidence timestamp.

The bounded opt-in test accepts `REEXIST_A15_LIVE_REPOSITORY` and emits request counts, elapsed time, status, maintenance assessment, commit, evidence count, and error codes. Run it with `REEXIST_RUN_LIVE_GITHUB_TESTS=1` and `uv run pytest -s -m evaluation tests/evaluation/test_afterlife_live_eval.py`. Use the repository references above as the comparison set. The deterministic fixture suite remains independent of network access.

## Live follow-up after the anonymous rate window reopened

All four opt-in smoke runs obtained evidence within their 15-request cap on 2026-12-10 UTC. The smoke assertion checks evidence and budget. A passing smoke assertion can accompany a partial investigation.

| Repository | Status | Outbound attempts | Seconds | Evidence records | Maintenance | Provider errors |
| --- | --- | --- | --- | --- | --- | --- |
| octocat/Hello-World | Completed | GitHub 10 | 5.913 | 15 | Potentially dormant | None |
| pydantic/pydantic | Partial | GitHub 15 | 8.461 | 28 | Active | GitHub budget exhausted |
| python/typed_ast | Partial | GitHub 15 | 7.716 | 29 | Archived | PyPI query blocked by the composed budget, GitHub budget exhausted |
| octocat/Spoon-Knife | Partial | GitHub 10 | 13.320 | 6 | Potentially dormant | GitHub invalid response |

All four inspected commits matched the public Git references in the dataset. Pydantic's active classification agrees with the release evidence. typed-ast's archive status is correct, and the single maintenance label leaves the separate end-of-life observation to the historical evidence. Both demonstration repositories received a potentially dormant maintenance label. Their labels alone provide no basis for an opportunity or market claim.

The 15-request runs sent no network requests to PyPI, OSV, or deps.dev. They therefore establish GitHub retrieval and partial-result behavior only. The cache improvement remains measured with the mocked persisted CLI scenario. Live dependency intelligence, license blocker accuracy, and claim completeness across the full dataset still need measurement. A follow-up evaluation should reserve room for ecosystem retrieval within the shared budget and score opportunity relevance separately from maintenance.

A separate live provider smoke check used one read-only request each. PyPI reported httpx 0.29.0. OSV returned zero advisories for httpx 0.28.1. deps.dev returned seven graph nodes for the same exact version. These checks ran outside the full GitHub investigation and establish provider-level compatibility for those requests.
