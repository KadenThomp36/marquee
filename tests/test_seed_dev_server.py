"""The iOS development fixtures: seeding the same database twice changes nothing.
Run with:  python3 -m unittest discover tests"""
import os
import random
import sys
import tempfile
import unittest
from unittest import mock

os.environ["MARQUEE_DATA"] = tempfile.mkdtemp()
ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path[:0] = [ROOT, os.path.join(ROOT, "ios", "Tools")]
import main  # noqa: E402

try:
    import seed_dev_server
except ImportError:   # the script's placeholder art needs pillow, which the server doesn't
    seed_dev_server = None


@unittest.skipUnless(seed_dev_server, "needs pillow")
class Reseeding(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patch = mock.patch.multiple(main, DATA=tmp.name, DB_PATH=os.path.join(tmp.name, "marquee.db"))
        patch.start()
        self.addCleanup(patch.stop)
        with mock.patch.object(main.threading, "Thread"):
            main.startup()
        with main.db() as con:
            con.execute("INSERT INTO users(id,username,pass,is_admin,created_at) VALUES(1,'ann','x',1,'2026-01-01')")

    def seed(self):
        with mock.patch.object(seed_dev_server, "art", return_value="art.png"):
            return seed_dev_server.seed(main.DB_PATH, "", "", random.Random(1))

    def test_a_second_run_adds_nothing(self):
        first = self.seed()
        self.assertEqual(self.seed(), first)

    def test_a_second_run_keeps_the_reply_on_its_review(self):
        self.seed()
        self.seed()
        with main.db() as con:
            replies = con.execute("""SELECT r.item_type FROM review_replies rr
                LEFT JOIN reviews r ON r.id=rr.review_id""").fetchall()
        self.assertEqual([r["item_type"] for r in replies], ["show"])

    def test_a_second_run_leaves_other_lists_alone(self):
        self.seed()
        with main.db() as con:
            con.execute("INSERT INTO lists(id,user_id,name) VALUES(99,1,'Mine')")
            con.execute("INSERT INTO list_items(list_id,item_type,item_id) VALUES(99,'show',900000)")
        self.seed()
        with main.db() as con:
            self.assertEqual(con.execute("""SELECT COUNT(*) c FROM lists l
                JOIN list_items li ON li.list_id=l.id WHERE l.name='Mine'""").fetchone()["c"], 1)


if __name__ == "__main__":
    unittest.main()
