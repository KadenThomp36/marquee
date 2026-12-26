"""What happens when another service is down, two things land at once, or a client sends
nonsense: nothing is lost, nobody else waits, and the answer says what went wrong.
Run with:  python3 -m unittest discover tests"""
import io
import json
import os
import sqlite3
import sys
import time
import unittest
import zipfile
from datetime import datetime, timedelta
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from test_requests_and_caches import Database, main  # noqa: E402  (sets MARQUEE_DATA first)
import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

DOWN = httpx.ConnectError("down")


def day(n):
    return (datetime.now() + timedelta(days=n)).date().isoformat()


class Server(Database):
    def setUp(self):
        super().setUp()
        for cache in (main._read_cache, main._episodes_tried, main._toc_tried, main._login_fails):
            cache.clear()
            self.addCleanup(cache.clear)
        main._tmdb_breaker["down_until"] = 0.0

    def settings(self, **kv):
        for k, v in kv.items():
            self.sql("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", k, v)

    def one(self, query, *args):
        return tuple(self.sql(query, *args)[0])

    def patch(self, name, value, target=main):
        p = mock.patch.object(target, name, value)
        p.start()
        self.addCleanup(p.stop)

    def show(self, sid=7, episodes=((1, 1), (1, 2)), status="Ended", air="2020-01-01"):
        self.sql("INSERT INTO shows(id,title,status,details) VALUES(?,'Lost',?,'{\"n_episodes\": 2}')", sid, status)
        for s, n in episodes:
            self.sql("INSERT INTO episodes(show_id,season,number,title,air_date,source) VALUES(?,?,?,'E',?,'tmdb')",
                     sid, s, n, air)

    def write_lock_is_free(self):
        con = sqlite3.connect(main.DB_PATH, timeout=0.1)
        try:
            con.execute("BEGIN IMMEDIATE")
            con.rollback()
            return True
        except sqlite3.OperationalError:
            return False
        finally:
            con.close()


class OverHttp(Server):
    def setUp(self):
        super().setUp()
        self.sql("INSERT INTO sessions(token,user_id,created_at,last_seen) VALUES('t',1,?,?)", *[datetime.now().isoformat()] * 2)
        self.http = TestClient(main.app, headers={"Authorization": "Bearer t"}, raise_server_exceptions=False)

    def test_a_malformed_body_is_the_clients_fault(self):
        for raw in (b"{bad", b"[1]", b'"x"'):
            self.assertEqual(self.http.post("/api/lists", content=raw).status_code, 400)
        self.assertEqual(self.http.post("/api/lists", content=b"").json()["detail"], "Give the list a name.")
        self.assertEqual(self.http.post("/api/movie/" + "9" * 30 + "/state", json={"state": "none"}).status_code, 400)

    def test_a_404_says_what_was_missing(self):
        self.assertEqual(self.http.get("/api/book/5").json()["detail"], "unknown book")
        self.assertEqual(self.http.get("/api/nothing/here").json()["detail"], "not found")
        self.assertEqual(self.http.get("/avatars/u9.png").status_code, 404)

    def test_an_outage_is_not_a_server_error(self):
        self.patch("tmdb", mock.Mock(side_effect=DOWN))
        got = self.http.get("/api/show/5")
        self.assertEqual(got.status_code, 504)
        self.assertIn("isn't answering", got.json()["detail"])

    def test_cookies_and_plain_answers_survive_the_json_shortcut(self):
        got = self.http.post("/api/login", json={"username": "ann", "password": "secret"})
        self.assertIn("sid=", got.headers["set-cookie"])
        self.assertEqual(self.http.get("/api/me").json()["username"], "ann")

    def test_last_seen_never_holds_a_request_up(self):
        main._last_touch.clear()
        con = sqlite3.connect(main.DB_PATH, isolation_level=None)
        self.addCleanup(con.close)
        con.execute("BEGIN IMMEDIATE")
        began = time.time()
        self.assertEqual(self.http.get("/api/me").status_code, 200)
        self.assertLess(time.time() - began, 3)


class Tmdb(Server):
    def test_someone_waiting_is_not_kept_through_every_retry(self):
        self.settings(tmdb_token="x")
        get = mock.Mock(side_effect=httpx.ReadTimeout("slow"))
        self.patch("get", get, main._http)
        self.patch("sleep", mock.Mock(), main.time)
        token = main._in_request.set(True)
        self.addCleanup(main._in_request.reset, token)
        for _ in range(3):
            self.assertRaises(httpx.HTTPError, main.tmdb, "/tv/1")
        self.assertEqual(get.call_count, 1)             # then the breaker answers

    def test_background_work_is_patient(self):
        self.settings(tmdb_token="x")
        ok = httpx.Response(200, json={"id": 1}, request=httpx.Request("GET", "https://t"))
        self.patch("get", mock.Mock(side_effect=[DOWN, DOWN, ok]), main._http)
        self.patch("sleep", mock.Mock(), main.time)
        self.assertEqual(main.tmdb("/tv/1"), {"id": 1})

    def season(self, *numbers):
        def answer(path, **_):
            if "/season/" in path:
                return {"episodes": [{"season_number": 1, "episode_number": n, "name": f"E{n}", "air_date": "2020-01-01"}
                                     for n in numbers]}
            return {"name": "Lost", "seasons": [{"season_number": 1}], "status": "Ended"}
        return answer

    def test_episodes_tmdb_withdrew_go_unless_someone_watched_them(self):
        self.show(episodes=((1, 1), (1, 2), (1, 3), (1, 4)))
        self.sql("INSERT INTO watches VALUES(1,7,1,3,'2020-02-02T20:00:00')")
        self.sql("INSERT INTO reviews(user_id,item_type,item_id,rating) VALUES(1,'episode',7001004,8)")
        self.patch("tmdb", self.season(1))
        with main.db() as con:
            main.upsert_show(con, 7)
        self.assertEqual([r["number"] for r in self.sql("SELECT number FROM episodes ORDER BY number")], [1, 3, 4])

    def test_a_season_that_came_back_empty_is_left_alone(self):
        self.show()
        self.patch("tmdb", self.season())
        with main.db() as con:
            main.upsert_show(con, 7)
        self.assertEqual(self.one("SELECT COUNT(*) FROM episodes"), (2,))

    def test_favouriting_a_new_show_brings_its_episodes(self):
        self.patch("tmdb", self.season(1, 2))
        main.favorites_add(self.user, {"item_type": "show", "item_id": 7})
        self.assertEqual(len(main.show_detail(7, self.user)["seasons"][0]["episodes"]), 2)

    def test_a_show_known_by_name_only_is_filled_in_when_opened(self):
        self.show(episodes=())
        self.patch("tmdb", self.season(1))
        self.assertEqual(len(main.show_detail(7, self.user)["seasons"]), 1)

    def test_credits_fetched_before_an_episode_aired_are_asked_for_again(self):
        self.show(episodes=((1, 1),))
        tmdb = mock.Mock(return_value={"vote_average": 0, "vote_count": 0})
        self.patch("tmdb", tmdb)
        page = lambda: main.episode_detail(7, 1, 1, self.user)["extra"]
        page(), page()
        self.assertEqual(tmdb.call_count, 1)            # not on every visit
        self.sql("UPDATE episodes SET details='{\"vote\": 0, \"votes\": 0, \"guests\": []}'")     # stored by an older build
        tmdb.return_value = {"vote_average": 8.2, "vote_count": 40}
        self.assertEqual(page()["vote"], 8.2)
        tmdb.side_effect = AssertionError("settled")
        self.assertEqual(page()["vote"], 8.2)
        self.assertNotIn("asked_at", page())

    def test_an_episode_page_works_without_tmdb(self):
        self.show(episodes=((1, 1),))
        self.patch("tmdb", mock.Mock(side_effect=DOWN))
        self.assertEqual(main.episode_detail(7, 1, 1, self.user)["extra"], {})

    def test_a_list_does_not_count_what_it_could_not_fetch(self):
        self.sql("INSERT INTO lists(id,user_id,name) VALUES(50,1,'L')")
        self.patch("tmdb", mock.Mock(return_value=None))
        for kind in ("show", "movie"):
            self.assertRefused(404, main.list_item_toggle, 50, self.user, {"item_type": kind, "item_id": 9})
        self.assertRefused(404, main.movie_state, 9, self.user, {"state": "watched"})
        self.assertEqual(self.one("SELECT (SELECT COUNT(*) FROM list_items), (SELECT COUNT(*) FROM movie_states)"), (0, 0))

    def test_unreleased_watchlist_films_are_refreshed(self):
        for mid, released, state in ((1, day(30), "watchlist"), (2, None, "watchlist"), (3, "2001-01-01", "watchlist"),
                                     (4, day(30), "watched")):
            self.sql("INSERT INTO movies(id,title,release_date) VALUES(?,'F',?)", mid, released)
            self.sql("INSERT INTO movie_states(user_id,movie_id,state) VALUES(1,?,?)", mid, state)
        asked = []
        self.patch("upsert_movie", lambda con, mid: asked.append(mid))
        main.refresh_upcoming_movies()
        self.assertEqual(sorted(asked), [1, 2])

    def test_discover_shares_answers_and_drops_what_you_have(self):
        tmdb = mock.Mock(return_value={"results": [{"id": 7, "name": "A", "title": "A"}, {"id": 8, "name": "B", "title": "B"}]})
        self.patch("tmdb", tmdb)
        ids = lambda: [i["id"] for i in main.discover(self.user)["sections"][0]["items"]]
        self.assertEqual(ids(), [7, 8])
        asked = tmdb.call_count
        self.sql("INSERT INTO follows(user_id,show_id) VALUES(1,7)")
        self.assertEqual((ids(), tmdb.call_count), ([8], asked))

    def test_discover_does_not_remember_an_outage(self):
        self.patch("tmdb", mock.Mock(side_effect=DOWN))
        self.assertRaises(httpx.HTTPError, main.discover, self.user)
        main.tmdb.side_effect = None
        main.tmdb.return_value = {"results": [{"id": 8, "name": "B", "title": "B"}]}
        self.assertTrue(main.discover(self.user)["sections"])


