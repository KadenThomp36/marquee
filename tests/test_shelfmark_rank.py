"""Book-request ranking, ported from Folio's RankReleasesTest. Most release titles are real
Prowlarr results. Run with:  python3 -m unittest discover tests"""
import os
import sys
import tempfile
import unittest

os.environ["MARQUEE_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import main  # noqa: E402


def rel(title, size, seeders, fmt=""):
    return {"source_id": title, "title": title, "size_bytes": size, "format": fmt or None,
            "seeders": seeders, "protocol": "usenet" if seeders is None else "torrent"}


def best(title, authors, *rs):
    ranked = main.sm_rank_releases(list(rs), title, authors)
    return ranked[0][1]["title"] if ranked else None


DUNE = ("Dune", ["Frank Herbert"])
HAIL_MARY = ("Project Hail Mary", ["Andy Weir"])
PRIDE = ("Pride and Prejudice", ["Jane Austen"])
FRANK = ("Frankenstein; or, The Modern Prometheus", ["Mary Shelley"])


class RankReleases(unittest.TestCase):
    def test_dune_picks_the_novel_not_sequels_packs_or_movies(self):
        self.assertEqual("Dune by Frank Herbert EPUB", best(*DUNE,
            rel("All Dune books + short stories + extras ePUB", 20_800_000, 284),
            rel("Dune Audiobooks - m4b full collection 2023", 20_300_000_000, 187),
            rel("Dune by Frank Herbert EPUB", 949_000, 131),
            rel("Frank Herbert - Dune Messiah 2008 Retail EPUB eBook-BitBook", 375_000, 82),
            rel("Duna Parte 2 2024 Dune Part Two 1080p x264 DUAL AlienVolt", 3_500_000_000, 66),
            rel("Frank Herbert God Emperor Of Dune 2014 RETAiL ePub eBook-LiBRiCiDE", 1_100_000, 58),
            rel("Dune series by Brian Herbert EPUB", 11_100_000, 43)))

    def test_retail_group_release_of_the_right_book_is_acceptable(self):
        self.assertEqual("Frank Herbert - Dune 2003 Retail EPUB eBook-BitBook", best(*DUNE,
            rel("Frank Herbert - Dune 2003 Retail EPUB eBook-BitBook", 1_500_000, 98),
            rel("Frank Herbert - Children Of Dune 2008 Retail EPUB eBook-BitBook", 569_000, 76)))

    def test_hail_mary_prefers_epub_over_audiobook_and_azw3(self):
        self.assertEqual("Project Hail Mary by Andy Weir EPUB", best(*HAIL_MARY,
            rel("Andy Weir Project Hail Mary", 444_500_000, 268),
            rel("Project Hail Mary by Andy Weir AZW3", 4_600_000, 127),
            rel("Project Hail Mary by Andy Weir EPUB", 9_400_000, 387)))

    def test_pride_skips_variations_parodies_and_mp3(self):
        ranked = main.sm_rank_releases([
            rel("[non fiction] Pride  Prejudice and Punditry  The Essential Shashi Tharoor by Shashi Tharoor MOB", 2_400_000, 14),
            rel("Tact  A Pride and Prejudice Variation by Jeannie Peneaux EPUB", 268_000, 7),
            rel("Pride Prejudice and Zombies (Trilogy) - spanikopita", 8_000_000, 5),
            rel("Pride and Prejudice, Jane Austen [MP3 with Text]", 614_000_000, 3),
            rel("Pride and Prejudice - Jane Austen - eBook [EPUB, MOBI]", 786_000, 9),
            rel("Jane Austen - Pride and Prejudice (Penguin Classics) (epub,mobi)", 3_000_000, 40)], *PRIDE)
        titles = [r["title"] for _, r in ranked]
        self.assertEqual(["Pride and Prejudice - Jane Austen - eBook [EPUB, MOBI]",
                          "Jane Austen - Pride and Prejudice (Penguin Classics) (epub,mobi)"], titles[:2])
        self.assertNotIn("Pride and Prejudice, Jane Austen [MP3 with Text]", titles)

    def test_audiobooks_small_enough_to_be_ebooks_are_rejected(self):
        self.assertIsNotNone(main.sm_score_release(rel("Dune - Frank Herbert", 40_000_000, 9), *DUNE))
        for r in (rel("Dune - Frank Herbert", 40_000_000, 9, fmt="m4b"),
                  rel("Dune - Frank Herbert [MP3 with Text]", 40_000_000, 9),
                  rel("Dune Audiobook - Frank Herbert", 40_000_000, 9),
                  rel("Dune - Frank Herbert (Unabridged)", 40_000_000, 9),
                  rel("Dune - Frank Herbert 64 kbps", 40_000_000, 9)):
            with self.subTest(title=r["title"], format=r["format"]):
                self.assertIsNone(main.sm_score_release(r, *DUNE))

    def test_subtitles_dont_have_to_appear_in_the_release(self):
        self.assertEqual("Frankenstein", main.sm_main_title(FRANK[0]))
        self.assertEqual("Dungeon Crawler Carl", main.sm_main_title("Dungeon Crawler Carl: A LitRPG/Gamelit Adventure"))
        self.assertEqual("Frankenstein - Mary Shelley (epub)", best(*FRANK,
            rel("Frankenstein - Mary Shelley (epub)", 500_000, 20),
            rel("Frankenstein Audiobook - Mary Shelley", 300_000_000, 40)))

    def test_edition_packs_lose_to_a_single_copy(self):
        self.assertEqual("Frankenstein by Mary Shelley EPUB", best(*FRANK,
            rel("Mary Shelley - Frankenstein or The Modern Prometheus (3 editions ...", 22_100_000, 30),
            rel("Frankenstein by Mary Shelley EPUB", 450_000, 4)))
        self.assertEqual("Dune by Frank Herbert EPUB", best(*DUNE,
            rel("Dune Book 1-3 by Frank Herbert EPUB", 3_000_000, 284),
            rel("Dune by Frank Herbert EPUB", 949_000, 12)))

    def test_dead_torrents_and_wrong_books_are_rejected_or_last(self):
        self.assertIsNone(main.sm_score_release(rel("The Martian by Andy Weir EPUB", 2_000_000, 300), *HAIL_MARY))
        # one seeder on a worse format still beats a dead EPUB
        self.assertEqual("Dune by Frank Herbert AZW3", best(*DUNE,
            rel("Dune by Frank Herbert EPUB", 949_000, 0),
            rel("Dune by Frank Herbert AZW3", 900_000, 1)))

    def test_loose_filter_drops_films_and_audiobooks(self):
        self.assertFalse(main.sm_looks_like_ebook(rel("Dune Part Two 1080p x264", 3_500_000_000, 66)))
        self.assertFalse(main.sm_looks_like_ebook(rel("Dune Audiobook m4b", 300_000_000, 9)))
        self.assertTrue(main.sm_looks_like_ebook(rel("Dune - Frank Herbert", 900_000, 3)))

    def test_cover_urls_unwrap_to_open_library(self):
        u = main.sm_cover_url("/api/covers/openlibrary_OL893414W?url=aHR0cHM6Ly9jb3ZlcnMub3BlbmxpYnJhcnkub3JnL2IvaWQvMTE0ODEzNTQtTC5qcGc=")
        self.assertEqual("https://covers.openlibrary.org/b/id/11481354-L.jpg", u)
        self.assertIsNone(main.sm_cover_url(None))

    def test_control_characters_in_status_json(self):
        self.assertEqual({"a": {"m": "two  lines"}}, main._sm_json('{"a": {"m": "two\n\tlines"}}'))


# ---- IRC first, with fallback ------------------------------------------------------------------

AMLC = ("A Married Little Christmas", ["Abby Jimenez"])


def irc(bot, title, size=13_956_546, author="Abby Jimenez"):
    return {"source": "irc", "source_id": f"!{bot} {title}", "title": title, "size_bytes": size,
            "format": "epub", "protocol": "dcc", "seeders": None, "indexer": f"IRC:{bot}",
            "extra": {"author": author, "server": bot}}


LIBGEN = {"source": "libgen", "source_id": "libgen:eadf", "protocol": "http", "format": "epub",
          "size_bytes": 13_956_899, "seeders": None,
          "title": "A Married Little Christmas 9781538780046; 9781538780060 b f 10196662"}
AUDIO = {"source": "prowlarr", "source_id": "5:magnet:x", "protocol": "torrent", "seeders": 33,
         "size_bytes": 329_808_609, "title": "Abby Jimenez  A Married Little Christmas m4a"}


class FakeShelfmark:
    """Stands in for sm_call: answers by `source` param."""
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def __call__(self, method, path, base=None, timeout=20, params=None, **kw):
        src = (params or {}).get("source", "all")
        self.calls.append((src, dict(params or {})))
        a = self.answers.get(src, [])
        if isinstance(a, Exception):
            raise a
        return {"releases": a}


class IrcFirst(unittest.TestCase):
    def setUp(self):
        self.real = main.sm_call

    def tearDown(self):
        main.sm_call = self.real

    def find(self, answers, refresh=False):
        fake = FakeShelfmark(answers)
        main.sm_call = fake
        params = {"provider": "openlibrary", "book_id": "OL45896550W", "content_type": "ebook",
                  "title": AMLC[0], "author": AMLC[1][0]}
        return main.sm_find_releases("http://shelf", params, *AMLC, refresh=refresh), fake.calls

    def test_irc_copy_with_author_only_in_extra_wins(self):
        ranked = main.sm_rank_releases([LIBGEN, AUDIO, irc("Firebound", "Abby Jimenez"),
                                        irc("Bsk", "A Married Little Christmas (Retail)")], *AMLC)
        self.assertEqual("!Bsk A Married Little Christmas (Retail)", ranked[0][1]["source_id"])
        self.assertEqual(2, len(ranked))

    def test_irc_hit_skips_prowlarr(self):
        rels, calls = self.find({"irc": [irc("Bsk", "A Married Little Christmas")]})
        self.assertEqual(["irc"], [c[0] for c in calls])
        self.assertNotIn("expand_search", calls[0][1])
        self.assertEqual(1, len(rels))

    def test_irc_miss_falls_back_to_everything_then_libgen(self):
        rels, calls = self.find({"irc": [], "all": [AUDIO], "libgen": [LIBGEN]})
        self.assertEqual(["irc", "all", "libgen"], [c[0] for c in calls])
        self.assertEqual("libgen:eadf", main.sm_rank_releases(rels, *AMLC)[0][1]["source_id"])

    def test_irc_down_or_prowlarr_erroring_still_finds_libgen(self):
        req = main.httpx.Request("GET", "http://shelf/api/releases")
        err = main.httpx.HTTPStatusError("500", request=req, response=main.httpx.Response(500, request=req))
        rels, calls = self.find({"irc": main.httpx.ReadTimeout("slow"), "all": err, "libgen": [LIBGEN]})
        self.assertEqual("libgen:eadf", rels[0]["source_id"])

    def test_retry_refreshes_irc(self):
        _, calls = self.find({"irc": [irc("Bsk", "A Married Little Christmas")]}, refresh=True)
        self.assertEqual("true", calls[0][1].get("expand_search"))


class BotFallback(unittest.TestCase):
    def req(self, **kw):
        cands = [dict(irc("Bsk", "A Married Little Christmas (Retail)"), _score=20.0),
                 dict(irc("Bsk", "A Married Little Christmas"), _score=19.5),
                 dict(irc("Oatmeal", "A Married Little Christmas"), _score=19.5)]
        base = {"candidates": main.json.dumps(cands), "tried": main.json.dumps([cands[0]["source_id"]]),
                "attempts": 1, "manual": 0, "release": main.json.dumps(cands[0]), "progress": 0,
                "queued_at": (main.datetime.now() - main.timedelta(seconds=30)).isoformat()}
        base.update(kw)
        return base

    def test_next_copy_prefers_another_bot(self):
        self.assertEqual("!Oatmeal A Married Little Christmas", main._sm_next_copy(self.req())["source_id"])

    def test_a_silent_bot_counts_as_stalled_after_25_s(self):
        now = main.datetime.now()
        self.assertTrue(main._sm_bot_stalled(self.req(), "resolving", {"progress": 0}, now))
        fresh = self.req(queued_at=(now - main.timedelta(seconds=10)).isoformat())
        self.assertFalse(main._sm_bot_stalled(fresh, "resolving", {"progress": 0}, now))
        self.assertFalse(main._sm_bot_stalled(self.req(), "downloading", {"progress": 12}, now))

    def test_torrents_are_never_cut_off_for_starting_slowly(self):
        torrent = dict(AUDIO, protocol="torrent")
        r = self.req(release=main.json.dumps(torrent))
        self.assertFalse(main._sm_bot_stalled(r, "downloading", {"progress": 0}, main.datetime.now()))


if __name__ == "__main__":
    unittest.main()
