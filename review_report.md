# Code Review Report: Spendly (Expense Tracker)

**Date:** 2026-12-02
**Scope:** All project source files: `app.py`, `database/`, `templates/`, `static/css/`, `static/js/`, `requirements.txt`, `.gitignore`, and `README.md`. The `Spec_*.md` prompt files were not reviewed in detail.
**Method:** Static reading of the code, plus a check that the running app serves its routes (earlier sessions). No automated tests were run, because the project has none.

---

## 1. Summary

Spendly is at an early stage. The front end is largely in place: landing page, sign-in and registration pages, Terms and Privacy pages, and a hero section with a video modal. The back end is a Flask app with routes that render templates, plus placeholder routes for the features still to be built. None of the core functionality exists yet: no authentication, no database, no expense CRUD.

The most urgent issues are:

1. The sign-in and registration forms submit to routes that accept GET only, so they cannot work.
2. `debug=True` is hard-coded in `app.py`.
3. The database layer is an empty stub.

Overall the code is tidy and consistent, but it is not ready for any use beyond local development.

---

## 2. Feature Status

| Area | Status | Notes |
|---|---|---|
| Landing page (`/`) | Done | Hero redesigned, features and CTA present |
| Sign in (`/login`) | UI only | Form POSTs to `/login`, but the route has no POST handler |
| Registration (`/register`) | UI only | Same issue as sign in |
| Terms (`/terms`) | Done (placeholder text) | Generic content, needs legal review |
| Privacy (`/privacy`) | Done (placeholder text) | Describes features that don't exist yet |
| Logout, profile, add/edit/delete expense | Placeholder | Return plain-text "coming in Step N" strings |
| Database (`database/db.py`) | Not started | Only comments; `get_db`, `init_db`, `seed_db` missing |
| Tests | Not started | `pytest` and `pytest-flask` are in requirements, but there is no test directory |

---

## 3. Findings

Severity: **High** = blocks a core feature or is a security risk. **Medium** = should be fixed before real use. **Low** = cleanup or polish.

### High

**H1. Sign-in and registration forms cannot submit successfully**
- Location: `app.py` (`/login` and `/register` routes); `templates/login.html:20`, `templates/register.html:20`
- The forms use `method="POST"`, but both routes are declared with the default GET-only method. A submit will return **405 Method Not Allowed**.
- Fix: when auth is implemented, add `methods=["GET", "POST"]` and handle form data. Until then, this is expected but should be tracked.

**H2. Debug mode is hard-coded**
- Location: `app.py:65`
- `app.run(debug=True, port=5001)` enables the Werkzeug debugger, which allows arbitrary code execution from the browser if it is reachable. The app has already printed a debugger PIN in a run log.
- Fix: read debug mode from an environment variable (for example `FLASK_DEBUG`), defaulting to off. Use a production WSGI server for deployment.

**H3. No secret key configured**
- Location: `app.py:3`
- Flask sessions, which the planned login feature needs, require `app.secret_key`. Nothing sets it.
- Fix: load the key from an environment variable. Never hard-code it or commit it.

**H4. Database layer is not implemented**
- Location: `database/db.py` (comments only)
- `get_db`, `init_db` and `seed_db` do not exist, and nothing calls them. Every data feature depends on this.
- Fix: implement as specified in the Step 1 prompt. Make sure `init_db` is called on startup, and that foreign keys are enabled per connection (SQLite leaves them off by default).

### Medium

