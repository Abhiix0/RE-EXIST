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
