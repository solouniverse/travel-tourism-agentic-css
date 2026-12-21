# Step 3 — `.env.example`

## Purpose

Document every setting the application reads, so a new developer can copy the file to `.env` and fill it in.

## Depends on

Nothing.

## Public interface

A dotenv file of `KEY=value` lines. The variable names are fixed by the [shared conventions](README.md#environment-variables).

## Behavior

Status: done.

- Variables are grouped under comment headings: Application, Anthropic, Ateve Web Search, OpenAI, Pinecone. The names and defaults are those in the [environment table](README.md#environment-variables).
- Every non-secret variable is filled in with its default, so the example works once the keys are added. The four `*_API_KEY` variables and `ATEVE_MEDIA_BASE_URL` are empty.
- Each variable or group has a one-line comment saying what it is for.
- The Anthropic section links to the official models overview, the pricing page and the LangChain `ChatAnthropic` page, and gives one model variable per role plus the optional `ANTHROPIC_MODELS` allow-list.
- The header says to copy the file to `.env`, that a blank value means "use the default", and that real environment variables override the file.

## Error handling

None.

## Acceptance criteria

- The file contains no real key or token.
- Every variable read in [spec 06](06-config.md) appears in the file, and the file has no variable that spec 06 does not read.
- Copying the file to `.env` and adding the four keys is enough to start the application.

## Out of scope

- Settings that are constants in code, such as the `max_tokens` cap per model role.
