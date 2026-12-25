"""Games: Riot match parsing, IGDB rows and search ranking, and the play-time arithmetic
behind sessions. Run with:  python3 -m unittest discover tests"""
import asyncio
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ["MARQUEE_DATA"] = tempfile.mkdtemp()     # never an inherited one: these tests empty tables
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

    def rank(self, title, n, gt=0, released="2017-01-01"):
        return main._gm_rank("zelda", {"title": title, "rating_count": n, "game_type": gt, "release_date": released})

    def test_rank_prefers_the_real_game_over_obscure_matches(self):
        self.assertGreater(self.rank("Zelda", 40), self.rank("Zelda: Fan Remake", 3))
        self.assertGreater(self.rank("Zelda", 40), self.rank("Zelda DLC Pack", 900, 1))

    def test_rank_puts_a_game_before_its_better_known_dlc(self):
        self.assertGreater(self.rank("Zelda", 40), self.rank("Zelda", 100, 1))

    def test_rank_puts_an_upcoming_game_before_its_equal(self):
        self.assertGreater(self.rank("Zelda", 40, released="9999-01-01"), self.rank("Zelda", 40))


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


def _fresh_db():
    with mock.patch.object(main.threading, "Thread"):     # the real migrations, without the background loops
        main.startup()
    with main.db() as con:
        for t in ("game_states", "game_sessions", "game_accounts", "steam_playtime", "game_external", "users", "settings"):
            con.execute(f"DELETE FROM {t}")
        con.execute("""INSERT INTO users(id,username,pass,features) VALUES(7,'t','x','{"games": true}')""")
        con.execute("INSERT INTO games(id,title,ttb_checked,last_refreshed) VALUES(115,'League','x','9999') ON CONFLICT DO NOTHING")
        con.execute("INSERT OR REPLACE INTO game_external(source,ext,game_id) VALUES('riot','lol',115)")


def _match(mid, days_ago, win=True):
    m = lol_match(win=win)
    start = int((main.datetime.now() - main.timedelta(days=days_ago)).timestamp() * 1000)
    m["metadata"]["matchId"] = mid
    m["info"].update(gameStartTimestamp=start, gameEndTimestamp=start + 1_860_000)
    return m


class LeagueSittings(unittest.TestCase):
    def setUp(self):
        _fresh_db()

    def add(self, start, minutes, *, hidden=False, product="lol", user=7, missing_end=False):
        end = main.datetime.fromisoformat(start) + main.timedelta(minutes=minutes)
        with main.db() as con:
            con.execute("""INSERT INTO game_sessions(user_id,game_id,started_at,ended_at,minutes,source,meta)
                VALUES(?,115,?,?,?,'riot',?)""", (user, start, None if missing_end else end.isoformat(),
                minutes, json.dumps({"product": product, "hidden": hidden})))

    def history(self, before=None):
        with main.db() as con:
            return main._league_history(con, 7, 115, before)

    def test_short_queues_and_two_hour_break(self):
        self.add("2026-11-20T16:00:00", 90)
        self.add("2026-11-20T17:40:00", 80)
        self.add("2026-11-20T21:00:00", 55)
        self.add("2026-11-20T22:10:00", 50)
        result = self.history()
        self.assertEqual((result["count"], result["minutes"]), (2, 300))
        self.assertEqual([(g["minutes"], g["active_minutes"]) for g in result["groups"]],
                         [(120, 105), (180, 170)])

    def test_midnight_threshold_and_overlapping_estimate(self):
        self.add("2026-11-20T23:30:00", 40)
        self.add("2026-11-21T00:05:00", 18, hidden=True, missing_end=True)
        self.add("2026-11-21T01:07:00", 10)
        self.add("2026-11-21T02:02:00", 20)
        self.add("2026-11-21T01:35:00", 25, product="tft")
        self.add("2026-11-21T01:36:00", 25, user=99)
        recent, earlier = self.history()["groups"]
        self.assertEqual(len(recent["matches"]), 1)
        self.assertFalse(recent["estimated"])
        self.assertTrue(earlier["estimated"])
        self.assertEqual((earlier["minutes"], earlier["active_minutes"]), (107, 63))
        self.assertEqual(len(earlier["matches"]), 3)

    def test_pages_keep_whole_sessions_beyond_raw_match_limit(self):
        start = main.datetime(2026, 11, 1, 8)
        for day in range(8):
            self.add((start + main.timedelta(days=day)).isoformat(), 30)
        for i in range(42):
            self.add((start + main.timedelta(days=8, minutes=8*i)).isoformat(), 5)
        first = self.history()
        self.assertEqual(len(first["groups"][0]["matches"]), 42)
        older = self.history(first["next"])
        groups = first["groups"] + older["groups"]
        self.assertEqual(len({g["started_at"] for g in groups}), 9)
        self.assertEqual(sum(len(g["matches"]) for g in groups), 50)
        self.assertIsNone(older["next"])