class Plex(Server):
    PLAY = {"type": "episode", "accountID": 2, "grandparentKey": "/library/metadata/700", "parentIndex": 1,
            "index": 1, "viewedAt": 1700000001}

    def setUp(self):
        super().setUp()
        self.settings(plex_history_cursor="1700000000")
        self.sql("UPDATE users SET plex_username='ann', plex_token='t'")
        self.show()
        main._plex_accounts.update(at=0, map={}, complete=True)
        self.addCleanup(main._plex_accounts.update, at=0, map={}, complete=True)
        self.addCleanup(main._plex_meta_cache.clear)
        main._plex_meta_cache["700"] = 7
        self.patch("plex_get", mock.Mock(return_value={"MediaContainer": {"Metadata": [self.PLAY]}}))

    def plex_tv(self, status, *people, me=200):
        """plex.tv: the list of friends answers `status`, the owner's own account `me`."""
        def get(url, **_):
            request = httpx.Request("GET", url)
            if url.endswith("/api/v2/user"):
                return httpx.Response(me, json={"id": 77, "username": self.one(
                    "SELECT plex_username FROM users WHERE id=1")[0]}, request=request)
            self.assertEqual(url, "https://plex.tv/api/users")
            users = "".join(f'<User id="{i}" title="Someone" username="{name}"/>' for i, name in people)
            return httpx.Response(status, text=f"<MediaContainer>{users}</MediaContainer>", request=request)
        return mock.patch.object(main.httpx, "get", get)

    def cursor(self):
        return self.one("SELECT value FROM settings WHERE key='plex_history_cursor'")[0]

    def test_a_play_is_kept_for_later_when_plex_cannot_name_its_account(self):
        self.sql("UPDATE users SET plex_username='owner'")
        self.sql("INSERT INTO users(id,username,pass,plex_username) VALUES(2,'bo','x','ann')")
        for status in (500, 410):
            with self.plex_tv(status):
                main.plex_poll_once()
            self.assertEqual(self.cursor(), "1700000000")
            main._plex_accounts["at"] = 0
        with self.plex_tv(200, (2, "ann")):
            main.plex_poll_once()
        self.assertEqual((self.cursor(), self.one("SELECT COUNT(*) FROM watches")), ("1700000001", (1,)))

    def test_a_restart_while_plex_tv_is_down_loses_nobodys_plays(self):
        """An empty account cache, and one or both of plex.tv's lookups failing."""
        self.sql("INSERT INTO users(id,username,pass,plex_username) VALUES(2,'bo','x','bo')")
        main.plex_get.return_value = {"MediaContainer": {"Metadata": [
            {**self.PLAY, "accountID": 1}, {**self.PLAY, "accountID": 2, "viewedAt": 1700000002},
            {**self.PLAY, "accountID": 1, "index": 2, "viewedAt": 1700000003}]}}
        watched = lambda: [tuple(r) for r in self.sql("SELECT user_id, number FROM watches ORDER BY user_id, number")]
        everyone = [(1, 1), (1, 2), (2, 1)]
        for me, friends, got, cursor in ((500, 200, everyone, "1700000003"),
                                         (200, 410, [(1, 1)], "1700000001"),      # stops at bo's play, not past it
                                         (500, 500, [(1, 1)], "1700000001")):
            with self.subTest(me=me, friends=friends):
                self.sql("DELETE FROM watches")
                self.settings(plex_history_cursor="1700000000")
                main._plex_accounts.update(at=0, map={}, complete=True)
                with self.plex_tv(friends, (2, "bo"), me=me):
                    main.plex_poll_once()
                self.assertEqual((watched(), self.cursor()), (got, cursor))
                main._plex_accounts["at"] = 0                  # plex.tv is back
                with self.plex_tv(200, (2, "bo")):
                    main.plex_poll_once()
                self.assertEqual((watched(), self.cursor()), (everyone, "1700000003"))

    def test_unmarking_the_last_play_sticks(self):
        with self.plex_tv(200, (2, "ann")):
            main.plex_poll_once()
            self.sql("DELETE FROM watches")
            main.plex_poll_once()
        self.assertEqual(self.one("SELECT COUNT(*) FROM watches"), (0,))

    def test_a_missing_friends_list_does_not_stop_the_owner(self):
        self.sql("UPDATE users SET plex_username='owner'")
        main.plex_get.return_value = {"MediaContainer": {"Metadata": [
            {**self.PLAY, "accountID": 5}, {**self.PLAY, "accountID": 1, "viewedAt": 1700000002}]}}
        with self.plex_tv(410):
            main.plex_poll_once()
        self.assertEqual((self.cursor(), self.one("SELECT COUNT(*) FROM watches")), ("1700000002", (1,)))

    def test_a_friend_added_since_the_map_was_cached_is_looked_up(self):
        main._plex_accounts.update(at=time.time() - 3600, map={1: "owner"})
        with self.plex_tv(200, (2, "ann")):
            main.plex_poll_once()
        self.assertEqual(self.one("SELECT COUNT(*) FROM watches"), (1,))

    def test_nothing_else_waits_while_tmdb_is_asked(self):
        main._plex_meta_cache["700"] = 99
        free = []

        def upsert(con, sid):
            free.append(self.write_lock_is_free())
        self.patch("upsert_show", upsert)
        main._plex_accounts.update(at=time.time(), map={2: "ann"})
        main.plex_poll_once()
        self.settings(webhook_secret="s")
        main._plex_scrobble({"Account": {"title": "ann"}, "Metadata": {
            "type": "episode", "grandparentRatingKey": "700", "parentIndex": 1, "index": 2}})
        self.assertEqual(free, [True, True])

    def test_tautulli_trusts_the_shows_guid_over_the_episodes(self):
        self.settings(webhook_secret="s")
        got = main.tautulli(mock.Mock(query_params={"secret": "s"}), {
            "user": "ann", "media_type": "episode", "season": 1, "episode": 1,
            "guid": "tmdb://123456", "grandparent_guid": "tmdb://7"})
        self.assertEqual(got["marked"], "s1e1 of 7")

    def test_a_secret_with_an_accent_is_refused_not_a_crash(self):
        self.settings(webhook_secret="s")
        self.assertRefused(403, main.check_webhook_secret, mock.Mock(query_params={"secret": "é"}))


