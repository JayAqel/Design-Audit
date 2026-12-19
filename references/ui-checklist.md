# Stroom UI checklist — 25 rules

Check every rule. Mark each **Pass**, **Fail** or **Can't tell** (when a single static screenshot can't show it). Each rule has the number to check against, why it matters, and how to check it from a screenshot.

Contents: C Contrast & readability (C1–C5) · H Visual hierarchy (H1–H4) · S Spacing & alignment (S1–S4) · T Typography (T1–T4) · P Touch targets (P1–P4) · K Consistency & clarity (K1–K4)

---

## C — Contrast & readability

**C1 · Body text contrast ≥ 4.5:1** (WCAG 2.2 AA, 1.4.3)
Regular-size text — body copy, labels, helper text, links, placeholder text that carries meaning — needs at least 4.5:1 against its background. Low contrast is the most common failure on real screens and hurts everyone outdoors, on dim screens and with low vision.
Check: light grey text on white, grey on dark grey, white text on light brand colours (e.g. white on a mid green or yellow). Say "likely below" unless you have exact colours.

**C2 · Large text contrast ≥ 3:1** (WCAG 2.2 AA, 1.4.3)
Large text — about 24px regular, or 18.66px (14pt) bold and up — needs at least 3:1.
Check: big headings in pale colours, hero text over images.

**C3 · UI components and graphics ≥ 3:1** (WCAG 2.2 AA, 1.4.11)
Whatever people need to see to use a control — input borders, outlined button borders, checkbox and toggle outlines, icons that carry meaning, chart lines — needs 3:1 against what's next to it. Focus indicators too.
Check: pale field borders (#E0E0E0-ish on white often fails), faint outline buttons, light icons.

**C4 · Colour isn't the only signal** (WCAG 2.2 A, 1.4.1)
Status, errors, required fields, links in body text and chart series must also be shown with text, an icon, underline or pattern — about 1 in 12 men has a colour vision deficiency.
Check: red-only error states, green/red-only status dots, links styled only by colour inside paragraphs.

**C5 · Text over images is readable**
Text placed on photos, gradients or busy backgrounds needs a solid panel, scrim or overlay so contrast holds across the whole image.
Check: hero headings on photos, captions on video thumbnails. Pass if there's no text over images.

## H — Visual hierarchy

**H1 · One clear primary action**
Each screen has one main thing to do, shown as the single most prominent control (usually one filled button); other actions look secondary (outlined, tonal or text). Two or more equally loud buttons make people hesitate.
Check: count filled/high-emphasis buttons. Several filled buttons in the same area → Fail.

**H2 · The most important thing stands out most**
Size, weight, colour and position should match importance: the key heading, value or action is what you see first. Squint test — blur your eyes: what stands out should be what matters.
Check: decorative elements or secondary info louder than the main content or action.

**H3 · Clear heading structure**
One clear page or screen title, with section headings visibly different from body text, so people can scan.
Check: missing title, section headings the same size as body text, several competing "titles".

**H4 · Emphasis is used sparingly**
At most about three levels of emphasis per area. When everything is bold, coloured or boxed, nothing stands out.
Check: many bold words, many colours, badges and boxes competing for attention.

## S — Spacing & alignment

**S1 · Gaps come from one scale (4 / 8 / 16 / 24 / 32)**
Spacing based on a consistent scale (an 8-point grid with 4 for tight spots) looks intentional and is easy to build. Random gaps (13px here, 19px there) look unfinished.
Check: visibly different gaps between items that have the same relationship.

**S2 · Law of Proximity: labels sit closest to their own field**
Things that belong together sit closer together. A label should be closer to its own field (e.g. 8px) than to the field above it (e.g. 24px); related items group, unrelated ones separate.
Check: labels floating halfway between two fields; equal gaps everywhere so groups don't read as groups.

**S3 · Elements align to shared edges**
Text, fields and buttons line up along a few common edges or columns. Near-misses (a few pixels off) look like mistakes.
Check: left edges of labels, fields and buttons; centred elements next to left-aligned ones.

**S4 · Consistent outer margins and breathing room**
Side margins are equal and generous enough — at least 16pt on phones, 24px+ on larger screens — and content isn't crammed against edges or other elements.
Check: text touching screen edges, uneven left/right margins, cramped cards.

## T — Typography

**T1 · Body text is big enough**
About 16px on the web, 17pt on iOS (the default body size), 16sp on Android. Nothing people need to read should be smaller than about 12px.
Check: small grey helper text, tiny legal text, 13–14px body copy on mobile. Convert screenshot pixels to points first (see SKILL.md).

**T2 · A clear type scale with few sizes and typefaces**
A handful of sizes (roughly 4–6), each step clearly different (e.g. 12 / 14 / 16 / 20 / 24 / 32), one or two typefaces, few weights.
Check: many near-identical sizes, three or more typefaces, mixed weights without a reason.

**T3 · Line length about 45–75 characters**
Long lines tire the eye and make it easy to lose your place; very short lines break up reading.
Check: full-width paragraphs on desktop (often 100+ characters), tiny columns. Mark Pass/Can't tell on screens without paragraphs.

**T4 · Comfortable line height and alignment**
Body text line height about 1.4–1.6×, start-aligned (left in English, right in Arabic) rather than justified or centred for long text, and no long passages in ALL CAPS.
Check: cramped multi-line text, centred paragraphs, long all-caps labels.

## P — Touch targets

Apply to touch interfaces (mobile apps, responsive sites shown at phone size). For desktop-only screens, mark "Can't tell / not applicable".

**P1 · Targets are at least 44×44pt (Apple) or 48×48dp (Material)**
Smaller targets cause mis-taps, especially for people with larger fingers, tremors or on the move. The tappable area can be bigger than the visible icon.
Check: small icons, close buttons, inline links, social icons, checkboxes. Convert pixels to points.

**P2 · Nothing is below the WCAG 2.2 minimum of 24×24px** (WCAG 2.2 AA, 2.5.8)
The hard floor — anything under 24×24 CSS px (with no spacing to compensate) fails accessibility.
Check: tiny text links and icons packed together.

**P3 · Enough space between targets**
At least about 8px between adjacent targets so people don't hit the wrong one.
Check: rows of icons, stacked links, chips touching each other.

**P4 · Key actions are easy to reach**
On phones, the main action sits where a thumb can reach it (bottom half, or a sticky bottom bar) rather than only in the top corner.
Check: primary button only at the very top of a long mobile screen.

## K — Consistency & clarity

**K1 · Components are consistent**
The same kind of thing looks and behaves the same: buttons share heights, radii and styles; inputs match; one icon style (all outline or all filled, same stroke).
Check: mixed corner radii, two different button styles for the same level of action, mixed icon styles.

**K2 · Labels say what happens**
Buttons and links describe the result — "Save changes", "Send invoice", "Create account" — not vague words like "Submit", "OK", "Click here".
Check: generic button labels, links named "here" or "more".

**K3 · Familiar conventions (Jakob's Law)**
People spend most of their time in other products, so they expect yours to work the same: logo top-left goes home, standard icons (search, menu, cart, close), checkboxes for multiple choices and radios for one.
Check: unusual icons for common actions, controls that look like something else, important things in unexpected places.

**K4 · States and errors are clear**
Disabled, selected, focus and error states are visibly different; error messages say what went wrong and how to fix it, next to the problem.
Check: disabled buttons that look active (or the reverse), errors shown only by a red border, vague messages ("Invalid input"). Usually "Can't tell" from one screenshot unless a state is shown.