class RiotHistory(unittest.TestCase):
    """Old matches fill in the record without claiming the game is being played."""

    def setUp(self):
        _fresh_db()

    def state(self):
        with main.db() as con:
            return con.execute("SELECT state, minutes, started_at FROM game_states WHERE user_id=7 AND game_id=115").fetchone()

    def store(self, mid, days):
        return main._riot_store(7, "lol", mid, main._riot_lol_session(_match(mid, days), ME))

    def test_old_match_lands_on_played_then_a_new_one_promotes(self):
        self.assertTrue(self.store("NA1_old", 400))
        self.assertEqual(self.state()["state"], "played")
        self.assertTrue(self.store("NA1_new", 1))
        self.assertEqual(self.state()["state"], "playing")
        self.assertEqual(self.state()["minutes"], 62)

    def test_history_never_demotes_or_double_counts(self):
        self.store("NA1_new", 1)
        self.store("NA1_old", 400)
        self.assertFalse(self.store("NA1_old", 400))
        st = self.state()
        self.assertEqual((st["state"], st["minutes"]), ("playing", 62))
        self.assertLess(st["started_at"], (main.datetime.now() - main.timedelta(days=300)).isoformat())

    def _sync_with(self, fake, run=main.riot_sync_account):
        with main.db() as con:
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('riot_api_key','k')")
            con.execute("""INSERT OR REPLACE INTO game_accounts(user_id,provider,account_id,display,region,key_fp)
                VALUES(7,'riot',?,'Me#NA1','americas',?)""", (ME, main._key_fp("k")))
        orig = main.riot_get
        main.riot_get = fake
        try:
            return run(7)
        finally:
            main.riot_get = orig

    def test_a_league_only_key_still_syncs_league(self):
        def fake(path, region="americas", params=None, key=None):
            if "/tft/" in path:
                raise main.RiotForbidden(main.RIOT_REFUSED)
            return ["NA1_x"] if path.endswith("/ids") else _match("NA1_x", 1)
        r = self._sync_with(fake)
        self.assertIsNone(r["error"])
        self.assertEqual(r["added"], 1)
        with main.db() as con:
            cur = json.loads(con.execute("SELECT cursor FROM game_accounts WHERE user_id=7").fetchone()[0])
        self.assertEqual(cur["no_access"], ["tft"])

    def test_refused_everywhere_is_an_error(self):
        def fake(path, region="americas", params=None, key=None):
            raise main.RiotForbidden(main.RIOT_REFUSED)
        self.assertEqual(self._sync_with(fake)["error"], main.RIOT_REFUSED)

    def test_walks_pages_until_the_list_runs_out(self):
        all_ids = [f"NA1_{i}" for i in range(250)]          # newest first, as Riot lists them
        calls = []

        def fake(path, region="americas", params=None, key=None):
            calls.append((path, params))
            if path.endswith("/ids"):
                if "/tft/" in path:
                    return []
                st = params["start"]
                return all_ids[st:st + params["count"]]
            mid = path.rsplit("/", 1)[1]
            return _match(mid, 2 + all_ids.index(mid))

        self.assertTrue(self._sync_with(fake, main.riot_history_account))
        with main.db() as con:
            n = con.execute("SELECT COUNT(*) FROM game_sessions WHERE user_id=7").fetchone()[0]
            h = json.loads(con.execute("SELECT history FROM game_accounts WHERE user_id=7").fetchone()[0])
        self.assertEqual(n, 250)
        self.assertTrue(h["done"])
        self.assertEqual(h["lol"]["start"], 250)
        self.assertEqual(self.state()["state"], "playing")     # its newest match was two days ago
        self.assertFalse(main.riot_history_account(7))         # finished: nothing more to do


