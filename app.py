import calendar
import hmac
import math
import os
import secrets
import sqlite3
from datetime import date, datetime

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from database.db import create_user, get_user_by_email, init_db, seed_db
from database.queries import (
    get_category_breakdown,
    get_expense_by_id,
    get_recent_transactions,
    get_summary_stats,
    get_user_by_id,
    insert_expense,
    update_expense,
)
from database.queries import delete_expense as delete_expense_record

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

EXPENSE_CATEGORIES = [
    "Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other",
]
DESCRIPTION_MAX_LENGTH = 200

with app.app_context():
    init_db()
    seed_db()


def _is_valid_email(email):
    if len(email) > 254 or any(ch.isspace() for ch in email):
        return False
    if email.count("@") != 1:
        return False
    local, domain = email.split("@")
    if not local:
        return False
    labels = domain.split(".")
    return len(labels) >= 2 and all(labels)


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        session["csrf_token"] = secrets.token_hex(32)
        return render_template("register.html", csrf_token=session["csrf_token"])

    # CSRF check runs before anything else; nothing is inserted on failure.
    expected = session.get("csrf_token", "")
    submitted = request.form.get("csrf_token", "")
    if not expected or not submitted or not hmac.compare_digest(submitted, expected):
        abort(400)

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    def fail(message):
        flash(message, "error")
        return render_template("register.html", csrf_token=expected)

    if not name or not email or not password.strip() or not confirm_password.strip():
        return fail("All fields are required.")
    if not _is_valid_email(email):
        return fail("Please enter a valid email address.")
    if len(password) < 8:
        return fail("Password must be at least 8 characters.")
    if password != confirm_password:
        return fail("Passwords do not match.")

    try:
        create_user(name, email, password)
    except sqlite3.IntegrityError:
        return fail("Email already registered.")

    flash("Account created. Please sign in.", "success")
    return redirect(url_for("login"), code=302)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    user = get_user_by_email(email) if email else None
    if user is None or not password or not check_password_hash(user["password_hash"], password):
        flash("Invalid email or password.", "error")
        return render_template("login.html")

    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return redirect(url_for("landing"), code=302)


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"), code=302)


def _parse_iso(value):
    """Return the date for a YYYY-MM-DD string, or None if absent or malformed."""
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def _subtract_months(d, months):
    """Return d moved back by whole months, clamping the day to the target month."""
    total = d.year * 12 + (d.month - 1) - months
    year, month_index = divmod(total, 12)
    month = month_index + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _build_presets(today, active_from, active_to):
    """Return the four filter presets, marking the one that matches the active range."""
    month_end = today.replace(day=calendar.monthrange(today.year, today.month)[1])
    ranges = [
        ("This Month", today.replace(day=1), month_end),
        ("Last 3 Months", _subtract_months(today, 3), today),
        ("Last 6 Months", _subtract_months(today, 6), today),
        ("All Time", None, None),
    ]

    presets = []
    for label, start, end in ranges:
        start_iso = start.isoformat() if start else None
        end_iso = end.isoformat() if end else None
        presets.append({
            "label": label,
            "date_from": start_iso,
            "date_to": end_iso,
            "active": start_iso == active_from and end_iso == active_to,
        })
    return presets


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user_id = session["user_id"]
    user = get_user_by_id(user_id)
    if user is None:
        # The account no longer exists; drop the stale session.
        session.clear()
        return redirect(url_for("login"))

    # Date filter: both bounds must be valid, otherwise show all time.
    start = _parse_iso(request.args.get("date_from", ""))
    end = _parse_iso(request.args.get("date_to", ""))
    if start is None or end is None:
        start = end = None
    elif start > end:
        flash("Start date must be before end date.", "error")
        start = end = None

    date_from = start.isoformat() if start else None
    date_to = end.isoformat() if end else None

    stats = get_summary_stats(user_id, date_from, date_to)
    expenses = get_recent_transactions(user_id, limit=10, date_from=date_from, date_to=date_to)
    categories = get_category_breakdown(user_id, date_from, date_to)
    for category in categories:
        # Step 04 CSS classes come in steps of 10; the helper's pct is an integer.
        category["pct_class"] = f"pct-{min(100, round(category['pct'] / 10) * 10)}"

    presets = _build_presets(date.today(), date_from, date_to)

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        expenses=expenses,
        categories=categories,
        presets=presets,
        date_from=date_from or "",
        date_to=date_to or "",
    )


def _read_expense_form(source):
    """Read and trim the expense form fields from a request form."""
    return {
        "amount": source.get("amount", "").strip(),
        "category": source.get("category", "").strip(),
        "date": source.get("date", "").strip(),
        "description": source.get("description", "").strip(),
    }


def _validate_expense_form(form):
    """Validate submitted expense fields.

    Returns (cleaned, None) on success or (None, error_message) on failure.
    """
    try:
        amount = float(form["amount"])
    except ValueError:
        return None, "Amount must be a number."
    if not math.isfinite(amount) or amount <= 0:
        return None, "Amount must be greater than 0."

    if form["category"] not in EXPENSE_CATEGORIES:
        return None, "Please choose a valid category."

    try:
        datetime.strptime(form["date"], "%Y-%m-%d")
    except ValueError:
        return None, "Please enter a valid date."

    description = form["description"] or None
    if description and len(description) > DESCRIPTION_MAX_LENGTH:
        return None, f"Description must be {DESCRIPTION_MAX_LENGTH} characters or fewer."

    return {
        "amount": amount,
        "category": form["category"],
        "date": form["date"],
        "description": description,
    }, None


@app.route("/expenses/add", methods=["GET", "POST"])
def add_expense():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    if request.method == "GET":
        return render_template(
            "add_expense.html",
            categories=EXPENSE_CATEGORIES,
            form={"amount": "", "category": "", "date": date.today().isoformat(), "description": ""},
        )

    form = _read_expense_form(request.form)
    cleaned, error = _validate_expense_form(form)
    if error:
        flash(error, "error")
        return render_template("add_expense.html", categories=EXPENSE_CATEGORIES, form=form)

    insert_expense(
        session["user_id"], cleaned["amount"], cleaned["category"],
        cleaned["date"], cleaned["description"],
    )
    return redirect(url_for("profile"), code=302)


@app.route("/expenses/<int:id>/edit", methods=["GET", "POST"])
def edit_expense(id):
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user_id = session["user_id"]
    expense = get_expense_by_id(id, user_id)
    if expense is None:
        # Missing and other users' expenses look the same, so ids are not revealed.
        abort(404)

    if request.method == "GET":
        return render_template(
            "edit_expense.html",
            categories=EXPENSE_CATEGORIES,
            expense_id=id,
            form={
                "amount": expense["amount"],
                "category": expense["category"],
                "date": expense["date"],
                "description": expense["description"] or "",
            },
        )

    form = _read_expense_form(request.form)
    cleaned, error = _validate_expense_form(form)
    if error:
        flash(error, "error")
        return render_template(
            "edit_expense.html", categories=EXPENSE_CATEGORIES, expense_id=id, form=form,
        )

    update_expense(
        id, user_id, cleaned["amount"], cleaned["category"],
        cleaned["date"], cleaned["description"],
    )
    return redirect(url_for("profile"), code=302)


@app.route("/expenses/<int:id>/delete", methods=["POST"])
def delete_expense(id):
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user_id = session["user_id"]
    if get_expense_by_id(id, user_id) is None:
        # Missing and other users' expenses look the same, so ids are not revealed.
        abort(404)

    delete_expense_record(id, user_id)
    return redirect(url_for("profile"), code=302)


if __name__ == "__main__":
    app.run(debug=True, port=5001)
