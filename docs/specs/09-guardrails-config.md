# Step 9 — `guardrails/config.yml`

## Purpose

Configure NVIDIA NeMo Guardrails with one input rail and one output rail, both run by Claude.

## Depends on

- [Step 2](02-requirements.md): `nemoguardrails` and `langchain-anthropic` installed.
- [Model rules](README.md#models).

## Public interface

The directory `guardrails/` is loaded with `RailsConfig.from_path("guardrails")` in [spec 11](11-safety.md). This file supplies the model and rail settings; `prompts.yml` ([spec 10](10-guardrails-prompts.md)) supplies the prompts.

## Behavior

The file declares:

| Key | Value |
|---|---|
| `models` | One entry: `type: main`, `engine: anthropic`, `model: claude-haiku-5-5` |
| `rails.input.flows` | `self check input` |
| `rails.output.flows` | `self check output` |

- `self check input` and `self check output` are NeMo's built-in flows. They need the `self_check_input` and `self_check_output` prompts from step 10 and no Colang files.
- No dialog rails, retrieval rails or custom actions are defined. The guardrails only classify a message as allowed or blocked; LangGraph generates the answers.
- The model here is the fast model. `safety.py` also passes `get_fast_llm()` to `LLMRails`, which takes precedence, so `ANTHROPIC_MODELS` stays the single place to change it. Keep the ID in this file in step with the default.

## Error handling

A malformed file makes `RailsConfig.from_path` raise at startup. That is intended: the application must not start without its safety checks.

## Acceptance criteria

- `RailsConfig.from_path("guardrails")` loads without error once step 10 is done.
- The loaded config lists exactly one input flow and one output flow.
- A self-check call completes against `claude-haiku-5-5` without a 400. NeMo may send a `temperature` with its self-check tasks, and Haiku 5.5 rejects non-default sampling values. This has not been verified against the pinned `nemoguardrails` range: if the call is rejected, remove the sampling parameter for these tasks rather than changing the model.

## Out of scope

- Jailbreak-detection, fact-checking or PII rails from the NeMo library.
- Streaming through the rails.