class Watching(Server):
    def test_a_film_seen_again_after_the_watchlist_gets_the_new_date(self):
        self.sql("INSERT INTO movies(id,title) VALUES(5,'Heat')")
        state = lambda **b: main.movie_state(5, self.user, b)
        at = lambda: self.one("SELECT watched_at FROM movie_states")[0]
        state(state="watched", watched_at="2020-01-01")
        state(state="watched", rating=8)
        self.assertEqual(at(), "2020-01-01")            # rating it doesn't move the date
        state(state="watchlist")
        self.assertIsNone(at())
        state(state="watched")
        self.assertEqual(at()[:10], day(0))

    def test_dates_are_stored_in_one_spelling(self):
        self.assertEqual(main.date_or_none("20260102"), "2026-01-02")
        self.assertEqual(main.date_or_none("2026-01-02 20:00"), "2026-01-02T20:00:00")
        utc = datetime(2026, 1, 2, 20, tzinfo=main.timezone.utc)
        self.assertEqual(main.date_or_none("2026-01-02T20:00:00Z"), utc.astimezone().replace(tzinfo=None).isoformat())
        self.assertRefused(400, main.date_or_none, "0001-01-01")

    def test_the_home_shelves(self):
        self.show(1, ((0, 1), (1, 1), (1, 2), (2, 1)), "Returning Series")
        self.show(2)
        self.show(3)
        self.sql("INSERT INTO episodes(show_id,season,number,air_date) VALUES(1,2,2,?),(1,2,3,NULL)", day(5))
        self.sql("INSERT INTO follows(user_id,show_id,added_at,archived) VALUES(1,1,'a',0),(1,2,'a',0),(1,3,'a',0)")
        recent = (datetime.now() - timedelta(days=2)).isoformat()
        self.sql("INSERT INTO watches VALUES(1,1,0,1,?1),(1,1,1,1,'2020-01-01'),(1,2,1,1,?1),(1,2,1,2,?1),(2,3,1,1,?1)", recent)
        h = main.home(self.user)
        a = h["watch_next"][0]
        self.assertEqual({k: a[k] for k in ("id", "aired", "watched", "remaining", "last_watched", "next_air", "seasons")},
                         {"id": 1, "aired": 3, "watched": 1, "remaining": 2, "last_watched": recent, "next_air": day(5), "seasons": 2})
        self.assertEqual((a["next_ep"]["season"], a["next_ep"]["number"]), (1, 2))
        self.assertEqual(([x["id"] for x in h["up_to_date"]], [x["id"] for x in h["not_started"]]), ([2], [3]))

    def test_every_screen_counts_the_same_episodes(self):
        """Aired regular episodes: not specials, not ones to come, not ones TMDB renumbered away."""
        self.show(episodes=((0, 1), (1, 1), (1, 2)))
        self.sql("INSERT INTO episodes(show_id,season,number,air_date) VALUES(7,1,3,?),(7,1,4,NULL)", day(3))
        self.sql("INSERT INTO users(id,username,pass) VALUES(2,'bo','x')")
        self.sql("INSERT INTO follows(user_id,show_id,added_at,archived) VALUES(1,7,'a',0),(2,7,'a',0)")
        for s, n in ((0, 1), (1, 1), (1, 3), (1, 9)):
            self.sql("INSERT INTO watches VALUES(1,7,?,?,'2020-01-01T20:00:00')", s, n)
        with main.db() as con:
            row = main.list_item_row(con, {"item_type": "show", "item_id": 7, "added_at": "a"}, 1)
            card = main.show_summary(con, 1, 7)
        grid = main.watched_grid("me", "shows", 24, 0, self.user)["items"][0]
        shelf = main.shows_library(self.user)["watching"][0]
        house = main.shows_library({"id": 2})["watchlist"][0]["household"][0]
        self.assertEqual({(row["watched"], row["total"]), (card["watched"], card["aired"]), (grid["watched"], grid["aired"]),
                          (shelf["watched"], shelf["aired"]), (house["watched"], 2)}, {(1, 2)})
        self.assertEqual(main.compute_stats(1)["completion"]["in_progress"], 1)

    def test_opening_the_app_does_not_need_the_write_lock(self):
        self.show()
        now = datetime.now().isoformat()
        self.sql("INSERT INTO watches VALUES(1,7,1,1,?1),(1,7,1,2,?1)", now)
        self.assertEqual(len(main.celebrations(self.user)["celebrations"]), 1)
        con = sqlite3.connect(main.DB_PATH, isolation_level=None)
        self.addCleanup(con.close)
        con.execute("BEGIN IMMEDIATE")
        began = time.time()
        self.assertEqual(len(main.celebrations(self.user)["celebrations"]), 1)
        self.assertLess(time.time() - began, 3)

    def test_a_reply_says_whose_review_and_of_what(self):
        self.show()
        self.sql("INSERT INTO users(id,username,pass) VALUES(2,'bo','x'),(3,'cy','x')")
        self.sql("INSERT INTO notif_prefs(user_id,type,enabled) VALUES(1,'reply',1),(3,'reply',1)")
        self.sql("INSERT INTO reviews(id,user_id,item_type,item_id,rating) VALUES(9,1,'episode',7001002,8)")
        self.sql("INSERT INTO review_replies(review_id,user_id,body) VALUES(9,3,'hm')")
        self.patch("deliver_push", mock.Mock())
        main.post_reply(9, {"id": 2, "username": "bo"}, {"body": "yes"})
        self.assertEqual([tuple(r) for r in self.sql("SELECT title, body FROM notifications ORDER BY user_id")],
                         [("bo replied to your review of Lost", "Season 1, episode 2"),
                          ("bo replied to a review of Lost", "Season 1, episode 2")])

    def test_airing_notices_spell_the_episode_out(self):
        self.show(air=day(1))
        self.sql("INSERT INTO follows(user_id,show_id,added_at,archived) VALUES(1,7,'a',0)")
        self.sql("INSERT INTO watches VALUES(1,7,9,9,'2020-01-01')")
        self.sql("INSERT INTO notif_prefs(user_id,type,enabled) VALUES(1,'airing',1)")
        self.patch("deliver_push", mock.Mock())
        self.at(day(0) + "T12:00:00")
        with main.db() as con:
            main.scan_airing(con)
        self.assertEqual(tuple(self.sql("SELECT title, body, link FROM notifications ORDER BY id")[0]),
                         ("Lost airs tomorrow", "Season 1, episode 1: E", "show/7/e/1/1"))

    def at(self, when):
        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls.fromisoformat(when)
        self.patch("datetime", Clock)

    def airing_alerts(self):
        return [r[0] for r in self.sql("SELECT title FROM notifications ORDER BY id")]

    def airs(self, day, leads="0,1"):
        self.show(episodes=((1, 1),), air=day)
        self.sql("INSERT INTO follows(user_id,show_id,added_at,archived) VALUES(1,7,'a',0)")
        self.sql("INSERT INTO watches VALUES(1,7,9,9,'2020-01-01')")
        self.sql("INSERT INTO notif_prefs(user_id,type,enabled,value) VALUES(1,'airing',1,?)", leads)
        self.patch("deliver_push", mock.Mock())
        self.restart()
        self.addCleanup(self.restart)

    def restart(self):
        main._airing_scan["day"] = None

    LEADS = {"0": "today", "1": "tomorrow", "3": "in 3 days", "7": "in 7 days"}

    def test_every_lead_time_waits_for_nine_and_is_sent_once(self):
        self.airs("2026-12-26", leads=",".join(self.LEADS))
        expected = []
        for lead in ("7", "3", "1", "0"):
            day = f"2026-12-{26 - int(lead)}"
            for early in ("00:05:00", "08:59:59"):
                self.at(f"{day}T{early}")
                main.notif_scan()
                main.airing_tick()
            self.assertEqual(self.airing_alerts(), expected)
            expected.append(f"Lost airs {self.LEADS[lead]}")
            for later in ("09:00:10", "09:01:10", "23:59:00"):
                self.at(f"{day}T{later}")
                main.airing_tick()
                self.assertEqual(self.airing_alerts(), expected)
                self.restart()
                main.notif_scan()
        self.at("2026-12-27T09:00:10")
        self.restart()
        main.airing_tick()
        self.assertEqual(self.airing_alerts(), expected)

    def test_airing_alerts_catch_up_later_that_day_but_not_the_next(self):
        self.airs("2026-12-26")
        for lead, words in self.LEADS.items():
            self.sql("UPDATE notif_prefs SET value=?", lead)
            day = 26 - int(lead)
            for when, sent in ((f"2026-12-{day}T14:30:00", [f"Lost airs {words}"]),      # down at nine
                               (f"2026-12-{day + 1}T09:30:00", [])):                      # down all day
                self.sql("DELETE FROM notifications")
                self.sql("DELETE FROM notif_sent")
                self.restart()
                self.at(when)
                main.airing_tick()
                self.assertEqual(self.airing_alerts(), sent)

    def test_an_alert_sent_after_midnight_by_the_old_version_is_not_repeated(self):
        self.airs("2026-12-26", leads="1")
        self.sql("INSERT INTO notif_sent(user_id,dedup) VALUES(1,'airing:7:1:1:1')")
        self.at("2026-12-25T10:50:00")
        main.airing_tick()
        main.notif_scan()
        self.assertEqual(self.airing_alerts(), [])

    def premiere(self, day="2026-12-30", leads="7"):
        self.airs(day, leads)
        self.sql("UPDATE episodes SET season=2")
        self.sql("INSERT INTO notif_prefs(user_id,type,enabled) VALUES(1,'new_season',1)")

    def scan_at(self, *times):
        for when in times:
            self.at(when)
            self.restart()
            main.notif_scan()
            main.airing_tick()
        return self.airing_alerts()

    def test_a_premiere_found_overnight_waits_for_nine_and_is_sent_once(self):
        self.premiere()
        self.assertEqual(self.scan_at("2026-12-26T00:05:00", "2026-12-26T08:59:59"), [])
        sent = ["Lost season 2 premieres Dec 30"]
        self.assertEqual(self.scan_at("2026-12-26T09:00:10"), sent)
        self.assertEqual(self.scan_at("2026-12-26T09:30:00", "2026-12-27T00:05:00", "2026-12-27T09:00:10"), sent)

    def test_a_premiere_found_in_the_day_goes_straight_out(self):
        self.premiere()
        self.assertEqual(self.scan_at("2026-12-26T21:40:00"), ["Lost season 2 premieres Dec 30"])

    def test_a_first_season_on_the_watchlist_waits_too(self):
        self.premiere()
        self.sql("UPDATE episodes SET season=1")
        self.sql("DELETE FROM watches")
        self.assertEqual(self.scan_at("2026-12-26T00:05:00"), [])
        self.assertEqual(self.scan_at("2026-12-26T09:00:10"), ["Lost premieres Dec 30"])

    def test_a_waiting_premiere_survives_the_server_being_down(self):
        self.premiere("2026-12-26")
        self.assertEqual(self.scan_at("2026-12-26T00:05:00"), [])
        # down until after the premiere itself, and back in the small hours
        self.assertEqual(self.scan_at("2026-12-28T03:00:00"), [])
        self.assertEqual(self.scan_at("2026-12-28T09:00:10"), ["Lost season 2 premiered Dec 26"])
        self.assertEqual(self.scan_at("2026-12-28T10:00:00", "2026-12-29T09:00:10"), ["Lost season 2 premiered Dec 26"])

    def test_a_date_that_moves_while_waiting_is_the_one_sent(self):
        self.premiere()
        self.scan_at("2026-12-26T00:05:00")
        self.sql("UPDATE episodes SET air_date='2027-01-05'")
        self.assertEqual(self.scan_at("2026-12-26T09:00:10"), ["Lost season 2 premieres Jan 5"])

    def test_a_date_withdrawn_while_waiting_sends_nothing(self):
        for gone in ("UPDATE episodes SET air_date=NULL", "UPDATE episodes SET air_date='2027-06-01'", "DELETE FROM episodes"):
            with self.subTest(gone):
                self.sql("DELETE FROM episodes")
                self.sql("DELETE FROM shows")
                self.sql("DELETE FROM follows")
                self.sql("DELETE FROM watches")
                self.sql("DELETE FROM notif_prefs")
                self.premiere()
                self.scan_at("2026-12-26T00:05:00")
                self.sql(gone)
                self.assertEqual(self.scan_at("2026-12-26T09:00:10"), [])

    def test_a_premiere_already_announced_is_not_repeated_after_the_update(self):
        self.premiere()
        self.sql("INSERT INTO notif_sent(user_id,dedup) VALUES(1,'newseason:7:2')")
        self.assertEqual(self.scan_at("2026-12-26T11:00:00", "2026-12-27T00:05:00", "2026-12-27T09:00:10"), [])

    def test_an_old_premiere_is_not_announced_late(self):
        self.premiere("2026-12-25")
        self.assertEqual(self.scan_at("2026-12-26T00:05:00", "2026-12-26T09:00:10"), [])

    def test_the_two_scans_meeting_at_nine_send_one_alert(self):
        self.airs("2026-12-26", leads="0")
        self.at("2026-12-26T09:00:00")
        with main.ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda fn: fn(), [main.airing_tick, main.notif_scan] * 3))
        self.assertEqual(self.airing_alerts(), ["Lost airs today"])

    def test_the_bell_can_ask_for_just_the_count(self):
        self.sql("INSERT INTO notifications(user_id,title,read_at) VALUES(1,'a',NULL),(1,'b','x'),(1,'c',NULL)")
        self.assertEqual(main.list_notifications(self.user, 0), {"unread": 2, "items": []})
        self.assertEqual(len(main.list_notifications(self.user)["items"]), 3)

    def test_push_never_goes_to_this_machine(self):
        for url, ok in (("https://fcm.googleapis.com/x", True), ("https://ntfy.example.ts.net/up", True),
                        ("http://127.0.0.1:8010/x", False), ("http://localhost/x", False), ("http://[::1]/x", False),
                        ("http://169.254.169.254/x", False), ("http://2130706433/", False), ("file:///etc/passwd", False)):
            self.assertEqual(main._push_endpoint_ok(url), ok, url)


