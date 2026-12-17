# Live provider verification

Recorded 2026-12-17. Mandatory fixtures remain credential-independent.

## Groq

No Groq credential or model configuration was present in the execution
environment. The existing provider, structured-output adapter, request
tracking, retry handling and token accounting were exercised with deterministic
fixtures. Live structured output, usage reporting, timeouts and invalid
provider responses remain unverified. A live run requires an authorized model,
credential and explicit `--allow-paid` opt-in. No paid inference was invoked.


## Ollama

No Ollama executable or configured endpoint and model was present in the
execution environment. The provider and its deterministic HTTP fixtures remain
available. Live structured output, cancellation and model failure remain
unverified. No model was downloaded.


## Anonymous GitHub

Three optional live checks passed in a separate run on 2026-12-17.
The bounded AFTERLIFE inspection of `octocat/Hello-World` completed in 6.88 s.
It issued 10 GitHub requests, traced 16 evidence records and classified
maintenance as potentially dormant at [the inspected commit](https://github.com/octocat/Hello-World/tree/7fd1a60b01f91b314f59955a4e4d4e80d8edf11d). The input was a public smoke fixture, so
the classification is a system observation with limited evaluation value.

The dormancy-oriented discovery returned five candidates. It consumed six
requests, then surfaced GitHub rate limiting and a search coverage cap.
Candidate ranking remains distinct from verified revival suitability.
No ecosystem provider was reached in the repository inspection, as shown
by the request counts. No inference tokens were consumed.


## Public problem research

Two production runtime checks used the objective “Python dependency lockfile
reproducibility,” an eight-request limit and a 12-second deadline. The checks
ran without model inference, general web search, credentials or database
persistence.

| Mode | Status and verdict | HTTP attempts | Observations |
| --- | --- | --- | --- |
| BEFORELIFE | Completed, PASS | GitHub 4, Hacker News 1, Stack Exchange 1 | 5.44 s, 8 evidence records, no reported provider errors. |
| EXPLORE | Partial, INVESTIGATE | GitHub 3 | 2.56 s, 2 evidence records, seed allocation exhausted before establishing a cross-lifecycle relationship. |

These runs exercised public provider access and bounded execution. They leave
live relationship accuracy, maintained-alternative coverage and calibrated
recommendation quality unverified. No cached result or token usage was
reported in these runs.


## Coverage by provider

| Provider | Configuration used | Verification |
| --- | --- | --- |
| GitHub REST | Anonymous public access | Fixture-tested and live-tested. |
| GitHub Discussions | Optional token missing | Fixture-tested. Live access unavailable. |
| Hacker News and Stack Exchange | Public endpoints | Fixture-tested and exercised by the live BEFORELIFE run. |
| PyPI, OSV and deps.dev investigation clients | Existing defaults available | Fixture-tested. The live repository sample made no requests to them. |
| DDGS web search and public extraction | Optional web search disabled in the bounded live runs | Fixture-tested. Live research not exercised in these runs. |
| Groq and Ollama | Optional configuration unavailable | Fixture-tested. Live inference blocked as described above. |