class RiotHiddenGames(unittest.TestCase):
    """ARAM: Mayhem isn't in the match list; champion mastery's last-played stamps fill the gap."""

    def setUp(self):
        _fresh_db()
        with main.db() as con:
            con.execute("INSERT INTO settings(key,value) VALUES('riot_api_key','k')")
            con.execute("""INSERT INTO game_accounts(user_id,provider,account_id,display,region,key_fp)
                VALUES(7,'riot',?,'Me#NA1','americas',?)""", (ME, main._key_fp("k")))
        self.visible = _match("NA1_x", 5)
        ms = lambda days: int((main.time.time() - days * 86400) * 1000)
        self.mastery = [{"championId": 1, "lastPlayTime": self.visible["info"]["gameEndTimestamp"]},  # the listed game
                        {"championId": 2, "lastPlayTime": ms(2)},       # a Mayhem game
                        {"championId": 3, "lastPlayTime": ms(0.003)},   # just ended: the list may not have it yet
                        {"championId": 4, "lastPlayTime": ms(900)}]     # older than the match list reaches
        self.regions = []
        self.saved = (main.riot_get, main.riot_champions)
        main.riot_champions = lambda: {1: "Annie", 2: "Olaf", 3: "Garen", 4: "Jinx"}

        def fake(path, region="americas", params=None, key=None):
            if "champion-mastery" in path:
                self.regions.append(region)
                return self.mastery
            if "/tft/" in path:
                raise main.RiotForbidden(main.RIOT_REFUSED)
            return ["NA1_x"] if path.endswith("/ids") else self.visible
        main.riot_get = fake

    def tearDown(self):
        main.riot_get, main.riot_champions = self.saved

    def sessions(self):
        with main.db() as con:
            return [json.loads(r[0]) for r in con.execute("SELECT meta FROM game_sessions WHERE user_id=7 ORDER BY started_at")]

    def test_unlisted_games_are_logged_once(self):
        r = main.riot_sync_account(7)
        self.assertIsNone(r["error"])
        metas = self.sessions()
        self.assertEqual([(m["champion"], bool(m.get("hidden"))) for m in metas], [("Ahri", False), ("Olaf", True)])
        self.assertEqual(self.regions, ["na1"])
        # the fresh Garen game is looked at again later; a repeat sync adds nothing new
        self.assertEqual(main.riot_sync_account(7)["added"], 0)
        self.mastery[2]["lastPlayTime"] -= 3600 * 1000
        self.mastery[3]["lastPlayTime"] = int((main.time.time() - 3600) * 1000)   # Jinx again, an hour ago
        main.riot_sync_account(7)
        self.assertEqual(sorted(m["champion"] for m in self.sessions() if m.get("hidden")), ["Garen", "Jinx", "Olaf"])

    def test_summary_keeps_hidden_games_out_of_the_win_rate(self):
        main.riot_sync_account(7)
        with main.db() as con:
            L = main._gm_riot_summary(con, 7, 115)["lol"]
        self.assertEqual((L["games"], L["hidden"], L["wins"]), (1, 1, 1))
        self.assertIn(("ARAM: Mayhem", 1), L["queues"])


class SteamImport(unittest.TestCase):
    def setUp(self):
        _fresh_db()
        with main.db() as con:
            for gid in (1, 2, 3):
                con.execute("INSERT OR REPLACE INTO games(id,title,ttb_checked,last_refreshed) VALUES(?,?, 'x','9999')", (gid, f"G{gid}"))
            con.execute("INSERT INTO game_accounts(user_id,provider,account_id,display) VALUES(7,'steam','765','me')")
        now = main.time.time()
        self.owned = [{"appid": 10, "name": "Old favourite", "playtime_forever": 6000, "rtime_last_played": int(now - 400 * 86400)},
                      {"appid": 20, "name": "Current", "playtime_forever": 300, "rtime_last_played": int(now - 86400)},
                      {"appid": 30, "name": "Tried once", "playtime_forever": 12, "rtime_last_played": int(now - 90 * 86400)}]
        self.saved = (main.steam_owned, main.steam_game_id, main.steam_prefetch)
        main.steam_owned = lambda sid: self.owned
        main.steam_game_id = lambda con, appid, name: {10: 1, 20: 2, 30: 3}[appid]
        main.steam_prefetch = lambda apps: True

    def tearDown(self):
        main.steam_owned, main.steam_game_id, main.steam_prefetch = self.saved

    def states(self):
        with main.db() as con:
            return {r["game_id"]: (r["state"], r["minutes"]) for r in con.execute("SELECT * FROM game_states WHERE user_id=7")}

    def test_first_sync_imports_lifetime_hours(self):
        r = main.steam_sync_account(7)
        self.assertEqual(r["imported"], 2)
        self.assertEqual(self.states(), {1: ("played", 6000), 2: ("playing", 300)})
        with main.db() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM game_sessions").fetchone()[0], 0)

    def test_later_play_becomes_a_session_and_wakes_an_old_game(self):
        main.steam_sync_account(7)
        self.owned[0] = {**self.owned[0], "playtime_forever": 6090, "rtime_last_played": int(main.time.time())}
        main.steam_sync_account(7)
        self.assertEqual(self.states()[1], ("playing", 6090))
        with main.db() as con:
            self.assertEqual(con.execute("SELECT minutes FROM game_sessions WHERE game_id=1").fetchone()[0], 90)

    def test_one_sitting_over_two_polls_is_one_session(self):
        main.steam_sync_account(7)
        now = int(main.time.time())
        for total, ended in ((6090, now - 1200), (6110, now)):
            self.owned[0] = {**self.owned[0], "playtime_forever": total, "rtime_last_played": ended}
            main.steam_sync_account(7)
        with main.db() as con:
            rows = [tuple(r) for r in con.execute("SELECT source, minutes, ended_at FROM game_sessions WHERE game_id=1")]
        self.assertEqual(rows, [("steam", 110, main.datetime.fromtimestamp(now).isoformat(timespec="seconds"))])
        self.assertEqual(self.states()[1], ("playing", 6110))

    def test_import_waits_for_igdb(self):
        main.steam_prefetch = lambda apps: False
        main.steam_sync_account(7)
        with main.db() as con:
            h = json.loads(con.execute("SELECT history FROM game_accounts WHERE user_id=7").fetchone()[0])
        self.assertFalse(h["done"])