class Books(Server):
    def test_a_very_slow_pace_is_never_zero(self):
        self.sql("INSERT INTO books(id,title,author,pages,details) VALUES(1,'Dune','F',320,'{}')")
        self.sql("INSERT INTO book_states(user_id,book_id,state,progress,started_at) VALUES(1,1,'reading',310,?)", day(-200))
        self.sql("""INSERT INTO reading_sessions(user_id,kind,item_id,started_at,ended_at,start_pos,end_pos)
            VALUES(1,'book',1,?,?,309,310)""", day(-20) + "T20:00:00", day(-20) + "T20:30:00")
        got = main.book_stats(1, self.user)
        self.assertEqual((got["pace"]["per_day"], got["forecast"]["per_day"], got["forecast"]["days"]), (0.05, 0.05, 210))

    def test_a_very_slow_percent_pace_is_never_zero(self):
        self.sql("INSERT INTO books(id,title,author,details) VALUES(1,'Dune','F','{}')")
        self.sql("INSERT INTO book_states(user_id,book_id,state,progress,started_at) VALUES(1,1,'reading',0,?)", day(-200))
        at = [(datetime.now() - timedelta(days=20, minutes=m)).isoformat() for m in (60, 30)]
        self.sql("""INSERT INTO reading_sessions(user_id,kind,item_id,started_at,ended_at,start_fraction,end_fraction)
            VALUES(1,'book',1,?,?,0.98,0.99)""", *at)
        got = main.book_stats(1, self.user)["forecast"]
        self.assertEqual((got["per_day"], got["days"], got["unit"]), (0.05, 21, "pct"))

    def test_an_open_library_outage_is_not_no_chapters(self):
        self.sql("INSERT INTO books(id,title,author,details) VALUES(1,'Dune','Frank Herbert','{\"desc\": \"d\"}')")
        self.patch("openlibrary", mock.Mock(return_value=None))
        self.assertEqual(main.book_detail(1, self.user)["item"]["toc"], [])
        self.assertNotIn("toc", self.one("SELECT details FROM books")[0])
        main._toc_tried.clear()
        main.openlibrary.side_effect = lambda path, **_: (
            {"docs": [{"key": "/works/OL1W"}]} if "search" in path else
            {"entries": [{"table_of_contents": [{"title": t} for t in "abc"], "languages": [{"key": "/languages/eng"}]}]})
        self.assertEqual(main.book_detail(1, self.user)["item"]["toc"], ["a", "b", "c"])
        details, chapters = self.one("SELECT details, chapters FROM books")
        self.assertEqual((json.loads(details)["desc"], chapters), ("d", 3))
        main.openlibrary.side_effect = AssertionError("already stored")
        main.book_detail(1, self.user)

    def test_only_a_reader_says_where_a_shared_book_ends(self):
        self.sql("INSERT INTO books(id,title,pages) VALUES(1,'Dune',400)")
        self.assertRefused(403, main.book_set_end, 1, self.user, {"end_page": 380})

    def test_a_finish_more_than_a_year_off_is_left_out(self):
        for i, pages in ((1, 400), (2, 9000), (3, None), (4, None)):
            self.sql("INSERT INTO books(id,title,pages) VALUES(?,'Dune',?)", i, pages)
            self.sql("INSERT INTO book_states(user_id,book_id,state,progress,started_at) VALUES(1,?,'reading',?,?)",
                     i, 20 if pages else 0, day(-9))
        at = [(datetime.now() - timedelta(days=9, hours=h)).isoformat() for h in (2, 1)]
        add = """INSERT INTO reading_sessions(user_id,kind,item_id,started_at,ended_at,start_pos,end_pos,
                 start_fraction,end_fraction) VALUES(1,'book',?,?,?,?,?,?,?)"""
        self.sql(add, 1, *at, 0, 20, 0, .05)
        self.sql(add, 2, *at, 0, 20, 0, .5)              # the reader's own percent mustn't stand in
        self.sql(add, 3, *at, None, None, 0, .2)         # no page count: counted in percent
        self.sql(add, 4, *at, None, None, 0, .002)
        got = {i: main.book_stats(i, self.user)["forecast"] for i in (1, 2, 3, 4)}
        self.assertEqual((got[1]["days"], got[1]["unit"], got[3]["unit"]), (190, "pages", "pct"))
        self.assertEqual((got[2], got[4]), (None, None))
        shelf = [{"id": i, "state": "reading", "pages": p, "progress": 20} for i, p in ((1, 400), (2, 9000))]
        with main.db() as con:
            soon, never = main.add_reading_pace(con, 1, shelf, "book")
        self.assertEqual((soon["finish_days"], soon["pace"]), (190, 2.0))
        self.assertNotIn("finish_days", never)
        self.assertEqual(never["pace"], 2.0)             # the pace itself is still true

    def test_two_taps_open_one_reading_session(self):
        self.sql("INSERT INTO books(id,title) VALUES(1,'Dune')")
        self.sql("INSERT INTO book_states(user_id,book_id,state) VALUES(1,1,'reading')")
        request = mock.Mock(headers={})
        with main.ThreadPoolExecutor(8) as pool:
            ids = {f.result()["session_id"] for f in
                   [pool.submit(main.session_start, "book", 1, request, self.user) for _ in range(8)]}
        self.assertEqual(len(ids), 1)

    def test_goodreads_finishing_a_wanted_book_reads_its_pages(self):
        self.sql("INSERT INTO books(id,title,hardcover_id,pages) VALUES(1,'Dune',9,400)")
        self.sql("INSERT INTO book_states(user_id,book_id,state,progress) VALUES(1,1,'want',0)")
        self.patch("hc_best", lambda *a: {"id": 9})
        self.patch("_hc_row", lambda d: {"hc_id": 9, "title": "Dune", "pages": 400})
        main._import_goodreads(1, b"Title,Author,Exclusive Shelf,Date Read\nDune,F,read,2020/13/45\n")
        main.IMPORT_STATUS.pop(1)
        self.assertEqual(self.one("SELECT state, progress, finished_at FROM book_states"), ("finished", 400, None))


