"""Search relevance: every source re-ranks its upstream answer by title match plus
popularity, so the thing everyone means leads instead of an exact-titled obscurity.
Run with:  python3 -m unittest discover tests"""
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ["MARQUEE_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import main  # noqa: E402

USER = {"id": 1}


def setUpModule():
    with mock.patch.object(main.threading, "Thread"):     # the tables, without the background loops
        main.startup()


def film(title, year, votes, pop, id_=None, kind="movie"):
    key = "title" if kind == "movie" else "name"
    date = "release_date" if kind == "movie" else "first_air_date"
    return {"media_type": kind, "id": id_ or abs(hash((title, year))) % 10**6, key: title,
            date: f"{year}-01-01", "vote_count": votes, "popularity": pop}


def screen(q, rows):
    main._search_cache.clear()
    with mock.patch.object(main, "tmdb", return_value={"results": rows}):
        return [(r["title"], r["year"]) for r in main.search(q, USER)["results"]]


class MatchScore(unittest.TestCase):
    def test_tiers(self):
        m = main._match_score
        self.assertEqual(m("the office", ["Office"]), 1000)          # articles don't count
        self.assertGreater(m("breaking b", ["Breaking Bad"]), m("breaking b", ["Bad Breaking"]))
        self.assertGreater(m("dune", ["Dune: Part Two"]), m("dune", ["Children of Dune"]))
        self.assertEqual(m("zzz", ["Dune"]), 0)

    def test_year_is_a_filter_not_a_word(self):
        self.assertEqual(main._split_year("dune 1984"), ("dune", "1984"))
        self.assertEqual(main._split_year("blade runner (1982)"), ("blade runner", "1982"))
        self.assertEqual(main._split_year("1984"), ("1984", None))    # the title itself


class ScreenSearch(unittest.TestCase):
    def test_famous_beats_obscure_exact_title(self):
        got = screen("dune", [film("Dune", 2009, 4, 0.6), film("Dune", 1984, 3200, 30),
                              film("Dune", 2021, 13000, 120), film("Dune: Part Two", 2024, 7000, 200)])
        self.assertEqual(got[:2], [("Dune", "2021"), ("Dune", "1984")])
        self.assertEqual(got[-1], ("Dune", "2009"))

    def test_partial_query_finds_the_famous_show(self):
        got = screen("breaking", [film("Breaking", 2022, 60, 3),
                                  film("Breaking Bad", 2008, 15000, 250, kind="tv")])
        self.assertEqual(got[0], ("Breaking Bad", "2008"))

    def test_typed_year_and_article_win(self):
        self.assertEqual(screen("dune 1984", [film("Dune", 2021, 13000, 120),
                                              film("Dune", 1984, 3200, 30)])[0], ("Dune", "1984"))
        self.assertEqual(screen("the room", [film("Room", 2015, 18000, 40),
                                             film("The Room", 2003, 1400, 12)])[0], ("The Room", "2003"))

    def test_person_brings_their_work(self):
        person = {"media_type": "person", "id": 31, "name": "Tom Hanks", "popularity": 40,
                  "known_for": [film("Forrest Gump", 1994, 27000, 80), film("Cast Away", 2000, 11000, 40)]}
        got = screen("tom hanks", [person])
        self.assertEqual(got[0], ("Forrest Gump", "1994"))

    def test_upstream_answers_are_cached(self):
        main._search_cache.clear()
        with mock.patch.object(main, "tmdb", return_value={"results": [film("Dune", 2021, 13000, 120)] * 6}) as t:
            main.search("dune", USER)
            main.search("Dune ", USER)
        self.assertEqual(t.call_count, 1)


class BookSearch(unittest.TestCase):
    def doc(self, title, author, users, id_):
        return {"document": {"id": id_, "title": title, "author_names": [author], "users_count": users,
                             "ratings_count": users // 10, "image": {"url": "x"}}}

    def books(self, q, hits):
        with mock.patch.object(main, "hc_search_rows", return_value=hits):
            return [r["title"] for r in main.books_search(q, USER)["results"]]

    def test_exact_title_beats_more_popular_prequel(self):
        got = self.books("dune messiah", [self.doc("Dune", "Frank Herbert", 25000, 1),
                                          self.doc("Dune Messiah", "Frank Herbert", 9000, 2)])
        self.assertEqual(got[0], "Dune Messiah")

    def test_author_search_ranks_their_books_by_readership(self):
        got = self.books("brandon sanderson", [self.doc("Brandon Sanderson: A Study", "Bob Critic", 20, 3),
                                               self.doc("The Way of Kings", "Brandon Sanderson", 16000, 2),
                                               self.doc("Mistborn", "Brandon Sanderson", 18000, 1)])
        self.assertEqual(got[:2], ["Mistborn", "The Way of Kings"])


class OtherSources(unittest.TestCase):
    def test_famous_game_sharing_one_word_does_not_win(self):
        # production, Dec 2026: "project hail" led with Thief: The Dark Project
        row = lambda t, n, d: {"title": t, "rating_count": n, "game_type": 0, "release_date": d, "year": int(d[:4])}
        rows = [row("Thief: The Dark Project", 420, "1998-11-30"),
                row("Project Hail Mary: Journey Among the Stars", 0, "2027-03-01")]
        rows.sort(key=lambda r: -main._gm_rank("project hail", r))
        self.assertTrue(rows[0]["title"].startswith("Project Hail Mary"))

    def test_manga_unrelated_titles_sink(self):
        main._search_cache.clear()
        m = lambda i, en, ro, pop: {"id": i, "title": {"english": en, "romaji": ro}, "popularity": pop,
                                    "coverImage": {}, "startDate": {}}
        page = {"Page": {"media": [m(1, None, "Karasu To Kuma, Soshite Sakana.", 900),
                                   m(2, "BEAR BEAR", "BEAR BEAR", 300),
                                   m(3, "The Bear & The Squirrel", "Kuma to Risu", 2000)]}}
        with mock.patch.object(main, "anilist", return_value=page):
            got = [r["title"] for r in main.manga_search("the bear", USER)["results"]]
        self.assertEqual(got[0], "The Bear & The Squirrel")
        self.assertEqual(got[-1], "Karasu To Kuma, Soshite Sakana.")

    def test_relevance_never_overwrites_the_community_score(self):
        # `score` is AniList's rating, shown as a star on every client; relevance is `rank`
        main._search_cache.clear()
        page = {"Page": {"media": [{"id": 9, "title": {"english": "Vagabond"}, "popularity": 90000,
                                    "averageScore": 89, "coverImage": {}, "startDate": {}}]}}
        with mock.patch.object(main, "anilist", return_value=page):
            r = main.manga_search("vagabond", USER)["results"][0]
        self.assertEqual(r["score"], 8.9)
        self.assertGreater(r["rank"], 1000)

    def test_half_typed_last_word_also_searches_without_it(self):
        asked = []
        main._fanout("hollow kni", lambda v, loud: asked.append((v, loud)) or [1] * 9)
        self.assertEqual(sorted(asked), [("hollow", False), ("hollow kni", True)])
        asked.clear()
        main._fanout("project hail", lambda v, loud: asked.append(v) or [1] * 9)
        self.assertEqual(asked, ["project hail"])          # a whole word: one request


if __name__ == "__main__":
    unittest.main()
