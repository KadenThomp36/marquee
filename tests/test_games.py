"""Games: Riot match parsing, IGDB rows and search ranking, and the play-time arithmetic
behind sessions. Run with:  python3 -m unittest discover tests"""
import json
import os
import sys
import tempfile
import unittest

os.environ.setdefault("MARQUEE_DATA", tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import main  # noqa: E402

ME = "puuid-me"


def lol_match(win=True, end=True, remake=False, queue=420):
    return {"metadata": {"matchId": "NA1_1"},
            "info": {"gameStartTimestamp": 1_763_000_000_000, "gameDuration": 1860 if end else 1_860_000,
                     **({"gameEndTimestamp": 1_763_001_860_000} if end else {}), "queueId": queue,
                     "participants": [{"puuid": "someone-else", "championName": "Zed"},
                                      {"puuid": ME, "championName": "Ahri", "win": win, "kills": 7, "deaths": 2,
                                       "assists": 9, "totalMinionsKilled": 180, "neutralMinionsKilled": 12,
                                       "teamPosition": "MIDDLE", "gameEndedInEarlySurrender": remake}]}}


class RiotParsing(unittest.TestCase):
    def test_lol_reads_the_right_player(self):
        s = main._riot_lol_session(lol_match(), ME)
        self.assertEqual(s["minutes"], 31)
        self.assertEqual(s["meta"]["champion"], "Ahri")
        self.assertEqual((s["meta"]["k"], s["meta"]["d"], s["meta"]["a"]), (7, 2, 9))
        self.assertEqual(s["meta"]["cs"], 192)
        self.assertEqual(s["meta"]["queue"], "Ranked Solo/Duo")
        self.assertTrue(s["meta"]["win"])

    def test_old_matches_reported_milliseconds(self):
        self.assertEqual(main._riot_lol_session(lol_match(end=False), ME)["minutes"], 31)

    def test_not_in_the_match(self):
        self.assertIsNone(main._riot_lol_session(lol_match(), "stranger"))

    def test_tft_counts_time_until_knocked_out(self):
        m = {"metadata": {"match_id": "NA1_T1"},
             "info": {"game_datetime": 1_763_002_400_000, "game_length": 2400.0, "queue_id": 1100,
                      "tft_set_number": 15, "participants": [{"puuid": ME, "placement": 3, "level": 8,
                                                               "time_eliminated": 1800.0}]}}
        s = main._riot_tft_session(m, ME)
        self.assertEqual(s["minutes"], 30)
        self.assertEqual(s["meta"]["placement"], 3)
        self.assertTrue(s["meta"]["win"])             # a top-four finish
        self.assertEqual(s["meta"]["queue"], "Ranked")


class IgdbRows(unittest.TestCase):
    def test_row_flattens_igdb(self):
        r = main.igdb_row({"id": 1942, "name": "The Witcher 3: Wild Hunt", "cover": {"image_id": "co1wyy"},
                           "first_release_date": 1431993600, "game_type": 0, "total_rating": 92.4,
                           "platforms": [{"name": "PC (Microsoft Windows)", "abbreviation": "PC"}],
                           "involved_companies": [{"company": {"name": "CD Projekt RED"}, "developer": True},
                                                  {"company": {"name": "Bandai"}, "publisher": True}]})
        self.assertEqual(r["year"], 2015)
        self.assertEqual(r["developer"], "CD Projekt RED")
        self.assertEqual(r["publisher"], "Bandai")
        self.assertEqual(r["rating"], 9.2)
        self.assertIn("co1wyy", r["cover"])
        self.assertEqual(r["platforms"][0]["abbr"], "PC")

    def test_rank_prefers_the_real_game_over_obscure_matches(self):
        row = lambda title, n, gt=0: {"title": title, "rating_count": n, "game_type": gt, "release_date": "2017-01-01"}
        rows = [row("Zelda: Fan Remake", 3, 0), row("Zelda", 40, 0), row("Zelda DLC Pack", 900, 1)]
        rows.sort(key=lambda r: -main._gm_rank("zelda", r))
        self.assertEqual(rows[0]["title"], "Zelda")


class PlayTime(unittest.TestCase):
    """Sessions add to a game's total and removing one takes it back off."""

    def setUp(self):
        with main.db() as con:
            con.executescript(main.SCHEMA)
            con.execute("DELETE FROM game_states"); con.execute("DELETE FROM game_sessions")
            con.execute("INSERT OR REPLACE INTO games(id,title,ttb_checked,last_refreshed) VALUES(1,'G','x','9999')")
            main._gm_add_state(con, 7, 1, "want")

    def test_bump_and_last_played(self):
        with main.db() as con:
            main._gm_bump(con, 7, 1, 45, "2026-11-01T20:00:00")
            main._gm_bump(con, 7, 1, 30, "2026-10-01T20:00:00")
            r = con.execute("SELECT minutes, last_played_at FROM game_states WHERE user_id=7").fetchone()
        self.assertEqual(r["minutes"], 75)
        self.assertEqual(r["last_played_at"], "2026-11-01T20:00:00")

    def test_last_session_per_game(self):
        with main.db() as con:
            for t, meta in (("2026-11-01T10:00:00", {"note": "old"}), ("2026-11-02T10:00:00", {"note": "new"})):
                con.execute("""INSERT INTO game_sessions(user_id,game_id,started_at,minutes,source,meta)
                    VALUES(7,1,?,10,'manual',?)""", (t, json.dumps(meta)))
            last = main._gm_last_sessions(con, 7, [1])
        self.assertEqual(last[1]["meta"]["note"], "new")


if __name__ == "__main__":
    unittest.main()
