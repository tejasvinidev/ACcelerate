# Regression tests generated with OpenAI ChatGPT during code review.
import unittest
from unittest.mock import patch

import codeforces as cf


class CodeforcesTests(unittest.TestCase):
    def test_incomplete_and_duplicate_ids(self):
        valid = {"verdict": "OK", "problem": {"contestId": 4, "index": "A"}}
        stats = cf.calculate_submission_stats([
            valid, valid, {"verdict": "OK", "problem": {"index": "X"}},
            {"verdict": "OK", "problem": {"contestId": 12}},
            {"verdict": "WRONG_ANSWER"},
        ])
        self.assertEqual(stats["unique_solved"], 1)
        self.assertEqual(stats["accepted_submissions"], 4)
        self.assertEqual(stats["acceptance_rate"], 80)

    @patch("codeforces.requests.get")
    def test_empty_profile(self, get):
        get.return_value.json.return_value = {"status": "OK", "result": []}
        self.assertIn("error", cf.get_user_info("Alice"))

    @patch("codeforces.requests.get")
    def test_unexpected_response(self, get):
        for response in [None, [], {}, {"status": "OK"}, {"status": "FAILED"}]:
            get.return_value.json.return_value = response
            self.assertIn("error", cf.get_user_submissions("Alice"))

    @patch("codeforces.requests.get")
    def test_api_message(self, get):
        get.return_value.json.return_value = {"status": "FAILED", "comment": "Try later"}
        self.assertEqual(cf.get_user_info("Alice"), {"error": "Try later"})

    @patch("codeforces.requests.get")
    def test_empty_history(self, get):
        get.return_value.json.return_value = {"status": "OK", "result": []}
        self.assertEqual(cf.get_user_rating_history("Alice"), [])