class Requests(Server):
    COPY = {"source_id": "a", "title": "Dune", "_score": 9.0}

    def request(self, **over):
        row = {"id": 1, "user_id": 1, "provider_id": "OL1W", "title": "Dune", "state": "downloading",
               "task_id": "old", "candidates": json.dumps([self.COPY]), **over}
        self.settings(shelfmark_url="http://shelf")
        self.sql(f"INSERT INTO book_requests({','.join(row)}) VALUES({','.join('?' * len(row))})", *row.values())

    def test_a_cancel_wins_over_a_copy_being_queued(self):
        self.request()
        calls = []

        def call(method, path, **_):
            calls.append((method, path))
            if path.endswith("/status"):
                return {"error": {"old": {}}}
            if method == "POST":
                self.assertTrue(self.write_lock_is_free())
                self.sql("UPDATE book_requests SET state='cancelled', task_id=NULL")
                return {"status": "queued"}
            return {}
        self.patch("sm_call", call)
        main.shelfmark_tick()
        self.assertEqual(self.one("SELECT state FROM book_requests"), ("cancelled",))
        self.assertIn(("DELETE", "/api/download/a/cancel"), calls)

    def test_retrying_stops_the_copy_in_flight(self):
        self.request()
        cancelled = []
        self.patch("_sm_cancel_task", lambda task, base=None: cancelled.append(task))
        self.assertEqual(main.book_request_retry(1, self.user)["state"], "finding")
        self.assertEqual(cancelled, ["old"])

    def test_two_taps_make_one_request(self):
        self.settings(shelfmark_url="http://shelf")
        body = {"provider_id": "OL1W", "title": "Dune", "cover": "http://10.0.0.1/x"}
        with main.ThreadPoolExecutor(6) as pool:
            got = list(pool.map(lambda _: main.book_request_create(self.user, dict(body)), range(6)))
        self.assertEqual((len({r["id"] for r in got}), sum(r["already"] for r in got)), (1, 5))
        self.assertIsNone(got[0]["cover"])

    def test_no_seasons_ticked_is_not_every_season(self):
        self.settings(overseerr_url="http://o", overseerr_key="k")
        self.patch("post", mock.Mock(side_effect=AssertionError("must not ask")), main.httpx)
        self.assertRefused(400, main.make_request, self.user, {"item_type": "show", "item_id": 7, "seasons": []})

    def test_overseerrs_refusal_reaches_the_person_without_its_address(self):
        self.settings(overseerr_url="http://10.0.0.9", overseerr_key="k")
        self.patch("overseerr_user_id", lambda *_: 5)
        self.sql("UPDATE users SET plex_username='ann'")
        for answer, status, words in (((403, {"message": "Series Quota exceeded."}), 400, "Quota"), ((500, {}), 504, "answering")):
            self.patch("post", lambda url, **_: httpx.Response(answer[0], json=answer[1], request=httpx.Request("POST", url)), main.httpx)
            with self.assertRaises(main.HTTPException) as caught:
                main.make_request(self.user, {"item_type": "movie", "item_id": 7})
            self.assertEqual(caught.exception.status_code, status)
            self.assertIn(words, caught.exception.detail)
            self.assertNotIn("10.0.0.9", caught.exception.detail)

    def overseerr(self, *names, plex="Ann.Plex"):
        """An Overseerr that knows these Plex usernames. Returns the requests it was sent."""
        self.settings(overseerr_url="http://o", overseerr_key="k")
        self.sql("UPDATE users SET plex_username=?", plex)
        main._ov_user_cache.update(at=0, map={})
        self.addCleanup(main._ov_user_cache.update, at=0, map={})
        self.users, sent = [{"id": i, "plexUsername": n} for i, n in enumerate(names, 1)], []

        def get(url, params=None, **_):
            if self.users is None:
                raise DOWN
            skip = params["skip"]
            return httpx.Response(200, json={"results": self.users[skip:skip + params["take"]]},
                                  request=httpx.Request("GET", url))

        def post(url, json=None, **_):
            sent.append(json)
            return httpx.Response(201, json={}, request=httpx.Request("POST", url))
        self.patch("get", get, main._http)
        self.patch("post", post, main.httpx)
        return sent

    def ask(self, **body):
        return main.make_request(self.user, {"item_type": "movie", "item_id": 7, **body})

    def refusal(self, **body):
        with self.assertRaises(main.HTTPException) as caught:
            self.ask(**body)
        self.assertEqual(caught.exception.status_code, 400)
        return caught.exception.detail

    def test_a_request_is_filed_under_whoever_asked(self):
        sent = self.overseerr("owner", None, "ann.plex")
        self.assertEqual(self.ask(), {"ok": True, "status": "requested"})
        self.ask(item_type="show", seasons=[2])
        self.assertEqual([r["userId"] for r in sent], [3, 3])
        self.assertEqual(main.overseerr_me(self.user), {"enabled": True, "linked": True, "account": "Ann.Plex"})

    def test_everyone_in_a_long_user_list_is_found(self):
        sent = self.overseerr(*[f"u{i}" for i in range(150)], "ann.plex")
        self.ask()
        self.assertEqual(sent[0]["userId"], 151)

    def test_no_request_without_a_linked_plex_account(self):
        sent = self.overseerr("owner", None, plex=None)
        for body in ({}, {"item_type": "show", "seasons": [1]}):
            self.assertEqual(self.refusal(**body), "Link your Plex account in Settings to request this.")
        self.assertEqual(sent, [])
        me = main.overseerr_me(self.user)
        self.assertEqual((me["linked"], me["problem"]), (False, "plex_not_linked"))

    def test_no_request_for_someone_overseerr_does_not_know(self):
        sent = self.overseerr("owner")
        self.assertIn("isn't set up in Overseerr", self.refusal())
        me = main.overseerr_me(self.user)
        self.assertEqual((sent, me["linked"], me["problem"]), ([], False, "not_in_overseerr"))
        # added since: found again without waiting out the hour
        self.users.append({"id": 9, "plexUsername": "ann.plex"})
        main._ov_user_cache["at"] -= 61
        self.ask()
        self.assertEqual(sent[0]["userId"], 9)

    def test_a_failed_lookup_says_try_again_and_sends_nothing(self):
        sent = self.overseerr()
        self.users = None
        self.assertIn("Try again", self.refusal())
        me = main.overseerr_me(self.user)
        self.assertEqual((sent, me["linked"], me["problem"]), ([], False, "unavailable"))

    def test_calibre_being_down_is_waited_out_once(self):
        main._cal_down["until"] = 0.0
        self.addCleanup(main._cal_down.update, until=0.0)
        get = mock.Mock(side_effect=DOWN)
        self.patch("get", get, main._http)
        for title in ("Dune", "Emma", "Ulysses"):
            self.assertIsNone(main.calibre_match(title, "", ("http://c", "", "")))
        self.assertEqual(get.call_count, 1)


