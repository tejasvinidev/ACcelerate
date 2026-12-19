# AI assistance: OpenAI ChatGPT helped with API handling, debugging and edge-case tests.
from urllib.parse import quote

import requests

from analytics import get_problem_id


def get_user_info(handle):
    url = f"https://codeforces.com/api/user.info?handles={quote(handle, safe='')}"
    result = fetch_data(url)

    if isinstance(result, dict) and "error" in result:
        return result
    if not isinstance(result, list) or not result or not isinstance(result[0], dict) or not result[0].get("handle"):
        return {"error": "Codeforces did not return a profile. Try again later."}
    user = result[0]
    return {
        "handle": user["handle"],
        "rating": user.get("rating", "Unrated"),
        "rank": user.get("rank", "Unranked"),
        "max_rating": user.get("maxRating", "Unrated"),
        "max_rank": user.get("maxRank", "Unranked")
    }


def get_user_submissions(handle):
    url = f"https://codeforces.com/api/user.status?handle={quote(handle, safe='')}"
    return fetch_data(url)


def calculate_submission_stats(submissions):
    total = len(submissions)
    ac = 0
    unique_solved = set()
    for submission in submissions:
        if submission.get("verdict") == "OK":
            ac += 1
            # Count the acceptance even when the problem cannot be identified.
            problem_id = get_problem_id(submission.get("problem") or {})
            if problem_id is not None:
                unique_solved.add(problem_id)
    rate = ac * 100 / total if total > 0 else 0
    return {
        "total_submissions": total,
        "accepted_submissions": ac,
        "acceptance_rate": round(rate, 2),
        "unique_solved": len(unique_solved)
    }


def get_user_rating_history(handle):
    url = f"https://codeforces.com/api/user.rating?handle={quote(handle, safe='')}"
    return fetch_data(url)


def calculate_contest_stats(history):
    total = len(history)
    biggest_gain = biggest_loss = positive_contests = negative_contests = 0
    best_rank = min((contest["rank"] for contest in history), default=None)
    for contest in history:
        change = contest["newRating"] - contest["oldRating"]
        if change > 0:
            positive_contests += 1
            biggest_gain = max(biggest_gain, change)

        elif change < 0:
            negative_contests += 1
            biggest_loss = max(biggest_loss, -change)
    return {
        "total_contests": total,
        "best_rank": best_rank,
        "biggest_gain": biggest_gain,
        "biggest_loss": biggest_loss,
        "positive_contests": positive_contests,
        "negative_contests": negative_contests
    }


def get_problem_set():
    url = "https://codeforces.com/api/problemset.problems"
    result = fetch_data(url, seconds=30)

    if isinstance(result, dict) and "error" in result:
        return result

    if not isinstance(result, dict) or not isinstance(result.get("problems"), list):
        return {"error": "Codeforces did not return the problem set."}
    return result["problems"]


def fetch_data(url, seconds=10):
    try:
        response = requests.get(url, timeout=seconds)
        data = response.json()
        if isinstance(data, dict):
            if data.get("status") == "OK" and data.get("result") is not None:
                return data["result"]
            if data.get("comment"):
                return {"error": data["comment"]}
        return {"error": "Unexpected response from Codeforces."}
    except requests.exceptions.Timeout:
        return {"error": "Request timed out."}
    except requests.exceptions.ConnectionError:
        return {"error": "Check your internet connection."}
    except requests.exceptions.JSONDecodeError:
        return {"error": "Response contains invalid JSON."}


if __name__ == "__main__":
    handle = input("Enter Codeforces handle: ").strip()
    info = get_user_info(handle)

    if "error" in info:
        print(info["error"])
        raise SystemExit

    print(info)
    
    submissions = get_user_submissions(handle)

    if isinstance(submissions, dict):
        print(submissions["error"])
    else:
        stats = calculate_submission_stats(submissions)
        print(stats)

    history = get_user_rating_history(handle)

    if isinstance(history, dict):
        print(history["error"])
    elif not history:
        print("No rated contests yet.")
    else:
        contest_stats = calculate_contest_stats(history)
        print(contest_stats)

    problems = get_problem_set()

    if isinstance(problems, dict):
        print(problems["error"])
    else:
        print(f"Total problems: {len(problems)}")
        print(problems[:2])
