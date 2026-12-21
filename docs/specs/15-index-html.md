# Step 15 — `app/templates/index.html`

## Purpose

Provide the single chat page: the conversation, a panel showing what the agents did, the sources for the latest answer, and the approval card.

## Depends on

- [Step 14](14-main.md): the page is served at `GET /` and loads `/static/style.css` and `/static/app.js`.

## Public interface

A Jinja2 template with no template variables. These element ids are the contract with `style.css` and `app.js`:

| Id | Element | Role |
|---|---|---|
| `#messages` | scrolling list | Conversation; `app.js` appends message bubbles |
| `#chat-form` | `<form>` | Submits a message |
| `#message-input` | `<textarea>` | Message text, `maxlength="4000"` |
| `#send-button` | `<button type="submit">` | Send |
| `#compare-tokens` | checkbox | Ask for the Highlights vs full-text token comparison |
| `#status` | text line | "Thinking…", errors |
| `#agent-activity` | list | Agent trace for the latest turn |
| `#route-badge` | inline label | Route of the latest turn |
| `#sources` | list | Numbered source links for the latest answer |
| `#token-usage` | block, hidden by default | Token comparison result |
| `#approval-card` | block, hidden by default | Pending approval |
| `#approval-summary` | text inside the card | What is being approved |
| `#approve-button`, `#reject-button` | buttons inside the card | Decision |

## Behavior

- Layout: a header with the product name; a main area with the chat column (messages above, input form below) and a side panel holding agent activity, sources and token usage. The approval card sits in the chat column, between the messages and the form.
- The page works with no inline JavaScript and no inline styles. `style.css` is linked in `<head>`; `app.js` is loaded with `defer`.
- Elements hidden by default use the `hidden` attribute. `app.js` shows them by removing it.
- The messages list starts with one assistant greeting that says what the assistant can help with.
- Each side-panel section has a heading and an empty-state line (for example "No sources yet") that `app.js` replaces.

Accessibility:

- `<html lang="en">` and a viewport meta tag.
- `#messages` has `role="log"` and `aria-live="polite"`. `#status` has `role="status"`.
- `#message-input` has a visible or visually hidden `<label>`.
- The approval card has `role="alertdialog"` and is labelled by its heading.
- Everything is reachable and usable by keyboard.

## Error handling

None in the markup. Error text is written into `#status` by `app.js`.

## Acceptance criteria

- `GET /` renders the page with no console errors and no failed requests.
- Every id in the table exists exactly once.
- With JavaScript disabled, the page still shows the layout, the greeting and the form.
- An HTML validator reports no errors.

## Out of scope

- Multiple pages, login, or a conversation history list.
- Front-end frameworks and build steps. The page is plain HTML.
