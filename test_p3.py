import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database as db


class PhaseThree(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = patch.object(db, "DB_PATH", Path(temp.name) / "test.db")
        path.start()
        self.addCleanup(path.stop)
        db.init_db()
        self.info = dict(handle="Alice", rating="Unrated", rank="Unranked",
                         max_rating="Unrated", max_rank="Unranked")
        db.save_user(self.info)
        self.uid = db.get_user("alice")["id"]
        self.problem = dict(contestId=1876, index="A", name="Helmets", tags=["greedy"])
        db.cache_problems([self.problem])
        self.pid = db.search_problems("1876a")[0]["id"]

    def test_profile(self):
        self.assertIsNone(db.get_user("ALICE")["rating"])
        db.save_user(dict(self.info, handle="alice", rating=1034))
        self.assertEqual(db.get_user("Alice")["id"], self.uid)
        self.assertEqual(db.get_user("Alice")["rating"], 1034)

    def test_cache(self):
        db.change_practice(self.uid, self.pid, "save")
        db.cache_problems([dict(self.problem, rating=1200)])
        db.init_db()
        self.assertEqual(len(db.search_problems("helm")), 1)
        self.assertEqual(db.get_practice_list(self.uid)[0]["rating"], 1200)
        with self.assertRaises(ValueError):
            db.cache_problems([])
        self.assertEqual(len(db.search_problems("")), 1)

    def test_foreign_keys(self):
        with self.assertRaises(sqlite3.IntegrityError):
            db.change_practice(self.uid, 999, "save")

    def test_separate_lists(self):
        db.save_user(dict(self.info, handle="Bob"))
        bob = db.get_user("Bob")["id"]
        for uid in (self.uid, bob, bob):
            db.change_practice(uid, self.pid, "save")
        db.change_practice(self.uid, self.pid, "remove")
        self.assertEqual(len(db.get_practice_list(bob)), 1)
        self.assertEqual(db.get_practice_list(self.uid), [])

    def test_flask(self):
        import app
        client = app.app.test_client()
        with patch.object(app, "get_user_info", return_value=self.info), \
             patch.object(app, "get_user_submissions", return_value=[]), \
             patch.object(app, "get_user_rating_history", return_value=[]):
            page = client.get("/dashboard?handle=Alice")
            self.assertIn(b"/practice/Alice", page.data)
        url = "/practice/Alice"
        self.assertIn(b"Helmets", client.get(url + "?q=1876A").data)
        edit = f"{url}/{self.pid}"
        self.assertEqual(client.post(edit).status_code, 400)
        with client.session_transaction() as session:
            token = session["token"]
        for action, expected in [("save", "Todo"), ("Solved", "Solved"),
                                 ("save", "Solved"), ("Todo", "Todo"), ("remove", None)]:
            response = client.post(edit, data={"action": action, "token": token})
            self.assertEqual(response.status_code, 303)
            rows = db.get_practice_list(self.uid)
            self.assertEqual([r["status"] for r in rows], [expected] if expected else [])


if __name__ == "__main__":
    unittest.main()