class Games(Server):
    def game(self, **over):
        row = {"id": 5, "title": "Hades", "last_refreshed": datetime.now().isoformat(), **over}
        self.sql(f"INSERT INTO games({','.join(row)}) VALUES({','.join('?' * len(row))})", *row.values())

    def in_new_york(self):
        old = os.environ.get("TZ")
        os.environ["TZ"] = "America/New_York"
        time.tzset()

        def restore():
            os.environ.pop("TZ")
            if old:
                os.environ["TZ"] = old
            time.tzset()
        self.addCleanup(restore)

    def test_release_dates_are_the_day_igdb_says(self):
        self.in_new_york()
        self.assertEqual(main.igdb_row({"id": 1, "first_release_date": 1758758400})["release_date"], "2025-09-25")

    def test_dates_stored_a_day_early_are_moved_once(self):
        self.in_new_york()
        self.sql("DELETE FROM settings WHERE key='igdb_dates_utc'")
        self.game(release_date="2024-12-31", year=2024)
        for _ in range(2):
            with main.db() as con:
                main.fix_game_release_dates(con)
        self.assertEqual(self.one("SELECT release_date, year FROM games"), ("2025-01-01", 2025))

    def test_an_igdb_outage_does_not_wipe_time_to_beat(self):
        self.game(ttb_main=22.5, ttb_checked="2020-01-01")
        self.patch("igdb", lambda *a, **k: None)
        main._gm_refresh_ttb(5)
        self.assertEqual(self.one("SELECT ttb_main, ttb_checked FROM games"), (22.5, "2020-01-01"))

    def test_a_failed_sync_never_shows_the_steam_key(self):
        self.settings(steam_api_key="SECRETKEY")
        self.sql("UPDATE users SET features='{\"games\": 1}'")
        self.sql("INSERT INTO game_accounts(user_id,provider,account_id) VALUES(1,'steam','7656')")
        self.patch("get", lambda url, params=None, **_: httpx.Response(
            500, request=httpx.Request("GET", url, params=params)), main.httpx)
        with self.assertLogs(main.log, "WARNING") as logs:
            got = main.steam_sync_account(1)
        shown = [got["error"], *self.one("SELECT last_error FROM game_accounts"), *logs.output]
        self.assertFalse([s for s in shown if "SECRETKEY" in s], shown)

    def test_forgetting_playstation_takes_its_whole_total_back(self):
        self.game()
        self.sql("INSERT INTO game_states(user_id,game_id,state,minutes) VALUES(1,5,'played',700)")
        self.sql("INSERT INTO game_playtime(user_id,source,ext,minutes,game_id) VALUES(1,'psn','X',600,5)")
        self.sql("INSERT INTO game_sessions(user_id,game_id,minutes,source) VALUES(1,5,60,'psn')")
        main.games_unlink("psn", self.user, {"forget": True})
        self.assertEqual(self.one("SELECT minutes FROM game_states"), (100,))

    def test_deleting_a_session_twice_takes_it_off_once(self):
        self.game()
        self.sql("INSERT INTO game_states(user_id,game_id,state,minutes) VALUES(1,5,'playing',100)")
        self.sql("INSERT INTO game_sessions(id,user_id,game_id,minutes,source) VALUES(1,1,5,30,'manual')")

        def delete(_):
            try:
                main.game_edit_session(1, self.user, {"delete": True})
            except main.HTTPException:
                pass
        with main.ThreadPoolExecutor(6) as pool:
            list(pool.map(delete, range(6)))
        self.assertEqual(self.one("SELECT minutes FROM game_states"), (70,))


