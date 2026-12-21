# Step 16 — `app/static/style.css`

## Purpose

Style the chat page so it is readable, responsive, and keeps the conversation scrollable while the input stays in view.

## Depends on

- [Step 15](15-index-html.md): the element ids and structure.

## Public interface

Besides the ids from step 15, `app.js` adds these classes, and the stylesheet must style them:

| Class | On | Meaning |
|---|---|---|
| `.message` | each bubble | Base bubble style |
| `.message--user` | bubble | Sent by the customer; aligned to the end |
| `.message--assistant` | bubble | Sent by the assistant; aligned to the start |
| `.message--blocked` | bubble | A blocked response; visually distinct, not alarming |
| `.message--system` | bubble | Approval outcome or notice |
| `.is-loading` | `<body>` | A request is in flight |
| `.is-error` | `#status` | The status line shows an error |

## Behavior

Layout:

- The page fills the viewport height. The header and the input form stay fixed in place; only `#messages` scrolls (`overflow-y: auto`), and so does the side panel when its content is long.
- At widths of 900px and above, the chat column and side panel sit side by side, with the chat column taking about two thirds.
- Below 900px they stack: chat first, side panel below it, and the page itself scrolls.
- Bubbles have a maximum width of about 75% of the chat column, and long words and URLs wrap instead of overflowing.
- Message text keeps its line breaks (`white-space: pre-wrap`).

States:

- `.is-loading` dims and disables the look of `#send-button` and shows `#status`.
- `#approval-card` stands out from the conversation (border and background) and its two buttons are clearly different: approve as the primary action, reject as secondary.
- Elements with the `hidden` attribute are never displayed, whatever other rules apply.
- Every interactive element has a visible `:focus-visible` outline.

Appearance:

- Colors are defined once as custom properties on `:root`.
- Text and background pairs meet WCAG AA contrast (4.5:1 for body text).
- System font stack; no web fonts or external assets.
- Honor `prefers-reduced-motion` by removing transitions and smooth scrolling.

## Error handling

None.

## Acceptance criteria

- At 1280×800, chat and side panel are side by side, and adding 30 messages scrolls `#messages` only; the form stays visible.
- At 375×667, the sections stack, nothing overflows horizontally, and the form is usable.
- A 200-character URL in a message wraps inside its bubble.
- Tabbing through the page shows a visible focus indicator on the textarea, checkbox and every button.
- The file loads no external resources.

## Out of scope

- A dark theme.
- Animations beyond simple transitions.
- CSS frameworks or preprocessors.
