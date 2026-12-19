# Stroom UX framework

The UX half of the audit: the four lenses, the psychology principles to name, business-impact
language, and how to weigh things by industry. Read this fully before writing findings — this
report's credibility comes from *why* something is a problem, not just *that* it is one. See
`SKILL.md` for how this combines with the UI checklist, and `ui-checklist.md` for the 25
pixel-level rules.

## The four lenses

Check every section of every page against these. A single section (say, a contact form) can
easily have findings in two or three of them at once — note each as a separate issue, or combine
into one issue that references both if they're really the same root problem.

1. **Usability & Navigation** — can the intended user find what they came for, understand what
   to do next, and do it without friction? Information architecture, menu structure, search,
   page hierarchy, onboarding/first-run experience, form design, error handling, mobile
   responsiveness, load-time perception (loading states, skeleton screens — not raw speed
   benchmarks unless you have real data).

2. **Accessibility & Inclusivity** — can people with disabilities or on older/slower devices
   actually use this? This lens is where the UI checklist's contrast, touch-target and
   colour-only-signal rules (`ui-checklist.md`, groups C and P) do the detailed pixel-level work;
   this lens is for framing *why it matters*, including the legal/reputational exposure (WCAG,
   ADA-style risk) that belongs in the business-impact line.

3. **Trust & Credibility** — does the experience make someone comfortable handing over money,
   data, or trust? Social proof (testimonials, logos, reviews), security cues (SSL, payment
   badges, privacy language near forms), professionalism of visual execution, consistency of
   brand voice, transparency (pricing, contact info, about/team pages), broken links or dead
   ends that erode confidence.

4. **Conversion & Business Alignment** — does the design actually move the visitor toward the
   business's real goal (signup, purchase, contact, booking)? CTA clarity and placement,
   friction in checkout/signup/contact flows, number of steps and fields, distractions competing
   with the primary action, whether the page's content matches what brought the visitor there
   (ad, search intent).

## Site structure, navigation & flows

The site-wide pass (SKILL.md step 2). These findings usually land under Usability & Navigation
or Conversion & Business Alignment, and they're often the highest-impact issues in the report.

- **Labels:** nav items use the visitor's words, not internal or clever names ("Solutions" and
  "Ecosystem" tell people less than "Services" and "Pricing"). Page titles match the nav label
  that led there.
- **Grouping and size:** related pages sit together; the top level is short (about 5–7 items on
  desktop — Hick's Law); nothing important is hidden under a vague "More".
- **Depth and findability:** the pages that matter to this business (pricing, services, booking,
  contact) are reachable in two or three clicks from anywhere, and visible without hunting.
- **No dead ends:** every page offers a next step; no orphan pages that nothing links to, no
  duplicate pages competing for the same job, no broken links or empty "coming soon" pages.
- **Consistency:** the same navigation, order and labels on every page, and the same structure
  on desktop and mobile (the mobile menu isn't missing pages the desktop has).
- **Wayfinding:** the current page is marked in the nav; deep sites have breadcrumbs; the logo
  goes home; the footer works as a safety net (contact, key pages, legal).
- **Search:** on content-heavy or e-commerce sites, search is visible and works.
- **Flows:** count the steps from landing to the main goal; each step should obviously lead to
  the next; forms ask only for what's needed; there's a clear confirmation at the end (peak-end
  rule). Mark each flow **works**, **friction** (it gets there, but slower or more confusing than
  it should) or **breaks** (a dead end, a missing step, or the goal can't be completed).

**Out of scope:** don't flag animation or motion — loading transitions, scroll-triggered fades,
hover/entrance timing. These are implementation/dev details that vary by device and connection
and are easy to misread from a single capture; judge the page on its settled content, layout and
structure.

## Psychology principles to name

Tie every UX finding to a named principle wherever possible — this is Stroom's actual
differentiator ("psychology-driven... cognitive psychology, behavioural economics, and Gestalt
principles"), so naming it isn't decoration, it's the product. Translate it into plain business
consequence alongside the name — don't assume the reader knows the term.

- **Hick's Law** — more choices/options slow decision-making (bloated nav, too many CTAs on one
  screen).
- **Fitts's Law** — the time to hit a target depends on its size and distance (tiny tap targets,
  far-away CTAs on mobile). Overlaps with UI checklist group P.
- **Jakob's Law** — users expect your product to work like every other product they use;
  unconventional patterns add cognitive load. Overlaps with UI checklist rule K3.
- **Cognitive load / working memory limits** — dense text blocks, too much on screen at once,
  multi-step forms with no progress indication.
- **Von Restorff effect (isolation effect)** — a distinct item stands out; useful when a CTA
  blends in and needs isolating, or when something unimportant is stealing attention instead.
  Overlaps with UI checklist rule H2.
- **F-pattern / Z-pattern scanning** — how eyes move across a page; content outside these paths
  gets missed.
- **Social proof** — testimonials, logos, review counts reduce perceived risk.
- **Loss aversion / scarcity** — used well it nudges action; used clumsily (fake countdowns) it
  damages trust — call this out if you see it misused.
- **Recognition over recall** — visible options beat asking users to remember something from an
  earlier screen (hidden nav, unlabeled icons).
- **Peak-end rule** — the checkout/signup confirmation moment disproportionately shapes overall
  impression; a clumsy final step undoes earlier good design.

## Industry / buyer-type weighting

Not every lens matters equally to every product. Before writing, identify who actually uses this
product and what they need to feel before they act, then let that shape which findings you
foreground:

- **Government / enterprise / B2B buyers:** trust & credibility carries the most weight —
  security posture, proof points, professionalism are what unlocks a meeting at all.
- **E-commerce / retail:** conversion (checkout friction, cart abandonment triggers) and trust
  (payment security, reviews) dominate.
- **SaaS / product signups:** usability (onboarding, activation clarity) and conversion (signup
  friction, free-trial clarity) dominate.
- **Healthcare / finance / anything regulated:** accessibility and trust both carry outsized
  weight — legal exposure plus a public primed to distrust.
- **Local business / hospitality / services:** usability on mobile (most traffic is a phone,
  often while walking or driving) and conversion (can they call/book/find you in one tap)
  dominate.

If it doesn't fit neatly into one of these, reason about who's actually landing on the page and
what they need to trust or understand before acting — that's the through-line, not the label.

## Business-impact language

Ground consequences in real numbers rather than vague claims. These are Stroom Studio's own
standing proof points and citations (from its brand guidelines) — use the credibility stats in
per-issue "why" text, and all of them in the closing call to action, always framed as
directional/typical, never promised for this specific product:

- "Every $1 invested in UX returns $100." (Forrester Research)
- "88% of online users are less likely to return after a bad experience." (Amazon Web Services)
- "Users form opinions about a digital product in 50 milliseconds." (Google Research)
- Stroom Studio client outcomes: 87% higher sales, 83% higher customer engagement, 60% faster
  product cycles, 60% higher customer retention — phrase as "clients addressing issues like
  these typically see..." not as a guarantee for this product.

## Voice

See `SKILL.md`'s Tone section — this audit is a prospect-facing document (often someone's first
real contact with Stroom), not an internal QA checklist.
