# ACcelerate

**Smarter practice. Faster progress.**

**Video demo** — TODO: Add the public or unlisted video URL before submission.

## Description

ACcelerate is a Flask application that helps Codeforces users decide what to practise next. Enter a public handle to see your contest history, explore your performance by topic and get up to five unsolved problems for your next session. Each recommendation includes a link to Codeforces and an explanation of why it was selected.

The project grew out of a question that comes up after a contest. Should I try harder problems in familiar topics, or spend time on topics I rarely touch? ACcelerate makes room for both. It uses the problems you have attempted, the difficulty of the ones you have solved and the number of attempts you needed to build a practice list.

## Run locally on macOS

Use Python 3.12 and run these commands from the directory containing `app.py`. Skip the first command if you already have a virtual environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python refresh.py
python -m flask --app app run --port 5001
```

Open [ACcelerate locally](http://127.0.0.1:5001) and try the example handle `laviedevini`. The app uses public [Codeforces API](https://codeforces.com/apiHelp) endpoints. Profile lookups and cache refreshes require internet access.

The refresh command creates the SQLite tables and loads the problem catalogue into `accelerate.db`. Run it again to pick up new problems or updated ratings. The database is excluded from Git, so a fresh clone needs this step before recommendations and problem search can return results.

## Using the dashboard

The summary separates accepted submissions from unique problems solved. For example, two accepted submissions to the same problem increase the accepted count by two and the unique count by one. A contest ID and problem index together identify a problem, which keeps problem A from one contest separate from problem A in another.

Use the rating chart slider to inspect an individual contest. The activity calendar shows the last 28 days in Indian Standard Time. Select a day for its submission count or expand the full history to inspect older dates.

Open **Why this problem?** to see the score and matching topics. **Solve** opens Codeforces and **Save** adds the problem to the local practice list. You can search the cache by name or ID, mark problems solved, reopen them or remove them. These status changes are manual. They have no effect on your Codeforces account.

## How recommendations work

A topic needs at least five distinct attempted problems before it receives a score. A single successful attempt would otherwise make an unfamiliar topic look like a strength. The score combines four signals.

| Signal | Weight |
|---|---:|
| Percentage of attempted problems eventually solved | 30% |
| Percentage solved on the first attempt | 30% |
| Inverse of the average attempts needed to solve a problem | 15% |
| Average solved difficulty relative to the user's rating, capped at 100% | 25% |

The algorithm rescales the weights when a signal is unavailable. Scores of 85 or more are strong, scores from 65 to below 85 are moderate, and lower scores are weak. The three lowest scored eligible topics receive practice priority. A topic can therefore receive priority even if every scored topic is strong.

For a user rated **1034**, the target session is two problems rated **1000**, two rated **1100** and one rated **1200**. The starting difficulty rounds down to the nearest hundred, with a minimum of 800. Unrated users also start at 800.

The selector excludes previously solved problems and the `*special` tag. A priority topic adds 40 points and an under-practised topic adds 30. The difficulty adds 20 points for practice, 25 for improvement or 15 for a challenge. For example, an 1100-rated problem tagged with a priority topic and an under-practised topic scores **95**.

During selection, each tag shared with earlier picks costs 10 points. This encourages variety while keeping the original score visible for explanation. If a difficulty band runs short, the selector fills open slots from the remaining candidates without repeating a problem.

## Project structure

| File | Responsibility |
|---|---|
| `app.py` | Connects the Flask routes, API calls, database operations and Jinja templates. Checks a session token on practice-list edits. |
| `codeforces.py` | Fetches user profiles, submissions, rating history and the problem set. Calculates summary statistics and handles API failures. |
| `analytics.py` | Groups attempts by problem, computes topic scores and builds chart data. |
| `recommendations.py` | Chooses target ratings, filters cached problems, scores candidates and selects a varied session. |
| `schema.sql` | Defines users, problems and practice-list entries, including foreign keys and uniqueness constraints. |
| `database.py` | Manages SQLite connections, cached problems, user records, search and practice-list updates. |
| `refresh.py` | Downloads and updates the local problem catalogue. |
| `templates/base.html` | Provides the shared page structure, fonts and navigation. |
| `templates/index.html` | Renders the handle form and lookup errors. |
| `templates/dashboard.html` | Displays statistics and recommendations and passes chart data to JavaScript as JSON. |
| `templates/practice.html` | Renders saved problems, search results and edit forms. |
| `static/css/` | `style.css` defines the shared theme and home page. `dashboard.css` styles the analytics and shared controls. `practice.css` lays out the list and search results. |
| `static/js/` | `activity.js` draws the decorative home-page pattern. `lookup.js` manages loading feedback. `dashboard.js` renders interactive charts. `practice.js` filters saved problems and paginates search results. |
| `requirements.txt` | Pins the Python dependencies. |
| `test_p3.py` | Tests database constraints, separate lists, cache updates and Flask form actions. |
| `test_codeforces.py` | Tests malformed API responses, missing identifiers, duplicate submissions and empty histories. |

## Design decisions and limits

SQLite keeps setup small and lets saved problems persist across restarts. Refreshing the catalogue separately avoids downloading thousands of problems every time someone opens a dashboard. The trade-off is that the cache can become outdated. Search shows up to 30 matches at a time, so a more specific search can help.

This version is intended for local use. A handle selects a practice list, and the app does not verify ownership of that handle. Anyone with access to the running app can edit a list. A shared deployment would need authentication and checks on who can modify each list.

## Tests

With the virtual environment active, run the ten automated tests from the project root.

```bash
python -m unittest -v test_p3 test_codeforces
```

The tests use temporary databases and simulated API responses. To check live integration, look up a rated handle, save one recommendation and reload the practice list to confirm it persists.
