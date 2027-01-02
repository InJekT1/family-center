# Family Center V2 — compact UX implementation contract

This document is the acceptance contract for the compact premium interface. It does not change runtime behavior by itself.

## Global principles
- Preserve the premium visual language and support only light/dark themes.
- Mobile/iPhone first; avoid oversized hero headers, full-screen cards for short summaries, and unnecessary vertical whitespace.
- Today remains the default landing screen and must surface only high-value summaries.
- Full workflows belong in their own section views; Today cards are shortcuts, not duplicate full modules.
- Prefer compact inline controls and bottom sheets/dialogs for quick actions. Keep accessibility labels, touch targets, safe-area padding, and keyboard behavior.

## Today dashboard
- Cards have independent visibility, order, and collapsed/expanded state.
- Collapsed state shows title, one concise metric/status, and a clear expand affordance.
- Settings offer hide/show and reorder controls; reset restores sensible defaults.
- Persist preferences per user when server-side preference storage exists; otherwise clearly scope local persistence to the device.
- Empty states are short and provide one direct action.

## Section acceptance criteria
- Purchases: store groups collapsed by default with item count; checklist row has one completion affordance; add-item flow keeps selected store and focus; bought/unbought handling is clear.
- Tasks/calendar: compact list rows, clear due-date/status hierarchy, fast completion, avoid duplicate task entry points.
- Finance: amount and remainder are visually prominent but compact; income/expense quick-entry uses a focused dialog; transactions are grouped and summaries are not oversized.
- Family/health: split into focused subviews; avoid long mixed feeds; sensitive records never appear as dashboard detail by default.
- Car: vehicle selector and key mileage/fuel summary remain compact; calculators open as focused panels.
- English: progress summary compact; learning session is a dedicated view.

## Navigation
- Bottom bar exposes a small set of primary destinations including Today.
- Secondary destinations live in an “More” screen, not an overcrowded tab bar.
- Maintain active-state indication, keyboard/screen-reader labels, and safe-area inset.
- Avoid routing links to the wrong section and avoid duplicate primary tabs.

## Quality gates
- Verify light and dark themes, narrow iPhone viewport, safe areas, scroll behavior, keyboard focus, and modal dismissal.
- Test hidden/reordered/collapsed cards after reload and session changes.
- Regression-test core create/update/complete flows in purchases, tasks, finance, family, car, and English.
- Never deploy or switch the live Amvera branch as part of these UX changes without explicit approval and a verified legacy backup.
