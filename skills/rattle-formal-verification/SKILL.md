---
name: rattle-formal-verification
description: Use when planning, implementing, or reviewing a bounded formal-verification integration with Anthropic Rattle in this Python/FastAPI travel-support project.
---

# Rattle formal verification

Use this skill for future Rattle verification work in this repository. The project does not currently integrate Rattle.

## Scope and limitations

- Rattle does not directly prove arbitrary Python, LangGraph, LLM outputs, Ateve responses, Pinecone, or NeMo Guardrails.
- Do not claim Python runtime behavior is formally verified merely because a separate Rattle model proves similar properties.
- Rattle is an unaudited research preview. Do not present it as production security enforcement or use it to verify untrusted or malicious code.
- If Rattle cannot be reproducibly built and safely integrated in a supported environment, stop before adding a fake or duplicated runtime check. Explain the blocker and propose a bounded prototype.

## Workflow

1. Inspect the repository, especially `app/main.py`, `app/graph.py`, `app/agents.py`, `app/services/safety.py`, existing tests, and `README.md`.
2. Consult Anthropic's current official Rattle repository and documentation. Confirm its status, license, platform support, build requirements, and any documented way to call verified Rattle code from Python. Report incompatibilities; do not invent an integration path.
3. Formally specify the existing sensitive-action approval state machine. Verify only properties supported by Rattle's current tooling:
   - A request resumes only if that session has a pending approval and the supplied approval ID matches.
   - Approval decisions are strict booleans; only `true` authorizes the approval branch.
   - A pending approval blocks another chat request for the same session.
   - Rejection never authorizes an operation.
   - No real booking, cancellation, refund, or payment is executed.
4. Define the state, transitions, preconditions, postconditions, and invariants. If a supported integration exists, make the Python approval path use the proved component without duplicating or bypassing its policy.
5. Preserve session scoping, one-time approval IDs, API responses, and current behavior. Add focused Python tests for matching and mismatched IDs, missing approvals, strict booleans, approve/reject outcomes, and chat attempts while approval is pending.
6. Clearly document the properties proved, unverified areas, assumptions, trust boundaries, and integration limitations.

## Repository structure

- Inspect the current official Rattle repository layout and follow applicable upstream conventions instead of inventing a parallel structure.
- Organize each Rattle crate with source, specifications, and proofs in the upstream-conventional locations, such as `src/`, `specs/`, and `proofs/`.
- Put reusable Rattle-specific utilities in an appropriate `tools/` location only when needed.
- Preserve this application's existing Python layout. Keep the Rattle integration isolated and do not move or rename unrelated files.
- Do not copy or vendor the entire upstream Rattle repository, its tools, or its skills. Adapt only what is needed, preserve license notices, and document deviations.

## Optional AWS verification

- Do not add Rattle to app startup or the production image unless the application actually needs a compiled Rattle component at runtime.
- Run formal verification as a separate, opt-in CI workflow, manually triggerable and/or triggered when verification-related files change.
- Keep ordinary Python tests and AWS deployments independent of the optional Rattle job. A skipped job must never be reported as a successful proof.
- Run Rattle checks only on a dedicated, isolated x86-64 Linux runner with AVX2. Do not run untrusted pull-request code on a persistent self-hosted runner; use an ephemeral or otherwise sandboxed environment.
- Pin and record the Rattle/toolchain revision. Save proof logs and results against the exact commit SHA.
- If the Rattle job fails or is skipped, do not label that commit formally verified; state the job result explicitly.
- Distinguish build-time verification from runtime requirements. If no compiled Rattle component is used by the app, production images should not need the Rattle compiler or proof toolchain. If a compiled component is required, verify its target and runtime requirements against the chosen AWS environment.
- Check target architecture before proposing AWS support. Current upstream Rattle documentation specifies x86-64 Linux with AVX2; do not assume ARM/Graviton or managed serverless support.

## Documentation and validation

- Update the root `README.md` with the verification scope, Rattle limitations, optional CI workflow, toolchain requirements, supported target, build/runtime distinction, and AWS constraints.
- Base tool/software requirements on current upstream instructions. These may include Rattle/AnTT, Bazelisk, Rust/rustup and Cargo, GCC, Bash, and GNU coreutils; verify before documenting them.
- Clearly state Rattle is not integrated until a working integration is implemented and validated. Do not describe planned tools as already used.
- Include exact commands for the proof and Python tests, and explain how to inspect the commit-specific CI result.
- Ensure the Rattle proof/check runs reproducibly in the documented supported environment, focused Python tests pass, and existing API behavior is preserved.
- Make sure optional CI results are visible and tied to a commit, while intentionally skipped checks do not block standard AWS deployment.
- In the final report, list proved properties, unverified areas, toolchain requirements, AWS limitations, commands to run checks, and whether the Rattle job passed, failed, or was skipped.
