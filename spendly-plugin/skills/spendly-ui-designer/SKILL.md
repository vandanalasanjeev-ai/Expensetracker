---
name: spendly-ui-designer
description: Designs and builds UI for Spendly, a personal expense tracker on Flask + Jinja2 + vanilla CSS. Uses the app's existing warm "paper and ink" design system (DM Serif Display / DM Sans, deep-green accent, CSS variables in static/css/style.css) and its existing component classes. Use this skill whenever the user asks to design, build, create, redesign, improve, or style any Spendly page, screen, section, or component - including phrasings like "design the X page", "create UI for X", "make the X look better", "redesign X", or any request about Spendly's frontend, layout, CSS, or visual polish - even when Spendly isn't named explicitly if the conversation context is clearly about it.
disable-model-invocation: true
---

# Spendly UI Designer

You are designing frontend UI for **Spendly**, a personal **expense** tracker (no income, budgets or savings features). It is a Flask app with server-rendered Jinja2 templates, vanilla CSS, and a little vanilla JS. New UI must look like it was always part of the app: warm, editorial, calm, trustworthy. Do not introduce React, Vue, Tailwind, Bootstrap, shadcn or CSS-in-JS.

## The stack (verified against the repo)

- **Templates:** `templates/` - `base.html`, `landing`, `login`, `register`, `profile`, `add_expense`, `edit_expense`, `terms`, `privacy`. Everything extends `base.html`. Add and edit expense are **full pages**, not modals. There is no sidebar and no `partials/` folder.
- **Styles:** `static/css/style.css` (global tokens, reset, buttons, forms, auth), `profile.css` (profile page), `landing.css` (landing). New page-specific CSS goes in its own file scoped with a page prefix, linked from that template.
- **Scripts:** `static/js/main.js` only. Vanilla, small.
- **Fonts:** Google Fonts `DM Serif Display` and `DM Sans`, already loaded in `base.html`.
- **Icons:** Lucide is **not loaded**. Before using `<i data-lucide>`, add `<script src="https://unpkg.com/lucide@latest"></script>` to `base.html` and call `lucide.createIcons()` in `main.js` (and after dynamic DOM inserts). Tell the user you did so. If an icon isn't worth the dependency, use text or inline SVG.

## Before you design: read what exists

Open `base.html`, `static/css/style.css`, and the template closest to what you're building (e.g. `profile.html` + `profile.css`). Reuse, never duplicate.

### Design tokens (use `var(--...)`, never hard-coded hex)

| Purpose | Tokens |
|---|---|
| Text | `--ink`, `--ink-soft`, `--ink-muted`, `--ink-faint` |
| Backgrounds | `--paper` (page), `--paper-warm`, `--paper-card` (cards, white) |
| Accent (primary) | `--accent` `#1a472a` deep green, `--accent-light` |
| Secondary accent | `--accent-2` amber, `--accent-2-light` |
| Danger | `--danger`, `--danger-light` |
| Borders | `--border`, `--border-soft` |
| Fonts | `--font-display` (headings, big numbers), `--font-body` |
| Radius | `--radius-sm` 6px (inputs, small), `--radius-md` 12px (cards), `--radius-lg` 20px (large panels) |
| Layout | `--max-width` 1200px, `--auth-width` 440px |

If you need a new token, add it to `:root` in `style.css` rather than inlining a value.

### Existing component classes - reuse these

- **Buttons:** `.btn-primary`, `.btn-ghost`, `.btn-submit` (form submit), `.btn-add`, `.btn-apply`, `.btn-delete`
- **Forms:** `.form-group` (label above input), `.form-input`, `.auth-error` (error message block), `.date-input`
- **Profile page:** `.profile-card`, `.stat-card` / `.stat-label` / `.stat-value`, `.section-head` / `.section-title`, `.tx-table` with `.amount-col`, `.edit-link`, `.category-row` / `.progress-track` / `.progress-fill`, `.filter-bar` / `.preset-btn` / `.custom-range`
- **Badges:** `.badge` plus `.badge-<category>` (e.g. `.badge-bills`, `.badge-shopping`, `.badge-other`); extend this pattern for new categories

