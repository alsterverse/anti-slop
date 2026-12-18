# States, forms and interaction

Generated UI is designed for the full, happy state only. Read this for any app screen, form, tool or stateful component. States come from three drivers: the user (hover, press, focus, selection), the system (loading, empty, error, success) and an AI agent (thinking, streaming, tool use, waiting for a human).

## Controls

Every interactive control has eight states: default, hover, focus, active (pressed), disabled, loading, error, success.

- **Hover** only inside `@media (hover: hover)`, as a translucent overlay on the existing fill (black 5% on light, white 5% on dark), not an opaque swap. Never required: touch and keyboard must work without it.
- **Pressed** is a 10% overlay, or a 0.97 to 0.98 scale, painted only on the part being manipulated. It comes in at 0ms and clears over about 200ms. A disabled control never shows it.
- **Focus** on `:focus-visible`, appearing instantly (no transition on the ring), 2px solid with 2px offset (inset on inputs), at least 3:1 against both the element and the page, tracing the element's radius. Never `outline: none` without a replacement.
- **Disabled** uses three channels: reduced opacity (about .55), `cursor: not-allowed`, and the native attribute (`aria-disabled` when it must stay focusable). It says why it is disabled, in a tooltip or helper text.
- **Loading** keeps the control's width and height steady: the spinner sits in a reserved lane at the end, the label stays or becomes the progressive verb.
- **Success** comes from the server's answer, never without a request.
- Hit targets 44x44 (48 on coarse pointers), even when the control looks smaller; extend with a `::before` at a negative inset. WCAG 2.2 sets 24x24 CSS px as the floor; 44 is ours.
- **Focus is never hidden.** A sticky header, a cookie bar or a chat launcher never covers the focused control: give the scroll container `scroll-padding-top` (and `-bottom`) the height of what sticks.
- **Nothing needs a drag.** Every action done by dragging (sorting, sliders, resizing, panning a map) can also be done with single clicks or the keyboard.

## Data regions

Every region that shows data has four states, designed with the same care as the full one:

- **Loading:** a skeleton shaped like the expected content (the real row heights, the real column count). The pulse starts only after about 1000ms so fast loads never flicker, and stops under reduced motion. A spinner only inside buttons and small controls, shown after 150 to 300ms and held at least 300ms; a text line (`Loading orders`) past about 2 seconds.
- **Empty:** says what will be here and the one action that fills it. Order: an optional decorative icon, a heading, one supporting sentence, the action. Not a cartoon, not `No data`.
- **Error:** what failed in plain words, what the user can do, and a retry. It stays attached to the region it is about.
- **Full:** with realistic data volume, including long names, zero values and the longest number.
- Also design the sparse state (one row) and the constrained state (a narrow column), where grouping breaks first.
- Busy states never shift the layout.
- Build a state's UI only with the logic behind it: a real loading flag, a real error path, a real empty condition. If the data layer does not exist yet, build what it supports and list the missing states in the handoff instead of drawing dead UI.

## Feedback prominence

Prominence follows persistence times urgency, with the same meaning and icon language at every level:

| Need | Treatment |
| --- | --- |
| Persistent, in-flow, informative | quiet tinted surface (the status muted token) with an icon and text |
| Compact or urgent | solid status fill with on-color text |
| Transient confirmation of an invisible effect | a brief toast on an inverted surface |
| Blocking | an inline error at the field, or a dialog for irreversible choices |

- Status is never color alone: always an icon, a sign or a word with it.
- Toasts only for failures and for effects the user cannot see. 4 to 6 seconds, paused on hover and focus. An error toast with a retry never leaves on its own.
- Silent success for things the user can see happen (a saved toggle, a moved card). A copy button changes its label to `Copied` for about 2.5 seconds; no toast.
- Optimistic updates roll back visibly on failure.

## Forms

