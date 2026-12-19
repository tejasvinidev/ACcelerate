from database import get_cached_problems


def get_solved_problems(submissions):
    solved = set()

    for submission in submissions:
        if submission.get("verdict") != "OK":
            continue

        problem = submission["problem"]

        contest_id = problem.get("contestId")
        index = problem.get("index")

        if contest_id is None or not index:
            continue

        solved.add((contest_id, index))

    return solved


def get_priority_topics(weaknesses):
    available = {}

    for tag, data in weaknesses.items():
        if data["score"] is not None and tag != "*special":
            available[tag] = data["score"]

    sorted_topics = sorted(
        available.items(),
        key=lambda x: x[1]
    )

    return [tag for tag, score in sorted_topics[:3]]


def get_underpractised_topics(topic_stats):
    topics = []

    for tag, stats in topic_stats.items():
        if stats["attempted"] < 5 and tag != "*special":
            topics.append(tag)

    return topics


def get_target_ratings(user_rating):
    if not isinstance(user_rating, int):
        user_rating = 800

    base_rating = (user_rating // 100) * 100

    base_rating = max(800, base_rating)

    return {
        "practice": base_rating,
        "improvement": base_rating + 100,
        "challenge": base_rating + 200
    }


def get_candidate_problems(solved, ratings):
    problems = get_cached_problems(
        ratings["practice"],
        ratings["challenge"]
    )

    candidates = []

    for problem in problems:
        problem_id = (
            problem["contest_id"],
            problem["index"]
        )

        if problem_id in solved:
            continue

        if "*special" in problem["tags"]:
            continue

        candidates.append(problem)

    return candidates


def score_problem(problem, priority, underpractised, ratings):
    score = 0
    reasons = []

    tags = set(problem["tags"])

    priority_matches = tags.intersection(priority)
    new_matches = tags.intersection(underpractised)

    if priority_matches:
        score += 40

        matched = ", ".join(sorted(priority_matches))

        reasons.append(
            f"Practise priority topics: {matched}"
        )

    if new_matches:
        score += 30

        matched = ", ".join(sorted(new_matches))

        reasons.append(
            f"Explore under-practised topics: {matched}"
        )

    if problem["rating"] == ratings["improvement"]:
        score += 25
        reasons.append("Suitable for skill improvement")

    elif problem["rating"] == ratings["practice"]:
        score += 20
        reasons.append("Suitable for regular practice")

    elif problem["rating"] == ratings["challenge"]:
        score += 15
        reasons.append("A challenging problem for your level")

    return {
        "score": score,
        "reasons": reasons
    }


def select_recommendations(scored_problems, ratings):
    selected = []
    used_ids = set()
    used_tags = set()

    targets = [
        ratings["practice"],
        ratings["practice"],
        ratings["improvement"],
        ratings["improvement"],
        ratings["challenge"]
    ]

    for target in targets:
        best_problem = None
        best_score = float("-inf")

        for problem in scored_problems:
            problem_id = (
                problem["contest_id"],
                problem["index"]
            )

            if problem_id in used_ids:
                continue

            if problem["rating"] != target:
                continue

            tags = set(problem["tags"])
            repeated_tags = tags.intersection(used_tags)

            adjusted_score = (
                problem["score"] - 10 * len(repeated_tags)
            )

            if adjusted_score > best_score:
                best_score = adjusted_score
                best_problem = problem

        if best_problem is not None:
            selected.append(best_problem)

            used_ids.add((
                best_problem["contest_id"],
                best_problem["index"]
            ))

            used_tags.update(best_problem["tags"])

    # Fallback runs AFTER the target loop
    if len(selected) < 5:
        remaining = sorted(
            scored_problems,
            key=lambda x: x["score"],
            reverse=True
        )

        for problem in remaining:
            if len(selected) >= 5:
                break

            problem_id = (
                problem["contest_id"],
                problem["index"]
            )

            if problem_id in used_ids:
                continue

            selected.append(problem)
            used_ids.add(problem_id)

    return selected


def generate_recommendations(submissions, analytics, user_rating):
    solved = get_solved_problems(submissions)

    priority = get_priority_topics(
        analytics["weaknesses"]
    )

    underpractised = get_underpractised_topics(
        analytics["topic_success_rate"]
    )

    ratings = get_target_ratings(user_rating)

    candidates = get_candidate_problems(
        solved,
        ratings
    )

    scored_problems = []

    for problem in candidates:
        evaluation = score_problem(
            problem,
            priority,
            underpractised,
            ratings
        )

        scored_problems.append({
            **problem,
            "score": evaluation["score"],
            "reasons": evaluation["reasons"]
        })

    recommendations = select_recommendations(
        scored_problems,
        ratings
    )

    return recommendations


if __name__ == "__main__":
    from codeforces import get_user_info, get_user_submissions
    from analytics import generate_analytics

    handle = input("Enter Codeforces handle: ").strip()

    info = get_user_info(handle)

    if "error" in info:
        print(info["error"])
        raise SystemExit

    submissions = get_user_submissions(handle)

    if isinstance(submissions, dict):
        print(submissions["error"])
        raise SystemExit

    analytics = generate_analytics(
        submissions,
        [],
        info["rating"]
    )

    recommendations = generate_recommendations(
        submissions,
        analytics,
        info["rating"]
    )

    print("\nPERSONALISED RECOMMENDATIONS\n")

    if not recommendations:
        print("No eligible problems found.")

    for i, problem in enumerate(recommendations, start=1):
        print(f"Problem {i}: {problem['name']}")
        print(f"Rating: {problem['rating']}")
        print(f"Tags: {', '.join(problem['tags'])}")
        print(f"Score: {problem['score']}")

        print("Recommended because:")

        for reason in problem["reasons"]:
            print(f"  - {reason}")

        url = (
            "https://codeforces.com/problemset/problem/"
            f"{problem['contest_id']}/{problem['index']}"
        )

        print(f"Link: {url}")
        print()