# AI assistance: OpenAI ChatGPT helped with Flask and SQLite integration,
# analytics, recommendation logic, testing and debugging. ChatGPT generated
# frontend patches for the Jinja templates, CSS and JavaScript, including
# the dashboard charts, practice list controls and loading state.
from flask import Flask, render_template, request
from codeforces import get_user_info, get_user_submissions, calculate_submission_stats, get_user_rating_history, calculate_contest_stats
from analytics import generate_analytics
import secrets
import sqlite3
from flask import abort, redirect, session, url_for
import database as db
from recommendations import generate_recommendations


app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
db.init_db()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    handle = request.args.get("handle", "").strip()

    if not handle:
        return render_template(
            "index.html",
            error="Please enter a Codeforces handle."
        ), 400

    info = get_user_info(handle)

    if "error" in info:
        return render_template(
            "index.html",
            error=info["error"],
            handle=handle
        ), 400

    db.save_user(info)

    submissions = get_user_submissions(handle)

    if isinstance(submissions, dict) and "error" in submissions:
        return render_template(
            "index.html",
            error=submissions["error"],
            handle=handle
        ), 502

    stats = calculate_submission_stats(submissions)

    history = get_user_rating_history(handle)

    if isinstance(history, dict) and "error" in history:
        return render_template(
            "index.html",
            error=history["error"],
            handle=handle
        ), 502

    contests = calculate_contest_stats(history)

    analytics = generate_analytics(
        submissions,
        history,
        info["rating"]
    )

    recommendations = generate_recommendations(
        submissions,
        analytics,
        info["rating"]
    )

    user = db.get_user(info["handle"])

    saved_problems = db.get_practice_list(user["id"])

    saved_ids = {
        problem["id"] for problem in saved_problems
    }

    session.setdefault("token", secrets.token_hex(32))

    return render_template(
        "dashboard.html",
        user=info,
        stats=stats,
        contests=contests,
        analytics=analytics,
        recommendations=recommendations,
        saved_ids=saved_ids,
        token=session["token"]
    )

@app.get("/practice/<handle>")
def practice(handle):
    user = db.get_user(handle)
    if user is None:
        abort(404)
    query = request.args.get("q", "").strip()
    session.setdefault("token", secrets.token_hex(32))
    return render_template(
        "practice.html", user=user, query=query,
        problems=db.search_problems(query),
        saved=db.get_practice_list(user["id"]),
        token=session["token"]
    )


@app.post("/practice/<handle>/<int:problem_id>")
def edit_practice(handle, problem_id):
    if not session.get("token") or request.form.get("token") != session["token"]:
        abort(400, "Reload the practice list and try again.")
    user = db.get_user(handle)
    if user is None:
        abort(404)
    try:
        db.change_practice(user["id"], problem_id, request.form.get("action"))
    except (ValueError, sqlite3.IntegrityError):
        abort(400, "Invalid problem or action.")
    return redirect(url_for("practice", handle=handle, q=request.form.get("q", "")), 303)
