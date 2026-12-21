# Step 17 — `app/static/app.js`

## Purpose

Connect the page to the API: send messages, render answers, agent activity and sources, and handle approve and reject.

## Depends on

- [Step 14](14-main.md): `POST /api/chat`, `POST /api/approve`, `ChatResponse`.
- [Step 15](15-index-html.md): element ids. [Step 16](16-style-css.md): class names.

## Public interface

No exports. The script runs once the DOM is ready and attaches listeners to `#chat-form`, `#approve-button` and `#reject-button`.

## Behavior

### Session

- The `session_id` returned by the first response is kept in `sessionStorage` under `travel-support-session` and sent with every later request.
- A new tab starts a new session. Reloading the tab keeps the session id but not the rendered messages.

### Sending a message

1. On submit, prevent the default, trim the input, and ignore an empty message.
2. Append the user bubble, clear the input, add `.is-loading` to `<body>`, disable the form, and set `#status` to "Thinking…".
3. `POST /api/chat` with `session_id` (if known), `message` and `compare_tokens` from the checkbox.
4. Render the response (below), then remove the loading state and return focus to the input.

Enter submits; Shift+Enter inserts a line break.

### Rendering a `ChatResponse`

| `status` | Rendering |
|---|---|
| `completed` | Assistant bubble with `response` |
| `blocked` | Bubble with `response` and class `.message--blocked` |
| `pending_approval` | No bubble. Show `#approval-card` with `approval.summary` in `#approval-summary`, and keep the form disabled |

For every response also:

- Replace the contents of `#agent-activity` with one list item per `agent_trace` entry, and set `#route-badge` to `route` (empty when `null`).
- Replace the contents of `#sources` with a numbered list of links, so item `n` matches marker `[n]` in the answer. Show the empty-state line when there are none.
- If `token_usage` is present, show `#token-usage` with the two counts and the percentage saved; otherwise hide it.
- Scroll `#messages` to the bottom.

### Approval

- Clicking approve or reject sends `POST /api/approve` with the session id and the decision. Both buttons are disabled while the request is in flight.
- On success, hide the card, append the response as a `.message--system` bubble, update the agent activity panel, and enable the form again.

### Safety of rendering

- All text from the server and the user is inserted with `textContent`. The script never assigns to `innerHTML`.
- A source link is created only when its URL starts with `http://` or `https://`; otherwise the title is shown as plain text. Links open in a new tab with `rel="noopener noreferrer"`.

## Error handling

- Network failure or a non-2xx response: set `#status` to the `detail` string from the body when there is one, otherwise "Something went wrong. Please try again.", and add `.is-error`. Re-enable the form. The user's bubble stays, so they can see what was sent.
- A 409 on chat means an approval is pending: show the approval card again if it was hidden.
- A failure on approve leaves the card visible with its buttons enabled, so the decision can be retried.
- The error state is cleared when the next request starts.

## Acceptance criteria

- Sending a research question shows the user bubble at once, "Thinking…" while waiting, then an assistant bubble, a filled agent activity list and numbered source links.
- Sending "Cancel my booking ABC123" shows the approval card and disables the form; clicking approve hides the card, adds the confirmation bubble and enables the form.
- A blocked message renders with `.message--blocked`.
- A response containing `<img src=x onerror=alert(1)>` is shown as literal text and runs nothing.
- With the server stopped, sending a message shows an error in `#status` and the form becomes usable again.
- The second request in a tab carries the `session_id` from the first.

## Out of scope

- Markdown rendering of answers.
- Streaming, typing indicators beyond the status line, and message persistence across reloads.
- Frameworks, bundlers and TypeScript.
