from datetime import datetime
from zoneinfo import ZoneInfo


def get_problem_id(problem):
    if problem.get("contestId") is None or not problem.get("index"):
        return None

    return (problem["contestId"], problem["index"])


def rating_distribution(submissions):
    distribution = {}
    solved = set()

    for submission in submissions:
        if submission.get("verdict") != "OK":
            continue

        problem = submission["problem"]
        problem_id = get_problem_id(problem)

        if problem_id is None or problem_id in solved:
            continue

        rating = problem.get("rating")

        if rating is None:
            continue

        distribution[rating] = distribution.get(rating, 0) + 1
        solved.add(problem_id)

    return dict(sorted(distribution.items()))


def topic_distribution(submissions):
    distribution = {}
    solved = set()

    for submission in submissions:
        if submission.get("verdict") != "OK":
            continue

        problem = submission["problem"]
        problem_id = get_problem_id(problem)

        if problem_id is None or problem_id in solved:
            continue

        tags = problem.get("tags", [])

        for tag in tags:
            distribution[tag] = distribution.get(tag, 0) + 1

        solved.add(problem_id)

    return dict(
        sorted(
            distribution.items(),
            key=lambda x: x[1],
            reverse=True
        )
    )


def topic_success_rate(submissions):
    attempted = {}
    solved = {}
    result = {}

    for submission in submissions:
        problem = submission["problem"]
        problem_id = get_problem_id(problem)

        if problem_id is None:
            continue

        tags = problem.get("tags", [])

        for tag in tags:
            attempted.setdefault(tag, set()).add(problem_id)

            if submission.get("verdict") == "OK":
                solved.setdefault(tag, set()).add(problem_id)

    for tag in attempted:
        total_attempted = len(attempted[tag])
        total_solved = len(solved.get(tag, set()))

        rate = total_solved * 100 / total_attempted

        result[tag] = {
            "attempted": total_attempted,
            "solved": total_solved,
            "success_rate": round(rate, 2)
        }

    return result


def first_attempt_success_rate(submissions):
    attempted = {}
    first_ac = {}
    seen = set()
    result = {}

    ordered = sorted(
        submissions,
        key=lambda s: (s["creationTimeSeconds"], s.get("id", 0))
    )

    for submission in ordered:
        problem = submission["problem"]
        problem_id = get_problem_id(problem)

        if problem_id is None or problem_id in seen:
            continue

        seen.add(problem_id)

        for tag in problem.get("tags", []):
            attempted[tag] = attempted.get(tag, 0) + 1

            if submission.get("verdict") == "OK":
                first_ac[tag] = first_ac.get(tag, 0) + 1

    for tag in attempted:
        total = attempted[tag]
        accepted = first_ac.get(tag, 0)

        result[tag] = {
            "attempted": total,
            "first_ac": accepted,
            "success_rate": round(accepted * 100 / total, 2)
        }

    return result


def average_attempts(submissions):
    attempts = {}
    solved = set()
    total_attempts = {}
    solved_count = {}
    result = {}

    ordered = sorted(
        submissions,
        key=lambda s: (s["creationTimeSeconds"], s.get("id", 0))
    )

    for submission in ordered:
        problem = submission["problem"]
        problem_id = get_problem_id(problem)

        if problem_id is None or problem_id in solved:
            continue

        attempts[problem_id] = attempts.get(problem_id, 0) + 1

        if submission.get("verdict") == "OK":
            solved.add(problem_id)

            for tag in problem.get("tags", []):
                total_attempts[tag] = (
                    total_attempts.get(tag, 0) + attempts[problem_id]
                )

                solved_count[tag] = solved_count.get(tag, 0) + 1

    for tag in total_attempts:
        result[tag] = round(
            total_attempts[tag] / solved_count[tag], 2
        )

    return result


def average_topic_rating(submissions):
    total_ratings = {}
    count = {}
    solved = set()
    result = {}

    for submission in submissions:
        if submission.get("verdict") != "OK":
            continue

        problem = submission["problem"]
        problem_id = get_problem_id(problem)

        if problem_id is None or problem_id in solved:
            continue

        rating = problem.get("rating")

        if rating is None:
            continue

        solved.add(problem_id)

        for tag in problem.get("tags", []):
            total_ratings[tag] = total_ratings.get(tag, 0) + rating
            count[tag] = count.get(tag, 0) + 1

    for tag in total_ratings:
        result[tag] = round(total_ratings[tag] / count[tag], 2)

    return result