class RemovingShows(Server):
    """Installed apps can remove a show in one tap, wrongly believing nothing was watched."""

    def setUp(self):
        super().setUp()
        self.show()
        self.sql("INSERT INTO follows(user_id,show_id,added_at,archived,rating) VALUES(1,7,'2020-01-01',0,9)")
        self.sql("INSERT INTO watches VALUES(1,7,1,1,'2020-02-01T20:00:00'),(1,7,1,2,'2020-02-02T20:00:00'),(2,7,1,1,'2020')")
        with main.db() as con:
            main.record_milestones(con, 1, 7, seen=True)
        self.before = self.state()

    def follow(self, **body):
        return main.follow(7, self.user, body)

    def state(self):
        return [[tuple(r) for r in self.sql(q)] for q in (
            "SELECT added_at, archived, rating FROM follows WHERE user_id=1",
            "SELECT season, number, watched_at FROM watches WHERE user_id=1 ORDER BY number",
            "SELECT kind, season, created_at, seen_at FROM milestones WHERE user_id=1 ORDER BY kind")]

    def test_a_confirmed_removal_still_clears_everything(self):
        self.assertEqual(self.follow(unfollow=True), {"ok": True, "removed_watches": 2})
        self.assertEqual(self.state(), [[], [], []])
        self.assertEqual(self.follow(), {"ok": True})            # adding it again starts afresh
        self.assertEqual((len(self.state()[0]), self.state()[1:]), (1, [[], []]))
        self.assertEqual(self.one("SELECT COUNT(*) FROM watches"), (1,))     # nobody else's

    def test_undo_brings_the_history_back(self):
        """The bodies the web, iOS and Android apps send, `added_at` being all Undo has."""
        for added in ("2020-01-01", None):
            self.follow(unfollow=True)
            self.assertEqual(self.follow(added_at=added), {"ok": True, "restored_watches": 2})
            self.assertEqual(self.state(), self.before)

    def test_a_second_tap_does_not_lose_the_copy(self):
        self.follow(unfollow=True)
        self.assertEqual(self.follow(unfollow=True)["removed_watches"], 0)
        self.assertEqual(self.follow(added_at="2020-01-01")["restored_watches"], 2)

    def test_undo_never_reaches_back_past_the_removal_it_undoes(self):
        self.follow(unfollow=True)                               # confirmed
        self.follow()
        self.follow(unfollow=True)                               # off the watchlist, nothing watched
        self.assertEqual(self.follow(added_at="2020-01-01")["restored_watches"], 0)
        self.assertEqual(self.state()[1], [])

    def test_restoring_from_the_list_keeps_what_was_marked_since(self):
        self.follow(unfollow=True)
        got = main.shows_removed(self.user)["shows"]
        self.assertEqual([(s["show_id"], s["title"], s["watches"]) for s in got], [(7, "Lost", 2)])
        self.assertEqual(main.shows_removed({"id": 2})["shows"], [])
        self.sql("INSERT INTO watches VALUES(1,7,1,1,'2026-01-01')")
        got = main.show_restore(7, self.user)
        self.assertEqual((got["restored_watches"], got["show"]["watched"]), (1, 2))
        self.assertEqual(self.state()[1][0][2], "2026-01-01")
        self.assertRefused(404, main.show_restore, 7, self.user)
        self.assertRefused(404, main.show_restore, 7, {"id": 2})

    def test_a_button_that_does_not_ask_can_be_refused(self):
        self.assertRefused(409, self.follow, unfollow=True, if_unwatched=True)
        self.assertEqual(self.state(), self.before)
        self.sql("DELETE FROM watches WHERE user_id=1")
        self.assertEqual(self.follow(unfollow=True, if_unwatched=True), {"ok": True, "removed_watches": 0})

    def test_copies_are_dropped_after_a_month(self):
        self.follow(unfollow=True)
        main.purge_removed_shows()
        self.assertEqual(self.one("SELECT COUNT(*) FROM removed_shows"), (1,))
        self.sql("UPDATE removed_shows SET removed_at=?", (datetime.now() - timedelta(days=31)).isoformat())
        main.purge_removed_shows()
        self.assertEqual(self.one("SELECT COUNT(*) FROM removed_shows"), (0,))


