# Stroom UX/UI Audit

A free skill for Claude. Give it a URL, a screenshot, or a Figma frame — of one screen or a
whole multi-page site/app — and it first asks what the business is, who it's for and what
visitors should do. Then it returns a designed PDF report: a score out of 100, the site's
structure and key user flows, one card per issue with its own marked screenshot and a concrete
fix, and the full 25-point UI checklist (with an example screenshot under every failed rule) (contrast, hierarchy, spacing, typography, touch targets, consistency) alongside the
four UX lenses (usability, accessibility, trust, conversion) with named psychology principles
behind every finding.

This is the combined, product-wide successor to [stroom-ui-audit](../stroom-ui-audit) — same
designed-PDF approach, extended to cover whole sites and apps (not just one screen) and to weigh
business impact and UX psychology alongside pixel-level UI correctness.

## Install in 3 steps

1. **Turn on code execution.** In Claude, open Settings → Capabilities and switch on "Code
   execution and file creation". The PDF is built by a small script.
2. **Upload this folder as a skill.** Zip this folder and, in the same Capabilities page under
   Skills, choose "Upload skill". Make sure the skill is switched on.
3. **Ask for an audit.** Start a new chat, share a URL, screenshot, or Figma link, and say
   "audit this" or "run a UX/UI audit on this".

Using Claude Code? Unzip the folder into `~/.claude/skills/`, or hand Claude this repo and ask
it to install the skill.

## What it checks

- **Structure** — the whole site's IA, navigation and sitemap, and the key user flows walked end
  to end, each marked works / friction / breaks.
- **UX** — information architecture, navigation, onboarding, forms, trust signals, conversion
  paths — framed in business impact and tied to named principles (Hick's Law, Fitts's Law,
  Jakob's Law, cognitive load, Von Restorff effect, social proof, loss aversion, recognition
  over recall, peak-end rule, and F-/Z-pattern scanning).
- **UI** — Stroom's 25-point checklist: WCAG 2.2 contrast, visual hierarchy, spacing &
  alignment, typography, touch targets, and consistency.

Full detail in `references/ux-framework.md` and `references/ui-checklist.md`.

## Good to know

- Screenshots and exported Figma frames work everywhere. For live Figma links, Claude needs the
  Figma connector. Website links need a Claude that can open web pages — if it can't, it asks
  for a screenshot instead of guessing.
- For a multi-page site or app, it maps the whole structure and walks the main flows, then
  audits a representative set of pages in detail and says in the report which ones were covered.
- Contrast is measured exactly when colour values are available (from code or Figma); from a
  screenshot alone, it's estimated.
- Every issue comes with a concrete fix — this tool is meant to be genuinely useful for free.
  What a deeper engagement with Stroom adds is testing with real users across the whole product
  and a team that implements the plan.

---

Made by Stroom Studio · [stroomstudio.com](https://stroomstudio.com) · [@stroomstudios](https://instagram.com/stroomstudios)
