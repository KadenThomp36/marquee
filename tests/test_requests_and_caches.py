"""What the server accepts from clients, and what it remembers from other services: bad
input is refused whole, and an outage is never cached as "nothing found".
Run with:  python3 -m unittest discover tests"""
import asyncio
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest import mock

os.environ["MARQUEE_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import httpx  # noqa: E402
import main  # noqa: E402
from fastapi import HTTPException, Request, Response  # noqa: E402


def request(body=None, forwarded=(), peer="127.0.0.1"):
    async def receive():
        return {"type": "http.request", "body": json.dumps(body or {}).encode(), "more_body": False}
    return Request({"type": "http", "method": "POST", "path": "/", "query_string": b"",
                    "headers": [(b"x-forwarded-for", f.encode()) for f in forwarded],
                    "client": (peer, 1234)}, receive)


class Database(unittest.TestCase):
    """A fresh, fully migrated database per test, without the background loops."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = tmp.name
        patch = mock.patch.multiple(main, DATA=tmp.name, DB_PATH=os.path.join(tmp.name, "marquee.db"))
        patch.start()
        self.addCleanup(patch.stop)
        with mock.patch.object(main.threading, "Thread"):
            main.startup()
        self.sql("INSERT INTO users(id,username,pass,is_admin,created_at) VALUES(1,'ann',?,1,'2026-01-01')",
                 main.hash_pw("secret"))
        self.user = dict(self.sql("SELECT * FROM users")[0])

    def sql(self, query, *args):
        with main.db() as con:
            return con.execute(query, args).fetchall()

    def assertRefused(self, status, fn, *args, **kw):
        with self.assertRaises(HTTPException) as caught:
            got = fn(*args, **kw)
            if asyncio.iscoroutine(got):
                asyncio.run(got)
        self.assertEqual(caught.exception.status_code, status)


class LoginLimit(Database):
    def setUp(self):
        super().setUp()
        main._login_fails.clear()
        self.addCleanup(main._login_fails.clear)

    def attempt(self, forwarded, password="wrong"):
        return main.login(request({"username": "ann", "password": password}, forwarded), Response())

    def test_a_made_up_address_does_not_reset_the_count(self):
        for i in range(main.LOGIN_MAX_FAILS):
            self.assertRefused(401, self.attempt, [f"10.0.0.{i}, 203.0.113.9"])
        self.assertRefused(429, self.attempt, ["10.0.0.99, 203.0.113.9"])
        self.assertEqual(asyncio.run(self.attempt(["203.0.113.10"], "secret"))["username"], "ann")

    def test_address_is_the_last_hop_else_the_peer(self):
        self.assertEqual(main._client_ip(request(forwarded=["1.1.1.1", "2.2.2.2"])), "2.2.2.2")
        self.assertEqual(main._client_ip(request(peer="192.168.1.5")), "192.168.1.5")

    def test_old_failures_are_forgotten(self):
        main._login_fails["198.51.100.1"] = [main.time.time() - 601]
        self.assertRefused(401, self.attempt, ["203.0.113.9"])
        self.assertEqual(list(main._login_fails), ["203.0.113.9"])


class LockedOnce:
    """A connection whose first statement finds the database locked."""

    def __init__(self, con):
        self.con, self.locked = con, True

    def execute(self, *args):
        if self.locked:
            self.locked = False
            raise sqlite3.OperationalError("database is locked")
        return self.con.execute(*args)


class PruneSessions(Database):
    def setUp(self):
        super().setUp()
        now = datetime.now()
        old = (now - timedelta(days=60)).isoformat()
        for token, seen in (("active", now.isoformat()), ("idle", (now - timedelta(days=40)).isoformat())):
            self.sql("INSERT INTO sessions(token,user_id,created_at,last_seen) VALUES(?,1,?,?)", token, old, seen)

    def tokens(self):
        return [r["token"] for r in self.sql("SELECT token FROM sessions ORDER BY token")]

    def test_only_idle_sessions_go(self):
        with main.db() as con:
            main.prune_dead_sessions(con)
        self.assertEqual(self.tokens(), ["active"])

    def test_a_locked_database_deletes_nothing(self):
        with main.db() as con, self.assertRaises(sqlite3.OperationalError):
            main.prune_dead_sessions(LockedOnce(con))
        self.assertEqual(self.tokens(), ["active", "idle"])


class WatchTotals(Database):
    def test_all_time_and_between_dates(self):
        self.sql("INSERT INTO shows(id,title,avg_runtime) VALUES(1,'A',25),(2,'B',NULL)")
        self.sql("INSERT INTO episodes(show_id,season,number,runtime) VALUES(1,1,1,50),(1,1,2,NULL)")
        self.sql("""INSERT INTO watches(user_id,show_id,season,number,watched_at) VALUES
            (1,1,1,1,'2025-05-01T20:00:00'),(1,1,1,2,'2026-05-01T20:00:00'),(1,2,1,1,'2026-05-02T20:00:00')""")
        self.sql("INSERT INTO movies(id,title,runtime) VALUES(1,'C',90),(2,'D',NULL),(3,'E',100)")
        self.sql("""INSERT INTO movie_states(user_id,movie_id,state,watched_at) VALUES
            (1,1,'watched','2026-05-03T20:00:00'),(1,2,'watched',NULL),(1,3,'watchlist',NULL)""")
        with main.db() as con:
            def totals(*bounds):
                return [tuple(r) for r in main.watch_totals(con, 1, *bounds)]
            self.assertEqual(totals(), [(3, 50 + 25 + 30), (2, 90 + 110)])
            self.assertEqual(totals("2026-01-01", "2026-12-31T23:59:59"), [(2, 25 + 30), (1, 90)])


class ClientInput(Database):
    def test_reorder_is_all_or_nothing(self):
        for pos, item in enumerate((11, 12)):
            self.sql("INSERT INTO favorites(user_id,item_type,item_id,position,created_at) VALUES(1,'show',?,?,'')",
                     item, pos)

        def order():
            return [r["item_id"] for r in self.sql("SELECT item_id FROM favorites ORDER BY position, item_id")]
        self.assertRefused(400, main.favorites_reorder,
                           request({"order": [["show", 12], ["show", 11], ["show", "x"]]}), self.user)
        self.assertEqual(order(), [11, 12])
        asyncio.run(main.favorites_reorder(request({"order": [["show", 12], ["show", 11]]}), self.user))
        self.assertEqual(order(), [12, 11])

    def test_username_needs_two_characters(self):
        for name in ("   ", " a "):
            self.assertRefused(400, main.update_profile,
                               request({"display_name": "Changed", "username": name}), self.user)
        row = self.sql("SELECT username, display_name FROM users")[0]
        self.assertEqual(tuple(row), ("ann", None))
        asyncio.run(main.update_profile(request({"username": " bo "}), self.user))
        self.assertEqual(self.sql("SELECT username FROM users")[0]["username"], "bo")

    def test_review_of_an_unknown_type_is_refused(self):
        self.assertRefused(400, main.post_review, "tv", 5, request({"rating": 8}), self.user)
        self.assertEqual(self.sql("SELECT * FROM reviews"), [])
        asyncio.run(main.post_review("show", 5, request({"rating": 8}), self.user))
        self.assertEqual(self.sql("SELECT rating FROM reviews")[0]["rating"], 8)

    def test_rating_never_rounds_to_zero(self):
        for bad in (0.4, 0.5, 0, 11, "nan"):
            self.assertRefused(400, main.rating_or_none, bad)
        self.assertEqual(main.rating_or_none(1), 1)
        self.assertEqual(main.rating_or_none(0.5, real=True), 0.5)

    def test_film_rating_is_cleared_only_by_an_explicit_null(self):
        self.sql("INSERT INTO movies(id,title) VALUES(5,'Heat')")

        def rating(**body):
            asyncio.run(main.movie_state(5, request({"state": "watched", **body}), self.user))
            return self.sql("SELECT rating FROM movie_states")[0]["rating"]
        self.assertEqual(rating(rating=8), 8)
        self.assertEqual(rating(), 8)
        self.assertIsNone(rating(rating=None))

    def test_quick_add_checks_its_input(self):
        self.sql("INSERT INTO movies(id,title) VALUES(5,'Heat')")
        self.sql("INSERT INTO shows(id,title) VALUES(7,'Lost')")

        def add(**body):
            return main.add(request(body), self.user)
        for bad in ({"type": "movie", "id": 5, "state": "foo"}, {"type": "movie", "id": 5, "state": "none"},
                    {"type": "movie"}, {"type": "movie", "id": "x"}, {"id": 5}, {"type": "person", "id": 5}):
            self.assertRefused(400, add, **bad)
        self.assertEqual(self.sql("SELECT * FROM movie_states"), [])
        for sent, stored in (({}, "watchlist"), ({"state": None}, "watchlist"), ({"state": "watched"}, "watched")):
            asyncio.run(add(type="movie", id=5, **sent))
            self.assertEqual(self.sql("SELECT state FROM movie_states")[0]["state"], stored)
        asyncio.run(add(type="show", id=7, state=None))
        self.assertEqual(self.sql("SELECT show_id FROM follows")[0]["show_id"], 7)

    def test_custom_episode_dates(self):
        self.sql("INSERT INTO shows(id,title) VALUES(7,'Fan Edit')")

        def add(**body):
            return main.add_custom_episodes(7, request({"season": 1, "count": 1, **body}), self.user)
        for bad in ({"air_date": "12/25"}, {"air_date": "2026-1-5"}, {"air_date": 5},
                    {"season": None}, {"season": "x"}, {"count": "x"}):
            self.assertRefused(400, add, **bad)
        for good in ("2026-01-05", "2026-01-06T20:00:00", ""):
            asyncio.run(add(air_date=good))
        self.assertEqual([r["air_date"] for r in self.sql("SELECT air_date FROM episodes ORDER BY number")],
                         ["2026-01-05", "2026-01-06", main.today()])


@unittest.skipUnless(main.PUSH_OK, "web push libraries not installed")
class VapidKey(Database):
    def test_file_follows_the_database(self):
        path = os.path.join(self.data, "vapid_private.pem")
        with open(path, "w") as f:
            f.write("key from another database")
        main.ensure_vapid()
        with open(path) as f:
            self.assertEqual(f.read(), self.sql("SELECT value FROM settings WHERE key='vapid_private_pem'")[0][0])
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)


class ReadCache(unittest.TestCase):
    def setUp(self):
        main._read_cache.clear()
        self.addCleanup(main._read_cache.clear)

    def test_expired_entries_are_dropped(self):
        with mock.patch.object(main.time, "time", return_value=1000) as clock:
            main._cached_get("short", lambda: "x")
            main._cached_get("long", lambda: "y", ttl=main.READ_CACHE_TTL * 2)
            clock.return_value += main.READ_CACHE_TTL
            main._cached_get("new", lambda: "z")
            self.assertEqual(main._cached_get("long", lambda: "refetched"), "y")
        self.assertEqual(set(main._read_cache), {"long", "new"})

    def test_hardcover_outage_is_not_remembered(self):
        author = {"search": {"results": {"hits": [{"document": {"id": "3", "name": "Frank Herbert"}}]}}}
        books = {"authors": [{"id": 3, "name": "Frank Herbert"}], "books": [{"id": 9, "title": "Dune"}]}
        with mock.patch.object(main, "hardcover", side_effect=[None, author, None, books]):
            self.assertEqual(main.hc_bibliography("Author", "Frank Herbert"), (None, []))
            self.assertEqual(main.hc_bibliography("Author", "Frank Herbert")[1], [])
            self.assertEqual(main.hc_bibliography("Author", "Frank Herbert")[1][0]["title"], "Dune")

    def test_hardcover_finding_nobody_is_remembered(self):
        nobody = {"search": {"results": {"hits": []}}}
        with mock.patch.object(main, "hardcover", return_value=nobody) as hc:
            main.hc_entity("Author", "Nobody")
            main.hc_entity("Author", "Nobody")
        self.assertEqual(hc.call_count, 1)

    def test_tmdb_outage_is_not_an_empty_gallery(self):
        art = {"posters": [{"file_path": "/a.jpg"}], "backdrops": []}
        with mock.patch.object(main, "tmdb", side_effect=[None, art]):
            self.assertEqual(main.item_images("movie", 1, {"id": 1})["count"], 0)
            self.assertEqual(main.item_images("movie", 1, {"id": 1})["count"], 1)

    def test_blank_author_matches_on_title(self):
        doc = {"id": 9, "title": "Dune", "author_names": ["Frank Herbert"]}
        with mock.patch.object(main, "hc_search_rows", return_value=[{"document": doc}]):
            self.assertEqual(main.hc_best("Dune", " "), doc)


class WatchProviders(Database):
    def test_only_a_real_answer_is_kept_for_the_week(self):
        netflix = {"results": {"US": {"flatrate": [{"provider_id": 8, "provider_name": "Netflix"}]}}}
        nowhere = {"results": {}}
        for item, answer, found in ((1, netflix, True), (2, nowhere, False)):
            with mock.patch.object(main, "tmdb", side_effect=[None, httpx.ConnectError("down"), answer]) as tmdb:
                got = [main.watch_providers("movie", item, self.user)["has_any"] for _ in range(4)]
            self.assertEqual(got, [False, False, found, found])
            self.assertEqual(tmdb.call_count, 3)


class Shelf(Database):
    def setUp(self):
        super().setUp()
        main._read_cache.clear()
        self.addCleanup(main._read_cache.clear)

    def book(self, bid, **cols):
        cols = {"id": bid, "title": f"Book {bid}", **cols}
        self.sql(f"INSERT INTO books({','.join(cols)}) VALUES({','.join('?' * len(cols))})", *cols.values())

    def shelve(self, uid, bid, state, progress):
        self.sql("INSERT INTO book_states(user_id,book_id,state,progress) VALUES(?,?,?,?)",
                 uid, bid, state, progress)

    def progress(self):
        return [r["progress"] for r in self.sql("SELECT progress FROM book_states ORDER BY user_id")]

    def test_series_sweep_runs_once_and_only_for_books_never_looked_up(self):
        self.book(1, olid="OL1W", series="")
        self.shelve(1, 1, "want", 0)
        with mock.patch.object(main.threading, "Thread") as thread:
            main.reading(self.user)
            thread.assert_not_called()
            self.book(2, olid="OL2W")
            self.shelve(1, 2, "want", 0)
            main.reading(self.user)
            main.reading(self.user)
            self.assertEqual(thread.call_count, 1)
        with mock.patch.object(main, "openlibrary", return_value={}), mock.patch.object(main.time, "sleep"):
            thread.call_args.kwargs["target"]()
        self.assertFalse(main._series_bg.locked())
        self.assertEqual(self.sql("SELECT series FROM books WHERE id=2")[0]["series"], "")

    def number_series(self, second_book):
        """Three books of a series, the second answered by `second_book`; the numbers they got."""
        def post(url, json, **_):
            bid = json["variables"]["id"]
            books = second_book() if bid == 2 else [
                {"id": bid, "title": "x", "book_series": [{"position": bid, "series": {"name": "Dune"}}]}]
            return httpx.Response(200, json={"data": {"books": books}}, request=httpx.Request("POST", url))
        for bid in (1, 2, 3):
            self.book(bid, hardcover_id=bid, series="Dune")
        with mock.patch.object(main, "_hc_token", return_value="x"), \
                mock.patch.dict(main._hc_breaker, down_until=0.0), \
                mock.patch.object(main.time, "sleep"), mock.patch.object(main._http, "post", post):
            main._backfill_series_pos()
        return [r["series_pos"] for r in self.sql("SELECT series_pos FROM books ORDER BY id")]

    def test_a_book_hardcover_dropped_does_not_stop_the_numbering(self):
        self.assertEqual(self.number_series(lambda: []), [1, None, 3])

    def test_a_hardcover_outage_stops_the_numbering(self):
        self.assertEqual(self.number_series(mock.Mock(side_effect=httpx.ConnectError("down"))), [1, None, None])

    def test_an_open_library_outage_leaves_the_series_unknown(self):
        self.sql("INSERT INTO books(id, olid, title) VALUES(901, 'OL901W', 'Gone'), (902, 'OL902W', 'Down')")
        main._series_bg.acquire()
        with mock.patch.object(main, "openlibrary", side_effect=[{}, None]), \
                mock.patch.object(main, "_series_name", return_value=None), mock.patch.object(main.time, "sleep"):
            main._backfill_series()
        self.assertEqual([r["series"] for r in self.sql("SELECT series FROM books WHERE id IN (901, 902) ORDER BY id")],
                         ["", None])

    def test_a_steam_miss_is_not_kept_when_igdb_drops_mid_lookup(self):
        for search, kept in ((None, 0), ([], 1)):
            with main.db() as con, mock.patch.object(main, "igdb", side_effect=[[], search]):
                self.assertIsNone(main.steam_game_id(con, 77, "Some Game"))
                self.assertEqual(con.execute("SELECT COUNT(*) FROM game_external WHERE ext='77'").fetchone()[0], kept)

    def test_finished_progress_is_never_the_raw_page_count(self):
        for hc_id, pages, want in ((1, "lots", 0), (2, 320, 320), (3, "320", 320)):
            item = {**main._scrub_book_item({"hc_id": hc_id, "title": f"Book {hc_id}"}), "series_pos": None}
            with mock.patch.object(main, "hc_book_by_id", return_value=item):
                bid = asyncio.run(main.books_add(
                    request({"hc_id": hc_id, "state": "finished", "pages": pages}), self.user))["id"]
            self.assertEqual(self.sql("SELECT progress FROM book_states WHERE book_id=?", bid)[0][0], want)

    def test_an_old_open_library_book_is_added_by_its_olid(self):
        self.book(1, olid="OL1W", pages=300)
        got = asyncio.run(main.books_add(request({"olid": "OL1W", "state": "finished"}), self.user))
        self.assertEqual(got["id"], 1)
        self.assertEqual(self.progress(), [300])
        self.assertRefused(404, main.books_add, request({"olid": "OL2W"}), self.user)
        self.assertRefused(400, main.books_add, request({"title": "Book"}), self.user)

    def test_malformed_numbers_are_refused(self):
        self.book(1)
        self.shelve(1, 1, "reading", 0)
        self.assertRefused(400, main.manga_add, request({"id": "abc"}), self.user)
        self.assertRefused(400, main.book_rematch, 1, request({"hc_id": "x"}), self.user)
        self.sql("""INSERT INTO reading_sessions(id,user_id,kind,item_id,started_at,ended_at)
            VALUES(1,1,'book',1,'2026-01-01T20:00:00','2026-01-01T20:30:00')""")
        self.assertRefused(400, main.edit_session, 1, request({"minutes": "x"}), self.user)
        asyncio.run(main.edit_session(1, request({"minutes": 45}), self.user))
        self.assertEqual(self.sql("SELECT ended_at FROM reading_sessions")[0][0], "2026-01-01T20:45:00")

    def test_story_end_moves_everyones_finish(self):
        self.book(1, pages=400)
        for uid, state, progress in ((1, "finished", 400), (2, "finished", 400),
                                     (3, "finished", 350), (4, "reading", 400)):
            self.shelve(uid, 1, state, progress)
        asyncio.run(main.book_set_end(1, request({"end_page": 380}), self.user))
        self.assertEqual(self.progress(), [380, 380, 350, 400])
        main._update_reading_state("book", 1, {"state": "finished", "progress": 370, "end_page": 370}, 1)
        self.assertEqual(self.progress(), [370, 370, 350, 400])

    def test_folio_finding_the_end_moves_everyones_finish(self):
        self.book(1, pages=400)
        for uid in (1, 2):
            self.shelve(uid, 1, "finished", 400)
        with main.db() as con:
            main._folio_apply(con, 1, None, "c1", 1, main._folio_parse(
                {"started_at": "2026-01-01T20:00:00", "ended_at": "2026-01-01T20:30:00", "content_end": 0.9}))
        self.assertEqual(self.progress(), [360, 360])

    def test_session_source_names_the_app(self):
        for agent, want in (("okhttp/5.5.1", "Android"), ("Marquee/3 CFNetwork/1 Darwin/25", "iPhone"),
                            ("Mozilla/5.0 (Linux; Android 16) Chrome/140", "Web")):
            req = Request({"type": "http", "headers": [(b"user-agent", agent.encode())]})
            self.assertEqual(main._ses_source({"source": main.client_source(req)})[1], want)

    def test_recap_and_history_count_folios_active_time(self):
        self.book(1)
        self.sql("UPDATE users SET features='{\"books\": 1}'")
        self.sql("""INSERT INTO reading_sessions(user_id,kind,item_id,started_at,ended_at,start_pos,end_pos,source,active_seconds)
            VALUES(1,'book',1,'2026-01-01T20:00:00','2026-01-01T23:00:00',0,40,'folio',1800),
                  (1,'book',1,'2026-01-01T10:00:00','2026-01-01T10:15:00',40,50,'web',NULL)""")
        with main.db() as con:
            user = dict(con.execute("SELECT * FROM users").fetchone())
            self.assertEqual(main.recap_reading(con, 1, 2026)["minutes"], 45)
            self.assertEqual(main.reading_history(con, user)["items"][0]["minutes"], 45)

    def test_stats_level_only_check_ins_across_a_gap(self):
        def day(ago, clock):
            return f"{(datetime.now() - timedelta(days=ago)).date()}T{clock}"
        for bid, end, source, active in ((1, "20:00:00", "web", None), (2, "20:01:30", "web", None),
                                         (3, "20:00:30", "folio", 30)):
            self.book(bid)
            self.shelve(1, bid, "reading", 50)
            self.sql("""INSERT INTO reading_sessions(user_id,kind,item_id,started_at,ended_at,start_pos,end_pos,source,active_seconds)
                VALUES(1,'book',?1,?2,?2,0,10,'web',NULL),(1,'book',?1,?3,?4,10,50,?5,?6)""",
                     bid, day(9, "20:00:00"), day(5, "20:00:00"), day(5, end), source, active)
        units = [u for _, u in main.compute_reading_stats(1)["books"]["daily30"]]
        self.assertEqual(units[-10:-4], [30, 10, 10, 10, 90, 0])

    def test_one_bad_row_does_not_end_a_goodreads_import(self):
        def match(title, author):
            if title == "Broken":
                raise ValueError("odd document")
            return {"title": title}
        rows = "Title,Author,Exclusive Shelf\nBroken,A,read\nDune,Frank Herbert,read\n"
        with mock.patch.object(main, "hc_best", match), \
                mock.patch.object(main, "_hc_row", lambda doc: {**main._scrub_book_item(doc), "hc_id": 9, "series_pos": None}):
            main._import_goodreads(1, rows.encode())
        status = main.IMPORT_STATUS.pop(1)
        self.assertEqual((status["state"], status["done"], status["errors"]), ("done", 2, ["Broken"]))
        self.assertEqual([r["title"] for r in self.sql(
            "SELECT title FROM books JOIN book_states ON book_id=books.id")], ["Dune"])

    def test_folio_session_for_an_unknown_book_is_not_retried(self):
        self.sql("INSERT INTO folio_settings(user_id,enabled) VALUES(1,1)")
        out = main._folio_batch_work(1, None, {}, [
            {"client_id": "a", "book_id": 99999,
             "started_at": "2026-01-01T20:00:00", "ended_at": "2026-01-01T20:30:00"}])
        self.assertEqual([(r["client_id"], r["retry"]) for r in out["rejected"]], [("a", False)])


class PlexWebhooks(Database):
    """A play a webhook records is announced like one the poll finds, once."""

    def setUp(self):
        super().setUp()
        self.sql("UPDATE users SET plex_username='ann'")
        self.sql("INSERT INTO settings(key,value) VALUES('webhook_secret','s'), ('show_aliases','{\"70\": 7}')")
        self.sql("INSERT INTO notif_prefs(user_id,type,enabled) VALUES(1,'plex',1)")
        self.sql("INSERT INTO movies(id,title) VALUES(5,'Heat')")
        self.sql("INSERT INTO shows(id,title) VALUES(7,'Lost')")
        self.sql("INSERT INTO episodes(show_id,season,number,air_date) VALUES(7,1,1,'2004-09-22')")
        patch = mock.patch.object(main, "deliver_push")
        patch.start()
        self.addCleanup(patch.stop)

    def native(self, **metadata):
        payload = {"event": "media.scrobble", "Account": {"title": "ann"}, "Metadata": metadata}
        return asyncio.run(main.plex_native_webhook(mock.Mock(
            query_params={"secret": "s"}, form=mock.AsyncMock(return_value={"payload": json.dumps(payload)}))))

    def tautulli(self, **body):
        return asyncio.run(main.tautulli(mock.Mock(
            query_params={"secret": "s"}, json=mock.AsyncMock(return_value={"user": "ann", **body}))))

    def links(self):
        return [r["link"] for r in self.sql("SELECT link FROM notifications ORDER BY id")]

    def seasons(self):
        return [tuple(r) for r in self.sql("SELECT show_id, season FROM milestones")]

    def test_native_plex(self):
        film = {"type": "movie", "Guid": [{"id": "tmdb://5"}]}
        self.assertEqual([self.native(**film), self.native(**film)], [{"ok": True}, {"ok": False}])
        with mock.patch.object(main, "tmdb", return_value={"results": [{"id": 70}]}):
            self.assertEqual(self.native(type="episode", grandparentTitle="Lost", parentIndex=1, index=1), {"ok": True})
        self.assertEqual(self.links(), ["movie/5", "show/7/e/1/1"])
        self.assertEqual(self.seasons(), [(7, 1)])

    def test_tautulli(self):
        for _ in range(2):
            self.assertEqual(self.tautulli(media_type="movie", guid="tmdb://5"), {"ok": True, "marked": "movie 5"})
            self.assertEqual(self.tautulli(media_type="episode", guid="tmdb://70", season=1, episode=1),
                             {"ok": True, "marked": "s1e1 of 7"})
        self.assertEqual(self.links(), ["movie/5", "show/7/e/1/1"])
        self.assertEqual(self.seasons(), [(7, 1)])

    def test_poll(self):
        self.sql("UPDATE users SET plex_token='t'")
        history = [{"type": "movie", "accountID": 1, "ratingKey": "50", "viewedAt": 1700000000},
                   {"type": "episode", "accountID": 1, "grandparentKey": "/library/metadata/700",
                    "parentIndex": 1, "index": 1, "viewedAt": 1700000001}]
        with mock.patch.object(main, "plex_account_map", return_value={1: "ann"}), \
                mock.patch.object(main, "plex_get", return_value={"MediaContainer": {"Metadata": history}}), \
                mock.patch.dict(main._plex_meta_cache, {"50": 5, "700": 70}):
            main.plex_poll_once()
        self.assertEqual(sorted(self.links()), ["movie/5", "show/7/e/1/1"])
        self.assertEqual(self.seasons(), [(7, 1)])


class BookFinder(Database):
    """What a book request says when Shelfmark lets it down."""

    COPY = {"source": "libgen", "source_id": "libgen:1", "title": "Dune Frank Herbert", "format": "epub",
            "size_bytes": 1_000_000, "protocol": "http"}

    def find(self, answers, queue=None):
        """Run one request; `answers` maps a source (or 'all', 'wider') to its successive answers."""
        self.sql("INSERT OR REPLACE INTO settings(key,value) VALUES('shelfmark_url','http://shelf')")
        self.sql("""INSERT OR REPLACE INTO book_requests(id,user_id,provider_id,title,author,state)
            VALUES(1,1,'OL1W','Dune','Frank Herbert','finding')""")

        def call(method, path, base=None, timeout=20, params=None, **kw):
            if method == "POST":
                return queue
            source = params.get("source") or ("wider" if "expand_search" in params else "all")
            got = answers.get(source, [[]]).pop(0)
            if isinstance(got, Exception):
                raise got
            return {"releases": got}
        with mock.patch.object(main, "sm_call", call), mock.patch.object(main.time, "sleep"):
            main._sm_find(1)
        return tuple(self.sql("SELECT state, message FROM book_requests")[0])

    def test_libgen_is_still_asked_when_the_wider_search_fails(self):
        dropped = httpx.RemoteProtocolError("dropped")
        for wider in ([dropped, dropped], [dropped, httpx.ConnectError("down")], [httpx.ConnectError("down")]):
            got = self.find({"wider": wider, "libgen": [[self.COPY]]}, queue={"status": "queued"})
            self.assertEqual(got, ("downloading", "Queued"))

    def test_libgen_is_still_asked_when_the_first_search_keeps_dropping(self):
        for dropped in (httpx.RemoteProtocolError("dropped"), httpx.ReadError("reset")):
            got = self.find({"all": [dropped] * 3, "libgen": [[self.COPY]]}, queue={"status": "queued"})
            self.assertEqual(got, ("downloading", "Queued"))

    def test_an_outage_is_not_no_copies_found(self):
        dropped = httpx.RemoteProtocolError("dropped")
        state, message = self.find({"wider": [dropped, dropped]})
        self.assertEqual(state, "failed")
        self.assertIn("Couldn't reach", message)
        self.assertIn("No copies found", self.find({"wider": [dropped, []]})[1])

    def test_a_refusal_says_why(self):
        got = self.find({"libgen": [[self.COPY]]}, queue={"status": "error", "error": "Queue is full"})
        self.assertEqual(got, ("failed", "The downloader didn't take it: Queue is full"))

    def test_a_fault_of_our_own_is_not_blamed_on_the_network(self):
        with mock.patch.object(main, "sm_rank_releases", side_effect=KeyError("source_id")), \
                self.assertLogs(main.log, "ERROR"):
            state, message = self.find({})
        self.assertEqual(state, "failed")
        self.assertNotIn("reach", message)


class ExternalReviews(Database):
    def setUp(self):
        super().setUp()
        main._ext_cache.clear()
        main._trakt_id_cache.clear()
        self.addCleanup(main._ext_cache.clear)
        self.addCleanup(main._trakt_id_cache.clear)
        self.down = set()
        self.calls = 0
        for target, name, fake in ((main.httpx, "get", self.trakt), (main, "tmdb", self.tmdb)):
            patch = mock.patch.object(target, name, fake)
            patch.start()
            self.addCleanup(patch.stop)

    def trakt(self, url, **_):
        self.calls += 1
        part = url.rsplit("/", 1)[-1]
        body = [{"movie": {"ids": {"trakt": 77}}}] if "/search/" in url else \
            [{"id": part, "comment": part, "user": {"username": "bo"}}]
        status = 503 if part in self.down or "trakt" in self.down else 200
        return httpx.Response(status, json=body, request=httpx.Request("GET", url))

    def tmdb(self, path):
        return None if "tmdb" in self.down else {"results": [{"author": "cy", "content": "tmdb"}]}

    def bodies(self):
        return sorted(r["body"] for r in main.external_reviews("movie", 5, self.user)["reviews"])

    def configure(self):
        self.sql("INSERT INTO settings(key,value) VALUES('trakt_client_id','x')")

    def test_outages_show_the_rest_and_are_asked_again(self):
        self.configure()
        for down, got in (("trakt", ["tmdb"]), ("newest", ["likes", "tmdb"]), ("tmdb", ["likes", "newest"])):
            self.down = {down}
            self.assertEqual(self.bodies(), got)
        self.down = set()
        self.assertEqual(self.bodies(), ["likes", "newest", "tmdb"])

    def test_myanimelist_outage_is_asked_again(self):
        self.sql("INSERT INTO shows(id,title,genres) VALUES(7,'Frieren','Animation')")
        for status, got in ((503, ["tmdb"]), (200, ["mal", "tmdb"])):
            answer = httpx.Response(status, json={"data": [{"mal_id": 1, "review": "mal"}]},
                                    request=httpx.Request("GET", "https://api.jikan.moe"))
            with mock.patch.object(main.httpx, "get", return_value=answer):
                reviews = main.external_reviews("show", 7, self.user)["reviews"]
            self.assertEqual(sorted(r["body"] for r in reviews), got)

    def test_full_answer_is_cached(self):
        self.configure()
        self.bodies()
        before = self.calls
        self.bodies()
        self.assertEqual(self.calls, before)

    def test_trakt_id_is_found_once_trakt_is_set_up(self):
        self.assertIsNone(main.trakt_id_for(5, "movie"))
        self.configure()
        self.assertEqual(main.trakt_id_for(5, "movie"), 77)


if __name__ == "__main__":
    unittest.main()
