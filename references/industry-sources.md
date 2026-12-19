# Industry sources — the numbers and conventions behind the checks

This is a depth reference, not a third layer to score. When `ux-framework.md` or
`ui-checklist.md` calls for a judgement call — is this spacing tight enough to flag, is this line
length too long, is this the right pattern for this content — use this file for the specific
number or convention that published UX research actually recommends, and a short source tag you
can cite in the finding's "why" line if it helps. Where sources disagree, the ranges below say so;
use judgement, and prefer the platform-native number (iOS vs Android) when you know the platform.

## Heuristics and rules of thumb

The ten classic checks, still the fastest way to catch a bad screen (Nielsen/NN/g, IxDF):

- Every action with a consequence shows visible system state, within about a second.
- Labels and information order match the target users' real-world vocabulary, not internal jargon.
- Every flow has a visible exit (Cancel, Back, Close) and supports undo/redo for reversible actions.
- The same word or icon means the same thing on every screen; standard conventions are followed
  (cart and login placement, hamburger = menu, etc.) — this is Jakob's Law in practice.
- Constraints and sane defaults prevent slips; consequential/irreversible actions ask for
  confirmation.
- Options and field labels stay visible instead of requiring the user to recall something from an
  earlier screen (recognition over recall).
- Frequent actions get a shortcut without cluttering the interface for a first-time user.
- No rarely needed information or decoration competes with the primary content or action.
- Error text is plain language, states what went wrong and how to fix it, and never relies on
  colour alone.
- Icon-only controls show a text label on hover/long-press so the action is confirmed before use.

One-screen checks worth a deliberate look (Equinet Academy, N4 Studio):
- One visually dominant primary action per screen — not several equally weighted buttons.
- Interactive elements have distinct default, hover, pressed and disabled states; keyboard/focus
  is visibly indicated on every interactive element.
- Disabled controls are used sparingly — they often read as low-contrast and confuse users about
  whether a control exists at all.
- Button and link text state the specific outcome ("Start free trial"), not a generic verb
  ("Submit", "Click here", "Learn more").

## Typography and readability (Figma, NN/g)

- Body text: 16px minimum. One defined type scale reused everywhere, 2–3 weights max.
- Contrast: body text ≥ 4.5:1; large text (≥ 18pt, or ≥ 14pt bold) ≥ 3:1; layouts should still
  work at 200% text size and at 1.5× line height (WCAG 1.4.4, 1.4.12).
- Line height: 120–145% of font size for body text; add more for lines over ~75 characters.
- Line length: 45–75 characters for body copy, 80 at most. Watch for "widows" (a single word
  stranded alone on the last line).
- ALL CAPS only for short labels/buttons with added letter-spacing — never for long text or
  conversational/chat copy.
- Left-align long body copy; center only short headings and pull quotes.

## Layout, grids and spacing (LogRocket, Toptal, Figma)

- An 8px base spacing unit is the most common convention (4px for icons/tight spacing); element
  sizes, margins, padding and line heights land on multiples of it.
- Grid: 12-column is the common reference (a 16-column grid also appears); gutters are defined
  alongside the columns, and margins can be fixed or fluid.
- Common split-screen ratios: 33:66 and 40:60; a split narrower than 1/3 reads as a sidebar, not a
  deliberate two-up layout.
- F-pattern layouts suit content-heavy/scanning pages (key content across the top, secondary
  content down the left); Z-pattern suits a page with two roughly-equal points of interest. Content
  placed outside these natural scan paths is likely to be missed — this is the UI-checklist
  rationale behind hierarchy and placement findings.
- Related fields/elements sit closer together than unrelated ones (proximity grouping); give key
  controls generous surrounding space rather than crowding them against neighbours.

## Homepage-specific conventions (NN/g)

Worth checking explicitly on any homepage/landing audit:
- The logo links home, and ideally a labelled "Home" link exists too; logo sits top-left (not
  centered) and stays clearly visible against its background.