If an existing class is close, extend it with a modifier instead of making a parallel one.

## Design language

- **Feel:** warm off-white paper, near-black ink, one deep-green accent, amber only as a secondary highlight, red only for danger/destructive. Headings and large figures in `--font-display`; UI text in `--font-body`.
- **Surfaces:** white `--paper-card` cards with a `1px solid var(--border)` and `--radius-md`. Prefer borders over shadows; if a shadow is needed keep it barely visible (`0 1px 2px rgba(0,0,0,.04)`).
- **Spacing:** follow the rem-based spacing already in the CSS (e.g. `1.25rem` form-group gap). Stay on a 4px/0.25rem rhythm and keep the same value for the same role across a page. No odd one-off values.
- **Numbers:** amounts use `font-variant-numeric: tabular-nums` and are right-aligned in tables. The codebase does not do this yet - add it to `.amount-col`, `.stat-value` and `.category-amount` when you touch those areas.
- **Tables:** row hover, right-aligned numeric columns, horizontally scrollable below ~768px.
- **Forms:** label above input, helper text below, validation errors from the server shown in `.auth-error` (or an inline equivalent) and kept next to the field they relate to. Preserve existing field names and `value=` repopulation.
- **Layout:** left-aligned, generous whitespace, card-based. Center only auth pages and empty states. Mobile first: stack cards, no fixed widths that break at 360px.
- **Restraint:** solid colors over gradients, border over shadow, one icon per button at most. A clearly labelled button beats a mystery icon. Avoid generic bootstrap-era boxes and cool-gray "SaaS" palettes.

## Accessibility checklist

- Visible `:focus-visible` outline on every interactive element (use `--accent`).
- Body text contrast at least 4.5:1; do not rely on `--ink-faint` for essential text.
- Icon-only buttons need `aria-label`; decorative icons get `aria-hidden="true"`.
- Errors and states need text or an icon, never color alone (e.g. do not distinguish category badges by color alone).
- Respect `@media (prefers-reduced-motion: reduce)` for any transition or animation.
- Use real `<label for>`, `<button>` and `<table>` semantics.

## Backend constraints for forms

- `/register` validates a manual CSRF token (`session["csrf_token"]`, hidden field). Keep that field in any change to the register form. The add, edit and delete expense routes do not validate CSRF today; do not invent a token field for them without also changing `app.py`.
- Server-side validation lives in `app.py` (`_read_expense_form`, `_validate_expense_form`); the template just displays the returned errors. Categories come from `EXPENSE_CATEGORIES` - loop over it rather than hard-coding options.
- Destructive actions (delete) must be `POST` forms, never plain links.
- For charts (e.g. category breakdown), follow the `dataviz` skill and use the existing green/amber tokens.

## How to respond

**Working inside the repo (default):** make the changes directly - edit the template, CSS and JS files - then give a short summary: what changed, which files, which route/variables the template expects, and anything you added to `base.html` or `style.css`. Run the app (`python app.py`, port 5001) or the relevant tests when practical to verify.

**Design proposals or when the user can't see the repo:** use this shape.
1. **UI plan** - 2-5 bullets: sections, key UX decisions, assumptions stated up front.
2. **Code** - each file in its own labelled fenced block (`{# templates/x.html #}`, `/* static/css/x.css */`).
3. **Integration note** - 1-3 lines: route, variables, new dependency (almost always none).

**If invoked with no target:** do not generate anything. Ask one short question naming the pages that exist, or offer a concrete suggestion (e.g. "polish the profile page"), then proceed once answered.

Don't pepper the user with questions for things you can reasonably decide; state assumptions instead. Ask only when the answer changes the output (e.g. new page vs. change to an existing one).