**M1. Planned state-changing routes use GET**
- Location: `app.py:54-61` (`/expenses/<id>/edit`, `/expenses/<id>/delete`)
- Delete and edit operations are placed on GET routes. Browsers and link prefetchers can trigger GET requests, and GET requests are not protected against cross-site request forgery (CSRF).
- Fix: when implemented, make delete and edit state-changing actions use POST, with CSRF protection (for example Flask-WTF's CSRF tokens).

**M2. Legal pages describe behaviour that doesn't exist yet**
- Location: `templates/privacy.html`, `templates/terms.html`
- The Privacy Policy states that passwords are hashed, that users can delete their expenses, and that data is stored in a database. None of this is implemented yet. The policy also names Google Fonts as the only third-party service, which is accurate today but will need updating if analytics or other services are added.
- The "Last updated: December 2026" date is hard-coded in both files.
- The Contact Us section names no real contact method.
- Fix: have the text reviewed by someone qualified before launch, and align it with what the app actually does.

**M3. Unused CSS left behind**
- Location: `static/css/style.css` (approximately lines 120-260, "Hero" and "Mock card" sections), and `static/css/landing.css`
- `landing.css` now overrides the hero styles from `style.css`, and the new hero markup no longer uses the `.mock-*` classes. The old rules are dead code.
- Two classes also share a name across files: `.hero-badge` is defined in `style.css` and overridden as `.hero .hero-badge` in `landing.css`. This works, but it makes the cascade harder to follow.
- Fix: remove the superseded hero and mock-card rules from `style.css`, or move all hero styles into `landing.css`.

**M4. Video modal accessibility gaps**
- Location: `templates/landing.html` (modal markup and script), `static/css/landing.css`
- When the modal opens, focus does not move into it, and focus does not return to "See how it works" when it closes. There is no focus trap, so Tab can move focus to the page behind the modal.
- "See how it works" uses `href="#"`. Without JavaScript, clicking it jumps to the top of the page.
- Fix: move focus to the close button on open, restore focus to the trigger on close, and trap Tab inside the dialog. Consider `<button>` for the trigger.

**M5. Video URL is a placeholder with no configuration point**
- Location: `templates/landing.html` (`VIDEO_URL` in the inline script)
- The URL is hard-coded in the template. It works, but it will need editing in the template each time it changes.
- Fix: keep as-is for now; consider a config value or data attribute when the real video is ready.

### Low

**L1. Empty `main.js`**
- Location: `static/js/main.js`
- The file is loaded on every page but contains only a comment. This is harmless, but it is an extra request.

**L2. `pytest` and `pytest-flask` without tests**
- Location: `requirements.txt`
- The test dependencies are installed but nothing uses them. Add a `tests/` directory, starting with route smoke tests for `/`, `/login`, `/register`, `/terms` and `/privacy`.

**L3. Port hard-coded**
- Location: `app.py:65`
- Port 5001 is fixed. Reading it from an environment variable would make deployment easier.

**L4. Inline script in template**
- Location: `templates/landing.html` (`{% block scripts %}`)
- The modal script is inline. It works now, but if a Content Security Policy is added later it will need a nonce or moving to `main.js`.

**L5. Minimal README**
- Location: `README.md`
- The README contains only the project name. It should explain setup (creating a virtual environment, `pip install -r requirements.txt`, running `python app.py`) and the planned database setup.

**L6. Untracked asset in the repo**
- `spendly.png` is untracked. The design reference image should either be committed to a `docs/` or `design/` folder, or added to `.gitignore`.

**L7. Uncommitted changes**
- `templates/landing.html` and `static/css/landing.css` have changes that are not committed or pushed. Commit them when ready.

---

## 4. What's Done Well

- **Consistent structure:** Every page extends `base.html`, and the navbar and footer are defined once.
- **Design tokens:** Colours, fonts and radii are defined as CSS variables in `:root`, which keeps the theme consistent.
- **Accessible form markup:** Inputs have matching `<label for>` attributes and `required` where appropriate.
- **Clean modal behaviour:** The video stops when the modal closes, because the iframe `src` is cleared. Escape and outside-click both close it.
- **Sensible `.gitignore`:** It excludes `expense_tracker.db`, virtual environments and `__pycache__`, so the database file and local environments stay out of git.
- **No secrets in code:** No credentials, API keys or connection strings are committed.

---

## 5. Recommended Next Steps

1. Implement the database layer (`get_db`, `init_db`, `seed_db`) and call `init_db` at startup.
2. Add `methods=["GET", "POST"]` to `/login` and `/register`, and implement password hashing and sessions. Set `SECRET_KEY` from the environment.
3. Read `debug` and the port from environment variables, and turn debug off by default.
4. Remove the dead hero CSS from `style.css`.
5. Fix the modal focus handling.
6. Write a short README and a first set of route tests.
7. Commit the pending landing-page changes.
8. Have the legal text reviewed before launch, and bring it into line with what the app does.
