# Accessibility and responsiveness guide

Target: **WCAG 2.2 level AA**. Many countries also require it by law for public and commercial
sites; record which law applies to this project in AGENTS.md (Context: Constraints).

Automated tools find only part of the problems. Each screen gets three checks: automated (tests),
a quick manual pass, and the qa-reviewer.

## Rules per screen

| Topic | Rule | WCAG 2.2 |
| ----- | ---- | -------- |
| Keyboard | Everything works with the keyboard alone, no traps, logical focus order | 2.1.1, 2.1.2, 2.4.3 |
| Focus | Focus always visible and never hidden by sticky headers, cookie banners or chat widgets | 2.4.7, 2.4.11 |
| Target size | At least 24 by 24 CSS pixels | 2.5.8 |
| Contrast | Text 4.5:1 (3:1 for large text); borders, icons and focus states 3:1 | 1.4.3, 1.4.11 |
| Color | Color is never the only signal (errors, status, selection) | 1.4.1 |
| Images | Useful alt text; decorative images use `alt=""` | 1.1.1 |
| Structure | `lang` on the page, a title per page, one `h1`, heading hierarchy, landmarks | 3.1.1, 2.4.2, 1.3.1 |
| Forms | Visible label tied to each field; errors in text with a suggestion; do not ask twice for the same data | 3.3.1, 3.3.2, 3.3.3, 3.3.7 |
| Login | Allow paste and password managers; no cognitive test without an alternative | 3.3.8 |
| Custom widgets | Name, role and state exposed; prefer native HTML to ARIA | 4.1.2 |
| Status messages | Toasts and status announced to screen readers (`role="status"`) without moving focus | 4.1.3 |
| Motion | Respect `prefers-reduced-motion`; anything that moves can be paused | 2.2.2 |
| Timeouts | Warn before a session expires and allow extending it | 2.2.1 |
| Help | Help is in the same place on every page | 3.2.6 |

## Media

- Prerecorded video with speech has synchronized captions (1.2.2).
- Information shown only visually is described: transcript or audio description (1.2.3, 1.2.5).
- Players work with the keyboard, have named controls, do not autoplay with sound, and nothing
  flashes more than three times per second (2.3.1).
- Producing captions and descriptions is content work, not code: make clear who owns it.

## Responsiveness

- Mobile first. Test widths: 320, 375, 768, 1024 and 1440 CSS pixels.
- No horizontal scrolling at 320 CSS pixels, which equals 1280 pixels at 400% zoom (1.4.10).
- Text at 200% without loss of content (1.4.4); increased text spacing does not break layout (1.4.12).
- Works in portrait and landscape (1.3.4).
- Wide tables become lists or scroll inside their own container, never the whole page.
- Relative units (`rem`) for type and spacing; images with declared dimensions.

## Verification

Automated, in the quality gate and CI:

- axe-core in end-to-end tests on every page, with the WCAG 2.0, 2.1 and 2.2 A and AA rules; zero
  violations.
- End-to-end runs in a mobile and a desktop viewport for critical flows.
- The accessibility lint for your framework, if one exists (the `adapt-harness` skill finds it).
- If the project has design tokens, a test that fails when a planned text/background pair falls
  below the contrast minimum.

Manual, per new screen (about ten minutes):

1. Use it with Tab, Shift+Tab, Enter, Space and Esc only.
2. Zoom to 200% and 400%.
3. A real or emulated phone at 320 pixels.
4. A screen reader on critical flows (NVDA on Windows, VoiceOver on macOS and iOS, TalkBack on Android).

## References

- W3C. Web Content Accessibility Guidelines (WCAG) 2.2: https://www.w3.org/TR/WCAG22/
- W3C. Understanding WCAG 2.2: https://www.w3.org/WAI/WCAG22/Understanding/
- Deque. axe-core: https://github.com/dequelabs/axe-core
