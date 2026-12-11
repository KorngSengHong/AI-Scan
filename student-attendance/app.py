import csv
import hmac
import io
import os
import secrets
from datetime import date
from functools import wraps

from flask import (
    Flask,
    abort,
    flash,
    make_response,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

import database

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or (
    None if os.environ.get("VERCEL") else "local-development-only-change-this"
)
if not app.secret_key:
    raise RuntimeError("Set FLASK_SECRET_KEY in the Vercel project environment.")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=bool(os.environ.get("VERCEL")),
)
database.init_db()


def csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


app.jinja_env.globals["csrf_token"] = csrf_token


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("authenticated"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def check_csrf():
    submitted = request.form.get("_csrf_token", "")
    stored = session.get("_csrf_token", "")
    if not stored or not hmac.compare_digest(submitted, stored):
        abort(400, description="The form expired. Reload the page and try again.")


def parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        abort(400, description="Enter a valid attendance date.")


@app.after_request
def set_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        check_csrf()
        expected = os.environ.get("TEACHER_PASSWORD")
        supplied = request.form.get("password", "")
        if not expected:
            flash("Set TEACHER_PASSWORD in the app environment before logging in.")
        elif hmac.compare_digest(supplied, expected):
            session.clear()
            session["authenticated"] = True
            csrf_token()
            return redirect(url_for("index"))
        else:
            flash("Incorrect password.")
    return render_template("login.html")


@app.post("/logout")
@login_required
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("login"))


@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    selected_date = parse_date(request.values.get("date") or date.today().isoformat())
    if request.method == "POST":
        check_csrf()
        students = database.list_students()
        records = []
        for student in students:
            status = request.form.get(f"status_{student['id']}")
            if status not in {"present", "absent"}:
                abort(400, description="Choose present or absent for every student.")
            records.append({"student_id": student["id"], "status": status})
        database.save_attendance(selected_date, records)
        flash("Attendance saved.")
        return redirect(url_for("index", date=selected_date.isoformat()))

    students = database.list_students()
    statuses = database.attendance_for_date(selected_date)
    return render_template(
        "index.html",
        students=students,
        statuses=statuses,
        selected_date=selected_date.isoformat(),
    )


@app.post("/students")
@login_required
def create_student():
    check_csrf()
    name = request.form.get("name", "").strip()
    class_name = request.form.get("class_name", "").strip()
    if not name or len(name) > 100:
        flash("Enter a student name up to 100 characters.")
    elif not class_name or len(class_name) > 60:
        flash("Enter a class name up to 60 characters.")
    else:
        database.add_student(name, class_name)
        flash(f"Added {name}.")
    return redirect(url_for("index"))


@app.get("/history")
@login_required
def history():
    selected_date = parse_date(request.args.get("date") or date.today().isoformat())
    records = database.attendance_records(selected_date)
    return render_template(
        "history.html",
        records=records,
        selected_date=selected_date.isoformat(),
    )


@app.get("/export.csv")
@login_required
def export_csv():
    selected_date = parse_date(request.args.get("date") or date.today().isoformat())
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Date", "Student", "Class", "Attendance"])
    for record in database.attendance_records(selected_date):
        writer.writerow(
            [
                selected_date.isoformat(),
                record["name"],
                record["class_name"],
                record["status"],
            ]
        )
    response = make_response("\ufeff" + output.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = (
        f"attachment; filename=attendance-{selected_date.isoformat()}.csv"
    )
    return response


if not os.environ.get("VERCEL"):
    app.config["SESSION_COOKIE_SECURE"] = False


if __name__ == "__main__":
    app.run(debug=True)