- A concise tagline states what the company actually does — not a generic "Welcome" message.
- Most important content sits above the fold, with a visible cue that more exists below (no "false
  floor" full-bleed hero with nothing suggesting a scroll).
- Link/button labels are specific to their destination; calls to action are grouped by audience
  when more than one audience is served.
- Avoid autoplaying video/auto-advancing carousels; anything moving for more than ~5s needs a
  pause control (WCAG 2.2.2). Don't animate the logo, tagline or main headline — they should be
  visible immediately.
- Avoid popups and splash screens unless legally required (cookie consent, age-gate).

## Design systems and consistency (NN/g, Figma, UXpilot)

Relevant when auditing a product built on (or clearly missing) a design system — feeds UI
checklist group K (Consistency & clarity):
- Tokens — not just colour — cover spacing, radius, elevation, motion and opacity; components
  should reference semantic tokens ("primary-link"), not raw values ("blue-60") or one-off hex
  codes.
- A restrained palette is a good sign: roughly 60% neutral / 30% primary / 10% accent is a common
  rule of thumb for a mature system.
- Divergence is a tell: when two screens solve the same UI problem two different ways (two
  "primary button" styles, two date pickers), that's exactly the kind of inconsistency this
  checklist's group K exists to catch.
- A component's accessibility (contrast, keyboard support, visible focus, ARIA) should be built in
  once at the component level, not re-solved per screen.

## Mobile UX and touch (NN/g, Smashing Magazine, Equinet, UX Collective)

- Touch targets: the platform-native numbers are the most consistent reference — 44×44pt on iOS,
  48×48dp on Android, with at least 8dp/8px between adjacent targets. (Looser figures like
  "7–10mm" appear in some sources; treat the platform numbers above as the checkable threshold.)
- Place frequent/primary actions in the thumb-reachable zone (lower two-thirds of the screen);
  reserve the hardest-to-reach zone for destructive or rarely-used actions.
- Limit a bottom tab bar to 3–5 items, each with an icon **and** a 1–2 word label; reserve a
  hamburger/overflow menu for secondary items only.
- Every gesture (swipe, long-press, pinch) needs a visible, discoverable alternative — gestures
  alone are not discoverable, and horizontal swipe in particular reads as ambiguous.
- Don't require login/account creation before a user can do the basic task that brought them
  there; delay registration until it's actually required.
- Request a permission in context, right before the feature that needs it, with a one-line reason
  — never in a batch at first launch.
- Give immediate feedback on every tap (visual, and haptic where available); use skeleton screens
  or a progress indicator for anything slower than about a second.

## Forms, especially on mobile (Smashing Magazine, Equinet, N4 Studio)

- Cut every non-essential field. A typical checkout defaults to far more fields than it needs —
  question each one.
- Never ask for the same information twice (e.g. email or password entered twice); offer a
  show-password toggle instead of a confirmation field.
- Don't split one logical value (full name, phone number, date) across multiple fields — use one
  field with a format hint or input mask.
- Set the HTML input type/keyboard to match the field (email, tel, number, date) — consistently,
  across every form in the product.
- Labels sit above their field, short, in sentence case, always visible (never placeholder-only —
  a placeholder disappears the moment the user starts typing, taking the field's identity with
  it).
- Validate inline, after a short pause or on blur — not on every keystroke, and not only on
  submit.
- Mark optional fields as "Optional" in the label rather than marking required fields with an
  asterisk; best case, a form simply has no optional fields.
- For a multi-step form, show progress ("Step 2 of 4") and group related fields with whitespace;
  persist entered values across an accidental refresh or back-navigation.
- Auto-focus the first field; give every disabled "submit" button a visible loading/progress state
  once pressed.

## Responsive and cross-device (Figma, IxDF, LogRocket, NN/g)

- Mobile-first: base styles for the smallest screen, add complexity at wider breakpoints (not the
  reverse).
- Three core techniques: fluid grids (relative units, not fixed pixel widths), fluid images
  (`max-width: 100%`, or SVG for icons/non-photographic graphics), and media queries placed where
  the *content* breaks (a line gets too long, elements start crowding) rather than at specific
  device widths.
- Include at least three breakpoints/device classes; common reference viewport sizes: ~360–414px
  wide for phones, ~768–1024px for tablets, 1366–1920px for desktop.
- Every breakpoint needs its own usability pass — simply reflowing content at a new width doesn't
  guarantee it's still usable there, especially for data tables, comparison grids or dense
  visualizations.
- A user may start a task on one device and finish it on another; layouts should hold their state
  and meaning across that switch, and third-party embeds (booking widgets, payment iframes) often
  integrate poorly into a responsive layout and deserve a separate check.

## Sources

- Nielsen Norman Group — [Ten Usability Heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/), [Design Pattern Guidelines](https://www.nngroup.com/articles/design-pattern-guidelines/), [Web UX: Study Guide](https://www.nngroup.com/articles/web-ux-study-guide/), [Design Systems 101](https://www.nngroup.com/articles/design-systems-101/), [Mobile UX: Study Guide](https://www.nngroup.com/articles/mobile-ux-study-guide/), [Homepage Design: 5 Fundamental Principles](https://www.nngroup.com/articles/homepage-design-principles/), [Mobile Websites: Mobile-Dedicated, Responsive, Adaptive, or Desktop Site?](https://www.nngroup.com/articles/mobile-vs-responsive/)
- Interaction Design Foundation — [User Interface Design Guidelines: 10 Rules of Thumb](https://ixdf.org/literature/article/user-interface-design-guidelines-10-rules-of-thumb), [Responsive Design: Let the Device Do the Work](https://ixdf.org/literature/article/responsive-design-let-the-device-do-the-work)
- Equinet Academy — [UI Design Principles for Clean, Usable Interfaces](https://www.equinetacademy.com/blog/ui-design-principles-for-clean-usable-interfaces/), [Mobile UX Design: Best Practices for App and Web](https://www.equinetacademy.com/blog/mobile-ux-design-best-practices-for-app-and-web/)
- Figma — [Typography in Design](https://www.figma.com/resource-library/typography-in-design/), [Design Systems 102](https://www.figma.com/blog/design-systems-102-how-to-build-your-design-system/), [Responsive Website Design](https://www.figma.com/resource-library/responsive-website-design/)
- Smashing Magazine — [A Comprehensive Guide to UI Design](https://www.smashingmagazine.com/2018/02/comprehensive-guide-ui-design/), [A Comprehensive Guide to Mobile App Design](https://www.smashingmagazine.com/2018/02/comprehensive-guide-to-mobile-app-design/), [Best Practices for Mobile Form Design](https://www.smashingmagazine.com/2018/08/best-practices-for-mobile-form-design/)
- Toptal — [Web Layout Best Practices](https://www.toptal.com/designers/ui/web-layout-best-practices)
- LogRocket — [Responsive UX Design Guide: From Mobile to Desktop](https://blog.logrocket.com/ux-design/responsive-design-guide/)
- N4 Studio — [Essential UI Design Tips](https://www.n4.studio/feed/essential-ui-design-tips)
- UX Collective (Cameron Chapman) — [Mobile UX Design Principles and Best Practices](https://uxdesign.cc/mobile-ux-design-principles-and-best-practices-594bec53a31e)
- UXpilot — [7 Design System Best Practices for UI](https://uxpilot.ai/blogs/design-system-best-practices)
- Android Developers — [Design Principles for Large Screens](https://developer.android.com/design/ui/desktop/guides/foundations/design-principles) (large-screen/desktop Android, not phone UI — use only when the product in question targets that form factor)

Some of these (the two 2018 Smashing Magazine pieces, the 2019 UX Collective piece, the 2016 NN/g
mobile-vs-responsive article) are older; their principles still hold, but a specific statistic
cited as current in those pages may not be. The LinkedIn article in this list's original request
blocks automated fetching and isn't reflected here.
