from flask import Flask, render_template, request
from codeforces import get_user_info, get_user_submissions, calculate_submission_stats, get_user_rating_history, calculate_contest_stats


app = Flask(__name__)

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

    return render_template(
        "dashboard.html",
        user=info,
        stats=stats,
        contests=contests
    )