@unittest.skipUnless(main.PUSH_OK, "pywebpush isn't installed")
class PushTest(Server):
    def outcome(self, *statuses):
        self.sql("DELETE FROM push_subscriptions")
        for i, _ in enumerate(statuses):
            self.sql("INSERT INTO push_subscriptions(user_id,endpoint,p256dh,auth) VALUES(1,?,'k','a')", str(i))

        def send(subscription_info, **_):
            status = statuses[int(subscription_info["endpoint"])]
            if isinstance(status, Exception):
                raise status
            if status >= 400:
                raise main.WebPushException("no", response=mock.Mock(status_code=status))
        with mock.patch.object(main, "webpush", send):
            got = main.push_test(self.user)
        return got["ok"], got.get("reason"), got["sent"], got["failed"]

    def test_says_what_really_happened(self):
        self.assertEqual(self.outcome(), (False, "no_device", 0, 0))
        self.assertEqual(self.outcome(201), (True, None, 1, 0))
        self.assertEqual(self.outcome(403), (False, "rejected", 0, 1))
        self.assertEqual(self.outcome(410), (False, "no_device", 0, 0))
        self.assertEqual(self.one("SELECT COUNT(*) FROM push_subscriptions"), (0,))
        self.assertEqual(self.outcome(TimeoutError(), 201), (True, None, 1, 1))


class Imports(Server):
    CSV = b"Title,Author,Exclusive Shelf\nDune,F,read\nEmma,J,to-read\nUlysses,J,read\n"

    def setUp(self):
        super().setUp()
        self.settings(hardcover_token="x", tmdb_token="x")
        self.addCleanup(main.IMPORT_STATUS.clear)
        self.addCleanup(main._hc_breaker.update, down_until=0.0)
        self.patch("sleep", mock.Mock(), main.time)
        self.down = 0                 # how many answers to refuse
        self.poison = None            # a title Hardcover chokes on

    def hardcover(self, query, variables=None):
        title = variables["q"]
        if self.down or self.poison and self.poison in title:
            self.down = max(0, self.down - 1)
            main._hc_failed(trip=False)
            return None
        names = {"Dune": 1, "Emma": 2, "Ulysses": 3}
        hits = [{"document": {"id": i, "title": n, "author_names": ["F J"]}} for n, i in names.items() if n in title]
        return {"search": {"results": {"hits": hits}}}

    def goodreads(self):
        self.patch("hardcover", self.hardcover)
        main._import_goodreads(1, self.CSV)
        return main.IMPORT_STATUS[1]

    def shelf(self):
        return [tuple(r) for r in self.sql("SELECT title, state FROM books JOIN book_states ON book_id=books.id ORDER BY title")]

    ALL = [("Dune", "finished"), ("Emma", "want"), ("Ulysses", "finished")]

    def test_goodreads_waits_out_a_short_outage(self):
        self.down = 6
        st = self.goodreads()
        self.assertEqual((st["state"], st["done"], st["errors"], self.shelf()), ("done", 3, [], self.ALL))

    def test_goodreads_says_so_when_hardcover_stays_down_and_can_be_run_again(self):
        self.patch("IMPORT_PATIENCE", 0)
        self.sql("INSERT INTO books(id,title,hardcover_id) VALUES(1,'Dune',1)")
        self.down = 10 ** 6
        st = self.goodreads()
        self.assertEqual((st["state"], st["errors"], st["done"], self.shelf()), ("failed", [], 0, []))
        self.assertIn("Hardcover stopped answering", st["error"])
        self.down = 0
        self.assertEqual(self.goodreads()["state"], "done")
        self.sql("UPDATE book_states SET state='reading' WHERE state='want'")
        self.goodreads()
        self.assertEqual(self.shelf(), [("Dune", "finished"), ("Emma", "reading"), ("Ulysses", "finished")])

    def test_one_title_hardcover_chokes_on_is_only_that_title(self):
        self.poison = "Emma"
        st = self.goodreads()
        self.assertEqual((st["state"], st["errors"], [t for t, _ in self.shelf()]), ("done", ["Emma"], ["Dune", "Ulysses"]))

    def test_goodreads_without_a_token_says_so(self):
        self.settings(hardcover_token="")
        main._import_goodreads(1, self.CSV)
        self.assertIn("isn't set up", main.IMPORT_STATUS[1]["error"])

    def tvtime(self):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            z.writestr("movies.json", json.dumps([{"id": {}, "title": "Heat", "is_watched": True, "watched_at": "2020-01-01T10:00:00Z"}]))
            z.writestr("shows.json", json.dumps([{"id": {"tvdb": 5}, "seasons": [
                {"number": 1, "episodes": [{"number": 1, "is_watched": True, "watched_at": "2020-01-02T10:00:00Z"}]}]}]))

        def tmdb(path, **_):
            if self.down:
                self.down -= 1
                raise DOWN
            if path.startswith("/find"):
                return {"tv_results": [{"id": 7}]}
            if "search" in path:
                return {"results": [{"id": 9, "title": "Heat"}]}
            return {"name": "Lost", "title": "Heat", "seasons": []}
        self.patch("tmdb", tmdb)
        main._import_tvtime(1, out.getvalue())
        return main.IMPORT_STATUS[1]

    def test_tv_time_waits_too_and_can_be_run_again(self):
        self.down = 4
        st = self.tvtime()
        self.assertEqual((st["state"], st["done"], st["errors"]), ("done", 2, []))
        self.patch("IMPORT_PATIENCE", 0)
        self.down = 10 ** 6
        self.assertIn("TMDB stopped answering", self.tvtime()["error"])
        self.assertEqual(self.one("SELECT (SELECT COUNT(*) FROM watches), (SELECT COUNT(*) FROM movie_states)"), (1, 1))

    def test_a_file_that_is_not_an_export_is_not_blamed_on_the_network(self):
        main._import_tvtime(1, b"not a zip")
        self.assertEqual(main.IMPORT_STATUS[1]["error"], "That file couldn't be read.")


if __name__ == "__main__":
    unittest.main()