def identify_weaknesses(
    topic_stats,
    first_attempts,
    avg_attempts,
    avg_ratings,
    user_rating
):
    result = {}

    for tag, stats in topic_stats.items():
        attempted = stats["attempted"]
        success_rate = stats["success_rate"]

        first_rate = first_attempts.get(
            tag, {}
        ).get("success_rate", 0)

        attempts = avg_attempts.get(tag)
        difficulty = avg_ratings.get(tag)

        if attempted < 5:
            result[tag] = {
                "score": None,
                "level": "Insufficient data"
            }
            continue

        weighted_score = (
            0.30 * success_rate
            + 0.30 * first_rate
        )

        total_weight = 0.60

        if attempts is not None and attempts > 0:
            attempt_score = 100 / attempts
            weighted_score += 0.15 * attempt_score
            total_weight += 0.15

        if (
            isinstance(user_rating, (int, float))
            and user_rating > 0
            and difficulty is not None
        ):
            difficulty_score = min(
                difficulty / user_rating * 100, 100
            )

            weighted_score += 0.25 * difficulty_score
            total_weight += 0.25

        score = round(weighted_score / total_weight, 2)

        if score >= 85:
            level = "Strong"
        elif score >= 65:
            level = "Moderate"
        else:
            level = "Weak"

        result[tag] = {
            "score": score,
            "level": level
        }

    return dict(
        sorted(
            result.items(),
            key=lambda x: (
                x[1]["score"] is None,
                x[1]["score"] if x[1]["score"] is not None else 0
            )
        )
    )


def rating_progression(history):
    progression = []

    ordered = sorted(
        history,
        key=lambda contest: contest["ratingUpdateTimeSeconds"]
    )

    for contest in ordered:
        timestamp = contest["ratingUpdateTimeSeconds"]

        date = datetime.fromtimestamp(
            timestamp,
            tz=ZoneInfo("Asia/Kolkata")
        ).strftime("%Y-%m-%d")

        change = contest["newRating"] - contest["oldRating"]

        progression.append({
            "contest_id": contest["contestId"],
            "contest_name": contest["contestName"],
            "date": date,
            "old_rating": contest["oldRating"],
            "new_rating": contest["newRating"],
            "change": change,
            "rank": contest["rank"]
        })

    return progression


def submission_activity(submissions):
    activity = {}

    for submission in submissions:
        timestamp = submission["creationTimeSeconds"]

        date = datetime.fromtimestamp(
            timestamp,
            tz=ZoneInfo("Asia/Kolkata")
        ).strftime("%Y-%m-%d")

        activity[date] = activity.get(date, 0) + 1

    return dict(sorted(activity.items()))


def generate_analytics(submissions, history, user_rating):
    topic_stats = topic_success_rate(submissions)
    first_attempts = first_attempt_success_rate(submissions)
    avg_attempts = average_attempts(submissions)
    avg_ratings = average_topic_rating(submissions)

    weaknesses = identify_weaknesses(
        topic_stats,
        first_attempts,
        avg_attempts,
        avg_ratings,
        user_rating
    )

    return {
        "rating_distribution": rating_distribution(submissions),
        "topic_distribution": topic_distribution(submissions),
        "topic_success_rate": topic_stats,
        "first_attempt_success": first_attempts,
        "average_attempts": avg_attempts,
        "average_topic_rating": avg_ratings,
        "weaknesses": weaknesses,
        "rating_progression": rating_progression(history),
        "submission_activity": submission_activity(submissions)
    }

if __name__ == "__main__":
    from pprint import pprint
    from codeforces import (
        get_user_info,
        get_user_submissions,
        get_user_rating_history
    )

    handle = input("Enter Codeforces handle: ").strip()

    info = get_user_info(handle)

    if "error" in info:
        print(info["error"])
        raise SystemExit

    submissions = get_user_submissions(handle)

    if isinstance(submissions, dict):
        print(submissions["error"])
        raise SystemExit

    history = get_user_rating_history(handle)

    if isinstance(history, dict):
        print(history["error"])
        raise SystemExit

    analytics = generate_analytics(
        submissions,
        history,
        info["rating"]
    )

    for key, value in analytics.items():
        print(f"\n{key.upper()}")
        pprint(value, sort_dicts=False)