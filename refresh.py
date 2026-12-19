from codeforces import get_problem_set
from database import cache_problems, init_db

if __name__ == "__main__":
    init_db()
    problems = get_problem_set()

    if isinstance(problems, dict):
        raise SystemExit(problems["error"])

    print(f"Processed {cache_problems(problems)} problems.")