- A visible label above every field, never a placeholder standing in for it. No floating labels; they are a tell.
- Validate on blur once a field has been touched, then on every input. Disable submit only while a request is in flight.
- The border width never changes between states; reserve a transparent outline at rest. Inputs match the height of the button beside them.
- Reserve a lane at the right edge for icons and spinners, and a helper line (`min-height: 1lh`) that the error replaces in place, so nothing jumps.
- A one-field form is about 20rem wide; never an input and a button sharing one border.
- **A form with no real endpoint never pretends.** It posts nowhere, says so (`Nothing was sent; this form is not connected yet`), and never shows a success state. A link with no real URL points to an in-page anchor, never an invented route.
- Field semantics: `name`, the right `type`, `autocomplete` and `inputmode` on every field; never block paste; every `<button>` has an explicit `type`.
- **A failed submit keeps everything the person typed,** valid and invalid alike (a password field may empty), and marks only the fields at fault. One error moves focus to its field. Several put an error summary at the top of the form that takes focus, says how many problems there are and links each to its field; the inline errors stay.
- **Forgiving formats.** Normalize before validating: trim, ignore spaces, hyphens and brackets in numbers and codes, accept names with accents, hyphens and apostrophes, then store one format. Swedish formats are in [swedish.md](swedish.md).
- **Unsaved changes are never thrown away silently.** Track whether the form has changed, and ask before a route change, a closed tab or a closed dialog discards it, with choices named by what they do (`Save`, `Discard changes`, `Keep editing`).
- Search inputs debounce about 250ms.

## Dialogs, menus and destructive actions

- Native `<dialog>` with `showModal()`, `max-height: min(80dvh, 40rem)`, the page behind `inert`, first focus on the first interactive element, Escape closes, focus returns to the trigger.
- Menus and popovers grow from their trigger; never placed inside an `overflow: hidden` ancestor that clips them. Exits can be instant.
- **Undo over confirm.** Reversible actions run at once and offer Undo for 5 to 10 seconds. Irreversible ones make the user type the name of the thing being destroyed. Delete is a secondary button until the final confirm.
- Tooltips open after 700 to 1000ms of hover and instantly on focus, stay while the pointer moves onto them, dismiss with Escape, and never hold the only copy of essential information.

## Non-text contrast: the suppression test

The 3:1 rule applies to the cue a person needs to identify a control or a state. Mentally remove a treatment: if the label, text, placement or an icon still identify the control, its border or fill does not need 3:1. At least one qualifying cue per component and per state; several weak cues do not add up to one.

- A borderless button is fine if its text meets 4.5:1. A labeled field with a subtle border is fine. An empty, unlabeled field needs a 3:1 boundary.
- Selection needs a real cue: a check, a radio dot, a changed icon, a weight change or state text. ARIA alone is not a cue.
- Chart marks needed for meaning need 3:1; decorative parts need nothing.

This is why hairline borders at 8% are allowed: they are not the identifying cue.

## AI and agent interfaces

AI tools come up often. Agent states reuse the system-state language; an agent-specific look must first show why loading, processing, status or selection is not enough.

- **No chain-of-thought theatre.** Reasoning shown to the user is product content: collapsed to one line by default (a 16px icon, `Thinking` or `Reasoned for 12s` in secondary text, an ellipsized preview), expandable. Never a shimmering gradient on the text.
- **Streaming:** text that is still arriving reads as incomplete without distracting (a quiet caret or end marker, no pulsing glow). The message list is `role="log"` with `aria-live="polite"` and `aria-busy` while streaming. The view does not jump: the user's reading position wins over auto-scroll once they scroll up.
- **Tool calls:** zero calls render nothing; one call renders inline with no group chrome; two or more collapse into one group with a count and the latest status. Pending and running share one subtle spinner; complete and error get distinct marks. Metadata (targets, durations) in secondary text.
- **A required human response outranks passive progress.** An approval or a question from the agent is placed and styled above any progress indicator, keeps its context, and is reachable by keyboard.
- **Interruption** is always available: a visible Stop that works mid-stream.
- **Generated or partial UI** mounts without exposing churn: reserve its space, show it when it is stable.
- **Enter never sends while text is being composed.** People typing Japanese, Chinese or Korean confirm characters with Enter: check `event.isComposing` (and `keyCode 229` in older browsers) before treating Enter as send. Shift+Enter keeps the new line.
- **Say what the AI made.** A drafted reply, a summary or a generated image that a reader could take for a person's words or a checked fact carries a plain label next to it (`Draft written by AI`, `Summary generated from 14 tickets`).
- No sparkle icons, robot avatars or gradient orbs to signal AI. Say what the feature does (`Summarize`, `Draft reply`), and show its output.

---

Adapted from Astryx by Meta (MIT), Hallmark by Together AI (MIT) and UI UX Pro Max by Next Level Builder (MIT), with WCAG 2.2. See CREDITS.md.
