# BEFORELIFE LLM Provider Evaluation (P00)

**Phase:** P00 — Research and Technical Feasibility
**Date:** 2026-12-09
**Constraint:** Zero mandatory infrastructure costs (`allow_paid_providers=False` by default), provider-independent business logic, strict Pydantic structured outputs, and tool calling support.

---

## 1. Provider Comparison

### 1.1 Ollama (Local Inference)
- **Structured Output Support:** **Yes (Native).** Since Ollama v0.5.0+, structured outputs use grammar-constrained decoding (`llama.cpp` JSON schema constraints), guaranteeing schema conformance even on smaller models.
- **Tool Calling:** **Yes.** Supported on tool-tuned open-weights models (`qwen2.5`, `llama3.1`, `llama3.2`, `mistral`). Models < 8B can struggle with complex multi-tool schemas; 7B–14B+ recommended.
- **Pydantic Compatibility:** **Native via PydanticAI** (`OllamaModel` / OpenAI-compatible `/v1` endpoint).
- **Context Window:** Configurable (typically 8k–128k depending on model and local RAM/VRAM).
- **Latency:** Hardware-dependent (fast on Apple Silicon / NVIDIA GPU; slower on CPU-only laptops).
- **Free-Tier Limitations:** None — 100% local, zero API quotas, zero rate limits.
- **Local Inference Feasibility:** High for 3B–8B quantized models (`llama3.2`, `qwen2.5:7b`) on 8–16 GB RAM machines; 14B–32B requires 16–32+ GB RAM/VRAM.
- **Reliability & Lock-in:** Fully offline-capable; zero vendor lock-in.
- **Operating Cost:** **₹0 / \$0.**

---

### 1.2 Groq (Cloud LPU Inference)
- **Structured Output Support:** **Yes.** OpenAI-compatible `response_format` (`json_schema` with `strict: true` and `json_object`).
- **Tool Calling:** **Yes.** Native OpenAI-compatible `tools` parameter.
- **Pydantic Compatibility:** **Native via PydanticAI** (`groq:llama-3.3-70b-versatile`, etc.).
- **Context Window:** Up to 128k on supported Llama 3.x models, **but** practically constrained by free-tier **Tokens Per Minute (TPM)**.
- **Latency:** Ultra-low latency (LPU hardware), ideal for interactive CLI UX.
- **Free-Tier Limitations (Per-Model Quotas):**
  - **Llama 3.1 8B / Fast models:** ~30 RPM, ~14,400 RPD, ~6,000–8,000 TPM, ~500k TPD.
  - **Llama 3.3 70B / Larger models:** ~30 RPM, ~1,000 RPD, **~8,000 TPM**, ~100k–200k TPD.
  - **Critical Constraint — The 8K TPM Trap:** Sending large unchunked prompts (e.g., raw scraped threads or long GitHub issues) in a single call will immediately trigger HTTP `413` or `429` errors even on the first request of the day.
- **Reliability & Lock-in:** High speed, but requires internet and API key (`GROQ_API_KEY`); subject to free-tier quota changes.
- **Operating Cost:** **₹0** on free tier (no credit card required).

---

### 1.3 Google Gemini API (Google AI Studio Free Tier)
- **Structured Output Support:** **Yes** (native JSON schema / PydanticAI `google-gla:` provider).
- **Tool Calling:** **Yes.**
- **Context Window:** Very large (up to 1M tokens on Flash variants), making it strong for synthesis if needed.
- **Free-Tier Limitations:** No credit card required, but strict RPM (~5 RPM on flagship Flash to ~15 RPM on Flash-Lite) and RPD/TPM caps; note that Google AI Studio free tier prompts may be used for product improvement per Google's free-tier terms (must be disclosed if used).
- **Operating Cost:** **₹0** on free tier.

---

### 1.4 OpenRouter (`:free` Models)
- **Structured Output & Tool Calling:** Varies by underlying open-weights `:free` model; inconsistent across providers.
- **Free-Tier Limitations:** Global cap of **20 RPM** and **50 RPD** (unless ≥ \$10 lifetime credits purchased, which boosts to 1,000 RPD).
- **Verdict:** Useful as a secondary fallback via OpenAI-compatible endpoint, not a primary MVP target due to 50 RPD cap and inconsistent structured output reliability.

---

## 2. Evaluation Matrix

| Criterion | Ollama (Local) | Groq (Free Tier) | Gemini AI Studio (Free) | OpenRouter (`:free`) |
|---|---|---|---|---|
| **Cost** | ₹0 (Local) | ₹0 (Free tier) | ₹0 (Free tier) | ₹0 (50 RPD cap) |
| **Structured Outputs** | Native (grammar) | Native (`strict: true`) | Native | Model-dependent |
| **Tool Calling** | Yes (7B+ best) | Yes | Yes | Model-dependent |
| **PydanticAI Support** | First-class | First-class | First-class | OpenAI-compat |
| **TPM / Context Trap** | Hardware RAM bound | **8K TPM cap** | Moderate RPM (5–15) | Strict 50 RPD |
| **Offline / Privacy** | **100% Local** | Cloud (disclose) | Cloud (disclose) | Cloud (disclose) |
| **MVP Role** | **Primary (Local)** | **Primary (Cloud Free)** | **Optional Secondary** | **Optional Fallback** |

---

## 3. Architectural Recommendations

1. **Provider Abstraction (`reexist.agent`):**
   - Never hardcode Groq or Ollama API calls inside `reexist.beforelife` modules.
   - Use **PydanticAI's model abstraction** behind a thin `ModelFactory` / `LLMProviderConfig` in `reexist.agent` + `reexist.config`, allowing seamless switching via `REEXIST_LLM_PROVIDER` (`ollama` | `groq` | `gemini` | `openai_compat`).
2. **Design for the 8K TPM Ceiling:**
   - Because Groq's free tier enforces ~8,000 TPM, BEFORELIFE must **pre-filter, truncate, and chunk** extracted evidence deterministically in Python *before* sending context to the LLM. Never dump raw HTML or 50 full GitHub issues into one LLM call.
3. **Deterministic First, LLM Second:**
   - Use Python for HTTP fetching, deduplication, timestamp/recency filtering, rubric arithmetic, and URL validation. Reserve LLM calls for semantic problem extraction, cluster labeling, gap synthesis, and adversarial critique.
4. **Privacy Disclosure:**
   - Per `PRD.md` Section 24, clearly disclose to the user when an external cloud provider (Groq/Gemini) is active vs. local-only Ollama.