class ShelfRoutes(unittest.TestCase):
    def setUp(self):
        _fresh_db()

    def test_this_week_is_the_last_bar_of_the_chart(self):
        monday = main.date(2026, 11, 16)
        with main.db() as con:
            for d in range(7):
                con.execute("INSERT INTO game_sessions(user_id,game_id,started_at,minutes,source) VALUES(7,115,?,10,'manual')",
                            (f"{monday + main.timedelta(days=d)}T09:00:00",))
        for d in range(7):
            with mock.patch.object(main, "date", mock.Mock(wraps=main.date)) as clock:
                clock.today.return_value = monday + main.timedelta(days=d)
                stats = main.games_stats({"id": 7})
            self.assertEqual(len(stats["weeks"]), 26)
            self.assertEqual(stats["weeks"][-1], {"start": "2026-11-16", "minutes": 70})
            self.assertEqual(stats["totals"]["minutes_26w"], 70)

    def undo(self, **snapshot):
        request = mock.Mock(json=mock.AsyncMock(return_value={"state": "playing", **snapshot}))
        asyncio.run(main.game_restore(115, request, {"id": 7}))
        with main.db() as con:
            return tuple(con.execute("SELECT minutes, platform FROM game_states WHERE user_id=7 AND game_id=115").fetchone())

    def test_undo_checks_what_it_puts_back(self):
        self.assertEqual(self.undo(minutes=90, platform="PC"), (90, "PC"))
        self.assertEqual(self.undo(minutes=-5, platform="  " + "x" * 50), (0, "x" * 40))
        self.assertEqual(self.undo(minutes=None, platform=None), (0, None))
        with self.assertRaises(main.HTTPException) as caught:
            self.undo(minutes="abc")
        self.assertEqual(caught.exception.status_code, 400)


class ConsolePlaytime(unittest.TestCase):
    """PlayStation / Nintendo lifetime totals: imported once, then growth becomes sessions."""

    def setUp(self):
        _fresh_db()
        with main.db() as con:
            con.execute("DELETE FROM game_playtime")
            for gid in (1, 2):
                con.execute("INSERT OR REPLACE INTO games(id,title,ttb_checked,last_refreshed) VALUES(?,?,'x','9999')", (gid, f"G{gid}"))
        self.saved = main._gm_match_name
        main._gm_match_name = lambda con, source, ext, name, platform=None: ({"A": 1, "B": 2}.get(ext), True)

    def tearDown(self):
        main._gm_match_name = self.saved

    def row(self, ext, total, days_ago, name="Some Game"):
        last = (main.datetime.now() - main.timedelta(days=days_ago)).isoformat(timespec="seconds")
        return {"ext": ext, "name": name, "total": total, "first": "2020-01-01T10:00:00", "last": last, "platform": "PS5"}

    def state(self, gid):
        with main.db() as con:
            return con.execute("SELECT state, minutes, started_at FROM game_states WHERE user_id=7 AND game_id=?", (gid,)).fetchone()

    def test_import_then_session(self):
        self.assertEqual(main._playtime_sync(7, "psn", [self.row("A", 600, 200), self.row("B", 90, 2)], True), (0, 2, True))
        self.assertEqual(tuple(self.state(1))[:2], ("played", 600))
        self.assertEqual(self.state(1)["started_at"], "2020-01-01T10:00:00")
        self.assertEqual(self.state(2)["state"], "playing")
        self.assertEqual(main._playtime_sync(7, "psn", [self.row("A", 645, 0), self.row("B", 90, 2)], False), (1, 0, True))
        self.assertEqual(tuple(self.state(1))[:2], ("playing", 645))
        with main.db() as con:
            self.assertEqual(con.execute("SELECT minutes FROM game_sessions WHERE game_id=1").fetchone()[0], 45)

    def test_same_game_on_two_platforms_sums(self):
        with main.db() as con:
            main._gm_add_state(con, 7, 1, "played")
            con.execute("UPDATE game_states SET minutes=300 WHERE user_id=7 AND game_id=1")
        main._playtime_sync(7, "nintendo", [self.row("A", 120, 300)], True)
        self.assertEqual(self.state(1)["minutes"], 420)

    def test_seeded_totals_are_not_imported_again(self):
        with main.db() as con:
            con.execute("""INSERT INTO game_playtime(user_id,source,ext,minutes,game_id) VALUES(7,'psn','A',600,1)""")
            main._gm_add_state(con, 7, 1, "played")
            con.execute("UPDATE game_states SET minutes=600 WHERE user_id=7 AND game_id=1")
        self.assertEqual(main._playtime_sync(7, "psn", [self.row("A", 630, 0)], True), (1, 0, True))
        self.assertEqual(self.state(1)["minutes"], 630)

    def poll(self, rows, igdb):
        """One account sync against a faked PlayStation and IGDB; its saved import state."""
        main._gm_match_name = self.saved
        with mock.patch.multiple(main, _psn_access=mock.DEFAULT, psn_titles=lambda tok: rows, igdb=igdb):
            self.assertIsNone(main.playtime_sync_account(7, "psn")["error"])
        with main.db() as con:
            return json.loads(con.execute("SELECT history FROM game_accounts WHERE user_id=7").fetchone()[0])

    def test_lifetime_totals_wait_for_igdb(self):
        with main.db() as con:
            con.execute("INSERT INTO game_accounts(user_id,provider,account_id) VALUES(7,'psn','me')")
        rows = [self.row("A", 600, 200, "Bloodborne")]
        found = [{"id": 1, "name": "Bloodborne"}]
        answers = lambda *got: mock.Mock(side_effect=got)
        self.assertFalse(self.poll(rows, answers(None, None))["done"])
        # an answer to only one of the two searches isn't a miss
        self.assertFalse(self.poll(rows, answers([], None))["done"])
        self.assertIsNone(self.state(1))
        h = self.poll(rows, answers(found))
        self.assertEqual((h["done"], h["games"]), (True, 1))
        self.assertEqual(self.state(1)["minutes"], 600)

    def test_growth_waits_for_igdb(self):
        with main.db() as con:
            con.execute("INSERT INTO game_playtime(user_id,source,ext,minutes) VALUES(7,'psn','A',600)")
        rows, matched = [self.row("A", 645, 0)], main._gm_match_name
        main._gm_match_name = lambda *a: (None, False)
        self.assertEqual(main._playtime_sync(7, "psn", rows, False), (0, 0, False))
        main._gm_match_name = matched
        self.assertEqual(main._playtime_sync(7, "psn", rows, False), (1, 0, True))
        self.assertEqual(self.state(1)["minutes"], 45)

    def test_apps_and_demos_stay_off_the_shelf(self):
        main._playtime_sync(7, "nintendo", [self.row("A", 90, 3, "YouTube"),
                                            self.row("B", 40, 3, "Kirby and the Forgotten Land (Demo Version)")], True)
        self.assertIsNone(self.state(1)); self.assertIsNone(self.state(2))

    def test_title_cleanup_and_durations(self):
        self.assertEqual(main._gm_clean_title("It Takes Two  PS4™ & PS5™"), "It Takes Two")
        self.assertEqual(main._gm_clean_title("Hades II – Nintendo Switch 2 Edition"), "Hades II")
        self.assertEqual(main._gm_clean_title("Grand Theft Auto V (PlayStation®5)"), "Grand Theft Auto V")
        self.assertEqual(main._iso_minutes("PT228H56M33S"), 228 * 60 + 56)
        self.assertEqual(main._iso_minutes("PT45M"), 45)


if __name__ == "__main__":
    unittest.main()
