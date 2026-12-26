#!/usr/bin/env python3
"""Marquee — self-hosted episode tracker (TV Time style) for the Thompson homelab."""
import base64
import hashlib
import hmac
import http.cookiejar
import contextvars
import csv
import functools
import gzip
import inspect
import io
import ipaddress
import json
import logging
import math
import os
import re
import secrets
import sqlite3
import threading
import time
import unicodedata
import urllib.parse
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, OrderedDict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from io import BytesIO

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.routing import APIRoute
from fastapi.staticfiles import StaticFiles

log = logging.getLogger("marquee")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
# httpx logs every request URL at INFO, and Plex tokens and the Steam key ride in query strings
logging.getLogger("httpx").setLevel(logging.WARNING)

try:   # web push is optional — degrade to in-app-only if the libs aren't present
    from pywebpush import webpush, WebPushException
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import serialization as _cser
    PUSH_OK = True
except ImportError:
    PUSH_OK = False
VAPID_SUB = "mailto:kadenthomp36@gmail.com"

BUILD = "20261226c"   # bump on every frontend deploy; clients auto-refresh when it changes
DATA = os.environ.get("MARQUEE_DATA", "/opt/marquee/data")
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
DB_PATH = os.path.join(DATA, "marquee.db")
os.makedirs(DATA, exist_ok=True)

STALE_DAYS = 30          # TV Time-ish: no watch in a month -> "haven't watched for a while"
SESSION_DAYS = 365

# ---------------------------------------------------------------- db

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, pass TEXT NOT NULL,
  is_admin INTEGER DEFAULT 0, plex_username TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER, created_at TEXT);
CREATE TABLE IF NOT EXISTS pair_codes(
  code TEXT PRIMARY KEY, user_id INTEGER, created_at TEXT, expires_at TEXT, used_at TEXT);
CREATE TABLE IF NOT EXISTS shows(
  id INTEGER PRIMARY KEY, title TEXT, poster TEXT, backdrop TEXT, year INTEGER,
  status TEXT, genres TEXT, avg_runtime INTEGER, last_refreshed TEXT);
CREATE TABLE IF NOT EXISTS episodes(
  show_id INTEGER, season INTEGER, number INTEGER, title TEXT, air_date TEXT, runtime INTEGER,
  overview TEXT, still TEXT,
  PRIMARY KEY(show_id, season, number));
CREATE TABLE IF NOT EXISTS follows(
  user_id INTEGER, show_id INTEGER, added_at TEXT, archived INTEGER DEFAULT 0, rating INTEGER,
  PRIMARY KEY(user_id, show_id));
CREATE TABLE IF NOT EXISTS watches(
  user_id INTEGER, show_id INTEGER, season INTEGER, number INTEGER, watched_at TEXT,
  PRIMARY KEY(user_id, show_id, season, number));
CREATE TABLE IF NOT EXISTS movies(
  id INTEGER PRIMARY KEY, title TEXT, poster TEXT, year INTEGER,
  release_date TEXT, runtime INTEGER, genres TEXT);
CREATE TABLE IF NOT EXISTS movie_states(
  user_id INTEGER, movie_id INTEGER, state TEXT, watched_at TEXT, rating INTEGER,
  PRIMARY KEY(user_id, movie_id));
CREATE TABLE IF NOT EXISTS removed_shows(
  id INTEGER PRIMARY KEY, user_id INTEGER, show_id INTEGER, removed_at TEXT, watches INTEGER, data TEXT);
CREATE INDEX IF NOT EXISTS idx_removed_shows ON removed_shows(user_id, show_id);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS lists(
  id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, is_default INTEGER DEFAULT 0, created_at TEXT);
CREATE TABLE IF NOT EXISTS list_items(
  list_id INTEGER, item_type TEXT, item_id INTEGER, added_at TEXT,
  PRIMARY KEY(list_id, item_type, item_id));
CREATE TABLE IF NOT EXISTS list_shares(
  list_id INTEGER, user_id INTEGER, PRIMARY KEY(list_id, user_id));
CREATE TABLE IF NOT EXISTS reviews(
  id INTEGER PRIMARY KEY, user_id INTEGER, item_type TEXT, item_id INTEGER,
  rating INTEGER, body TEXT, created_at TEXT, updated_at TEXT,
  UNIQUE(user_id, item_type, item_id));
CREATE TABLE IF NOT EXISTS review_replies(
  id INTEGER PRIMARY KEY, review_id INTEGER, user_id INTEGER, body TEXT, created_at TEXT);
CREATE INDEX IF NOT EXISTS idx_replies_review ON review_replies(review_id);
CREATE TABLE IF NOT EXISTS notifications(
  id INTEGER PRIMARY KEY, user_id INTEGER, type TEXT, title TEXT, body TEXT,
  link TEXT, created_at TEXT, read_at TEXT);
CREATE INDEX IF NOT EXISTS idx_notif_user ON notifications(user_id, id);
CREATE TABLE IF NOT EXISTS notif_prefs(
  user_id INTEGER, type TEXT, enabled INTEGER DEFAULT 0, value TEXT, PRIMARY KEY(user_id, type));
CREATE TABLE IF NOT EXISTS notif_sent(
  user_id INTEGER, dedup TEXT, created_at TEXT, PRIMARY KEY(user_id, dedup));
CREATE TABLE IF NOT EXISTS premieres_waiting(   -- found overnight, for the morning's scan to announce
  user_id INTEGER, show_id INTEGER, season INTEGER, found_on TEXT, PRIMARY KEY(user_id, show_id, season));
CREATE TABLE IF NOT EXISTS push_subscriptions(
  id INTEGER PRIMARY KEY, user_id INTEGER, endpoint TEXT UNIQUE, p256dh TEXT, auth TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS favorites(
  user_id INTEGER, item_type TEXT, item_id INTEGER, position INTEGER, created_at TEXT,
  PRIMARY KEY(user_id, item_type, item_id));
CREATE INDEX IF NOT EXISTS idx_favorites_user ON favorites(user_id, position);
CREATE TABLE IF NOT EXISTS milestones(
  id INTEGER PRIMARY KEY, user_id INTEGER, kind TEXT, show_id INTEGER,
  season INTEGER DEFAULT 0, created_at TEXT, seen_at TEXT,
  UNIQUE(user_id, kind, show_id, season));
CREATE INDEX IF NOT EXISTS idx_milestones_unseen ON milestones(user_id, seen_at);
CREATE TABLE IF NOT EXISTS recap_seen(
  user_id INTEGER, year INTEGER, seen_at TEXT, PRIMARY KEY(user_id, year));
CREATE INDEX IF NOT EXISTS idx_push_user ON push_subscriptions(user_id);
CREATE TABLE IF NOT EXISTS watch_providers(
  item_type TEXT, item_id INTEGER, region TEXT DEFAULT 'US',
  data TEXT, fetched_at TEXT, PRIMARY KEY(item_type, item_id, region));
CREATE INDEX IF NOT EXISTS idx_watches_user ON watches(user_id, watched_at);
CREATE INDEX IF NOT EXISTS idx_eps_show ON episodes(show_id, air_date);
CREATE INDEX IF NOT EXISTS idx_reviews_item ON reviews(item_type, item_id);
CREATE INDEX IF NOT EXISTS idx_listitems ON list_items(list_id);
CREATE TABLE IF NOT EXISTS books(
  id INTEGER PRIMARY KEY, olid TEXT UNIQUE, title TEXT, author TEXT, cover TEXT,
  year INTEGER, pages INTEGER, details TEXT);
CREATE TABLE IF NOT EXISTS book_states(
  user_id INTEGER, book_id INTEGER, state TEXT, progress INTEGER DEFAULT 0,
  rating INTEGER, started_at TEXT, finished_at TEXT, updated_at TEXT,
  PRIMARY KEY(user_id, book_id));
CREATE TABLE IF NOT EXISTS manga(
  id INTEGER PRIMARY KEY, title TEXT, cover TEXT, chapters INTEGER, volumes INTEGER,
  status TEXT, origin TEXT, year INTEGER, details TEXT);
CREATE TABLE IF NOT EXISTS manga_states(
  user_id INTEGER, manga_id INTEGER, state TEXT, progress INTEGER DEFAULT 0,
  rating INTEGER, started_at TEXT, finished_at TEXT, updated_at TEXT,
  PRIMARY KEY(user_id, manga_id));
CREATE TABLE IF NOT EXISTS reading_sessions(
  id INTEGER PRIMARY KEY, user_id INTEGER, kind TEXT, item_id INTEGER,
  started_at TEXT, ended_at TEXT, start_pos INTEGER, end_pos INTEGER);
CREATE INDEX IF NOT EXISTS idx_rsessions_user ON reading_sessions(user_id, ended_at);
CREATE TABLE IF NOT EXISTS reading_goals(
  user_id INTEGER, year INTEGER, books INTEGER, updated_at TEXT, PRIMARY KEY(user_id, year));
CREATE TABLE IF NOT EXISTS folio_settings(
  user_id INTEGER PRIMARY KEY, enabled INTEGER DEFAULT 0, auto_capture INTEGER DEFAULT 1,
  updated_at TEXT);
CREATE TABLE IF NOT EXISTS folio_devices(
  id INTEGER PRIMARY KEY, user_id INTEGER, token TEXT, name TEXT, platform TEXT,
  app_version TEXT, paired_at TEXT, last_sync_at TEXT, revoked_at TEXT);
CREATE INDEX IF NOT EXISTS idx_folio_devices_user ON folio_devices(user_id);
CREATE INDEX IF NOT EXISTS idx_folio_devices_token ON folio_devices(token);
CREATE TABLE IF NOT EXISTS book_identities(
  user_id INTEGER, ident TEXT, book_id INTEGER, matched_by TEXT, created_at TEXT,
  PRIMARY KEY(user_id, ident));
CREATE TABLE IF NOT EXISTS folio_unmatched(
  id INTEGER PRIMARY KEY, user_id INTEGER, device_id INTEGER, client_id TEXT UNIQUE,
  identity_key TEXT, identity TEXT, session TEXT, started_at TEXT, active_seconds INTEGER,
  created_at TEXT, last_attempt_at TEXT, attempts INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_folio_unmatched_ident ON folio_unmatched(user_id, identity_key);
CREATE TABLE IF NOT EXISTS folio_identity_state(
  user_id INTEGER, identity_key TEXT, status TEXT, identity TEXT, attempts INTEGER DEFAULT 0,
  next_attempt_at TEXT, last_error TEXT, updated_at TEXT, PRIMARY KEY(user_id, identity_key));
CREATE TABLE IF NOT EXISTS book_requests(
  id INTEGER PRIMARY KEY, user_id INTEGER, book_id INTEGER, provider TEXT, provider_id TEXT,
  title TEXT, author TEXT, year TEXT, cover TEXT, state TEXT, message TEXT,
  progress REAL DEFAULT 0, task_id TEXT, release TEXT, tried TEXT DEFAULT '[]', candidates TEXT,
  attempts INTEGER DEFAULT 0, manual INTEGER DEFAULT 0, stalled_since TEXT, lost_since TEXT,
  created_at TEXT, updated_at TEXT, finished_at TEXT);
CREATE INDEX IF NOT EXISTS idx_book_requests_state ON book_requests(state);
CREATE INDEX IF NOT EXISTS idx_book_requests_work ON book_requests(provider_id);
CREATE TABLE IF NOT EXISTS games(
  id INTEGER PRIMARY KEY, title TEXT, slug TEXT, cover TEXT, backdrop TEXT, year INTEGER,
  release_date TEXT, platforms TEXT, genres TEXT, developer TEXT, publisher TEXT, franchise TEXT,
  rating REAL, rating_count INTEGER, game_type INTEGER, ttb_main REAL, ttb_extra REAL,
  ttb_complete REAL, ttb_checked TEXT, details TEXT, last_refreshed TEXT);
CREATE TABLE IF NOT EXISTS game_states(
  user_id INTEGER, game_id INTEGER, state TEXT, platform TEXT, minutes INTEGER DEFAULT 0,
  rating INTEGER, completed INTEGER DEFAULT 0, started_at TEXT, finished_at TEXT,
  last_played_at TEXT, added_at TEXT, updated_at TEXT, PRIMARY KEY(user_id, game_id));
CREATE TABLE IF NOT EXISTS game_sessions(
  id INTEGER PRIMARY KEY, user_id INTEGER, game_id INTEGER, started_at TEXT, ended_at TEXT,
  minutes INTEGER, source TEXT, ext_id TEXT, meta TEXT, created_at TEXT);
CREATE INDEX IF NOT EXISTS idx_gsessions_user ON game_sessions(user_id, started_at);
CREATE INDEX IF NOT EXISTS idx_gsessions_game ON game_sessions(user_id, game_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_gsessions_ext ON game_sessions(ext_id);
CREATE TABLE IF NOT EXISTS game_accounts(
  user_id INTEGER, provider TEXT, account_id TEXT, display TEXT, region TEXT, key_fp TEXT,
  linked_at TEXT, last_sync_at TEXT, last_ok_at TEXT, last_error TEXT, cursor TEXT, history TEXT,
  token TEXT, PRIMARY KEY(user_id, provider));
CREATE TABLE IF NOT EXISTS game_playtime(
  user_id INTEGER, source TEXT, ext TEXT, name TEXT, platform TEXT, minutes INTEGER,
  last_played TEXT, game_id INTEGER, polled_at TEXT, PRIMARY KEY(user_id, source, ext));
CREATE TABLE IF NOT EXISTS steam_playtime(
  user_id INTEGER, appid INTEGER, minutes INTEGER, last_played INTEGER, game_id INTEGER,
  name TEXT, polled_at TEXT, PRIMARY KEY(user_id, appid));
CREATE TABLE IF NOT EXISTS game_external(source TEXT, ext TEXT, game_id INTEGER, PRIMARY KEY(source, ext));
"""


def ensure_default_list(con, uid):
    r = con.execute("SELECT id FROM lists WHERE user_id=? AND is_default=1", (uid,)).fetchone()
    if r:
        return r["id"]
    cur = con.execute("INSERT INTO lists(user_id,name,is_default,created_at) VALUES(?,?,1,?)",
                      (uid, "Want to Watch", datetime.now().isoformat()))
    return cur.lastrowid


@contextmanager
def db(write=False):
    """A connection for one unit of work, committed at the end unless something raised.

    write=True takes the write lock up front, for handlers that read something and then
    decide what to write from it: two taps landing together otherwise both read the old row.
    Never call another service while holding it, or every other write waits on that service."""
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    # with WAL this can't corrupt the file; it skips an fsync per commit
    con.execute("PRAGMA synchronous=NORMAL")
    con.execute("PRAGMA foreign_keys=ON")
    try:
        if write:
            con.execute("BEGIN IMMEDIATE")
        yield con
        con.commit()
    finally:
        con.close()


def _same_secret(given, secret):
    """compare_digest refuses non-ASCII strings, so compare the bytes."""
    return hmac.compare_digest((given or "").encode(), secret.encode())


def setting(con, key, default=None):
    """One setting's value. `con` may be None: the read then opens its own connection."""
    if con is None:
        with db() as c:
            return setting(c, key, default)
    r = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return r["value"] if r else default


def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(8)
    h = hashlib.scrypt(pw.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return f"{salt}${h}"


def check_pw(pw, stored):
    salt, _ = stored.split("$", 1)
    return secrets.compare_digest(hash_pw(pw, salt), stored)


# ---------------------------------------------------------------- tmdb

TMDB = "https://api.themoviedb.org/3"
IMG = "https://image.tmdb.org/t/p"
_tmdb_lock = threading.Lock()

# One pooled, keep-alive client for the metadata APIs and the household's own services.
# A bare httpx.get() opens a fresh TCP+TLS connection every call, which costs 100–300 ms
# before the API even starts answering; search makes several of these per keystroke.
# It's shared by everyone, so it keeps no cookies. Account sign-ins (Plex, PlayStation,
# Nintendo) and anything that changes something elsewhere still use a client of their own.
_http = httpx.Client(timeout=30, limits=httpx.Limits(max_connections=48, max_keepalive_connections=24),
                     cookies=http.cookiejar.CookieJar(http.cookiejar.DefaultCookiePolicy(allowed_domains=[])))


# True while answering a request (set by the middleware, copied into worker threads by
# anyio). Background jobs can afford to wait out an outage; someone looking at a spinner can't.
_in_request = contextvars.ContextVar("in_request", default=False)
TMDB_BREAKER_SECONDS = 30
_tmdb_breaker = {"down_until": 0.0}


def tmdb(path, **params):
    """TMDB's answer, or None when it has none (unknown id, no token). Raises httpx.HTTPError
    when it can't be reached. A request tries twice, briefly, and after that requests skip
    TMDB for half a minute, so an outage can't tie up every worker thread on timeouts."""
    live = _in_request.get()
    if live and time.time() < _tmdb_breaker["down_until"]:
        raise httpx.ConnectError("TMDB isn't answering")
    attempts, timeout = (2, httpx.Timeout(8, connect=4)) if live else (4, 30)
    with db() as con:
        token = (setting(con, "tmdb_token") or os.environ.get("TMDB_TOKEN", "")).strip()
    if not token:
        return None        # not configured yet: "no data", not a 500 on every page
    with _tmdb_lock:
        time.sleep(0.02)
    for attempt in range(attempts):
        try:
            r = _http.get(f"{TMDB}{path}", params=params, timeout=timeout,
                          headers={"Authorization": f"Bearer {token}"})
            if r.status_code == 404:
                return None
            if r.status_code == 429 and attempt + 1 < attempts:
                time.sleep(1 if live else 2 + attempt * 2)
                continue
            if r.status_code == 429:         # still busy: no answer, which isn't "no such title"
                r.raise_for_status()
            if 400 <= r.status_code < 500:
                # a bad/missing token or a bad request won't fix itself on retry —
                # answer "nothing" now instead of 500ing the page after 6 seconds
                log.warning("tmdb %s -> %s", path, r.status_code)
                return None
            r.raise_for_status()
            data = r.json()
            _tmdb_breaker["down_until"] = 0.0
            return data
        except (httpx.HTTPError, ValueError) as e:      # ValueError: an error page, not JSON
            # someone waiting has already waited one timeout: don't start a second
            if attempt + 1 == attempts or (live and isinstance(e, httpx.TimeoutException)):
                if live and not isinstance(e, httpx.HTTPStatusError):
                    _tmdb_breaker["down_until"] = time.time() + TMDB_BREAKER_SECONDS
                if isinstance(e, ValueError):
                    raise httpx.DecodingError("TMDB didn't send JSON") from e
                raise
            time.sleep(0.3 if live else 1 + attempt)
    return None


_io_pool = ThreadPoolExecutor(max_workers=16, thread_name_prefix="upstream")


def _parallel(fn, items, pool=None):
    """[fn(x) for x in items], all at once, for calls that mostly wait on the network. Each
    keeps the caller's context, so it still knows whether someone is waiting. The first
    failure is raised. fn must not call _parallel itself: a full pool would wait on itself."""
    jobs = [(pool or _io_pool).submit(contextvars.copy_context().run, fn, x) for x in items]
    return [j.result() for j in jobs]


def img(path, size="w342"):
    return f"{IMG}/{size}{path}" if path else None


# ------------------------------------------------- open library + anilist (reading)

OL_UA = {"User-Agent": "Marquee/1.0 (self-hosted household media tracker)"}
_read_cache = {}   # url/key -> (expires_ts, data); tiny in-memory cache
READ_CACHE_TTL = 6 * 3600


def _cached_get(key, fetch, ttl=READ_CACHE_TTL):
    hit = _read_cache.get(key)
    if hit and time.time() < hit[0]:
        return hit[1]
    data = fetch()
    if data is not None:
        now = time.time()
        # keys include free-text searches, so expired ones are rarely asked for again
        for k, (expires, _) in list(_read_cache.items()):
            if now >= expires:
                _read_cache.pop(k, None)
        _read_cache[key] = (now + ttl, data)
    return data


# ---- IMDb ratings ---------------------------------------------------------------
# IMDb's own non-commercial datasets (datasets.imdbws.com), refreshed daily: two TSVs
# give ratings + vote counts for every title AND every episode, keyed by tconst, with
# title.episode mapping each episode to its series + season/episode number. That's the
# whole job — no key, no rate limit, no per-title requests. The official IMDb API is
# AWS Data Exchange at ~$150k/yr; scraping is against their terms. Personal use only.

IMDB_DATASETS = "https://datasets.imdbws.com/"
IMDB_SYNC_HOURS = 24          # the source itself only changes once a day
_imdb_lock = threading.Lock()
_imdb_state = {"running": False, "last_try": 0}


def _imdb_download(name, dest_dir):
    path = os.path.join(dest_dir, name)
    with httpx.stream("GET", IMDB_DATASETS + name, timeout=300, follow_redirects=True) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for chunk in r.iter_bytes(1 << 20):
                f.write(chunk)
    return path


def imdb_fill_missing_ids(limit=500):
    """Shows and movies carry their IMDb id in their details JSON; copy it into a real
    column, then fetch the stragglers from TMDB (external_ids is a cheap call)."""
    with db() as con:
        for table in ("shows", "movies"):
            con.execute(f"""UPDATE {table} SET imdb_id=json_extract(details,'$.imdb_id')
                WHERE imdb_id IS NULL AND json_extract(details,'$.imdb_id') LIKE 'tt%'""")
        todo = [("tv", r["id"]) for r in con.execute(
            "SELECT id FROM shows WHERE imdb_id IS NULL LIMIT ?", (limit,))]
        todo += [("movie", r["id"]) for r in con.execute(
            "SELECT id FROM movies WHERE imdb_id IS NULL LIMIT ?", (limit,))]
    found = []
    for kind, tid in todo:
        d = tmdb(f"/{kind}/{tid}/external_ids")
        imdb = (d or {}).get("imdb_id")
        if imdb and imdb.startswith("tt"):
            found.append(("shows" if kind == "tv" else "movies", imdb, tid))
    with db() as con:
        for table, imdb, tid in found:
            con.execute(f"UPDATE {table} SET imdb_id=? WHERE id=?", (imdb, tid))
    return len(found)


def imdb_sync(force=False):
    """Pull the two datasets and stamp ratings onto our shows, movies and episodes."""
    with _imdb_lock:
        if _imdb_state["running"]:
            return {"ok": False, "reason": "already running"}
        with db() as con:
            last = setting(con, "imdb_synced_at")
        if not force and last:
            age = (datetime.now() - datetime.fromisoformat(last)).total_seconds() / 3600
            if age < IMDB_SYNC_HOURS:
                return {"ok": True, "skipped": True, "last": last}
        _imdb_state["running"] = True
    t0 = time.time()
    try:
        new_ids = imdb_fill_missing_ids()
        with db() as con:
            shows = {r["imdb_id"]: r["id"] for r in
                     con.execute("SELECT id, imdb_id FROM shows WHERE imdb_id IS NOT NULL")}
            movies = {r["imdb_id"]: r["id"] for r in
                      con.execute("SELECT id, imdb_id FROM movies WHERE imdb_id IS NOT NULL")}
        tmp = os.path.join(DATA, "imdb")
        os.makedirs(tmp, exist_ok=True)
        # pass 1 — every episode belonging to a show we track, by (season, number)
        ep_key = {}
        path = _imdb_download("title.episode.tsv.gz", tmp)
        try:
            with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
                next(f, None)
                for line in f:
                    parts = line.rstrip("\n").split("\t")
                    if len(parts) != 4:
                        continue
                    tc, parent, season, number = parts
                    sid = shows.get(parent)
                    if sid and season != "\\N" and number != "\\N":
                        ep_key[tc] = (sid, int(season), int(number))
        finally:
            os.remove(path)
        # pass 2 — ratings for those episodes, plus the series and films themselves
        eps, series, films = [], [], []
        path = _imdb_download("title.ratings.tsv.gz", tmp)
        try:
            with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
                next(f, None)
                for line in f:
                    parts = line.rstrip("\n").split("\t")
                    if len(parts) != 3:
                        continue
                    tc, avg, votes = parts
                    hit = ep_key.get(tc)
                    if hit:
                        eps.append((float(avg), int(votes), *hit))
                    elif tc in shows:
                        series.append((float(avg), int(votes), shows[tc]))
                    elif tc in movies:
                        films.append((float(avg), int(votes), movies[tc]))
        finally:
            os.remove(path)
        with db() as con:
            con.executemany("""UPDATE episodes SET imdb_rating=?, imdb_votes=?
                WHERE show_id=? AND season=? AND number=?""", eps)
            con.executemany("UPDATE shows SET imdb_rating=?, imdb_votes=? WHERE id=?", series)
            # stamp every show the pass covered, rated or not — that's what stops a show
            # IMDb simply doesn't rate from re-triggering a 60 MB pull on every visit
            con.execute("UPDATE shows SET imdb_checked=? WHERE imdb_id IS NOT NULL",
                        (datetime.now().isoformat(),))
            con.executemany("UPDATE movies SET imdb_rating=?, imdb_votes=? WHERE id=?", films)
            stats = {"episodes": len(eps), "shows": len(series), "movies": len(films),
                     "new_ids": new_ids, "seconds": round(time.time() - t0, 1)}
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('imdb_synced_at',?)",
                        (datetime.now().isoformat(),))
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('imdb_stats',?)",
                        (json.dumps(stats),))
        log.info("imdb sync: %s", stats)
        return {"ok": True, **stats}
    except (httpx.HTTPError, OSError, EOFError, ValueError) as e:
        log.warning("imdb sync failed: %s", e)
        return {"ok": False, "error": str(e)}
    finally:
        _imdb_state["running"] = False


def imdb_sync_bg(force=False):
    """Fire a sync in the background, at most once an hour on the non-forced path."""
    now = time.time()
    if not force and now - _imdb_state["last_try"] < 3600:
        return False
    _imdb_state["last_try"] = now
    threading.Thread(target=imdb_sync, kwargs={"force": force}, daemon=True).start()
    return True


def imdb_tick():
    try:
        imdb_sync()
    except Exception as e:  # noqa: BLE001
        log.warning("imdb loop: %s", e)


# ---- Hardcover (primary book source: metadata, covers, series, community ratings) ----

def _hc_token():
    with db() as con:
        return setting(con, "hardcover_token") or os.environ.get("HARDCOVER_TOKEN", "")


# Hardcover can be down, slow or rate-limiting, and some callers (Folio's uploads)
# must never wait on it for long or mistake an outage for "no such book". So:
#  - a circuit breaker: after a failed call, skip Hardcover entirely for a short while;
#  - a per-thread scope (hc_scope) that sets a deadline, a fast mode (one try, no
#    sleeps) and records whether anything failed, so the caller can tell
#    "Hardcover said no" from "Hardcover couldn't answer".
HC_BREAKER_SECONDS = 90
HC_DOWN = "Hardcover isn't answering. Try again in a minute."
_hc_breaker = {"down_until": 0.0}
_hc_tl = threading.local()


@contextmanager
def hc_scope(budget=None, fast=False):
    """Run Hardcover lookups under a time budget; yields a dict whose `failed` says
    whether any call couldn't get an answer (outage, timeout, 429, no token)."""
    prev = (getattr(_hc_tl, "deadline", None), getattr(_hc_tl, "fast", False),
            getattr(_hc_tl, "status", None))
    status = {"failed": False}
    _hc_tl.deadline = time.time() + budget if budget else None
    _hc_tl.fast, _hc_tl.status = fast, status
    try:
        yield status
    finally:
        _hc_tl.deadline, _hc_tl.fast, _hc_tl.status = prev


def _hc_failed(trip=True):
    st = getattr(_hc_tl, "status", None)
    if st is not None:
        st["failed"] = True
    if trip:
        _hc_breaker["down_until"] = time.time() + HC_BREAKER_SECONDS


def hardcover(query, variables=None):
    token = _hc_token()
    if not token:
        _hc_failed(trip=False)
        return None
    if time.time() < _hc_breaker["down_until"]:
        _hc_failed(trip=False)
        return None
    fast = getattr(_hc_tl, "fast", False)
    deadline = getattr(_hc_tl, "deadline", None)
    attempts = 1 if fast else 3
    for attempt in range(attempts):
        left = deadline - time.time() if deadline else 25
        if left <= 1:
            _hc_failed(trip=False)          # out of time, not an outage
            return None
        try:
            r = _http.post("https://api.hardcover.app/v1/graphql", timeout=min(25, left),
                           headers={"Authorization": f"Bearer {token.strip()}",
                                    "Content-Type": "application/json"},
                           json={"query": query, "variables": variables or {}})
            if r.status_code == 429:
                if attempt + 1 < attempts:
                    time.sleep(3 + attempt * 3)
                continue
            r.raise_for_status()
            data = r.json().get("data")
            if data is None:                 # a GraphQL error body: no answer either
                break
            _hc_breaker["down_until"] = 0.0
            return data
        except (httpx.HTTPError, ValueError):
            if attempt + 1 < attempts:
                time.sleep(1 + attempt)
    _hc_failed()
    return None


HC_SEARCH = ('query($q:String!,$n:Int!){search(query:$q,query_type:"Book",per_page:$n)'
             '{results}}')


def _hc_row(doc):
    """A Hardcover search 'document' (Typesense) → our book shape."""
    fs = doc.get("featured_series") or {}
    series = (fs.get("series") or {}).get("name") or (doc.get("series_names") or [None])[0]
    img_url = (doc.get("image") or {}).get("url")
    return {"hc_id": int(doc["id"]), "title": doc.get("title"),
            "author": ", ".join((doc.get("author_names") or [])[:2]),
            "year": doc.get("release_year"),
            "pages": doc.get("pages") or None,
            "cover": img_url,
            "series": series or "",
            "series_pos": fs.get("position") if (fs.get("series") or {}).get("name") == series else None,
            "rating": round(doc["rating"], 2) if doc.get("rating") else None,
            "community_rating": round(doc["rating"], 2) if doc.get("rating") else None,
            "ratings_count": doc.get("ratings_count") or 0,
            "genres": ",".join((doc.get("genres") or [])[:4]),
            "desc": (doc.get("description") or "")[:1500],
            "slug": doc.get("slug")}


# Titles of things that are ABOUT a book rather than the book: cash-grab summaries,
# workbooks, study guides. They out-rank nothing on readership, but when the real book
# is missing from a result set they are exactly what a naive matcher settles for.
DERIVATIVE_RE = re.compile(
    r"\b(summary|summaries|workbook|companion|study guide|analysis|key takeaways|"
    r"cliffs?notes|sparknotes|conversation starters|trivia[- ]on[- ]books|quicklet|"
    r"instaread|blinkist|review and analysis)\b", re.I)


def _hc_pick(docs, want_title, want_author):
    """Best hit for a title+author. Ranked in tiers, because the trap here is never a
    close call: an exact title beats a longer one that merely contains it (The Hobbit,
    not The Hobbit & The Lord of the Rings), a real book beats a summary/workbook of
    it, and within a tier the most-read record is the canonical edition."""
    def norm(s):
        return re.sub(r"[^a-z0-9]", "", (s or "").lower())
    wt, wa = norm(want_title), norm(((want_author or "").split() or [""])[-1])
    wkey = _book_key(want_title)

    def tmatch(d):
        alts = [norm(x) for x in ([d.get("title")] + (d.get("alternative_titles") or [])) if x]
        return any(wt in a or a in wt for a in alts)

    def amatch(d):
        return not wa or wa in norm(" ".join(d.get("author_names") or []))
    cand = [d for d in docs if tmatch(d) and amatch(d)] or [d for d in docs if tmatch(d)]
    if not cand:
        return None

    def rank(d):
        return (_book_key(d.get("title")) == wkey,          # same book, not a superset
                not DERIVATIVE_RE.search(d.get("title") or ""),
                d.get("users_count") or 0, d.get("ratings_count") or 0)
    return max(cand, key=rank)


def hc_search_rows(q, limit=8):
    def fetch():
        d = hardcover(HC_SEARCH, {"q": q, "n": limit})
        if d is None:             # couldn't ask — don't cache "nothing" for six hours
            return None
        return ((d.get("search") or {}).get("results") or {}).get("hits") or []
    return _cached_get(f"hcs:{q}:{limit}", fetch) or []


def hc_candidates(title, author, limit=10):
    """Hardcover's search is a text index, so which query you send decides what you can
    possibly match: "The Hobbit" finds Tolkien's book (12k readers), "The Hobbit
    Tolkien" finds a boxed set and three books *about* him. Ask several ways and pool
    the answers, keeping each book once."""
    clean = _clean_title(title)
    surname = ((author or "").split() or [""])[-1]
    asked, seen, out = set(), set(), []
    for q in [f"{clean} {surname}".strip(), clean, f"{title} {author}".strip(), title]:
        if not q or q.lower() in asked:
            continue
        asked.add(q.lower())
        for h in hc_search_rows(q, limit):
            d = h.get("document") or {}
            if d.get("id") and d["id"] not in seen:
                seen.add(d["id"])
                out.append(d)
    return out


def hc_best(title, author):
    return _hc_pick(hc_candidates(title, author), title, author)


HC_FIELDS = """id title pages rating ratings_count users_count release_year slug description
  image{url} contributions{author{name}} book_series{position series{id name}} cached_tags"""

HC_BOOK = """query($id:Int!){books(where:{id:{_eq:$id}},limit:1){%s}}""" % HC_FIELDS


def _hc_gql_row(b, series_id=None):
    """A Hardcover GraphQL `books` row → our book shape. The GraphQL shape differs
    from the Typesense search document that _hc_row maps."""
    bs = b.get("book_series") or []
    hit = next((x for x in bs if (x.get("series") or {}).get("id") == series_id), None) \
        if series_id else (bs[0] if bs else None)
    series = (hit.get("series") or {}).get("name") if hit else None
    genres = []
    ct = b.get("cached_tags") or {}
    if isinstance(ct, dict):
        genres = [t.get("tag") for t in (ct.get("Genre") or []) if t.get("tag")][:4]
    return {"hc_id": int(b["id"]), "title": b.get("title"),
            "author": ", ".join([c["author"]["name"] for c in (b.get("contributions") or [])
                                 if c.get("author")][:2])[:120] or "",
            "year": b.get("release_year"), "pages": b.get("pages") or None,
            "cover": (b.get("image") or {}).get("url"), "series": series or "",
            "series_pos": hit.get("position") if hit else None,
            "users_count": b.get("users_count") or 0,
            "ratings_count": b.get("ratings_count") or 0,
            "rating": round(b["rating"], 2) if b.get("rating") else None,
            "community_rating": round(b["rating"], 2) if b.get("rating") else None,
            "genres": ",".join(genres), "desc": (b.get("description") or "")[:1500],
            "slug": b.get("slug")}


def hc_book_by_id(hc_id):
    """Fetch one book from the GraphQL books table (the search endpoint can't look up
    by id)."""
    def fetch():
        d = hardcover(HC_BOOK, {"id": int(hc_id)})
        return ((d or {}).get("books") or [None])[0]
    b = _cached_get(f"hcb:{hc_id}", fetch)
    return _hc_gql_row(b) if b else None


HC_AUTHOR = """query($id:Int!,$k:Int!){
  authors(where:{id:{_eq:$id}},limit:1){id name slug books_count bio image{url}}
  books(where:{contributions:{author_id:{_eq:$id}}},order_by:{users_count:desc},limit:$k){%s}}
""" % HC_FIELDS

HC_SERIES = """query($id:Int!,$k:Int!){
  series(where:{id:{_eq:$id}},limit:1){id name slug books_count description}
  books(where:{book_series:{series_id:{_eq:$id}}},order_by:{users_count:desc},limit:$k){%s}}
""" % HC_FIELDS


def hc_entity(kind, name):
    """Resolve an author / series name to its Hardcover record via the Typesense
    search index — names on our shelf are close but rarely exact ("James S.A. Corey"
    vs "James S. A. Corey"), and GraphQL only offers `_eq` (`_ilike` is blocked)."""
    def fetch():
        d = hardcover('query($q:String!){search(query:$q,query_type:"%s",per_page:6)'
                      '{results}}' % kind, {"q": name})
        if d is None:             # couldn't ask, as in hc_search_rows
            return None
        return ((d.get("search") or {}).get("results") or {}).get("hits") or []
    hits = _cached_get(f"hce:{kind}:{name}", fetch) or []
    docs = [h.get("document") or {} for h in hits]
    want = _norm_txt(name)
    exact = [d for d in docs if _norm_txt(d.get("name")) == want]
    # search is fuzzy enough to answer "Nobody McNothing" with some real author —
    # only accept a hit whose name actually contains (or is contained by) ours
    near = [d for d in docs if want and (want in _norm_txt(d.get("name"))
                                         or _norm_txt(d.get("name")) in want)]
    return (exact or near or [None])[0]


def hc_bibliography(kind, name, limit=40):
    """(header, [book rows]) for an author or a series, straight from Hardcover."""
    ent = hc_entity(kind, name)
    if not ent:
        return None, []
    ent_id = int(ent["id"])
    q = HC_AUTHOR if kind == "Author" else HC_SERIES

    def fetch():
        return hardcover(q, {"id": ent_id, "k": limit})
    d = _cached_get(f"hcbib:{kind}:{ent_id}:{limit}", fetch) or {}
    rec = ((d.get("authors") if kind == "Author" else d.get("series")) or [{}])[0] or {}
    head = {"id": ent_id, "name": rec.get("name") or ent.get("name"),
            "slug": rec.get("slug") or ent.get("slug"),
            "books_count": rec.get("books_count") or ent.get("books_count") or 0,
            "bio": (rec.get("bio") or rec.get("description") or "")[:1200],
            "image": (rec.get("image") or ent.get("image") or {}).get("url")}
    rows = [_hc_gql_row(b, series_id=ent_id if kind == "Series" else None)
            for b in (d.get("books") or []) if b and b.get("id")]
    return head, rows


def _book_key(title):
    """Title identity for de-duping a bibliography: subtitles and series suffixes
    dropped ("The Hobbit, or There and Back Again" == "The Hobbit"), but nothing
    split on a plain space (so Dune Messiah never collapses into Dune)."""
    return _norm_txt(re.split(r"[:;,(–—]", title or "")[0])


def _hc_dedupe(rows, by_position=False):
    """Hardcover keeps a separate book id per translation, omnibus and micro-edition,
    so a raw bibliography is mostly noise. Keep the most-read record per slot (series
    position, else title) and drop the unread long tail of summaries/reprints."""
    def strong(r):
        return r["users_count"] >= 15 or r["ratings_count"] >= 5
    kept = [r for r in rows if strong(r)] or rows
    best = {}
    for r in kept:
        pos = r.get("series_pos")
        key = ("p", pos) if by_position and pos else ("t", _book_key(r["title"]))
        cur = best.get(key)
        if not cur or r["users_count"] > cur["users_count"]:
            best[key] = r
    out = list(best.values())
    if by_position:
        out.sort(key=lambda r: (not r.get("series_pos"), r.get("series_pos") or 0,
                                -r["users_count"]))
    else:
        out.sort(key=lambda r: -r["users_count"])
    return out


def openlibrary(path, **params):
    """The JSON answer, {} when Open Library has no such record, None when it is unreachable."""
    def fetch():
        attempts, timeout = (1, 8) if _in_request.get() else (3, 20)
        for attempt in range(attempts):
            try:
                r = _http.get(f"https://openlibrary.org{path}", params=params,
                              timeout=timeout, headers=OL_UA, follow_redirects=True)
                if r.status_code == 404:
                    return {}
                r.raise_for_status()
                return r.json()
            except (httpx.HTTPError, ValueError):
                if attempt + 1 == attempts:
                    return None
                time.sleep(1 + attempt)
    return _cached_get(f"ol:{path}:{sorted(params.items())}", fetch)


def anilist(query, variables, attempts=3):
    """attempts=1 is for interactive search: AniList's rate limit answers 429 often, and
    sleeping 3–6 s on it is worse for someone typing than showing no manga this time."""
    def fetch():
        for attempt in range(attempts):
            try:
                r = _http.post("https://graphql.anilist.co", timeout=20 if attempts > 1 else 8,
                               json={"query": query, "variables": variables})
                if r.status_code == 429:
                    if attempt + 1 < attempts:
                        time.sleep(3 + attempt * 3)
                    continue
                r.raise_for_status()
                return r.json().get("data")
            except (httpx.HTTPError, ValueError):
                if attempt + 1 >= attempts:
                    return None
                time.sleep(1 + attempt)
        return None
    return _cached_get(f"al:{query[:40]}:{sorted(variables.items())}", fetch)


ORIGIN_LABEL = {"JP": "manga", "KR": "manhwa", "CN": "manhua", "TW": "manhua"}

AL_MEDIA_FIELDS = """id title { romaji english } coverImage { large } countryOfOrigin
  chapters volumes status averageScore popularity startDate { year } genres
  description(asHtml: false)"""


def al_media_row(m):
    return {"id": m["id"],
            "title": (m["title"].get("english") or m["title"].get("romaji") or "").strip(),
            "cover": (m.get("coverImage") or {}).get("large"),
            "chapters": m.get("chapters"), "volumes": m.get("volumes"),
            "status": (m.get("status") or "").title().replace("_", " "),
            "origin": ORIGIN_LABEL.get(m.get("countryOfOrigin"), "manga"),
            "year": (m.get("startDate") or {}).get("year"),
            "score": round((m.get("averageScore") or 0) / 10, 1) or None,
            "genres": m.get("genres") or [],
            "desc": re.sub(r"<[^>]+>", "", m.get("description") or "")[:600]}


def upsert_show(con, tmdb_id, fetch_episodes=True):
    """Fetch a show + all episodes from TMDB into the catalog. Every network call
    happens before the first write: sqlite holds the write lock from the first INSERT
    to commit, and nobody else's writes should wait on TMDB."""
    d = tmdb(f"/tv/{tmdb_id}", append_to_response="credits,content_ratings,external_ids")
    if not d:
        return None
    season_data = [sd for sd in _parallel(lambda s: tmdb(f"/tv/{tmdb_id}/season/{s['season_number']}"),
                                          d.get("seasons") or [])
                   if sd] if fetch_episodes else []
    ratings = {c["iso_3166_1"]: c["rating"] for c in
               (d.get("content_ratings") or {}).get("results", []) if c.get("rating")}
    details = {
        "overview": d.get("overview"), "tagline": d.get("tagline"),
        "vote": round(d.get("vote_average") or 0, 1), "votes": d.get("vote_count"),
        "first_air": d.get("first_air_date"), "last_air": d.get("last_air_date"),
        "networks": [n["name"] for n in (d.get("networks") or [])][:3],
        "created_by": [c["name"] for c in (d.get("created_by") or [])][:4],
        "content_rating": ratings.get("US") or next(iter(ratings.values()), None),
        "imdb_id": (d.get("external_ids") or {}).get("imdb_id"),
        "origin": ",".join(d.get("origin_country") or []),
        "language": d.get("original_language"),
        "n_seasons": d.get("number_of_seasons"), "n_episodes": d.get("number_of_episodes"),
        "cast": [{"id": c["id"], "name": c["name"], "character": c.get("character"),
                  "img": img(c.get("profile_path"), "w185")}
                 for c in ((d.get("credits") or {}).get("cast") or [])[:14]],
        "season_names": {str(s["season_number"]): s["name"] for s in d.get("seasons", [])
                         if s.get("name") and s["name"] != f"Season {s['season_number']}"},
        "season_posters": {str(s["season_number"]): img(s.get("poster_path")) for s in d.get("seasons", [])
                           if s.get("poster_path")},
    }
    con.execute("""INSERT INTO shows(id,title,poster,backdrop,year,status,genres,avg_runtime,last_refreshed,details)
        VALUES(?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET title=excluded.title, poster=excluded.poster,
          backdrop=excluded.backdrop, year=excluded.year, status=excluded.status,
          genres=excluded.genres, avg_runtime=excluded.avg_runtime,
          last_refreshed=excluded.last_refreshed, details=excluded.details""",
        (tmdb_id, d.get("name"), img(d.get("poster_path")), img(d.get("backdrop_path"), "w780"),
         int(d["first_air_date"][:4]) if d.get("first_air_date") else None,
         d.get("status"), ",".join(g["name"] for g in d.get("genres", [])),
         (d.get("episode_run_time") or [30])[0],
         datetime.now().isoformat(), json.dumps(details)))
    if fetch_episodes:
        for sd in season_data:
            for e in sd.get("episodes", []):
                # canonical TMDB data always wins; a matching custom placeholder
                # is converted to a tmdb row (watches keyed by number are unaffected)
                con.execute("""INSERT INTO episodes(show_id,season,number,title,air_date,runtime,overview,still,rating,source)
                    VALUES(?,?,?,?,?,?,?,?,?,'tmdb')
                    ON CONFLICT(show_id,season,number) DO UPDATE SET
                      title=excluded.title, air_date=excluded.air_date, runtime=excluded.runtime,
                      overview=excluded.overview, still=excluded.still, rating=excluded.rating, source='tmdb'""",
                    (tmdb_id, e["season_number"], e["episode_number"], e.get("name"),
                     e.get("air_date"), e.get("runtime"), e.get("overview"),
                     img(e.get("still_path"), "w500"), round(e.get("vote_average") or 0, 1) or None))
            _drop_withdrawn_episodes(con, tmdb_id, sd)
    return d


def _drop_withdrawn_episodes(con, show_id, sd):
    """TMDB lists placeholder episodes for a season, then drops the ones that never existed.
    Left here they stay unwatched forever and the season can never be finished. Anything
    someone has watched or reviewed is kept."""
    keep = {(e["season_number"], e["episode_number"]) for e in sd.get("episodes") or []}
    for season in {s for s, _ in keep}:
        for r in con.execute("""SELECT number FROM episodes e WHERE show_id=? AND season=? AND source='tmdb'
                AND NOT EXISTS(SELECT 1 FROM watches w WHERE w.show_id=e.show_id AND w.season=e.season
                               AND w.number=e.number)""", (show_id, season)).fetchall():
            if (season, r["number"]) in keep or con.execute(
                    "SELECT 1 FROM reviews WHERE item_type='episode' AND item_id=?",
                    (show_id * 1000000 + season * 1000 + r["number"],)).fetchone():
                continue
            con.execute("DELETE FROM episodes WHERE show_id=? AND season=? AND number=?",
                        (show_id, season, r["number"]))


def movie_details_json(d):
    """Everything we keep about a film, in ONE shape: what the film page shows
    (overview, backdrop, certification…) and what the stats read (studios, countries,
    people). A second writer with its own shape would blank one of the two."""
    credits = d.get("credits") or {}
    crew = credits.get("crew") or []
    cert = None
    for rd in (d.get("release_dates") or {}).get("results", []):
        if rd.get("iso_3166_1") == "US":
            for x in rd.get("release_dates", []):
                if x.get("certification"):
                    cert = x["certification"]
    return json.dumps({
        "overview": d.get("overview"), "tagline": d.get("tagline"),
        "vote": round(d.get("vote_average") or 0, 1), "votes": d.get("vote_count"),
        "backdrop": img(d.get("backdrop_path"), "w780"), "runtime": d.get("runtime"),
        "genres": [g["name"] for g in d.get("genres", [])],
        "content_rating": cert, "imdb_id": d.get("imdb_id"),
        "companies": [c["name"] for c in (d.get("production_companies") or [])][:4],
        "countries": [c["iso_3166_1"] for c in (d.get("production_countries") or []) if c.get("iso_3166_1")],
        "directors": [c["name"] for c in crew if c.get("job") == "Director"][:3],
        "cast": [{"id": c["id"], "name": c["name"], "character": c.get("character"),
                  "img": img(c.get("profile_path"), "w185")}
                 for c in (credits.get("cast") or [])[:14]],
    })


MOVIE_FULL_DETAILS = "%\"overview\"%"     # LIKE pattern: a row in the unified shape


def upsert_movie(con, tmdb_id):
    d = tmdb(f"/movie/{tmdb_id}", append_to_response="credits,release_dates")
    if not d:
        return None
    con.execute("""INSERT INTO movies(id,title,poster,year,release_date,runtime,genres,details)
        VALUES(?,?,?,?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET title=excluded.title, poster=excluded.poster,
          year=excluded.year, release_date=excluded.release_date, runtime=excluded.runtime,
          genres=excluded.genres, details=excluded.details""",
        (tmdb_id, d.get("title"), img(d.get("poster_path")),
         int(d["release_date"][:4]) if d.get("release_date") else None,
         d.get("release_date"), d.get("runtime"), ",".join(g["name"] for g in d.get("genres", [])),
         movie_details_json(d)))
    return d


_movie_backfill = threading.Lock()       # held while a sweep runs; the sweep releases it


def backfill_movie_details(con, ids, cap=40):
    """Fetch details for up to `cap` watched films that lack them, in the background: the
    studios, people and countries in the stats fill in over repeat visits, and the page
    doesn't wait on TMDB for them."""
    if not ids or not (setting(con, "tmdb_token") or os.environ.get("TMDB_TOKEN")):
        return
    todo = [r["id"] for r in con.execute(f"""SELECT id FROM movies WHERE id IN ({_ph(ids)})
        AND (details IS NULL OR details NOT LIKE ? OR details NOT LIKE '%"companies"%') LIMIT ?""",
        (*ids, MOVIE_FULL_DETAILS, cap))]
    if not todo or not _movie_backfill.acquire(blocking=False):
        return

    def sweep():
        try:
            for mid in todo:
                d = tmdb(f"/movie/{mid}", append_to_response="credits,release_dates")
                if d:
                    with db() as c:
                        c.execute("UPDATE movies SET details=? WHERE id=?", (movie_details_json(d), mid))
        except Exception as e:  # noqa: BLE001 — the next visit carries on
            log.warning("movie details backfill: %s", e)
        finally:
            _movie_backfill.release()
    threading.Thread(target=sweep, daemon=True).start()


# ---------------------------------------------------------------- app + auth

class MarqueeRoute(APIRoute):
    """Turns a plain handler's answer into JSON on the handler's own worker thread. FastAPI
    otherwise walks every value of it on the event loop first, which for a full library is
    slower than the queries behind it and stalls everyone else's requests meanwhile."""

    def __init__(self, path, endpoint, **kw):
        sig = inspect.signature(endpoint)
        # a handler that takes `response` sets cookies on it, which only works through FastAPI
        if not inspect.iscoroutinefunction(endpoint) and "response" not in sig.parameters:
            inner = endpoint

            @functools.wraps(inner)
            def endpoint(*a, **k):
                out = inner(*a, **k)
                return JSONResponse(out) if isinstance(out, (dict, list)) else out
        super().__init__(path, endpoint, **kw)


app = FastAPI(title="Marquee", docs_url=None, redoc_url=None)
app.router.route_class = MarqueeRoute
# level 9 (the default) takes several times as long for a couple of percent
app.add_middleware(GZipMiddleware, minimum_size=500, compresslevel=5)

JSON_BODY_MAX = 32 * 1_000_000        # a full Folio batch is the biggest thing anyone sends


async def json_body(request: Request):
    """The request's JSON object ({} for an empty body). A dependency, so handlers can be plain
    functions: those run on worker threads, where waiting on SQLite, scrypt or another
    service doesn't hold up every other request the way it does on the event loop."""
    raw = b""
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > JSON_BODY_MAX:
            raise HTTPException(413, "that's too much to send at once")
    if not raw.strip():
        return {}
    try:
        body = json.loads(raw)
    except ValueError:
        raise HTTPException(400, "expected a JSON body")
    if not isinstance(body, dict):
        raise HTTPException(400, "expected a JSON object")
    return body


@app.exception_handler(httpx.HTTPError)
async def upstream_down(request: Request, exc):
    # 504, not 503: older web pages read 502 and 503 as "Marquee is restarting"
    log.warning("%s %s: %s", request.method, request.url.path, _err_text(exc))
    return JSONResponse({"detail": "A service Marquee gets this from isn't answering. Try again in a minute."},
                        status_code=504)


@app.exception_handler(OverflowError)
async def number_too_big(request: Request, exc):
    return JSONResponse({"detail": "that number is too large"}, status_code=400)


def _err_text(e):
    """An httpx error without its URL, which can carry a key or a LAN address."""
    if isinstance(e, httpx.HTTPStatusError):
        return f"HTTP {e.response.status_code} from {e.request.url.host}"
    return re.sub(r"https?://\S+", "", str(e)).strip() or e.__class__.__name__


@app.middleware("http")
async def no_cache_assets(request: Request, call_next):
    _in_request.set(True)
    resp = await call_next(request)
    p = request.url.path
    if p.endswith((".js", ".css")) or p == "/" or p.endswith(".html"):
        resp.headers["Cache-Control"] = "no-cache, must-revalidate"
    return resp


def request_token(request: Request):
    """The session token for this request: an Authorization: Bearer header (native
    clients, which have no cookie jar worth trusting) or the httpOnly `sid` cookie
    the web client has always used."""
    auth = request.headers.get("authorization") or ""
    if auth[:7].lower() == "bearer ":
        tok = auth[7:].strip()
        if tok:
            return tok
    return request.cookies.get("sid")


_last_touch = {}


def touch_session(con, tok):
    """Stamp last_seen so Settings can show "this iPhone, 2 minutes ago". At most once
    a minute per token: a write on every request turned every page load into a
    write-lock contender. Best effort: a locked database must not fail the request."""
    now = time.time()
    if now - _last_touch.get(tok, 0) < 60:
        return
    _last_touch[tok] = now
    con.execute("PRAGMA busy_timeout=200")        # not worth holding the request up for
    try:
        con.execute("UPDATE sessions SET last_seen=? WHERE token=?",
                    (datetime.now().isoformat(), tok))
        con.commit()
    except sqlite3.OperationalError:
        _last_touch.pop(tok, None)


def current_user(request: Request):
    tok = request_token(request)
    if not tok:
        raise HTTPException(401, "not logged in")
    with db() as con:
        r = con.execute("""SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id
                           WHERE s.token=?""", (tok,)).fetchone()
        if not r:
            raise HTTPException(401, "session expired")
        touch_session(con, tok)
        return dict(r)


def admin_user(user=Depends(current_user)):
    if not user["is_admin"]:
        raise HTTPException(403, "admin only")
    return user


def ua_device(request):
    """'Safari on iPhone', 'Chrome on Mac' — so the Devices list isn't six identical
    'Web browser' rows. Only a fallback: native clients send their own device_name."""
    ua = request.headers.get("user-agent") or ""
    os_ = next((n for k, n in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"),
                               ("Mac OS X", "Mac"), ("Windows", "Windows"), ("CrOS", "Chromebook"),
                               ("Linux", "Linux")) if k in ua), "")
    br = next((n for k, n in (("Edg/", "Edge"), ("Firefox/", "Firefox"), ("FxiOS", "Firefox"),
                              ("CriOS", "Chrome"), ("Chrome/", "Chrome"), ("Safari/", "Safari")) if k in ua), "")
    return " on ".join(x for x in (br, os_) if x) or None


def new_session(con, user_id, device_name=None):
    """Mint a session token, optionally naming the device it belongs to so it can be
    listed and revoked one at a time."""
    tok = secrets.token_urlsafe(32)
    now = datetime.now().isoformat()
    con.execute("""INSERT INTO sessions(token,user_id,created_at,device_name,last_seen)
        VALUES(?,?,?,?,?)""", (tok, user_id, now, str(device_name or "").strip()[:60] or None, now))
    return tok


LOGIN_MAX_FAILS = 10        # per client address, per 10 minutes
_login_fails = {}
_login_lock = threading.Lock()


def _client_ip(request):
    """The address our proxy saw: the last X-Forwarded-For entry. Everything before it is
    whatever the client chose to send, so it can't key a rate limit."""
    fwd = ",".join(request.headers.getlist("x-forwarded-for"))
    return (fwd.split(",")[-1].strip() or (request.client.host if request.client else "")) or "?"


@app.post("/api/login")
def login(request: Request, response: Response, body=Depends(json_body)):
    ip, now = _client_ip(request), time.time()
    # counted before the password is checked, so a burst sent at once can't all slip under the limit
    with _login_lock:
        for k in [k for k, ts in _login_fails.items() if now - ts[-1] >= 600]:
            del _login_fails[k]
        fails = [t for t in _login_fails.get(ip, []) if now - t < 600]
        if len(fails) >= LOGIN_MAX_FAILS:
            raise HTTPException(429, "Too many attempts. Wait a few minutes.")
        _login_fails[ip] = fails + [now]
    with db() as con:
        u = con.execute("SELECT * FROM users WHERE username=? COLLATE NOCASE",
                        (str(body.get("username") or "").strip(),)).fetchone()
        if not u or not check_pw(str(body.get("password") or ""), u["pass"]):
            raise HTTPException(401, "wrong username or password")
        with _login_lock:
            _login_fails.pop(ip, None)
        # A browser re-logging in overwrites its sid cookie, so whatever row the old
        # cookie pointed at can never be presented again.
        stale = request.cookies.get("sid")
        if stale:
            con.execute("DELETE FROM sessions WHERE token=?", (stale,))
        tok = new_session(con, u["id"], body.get("device_name") or ua_device(request))
    response.set_cookie("sid", tok, max_age=86400 * SESSION_DAYS, httponly=True, samesite="lax")
    out = {"username": u["username"], "is_admin": bool(u["is_admin"])}
    # native clients ask for the token in the body; browsers keep using the cookie
    if body.get("want_token"):
        out["token"] = tok
    return out


@app.post("/api/logout")
def logout(request: Request, response: Response):
    tok = request_token(request)
    if tok:
        with db() as con:
            con.execute("DELETE FROM sessions WHERE token=?", (tok,))
    response.delete_cookie("sid")
    return {"ok": True}


# ---- device pairing (a signed-in web session hands a code to a new native client) ----
# The phone never sees the household password: you open Marquee where you're already
# signed in, generate a 6-digit code, and type it into the app within a few minutes.

PAIR_TTL_SECONDS = 300
PAIR_MAX_FAILS = 12          # failed claims allowed per window before claiming pauses
_pair_fails = {"count": 0, "since": 0.0}
_pair_lock = threading.Lock()


def _pair_throttled():
    """A 6-digit code is only safe if you can't sit there guessing it. Failed claims
    are counted across the whole server; too many and claiming stops until the window
    rolls over (legitimate pairing is one attempt, typed off a screen)."""
    now = time.time()
    with _pair_lock:
        if now - _pair_fails["since"] > PAIR_TTL_SECONDS:
            _pair_fails.update({"count": 0, "since": now})
        if _pair_fails["count"] >= PAIR_MAX_FAILS:
            return True
        # counted before the code is looked up and handed back if it was right, so a burst
        # of guesses sent at once can't all slip under the limit
        _pair_fails["count"] += 1
        return False


@app.post("/api/pair/start")
def pair_start(user=Depends(current_user)):
    """Generate a short-lived pairing code for the signed-in user."""
    now = datetime.now()
    expires = now + timedelta(seconds=PAIR_TTL_SECONDS)
    with db() as con:
        con.execute("DELETE FROM pair_codes WHERE expires_at<? OR user_id=?",
                    (now.isoformat(), user["id"]))
        for _ in range(20):
            code = f"{secrets.randbelow(1000000):06d}"
            try:
                con.execute("""INSERT INTO pair_codes(code,user_id,created_at,expires_at)
                    VALUES(?,?,?,?)""", (code, user["id"], now.isoformat(), expires.isoformat()))
                break
            except sqlite3.IntegrityError:
                continue
        else:
            raise HTTPException(503, "Couldn't make a code. Try again.")
    return {"code": code, "expires_at": expires.isoformat(),
            "expires_in": PAIR_TTL_SECONDS}


@app.post("/api/pair/claim")
def pair_claim(body=Depends(json_body)):
    """Exchange a pairing code for a session token. Unauthenticated by design — the
    code IS the credential, which is why it's single-use, short-lived and throttled."""
    if _pair_throttled():
        raise HTTPException(429, "Too many attempts. Wait a few minutes.")
    code = re.sub(r"\D", "", str(body.get("code") or ""))
    device = str(body.get("device_name") or "").strip()[:60]
    if len(code) != 6:
        raise HTTPException(400, "a pairing code is six digits")
    now = datetime.now()
    with db() as con:
        r = con.execute("""SELECT * FROM pair_codes WHERE code=? AND used_at IS NULL
            AND expires_at>?""", (code, now.isoformat())).fetchone()
        if not r:
            # 410, not 404: the SPA fallback rewrites every /api 404 body to "not found",
            # which would swallow the one message the pairing screen needs to show
            raise HTTPException(410, "That code has expired or been used. Make a new one.")
        # claim atomically: two phones racing the same code can't both win
        if con.execute("UPDATE pair_codes SET used_at=? WHERE code=? AND used_at IS NULL",
                       (now.isoformat(), code)).rowcount != 1:
            raise HTTPException(410, "That code has expired or been used. Make a new one.")
        u = con.execute("SELECT * FROM users WHERE id=?", (r["user_id"],)).fetchone()
        if not u:
            raise HTTPException(410, "that account no longer exists")
        tok = new_session(con, u["id"], device or "Paired device")
    with _pair_lock:
        _pair_fails["count"] = max(0, _pair_fails["count"] - 1)
    return {"token": tok, "user": {**user_public(u), "is_admin": bool(u["is_admin"])}}


def _session_fp(token):
    """Stable public handle for a session row — never the token itself."""
    return hashlib.sha256(token.encode()).hexdigest()[:12]


SESSION_LIST_LIMIT = 40

# A cookie may live a year (SESSION_DAYS), but a device you haven't used in a month
# isn't a device — it's history wearing a token.
SESSION_IDLE_DAYS = 30


def prune_dead_sessions(con):
    """Drop sessions that are provably not devices.

    Two kinds of corpse: rows nothing has touched in SESSION_IDLE_DAYS, and rows
    never used after minting — anything that POSTs /api/login as a health probe
    mints a token per probe and never presents it again, so last_seen still equals
    created_at a day later. An active browser or app refreshes last_seen on every
    request, so neither rule can cut a session that's actually in use."""
    now = datetime.now()
    idle = (now - timedelta(days=SESSION_IDLE_DAYS)).isoformat()
    unused = (now - timedelta(days=1)).isoformat()
    # A paired Folio reader is offline-first: it can sit in a drawer for a month and
    # then upload, so its token only ends when someone unpairs it.
    spare = "token NOT IN (SELECT token FROM folio_devices WHERE token IS NOT NULL)"
    con.execute(f"DELETE FROM sessions WHERE COALESCE(last_seen, created_at) < ? AND {spare}",
                (idle,))
    con.execute(f"""DELETE FROM sessions WHERE last_seen IS NOT NULL
                   AND last_seen = created_at AND created_at < ? AND {spare}""", (unused,))


@app.get("/api/sessions")
def list_sessions(request: Request, user=Depends(current_user)):
    """Every device signed in as you, so any one of them can be cut off from here.

    Lists the SESSION_LIST_LIMIT most recently used; `total` counts them all."""
    cur = request_token(request)
    with db() as con:
        prune_dead_sessions(con)
        total = con.execute("SELECT COUNT(*) c FROM sessions WHERE user_id=?",
                            (user["id"],)).fetchone()["c"]
        rows = con.execute("""SELECT * FROM sessions WHERE user_id=?
            ORDER BY COALESCE(last_seen, created_at) DESC LIMIT ?""",
            (user["id"], SESSION_LIST_LIMIT)).fetchall()
    out = []
    for r in rows:
        out.append({"id": _session_fp(r["token"]),
                    "device_name": r["device_name"] or "Web browser",
                    "created_at": r["created_at"],
                    "last_seen": r["last_seen"],
                    "current": r["token"] == cur})
    return {"sessions": out, "total": total}


@app.delete("/api/sessions/{sid}")
def revoke_session(sid: str, request: Request, user=Depends(current_user)):
    """Unpair a device (or sign out everything else). Revoking your own session is
    allowed — that's what "unpair this phone" does from the phone."""
    with db() as con:
        rows = con.execute("SELECT token FROM sessions WHERE user_id=?", (user["id"],)).fetchall()
        gone = 0
        for r in rows:
            if sid == "others" and r["token"] != request_token(request):
                con.execute("DELETE FROM sessions WHERE token=?", (r["token"],)); gone += 1
            elif sid != "others" and _session_fp(r["token"]) == sid:
                con.execute("DELETE FROM sessions WHERE token=?", (r["token"],)); gone += 1
    return {"ok": True, "revoked": gone}


@app.get("/api/signup_open")
def signup_open():
    with db() as con:
        closed = setting(con, "registration_closed") == "1"
        first = con.execute("SELECT COUNT(*) c FROM users").fetchone()["c"] == 0
    return {"open": first or not closed}


@app.post("/api/register")
def register(request: Request, response: Response, body=Depends(json_body)):
    username, password = str(body.get("username") or "").strip(), str(body.get("password") or "")
    if len(username) < 2 or len(password) < 4:
        raise HTTPException(400, "Use at least 2 characters for the username and 4 for the password.")
    if signup_open()["open"] is False:       # before the costly hash, which anyone could ask for
        raise HTTPException(403, "Sign-ups are closed. Ask the owner for an account.")
    hashed = hash_pw(password)
    with db(write=True) as con:              # one "first user" (the admin), however many arrive at once
        first = con.execute("SELECT COUNT(*) c FROM users").fetchone()["c"] == 0
        if not first and setting(con, "registration_closed") == "1":
            raise HTTPException(403, "Sign-ups are closed. Ask the owner for an account.")
        if con.execute("SELECT 1 FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone():
            raise HTTPException(409, "that username is taken")
        cur = con.execute("""INSERT INTO users(username,pass,is_admin,created_at)
            VALUES(?,?,?,?)""", (username, hashed, 1 if first else 0,
                                 datetime.now().isoformat()))
        uid = cur.lastrowid
        ensure_default_list(con, uid)
        tok = new_session(con, uid, body.get("device_name") or ua_device(request))
    response.set_cookie("sid", tok, max_age=86400 * SESSION_DAYS, httponly=True, samesite="lax")
    out = {"username": username, "is_admin": first}
    if body.get("want_token"):
        out["token"] = tok
    return out


def user_feats(u):
    """A member's opt-in feature flags (reading: {"books": 1, "manga": 1})."""
    try:
        return json.loads(u["features"]) if u["features"] else {}
    except (ValueError, TypeError):
        return {}


def user_public(u):
    return {"id": u["id"], "username": u["username"],
            "display_name": u["display_name"] or u["username"],
            "avatar": u["avatar"], "banner": u["banner"], "features": user_feats(u)}


@app.get("/api/me")
def me(user=Depends(current_user)):
    with db() as con:
        u = con.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
    return {**user_public(u), "is_admin": bool(user["is_admin"])}


def watch_totals(con, uid, lo=None, hi=None):
    """Episodes and films watched, over all time or between two timestamps: one row each,
    `c` for how many and `m` for their minutes."""
    when, args = (" AND w.watched_at>=? AND w.watched_at<=?", (uid, lo, hi)) if lo else ("", (uid,))
    eps = con.execute(f"""SELECT COUNT(*) c, COALESCE(SUM(COALESCE(e.runtime, s.avg_runtime, 30)),0) m
        FROM watches w JOIN shows s ON s.id=w.show_id
        LEFT JOIN episodes e ON e.show_id=w.show_id AND e.season=w.season AND e.number=w.number
        WHERE w.user_id=?{when}""", args).fetchone()
    mov = con.execute(f"""SELECT COUNT(*) c, COALESCE(SUM(COALESCE(m.runtime,110)),0) m
        FROM movie_states w JOIN movies m ON m.id=w.movie_id
        WHERE w.user_id=? AND w.state='watched'{when}""", args).fetchone()
    return eps, mov


def headline_counts(con, uid, feats):
    """Cheap identity numbers for the profile hero (no full stats needed)."""
    eps = con.execute("SELECT COUNT(*) c FROM watches WHERE user_id=?", (uid,)).fetchone()["c"]
    shows = con.execute("SELECT COUNT(*) c FROM follows WHERE user_id=?", (uid,)).fetchone()["c"]
    movs = con.execute("SELECT COUNT(*) c FROM movie_states WHERE user_id=? AND state='watched'",
                       (uid,)).fetchone()["c"]
    tv, film = watch_totals(con, uid)
    out = {"episodes": eps, "shows": shows, "movies": movs, "hours": round((tv["m"] + film["m"]) / 60)}
    # reading joins the hero only for members who switched it on — a household of
    # watchers shouldn't see a row of zeros for a feature they never use
    for kind, unit in (("book", "pages"), ("manga", "chapters")):
        if not feats.get(READ_FEATURE[kind]):
            continue
        total = book_end_sql("i") if kind == "book" else f"i.{unit}"
        r = con.execute(f"""SELECT COALESCE(SUM(s.state='finished'),0) fin,
                COALESCE(SUM(CASE WHEN s.state='finished'
                                  THEN MAX(COALESCE(s.progress,0), COALESCE({total},0))
                                  WHEN s.state='reading' THEN COALESCE(s.progress,0) END),0) units
            FROM {kind}_states s JOIN {READ_TABLES[kind]} i ON i.id=s.{kind}_id
            WHERE s.user_id=?""", (uid,)).fetchone()
        out[READ_FEATURE[kind]], out[unit] = r["fin"], r["units"]
    if feats.get("games"):
        r = con.execute("""SELECT COUNT(*) n, COALESCE(SUM(minutes),0) m FROM game_states
            WHERE user_id=? AND state<>'want'""", (uid,)).fetchone()
        out["games"], out["game_hours"] = r["n"], round(r["m"] / 60)
    return out


# the reading catalogs — favorites, lists and the profile rails resolve book/manga
# item_types against these (their art lives in `cover`, not `poster`)
READ_TABLES = {"book": "books", "manga": "manga"}
READ_FEATURE = {"book": "books", "manga": "manga"}


def reading_kinds(u):
    """Which reading shelves this member has switched on — their flags, not the viewer's."""
    feats = user_feats(u)
    return [k for k, f in READ_FEATURE.items() if feats.get(f)]


def ensure_read_item(con, item_type, item_id):
    """Make sure a book/manga row exists before something points at it. Books only
    come into the catalog through /api/books/add (a Hardcover match), so an unknown
    id is a 404; manga ids are AniList ids, so a preview can be pulled in on demand."""
    if item_type not in READ_TABLES:
        return
    if con.execute(f"SELECT 1 FROM {READ_TABLES[item_type]} WHERE id=?", (item_id,)).fetchone():
        return
    if item_type == "book" or not upsert_manga(con, item_id):
        raise HTTPException(404, f"unknown {item_type}")


def _item_art(item_type):
    """(table, art column) for a show, movie, book or manga."""
    if item_type in READ_TABLES:
        return READ_TABLES[item_type], "cover"
    return ("shows" if item_type == "show" else "movies"), "poster"


def fav_row(con, r):
    tbl, art = _item_art(r["item_type"])
    s = con.execute(f"SELECT id,title,{art} AS poster,year FROM {tbl} WHERE id=?", (r["item_id"],)).fetchone()
    if not s:
        return None
    return {"type": r["item_type"], "id": s["id"], "title": s["title"],
            "poster": s["poster"], "year": s["year"], "position": r["position"]}


def get_favorites(con, uid):
    rows = con.execute("""SELECT item_type,item_id,position FROM favorites
        WHERE user_id=? ORDER BY position, created_at""", (uid,)).fetchall()
    return [x for x in (fav_row(con, r) for r in rows) if x]


def profile_payload(con, u, viewer_id):
    is_me = u["id"] == viewer_id
    cy = datetime.now().year
    recap_soon = False
    if is_me and not recap_year_unlocked(cy, con):
        recap_soon = bool(
            con.execute("SELECT 1 FROM watches WHERE user_id=? AND substr(watched_at,1,4)=? LIMIT 1",
                        (u["id"], str(cy))).fetchone()
            or con.execute("SELECT 1 FROM movie_states WHERE user_id=? AND state='watched' "
                           "AND substr(watched_at,1,4)=? LIMIT 1", (u["id"], str(cy))).fetchone())
    return {**user_public(u), "is_admin": bool(u["is_admin"]),
            "member_since": u["created_at"],
            "is_me": is_me,
            "headline": headline_counts(con, u["id"], user_feats(u)),
            "favorites": get_favorites(con, u["id"]),
            "recap_years": available_recap_years(con, u["id"]),
            "recap_soon": recap_soon, "recap_year": cy,
            "recap_release": recap_release_at(cy, con).date().isoformat()}


def resolve_member(con, username):
    u = con.execute("SELECT * FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone()
    if not u:
        raise HTTPException(404, "no such member")
    return u


@app.get("/api/profile")
def get_profile(user=Depends(current_user)):
    with db() as con:
        u = con.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
        return profile_payload(con, u, user["id"])


@app.get("/api/members")
def members(user=Depends(current_user)):
    with db() as con:
        rows = con.execute("""SELECT id,username,display_name,avatar,created_at FROM users
            ORDER BY created_at""").fetchall()
    return {"members": [{"id": r["id"], "username": r["username"],
                         "display_name": r["display_name"] or r["username"],
                         "avatar": r["avatar"], "is_me": r["id"] == user["id"]} for r in rows]}


@app.get("/api/profile/{username}")
def get_profile_public(username: str, user=Depends(current_user)):
    with db() as con:
        u = resolve_member(con, username)
        return profile_payload(con, u, user["id"])


@app.get("/api/watched/{username}/{kind}")
def watched_grid(username: str, kind: str, limit: int = 24, offset: int = 0,
                 user=Depends(current_user)):
    """What someone has actually watched, newest first — shows and films kept apart.
    Feeds both the profile rails and the full grid behind "Show all"."""
    if kind not in ("shows", "movies", "books", "manga"):
        raise HTTPException(400, "kind must be shows, movies, books or manga")
    limit = max(1, min(limit, 120))
    offset = max(0, offset)
    with db() as con:
        u = con.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone() \
            if username == "me" else resolve_member(con, username)
        uid = u["id"]
        if kind in ("books", "manga"):
            # finished reads, newest first — only for members who keep a reading shelf
            ik = "book" if kind == "books" else "manga"
            if not user_feats(u).get(kind):
                total, rows = 0, []
            else:
                extra = "i.author, i.pages AS total" if ik == "book" else "i.origin, i.chapters AS total"
                total = con.execute(f"""SELECT COUNT(*) c FROM {ik}_states
                    WHERE user_id=? AND state='finished'""", (uid,)).fetchone()["c"]
                rows = con.execute(f"""SELECT i.id, i.title, i.cover, i.year, {extra},
                        s.rating AS user_rating, s.finished_at
                    FROM {ik}_states s JOIN {kind} i ON i.id=s.{ik}_id
                    WHERE s.user_id=? AND s.state='finished'
                    ORDER BY COALESCE(s.finished_at,'') DESC, i.title LIMIT ? OFFSET ?""",
                    (uid, limit, offset)).fetchall()
            items = [{"type": ik, "id": r["id"], "title": r["title"], "poster": r["cover"],
                      "year": r["year"], "rating": r["user_rating"], "total": r["total"],
                      "by": r["author"] if ik == "book" else r["origin"],
                      "watched_at": r["finished_at"]} for r in rows]
        elif kind == "movies":
            total = con.execute("""SELECT COUNT(*) c FROM movie_states
                WHERE user_id=? AND state='watched'""", (uid,)).fetchone()["c"]
            rows = con.execute("""SELECT m.id, m.title, m.poster, m.year, ms.rating, ms.watched_at
                FROM movie_states ms JOIN movies m ON m.id=ms.movie_id
                WHERE ms.user_id=? AND ms.state='watched'
                ORDER BY COALESCE(ms.watched_at,'') DESC, m.title LIMIT ? OFFSET ?""",
                (uid, limit, offset)).fetchall()
            items = [{"type": "movie", "id": r["id"], "title": r["title"], "poster": r["poster"],
                      "year": r["year"], "rating": r["rating"], "watched_at": r["watched_at"]}
                     for r in rows]
        else:
            total = con.execute("""SELECT COUNT(DISTINCT show_id) c FROM watches
                WHERE user_id=? AND season>0""", (uid,)).fetchone()["c"]
            rows = con.execute(f"""SELECT s.id, s.title, s.poster, s.year, s.status,
                    {aired_watched("w.user_id", "s.id")} AS watched, MAX(w.watched_at) AS last_watched,
                    (SELECT COUNT(*) FROM episodes e WHERE e.show_id=s.id AND e.season>0
                       AND e.air_date IS NOT NULL AND e.air_date<=?) AS aired,
                    (SELECT rating FROM follows f WHERE f.user_id=? AND f.show_id=s.id) AS rating
                FROM watches w JOIN shows s ON s.id=w.show_id
                WHERE w.user_id=? AND w.season>0
                GROUP BY s.id ORDER BY last_watched DESC LIMIT ? OFFSET ?""",
                (today(), today(), uid, uid, limit, offset)).fetchall()
            items = [{"type": "show", "id": r["id"], "title": r["title"], "poster": r["poster"],
                      "year": r["year"], "rating": r["rating"], "watched": r["watched"],
                      "aired": r["aired"], "ended": (r["status"] or "").lower() in ENDED_STATUSES,
                      "watched_at": r["last_watched"]} for r in rows]
    return {"user": user_public(u), "kind": kind, "items": items, "total": total,
            "next": offset + limit if offset + limit < total else None}


@app.get("/api/favorites")
def favorites_list(user=Depends(current_user)):
    with db() as con:
        return {"favorites": get_favorites(con, user["id"])}


@app.post("/api/favorites")
def favorites_add(user=Depends(current_user), body=Depends(json_body)):
    it = body.get("item_type")
    if it not in ("show", "movie", "book", "manga"):
        raise HTTPException(400, "item_type must be show, movie, book or manga")
    iid = int_or_400(body.get("item_id"), "item_id")
    with db() as con:
        ensure_read_item(con, it, iid)
        if it == "show" and not con.execute("SELECT 1 FROM shows WHERE id=?", (iid,)).fetchone():
            if not upsert_show(con, iid):
                raise HTTPException(404, "not found on TMDB")
        if it == "movie" and not con.execute("SELECT 1 FROM movies WHERE id=?", (iid,)).fetchone():
            if not upsert_movie(con, iid):
                raise HTTPException(404, "not found on TMDB")
        n = con.execute("SELECT COALESCE(MAX(position),-1)+1 p FROM favorites WHERE user_id=?",
                        (user["id"],)).fetchone()["p"]
        con.execute("""INSERT OR IGNORE INTO favorites(user_id,item_type,item_id,position,created_at)
            VALUES(?,?,?,?,?)""", (user["id"], it, iid, n, datetime.now().isoformat()))
        return {"favorites": get_favorites(con, user["id"])}


@app.delete("/api/favorites/{item_type}/{item_id}")
def favorites_remove(item_type: str, item_id: int, user=Depends(current_user)):
    with db() as con:
        con.execute("DELETE FROM favorites WHERE user_id=? AND item_type=? AND item_id=?",
                    (user["id"], item_type, item_id))
        return {"favorites": get_favorites(con, user["id"])}


@app.post("/api/favorites/reorder")
def favorites_reorder(user=Depends(current_user), body=Depends(json_body)):
    order = body.get("order") or []
    if not isinstance(order, list) or not all(isinstance(p, (list, tuple)) and len(p) == 2 for p in order):
        raise HTTPException(400, "order must be a list of [type, id] pairs")
    with db() as con:
        for pos, (kind, iid) in enumerate(order):
            con.execute("""UPDATE favorites SET position=? WHERE user_id=? AND item_type=? AND item_id=?""",
                        (pos, user["id"], str(kind), int_or_400(iid, "item_id")))
        return {"favorites": get_favorites(con, user["id"])}


@app.post("/api/profile")
def update_profile(user=Depends(current_user), body=Depends(json_body)):
    password = str(body.get("password") or "")
    if password and len(password) < 4:
        raise HTTPException(400, "password too short")
    hashed = hash_pw(password) if password else None
    with db(write=True) as con:
        if body.get("display_name") is not None:
            con.execute("UPDATE users SET display_name=? WHERE id=?",
                        (str(body["display_name"]).strip() or None, user["id"]))
        if body.get("username"):
            un = str(body["username"]).strip()
            if len(un) < 2:
                raise HTTPException(400, "username must be at least 2 characters")
            if con.execute("SELECT 1 FROM users WHERE username=? COLLATE NOCASE AND id<>?",
                           (un, user["id"])).fetchone():
                raise HTTPException(409, "that username is taken")
            con.execute("UPDATE users SET username=? WHERE id=?", (un, user["id"]))
        if hashed:
            con.execute("UPDATE users SET pass=? WHERE id=?", (hashed, user["id"]))
    return {"ok": True}


def _save_user_image(kind, prefix, max_mb, file, user):
    """Store an uploaded "avatar" or "banner": the users column, and the folder's singular."""
    data = file.file.read(max_mb * 1_000_000 + 1)
    if len(data) > max_mb * 1_000_000:
        raise HTTPException(413, f"image too large (max {max_mb}MB)")
    ext = {"image/jpeg": ".jpg", "image/webp": ".webp", "image/png": ".png"}.get(file.content_type)
    if not ext:
        raise HTTPException(400, "png, jpg or webp only")
    fn = f"{prefix}{user['id']}{ext}"
    path = os.path.join(DATA, f"{kind}s", fn)
    with open(path + ".tmp", "wb") as f:      # swapped in whole: nobody is served half a picture
        f.write(data)
    os.replace(path + ".tmp", path)
    url = f"/{kind}s/{fn}?v={int(time.time())}"
    with db() as con:
        con.execute(f"UPDATE users SET {kind}=? WHERE id=?", (url, user["id"]))
    return {kind: url}


def _serve_user_image(folder, fn):
    path = os.path.join(DATA, folder, os.path.basename(fn))
    if not os.path.exists(path):
        raise HTTPException(404)
    return FileResponse(path, headers={"Cache-Control": "public, max-age=3600"})


@app.post("/api/profile/avatar")
def upload_avatar(file: UploadFile, user=Depends(current_user)):
    return _save_user_image("avatar", "u", 3, file, user)


@app.get("/avatars/{fn}")
def serve_avatar(fn: str):
    return _serve_user_image("avatars", fn)


# ---- profile banner (custom upload OR a curated widescreen still from a watched show) ----

@app.get("/api/profile/banner/options")
def banner_options(user=Depends(current_user)):
    """Curated 16:9 backdrops drawn from the shows this user actually watches,
    most-watched first — the pick-a-banner grid."""
    with db() as con:
        rows = con.execute("""SELECT s.title, s.backdrop, COUNT(*) n
            FROM watches w JOIN shows s ON s.id=w.show_id
            WHERE w.user_id=? AND s.backdrop IS NOT NULL AND s.backdrop!=''
            GROUP BY s.id ORDER BY n DESC, s.title LIMIT 40""", (user["id"],)).fetchall()
    seen, out = set(), []
    for r in rows:
        if r["backdrop"] in seen:
            continue
        seen.add(r["backdrop"])
        out.append({"title": r["title"], "backdrop": r["backdrop"]})
    return {"options": out}


@app.post("/api/profile/banner")
def set_banner(user=Depends(current_user), body=Depends(json_body)):
    """Set the banner to a curated image URL, or clear it. Custom uploads use
    /api/profile/banner/upload."""
    if body.get("clear"):
        banner = None
    else:
        url = str(body.get("url") or "").strip()
        if not url.startswith("https://image.tmdb.org/"):
            raise HTTPException(400, "banner must be a TMDB image url")
        banner = url
    with db() as con:
        con.execute("UPDATE users SET banner=? WHERE id=?", (banner, user["id"]))
    return {"banner": banner}


@app.post("/api/profile/banner/upload")
def upload_banner(file: UploadFile, user=Depends(current_user)):
    return _save_user_image("banner", "b", 6, file, user)


@app.get("/banners/{fn}")
def serve_banner(fn: str):
    return _serve_user_image("banners", fn)


# ---------------------------------------------------------------- lists

def aired_watched(uid_sql, show_sql):
    """SQL counting the aired regular episodes of a show someone has watched. Every "12 of 36"
    counts against what has aired, so the 12 leaves out specials, episodes marked early
    and ones TMDB has since renumbered. Binds today()."""
    return f"""(SELECT COUNT(*) FROM watches aw JOIN episodes ae ON ae.show_id=aw.show_id
        AND ae.season=aw.season AND ae.number=aw.number
        WHERE aw.user_id={uid_sql} AND aw.show_id={show_sql} AND aw.season>0 AND ae.air_date<=?)"""


def list_item_row(con, it, uid):
    """One list item, with the viewer's watch progress + dates so the list can show
    progress bars, an 'ended' badge, and offer watch-based sorting."""
    if it["item_type"] in READ_TABLES:
        return list_read_row(con, it, uid)
    if it["item_type"] == "show":
        s = con.execute("SELECT id,title,poster,year,status FROM shows WHERE id=?", (it["item_id"],)).fetchone()
        if not s:
            return None
        row = {"type": "show", "id": s["id"], "title": s["title"], "poster": s["poster"],
               "year": s["year"], "added_at": it["added_at"],
               "ended": (s["status"] or "").lower() in ENDED_STATUSES}
        row["total"] = con.execute("""SELECT COUNT(*) c FROM episodes
            WHERE show_id=? AND season>0 AND air_date<=?""", (s["id"], today())).fetchone()["c"]
        w = con.execute(f"""SELECT {aired_watched("?1", "?2").replace("?)", "?3)")} c,
            MIN(watched_at) f, MAX(watched_at) l
            FROM watches WHERE user_id=?1 AND show_id=?2""", (uid, s["id"], today())).fetchone()
        f = con.execute("SELECT archived FROM follows WHERE user_id=? AND show_id=?",
                        (uid, s["id"])).fetchone()
        row.update({"watched": w["c"], "first_watched": w["f"], "last_watched": w["l"],
                    "archived": bool(f and f["archived"])})
        return row
    s = con.execute("SELECT id,title,poster,year FROM movies WHERE id=?", (it["item_id"],)).fetchone()
    if not s:
        return None
    row = {"type": "movie", "id": s["id"], "title": s["title"], "poster": s["poster"],
           "year": s["year"], "added_at": it["added_at"]}
    st = con.execute("SELECT state, watched_at FROM movie_states WHERE user_id=? AND movie_id=?",
                     (uid, s["id"])).fetchone()
    seen = bool(st and st["state"] == "watched")
    row.update({"total": 1, "watched": 1 if seen else 0,
                "first_watched": st["watched_at"] if seen else None,
                "last_watched": st["watched_at"] if seen else None})
    return row


def list_read_row(con, it, uid):
    """A book / manga on a list. Progress speaks the same fields as a show (total /
    watched / first / last) so the list's sorts and bars work unchanged; `state` and
    `unit` let the card say "Reading" / "Finished" in reading terms."""
    kind = it["item_type"]
    unit = "pages" if kind == "book" else "chapters"
    total_sql = book_end_sql("i") if kind == "book" else "i.chapters"
    s = con.execute(f"""SELECT i.id, i.title, i.cover, i.year, {total_sql} AS total
                        FROM {READ_TABLES[kind]} i WHERE i.id=?""", (it["item_id"],)).fetchone()
    if not s:
        return None
    row = {"type": kind, "id": s["id"], "title": s["title"], "poster": s["cover"],
           "year": s["year"], "added_at": it["added_at"], "unit": unit}
    st = con.execute(f"""SELECT state, progress, started_at, finished_at, updated_at
        FROM {kind}_states WHERE user_id=? AND {kind}_id=?""", (uid, s["id"])).fetchone()
    state = st["state"] if st else None
    total = s["total"] or 0
    done = state == "finished"
    row.update({"state": state, "total": total,
                "watched": (total or 1) if done else ((st["progress"] or 0) if st else 0),
                "first_watched": st["started_at"] if st else None,
                "last_watched": (st["finished_at"] if done else
                                 st["updated_at"] if state == "reading" else None) if st else None})
    return row


def list_visibility(row):
    """A list with no visibility stored is private."""
    return row["visibility"] or "private"


def norm_vis(v):
    """Clamp a requested visibility to a known value. 'collab' = jointly-editable."""
    return v if v in ("private", "public", "collab") else "private"


# lists that other household members are allowed to *see*
SHARED_VIS = ("public", "collab")

# a shared list with no list_shares rows is shared with the whole household;
# with rows, only the listed members (plus the owner) may see it
AUDIENCE_SQL = """(NOT EXISTS(SELECT 1 FROM list_shares s WHERE s.list_id=l.id)
                   OR EXISTS(SELECT 1 FROM list_shares s WHERE s.list_id=l.id AND s.user_id=?))"""


def list_audience_ok(con, list_id, uid):
    """May uid see this shared list? Yes when it's household-wide (no explicit
    audience) or uid is on its share list."""
    rows = con.execute("SELECT user_id FROM list_shares WHERE list_id=?", (list_id,)).fetchall()
    return not rows or uid in {r["user_id"] for r in rows}


def set_list_shares(con, list_id, owner_id, shared_with):
    """Replace a list's explicit audience. None = leave untouched; [] = everyone."""
    if shared_with is None:
        return
    valid = {r["id"] for r in con.execute("SELECT id FROM users").fetchall()}
    if not isinstance(shared_with, list):
        raise HTTPException(400, "shared_with must be a list of member ids")
    ids = ({int_or_400(x, "shared_with") for x in shared_with} & valid) - {owner_id}
    con.execute("DELETE FROM list_shares WHERE list_id=?", (list_id,))
    con.executemany("INSERT INTO list_shares(list_id,user_id) VALUES(?,?)",
                    [(list_id, i) for i in sorted(ids)])


def list_card(con, r):
    """One list-card summary (name, count, up-to-4 cover posters, visibility) from a
    lists row that carries an `n` item-count column."""
    covers = con.execute("""SELECT item_type, item_id FROM list_items
        WHERE list_id=? ORDER BY added_at DESC LIMIT 4""", (r["id"],)).fetchall()
    posters = []
    for c in covers:
        tbl, art = _item_art(c["item_type"])
        p = con.execute(f"SELECT {art} AS poster FROM {tbl} WHERE id=?", (c["item_id"],)).fetchone()
        if p and p["poster"]:
            posters.append(p["poster"])
    return {"id": r["id"], "name": r["name"], "is_default": bool(r["is_default"]),
            "count": r["n"], "posters": posters, "visibility": list_visibility(r)}


def list_cards(con, uid, viewer=None):
    """One user's list cards. A different viewer only sees shared lists whose
    audience includes them."""
    q = ("""SELECT l.*, (SELECT COUNT(*) FROM list_items li WHERE li.list_id=l.id) n
            FROM lists l WHERE l.user_id=?""")
    args = [uid]
    if viewer is not None and viewer != uid:
        q += f" AND l.visibility IN ({_ph(SHARED_VIS)}) AND {AUDIENCE_SQL}"
        args += [*SHARED_VIS, viewer]
    q += " ORDER BY l.is_default DESC, l.created_at"
    return [list_card(con, r) for r in con.execute(q, args).fetchall()]


def shared_list_cards(con, uid):
    """Other members' collab lists (whose audience includes uid) — jointly
    editable, so they appear in everyone's Lists tab."""
    rows = con.execute(f"""SELECT l.*, (SELECT COUNT(*) FROM list_items li WHERE li.list_id=l.id) n,
            (SELECT COALESCE(display_name, username) FROM users u WHERE u.id=l.user_id) owner
            FROM lists l WHERE l.user_id!=? AND l.visibility='collab' AND {AUDIENCE_SQL}
            ORDER BY l.created_at""", (uid, uid)).fetchall()
    return [dict(list_card(con, r), owner=r["owner"]) for r in rows]


@app.get("/api/lists")
def get_lists(user=Depends(current_user)):
    uid = user["id"]
    with db() as con:
        ensure_default_list(con, uid)
        out = list_cards(con, uid)
        shared = shared_list_cards(con, uid)
    return {"lists": out, "shared": shared}


@app.get("/api/lists/members")
def list_members(user=Depends(current_user)):
    """Every item that sits in one of my lists (mine + ones shared with me), as
    "type:id" keys — the app marks those tiles so you can see at a glance what's
    already on a list without opening each one."""
    uid = user["id"]
    with db() as con:
        rows = con.execute(f"""SELECT li.item_type t, li.item_id i, COUNT(*) n
            FROM list_items li JOIN lists l ON l.id=li.list_id
            WHERE l.user_id=? OR (l.visibility='collab' AND {AUDIENCE_SQL})
            GROUP BY li.item_type, li.item_id""", (uid, uid)).fetchall()
    return {"members": {f"{r['t']}:{r['i']}": r["n"] for r in rows}}


@app.get("/api/images/{item_type}/{tmdb_id}")
def item_images(item_type: str, tmdb_id: int, user=Depends(current_user)):
    """Poster + backdrop artwork for the full-screen gallery. English (or
    language-neutral) art first — a wall of foreign posters isn't what you want when
    you tap the cover."""
    if item_type not in ("show", "tv", "movie"):      # other ids aren't TMDB ids
        return {"posters": [], "backdrops": [], "count": 0}
    kind = "movie" if item_type == "movie" else "tv"

    def fetch():
        return tmdb(f"/{kind}/{tmdb_id}/images", include_image_language="en,null")
    d = _cached_get(f"img:{kind}:{tmdb_id}", fetch) or {}

    def pack(arr, what, thumb_size):
        out = []
        for x in arr or []:
            fp = x.get("file_path")
            if fp:
                out.append({"kind": what, "thumb": img(fp, thumb_size),
                            "full": img(fp, "original"),
                            "w": x.get("width"), "h": x.get("height"),
                            "lang": x.get("iso_639_1")})
        out.sort(key=lambda p: (p["lang"] not in (None, "en"), -(p["w"] or 0)))
        return out
    posters = pack(d.get("posters"), "poster", "w342")[:40]
    backdrops = pack(d.get("backdrops"), "backdrop", "w780")[:40]
    return {"posters": posters, "backdrops": backdrops,
            "count": len(posters) + len(backdrops)}


@app.get("/api/user/{username}/lists")
def user_lists(username: str, user=Depends(current_user)):
    """A user's lists for their profile — all of them if it's you, else only the public ones."""
    with db() as con:
        u = resolve_member(con, username)
        is_me = u["id"] == user["id"]
        if is_me:
            ensure_default_list(con, u["id"])
        out = list_cards(con, u["id"], viewer=user["id"])
    return {"user": user_public(u), "is_me": is_me, "lists": out}


@app.post("/api/lists")
def create_list(user=Depends(current_user), body=Depends(json_body)):
    name = str(body.get("name") or "").strip()
    if not name:
        raise HTTPException(400, "Give the list a name.")
    visibility = norm_vis(body.get("visibility"))
    with db() as con:
        cur = con.execute("INSERT INTO lists(user_id,name,visibility,created_at) VALUES(?,?,?,?)",
                          (user["id"], name, visibility, datetime.now().isoformat()))
        set_list_shares(con, cur.lastrowid, user["id"], body.get("shared_with"))
    return {"id": cur.lastrowid, "name": name, "visibility": visibility}


@app.post("/api/list/{list_id}/visibility")
def set_list_visibility(list_id: int, user=Depends(current_user), body=Depends(json_body)):
    visibility = norm_vis(body.get("visibility"))
    with db() as con:
        if not con.execute("SELECT 1 FROM lists WHERE id=? AND user_id=?",
                           (list_id, user["id"])).fetchone():
            raise HTTPException(404)
        con.execute("UPDATE lists SET visibility=? WHERE id=?", (visibility, list_id))
        set_list_shares(con, list_id, user["id"], body.get("shared_with"))
        shared = [r["user_id"] for r in con.execute(
            "SELECT user_id FROM list_shares WHERE list_id=?", (list_id,)).fetchall()]
    return {"ok": True, "visibility": visibility, "shared_with": shared}


@app.delete("/api/list/{list_id}")
def delete_list(list_id: int, user=Depends(current_user)):
    with db() as con:
        r = con.execute("SELECT is_default FROM lists WHERE id=? AND user_id=?",
                        (list_id, user["id"])).fetchone()
        if not r:
            raise HTTPException(404)
        if r["is_default"]:
            raise HTTPException(400, "can't delete the default list")
        con.execute("DELETE FROM list_items WHERE list_id=?", (list_id,))
        con.execute("DELETE FROM list_shares WHERE list_id=?", (list_id,))
        con.execute("DELETE FROM lists WHERE id=?", (list_id,))
    return {"ok": True}


@app.get("/api/list/{list_id}")
def get_list(list_id: int, user=Depends(current_user)):
    with db() as con:
        l = con.execute("SELECT * FROM lists WHERE id=?", (list_id,)).fetchone()
        if not l:
            raise HTTPException(404)
        visibility = list_visibility(l)
        is_owner = l["user_id"] == user["id"]
        # owner sees any of their lists; others may see shared (public/collab) ones
        # whose audience includes them (404 hides the rest)
        if not is_owner and (visibility not in SHARED_VIS
                             or not list_audience_ok(con, list_id, user["id"])):
            raise HTTPException(404)
        owner = con.execute("SELECT * FROM users WHERE id=?", (l["user_id"],)).fetchone()
        items = con.execute("SELECT * FROM list_items WHERE list_id=? ORDER BY added_at DESC",
                            (list_id,)).fetchall()
        out = [x for x in (list_item_row(con, it, user["id"]) for it in items) if x]
        shared_with = ([r["user_id"] for r in con.execute(
            "SELECT user_id FROM list_shares WHERE list_id=?", (list_id,)).fetchall()]
            if is_owner else None)
    # collab lists: any member in the audience can add/remove; only the owner can rename/delete/reshare
    can_edit = is_owner or visibility == "collab"
    return {"id": l["id"], "name": l["name"], "is_default": bool(l["is_default"]),
            "visibility": visibility, "is_owner": is_owner, "can_edit": can_edit,
            "shared_with": shared_with, "owner": user_public(owner), "items": out}


@app.post("/api/list/{list_id}/item")
def list_item_toggle(list_id: int, user=Depends(current_user), body=Depends(json_body)):
    it_type, it_id = body.get("item_type"), int_or_400(body.get("item_id"), "item_id")
    if it_type not in ("show", "movie", "book", "manga"):
        raise HTTPException(400, "item_type must be show, movie, book or manga")
    with db() as con:
        l = con.execute("SELECT user_id, visibility FROM lists WHERE id=?", (list_id,)).fetchone()
        if not l:
            raise HTTPException(404)
        # owner always; on a collab list any member in its audience may add/remove
        if l["user_id"] != user["id"] and (list_visibility(l) != "collab"
                                           or not list_audience_ok(con, list_id, user["id"])):
            raise HTTPException(403, "not allowed to edit this list")
        if body.get("remove"):
            con.execute("DELETE FROM list_items WHERE list_id=? AND item_type=? AND item_id=?",
                        (list_id, it_type, it_id))
        else:
            ensure_read_item(con, it_type, it_id)
            if it_type == "show" and not con.execute("SELECT 1 FROM shows WHERE id=?", (it_id,)).fetchone():
                if not upsert_show(con, it_id):     # else the list counts something it can't show
                    raise HTTPException(404, "not found on TMDB")
            elif it_type == "movie" and not con.execute("SELECT 1 FROM movies WHERE id=?", (it_id,)).fetchone():
                if not upsert_movie(con, it_id):
                    raise HTTPException(404, "not found on TMDB")
            con.execute("""INSERT OR IGNORE INTO list_items(list_id,item_type,item_id,added_at)
                VALUES(?,?,?,?)""", (list_id, it_type, it_id, datetime.now().isoformat()))
    return {"ok": True}


@app.get("/api/item/{item_type}/{item_id}/lists")
def item_lists(item_type: str, item_id: int, user=Depends(current_user)):
    """Which of my lists contain this item (for the add-to-list menu)."""
    with db() as con:
        ensure_default_list(con, user["id"])
        rows = con.execute(f"""SELECT l.id, l.name, l.is_default, l.user_id, l.visibility,
            (SELECT 1 FROM list_items li WHERE li.list_id=l.id AND li.item_type=? AND li.item_id=?) has,
            (SELECT COALESCE(display_name, username) FROM users u WHERE u.id=l.user_id) owner
            FROM lists l WHERE l.user_id=? OR (l.visibility='collab' AND {AUDIENCE_SQL})
            ORDER BY (l.user_id!=?), l.is_default DESC, l.created_at""",
            (item_type, item_id, user["id"], user["id"], user["id"])).fetchall()
    out = []
    for r in rows:
        mine = r["user_id"] == user["id"]
        out.append({"id": r["id"], "name": r["name"], "is_default": bool(r["is_default"]),
                    "has": bool(r["has"]), "collab": not mine,
                    "owner": None if mine else r["owner"]})
    return {"lists": out}


# ---------------------------------------------------------------- external community reviews

_trakt_id_cache = {}
_ext_cache = {}


def trakt_get(path, **params):
    """None when Trakt isn't set up, [] when it doesn't know the item. An outage raises
    httpx.HTTPError, so it can't be cached as "nothing there"."""
    with db() as con:
        cid = setting(con, "trakt_client_id")
    if not cid:
        return None
    r = _http.get(f"https://api.trakt.tv{path}", params=params,
                  headers={"trakt-api-version": "2", "trakt-api-key": cid,
                           "User-Agent": "marquee/1.0"}, timeout=15)
    if r.status_code == 404:
        return []
    r.raise_for_status()
    return r.json()


def trakt_id_for(tmdb_id, kind):
    key = (tmdb_id, kind)
    if key in _trakt_id_cache:
        return _trakt_id_cache[key]
    res = trakt_get(f"/search/tmdb/{tmdb_id}", type="show" if kind == "tv" else "movie")
    if res is None:
        return None
    tid = None
    if res:
        node = res[0].get("show" if kind == "tv" else "movie", {})
        tid = node.get("ids", {}).get("trakt")
    _trakt_id_cache[key] = tid
    return tid


def trakt_comments(url_path, limit):
    """Yields as it goes, so an outage halfway through keeps the comments already read."""
    seen = set()
    for sort in ("likes", "newest"):
        cs = trakt_get(f"{url_path}/{sort}", limit=limit, extended="full") or []
        for c in cs:
            cid = c.get("id")
            if cid in seen or not c.get("comment") or c.get("spoiler"):
                continue
            seen.add(cid)
            yield {"source": "Trakt", "author": (c.get("user") or {}).get("username"),
                   "rating": c.get("user_rating"), "likes": c.get("likes", 0),
                   "body": c["comment"][:1400], "date": (c.get("created_at") or "")[:10]}


def show_is_anime(show_id):
    with db() as con:
        r = con.execute("SELECT title, genres, details FROM shows WHERE id=?", (show_id,)).fetchone()
    if not r:
        return None
    genres = (r["genres"] or "")
    origin = ""
    try:
        origin = (json.loads(r["details"] or "{}") or {}).get("origin", "")
    except (json.JSONDecodeError, TypeError):
        pass
    is_anime = "Animation" in genres and ("JP" in origin or not origin)
    return r["title"] if is_anime else None


def mal_reviews(title):
    """MyAnimeList reviews via the free Jikan API. Raises httpx.HTTPError on outage/rate-limit."""
    if not title:
        return []
    s = _http.get("https://api.jikan.moe/v4/anime",
                  params={"q": title, "limit": 1, "sfw": "true"}, timeout=6)
    s.raise_for_status()
    found = s.json().get("data")
    if not found:
        return []
    rv = _http.get(f"https://api.jikan.moe/v4/anime/{found[0]['mal_id']}/reviews", timeout=6)
    rv.raise_for_status()
    out = []
    for r in (rv.json().get("data") or [])[:6]:
        out.append({"source": "MyAnimeList", "author": (r.get("user") or {}).get("username"),
                    "rating": r.get("score"), "likes": (r.get("reactions") or {}).get("overall", 0),
                    "body": (r.get("review") or "")[:1400], "date": (r.get("date") or "")[:10]})
    return out


def split_episode_id(item_id):
    """(show id, season, number) from the single id the apps build for an episode review."""
    return item_id // 1000000, (item_id % 1000000) // 1000, item_id % 1000


@app.get("/api/external_reviews/{item_type}/{item_id}")
def external_reviews(item_type: str, item_id: int, user=Depends(current_user)):
    if item_type not in ("show", "movie", "episode"):
        return {"reviews": []}   # books/manga ids are NOT TMDB ids
    ck = f"{item_type}:{item_id}"
    hit = _ext_cache.get(ck)
    if hit and time.time() - hit[0] < 43200:
        return hit[1]
    failed = []

    def ask(fetch):
        got = []
        try:
            got.extend(fetch())
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as ex:
            failed.append(True)
            log.warning("external reviews for %s: %s", ck, _err_text(ex))
        return got

    def from_trakt():
        kind, tmdb_id, sub = "movie" if item_type == "movie" else "tv", item_id, ""
        if item_type == "episode":
            tmdb_id, season, number = split_episode_id(item_id)
            sub = f"/seasons/{season}/episodes/{number}"
        tid = trakt_id_for(tmdb_id, kind)
        if not tid:
            return []
        return trakt_comments(f"/{'shows' if kind == 'tv' else 'movies'}/{tid}{sub}/comments", 25)

    def from_tmdb():
        d = tmdb(f"/{'tv' if item_type == 'show' else 'movie'}/{item_id}/reviews")
        if d is None:
            raise ValueError("no answer from TMDB")
        return [{"source": "TMDB", "author": r.get("author"),
                 "rating": (r.get("author_details") or {}).get("rating"), "likes": 0,
                 "body": (r.get("content") or "")[:1400], "date": (r.get("created_at") or "")[:10]}
                for r in (d.get("results") or [])[:10]]

    sources = [from_trakt]
    if item_type != "episode":
        sources.append(from_tmdb)
    if item_type == "show":
        sources.append(lambda: mal_reviews(show_is_anime(item_id)))
    out = [x for got in _parallel(ask, sources) for x in got]
    out.sort(key=lambda x: x.get("likes") or 0, reverse=True)
    data = {"reviews": out[:40]}
    now = time.time()
    if not failed:
        for k in [k for k, (at, _) in list(_ext_cache.items()) if now - at >= 43200]:
            _ext_cache.pop(k, None)
        _ext_cache[ck] = (now, data)
    return data


# ---------------------------------------------------------------- reviews (shared)

def _person(row):
    return {"username": row["username"],
            "display_name": row["display_name"] or row["username"], "avatar": row["avatar"]}


@app.get("/api/reviews/{item_type}/{item_id}")
def get_reviews(item_type: str, item_id: int, user=Depends(current_user)):
    with db() as con:
        rows = con.execute("""SELECT r.*, u.username, u.display_name, u.avatar
            FROM reviews r JOIN users u ON u.id=r.user_id
            WHERE r.item_type=? AND r.item_id=? ORDER BY r.updated_at DESC""",
            (item_type, item_id)).fetchall()
        replies_by = {}
        ids = [r["id"] for r in rows]
        if ids:
            for x in con.execute(f"""SELECT rr.*, u.username, u.display_name, u.avatar
                FROM review_replies rr JOIN users u ON u.id=rr.user_id
                WHERE rr.review_id IN ({_ph(ids)}) ORDER BY rr.created_at ASC""", ids).fetchall():
                replies_by.setdefault(x["review_id"], []).append(
                    {"id": x["id"], "body": x["body"], "created_at": x["created_at"],
                     "mine": x["user_id"] == user["id"], "author": _person(x)})
    reviews = [{"id": r["id"], "rating": r["rating"], "body": r["body"],
                "created_at": r["created_at"], "updated_at": r["updated_at"],
                "mine": r["user_id"] == user["id"], "author": _person(r),
                "replies": replies_by.get(r["id"], [])} for r in rows]
    return {"reviews": reviews}


@app.post("/api/reviews/{item_type}/{item_id}")
def post_review(item_type: str, item_id: int, user=Depends(current_user), body=Depends(json_body)):
    if item_type not in ("show", "movie", "episode", "book", "manga", "game"):
        raise HTTPException(400, "item_type must be show, movie, episode, book, manga or game")
    rating = rating_or_none(body.get("rating"))
    text = str(body.get("body") or "").strip()
    if not text and not rating:
        raise HTTPException(400, "Add a rating or some words.")
    now = datetime.now().isoformat()
    with db(write=True) as con:
        is_new = not con.execute("SELECT 1 FROM reviews WHERE user_id=? AND item_type=? AND item_id=?",
                                 (user["id"], item_type, item_id)).fetchone()
        con.execute("""INSERT INTO reviews(user_id,item_type,item_id,rating,body,created_at,updated_at)
            VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(user_id,item_type,item_id) DO UPDATE SET
              rating=excluded.rating, body=excluded.body, updated_at=excluded.updated_at""",
            (user["id"], item_type, item_id, rating, text, now, now))
    if is_new:
        notify_new_review(item_type, item_id, user)
    return {"ok": True}


@app.delete("/api/review/{review_id}")
def delete_review(review_id: int, user=Depends(current_user)):
    with db() as con:
        cur = con.execute("DELETE FROM reviews WHERE id=? AND user_id=?", (review_id, user["id"]))
        if cur.rowcount:            # only the author's own delete takes the thread with it
            con.execute("DELETE FROM review_replies WHERE review_id=?", (review_id,))
    return {"ok": True}


@app.post("/api/review/{review_id}/reply")
def post_reply(review_id: int, user=Depends(current_user), body=Depends(json_body)):
    text = str(body.get("body") or "").strip()
    if not text:
        raise HTTPException(400, "Write something first.")
    now = datetime.now().isoformat()
    with db() as con:
        rv = con.execute("SELECT user_id, item_type, item_id FROM reviews WHERE id=?",
                         (review_id,)).fetchone()
        if not rv:
            raise HTTPException(404, "no such review")
        con.execute("INSERT INTO review_replies(review_id,user_id,body,created_at) VALUES(?,?,?,?)",
                    (review_id, user["id"], text, now))
    # notify the review author (and prior repliers) that someone replied — #21
    notify_reply(review_id, rv, user)
    return {"ok": True}


@app.delete("/api/reply/{reply_id}")
def delete_reply(reply_id: int, user=Depends(current_user)):
    with db() as con:
        con.execute("DELETE FROM review_replies WHERE id=? AND user_id=?", (reply_id, user["id"]))
    return {"ok": True}


# ---------------------------------------------------------------- notifications
def fmt_when(iso):
    try:
        return datetime.strptime(iso[:10], "%Y-%m-%d").strftime("%b %-d")
    except (ValueError, TypeError):
        return iso or ""


# (type, human label, help text, default value). All prefs default OFF per user.
NOTIF_TYPES = [
    ("reply",      "Replies to your reviews",      "When someone replies to a review or comment you wrote.", None),
    ("comment",    "New reviews on your watches",  "When someone reviews a show, movie or episode you've watched.", None),
    ("airing",     "New episode airing soon",      "Before a new episode of a show you follow airs. Pick how far ahead below.", "1"),
    ("new_season", "A followed show returns",      "A new season of a show you follow gets a premiere date.", None),
    ("available",  "Your request is ready",        "A title you requested finishes downloading and is on Plex.", None),
    ("plex",       "Auto-tracked from Plex",       "Marquee marks something watched because you played it in Plex.", None),
    ("new_chapter", "New manga chapters",          "A new chapter of a series you're reading is out (manga tracking only).", None),
]
NOTIF_DEFAULT = {t: dv for t, _, _, dv in NOTIF_TYPES}


def notif_pref(con, user_id, ntype):
    row = con.execute("SELECT enabled, value FROM notif_prefs WHERE user_id=? AND type=?",
                      (user_id, ntype)).fetchone()
    if not row:
        return (False, NOTIF_DEFAULT.get(ntype))
    return (bool(row["enabled"]), row["value"] if row["value"] is not None else NOTIF_DEFAULT.get(ntype))


def push_notif(con, user_id, ntype, title, body, link, dedup=None, seed=False):
    """Insert a notification if the user has this type enabled (and it's not a dupe).
    seed=True records the dedup marker WITHOUT notifying — used when a scan-based type is
    first enabled, so it never backfills alerts for items that already match."""
    if seed:
        if dedup:
            con.execute("INSERT OR IGNORE INTO notif_sent(user_id,dedup,created_at) VALUES(?,?,?)",
                        (user_id, dedup, datetime.now().isoformat()))
        return False
    en, _ = notif_pref(con, user_id, ntype)
    if not en:
        return False
    if dedup and con.execute("SELECT 1 FROM notif_sent WHERE user_id=? AND dedup=?",
                             (user_id, dedup)).fetchone():
        return False
    now = datetime.now().isoformat()
    con.execute("INSERT INTO notifications(user_id,type,title,body,link,created_at) VALUES(?,?,?,?,?,?)",
                (user_id, ntype, title, body, link, now))
    if dedup:
        con.execute("INSERT OR IGNORE INTO notif_sent(user_id,dedup,created_at) VALUES(?,?,?)",
                    (user_id, dedup, now))
    # also fire an OS-level push (non-blocking) to the user's installed devices
    threading.Thread(target=deliver_push, args=(user_id, title, body, link), daemon=True).start()
    return True


def review_link(item_type, item_id):
    if item_type == "episode":
        show_id, season, number = split_episode_id(item_id)
        return f"show/{show_id}/e/{season}/{number}"
    if item_type in ("movie", "book", "manga", "game"):
        return f"{item_type}/{item_id}"
    return f"show/{item_id}"


def episode_words(season, number):
    return f"Special {number}" if season == 0 else f"Season {season}, episode {number}"


def _review_subject(con, item_type, item_id):
    """What a review is about: (title or None, "Season 1, episode 4" for an episode else "")."""
    where = ""
    if item_type == "episode":
        item_id, season, number = split_episode_id(item_id)
        item_type, where = "show", episode_words(season, number)
    tbl = {"show": "shows", "movie": "movies", "book": "books", "manga": "manga", "game": "games"}.get(item_type)
    r = tbl and con.execute(f"SELECT title FROM {tbl} WHERE id=?", (item_id,)).fetchone()
    return (r["title"] if r else None), where


def _actor_name(actor):
    return actor.get("display_name") or actor.get("username") or "Someone"


def notify_reply(review_id, rv, actor):
    """Someone replied — notify the review author and anyone else in the thread."""
    with db() as con:
        recips = set()
        if rv["user_id"] != actor["id"]:
            recips.add(rv["user_id"])
        for x in con.execute("SELECT DISTINCT user_id FROM review_replies WHERE review_id=?",
                             (review_id,)).fetchall():
            if x["user_id"] != actor["id"]:
                recips.add(x["user_id"])
        link = review_link(rv["item_type"], rv["item_id"])
        about, where = _review_subject(con, rv["item_type"], rv["item_id"])
        of = f" of {about}" if about else ""
        for uid in recips:
            whose = "your" if uid == rv["user_id"] else "a"
            push_notif(con, uid, "reply", f"{_actor_name(actor)} replied to {whose} review{of}", where, link)


def notify_new_review(item_type, item_id, actor):
    """A new review was posted — notify others who have watched that item."""
    with db() as con:
        if item_type == "movie":
            rows = con.execute("SELECT DISTINCT user_id FROM movie_states WHERE movie_id=? AND state='watched'",
                               (item_id,)).fetchall()
        elif item_type == "episode":
            rows = con.execute("SELECT DISTINCT user_id FROM watches WHERE show_id=? AND season=? AND number=?",
                               split_episode_id(item_id)).fetchall()
        elif item_type in ("book", "manga"):
            # people who've actually opened it — a "want to read" shelf spot is a
            # wish, and a review would spoil the thing they haven't started
            rows = con.execute(f"""SELECT DISTINCT user_id FROM {item_type}_states
                WHERE {item_type}_id=? AND state IN ('reading','finished')""", (item_id,)).fetchall()
        elif item_type == "game":
            rows = con.execute("""SELECT DISTINCT user_id FROM game_states
                WHERE game_id=? AND state IN ('playing','finished','dropped','played')""", (item_id,)).fetchall()
        else:
            rows = con.execute("SELECT DISTINCT user_id FROM watches WHERE show_id=?", (item_id,)).fetchall()
        verb = "read" if item_type in ("book", "manga") else "played" if item_type == "game" else "watched"
        about, where = _review_subject(con, item_type, item_id)
        link, title = review_link(item_type, item_id), f"{_actor_name(actor)} reviewed {about or f'something you {verb}'}"
        for r in rows:
            if r["user_id"] != actor["id"]:
                push_notif(con, r["user_id"], "comment", title, where, link)


def notify_auto_tracked(con, new_watches):
    """Tell a user Marquee auto-marked things watched from Plex (grouped per show/movie)."""
    eps, movies = {}, []
    for uid, mtype, tid, s, n in new_watches:
        if mtype == "episode":
            eps.setdefault((uid, tid), []).append((s, n))
        else:
            movies.append((uid, tid))
    for (uid, show), lst in eps.items():
        row = con.execute("SELECT title FROM shows WHERE id=?", (show,)).fetchone()
        name = row["title"] if row else "a show"
        if len(lst) == 1:
            s, n = lst[0]
            push_notif(con, uid, "plex", f"Marked {name} as watched", f"{episode_words(s, n)}, played on Plex",
                       f"show/{show}/e/{s}/{n}")
        else:
            push_notif(con, uid, "plex", f"Marked {len(lst)} episodes of {name} as watched",
                       "Played on Plex", f"show/{show}")
    for uid, mid in movies:
        row = con.execute("SELECT title FROM movies WHERE id=?", (mid,)).fetchone()
        push_notif(con, uid, "plex", f"Marked {row['title'] if row else 'a movie'} as watched",
                   "Played on Plex", f"movie/{mid}")


AIRING_HOUR = 9        # alerts about air dates wait for the morning, household time


def scan_airing(con):
    now = datetime.now()       # read once: the scan must not straddle midnight
    today = now.date()
    today_s = today.isoformat()
    soon = (today + timedelta(days=14)).isoformat()   # premiere look-ahead window
    # A premiere found overnight is noted and sent by the first scan after nine. The note is
    # what still sends it when the server was down past the premiere itself; what it says is
    # read from the catalogue then, so a date that moved or went is never announced.
    waiting = {(r["user_id"], r["show_id"], r["season"]): r["found_on"]
               for r in con.execute("SELECT * FROM premieres_waiting")}

    def premieres(uid, show_id, from_season):
        for e in con.execute("""SELECT season, air_date FROM episodes WHERE show_id=? AND number=1
                AND season>=? AND air_date<=? ORDER BY air_date""", (show_id, from_season, soon)).fetchall():
            if e["air_date"] < min(today_s, waiting.get((uid, show_id, e["season"]), today_s)):
                continue
            if now.hour >= AIRING_HOUR:
                yield e
            else:
                con.execute("INSERT OR IGNORE INTO premieres_waiting(user_id,show_id,season,found_on) VALUES(?,?,?,?)",
                            (uid, show_id, e["season"], today_s))

    def premiere_words(e):
        return f"{'premieres' if e['air_date'] >= today_s else 'premiered'} {fmt_when(e['air_date'])}"
    prefs = {}
    for f in con.execute("SELECT user_id, show_id FROM follows WHERE archived=0").fetchall():
        uid = f["user_id"]
        if uid not in prefs:
            prefs[uid] = (*notif_pref(con, uid, "airing"), notif_pref(con, uid, "new_season")[0])
        en, val, ns_en = prefs[uid]
        if not en and not ns_en:
            continue
        sh = con.execute("SELECT title FROM shows WHERE id=?", (f["show_id"],)).fetchone()
        sname = sh["title"] if sh else "A show"
        started = con.execute("SELECT 1 FROM watches WHERE user_id=? AND show_id=? LIMIT 1",
                              (uid, f["show_id"])).fetchone()
        if not started:
            # on the watchlist, not begun: weekly episode pings for a show you haven't
            # started are noise — but a premiere (season 1 included) is the moment it
            # becomes something you can start
            for e in premieres(uid, f["show_id"], 1):
                which = "" if e["season"] == 1 else f"season {e['season']} "
                push_notif(con, uid, "new_season" if ns_en else "airing",
                           f"{sname} {which}{premiere_words(e)}",
                           "On your watchlist", f"show/{f['show_id']}",
                           dedup=f"newseason:{f['show_id']}:{e['season']}")
            continue
        if en and now.hour >= AIRING_HOUR:
            # `val` is a comma-separated set of lead times in days (0 = "when it airs")
            leads = {max(0, int(x)) for x in str(val or "1").split(",")
                     if x.strip().lstrip("-").isdigit()} or {1}
            for d in sorted(leads):
                target = (today + timedelta(days=d)).isoformat()
                for e in con.execute("""SELECT season, number, title FROM episodes
                    WHERE show_id=? AND air_date=? AND season>0 ORDER BY season, number""",
                    (f["show_id"], target)).fetchall():
                    when = "today" if d == 0 else ("tomorrow" if d == 1 else f"in {d} days")
                    push_notif(con, uid, "airing", f"{sname} airs {when}",
                               episode_words(e["season"], e["number"]) + (f": {e['title']}" if e["title"] else ""), f"show/{f['show_id']}/e/{e['season']}/{e['number']}",
                               dedup=f"airing:{f['show_id']}:{e['season']}:{e['number']}:{d}")
        if ns_en:
            for e in premieres(uid, f["show_id"], 2):
                push_notif(con, uid, "new_season", f"{sname} season {e['season']} {premiere_words(e)}",
                           "", f"show/{f['show_id']}", dedup=f"newseason:{f['show_id']}:{e['season']}")
    if now.hour >= AIRING_HOUR and waiting:
        con.execute("DELETE FROM premieres_waiting")


def scan_available(con, seed=False, only_user=None):
    url, key = overseerr_cfg(con)
    if not url or not key:
        return
    umap = {r["plex_username"]: r["id"] for r in
            con.execute("SELECT id, plex_username FROM users WHERE plex_username IS NOT NULL").fetchall()}
    if not umap:
        return
    try:
        r = _http.get(f"{url}/api/v1/request", params={"take": 100, "filter": "available", "sort": "modified"},
                      headers={"X-Api-Key": key}, timeout=15)
        r.raise_for_status()
        results = r.json().get("results", [])
    except (httpx.HTTPError, ValueError):
        return
    for req in results:
        m = req.get("media") or {}
        if m.get("status") != 5:
            continue
        uid = umap.get((req.get("requestedBy") or {}).get("plexUsername"))
        tmdb, mt = m.get("tmdbId"), m.get("mediaType")
        if not uid or not tmdb or (only_user and uid != only_user):
            continue
        table = "shows" if mt == "tv" else "movies"
        row = con.execute(f"SELECT title FROM {table} WHERE id=?", (tmdb,)).fetchone()
        name = row["title"] if row else "Your request"
        push_notif(con, uid, "available", f"{name} is ready to watch on Plex", "",
                   f"{'show' if mt == 'tv' else 'movie'}/{tmdb}", dedup=f"available:{mt}:{tmdb}", seed=seed)


_airing_scan = {"day": None}        # the day the morning scan last ran


def airing_tick():
    """The regular scan comes round every half hour from whenever the server started; this
    one makes the alerts that waited for the morning go out at 9:00, or as soon as the server
    is back after that."""
    now = datetime.now()
    if now.hour < AIRING_HOUR or _airing_scan["day"] == now.date():
        return
    with db(write=True) as con:
        scan_airing(con)
    _airing_scan["day"] = now.date()


def notif_scan():
    # the write lock from the start: two scans at once would both find an alert unsent
    with db(write=True) as con:
        scan_airing(con)
    with db() as con:          # its own: this one waits on Overseerr before it writes anything
        scan_available(con)


@app.get("/api/notifications")
def list_notifications(user=Depends(current_user), limit: int = 60):
    """The newest `limit` notifications (60 at most) and how many are unread. ?limit=0 is the
    bell's poll: the same shape with no items."""
    limit = max(0, min(limit, 60))
    with db() as con:
        rows = con.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT ?",
                           (user["id"], limit)).fetchall() if limit else []
        unread = con.execute("SELECT COUNT(*) c FROM notifications WHERE user_id=? AND read_at IS NULL",
                            (user["id"],)).fetchone()["c"]
    return {"unread": unread, "items": [
        {"id": r["id"], "type": r["type"], "title": r["title"], "body": r["body"],
         "link": r["link"], "created_at": r["created_at"], "read": r["read_at"] is not None} for r in rows]}


@app.post("/api/notifications/read")
def mark_notifications_read(user=Depends(current_user), body=Depends(json_body)):
    nid = int_or_400(body["id"], "id") if body.get("id") else None
    now = datetime.now().isoformat()
    with db() as con:
        if nid:
            con.execute("UPDATE notifications SET read_at=? WHERE id=? AND user_id=? AND read_at IS NULL",
                        (now, nid, user["id"]))
        else:
            con.execute("UPDATE notifications SET read_at=? WHERE user_id=? AND read_at IS NULL",
                        (now, user["id"]))
    return {"ok": True}


@app.get("/api/notifications/prefs")
def get_notif_prefs(user=Depends(current_user)):
    with db() as con:
        prefs = {t: notif_pref(con, user["id"], t) for t in NOTIF_DEFAULT}
    return {"prefs": [{"type": t, "label": label, "help": help_, "has_days": t == "airing",
                       "enabled": prefs[t][0], "value": prefs[t][1]}
                      for t, label, help_, _ in NOTIF_TYPES
                      if t != "new_chapter" or user_feats(user).get("manga")]}


@app.post("/api/notifications/prefs")
def set_notif_prefs(user=Depends(current_user), body=Depends(json_body)):
    t = str(body.get("type") or "")
    if t not in NOTIF_DEFAULT:
        raise HTTPException(400, "unknown type")
    val, enabled = body.get("value"), bool(body.get("enabled"))
    with db() as con:
        con.execute("""INSERT INTO notif_prefs(user_id,type,enabled,value) VALUES(?,?,?,?)
            ON CONFLICT(user_id,type) DO UPDATE SET enabled=excluded.enabled, value=excluded.value""",
            (user["id"], t, 1 if enabled else 0, str(val) if val is not None else None))
    # never backfill: when "request ready" is turned on, baseline everything already available
    # so only titles that become available AFTER this fire an alert
    if enabled and t == "available":
        threading.Thread(target=_seed_available, args=(user["id"],), daemon=True).start()
    return {"ok": True}


def _seed_available(user_id):
    try:
        with db() as con:
            scan_available(con, seed=True, only_user=user_id)
    except Exception:  # noqa: BLE001
        log.exception("seed_available failed")


@app.post("/api/plex/poll")
def trigger_plex_poll(_=Depends(admin_user)):
    return {"result": plex_poll_once()}


# ---- web push (VAPID) — real OS-level notifications for installed PWAs ----
def ensure_vapid():
    if not PUSH_OK:
        return
    with db() as con:
        pub, pem = setting(con, "vapid_public"), setting(con, "vapid_private_pem")
    if not (pub and pem):
        priv = ec.generate_private_key(ec.SECP256R1())
        pem = priv.private_bytes(_cser.Encoding.PEM, _cser.PrivateFormat.PKCS8,
                                 _cser.NoEncryption()).decode()
        pub = base64.urlsafe_b64encode(priv.public_key().public_bytes(
            _cser.Encoding.X962, _cser.PublicFormat.UncompressedPoint)).rstrip(b"=").decode()
        with db() as con:
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('vapid_public',?)", (pub,))
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('vapid_private_pem',?)", (pem,))
        log.info("generated VAPID keypair for web push")
    # always rewritten: clients subscribe with the database's key, so a file left over from
    # another database would sign pushes they reject
    path = os.path.join(DATA, "vapid_private.pem")
    with open(path, "w") as f:
        f.write(pem)
    os.chmod(path, 0o600)


def deliver_push(user_id, title, body, link):
    """Send an OS-level web push to all of a user's devices; prune expired subscriptions.
    Returns how each one went: {"sent": n, "expired": n, "failed": n}."""
    out = {"sent": 0, "expired": 0, "failed": 0}
    if not PUSH_OK:
        return out
    with db() as con:
        subs = con.execute("SELECT * FROM push_subscriptions WHERE user_id=?", (user_id,)).fetchall()
    payload = json.dumps({"title": title, "body": body or "", "link": link or ""})
    pem_path = os.path.join(DATA, "vapid_private.pem")
    for s in subs:
        try:
            webpush(subscription_info={"endpoint": s["endpoint"],
                                       "keys": {"p256dh": s["p256dh"], "auth": s["auth"]}},
                    data=payload, vapid_private_key=pem_path, vapid_claims={"sub": VAPID_SUB}, timeout=10)
            out["sent"] += 1
        except WebPushException as ex:
            if getattr(ex.response, "status_code", None) in (404, 410):
                out["expired"] += 1
                with db() as con:
                    con.execute("DELETE FROM push_subscriptions WHERE endpoint=?", (s["endpoint"],))
            else:
                out["failed"] += 1
                log.warning("web push failed: %s", ex)
        except Exception:  # noqa: BLE001
            out["failed"] += 1
            log.exception("web push error")
    return out


@app.get("/api/push/pubkey")
def push_pubkey(user=Depends(current_user)):
    with db() as con:
        return {"enabled": PUSH_OK, "key": setting(con, "vapid_public")}


def _push_endpoint_ok(url):
    """Will the server POST to this address? A push service can be on the household's own
    network (a self-hosted UnifiedPush one), but never on this machine itself."""
    try:
        u = urllib.parse.urlsplit(str(url))
        host = (u.hostname or "").rstrip(".").lower()
    except ValueError:
        return False
    if u.scheme not in ("http", "https") or not host or host == "localhost" or host.endswith(".localhost"):
        return False
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return not host.replace(".", "").isdigit()       # 2130706433 is 127.0.0.1
    return not (ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast)


@app.post("/api/push/subscribe")
def push_subscribe(user=Depends(current_user), body=Depends(json_body)):
    sub = body
    ep, keys = sub.get("endpoint"), (sub.get("keys") or {})
    if not ep or not keys.get("p256dh") or not keys.get("auth"):
        raise HTTPException(400, "bad subscription")
    if not _push_endpoint_ok(ep):
        raise HTTPException(400, "bad subscription")
    with db() as con:
        con.execute("""INSERT INTO push_subscriptions(user_id,endpoint,p256dh,auth,created_at)
            VALUES(?,?,?,?,?) ON CONFLICT(endpoint) DO UPDATE SET
              user_id=excluded.user_id, p256dh=excluded.p256dh, auth=excluded.auth""",
            (user["id"], ep, keys["p256dh"], keys["auth"], datetime.now().isoformat()))
    return {"ok": True}


@app.post("/api/push/unsubscribe")
def push_unsubscribe(user=Depends(current_user), body=Depends(json_body)):
    ep = str(body.get("endpoint") or "")
    with db() as con:
        con.execute("DELETE FROM push_subscriptions WHERE endpoint=? AND user_id=?", (ep, user["id"]))
    return {"ok": True}


@app.post("/api/push/test")
def push_test(user=Depends(current_user)):
    """Send a test to this member's devices and say what came of it. `ok` means a push
    service took at least one; otherwise `reason` is no_device (none registered, or the ones
    there were have expired), rejected or unavailable."""
    if not PUSH_OK:
        return {"ok": False, "reason": "unavailable", "devices": 0, "sent": 0, "failed": 0}
    got = deliver_push(user["id"], "Test notification", "Notifications work on this device.", "")
    out = {"ok": got["sent"] > 0, "devices": got["sent"] + got["failed"], "sent": got["sent"], "failed": got["failed"]}
    if not out["ok"]:
        out["reason"] = "rejected" if got["failed"] else "no_device"
    return out


# ---------------------------------------------------------------- home / watch next

# ---- request validation. Ratings and dates are echoed into other members' screens and
# parsed by the stats code, so they're checked on the way in, not trusted on the way out.
def rating_or_none(v, real=False):
    """None, or a whole number from 1 to 10. Callers that keep halves (books) take (0, 10]."""
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        raise HTTPException(400, "rating must be a number")
    try:
        n = float(v)
    except (TypeError, ValueError):
        raise HTTPException(400, "rating must be a number")
    if not 0 < n <= 10 or (n < 1 and not real):
        raise HTTPException(400, "rating must be between 1 and 10")
    return n if real else int(round(n))


def date_or_none(v, field="date"):
    """None, "YYYY-MM-DD", or a naive household-local ISO timestamp. Everything stored is one
    of those two spellings, because dates are compared and sliced as text all over."""
    if v is None or v == "":
        return None
    s = str(v)
    try:
        try:
            out = d = date.fromisoformat(s)
        except ValueError:
            out = d = datetime.fromisoformat(s)
            if d.tzinfo:
                out = d.astimezone().replace(tzinfo=None)
    except (ValueError, OverflowError):
        raise HTTPException(400, f"{field} must be an ISO date")
    if d.year < 1900:
        raise HTTPException(400, f"{field} is too long ago")
    return out.isoformat()


def int_or_400(v, field="value"):
    try:
        return int(v)
    except (TypeError, ValueError, OverflowError):
        raise HTTPException(400, f"{field} must be a whole number")


def today():
    return date.today().isoformat()


def utc_to_local(ts):
    """Naive-UTC ISO string → naive local ISO (all DB timestamps are household-local
    since the 2026-07-18 tz migration; external sources like TV Time exports are UTC
    and must pass through here). Date-only strings and None pass through untouched."""
    if not ts or len(ts) <= 10:
        return ts
    try:
        d = datetime.fromisoformat(ts)
    except ValueError:
        return ts
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone().replace(tzinfo=None).isoformat()


def _next_episode(con, uid, show_id, t):
    """The first aired episode of a show this member hasn't watched, or None."""
    r = con.execute("""
      SELECT e.season, e.number, e.title, e.air_date FROM episodes e
      WHERE e.show_id=? AND e.season>0 AND e.air_date IS NOT NULL AND e.air_date<=?
        AND NOT EXISTS (SELECT 1 FROM watches w WHERE w.user_id=? AND w.show_id=e.show_id
                        AND w.season=e.season AND w.number=e.number)
      ORDER BY e.season, e.number LIMIT 1""", (show_id, t, uid)).fetchone()
    return dict(r) if r else None


def home(user):
    uid, t = user["id"], today()
    out = {"watch_next": [], "stale": [], "up_to_date": [], "not_started": [], "archived": []}
    with db() as con:
        rows = con.execute("""
          SELECT s.id, s.title, s.poster, s.year, s.status, s.avg_runtime,
                 f.archived, f.rating, f.added_at
          FROM follows f JOIN shows s ON s.id=f.show_id WHERE f.user_id=?""", (uid,)).fetchall()
        # each of these is one pass over the shelf; asked per show, SQLite walked this
        # member's whole history once for every show they follow
        eps = {r["show_id"]: r for r in con.execute("""
          SELECT e.show_id, COUNT(DISTINCT e.season) AS seasons, SUM(COALESCE(e.air_date<=?1,0)) AS aired,
                 SUM(COALESCE(e.air_date<=?1,0) AND w.user_id IS NOT NULL) AS watched_aired,
                 MIN(CASE WHEN e.air_date>?1 THEN e.air_date END) AS next_air
          FROM follows f JOIN episodes e ON e.show_id=f.show_id AND e.season>0
          LEFT JOIN watches w ON w.user_id=f.user_id AND w.show_id=e.show_id AND w.season=e.season
            AND w.number=e.number
          WHERE f.user_id=?2 GROUP BY e.show_id""", (t, uid))}
        seen = {r["show_id"]: r for r in con.execute("""
          SELECT show_id, SUM(season>0) AS watched, MAX(watched_at) AS last_watched
          FROM watches WHERE user_id=? GROUP BY show_id""", (uid,))}
        # the row MIN() picks supplies the other columns: the first aired episode not watched
        nexts = {r["show_id"]: {k: r[k] for k in ("season", "number", "title", "air_date")}
                 for r in con.execute("""
          SELECT e.show_id, e.season, e.number, e.title, e.air_date, MIN(e.season*1000000+e.number)
          FROM follows f JOIN episodes e ON e.show_id=f.show_id AND e.season>0 AND e.air_date<=?
          WHERE f.user_id=? AND NOT EXISTS (SELECT 1 FROM watches w WHERE w.user_id=f.user_id
            AND w.show_id=e.show_id AND w.season=e.season AND w.number=e.number)
          GROUP BY e.show_id""", (t, uid))}
        stale_cut = (datetime.now() - timedelta(days=STALE_DAYS)).isoformat()
        fresh_cut = (date.today() - timedelta(days=STALE_DAYS)).isoformat()  # "recently aired"
        none = {"seasons": 0, "aired": 0, "watched_aired": 0, "next_air": None,
                "watched": 0, "last_watched": None}
        for r in rows:
            r = {**none, **dict(r), **dict(eps.get(r["id"]) or {}), **dict(seen.get(r["id"]) or {})}
            nxt = nexts.get(r["id"])
            item = {
                "id": r["id"], "title": r["title"], "poster": r["poster"], "year": r["year"],
                "status": r["status"], "rating": r["rating"], "avg_runtime": r["avg_runtime"],
                # only watches of aired episodes: renumbered/unaired ones don't eat into "remaining"
                "aired": r["aired"], "watched": r["watched_aired"],
                "remaining": max(r["aired"] - r["watched_aired"], 0),
                "last_watched": r["last_watched"], "next_air": r["next_air"],
                "next_ep": nxt,
                "added_at": r["added_at"], "seasons": r["seasons"],
            }
            if r["archived"]:
                out["archived"].append(item)          # explicitly stopped — stays out of Up Next
            elif r["watched"] == 0:
                out["not_started"].append(item)
            elif nxt:
                # a fresh drop (next unwatched episode aired recently) means you were caught up and
                # new content arrived → Up Next, even if you last watched a long time ago.
                fresh_drop = bool(nxt["air_date"]) and nxt["air_date"] >= fresh_cut
                recently_watched = bool(r["last_watched"]) and r["last_watched"] >= stale_cut
                if fresh_drop or recently_watched:
                    out["watch_next"].append(item)
                else:                                 # behind on old episodes AND lapsed
                    out["stale"].append(item)
            else:
                out["up_to_date"].append(item)
    out["watch_next"].sort(key=lambda x: x["last_watched"] or "", reverse=True)
    out["stale"].sort(key=lambda x: x["last_watched"] or "", reverse=True)
    out["up_to_date"].sort(key=lambda x: x["next_air"] or "9999")
    out["not_started"].sort(key=lambda x: x["title"] or "")
    return out


def _ph(ids):
    return ",".join("?" * len(ids))


def _first_streamer(con, item_type, ids):
    """{id: {"name","logo"}} from the weekly where-to-watch cache — no network here;
    the client fills misses lazily, a few at a time."""
    out = {}
    if not ids:
        return out
    for r in con.execute(f"""SELECT item_id, data FROM watch_providers WHERE item_type=?
            AND region='US' AND item_id IN ({_ph(ids)})""", (item_type, *ids)):
        try:
            fl = (json.loads(r["data"]) or {}).get("flatrate") or []
        except (json.JSONDecodeError, TypeError):
            continue
        out[r["item_id"]] = ({"name": fl[0]["name"], "logo": fl[0]["logo"]} if fl else None)
    return out


def _household_people(con, uid):
    return {r["id"]: {"name": (r["display_name"] or r["username"]).split(" ")[0],
                      "username": r["username"], "avatar": r["avatar"]}
            for r in con.execute("SELECT id, username, display_name, avatar FROM users WHERE id<>?",
                                 (uid,))}


def enrich_show_cards(con, uid, items):
    """What you need to pick tonight's show, per card: hours left, where it streams,
    the IMDb score, and who else in the house is into it."""
    ids = [it["id"] for it in items]
    if not ids:
        return items
    t = today()
    mins = {r["show_id"]: r for r in con.execute(f"""
        SELECT e.show_id,
          SUM(COALESCE(NULLIF(e.runtime,0), s.avg_runtime, 30)) AS total_min,
          SUM(CASE WHEN w.user_id IS NULL THEN COALESCE(NULLIF(e.runtime,0), s.avg_runtime, 30)
                   ELSE 0 END) AS left_min
        FROM episodes e JOIN shows s ON s.id=e.show_id
        LEFT JOIN watches w ON w.user_id=? AND w.show_id=e.show_id AND w.season=e.season
          AND w.number=e.number
        WHERE e.show_id IN ({_ph(ids)}) AND e.season>0 AND e.air_date IS NOT NULL AND e.air_date<=?
        GROUP BY e.show_id""", (uid, *ids, t))}
    meta = {r["id"]: r for r in con.execute(
        f"SELECT id, imdb_rating, details FROM shows WHERE id IN ({_ph(ids)})", ids)}
    prov = _first_streamer(con, "show", ids)
    people = _household_people(con, uid)
    hh = {}
    for r in con.execute(f"""
        SELECT f.show_id, f.user_id, f.archived, f.rating,
          {aired_watched("f.user_id", "f.show_id")} AS watched,
          (SELECT w.season || ':' || w.number FROM watches w WHERE w.user_id=f.user_id
             AND w.show_id=f.show_id AND w.season>0 ORDER BY w.season DESC, w.number DESC
             LIMIT 1) AS last_ep
        FROM follows f WHERE f.show_id IN ({_ph(ids)}) AND f.user_id<>?""", (t, *ids, uid)):
        if r["user_id"] not in people:
            continue
        hh.setdefault(r["show_id"], []).append({**people[r["user_id"]],
            "watched": r["watched"], "last_ep": r["last_ep"], "rating": r["rating"],
            "stopped": bool(r["archived"])})
    for it in items:
        m, mt = mins.get(it["id"]), meta.get(it["id"])
        det = {}
        try:
            det = json.loads(mt["details"] or "{}") if mt else {}
        except (json.JSONDecodeError, TypeError):
            pass
        it["total_min"] = m["total_min"] if m else 0
        it["left_min"] = m["left_min"] if m else 0
        it["imdb"] = mt["imdb_rating"] if mt and mt["imdb_rating"] else None
        it["vote"] = det.get("vote")
        it["network"] = (det.get("networks") or [None])[0]
        it["n_episodes"] = det.get("n_episodes")
        it["prov"] = prov.get(it["id"])
        it["prov_known"] = it["id"] in prov
        it["household"] = hh.get(it["id"], [])
    return items


def enrich_movie_cards(con, uid, items):
    ids = [it["id"] for it in items]
    if not ids:
        return items
    meta = {r["id"]: r for r in con.execute(
        f"SELECT id, imdb_rating, details FROM movies WHERE id IN ({_ph(ids)})", ids)}
    prov = _first_streamer(con, "movie", ids)
    people = _household_people(con, uid)
    hh = {}
    for r in con.execute(f"""SELECT movie_id, user_id, state, rating FROM movie_states
            WHERE movie_id IN ({_ph(ids)}) AND user_id<>?""", (*ids, uid)):
        if r["user_id"] in people:
            hh.setdefault(r["movie_id"], []).append({**people[r["user_id"]],
                                                     "state": r["state"], "rating": r["rating"]})
    for it in items:
        mt = meta.get(it["id"])
        det = {}
        try:
            det = json.loads(mt["details"] or "{}") if mt else {}
        except (json.JSONDecodeError, TypeError):
            pass
        it["imdb"] = mt["imdb_rating"] if mt and mt["imdb_rating"] else None
        it["vote"] = det.get("vote")
        it["cert"] = det.get("content_rating")
        it["prov"] = prov.get(it["id"])
        it["prov_known"] = it["id"] in prov
        it["household"] = hh.get(it["id"], [])
    return items


@app.get("/api/shows")
def shows_library(user=Depends(current_user)):
    """Every show you follow, on a shelf — the TV side of the Library, the way /api/movies
    is the film side. "watchlist" is followed-but-not-started: the one shelf nothing
    else in the app shows you."""
    h = home(user)
    for it in h["stale"]:
        it["stale"] = True
    watching = h["watch_next"] + h["stale"]
    watching.sort(key=lambda x: x["last_watched"] or "", reverse=True)
    ended = lambda it: (it["status"] or "").lower() in ENDED_STATUSES
    watchlist = sorted(h["not_started"], key=lambda x: x["added_at"] or "", reverse=True)
    with db() as con:
        enrich_show_cards(con, user["id"], h["watch_next"] + h["stale"] + h["not_started"]
                          + h["up_to_date"] + h["archived"])
    return {
        "watching": watching,
        "watchlist": watchlist,
        "caught_up": [it for it in h["up_to_date"] if not ended(it)],
        "finished": sorted((it for it in h["up_to_date"] if ended(it)),
                           key=lambda x: x["last_watched"] or "", reverse=True),
        "stopped": sorted(h["archived"], key=lambda x: x["last_watched"] or "", reverse=True),
    }


@app.get("/api/dashboard")
def dashboard(user=Depends(current_user)):
    """Trakt-inspired home: on-deck, calendar, recommended, recent, household activity."""
    uid = user["id"]
    home_data = home(user)
    up = upcoming(user)
    calendar = up["episodes"][:16]
    with db() as con:
        # recently watched by me (collapse() below folds these by show and day)
        recent = con.execute("""
          SELECT w.show_id, w.season, w.number, w.watched_at, s.title, s.poster, e.title AS ep_title
          FROM watches w JOIN shows s ON s.id=w.show_id
          LEFT JOIN episodes e ON e.show_id=w.show_id AND e.season=w.season AND e.number=w.number
          WHERE w.user_id=? ORDER BY w.watched_at DESC LIMIT 60""", (uid,)).fetchall()
        # household activity: what OTHER users watched recently
        social = con.execute("""
          SELECT w.user_id, u.username, u.display_name, u.avatar, w.show_id, w.season, w.number,
                 w.watched_at, s.title, s.poster, e.title AS ep_title
          FROM watches w JOIN users u ON u.id=w.user_id JOIN shows s ON s.id=w.show_id
          LEFT JOIN episodes e ON e.show_id=w.show_id AND e.season=w.season AND e.number=w.number
          WHERE w.user_id<>? ORDER BY w.watched_at DESC LIMIT 40""", (uid,)).fetchall()
        # recent shared reviews across the household — reading is opt-in, so book /
        # manga reviews only reach members who switched that shelf on
        feats = user_feats(user)
        hidden = [t for t, f in {**READ_FEATURE, "game": "games"}.items() if not feats.get(f)] or [""]
        reviews = con.execute(f"""
          SELECT r.item_type, r.item_id, r.rating, r.body, r.updated_at,
                 u.username, u.display_name, u.avatar
          FROM reviews r JOIN users u ON u.id=r.user_id
          WHERE r.item_type NOT IN ({_ph(hidden)})
          ORDER BY r.updated_at DESC LIMIT 8""", hidden).fetchall()

    def collapse(rows):
        out, seen = [], {}
        for r in rows:
            day = r["watched_at"][:10]
            key = (day, r["show_id"], r["user_id"] if "user_id" in r.keys() else uid)
            if key in seen:
                seen[key]["count"] += 1
                continue
            item = {"show_id": r["show_id"], "title": r["title"], "poster": r["poster"],
                    "season": r["season"], "number": r["number"], "ep_title": r["ep_title"],
                    "watched_at": r["watched_at"], "count": 1}
            if "display_name" in r.keys():
                item["by"] = {"display_name": r["display_name"] or r["username"], "avatar": r["avatar"]}
            seen[key] = item
            out.append(item)
        return out

    # every review type resolves against its own catalog (ids collide across catalogs)
    rev_out = []
    with db() as con:
        for r in reviews:
            t, iid = r["item_type"], r["item_id"]
            if t == "episode":
                sid, se, nu = split_episode_id(iid)
                row = con.execute("SELECT title, poster FROM shows WHERE id=?", (sid,)).fetchone()
                title = row and f'{row["title"]} · S{se} E{nu}'
            else:
                tbl, img = {"show": ("shows", "poster"), "movie": ("movies", "poster"),
                            "book": ("books", "cover"), "manga": ("manga", "cover"),
                            "game": ("games", "cover")}.get(t, (None, None))
                row = tbl and con.execute(f"SELECT title, {img} AS poster FROM {tbl} WHERE id=?",
                                          (iid,)).fetchone()
                title = row and row["title"]
            if not row:
                continue
            rev_out.append({"type": t, "id": iid, "link": review_link(t, iid), "title": title,
                            "poster": row["poster"], "rating": r["rating"],
                            "body": (r["body"] or "")[:180], "updated_at": r["updated_at"],
                            "by": {"display_name": r["display_name"] or r["username"],
                                   "avatar": r["avatar"]}})

    wl_rail = sorted(home_data["not_started"], key=lambda x: x["added_at"] or "", reverse=True)[:16]
    # Continue reading — books and manga in progress sit on Home next to TV, most
    # recently touched first, when the person tracks reading at all
    reading_now = []
    if feats.get("books") or feats.get("manga"):
        rd = reading(user)
        for kind, key in (("book", "books"), ("manga", "manga")):
            if feats.get(key):
                reading_now += [{**it, "kind": kind} for it in rd[key]["reading"]]
        reading_now.sort(key=lambda x: x.get("last_read_at") or x.get("started_at") or "", reverse=True)
    # Now playing — games on the Playing shelf, most recently played first
    playing = []
    if feats.get("games"):
        with db() as con:
            playing = [_game_out(r) for r in con.execute("""
                SELECT g.*, s.state, s.platform, s.minutes, s.rating AS user_rating, s.completed,
                       s.started_at, s.finished_at, s.last_played_at, s.added_at
                FROM game_states s JOIN games g ON g.id=s.game_id WHERE s.user_id=? AND s.state='playing'
                ORDER BY COALESCE(s.last_played_at, s.updated_at) DESC LIMIT 12""", (uid,))]
            last = _gm_last_sessions(con, uid, [g["id"] for g in playing])
            for g in playing:
                g["last"] = last.get(g["id"])
    with db() as con:
        enrich_show_cards(con, uid, wl_rail)
    return {
        "playing": playing,
        "up_next": home_data["watch_next"],
        "stale": home_data["stale"],
        "watchlist": wl_rail,
        "reading": reading_now[:12],
        "calendar": calendar,
        "recent": collapse(recent)[:24],
        "social": collapse(social)[:12],
        "reviews": rev_out,
        "counts": {"up_to_date": len(home_data["up_to_date"]),
                   "not_started": len(home_data["not_started"])},
    }


@app.get("/api/upcoming")
def upcoming(user=Depends(current_user)):
    uid, t = user["id"], today()
    horizon = (date.today() + timedelta(days=90)).isoformat()
    with db() as con:
        eps = con.execute("""
          SELECT e.show_id, s.title AS show_title, s.poster, e.season, e.number, e.title, e.air_date
          FROM episodes e JOIN shows s ON s.id=e.show_id
          JOIN follows f ON f.show_id=e.show_id AND f.user_id=? AND f.archived=0
          WHERE e.air_date>? AND e.air_date<=? AND e.season>0
          ORDER BY e.air_date, s.title, e.season, e.number""", (uid, t, horizon)).fetchall()
        movs = con.execute("""
          SELECT m.id, m.title, m.poster, m.release_date FROM movies m
          JOIN movie_states ms ON ms.movie_id=m.id AND ms.user_id=? AND ms.state='watchlist'
          WHERE m.release_date>? AND m.release_date<=?
          ORDER BY m.release_date""", (uid, t, horizon)).fetchall()
        chapters = []
        if user_feats(user).get("manga"):
            # manga doesn't publish dates ahead, so the reading side of Upcoming is
            # "out now and you haven't read it": chapters from the last fortnight
            recent = (date.today() - timedelta(days=14)).isoformat()
            chapters = [dict(r) for r in con.execute("""
              SELECT m.id, m.title, m.cover, m.latest_ch, m.latest_at, s.progress
              FROM manga_states s JOIN manga m ON m.id=s.manga_id
              WHERE s.user_id=? AND s.state IN ('reading','paused') AND m.latest_ch > COALESCE(s.progress,0)
                AND m.latest_at >= ? ORDER BY m.latest_at DESC""", (uid, recent))]
    return {"episodes": [dict(r) for r in eps], "movies": [dict(r) for r in movs],
            "chapters": chapters}


# ---------------------------------------------------------------- show detail + marking

_episodes_tried = {}


@app.get("/api/show/{show_id}")
def show_detail(show_id: int, user=Depends(current_user)):
    uid = user["id"]
    with db() as con:
        s = con.execute("SELECT * FROM shows WHERE id=?", (show_id,)).fetchone()
        if not s or not s["details"]:
            # first visit (or pre-details catalog row): pull full data from TMDB
            try:
                if not upsert_show(con, show_id, fetch_episodes=not s) and not s:
                    raise HTTPException(404, "show not found on TMDB")
            except httpx.HTTPError:
                if not s:               # what's already here beats an error page
                    raise
            s = con.execute("SELECT * FROM shows WHERE id=?", (show_id,)).fetchone()
        elif not con.execute("SELECT 1 FROM episodes WHERE show_id=? LIMIT 1", (show_id,)).fetchone() \
                and time.time() - _episodes_tried.get(show_id, 0) > 3600:
            # known by name only: someone made it a favourite before anyone followed it
            _episodes_tried[show_id] = time.time()
            try:
                upsert_show(con, show_id)
            except httpx.HTTPError as e:
                log.warning("episodes of show %s: %s", show_id, _err_text(e))
        f = con.execute("SELECT * FROM follows WHERE user_id=? AND show_id=?", (uid, show_id)).fetchone()
        eps = con.execute("""SELECT e.*, (w.user_id IS NOT NULL) AS watched, w.watched_at
            FROM episodes e LEFT JOIN watches w ON w.show_id=e.show_id AND w.season=e.season
              AND w.number=e.number AND w.user_id=?
            WHERE e.show_id=? ORDER BY e.season, e.number""", (uid, show_id)).fetchall()
        seasons = {}
        for e in eps:
            seasons.setdefault(e["season"], []).append({
                "season": e["season"], "number": e["number"], "title": e["title"],
                "air_date": e["air_date"], "runtime": e["runtime"],
                "still": e["still"], "custom": e["source"] == "custom",
                "watched": bool(e["watched"]), "watched_at": e["watched_at"]})
        info = {}
        try:
            info = json.loads(s["details"] or "{}")
        except (json.JSONDecodeError, TypeError):
            pass
        if s["imdb_rating"]:
            info["imdb"] = {"rating": s["imdb_rating"], "votes": s["imdb_votes"],
                            "id": s["imdb_id"]}
        return {**{k: s[k] for k in s.keys() if k != "details"}, "info": info,
                "followed": bool(f), "archived": bool(f and f["archived"]),
                "rating": f["rating"] if f else None,
                "added_at": f["added_at"] if f else None,
                "seasons": [{"season": k, "episodes": v} for k, v in sorted(seasons.items())]}


def show_summary(con, uid, show_id):
    """Card-shaped summary of one show for in-place UI patches."""
    t = today()
    r = con.execute("""
      SELECT s.*, f.archived, f.rating,
        (SELECT COUNT(*) FROM episodes e WHERE e.show_id=s.id AND e.season>0
           AND e.air_date IS NOT NULL AND e.air_date<=?) AS aired,
        (SELECT COUNT(*) FROM watches w JOIN episodes e ON e.show_id=w.show_id
           AND e.season=w.season AND e.number=w.number
         WHERE w.user_id=? AND w.show_id=s.id AND w.season>0
           AND e.air_date IS NOT NULL AND e.air_date<=?) AS watched,
        -- the + keeps SQLite off the by-date index, which it would walk through every other show
        (SELECT MAX(+w.watched_at) FROM watches w WHERE w.user_id=? AND w.show_id=s.id) AS last_watched,
        (SELECT MIN(e.air_date) FROM episodes e WHERE e.show_id=s.id AND e.season>0
           AND e.air_date>?) AS next_air
      FROM shows s LEFT JOIN follows f ON f.show_id=s.id AND f.user_id=?
      WHERE s.id=?""", (t, uid, t, uid, t, uid, show_id)).fetchone()
    if not r:
        return None
    return {"id": r["id"], "title": r["title"], "poster": r["poster"], "year": r["year"],
            "status": r["status"], "rating": r["rating"], "avg_runtime": r["avg_runtime"],
            "aired": r["aired"], "watched": min(r["watched"], r["aired"]),
            "remaining": max(r["aired"] - r["watched"], 0),
            "last_watched": r["last_watched"], "next_air": r["next_air"],
            "next_ep": _next_episode(con, uid, show_id, t)}


# ------------------------------------------------- milestones (finishing something!)
# Finishing a season or a whole series is the good bit of watching TV, and it can happen
# while the app is closed (Plex sync marks the last episode). So completions are recorded
# server-side as milestones and stay unseen until the app has actually celebrated them.

ENDED_STATUSES = ("ended", "canceled", "cancelled")


def _season_progress(con, uid, show_id):
    """Per season: how much has aired, how much this user has watched, and how long it
    took. A season still airing is never 'complete' — pending counts unaired episodes."""
    return con.execute("""
        SELECT e.season AS season,
               SUM(CASE WHEN e.air_date IS NOT NULL AND e.air_date<=? THEN 1 ELSE 0 END) AS aired,
               SUM(CASE WHEN e.air_date IS NULL OR e.air_date>? THEN 1 ELSE 0 END) AS pending,
               SUM(CASE WHEN w.user_id IS NOT NULL THEN 1 ELSE 0 END) AS seen,
               SUM(CASE WHEN w.user_id IS NOT NULL THEN COALESCE(e.runtime,0) ELSE 0 END) AS minutes,
               MIN(w.watched_at) AS first_w, MAX(w.watched_at) AS last_w
        FROM episodes e
        LEFT JOIN watches w ON w.user_id=? AND w.show_id=e.show_id
             AND w.season=e.season AND w.number=e.number
        WHERE e.show_id=? AND e.season>0
        GROUP BY e.season ORDER BY e.season""",
        (today(), today(), uid, show_id)).fetchall()


def record_milestones(con, uid, show_id, seen=False):
    """Record any season/series this user just finished. UNIQUE(user,kind,show,season)
    makes it fire once; `seen` backdates it (used to seed history without a confetti
    storm). Returns the new milestone ids."""
    rows = [r for r in _season_progress(con, uid, show_id) if r["aired"] or r["pending"]]
    if not rows:
        return []
    now = datetime.now().isoformat()
    done = [r for r in rows if r["aired"] and not r["pending"] and r["seen"] >= r["aired"]]
    # looked up first: even an INSERT that changes nothing takes the write lock, and the
    # apps ask for celebrations every time they open
    have = {(m["kind"], m["season"]) for m in con.execute(
        "SELECT kind, season FROM milestones WHERE user_id=? AND show_id=? AND kind IN ('season','show')",
        (uid, show_id))}
    made = []
    for r in done:
        if ("season", r["season"]) in have:
            continue
        cur = con.execute("""INSERT OR IGNORE INTO milestones(user_id,kind,show_id,season,
            created_at,seen_at) VALUES(?,'season',?,?,?,?)""",
            (uid, show_id, r["season"], now, now if seen else None))
        if cur.rowcount:
            made.append(cur.lastrowid)
    show = con.execute("SELECT status FROM shows WHERE id=?", (show_id,)).fetchone()
    ended = (show["status"] or "").lower() in ENDED_STATUSES if show else False
    if ended and len(done) == len(rows) and ("show", 0) not in have:
        cur = con.execute("""INSERT OR IGNORE INTO milestones(user_id,kind,show_id,season,
            created_at,seen_at) VALUES(?,'show',?,0,?,?)""",
            (uid, show_id, now, now if seen else None))
        if cur.rowcount:
            # finishing the series says it better than "you finished season 6" — retire
            # the season milestones it lands with instead of queueing two celebrations
            con.execute("""UPDATE milestones SET seen_at=? WHERE user_id=? AND show_id=?
                AND kind='season' AND seen_at IS NULL""", (now, uid, show_id))
            made = [cur.lastrowid]
    return made


def clear_milestones(con, uid, show_id, season=None):
    """Un-watching resets the achievement, so finishing it again celebrates again."""
    if season is None:
        con.execute("""DELETE FROM milestones WHERE user_id=? AND show_id=?
            AND kind IN ('season','show')""", (uid, show_id))
    else:
        con.execute("""DELETE FROM milestones WHERE user_id=? AND show_id=?
            AND (kind='show' OR (kind='season' AND season=?))""", (uid, show_id, season))


# Reading shares the table: kind 'book' / 'manga' keep the item id in show_id (season 0);
# kind 'goal' keeps the year in show_id and the target in season, so raising the goal
# mid-year and hitting the new number earns its own moment.
READING_MILESTONES = ("book", "manga", "goal")


def _live_finish(finished):
    """A finish dated today-ish is a live one. Anything older is a backfill (the dates
    wizard, a fixed-up shelf) and gets recorded silently — no confetti for 2019."""
    if not finished:
        return True
    try:
        return (date.today() - date.fromisoformat(finished[:10])).days <= 2
    except ValueError:
        return False


def _books_finished_in(con, uid, year):
    return con.execute("""SELECT COUNT(*) c FROM book_states WHERE user_id=?
        AND state='finished' AND substr(finished_at,1,4)=?""", (uid, str(year))).fetchone()["c"]


def record_goal_milestone(con, uid, seen=False):
    """This year's goal, once the finished-books count reaches it. Fires once per target."""
    yr = date.today().year
    g = con.execute("SELECT books FROM reading_goals WHERE user_id=? AND year=?",
                    (uid, yr)).fetchone()
    if not g or not g["books"] or _books_finished_in(con, uid, yr) < g["books"]:
        return []
    now = datetime.now().isoformat()
    cur = con.execute("""INSERT OR IGNORE INTO milestones(user_id,kind,show_id,season,
        created_at,seen_at) VALUES(?,'goal',?,?,?,?)""",
        (uid, yr, g["books"], now, now if seen else None))
    return [cur.lastrowid] if cur.rowcount else []


def record_reading_milestones(con, uid, kind, item_id, again=False):
    """A book / a manga series just became finished. `again` (a real state transition)
    replaces any earlier milestone, so a re-read gets its own moment; without it this is
    an idempotent safety net. Manga only counts when the whole run is over and read —
    catching up on a series that's still publishing isn't the end of it."""
    tbl, col, items = (("book_states", "book_id", "books") if kind == "book"
                       else ("manga_states", "manga_id", "manga"))
    st = con.execute(f"""SELECT s.state, s.progress, s.finished_at, i.* FROM {tbl} s
        JOIN {items} i ON i.id=s.{col} WHERE s.user_id=? AND s.{col}=?""",
        (uid, item_id)).fetchone()
    if not st or st["state"] != "finished":
        return []
    if kind == "manga" and not ((st["status"] or "").upper() == "FINISHED" and st["chapters"]
                                and (st["progress"] or 0) >= st["chapters"]):
        return []
    seen = not _live_finish(st["finished_at"])
    now = datetime.now().isoformat()
    if again:
        con.execute("DELETE FROM milestones WHERE user_id=? AND kind=? AND show_id=?",
                    (uid, kind, item_id))
    cur = con.execute("""INSERT OR IGNORE INTO milestones(user_id,kind,show_id,season,
        created_at,seen_at) VALUES(?,?,?,0,?,?)""",
        (uid, kind, item_id, now, now if seen else None))
    made = [cur.lastrowid] if cur.rowcount and not seen else []
    if kind == "book":
        made += record_goal_milestone(con, uid, seen=seen)
    return made


def _reading_milestone_payload(con, m):
    uid, yr = m["user_id"], date.today().year
    if m["kind"] == "goal":
        fins = con.execute(f"""SELECT b.cover, {book_end_sql("b")} AS pages FROM book_states s
            JOIN books b ON b.id=s.book_id WHERE s.user_id=? AND s.state='finished'
            AND substr(s.finished_at,1,4)=? ORDER BY s.finished_at DESC""",
            (uid, str(m["show_id"]))).fetchall()
        if len(fins) < m["season"]:
            return None
        return {"id": m["id"], "kind": "goal", "year": m["show_id"], "goal": m["season"],
                "count": len(fins), "pages": sum(r["pages"] or 0 for r in fins),
                "covers": [r["cover"] for r in fins if r["cover"]][:5]}
    book = m["kind"] == "book"
    tbl, col, items = (("book_states", "book_id", "books") if book
                       else ("manga_states", "manga_id", "manga"))
    r = con.execute(f"""SELECT s.state, s.progress, s.rating AS user_rating, s.started_at,
        s.finished_at, i.* FROM {tbl} s JOIN {items} i ON i.id=s.{col}
        WHERE s.user_id=? AND s.{col}=?""", (uid, m["show_id"])).fetchone()
    if not r or r["state"] != "finished":
        return None
    days = None
    try:
        if r["started_at"] and r["finished_at"]:
            days = max(0, (date.fromisoformat(r["finished_at"][:10])
                           - date.fromisoformat(r["started_at"][:10])).days)
    except ValueError:
        pass
    mins = 0.0
    for s in con.execute("""SELECT started_at, ended_at, active_seconds FROM reading_sessions
            WHERE user_id=? AND kind=? AND item_id=? AND ended_at IS NOT NULL""",
            (uid, m["kind"], m["show_id"])):
        mins += _ses_seconds(s) / 60
    fa = r["finished_at"] or ""
    nth = con.execute(f"""SELECT COUNT(*) c FROM {tbl} WHERE user_id=? AND state='finished'
        AND substr(finished_at,1,4)=? AND finished_at<=?""", (uid, fa[:4], fa)).fetchone()["c"]
    return {"id": m["id"], "kind": m["kind"], "year": int(fa[:4]) if fa[:4].isdigit() else yr,
            "nth_this_year": max(1, nth), "days": days, "minutes": round(mins),
            "units": (book_end(r) if book else r["chapters"]) or r["progress"] or 0,
            "unit": "pages" if book else "chapters",
            "volumes": None if book else r["volumes"], "rating": r["user_rating"],
            "item": {"id": r["id"], "title": r["title"], "cover": r["cover"],
                     "author": r["author"] if book else None,
                     "origin": None if book else r["origin"]}}


def _milestone_payload(con, m):
    if m["kind"] in READING_MILESTONES:
        return _reading_milestone_payload(con, m)
    s = con.execute("SELECT * FROM shows WHERE id=?", (m["show_id"],)).fetchone()
    if not s:
        return None
    try:
        det = json.loads(s["details"] or "{}")
    except ValueError:
        det = {}
    rows = _season_progress(con, m["user_id"], m["show_id"])
    avg = s["avg_runtime"] or 0
    pick = [r for r in rows if r["season"] == m["season"]] if m["kind"] == "season" else rows
    eps = sum(r["seen"] for r in pick)
    mins = sum(r["minutes"] or 0 for r in pick) or eps * avg
    first = min([r["first_w"] for r in pick if r["first_w"]], default=None)
    last = max([r["last_w"] for r in pick if r["last_w"]], default=None)
    days = None
    if first and last:
        days = (datetime.fromisoformat(last[:19]) - datetime.fromisoformat(first[:19])).days
    year = datetime.now().year
    nth = con.execute("""SELECT COUNT(*) c FROM milestones WHERE user_id=? AND kind=?
        AND created_at>=?""", (m["user_id"], m["kind"], f"{year}-01-01")).fetchone()["c"]
    name = (det.get("season_names") or {}).get(str(m["season"])) or f"Season {m['season']}"
    return {"id": m["id"], "kind": m["kind"], "season": m["season"],
            "season_name": name if m["kind"] == "season" else None,
            "episodes": eps, "minutes": mins, "days": days,
            "seasons": len(pick) if m["kind"] == "show" else 1,
            "first_watched": first, "last_watched": last, "nth_this_year": nth, "year": year,
            "show": {"id": s["id"], "title": s["title"], "poster": s["poster"],
                     "backdrop": s["backdrop"], "year": s["year"], "status": s["status"]}}


TV_MILESTONES = ("season", "show")


def pending_celebrations(con, uid, ids=None, limit=3, kinds=None):
    # `kinds` narrows the queue in SQL (not after the LIMIT) so a client that only
    # understands TV moments never has them starved by unread book ones
    kq = f" AND kind IN ({_ph(kinds)})" if kinds else ""
    q = f"""SELECT * FROM milestones WHERE user_id=? AND seen_at IS NULL{kq}
           ORDER BY created_at, id LIMIT ?"""
    args = (uid, *(kinds or ()), limit)
    if ids:
        q = f"SELECT * FROM milestones WHERE user_id=? AND id IN ({_ph(ids)}) ORDER BY id"
        args = (uid, *ids)
    out = []
    for m in con.execute(q, args).fetchall():
        p = _milestone_payload(con, m)
        if p:
            out.append(p)
        else:
            # un-finished (or removed) before the app got to show it — retire it so a
            # stale row can't sit at the head of the queue
            con.execute("UPDATE milestones SET seen_at=? WHERE id=?",
                        (datetime.now().isoformat(), m["id"]))
    return out


@app.get("/api/celebrations")
def celebrations(user=Depends(current_user), reading: int = 0):
    """What's waiting to be celebrated. Also re-checks anything watched in the last
    week, so a completion that arrived by some path that didn't record a milestone
    (an import, a direct DB fix) still gets its moment."""
    uid = user["id"]
    with db() as con:
        recent = con.execute("""SELECT DISTINCT show_id FROM watches
            WHERE user_id=? AND season>0 AND watched_at>=?""",
            (uid, (datetime.now() - timedelta(days=7)).isoformat())).fetchall()
        for r in recent:
            record_milestones(con, uid, r["show_id"])
        # book/manga/goal moments have a different shape; only clients that ask for
        # them (?reading=1 — the web app) get them. The iOS app's decoder expects
        # TV-shaped celebrations and would drop the whole queue on one book.
        return {"celebrations": pending_celebrations(con, uid, kinds=None if reading else TV_MILESTONES)}


@app.post("/api/celebrations/seen")
def celebrations_seen(user=Depends(current_user), body=Depends(json_body)):
    ids = body.get("ids") or []
    if not isinstance(ids, list):
        raise HTTPException(400, "ids must be a list")
    ids = [int_or_400(i, "ids") for i in ids]
    now = datetime.now().isoformat()
    with db() as con:
        if ids:
            con.execute(f"""UPDATE milestones SET seen_at=? WHERE user_id=? AND seen_at IS NULL
                AND id IN ({_ph(ids)})""", (now, user["id"], *ids))
        else:                       # "clear the queue" — never leave a stuck celebration
            con.execute("UPDATE milestones SET seen_at=? WHERE user_id=? AND seen_at IS NULL",
                        (now, user["id"]))
    return {"ok": True}


@app.post("/api/show/{show_id}/episodes/custom")
def add_custom_episodes(show_id: int, user=Depends(admin_user), body=Depends(json_body)):
    """Add placeholder episodes TMDB doesn't have. If TMDB later adds the same
    season/episode numbers, its data replaces these automatically on refresh."""
    season = int_or_400(body.get("season"), "season")
    titles = [t.strip() for t in str(body.get("titles") or "").splitlines() if t.strip()]
    count = int_or_400(body.get("count") or 0, "count") or len(titles)
    if count <= 0 or count > 200:
        raise HTTPException(400, "give a count (1-200) or one title per line")
    air = date_or_none(str(body.get("air_date") or "").strip(), "air_date") or today()
    air = air[:10]
    with db(write=True) as con:
        if not con.execute("SELECT 1 FROM shows WHERE id=?", (show_id,)).fetchone():
            raise HTTPException(404, "unknown show")
        start = (con.execute("SELECT MAX(number) m FROM episodes WHERE show_id=? AND season=?",
                             (show_id, season)).fetchone()["m"] or 0) + 1
        added = 0
        for i in range(count):
            n = start + i
            title = titles[i] if i < len(titles) else f"Episode {n}"
            cur = con.execute("SELECT 1 FROM episodes WHERE show_id=? AND season=? AND number=?",
                              (show_id, season, n)).fetchone()
            if cur:
                continue
            con.execute("""INSERT INTO episodes(show_id,season,number,title,air_date,runtime,source)
                VALUES(?,?,?,?,?,NULL,'custom')""", (show_id, season, n, title, air))
            added += 1
    return {"ok": True, "added": added, "season": season, "from": start}


@app.post("/api/show/{show_id}/episodes/custom/delete")
def delete_custom_episode(show_id: int, user=Depends(admin_user), body=Depends(json_body)):
    season, number = int_or_400(body.get("season"), "season"), int_or_400(body.get("number"), "number")
    with db() as con:
        r = con.execute("""DELETE FROM episodes WHERE show_id=? AND season=? AND number=?
            AND source='custom'""", (show_id, season, number))
        if r.rowcount:
            con.execute("DELETE FROM watches WHERE show_id=? AND season=? AND number=?",
                        (show_id, season, number))
    return {"ok": True, "deleted": bool(r.rowcount)}


@app.post("/api/show/{show_id}/episodes/custom/sync")
def sync_custom_episodes(show_id: int, request: Request, body=Depends(json_body)):
    """Machine endpoint for a hand-built show whose source keeps re-cutting itself
    (One Pace). The caller sends whole seasons; each episode says which old episode
    number it came `from` (null = new). Watches follow the episode they belong to,
    so a renumbered or re-split arc never loses, or invents, history:

      * an episode keeps the watch (and timestamp) of the one it came from
      * a new episode flagged `carry` counts as watched for anyone who had finished
        that season, or who is already past it within the season — a re-split of
        something they have seen. It borrows the timestamp of the episode before it.
      * anything else new stays unwatched (genuinely new content)

    Auth is the `custom_sync_secret` setting in an X-Sync-Secret header; without
    the setting the endpoint is closed."""
    with db() as con:
        secret = setting(con, "custom_sync_secret")
    if not secret or not _same_secret(request.headers.get("x-sync-secret"), secret):
        raise HTTPException(403, "bad secret")
    out = {}
    with db(write=True) as con:
        show = con.execute("SELECT details FROM shows WHERE id=?", (show_id,)).fetchone()
        if not show:
            raise HTTPException(404, "unknown show")
        for skey, eps in (body.get("seasons") or {}).items():
            season = int(skey)
            eps = sorted(eps, key=lambda e: int(e["number"]))
            nums = [int(e["number"]) for e in eps]
            if nums != list(range(1, len(nums) + 1)):
                raise HTTPException(400, f"season {season}: episodes must be numbered 1..n")
            old = {r["number"]: dict(r) for r in con.execute(
                "SELECT * FROM episodes WHERE show_id=? AND season=?", (show_id, season))}
            if any((r.get("source") or "tmdb") != "custom" for r in old.values()):
                raise HTTPException(409, f"season {season} has catalogue episodes; refusing")
            froms = [int(e["from"]) for e in eps if e.get("from") is not None]
            if len(froms) != len(set(froms)) or any(f not in old for f in froms):
                raise HTTPException(400, f"season {season}: bad `from` mapping")
            seen_by = {}
            for w in con.execute("SELECT user_id, number, watched_at FROM watches "
                                 "WHERE show_id=? AND season=?", (show_id, season)):
                seen_by.setdefault(w["user_id"], {})[w["number"]] = w["watched_at"]
            carried_total = 0
            new_watches = []
            for uid, seen in seen_by.items():
                complete = bool(old) and all(n in seen for n in old)
                mine = {int(e["number"]): seen[int(e["from"])] for e in eps
                        if e.get("from") is not None and int(e["from"]) in seen}
                furthest = max(mine) if mine else 0
                for e in eps:
                    n = int(e["number"])
                    if e.get("from") is not None or not e.get("carry"):
                        continue
                    if complete or n < furthest:
                        before = [mine[k] for k in sorted(mine) if k < n]
                        mine[n] = before[-1] if before else min(seen.values())
                        carried_total += 1
                new_watches += [(uid, show_id, season, n, at) for n, at in mine.items()]
            con.execute("DELETE FROM episodes WHERE show_id=? AND season=?", (show_id, season))
            for e in eps:
                base = old[int(e["from"])] if e.get("from") is not None else {}
                con.execute("""INSERT INTO episodes(show_id,season,number,title,air_date,runtime,
                    overview,still,source,details,rating,imdb_rating,imdb_votes)
                    VALUES(?,?,?,?,?,?,?,?,'custom',?,?,?,?)""",
                    (show_id, season, int(e["number"]),
                     (e.get("title") or "").strip() or base.get("title") or f"Episode {e['number']}",
                     e.get("air_date") or base.get("air_date"),
                     e.get("runtime") or base.get("runtime"),
                     e.get("overview") or base.get("overview"),
                     base.get("still"), base.get("details"), base.get("rating"),
                     base.get("imdb_rating"), base.get("imdb_votes")))
            con.execute("DELETE FROM watches WHERE show_id=? AND season=?", (show_id, season))
            con.executemany("INSERT INTO watches(user_id,show_id,season,number,watched_at) "
                            "VALUES(?,?,?,?,?)", new_watches)
            out[str(season)] = {"episodes": len(eps), "was": len(old), "carried": carried_total}
        names = body.get("season_names") or {}
        if names or out:
            try:
                det = json.loads(show["details"] or "{}")
            except ValueError:
                det = {}
            det.setdefault("season_names", {}).update({str(k): v for k, v in names.items()})
            c = con.execute("""SELECT COUNT(DISTINCT season) s, COUNT(*) n FROM episodes
                WHERE show_id=? AND season>0""", (show_id,)).fetchone()
            det["n_seasons"], det["n_episodes"] = c["s"], c["n"]
            con.execute("UPDATE shows SET details=? WHERE id=?", (json.dumps(det), show_id))
        # a season that is complete after a re-cut was already celebrated (or is being
        # completed by carry, not by watching): record it as seen, no confetti
        for f in con.execute("SELECT user_id FROM follows WHERE show_id=?", (show_id,)).fetchall():
            record_milestones(con, f["user_id"], show_id, seen=True)
    return {"ok": True, "seasons": out}


_ratings_tried = {}


@app.get("/api/show/{show_id}/ratings")
def show_ratings(show_id: int, user=Depends(current_user)):
    """Per-episode TMDB ratings + per-season averages, for the sparklines."""
    with db() as con:
        have = con.execute("""SELECT COUNT(*) c FROM episodes WHERE show_id=? AND season>0
            AND rating IS NOT NULL""", (show_id,)).fetchone()["c"]
        # unaired episodes can't have ratings — counting them kept an announced season
        # (or an obscure show) under the bar, refetching every season on every view
        total = con.execute("""SELECT COUNT(*) c FROM episodes WHERE show_id=? AND season>0
            AND air_date IS NOT NULL AND air_date<=?""", (show_id, today())).fetchone()["c"]
        seasons = [r["season"] for r in con.execute(
            "SELECT DISTINCT season FROM episodes WHERE show_id=? AND season>0 ORDER BY season",
            (show_id,))]
    # lazy-fetch ratings from TMDB if we don't have them (older data / never fetched)
    if total and have < total * 0.5 and time.time() - _ratings_tried.get(show_id, 0) > 86400:
        _ratings_tried[show_id] = time.time()
        def season(sn):
            try:
                return tmdb(f"/tv/{show_id}/season/{sn}")
            except httpx.HTTPError as e:         # the chart just has less in it today
                log.warning("ratings of show %s season %s: %s", show_id, sn, _err_text(e))
                return None
        got = [sd for sd in _parallel(season, seasons) if sd]
        with db() as con:
            for sd in got:
                for e in sd.get("episodes", []):
                    rat = round(e.get("vote_average") or 0, 1) or None
                    if rat is not None:
                        con.execute("""UPDATE episodes SET rating=? WHERE show_id=? AND season=? AND number=?""",
                                    (rat, show_id, e["season_number"], e["episode_number"]))
    with db() as con:
        rows = con.execute("""SELECT season, number, title, rating, imdb_rating, imdb_votes
            FROM episodes WHERE show_id=? AND season>0
              AND (rating IS NOT NULL OR imdb_rating IS NOT NULL)
            ORDER BY season, number""", (show_id,)).fetchall()
        sh = con.execute("SELECT imdb_id, imdb_checked FROM shows WHERE id=?",
                         (show_id,)).fetchone()
    # a show added since the last dataset pull hasn't been looked at yet — go get it
    if sh and sh["imdb_id"] and not sh["imdb_checked"]:
        imdb_sync_bg()
    by_season, flat = {}, []
    for r in rows:
        imdb = r["imdb_rating"] is not None
        rating = r["imdb_rating"] if imdb else r["rating"]
        by_season.setdefault(r["season"], []).append(
            (rating, r["imdb_votes"] if imdb else 0, imdb))
        flat.append({"season": r["season"], "number": r["number"], "title": r["title"],
                     "rating": rating, "src": "imdb" if imdb else "tmdb",
                     "votes": r["imdb_votes"] if imdb else None,
                     "tmdb_rating": r["rating"]})
    season_avg = []
    for s, v in sorted(by_season.items()):
        if not v:
            continue
        # IMDb seasons average by votes — one 500k-vote finale shouldn't weigh the same
        # as a 40-vote filler episode; TMDB-only seasons keep the plain mean
        weighted = [(x, w) for x, w, i in v if i and w]
        avg = (sum(x * w for x, w in weighted) / sum(w for _, w in weighted)) if weighted \
            else (sum(x for x, _, _ in v) / len(v))
        season_avg.append({"season": s, "avg": round(avg, 2), "count": len(v),
                           "src": "imdb" if weighted else "tmdb"})
    n_imdb = sum(1 for e in flat if e["src"] == "imdb")
    return {"episodes": flat, "season_avg": season_avg,
            "source": "imdb" if n_imdb > len(flat) / 2 else "tmdb",
            "imdb_count": n_imdb, "count": len(flat)}


@app.get("/api/imdb/status")
def imdb_status(user=Depends(current_user)):
    with db() as con:
        last = setting(con, "imdb_synced_at")
        try:
            stats = json.loads(setting(con, "imdb_stats") or "{}")
        except ValueError:
            stats = {}
        cov = con.execute("""SELECT COUNT(*) total, SUM(imdb_rating IS NOT NULL) imdb
            FROM episodes WHERE season>0""").fetchone()
    return {"last": last, "running": _imdb_state["running"], "stats": stats,
            "episodes": cov["total"], "episodes_rated": cov["imdb"] or 0}


@app.post("/api/imdb/sync")
def imdb_sync_now(user=Depends(admin_user)):
    if _imdb_state["running"] or not imdb_sync_bg(force=True):
        return {"ok": False, "reason": "already running"}
    return {"ok": True, "started": True}


@app.get("/api/show/{show_id}/episode/{season}/{number}")
def episode_detail(show_id: int, season: int, number: int, user=Depends(current_user)):
    uid = user["id"]
    with db() as con:
        e = con.execute("""SELECT e.*, s.title AS show_title, s.poster AS show_poster,
              s.backdrop AS show_backdrop, s.details AS show_details,
              (w.user_id IS NOT NULL) AS watched, w.watched_at
            FROM episodes e JOIN shows s ON s.id=e.show_id
            LEFT JOIN watches w ON w.show_id=e.show_id AND w.season=e.season AND w.number=e.number
              AND w.user_id=?
            WHERE e.show_id=? AND e.season=? AND e.number=?""",
            (uid, show_id, season, number)).fetchone()
        if not e:
            raise HTTPException(404, "unknown episode")
        try:
            season_poster = (json.loads(e["show_details"] or "{}").get("season_posters") or {}).get(str(season))
        except (json.JSONDecodeError, TypeError):
            season_poster = None
        sib = con.execute("""SELECT season, number FROM episodes WHERE show_id=? AND season>0
            ORDER BY season, number""", (show_id,)).fetchall()
        prev_ep = next_ep = None
        for i, r in enumerate(sib):
            if r["season"] == season and r["number"] == number:
                prev_ep = dict(sib[i - 1]) if i > 0 else None
                next_ep = dict(sib[i + 1]) if i + 1 < len(sib) else None
                break
        earlier = con.execute("""SELECT COUNT(*) c FROM episodes e WHERE e.show_id=? AND e.season>0
            AND (e.season<? OR (e.season=? AND e.number<?))
            AND e.air_date IS NOT NULL AND e.air_date<=?
            AND NOT EXISTS (SELECT 1 FROM watches w WHERE w.user_id=? AND w.show_id=e.show_id
                            AND w.season=e.season AND w.number=e.number)""",
            (show_id, season, season, number, today(), uid)).fetchone()["c"]
        # lazy-fetch credits/rating for this episode on first view (tmdb rows only). One
        # opened before it aired has no votes or guests yet, so those are asked again daily.
        extra = {}
        try:
            extra = json.loads(e["details"] or "{}")
        except (json.JSONDecodeError, TypeError):
            pass
        day_ago = (datetime.now() - timedelta(days=1)).isoformat()
        if e["source"] == "tmdb" and not extra.get("votes") and (extra.get("asked_at") or "") < day_ago:
            try:
                d = tmdb(f"/tv/{show_id}/season/{season}/episode/{number}",
                         append_to_response="credits")
            except httpx.HTTPError as ex:           # the page is still worth showing without them
                log.warning("episode credits: %s", _err_text(ex))
                d = None
            if d:
                crew = (d.get("credits") or {}).get("crew") or d.get("crew") or []
                extra = {
                    "vote": round(d.get("vote_average") or 0, 1), "votes": d.get("vote_count"),
                    "directors": [c["name"] for c in crew if c.get("job") == "Director"][:3],
                    "writers": [c["name"] for c in crew if c.get("department") == "Writing"][:3],
                    "guests": [{"id": g["id"], "name": g["name"], "character": g.get("character"),
                                "img": img(g.get("profile_path"), "w185")}
                               for g in (d.get("guest_stars") or
                                         (d.get("credits") or {}).get("guest_stars") or [])[:8]],
                    "asked_at": datetime.now().isoformat(),
                }
                con.execute("UPDATE episodes SET details=? WHERE show_id=? AND season=? AND number=?",
                            (json.dumps(extra), show_id, season, number))
        extra.pop("asked_at", None)
        out = {k: e[k] for k in e.keys() if k not in ("details", "show_details")}
        return {**out, "watched": bool(e["watched"]), "prev": prev_ep, "next": next_ep,
                "season_poster": season_poster, "earlier_unwatched": earlier, "extra": extra}


@app.post("/api/show/{show_id}/watch")
def mark_episode(show_id: int, user=Depends(current_user), body=Depends(json_body)):
    uid = user["id"]
    season, number = int_or_400(body.get("season"), "season"), int_or_400(body.get("number"), "number")
    now = datetime.now().isoformat()
    with db(write=True) as con:
        if body.get("set_date"):
            # update (or create) the watch's date without toggling
            wa = date_or_none(body["set_date"], "set_date")
            con.execute("""INSERT INTO watches(user_id,show_id,season,number,watched_at) VALUES(?,?,?,?,?)
                ON CONFLICT(user_id,show_id,season,number) DO UPDATE SET watched_at=excluded.watched_at""",
                (uid, show_id, season, number, wa))
            con.execute("INSERT OR IGNORE INTO follows(user_id,show_id,added_at) VALUES(?,?,?)",
                        (uid, show_id, now))
            made = record_milestones(con, uid, show_id)
            return {"ok": True, "show": show_summary(con, uid, show_id),
                    "celebrate": pending_celebrations(con, uid, made) if made else []}
        if body.get("unwatch"):
            con.execute("DELETE FROM watches WHERE user_id=? AND show_id=? AND season=? AND number=?",
                        (uid, show_id, season, number))
            clear_milestones(con, uid, show_id, season)
            return {"ok": True, "show": show_summary(con, uid, show_id)}
        elif body.get("previous"):
            eps = con.execute("""SELECT season, number FROM episodes WHERE show_id=? AND season>0
                AND (season<? OR (season=? AND number<=?)) AND air_date IS NOT NULL AND air_date<=?""",
                (show_id, season, season, number, today())).fetchall()
            con.executemany("""INSERT OR IGNORE INTO watches(user_id,show_id,season,number,watched_at)
                VALUES(?,?,?,?,?)""", [(uid, show_id, e["season"], e["number"], now) for e in eps])
        else:
            con.execute("""INSERT OR IGNORE INTO watches(user_id,show_id,season,number,watched_at)
                VALUES(?,?,?,?,?)""", (uid, show_id, season, number, now))
        con.execute("""INSERT OR IGNORE INTO follows(user_id,show_id,added_at) VALUES(?,?,?)""",
                    (uid, show_id, now))
        made = record_milestones(con, uid, show_id)
        return {"ok": True, "show": show_summary(con, uid, show_id),
                "celebrate": pending_celebrations(con, uid, made) if made else []}


@app.post("/api/show/{show_id}/season/{season}/watch")
def mark_season(show_id: int, season: int, user=Depends(current_user), body=Depends(json_body)):
    uid, now = user["id"], datetime.now().isoformat()
    with db() as con:
        if body.get("unwatch"):
            con.execute("DELETE FROM watches WHERE user_id=? AND show_id=? AND season=?",
                        (uid, show_id, season))
            clear_milestones(con, uid, show_id, season)
            return {"ok": True, "show": show_summary(con, uid, show_id)}
        eps = con.execute("""SELECT number FROM episodes WHERE show_id=? AND season=?
            AND air_date IS NOT NULL AND air_date<=?""", (show_id, season, today())).fetchall()
        # same as marking one episode: watching it means you follow it
        con.execute("INSERT OR IGNORE INTO follows(user_id,show_id,added_at) VALUES(?,?,?)",
                    (uid, show_id, now))
        con.executemany("""INSERT OR IGNORE INTO watches(user_id,show_id,season,number,watched_at)
            VALUES(?,?,?,?,?)""", [(uid, show_id, season, e["number"], now) for e in eps])
        made = record_milestones(con, uid, show_id)
        return {"ok": True, "show": show_summary(con, uid, show_id),
                "celebrate": pending_celebrations(con, uid, made) if made else []}


REMOVED_KEEP_DAYS = 30


def remove_show(con, uid, show_id):
    """Take a show and its watch history off a member's shelves, keeping a copy for
    REMOVED_KEEP_DAYS. Apps already installed can ask for this in one tap, believing nothing
    was watched, and the request looks the same as a removal someone confirmed."""
    rows = lambda q: [dict(r) for r in con.execute(q, (uid, show_id))]
    kept = {"follow": rows("SELECT added_at, archived, rating FROM follows WHERE user_id=? AND show_id=?"),
            "watches": rows("SELECT season, number, watched_at FROM watches WHERE user_id=? AND show_id=?"),
            "milestones": rows("""SELECT kind, season, created_at, seen_at FROM milestones
                WHERE user_id=? AND show_id=? AND kind IN ('season','show')""")}
    if kept["follow"] or kept["watches"]:        # a second tap must not replace the copy with nothing
        con.execute("INSERT INTO removed_shows(user_id,show_id,removed_at,watches,data) VALUES(?,?,?,?,?)",
                    (uid, show_id, datetime.now().isoformat(), len(kept["watches"]), json.dumps(kept)))
    con.execute("DELETE FROM follows WHERE user_id=? AND show_id=?", (uid, show_id))
    con.execute("DELETE FROM watches WHERE user_id=? AND show_id=?", (uid, show_id))
    clear_milestones(con, uid, show_id)
    return len(kept["watches"])


def restore_show(con, uid, show_id):
    """Put the latest removal of a show back. Returns how many watches came with it, or None
    when there's nothing to put back. Whatever was marked since stays as it is."""
    r = con.execute("SELECT id, data FROM removed_shows WHERE user_id=? AND show_id=? ORDER BY id DESC LIMIT 1",
                    (uid, show_id)).fetchone()
    if not r:
        return None
    kept = json.loads(r["data"])
    for f in kept["follow"]:
        con.execute("""INSERT INTO follows(user_id,show_id,added_at,archived,rating) VALUES(?,?,?,?,?)
            ON CONFLICT(user_id,show_id) DO UPDATE SET added_at=excluded.added_at,
              rating=COALESCE(follows.rating, excluded.rating)""",
            (uid, show_id, f["added_at"], f["archived"], f["rating"]))
    n = con.executemany("INSERT OR IGNORE INTO watches(user_id,show_id,season,number,watched_at) VALUES(?,?,?,?,?)",
                        [(uid, show_id, w["season"], w["number"], w["watched_at"]) for w in kept["watches"]]).rowcount
    con.executemany("""INSERT OR IGNORE INTO milestones(user_id,kind,show_id,season,created_at,seen_at)
        VALUES(?,?,?,?,?,?)""", [(uid, m["kind"], show_id, m["season"], m["created_at"], m["seen_at"])
                                 for m in kept["milestones"]])
    con.execute("DELETE FROM removed_shows WHERE id=?", (r["id"],))
    return max(0, n)


def purge_removed_shows():
    with db() as con:
        con.execute("DELETE FROM removed_shows WHERE removed_at<?",
                    ((datetime.now() - timedelta(days=REMOVED_KEEP_DAYS)).isoformat(),))


@app.post("/api/show/{show_id}/follow")
def follow(show_id: int, user=Depends(current_user), body=Depends(json_body)):
    """Follow, stop, rate or remove a show. {"unfollow": true} deletes its watch history too;
    add "if_unwatched": true to be refused (409) when there is some, for a button that
    doesn't ask first."""
    uid, out = user["id"], {"ok": True}
    with db(write=True) as con:
        if body.get("unfollow"):
            if body.get("if_unwatched"):
                n = con.execute("SELECT COUNT(*) FROM watches WHERE user_id=? AND show_id=?", (uid, show_id)).fetchone()[0]
                if n:
                    raise HTTPException(409, f"You've watched {n} episode{'s' if n != 1 else ''} of this. "
                                             "Removing it would delete that history.")
            out["removed_watches"] = remove_show(con, uid, show_id)
        elif "archived" in body:
            con.execute("UPDATE follows SET archived=? WHERE user_id=? AND show_id=?",
                        (1 if body["archived"] else 0, uid, show_id))
        elif "rating" in body:
            con.execute("UPDATE follows SET rating=? WHERE user_id=? AND show_id=?",
                        (rating_or_none(body["rating"]), uid, show_id))
        else:
            added = date_or_none(body.get("added_at"), "added_at")
            # every app hands added_at back only from Undo, which they only offer when they
            # thought there was no history to lose. If there was, it comes back too.
            if "added_at" in body:
                out["restored_watches"] = restore_show(con, uid, show_id) or 0
            con.execute("INSERT OR IGNORE INTO follows(user_id,show_id,added_at) VALUES(?,?,?)",
                        (uid, show_id, added or datetime.now().isoformat()))
    return out


@app.get("/api/shows/removed")
def shows_removed(user=Depends(current_user)):
    """What this member took off their shelves in the last REMOVED_KEEP_DAYS, newest first."""
    with db() as con:
        rows = con.execute("""SELECT r.show_id, s.title, s.poster, s.year, r.watches, r.removed_at
            FROM removed_shows r JOIN shows s ON s.id=r.show_id
            WHERE r.user_id=? AND r.id=(SELECT MAX(id) FROM removed_shows x
                WHERE x.user_id=r.user_id AND x.show_id=r.show_id) ORDER BY r.id DESC""", (user["id"],)).fetchall()
    return {"shows": [dict(r) for r in rows], "keep_days": REMOVED_KEEP_DAYS}


@app.post("/api/show/{show_id}/restore")
def show_restore(show_id: int, user=Depends(current_user)):
    """Put a removed show back with its watch history."""
    with db(write=True) as con:
        n = restore_show(con, user["id"], show_id)
        if n is None:
            raise HTTPException(404, "There's nothing to put back for this show.")
        return {"ok": True, "restored_watches": n, "show": show_summary(con, user["id"], show_id)}


# ---------------------------------------------------------------- movies

@app.get("/api/movies")
def movies(user=Depends(current_user)):
    with db() as con:
        rows = con.execute("""SELECT m.id, m.title, m.poster, m.year, m.release_date, m.runtime, m.genres,
            ms.state, ms.watched_at, ms.rating, ms.added_at FROM movies m
            JOIN movie_states ms ON ms.movie_id=m.id WHERE ms.user_id=?""", (user["id"],)).fetchall()
    out = {"watched": [], "watchlist": []}
    for r in rows:
        (out["watched"] if r["state"] == "watched" else out["watchlist"]).append(dict(r))
    # watched: most recently seen first. watchlist: most recently added first — films
    # saved before added_at existed fall in behind, newest release first.
    out["watched"].sort(key=lambda m: m["watched_at"] or m["release_date"] or "", reverse=True)
    out["watchlist"].sort(key=lambda m: (m["added_at"] or "", m["release_date"] or ""), reverse=True)
    with db() as con:
        enrich_movie_cards(con, user["id"], out["watched"] + out["watchlist"])
    return out


@app.get("/api/movie/{movie_id}")
def movie_detail(movie_id: int, user=Depends(current_user)):
    uid = user["id"]
    with db() as con:
        m = con.execute("SELECT * FROM movies WHERE id=?", (movie_id,)).fetchone()
        need_details = (not m or not m["details"]
                        or '"overview"' not in m["details"] or '"companies"' not in m["details"])
    if need_details:
        with db() as con:
            try:
                if not upsert_movie(con, movie_id) and not m:
                    raise HTTPException(404, "movie not found on TMDB")
            except httpx.HTTPError:
                if not m:
                    raise
            m = con.execute("SELECT * FROM movies WHERE id=?", (movie_id,)).fetchone()
    info = {}
    try:
        info = json.loads(m["details"] or "{}")
    except (json.JSONDecodeError, TypeError):
        pass
    if m["imdb_rating"]:
        info["imdb"] = {"rating": m["imdb_rating"], "votes": m["imdb_votes"],
                        "id": m["imdb_id"]}
    elif info.get("imdb_id") and not m["imdb_id"]:
        with db() as con:          # a film added since the last pull — adopt its id now
            con.execute("UPDATE movies SET imdb_id=? WHERE id=?", (info["imdb_id"], movie_id))
        imdb_sync_bg()
    with db() as con:
        st = con.execute("SELECT state, rating FROM movie_states WHERE user_id=? AND movie_id=?",
                        (uid, movie_id)).fetchone()
    return {**{k: m[k] for k in m.keys() if k != "details"}, "info": info,
            "state": st["state"] if st else None, "my_rating": st["rating"] if st else None}


# ---------------------------------------------------------------- where to watch (streaming availability)

WATCH_TTL = 7 * 24 * 3600   # streaming availability shifts slowly — refresh weekly


@app.get("/api/watch_providers/{item_type}/{item_id}")
def watch_providers(item_type: str, item_id: int, user=Depends(current_user)):
    """US streaming / rent / buy availability from TMDB (JustWatch data), cached weekly.
    Always returns a well-formed result — empty groups when there's no token or no coverage."""
    if item_type not in ("show", "movie"):
        raise HTTPException(404, "unknown type")
    kind = "tv" if item_type == "show" else "movie"
    with db() as con:
        row = con.execute("SELECT data, fetched_at FROM watch_providers "
                          "WHERE item_type=? AND item_id=? AND region='US'",
                          (item_type, item_id)).fetchone()
    if row and row["fetched_at"]:
        try:
            age = (datetime.now() - datetime.fromisoformat(row["fetched_at"])).total_seconds()
            if age < WATCH_TTL:
                return json.loads(row["data"])
        except (ValueError, json.JSONDecodeError):
            pass
    # (re)fetch — a missing TMDB token or network hiccup degrades to an empty result, never a 500
    try:
        d = tmdb(f"/{kind}/{item_id}/watch/providers")
    except httpx.HTTPError:
        d = None
    us = ((d or {}).get("results") or {}).get("US") or {}

    def group(items):
        out, seen = [], set()
        for p in items or []:
            pid = p.get("provider_id")
            if pid in seen:
                continue
            seen.add(pid)
            out.append({"id": pid, "name": p.get("provider_name"),
                        "logo": img(p.get("logo_path"), "w92")})
        return out

    # "stream" folds free + ad-supported tiers in with subscription flatrate (all watch-now-included)
    stream = group((us.get("flatrate") or []) + (us.get("free") or []) + (us.get("ads") or []))
    rent, buy = group(us.get("rent")), group(us.get("buy"))
    result = {"region": "US", "link": us.get("link"),
              "flatrate": stream, "rent": rent, "buy": buy,
              "has_any": bool(stream or rent or buy)}
    if d is None:             # no answer isn't "streams nowhere": ask again next time
        return result
    with db() as con:
        con.execute("""INSERT INTO watch_providers(item_type,item_id,region,data,fetched_at)
            VALUES(?,?,'US',?,?)
            ON CONFLICT(item_type,item_id,region)
              DO UPDATE SET data=excluded.data, fetched_at=excluded.fetched_at""",
            (item_type, item_id, json.dumps(result), datetime.now().isoformat()))
    return result


@app.post("/api/movie/{movie_id}/state")
def movie_state(movie_id: int, user=Depends(current_user), body=Depends(json_body)):
    state = body.get("state")
    if state not in ("watched", "watchlist", "none"):
        raise HTTPException(400, "state must be watched, watchlist or none")
    rating = rating_or_none(body.get("rating"))
    given = date_or_none(body.get("watched_at"), "watched_at")
    added = date_or_none(body.get("added_at"), "added_at")
    with db() as con:
        if state != "none" and not con.execute("SELECT 1 FROM movies WHERE id=?", (movie_id,)).fetchone():
            if not upsert_movie(con, movie_id):    # else it's counted but never shown
                raise HTTPException(404, "movie not found on TMDB")
        if state == "none":
            con.execute("DELETE FROM movie_states WHERE user_id=? AND movie_id=?", (user["id"], movie_id))
        else:
            # Only a *first* watch stamps a date. Re-sending state='watched' is what
            # rating a film you already saw looks like from a client, and it must not
            # move the date you actually watched it — that's how a 2021 viewing ends up
            # dated today. An explicit watched_at still wins, for date editing. Back on the
            # watchlist it has no watch date, so seeing it later is dated then.
            stamp = given or (datetime.now().isoformat() if state == "watched" else None)
            con.execute("""INSERT INTO movie_states(user_id,movie_id,state,watched_at,rating,added_at)
                VALUES(?,?,?,?,?,?) ON CONFLICT(user_id,movie_id) DO UPDATE SET state=excluded.state,
                watched_at=CASE WHEN ? OR excluded.state<>'watched' OR movie_states.state<>'watched'
                                THEN excluded.watched_at
                                ELSE COALESCE(movie_states.watched_at, excluded.watched_at) END,
                rating=CASE WHEN ? THEN excluded.rating ELSE movie_states.rating END""",
                (user["id"], movie_id, state, stamp, rating,
                 added or datetime.now().isoformat(),
                 # only a rating that was sent counts, so an explicit null clears it
                 1 if given else 0, 1 if "rating" in body else 0))
    return {"ok": True}


# ---------------------------------------------------------------- reading (books + manga)
# Opt-in per user via users.features JSON ({"books":1,"manga":1}); UI hides everything
# unless enabled. Books: Open Library metadata (Goodreads' API was shut down in 2020 —
# Goodreads integration = CSV library import + link-outs). Manga/manhwa/manhua: AniList.

@app.post("/api/profile/features")
def set_features(user=Depends(current_user), body=Depends(json_body)):
    with db(write=True) as con:
        feats = user_feats(con.execute("SELECT features FROM users WHERE id=?", (user["id"],)).fetchone())
        for k in ("books", "manga", "games"):
            if k in body:
                feats[k] = 1 if body[k] else 0
        con.execute("UPDATE users SET features=? WHERE id=?", (json.dumps(feats), user["id"]))
    return {"ok": True, "features": feats}


# books.rating (community score) shadows book_states.rating in `SELECT b.*, s.rating`
# — sqlite3.Row resolves a duplicate name to the FIRST column — so the user's own score
# is aliased as user_rating
BOOK_SHELF_SQL = """
    SELECT b.*, b.rating AS community_rating, s.state, s.progress,
           s.rating AS user_rating, s.started_at, s.finished_at, s.mode
    FROM book_states s JOIN books b ON b.id=s.book_id WHERE s.user_id=?
    ORDER BY s.updated_at DESC"""


def _state_row(r, kind):
    rating = r["user_rating"] if "user_rating" in r.keys() else r["rating"]
    out = {"id": r["id"], "title": r["title"], "cover": r["cover"], "year": r["year"],
           "state": r["state"], "progress": r["progress"] or 0, "rating": rating,
           "started_at": r["started_at"], "finished_at": r["finished_at"], "mode": r["mode"]}
    if kind == "book":
        out.update({"author": r["author"], "pages": r["pages"], "hc_id": r["hardcover_id"],
                    "community_rating": r["community_rating"], "chapters": r["chapters"],
                    "series": r["series"] or "", "series_pos": r["series_pos"],
                    "genres": r["genres"] or "", **story_end_fields(r)})
    else:
        try:
            g = json.loads(r["details"] or "{}").get("genres") or []
        except (ValueError, TypeError):
            g = []
        out.update({"chapters": r["chapters"], "volumes": r["volumes"],
                    "status": r["status"], "origin": r["origin"], "genres": ",".join(g[:4]),
                    "latest_ch": r["latest_ch"], "latest_at": r["latest_at"]})
    return out


@app.get("/api/reading")
def reading(user=Depends(current_user)):
    uid = user["id"]
    with db() as con:
        rows = con.execute(BOOK_SHELF_SQL, (uid,)).fetchall()
        # instant title-suffix series backfill (no network) so grouping has some data;
        # the full OL-resolved backfill runs once in the background below
        need_bg = False
        patched = []
        for r in rows:
            if not r["series"]:
                sn = _series_from_title(r["title"])
                if sn is not None:
                    con.execute("UPDATE books SET series=? WHERE id=?", (sn, r["id"]))
                    r = {**dict(r), "series": sn}
                elif r["olid"] and r["series"] is None:     # '' = looked up, has none
                    need_bg = True
            patched.append(r)
        books = [_state_row(r, "book") for r in patched]
        manga = [_state_row(r, "manga") for r in con.execute("""
            SELECT m.*, s.state, s.progress, s.rating, s.started_at, s.finished_at, s.mode
            FROM manga_states s JOIN manga m ON m.id=s.manga_id WHERE s.user_id=?
            ORDER BY s.updated_at DESC""", (uid,))]
    if need_bg and _series_bg.acquire(blocking=False):
        threading.Thread(target=_backfill_series, daemon=True).start()
    with db() as con:
        add_reading_pace(con, uid, books, "book")
        add_reading_pace(con, uid, manga, "manga")
    group = lambda rows: {st: [r for r in rows if r["state"] == st] for st in READING_STATES}
    return {"books": group(books), "manga": group(manga)}


# ---------------------------------------------------------------- where the story ends
# A printed page count runs to the last page of the book, but the story usually ends
# well before it: acknowledgments, notes, an index, a preview of the author's next one.
# Two things say where it really ends. Folio reads the epub and reports the fraction
# where the back matter starts (books.content_end); the reader can also give the page
# themselves (books.end_page), which wins. With neither, the page count is the end.
# Every "how far through / how long to go / pages read" number uses this end; the
# printed page count stays what the book says it is, and still converts Folio's
# fractions (they're fractions of the whole file).
CONTENT_END_MIN = 0.5          # a story that "ends" before halfway is a detection miss


def book_end_sql(a):
    """SQL for the page a book's story ends on, for the books table aliased `a`."""
    return (f"COALESCE({a}.end_page, CAST(ROUND({a}.content_end * {a}.pages) AS INTEGER), "
            f"{a}.pages)")


def book_end(row):
    """The page a book's story ends on (row: a books row, or anything with its columns).
    None when the book has no page count and no end of its own."""
    keys = row.keys()
    pages = row["pages"] if "pages" in keys else None
    ep = row["end_page"] if "end_page" in keys else None
    ce = row["content_end"] if "content_end" in keys else None
    if ep:
        return ep
    if ce and pages:
        return max(1, round(ce * pages))
    return pages


def story_end_fields(row):
    """What the clients get: `story_end` when the story ends before the last printed
    page (else None), and who said so ('you' typed it, 'folio' read it off the epub)."""
    keys = row.keys()
    pages = row["pages"] if "pages" in keys else None
    end = book_end(row)
    if not end or not pages or end >= pages:
        return {"story_end": None, "story_end_by": None}
    by = "you" if ("end_page" in keys and row["end_page"]) else "folio"
    return {"story_end": end, "story_end_by": by}


def _end_page_or_400(v, pages):
    """A reader-given story end: a page inside the book, or None to forget it."""
    if v in (None, "", 0):
        return None
    p = int_or_400(v, "end_page")
    if p < 1 or (pages and p > pages):
        raise HTTPException(400, "end_page must be a page in the book")
    return None if pages and p == pages else p


def _move_finishes(con, old):
    """After a book's story end changed (`old` is its row from before): the household shares
    the end, so every member's finish logged on the old one moves to the new one, and pages
    read stop counting the index. Returns the row as it is now."""
    b = con.execute("SELECT * FROM books WHERE id=?", (old["id"],)).fetchone()
    old_end, new_end = book_end(old), book_end(b)
    if old_end and new_end and new_end != old_end:
        con.execute("""UPDATE book_states SET progress=? WHERE book_id=?
            AND state='finished' AND progress=?""", (new_end, old["id"], old_end))
    return b


FORECAST_MAX_DAYS = 365          # past a year a finish date is noise: "~3100 days left"
PACE_DAYS = 21


def _is_checkin(r):
    """A progress check-in ("I'm on page 381") rather than a sitting: logged in an instant
    with no reading time behind it. Folio sessions are always real sittings, however short."""
    keys = r.keys()
    if "source" in keys and r["source"] == "folio":
        return False
    if "active_seconds" in keys and r["active_seconds"]:
        return False
    return _wall_seconds(r) < 60


def _daily_progress(rows, started_at=None):
    """Units read per day for one title, the way they were actually read. A sitting's units
    land on its own day. A check-in only says where you'd got to by then, so its units are
    levelled across the days since the previous entry (or since you started), the same rule
    compute_reading_stats uses for catch-ups. Returns ({date: units}, {dates actually logged})."""
    daily, logged = {}, set()
    try:
        prev = date.fromisoformat(started_at[:10]) if started_at else None
    except ValueError:
        prev = None
    for r in sorted(rows, key=lambda r: r["started_at"] or ""):
        if not r["ended_at"] or not r["started_at"]:
            continue
        try:
            day = date.fromisoformat(r["started_at"][:10])
        except ValueError:
            continue
        units = max(0, (r["end_pos"] or 0) - (r["start_pos"] or 0)) if r["end_pos"] is not None else 0
        logged.add(day)
        if units and _is_checkin(r) and prev and (day - prev).days > 1:
            n = (day - prev).days
            for i in range(1, n + 1):
                d = prev + timedelta(days=i)
                daily[d] = daily.get(d, 0.0) + units / n
        elif units:
            daily[day] = daily.get(day, 0.0) + units
        prev = day if prev is None or day > prev else prev
    return daily, logged


def _shown_pace(per_day):
    """One decimal, but never 0: that reads as "no pace yet", or as 210 days at 0 pages a day."""
    return round(per_day, 1) or max(0.01, round(per_day, 2))


def add_reading_pace(con, uid, items, kind):
    """Pace and a finish forecast for what you're reading: units (pages/chapters) per
    day over the last three weeks of sessions and checkpoints, counted from the first
    of them — a book picked up twice in 21 days reads slower than one read daily.
    Also when you last touched it, so Home can order by it."""
    ids = [it["id"] for it in items]
    if not ids:
        return items
    states_tbl, id_col = ("book_states", "book_id") if kind == "book" else ("manga_states", "manga_id")
    rows_by = {}
    for r in con.execute(f"""SELECT * FROM reading_sessions WHERE user_id=? AND kind=?
            AND item_id IN ({_ph(ids)}) ORDER BY started_at""", (uid, kind, *ids)):
        rows_by.setdefault(r["item_id"], []).append(r)
    started = {r[id_col]: r["started_at"] for r in con.execute(
        f"SELECT {id_col}, started_at FROM {states_tbl} WHERE user_id=? AND {id_col} IN ({_ph(ids)})",
        (uid, *ids))}
    today = date.today()
    cut_day = today - timedelta(days=PACE_DAYS)
    for it in items:
        rows = rows_by.get(it["id"], [])
        it["last_read_at"] = max((r["ended_at"] or r["started_at"] for r in rows), default=None)
        if it["state"] != "reading" or not rows:
            continue
        # Check-ins are levelled across the days they cover, so "page 381 today" after
        # weeks away reads as weeks of steady reading, not 97 pages in one day.
        daily, _ = _daily_progress(rows, started.get(it["id"]))
        window = {d: u for d, u in daily.items() if cut_day <= d <= today}
        units = sum(window.values())
        if units <= 0:
            continue
        span = max(1, (today - min(window)).days + 1)
        per_day = units / span
        total = (it.get("story_end") or it.get("pages")) if kind == "book" else it.get("chapters")
        it["pace"] = _shown_pace(per_day)
        if total and per_day > 0 and (it["progress"] or 0) < total:
            left = max(1, round((total - (it["progress"] or 0)) / per_day))
            if left <= FORECAST_MAX_DAYS:
                it["finish_days"] = left
    return items


def _norm_txt(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\b(the|a|an)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _author_overlap(a, b):
    an, bn = set(_norm_txt(a).split()), set(_norm_txt(b).split())
    return not an or not bn or bool(an & bn)


def _book_score(q, d):
    title, authors = d.get("title") or "", d.get("author_names") or []
    a = authors[0] if authors else ""
    titles = [title, *(d.get("alternative_titles") or [])[:4]]
    if a:   # "dune herbert", or just "brandon sanderson"
        titles += [f"{title} {a}", f"{a} {title}"]
    s = _search_score(q, titles, _pop(d.get("users_count"), 20000), d.get("release_year"))
    if DERIVATIVE_RE.search(title):
        s -= 400
    return s


@app.get("/api/books/search")
def books_search(q: str, user=Depends(current_user)):
    """Hardcover search, clustered by title+author. Each translation/retelling of a
    classic is a SEPARATE Hardcover book id, so 'The Odyssey' otherwise returns a
    wall of identical rows — collapse to the most-read edition per title+author,
    then rank by how well the title answers the query plus readership."""
    failed = []

    def fetch(v, loud):
        with hc_scope(budget=12) as st:     # thread-local: open it on the worker thread
            rows = hc_search_rows(v, 30)
        if loud and st["failed"]:
            failed.append(True)
        return rows
    hits, ids = [], set()
    # Hardcover is rate-limited (60/min): no looser rewrites, only the fragment drop
    for batch in _fanout(_split_year(q)[0], fetch, extra=0):
        for h in batch:
            i = (h.get("document") or {}).get("id")
            if i and i not in ids:
                ids.add(i); hits.append(h)
    if not hits and failed:
        # say so, rather than an empty list that reads as "no such book"
        return {"results": [], "unavailable": True}
    docs = [h["document"] for h in hits]
    # readership (users_count) cleanly separates real books from the long tail of
    # summaries, workbooks and micro-editions — a real book, even a niche one, has
    # readers; a cash-grab "Summary of X" has ~1. Keep books that clear a low bar…
    def strong(d):
        return (d.get("users_count") or 0) >= 15 or (d.get("ratings_count") or 0) >= 5
    kept = [d for d in docs if strong(d)]
    if not kept:                   # …but for a genuinely obscure search, don't over-filter
        kept = [d for d in docs if (d.get("image") or {}).get("url") or d.get("users_count")] or docs
    clusters = {}
    for d in kept:
        key = (_norm_txt(d.get("title")), _norm_txt((d.get("author_names") or [""])[0]))
        cur = clusters.get(key)
        if not cur or (d.get("users_count") or 0) > (cur.get("users_count") or 0):
            clusters[key] = d
    ranked = sorted(((_book_score(q, d), d) for d in clusters.values()),
                    key=lambda x: -x[0])[:16]
    return {"results": [{**_hc_row(d), "rank": sc} for sc, d in ranked]}


@app.get("/api/books/browse")
def books_browse(by: str, name: str, user=Depends(current_user)):
    """Everything by one author / everything in one series: the household's own copies
    first, then the rest of the bibliography from Hardcover to add from."""
    if by not in ("author", "series"):
        raise HTTPException(400, "by must be author or series")
    uid = user["id"]
    with db() as con:
        rows = con.execute(BOOK_SHELF_SQL, (uid,)).fetchall()
    owned = {r["hardcover_id"] for r in rows if r["hardcover_id"]}
    want = _norm_txt(name)
    if by == "author":
        mine = [r for r in rows
                if want in [_norm_txt(a) for a in (r["author"] or "").split(",")]]
    else:
        mine = [r for r in rows if _norm_txt(r["series"]) == want]
    with hc_scope(budget=12) as hc:
        head, cat = hc_bibliography("Author" if by == "author" else "Series", name)
    cat = _hc_dedupe(cat, by_position=(by == "series"))
    pos_by_hc = {r["hc_id"]: r.get("series_pos") for r in cat}

    shelf, learned = [], []
    for r in mine:
        row = _state_row(r, "book")
        pos = _num_or_none(pos_by_hc.get(r["hardcover_id"]))
        if by == "series" and pos is not None and pos != r["series_pos"]:
            learned.append((pos, r["id"]))
        # Hardcover's answer when there is one, else the number remembered from last time
        row["series_pos"] = pos if pos is not None else r["series_pos"]
        shelf.append(row)
    if learned:
        with db() as con:
            con.executemany("UPDATE books SET series_pos=? WHERE id=?", learned)
    if by == "series":
        shelf.sort(key=lambda x: (not x["series_pos"], x["series_pos"] or 0,
                                  x["year"] or 0))
    else:
        shelf.sort(key=lambda x: -(x["year"] or 0))
    have = {_book_key(x["title"]) for x in shelf}
    more = [r for r in cat
            if r["hc_id"] not in owned and _book_key(r["title"]) not in have][:30]
    return {"by": by, "name": (head or {}).get("name") or name,
            "header": head, "shelf": shelf, "more": more,
            # so an empty list can say "Hardcover isn't answering" rather than "that's all of it"
            "unavailable": hc["failed"] and not head}


def _num_or_none(v):
    try:
        return float(v) if v is not None and v != "" else None
    except (TypeError, ValueError):
        return None


def _backfill_series_pos():
    """At start: remember each shelved book's place in its series (from Hardcover), so
    the "#N" survives a Hardcover outage. Additions, rematches and series pages store it
    as they go; this catches whatever's still missing."""
    time.sleep(30)
    with db() as con:
        rows = con.execute("""SELECT id, hardcover_id FROM books WHERE hardcover_id IS NOT NULL
            AND series IS NOT NULL AND series!='' AND series_pos IS NULL""").fetchall()
    done = 0
    for r in rows:
        it = None
        with hc_scope() as hc:
            try:
                it = hc_book_by_id(r["hardcover_id"])
            except Exception:  # noqa: BLE001 — one odd record doesn't stop the rest
                log.exception("series_pos backfill: Hardcover book %s", r["hardcover_id"])
        if hc["failed"]:
            log.info("series_pos backfill: Hardcover unavailable, will retry next start")
            return
        # still None when Hardcover merged or deleted that record
        pos = _num_or_none((it or {}).get("series_pos"))
        if pos is not None:
            with db() as con:
                con.execute("UPDATE books SET series_pos=? WHERE id=?", (pos, r["id"]))
            done += 1
        time.sleep(0.4)
    log.info("series_pos backfill: %d of %d books numbered", done, len(rows))


def _clean_title(t):
    return re.sub(r"\s*\([^)]*\)\s*$", "", (t or "").replace("’", "'")).split(":")[0].strip()


def _q_variants(q):
    """Progressively looser takes on a search query — punctuation stripped, then
    word-dropped — so a slightly-off query still finds the thing."""
    out = [q]
    c = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", q)).strip()
    if c and c.lower() != q.lower():
        out.append(c)
    w = (c or q).split()
    if len(w) > 3:
        out.append(" ".join(w[:3]))
    if len(w) > 1:
        out.append(" ".join(w[:-1]))
    seen, uniq = set(), []
    for v in out:
        if v.lower() not in seen:
            seen.add(v.lower()); uniq.append(v)
    return uniq


# ---- search: a short-lived result cache and one relevance score for every source ----
# Each source's own order is a text-match order that knows nothing about what people
# watch or read, so an exact-titled obscurity (a 2009 short called "Dune", a one-shot
# called "One Piece") beat the thing everyone means. Every search re-ranks its rows with
# _match_score (how well the title answers the query) plus a log-scaled popularity term
# from that source (votes, readers, members), so a famous near-match beats an unknown
# exact one, while the exact famous one still leads.

SEARCH_TTL = 30 * 60
SEARCH_CACHE_MAX = 800
_search_cache = OrderedDict()      # key -> (ts, data), LRU-bounded
_search_lock = threading.Lock()
_search_pool = ThreadPoolExecutor(max_workers=16, thread_name_prefix="search")


def _skey(q):
    return re.sub(r"\s+", " ", (q or "").strip().lower())


def _search_cached(key, fetch):
    """Cache a raw upstream search answer for SEARCH_TTL. None (couldn't ask) isn't cached."""
    now = time.time()
    with _search_lock:
        hit = _search_cache.get(key)
        if hit and now - hit[0] < SEARCH_TTL:
            _search_cache.move_to_end(key)
            return hit[1]
    data = fetch()
    if data is not None:
        with _search_lock:
            _search_cache[key] = (now, data)
            _search_cache.move_to_end(key)
            while len(_search_cache) > SEARCH_CACHE_MAX:
                _search_cache.popitem(last=False)
    return data


def _match_score(q, titles):
    """How well any of `titles` answers the query, 0–1000. Tiers, not fuzz: exact title,
    then title starting with what's typed (search-as-you-type sends "breaking b"), then
    every typed word present, then a substring, then plain word overlap."""
    nq = _norm_txt(q)
    if not nq:
        return 0
    qw = nq.split()
    best = 0
    for t in titles:
        nt = _norm_txt(t)
        if not nt:
            continue
        if nt == nq:
            return 1000
        tw = nt.split()
        if nt.startswith(nq):
            s = 650 if len(nt) == len(nq) or nt[len(nq)] == " " else 560
        elif all(w in tw for w in qw[:-1]) and any(w.startswith(qw[-1]) for w in tw):
            s = 420
        elif nq in nt:
            s = 320
        else:
            hit = sum(1 for w in qw if w in tw)
            s = int(220 * hit / len(qw)) if hit else 0
        # a title that's mostly something else is a weaker answer than a short one
        s -= min(80, max(0, len(tw) - len(qw)) * 12)
        best = max(best, s)
    return best


def _split_year(q):
    """'dune 1984' → ('dune', '1984'): a trailing year narrows, it isn't part of the title."""
    m = re.match(r"^(.*\S)\s+\(?((?:19|20)\d\d)\)?$", (q or "").strip())
    return (m.group(1), m.group(2)) if m else (q, None)


def _fanout(core, fetch, thin=5, extra=2):
    """Ask a source the query as typed — and, when the last word is a fragment still being
    typed ("hollow kni"), the query without it — in parallel. Only if that comes back thin
    try the looser rewrites, again all at once. Returns the answers, as-typed first;
    `fetch(v, loud)` is the source's cached call (loud: the one that may raise)."""
    words = core.split()
    first = [core]
    if len(words) > 1 and len(words[-1]) <= 3:
        first.append(" ".join(words[:-1]))
    batches = _parallel(lambda iv: fetch(iv[1], iv[0] == 0), list(enumerate(first)), _search_pool)
    if sum(len(b) for b in batches) < thin:
        asked = {v.lower() for v in first}
        more = [v for v in _q_variants(core) if v.lower() not in asked][:extra]
        batches += _parallel(lambda v: fetch(v, False), more, _search_pool)
    return batches


def _pop(n, top):
    """Popularity on a log scale, ~0–1 against a source's 'very famous' count."""
    return min(1.15, math.log1p(max(0, n or 0)) / math.log1p(top))


def _search_score(q, titles, pop, year=None):
    """The single relevance number every search source ranks by (and the web client uses
    to order the source sections, as each row's `rank`): title match, plus up to ~800 for popularity, plus a
    nudge when a typed year agrees. Exact-and-unknown loses to near-and-famous only when
    the gap in fame is large."""
    core, want = _split_year(q)
    m = _match_score(core, titles)
    # fame only counts in full for a title that actually answers the query: a famous game
    # that merely shares one word ("Thief: The Dark Project" for "project hail") must not
    # outrank the thing typed
    s = m + (800 if m >= 300 else 300) * pop
    raw = re.sub(r"[^a-z0-9]+", " ", core.lower()).strip()
    if raw and any(re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip() == raw for t in titles):
        # word for word as typed; worth a lot when they bothered to type "The" (The Room,
        # not Room), little otherwise (Breaking Bad still beats a film called Breaking)
        s += 250 if re.match(r"(the|a|an) ", raw) else 60
    if want and year:
        s += 300 if str(year)[:4] == want else -60
    return round(s, 1)


def _title_matches(a, b):
    a = re.sub(r"[^a-z0-9 ]", "", a.lower()).strip()
    b = re.sub(r"[^a-z0-9 ]", "", b.lower()).strip()
    if not a or not b:
        return False
    return a[:18] in b or b[:18] in a \
        or len(set(a.split()) & set(b.split())) >= min(len(a.split()), len(b.split()), 3)


def itunes_ebooks(term):
    """One cached Apple Books search — list of {trackName, artistName, artworkUrl100,
    genres} used for cover art (publisher-supplied = genuine) and genre tags."""
    def fetch():
        try:
            r = _http.get("https://itunes.apple.com/search", timeout=15, headers=OL_UA,
                          params={"term": term, "entity": "ebook", "limit": 20})
            r.raise_for_status()
            return r.json().get("results") or []
        except (httpx.HTTPError, ValueError):
            return None
    return _cached_get(f"itl:{term}", fetch) or []


def _apple_genres(res):
    out = []
    for g in res.get("genres") or []:
        if g not in ("Books", "Ebooks") and g not in out:
            out.append(g)
    return out[:3]


def itunes_match(title, author):
    """Best Apple Books hit for a title, guarded by a loose title match so a wrong
    search result can't attach the wrong art/genres."""
    t = _clean_title(title)
    if not t:
        return None
    for res in itunes_ebooks(f"{t} {author}".strip())[:5]:
        if _title_matches(t, res.get("trackName") or ""):
            return res
    return None


def itunes_cover(title, author):
    res = itunes_match(title, author)
    art = res and res.get("artworkUrl100")
    return art.replace("100x100bb", "600x600bb") if art else None


def resolve_book_cover(olid, title="", author="", ol_cover=None):
    """Best available cover: Apple Books artwork first (genuine cover art), then
    whatever Open Library gave us, then OL work/edition covers as a last resort.
    (Google Books was tried and 429s keylessly from this network.)"""
    best = itunes_cover(title, author)
    if best:
        return best
    if ol_cover:
        return ol_cover
    w = openlibrary(f"/works/{olid}.json")
    if w and w.get("covers") and w["covers"][0] > 0:
        return f"https://covers.openlibrary.org/b/id/{w['covers'][0]}-L.jpg"
    eds = openlibrary(f"/works/{olid}/editions.json", limit=20)
    for e in (eds or {}).get("entries", []):
        if e.get("covers") and e["covers"][0] > 0:
            return f"https://covers.openlibrary.org/b/id/{e['covers'][0]}-L.jpg"
    return None


def upsert_book(con, item):
    """Insert/update a book keyed by Hardcover id. `item` is our book shape, from
    Hardcover (_hc_row, _hc_gql_row) or _scrub_book_item."""
    hc = item.get("hc_id")
    if not hc:
        raise HTTPException(400, "missing book id")
    con.execute("""INSERT INTO books(hardcover_id,title,author,cover,year,pages,series,
        rating,genres,slug,details,series_pos) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(hardcover_id) DO UPDATE SET title=excluded.title, author=excluded.author,
          cover=COALESCE(excluded.cover, books.cover), year=COALESCE(excluded.year, books.year),
          pages=COALESCE(excluded.pages, books.pages), series=COALESCE(excluded.series, books.series),
          series_pos=COALESCE(excluded.series_pos, books.series_pos),
          rating=COALESCE(excluded.rating, books.rating), genres=COALESCE(excluded.genres, books.genres),
          slug=COALESCE(excluded.slug, books.slug)""",
        (hc, item.get("title"), item.get("author"), item.get("cover"), item.get("year"),
         item.get("pages"), item.get("series") or None, item.get("rating"),
         item.get("genres") or None, item.get("slug"),
         json.dumps({"desc": item["desc"]}) if item.get("desc") else None, _num_or_none(item.get("series_pos"))))
    return con.execute("SELECT id FROM books WHERE hardcover_id=?", (hc,)).fetchone()["id"]


def _scrub_book_item(body):
    """A client-described book, reduced to values that are safe to store in the shared
    catalog: numbers are numbers, URLs are https, slugs are slugs."""
    num = lambda v: int(v) if isinstance(v, (int, float)) or (isinstance(v, str) and v.isdigit()) else None
    url = lambda v: v if isinstance(v, str) and v.startswith("https://") and '"' not in v and "<" not in v else None
    txt = lambda v, n=300: str(v)[:n] if v else None
    slug = body.get("slug")
    return {"hc_id": num(body.get("hc_id")),
            "title": txt(body.get("title")) or "Untitled", "author": txt(body.get("author")),
            "cover": url(body.get("cover")), "year": num(body.get("year")),
            "pages": num(body.get("pages")), "series": txt(body.get("series")),
            "rating": rating_or_none(body.get("rating"), real=True) if body.get("rating") else None,
            "genres": txt(body.get("genres"), 400),
            "slug": slug if isinstance(slug, str) and re.fullmatch(r"[a-z0-9-]{1,120}", slug) else None,
            "desc": txt(body.get("desc"), 4000)}


def _hc_item_or_scrubbed(body, **scope):
    """The book a request names by `hc_id`. The books row is shared by the whole
    household, so its metadata comes from Hardcover itself; what the body claims is
    only used, scrubbed, when Hardcover can't answer. `scope` goes to hc_scope."""
    hc_id = int_or_400(body["hc_id"], "hc_id")
    item = None
    try:
        with hc_scope(**scope):
            item = hc_book_by_id(hc_id)
    except Exception as e:  # noqa: BLE001
        log.warning("hardcover book %s: %s", hc_id, e)
    return item or _scrub_book_item(body)


def _add_to_shelf(con, kind, uid, item_id, state, progress):
    """Put a title on a shelf. "I've read this" is a finish: it gets dates (else it never
    counts in a year) and progress, including when the title was already on the shelf."""
    tbl, col = f"{kind}_states", f"{kind}_id"
    now = datetime.now().isoformat()
    con.execute(f"""INSERT INTO {tbl}(user_id,{col},state,progress,updated_at,
          started_at,finished_at) VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id,{col}) DO UPDATE SET
          state=excluded.state, updated_at=excluded.updated_at,
          progress=MAX(COALESCE({tbl}.progress,0), excluded.progress),
          started_at=COALESCE({tbl}.started_at, excluded.started_at),
          finished_at=COALESCE(excluded.finished_at, {tbl}.finished_at)""",
        (uid, item_id, state, progress, now, now if state in ("reading", "finished") else None,
         now if state == "finished" else None))


@app.post("/api/books/add")
def books_add(user=Depends(current_user), body=Depends(json_body)):
    if not (body.get("hc_id") or body.get("olid")):
        raise HTTPException(400, "missing book id")
    state = body.get("state") or "want"
    if state not in ("want", "reading", "finished"):
        raise HTTPException(400, "unknown reading state")
    item = _hc_item_or_scrubbed(body, budget=12) if body.get("hc_id") else None
    with db() as con:
        if item:
            bid = upsert_book(con, item)
        else:       # an old Open Library book, already in the catalogue but never matched on Hardcover
            row = con.execute("SELECT id FROM books WHERE olid=?", (str(body["olid"]),)).fetchone()
            if not row:
                raise HTTPException(404, "unknown book")
            bid = row["id"]
        prog = 0
        if state == "finished":
            prog = book_end(con.execute("SELECT * FROM books WHERE id=?", (bid,)).fetchone()) \
                or _scrub_book_item(body)["pages"] or 0
        _add_to_shelf(con, "book", user["id"], bid, state, prog)
    return {"ok": True, "id": bid}


@app.get("/api/manga/search")
def manga_search(q: str, user=Depends(current_user)):
    core, _ = _split_year(q)
    query = ("query($q:String){Page(perPage:25){media(search:$q,type:MANGA,sort:SEARCH_MATCH){"
             + AL_MEDIA_FIELDS + "}}}")

    def fetch(v, loud=False):
        def go():
            d = anilist(query, {"q": v}, attempts=1)
            return None if d is None else ((d.get("Page") or {}).get("media") or [])
        return _search_cached(f"al:{_skey(v)}", go) or []
    # AniList's SEARCH_MATCH is already forgiving: one looser rewrite at most
    batches = _fanout(core, fetch, extra=1)
    seen, scored = set(), []
    for bi, batch in enumerate(batches):
        for m in batch:
            if m["id"] in seen:
                continue
            seen.add(m["id"])
            t = m.get("title") or {}
            sc = _search_score(q, [t.get("english"), t.get("romaji")],
                               _pop(m.get("popularity"), 250000),
                               (m.get("startDate") or {}).get("year")) - (120 if bi else 0)
            scored.append((sc, m))
    scored.sort(key=lambda x: -x[0])
    return {"results": [{**al_media_row(m), "rank": sc} for sc, m in scored[:20]]}


def upsert_manga(con, mid):
    """Pull one AniList manga into the shared catalog (or refresh it). Returns the
    al_media_row, or None when AniList doesn't know the id."""
    d = anilist("query($id:Int){Media(id:$id,type:MANGA){" + AL_MEDIA_FIELDS + "}}", {"id": mid})
    m = (d or {}).get("Media")
    if not m:
        return None
    row = al_media_row(m)
    con.execute("""INSERT INTO manga(id,title,cover,chapters,volumes,status,origin,year,details)
        VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,
          cover=excluded.cover, chapters=excluded.chapters, volumes=excluded.volumes,
          status=excluded.status, origin=excluded.origin, year=excluded.year,
          details=excluded.details""",
        (row["id"], row["title"], row["cover"], row["chapters"], row["volumes"],
         row["status"], row["origin"], row["year"],
         json.dumps({"genres": row["genres"], "score": row["score"], "desc": row["desc"]})))
    return row


@app.post("/api/manga/add")
def manga_add(user=Depends(current_user), body=Depends(json_body)):
    mid = int_or_400(body.get("id") or 0, "id")
    if not mid:
        raise HTTPException(400, "missing id")
    state = body.get("state") or "want"
    if state not in ("want", "reading", "finished"):
        raise HTTPException(400, "unknown reading state")
    with db() as con:
        row = upsert_manga(con, mid)
        if not row:
            raise HTTPException(404, "not found on AniList")
        prog = (row["chapters"] or 0) if state == "finished" else 0
        _add_to_shelf(con, "manga", user["id"], mid, state, prog)
    return {"ok": True, "id": mid}


# paused = set aside, coming back to it; dnf = did not finish (pages read still count)
READING_STATES = ("want", "reading", "finished", "paused", "dnf")


def client_source(request):
    """'ios' or 'android' for the native apps (URLSession's user agent names CFNetwork,
    OkHttp's names itself), else 'web'. Folio sessions say so themselves; rows from before
    this was recorded have none."""
    ua = request.headers.get("user-agent") or ""
    if "okhttp" in ua:
        return "android"
    return "ios" if ("CFNetwork" in ua or "Darwin/" in ua) else "web"


def _update_reading_state(kind, item_id, body, uid, source=None):
    """Apply a shelf edit. Returns any celebrations it earned (a finish, the yearly goal)."""
    tbl, col = ("book_states", "book_id") if kind == "book" else ("manga_states", "manga_id")
    now = datetime.now().isoformat()
    with db(write=True) as con:
        if body.get("state") == "none":
            con.execute(f"DELETE FROM {tbl} WHERE user_id=? AND {col}=?", (uid, item_id))
            # a session left running on a title you've removed would stay "live" forever
            con.execute("""DELETE FROM reading_sessions WHERE user_id=? AND kind=? AND item_id=?
                AND ended_at IS NULL""", (uid, kind, item_id))
            con.execute("DELETE FROM milestones WHERE user_id=? AND kind=? AND show_id=?",
                        (uid, kind, item_id))
            return []
        cur = con.execute(f"SELECT * FROM {tbl} WHERE user_id=? AND {col}=?",
                          (uid, item_id)).fetchone()
        if not cur:
            raise HTTPException(404, "not tracked")
        state = body.get("state") or cur["state"]
        if state not in READING_STATES:
            raise HTTPException(400, "unknown reading state")
        progress = body.get("progress", cur["progress"])
        if progress is not None:
            progress = max(0, int_or_400(progress, "progress"))
        rating = rating_or_none(body["rating"], real=True) if "rating" in body else cur["rating"]
        # explicit dates (the sheet's date fields / the fill-in-dates wizard) win outright
        if "started_at" in body:
            started = date_or_none(body["started_at"], "started_at")
        else:
            started = cur["started_at"] or (now if state in ("reading", "finished") else None)
        if "finished_at" in body:
            # a finish date only means something on a finished title — an old iOS date
            # picker could send one for a book still being read
            finished = date_or_none(body["finished_at"], "finished_at") if state == "finished" else None
        else:
            finished = now if (state == "finished" and cur["state"] != "finished") \
                else (None if state != "finished" else cur["finished_at"])
        mode = body.get("mode", cur["mode"])
        if mode not in (None, "pages", "chapters", "pct"):
            mode = cur["mode"]
        if kind == "book" and "end_page" in body:
            # "finished it, right here": the scrubber's finish on a page short of the
            # last one says the rest is back matter
            b = con.execute("SELECT * FROM books WHERE id=?", (item_id,)).fetchone()
            con.execute("UPDATE books SET end_page=? WHERE id=?",
                        (_end_page_or_400(body["end_page"], b["pages"] if b else None), item_id))
            if b:
                _move_finishes(con, b)
        con.execute(f"""UPDATE {tbl} SET state=?, progress=?, rating=?, started_at=?,
            finished_at=?, updated_at=?, mode=? WHERE user_id=? AND {col}=?""",
            (state, progress, rating, started, finished, now, mode, uid, item_id))
        # every progress change is history: log a zero-duration checkpoint so the
        # +1 punches / stepper / ad-hoc updates all feed the reading stats
        if (progress or 0) != (cur["progress"] or 0):
            con.execute("""INSERT INTO reading_sessions(user_id,kind,item_id,started_at,
                ended_at,start_pos,end_pos,source) VALUES(?,?,?,?,?,?,?,?)""",
                (uid, kind, item_id, now, now, cur["progress"] or 0, progress or 0, source))
        # just finished → the moment (a backdated finish is recorded silently)
        made = []
        if state == "finished" and cur["state"] != "finished":
            made = record_reading_milestones(con, uid, kind, item_id, again=True)
        elif kind == "manga" and state == "finished" and (progress or 0) != (cur["progress"] or 0):
            made = record_reading_milestones(con, uid, kind, item_id)   # caught the last chapter
        return pending_celebrations(con, uid, made) if made else []


@app.post("/api/book/{book_id}/state")
def book_state(book_id: int, request: Request, user=Depends(current_user), body=Depends(json_body)):
    return {"ok": True, "celebrate": _update_reading_state("book", book_id, body, user["id"],
                                                           client_source(request))}


@app.post("/api/book/{book_id}/end")
def book_set_end(book_id: int, user=Depends(current_user), body=Depends(json_body)):
    """Say where the story ends: `{"end_page": 393}`, or null to go back to Folio's
    reading (or the last page). A finish already logged on the old last page moves to
    the new end, so pages read stop counting the index."""
    with db(write=True) as con:
        b = con.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        if not b:
            raise HTTPException(404, "unknown book")
        # the row is shared, as in book_rematch: only someone reading it may say where it ends
        if not con.execute("SELECT 1 FROM book_states WHERE user_id=? AND book_id=?",
                           (user["id"], book_id)).fetchone():
            raise HTTPException(403, "that book isn't on your shelf")
        con.execute("UPDATE books SET end_page=? WHERE id=?",
                    (_end_page_or_400(body.get("end_page"), b["pages"]), book_id))
        b = _move_finishes(con, b)
    return {"ok": True, **story_end_fields(b)}


@app.post("/api/manga/{manga_id}/state")
def manga_state(manga_id: int, request: Request, user=Depends(current_user), body=Depends(json_body)):
    return {"ok": True, "celebrate": _update_reading_state("manga", manga_id, body, user["id"],
                                                           client_source(request))}


# --- full detail pages (shelf items AND search-result previews) -------------------

def _sessions_for(uid, kind, item_id):
    with db() as con:
        rows = con.execute("""SELECT rs.*, d.name AS device_name
            FROM reading_sessions rs LEFT JOIN folio_devices d ON d.id=rs.device_id
            WHERE rs.user_id=? AND rs.kind=? AND rs.item_id=?
            AND rs.ended_at IS NOT NULL ORDER BY rs.started_at DESC LIMIT 30""",
            (uid, kind, item_id)).fetchall()
    out = []
    for r in rows:
        src, label = _ses_source(r)
        out.append({"id": r["id"], "date": r["started_at"], "minutes": round(_ses_seconds(r) / 60),
                    "from": r["start_pos"] or 0,
                    "to": r["end_pos"] if r["end_pos"] is not None else (r["start_pos"] or 0),
                    "source": src, "source_label": label,
                    "start_fraction": r["start_fraction"], "end_fraction": r["end_fraction"]})
    return out


@app.post("/api/reading/session/{sid}")
def edit_session(sid: int, user=Depends(current_user), body=Depends(json_body)):
    """Edit or delete a past session/checkpoint from the reading log."""
    with db(write=True) as con:
        s = con.execute("SELECT * FROM reading_sessions WHERE id=? AND user_id=?",
                        (sid, user["id"])).fetchone()
        if not s:
            raise HTTPException(404, "no such session")
        if body.get("delete"):
            con.execute("DELETE FROM reading_sessions WHERE id=?", (sid,))
            return {"ok": True, "deleted": True}
        started, ended = s["started_at"], s["ended_at"] or s["started_at"]
        if body.get("date"):
            nd = date_or_none(str(body["date"])[:10])
            started = nd + (started[10:] if len(started) > 10 else "T20:00:00")
            ended = nd + (ended[10:] if len(ended) > 10 else "T20:00:00")
        active = s["active_seconds"]
        if "minutes" in body:
            mins = max(0, int_or_400(body["minutes"] or 0, "minutes"))
            try:
                # a Folio session's time is its active time; its wall clock (with the
                # idle gaps) only stretches if the new figure no longer fits inside it
                if active is not None:
                    if mins * 60 != round(active / 60) * 60:
                        active = mins * 60
                    if datetime.fromisoformat(started) + timedelta(seconds=active) > datetime.fromisoformat(ended):
                        ended = (datetime.fromisoformat(started) + timedelta(seconds=active)).isoformat()
                else:
                    ended = (datetime.fromisoformat(started) + timedelta(minutes=mins)).isoformat()
            except (ValueError, TypeError):     # an old row's timestamps don't parse
                pass
        frm = int_or_400(body.get("from", s["start_pos"] or 0), "from")
        to = int_or_400(body.get("to", s["end_pos"] or 0), "to")
        sf, ef = s["start_fraction"], s["end_fraction"]
        if (frm, to) != (s["start_pos"] or 0, s["end_pos"] or 0):
            # positions edited by hand: Folio's fractions no longer describe the row
            b = con.execute("SELECT pages FROM books WHERE id=?", (s["item_id"],)).fetchone() \
                if s["kind"] == "book" else None
            pages = b["pages"] if b else None
            sf, ef = ((round(min(1, frm / pages), 5), round(min(1, to / pages), 5))
                      if pages else (None, None))
        con.execute("""UPDATE reading_sessions SET started_at=?, ended_at=?,
            start_pos=?, end_pos=?, active_seconds=?, start_fraction=?, end_fraction=?
            WHERE id=?""", (started, ended, frm, to, active, sf, ef, sid))
    return {"ok": True}


def _household_states(uid, kind, item_id):
    tbl, col = (f"{kind}_states", f"{kind}_id")
    with db() as con:
        rows = con.execute(f"""SELECT u.username, u.display_name, u.avatar, s.state, s.rating
            FROM {tbl} s JOIN users u ON u.id=s.user_id
            WHERE s.{col}=? AND s.user_id<>?""", (item_id, uid)).fetchall()
    return [dict(r) for r in rows]


def _mangadex_uuid(al_id, title, loose=False):
    """MangaDex's id for an AniList title, by the AniList link it keeps. `loose` also takes
    a title match: fine for showing chapter names, too weak to store or notify from."""
    r = _http.get("https://api.mangadex.org/manga", timeout=20, headers=OL_UA,
                  params={"title": _clean_title(title), "limit": 10})
    r.raise_for_status()
    cands = r.json().get("data") or []
    uuid = next((m["id"] for m in cands
                 if ((m["attributes"].get("links") or {}).get("al")) == str(al_id)), None)
    if not uuid and loose:
        uuid = next((m["id"] for m in cands if _title_matches(_clean_title(title),
                     ((m["attributes"].get("title") or {}).get("en") or ""))), None)
    return uuid


def mangadex_latest(al_id, title, uuid=None):
    """(uuid, newest chapter number, when it was published) — one cheap feed call,
    newest first. None when MangaDex can't be matched or doesn't answer."""
    try:
        uuid = uuid or _mangadex_uuid(al_id, title)
        if not uuid:
            return None
        f = _http.get(f"https://api.mangadex.org/manga/{uuid}/feed", timeout=20, headers=OL_UA,
                      params={"order[chapter]": "desc", "limit": 5, "translatedLanguage[]": "en"})
        f.raise_for_status()
        for c in f.json().get("data") or []:
            a = c["attributes"]
            try:
                n = int(float(a.get("chapter")))
            except (TypeError, ValueError):
                continue
            return uuid, n, (a.get("publishAt") or a.get("readableAt") or "")[:19] or None
        return uuid, None, None
    except (httpx.HTTPError, ValueError, KeyError):
        return None


MANGA_CHECK_HOURS = 12


def refresh_manga_releases():
    """Newest chapter for every releasing series someone is reading, a couple of times
    a day. When it moves, readers who've switched on 'new_chapter' hear about it."""
    stale = (datetime.now() - timedelta(hours=MANGA_CHECK_HOURS)).isoformat()
    with db() as con:
        rows = con.execute("""SELECT DISTINCT m.id, m.title, m.md_uuid, m.latest_ch FROM manga m
            JOIN manga_states s ON s.manga_id=m.id AND s.state IN ('reading','paused')
            WHERE UPPER(COALESCE(m.status,'')) NOT IN ('FINISHED','CANCELLED')
              AND (m.latest_checked IS NULL OR m.latest_checked < ?)""", (stale,)).fetchall()
    for m in rows:
        got = mangadex_latest(m["id"], m["title"] or "", m["md_uuid"])
        now = datetime.now().isoformat()
        with db() as con:
            if not got:
                con.execute("UPDATE manga SET latest_checked=? WHERE id=?", (now, m["id"]))
                continue
            uuid, n, at = got
            con.execute("""UPDATE manga SET md_uuid=?, latest_checked=?,
                latest_ch=COALESCE(?, latest_ch), latest_at=CASE WHEN ? > COALESCE(latest_ch,0)
                THEN COALESCE(?, ?) ELSE latest_at END WHERE id=?""",
                (uuid, now, n, n or 0, at, now, m["id"]))
            if n and m["latest_ch"] and n > m["latest_ch"]:
                for r in con.execute("""SELECT user_id, progress FROM manga_states
                        WHERE manga_id=? AND state='reading'""", (m["id"],)).fetchall():
                    behind = n - (r["progress"] or 0)
                    push_notif(con, r["user_id"], "new_chapter",
                               f"{m['title']} chapter {n} is out",
                               f"You're {behind} chapter{'s' if behind != 1 else ''} behind" if behind > 0 else "",
                               f"manga/{m['id']}", dedup=f"newch:{m['id']}:{n}")
        time.sleep(1.2)          # MangaDex asks for gentle clients


def mangadex_chlist(al_id, title, expect=None):
    """Chapter numbers + titles from MangaDex (matched by its AniList link, title
    fallback). Licensed series may be partially delisted there — rows without a
    known title render as 'Chapter N' client-side."""
    def fetch():
        try:
            uuid = _mangadex_uuid(al_id, title, loose=True)
            if not uuid:
                return []
            by_lang = {}          # lang -> {chapter n: title}

            def feed_pass(extra, cap):
                offset = 0
                while offset < cap:
                    f = _http.get(f"https://api.mangadex.org/manga/{uuid}/feed", timeout=25,
                                  headers=OL_UA, params={"order[chapter]": "asc", "limit": 500,
                                  "offset": offset, **extra})
                    f.raise_for_status()
                    data = f.json()
                    for c in data.get("data") or []:
                        a = c["attributes"]
                        try:
                            n = int(float(a.get("chapter")))
                        except (TypeError, ValueError):
                            continue
                        if n <= 0:
                            continue
                        lang = by_lang.setdefault(a.get("translatedLanguage") or "?", {})
                        if n not in lang or (not lang[n] and a.get("title")):
                            lang[n] = (a.get("title") or "").strip()[:80]
                    offset += 500
                    if offset >= (data.get("total") or 0):
                        break
                    time.sleep(0.25)
            feed_pass({"translatedLanguage[]": "en"}, 1500)
            # licensed series delist EN chapters — if EN coverage is thin vs the known
            # total, sweep all languages and merge with a consistent-language priority
            if len(by_lang.get("en") or {}) < max(5, (expect or 0) // 2):
                feed_pass({}, 2000)
            order = ["en"] + sorted((l for l in by_lang if l != "en"),
                                    key=lambda l: -len(by_lang[l]))
            merged = {}
            for lang in order:
                for n, t in by_lang.get(lang, {}).items():
                    if n not in merged:
                        merged[n] = t
                    elif not merged[n] and t:
                        merged[n] = t
            return [[n, merged[n]] for n in sorted(merged)]
        except (httpx.HTTPError, ValueError, KeyError):
            # remembered briefly: the page would otherwise wait out the same timeouts on every visit
            _read_cache[f"md:{al_id}"] = (time.time() + 600, [])
            return None
    return _cached_get(f"md:{al_id}", fetch) or []


def _ol_toc(olid):
    """Chapter list scraped from OL edition tables-of-contents — prefer an English
    edition's, else the longest one found. Empty list = no chapter data; None = Open
    Library didn't answer."""
    eds = openlibrary(f"/works/{olid}/editions.json", limit=30)
    if eds is None:
        return None
    best, best_eng = [], []
    for e in (eds or {}).get("entries", []):
        toc = [(t.get("title") or t.get("label") or "").strip()[:80]
               for t in (e.get("table_of_contents") or [])]
        toc = [t for t in toc if t]
        if len(toc) < 3:
            continue
        langs = [l.get("key", "") for l in (e.get("languages") or [])]
        if "/languages/eng" in langs:
            if len(toc) > len(best_eng):
                best_eng = toc
        elif len(toc) > len(best):
            best = toc
    return (best_eng or best)[:80]


_series_bg = threading.Lock()   # held while a sweep runs; the sweep releases it


def _backfill_series():
    """One-shot background sweep: resolve canonical series (OL work lookup) for every
    book still missing one. Runs off the request path so the shelf loads instantly."""
    try:
        with db() as con:
            todo = con.execute("SELECT id, olid, title FROM books WHERE series IS NULL AND olid IS NOT NULL").fetchall()
        for r in todo:
            work = openlibrary(f"/works/{r['olid']}.json")
            if work is None:
                return              # an outage isn't "no series": the rest wait for the next sweep
            sn = _series_name(work, r["title"], r["olid"])
            with db() as con:
                con.execute("UPDATE books SET series=? WHERE id=?", (sn or "", r["id"]))
            time.sleep(0.2)
    finally:
        _series_bg.release()


def _norm_series(s):
    """Strip volume/number decoration from a raw series string so all volumes of a
    series collapse to one label: 'Earthsea Cycle (4)' / 'Earthsea Cycle -- 6' → 'Earthsea Cycle'."""
    s = re.split(r"\s*(?:[-–—]{1,2}|,|;|:|#|\bBd\.?|\bBook\b|\bVol\.?|\bBand\b)\s*\d", s, maxsplit=1)[0]
    s = re.sub(r"\s*\(\s*\d+\s*\)\s*$", "", s)          # trailing "(6)"
    s = re.sub(r"\s*[·|/].*$", "", s)
    return re.sub(r"\s+", " ", s).strip(" .-–—")


def _editions_series(olid):
    """Most consistent series name across a work's editions (they carry series far
    more often than the work record). ASCII-only, seen on ≥2 editions, longest wins
    among ties — filters out one-off foreign-language series names."""
    eds = openlibrary(f"/works/{olid}/editions.json", limit=50)
    counts = {}
    for e in (eds or {}).get("entries", []):
        for raw in (e.get("series") or []):
            n = _norm_series(raw)
            if n and len(n) > 2 and n.isascii() and not re.search(r"[=]", n):
                counts[n] = counts.get(n, 0) + 1
    good = {n: c for n, c in counts.items() if c >= 2}
    if not good:
        return None
    return max(good, key=lambda n: (good[n], len(n)))


def _series_from_title(title):
    """'Leviathan Wakes (The Expanse, #1)' → 'The Expanse'; None without such a suffix."""
    m = re.search(r"\(([^,()#]+?),? *#?\d+\)\s*$", title or "")
    return m.group(1).strip() if m else None


def _series_name(w, title, olid=None):
    """Canonical series name for a work: OL work-level series record (shared across
    volumes) → '(Series, #N)' title suffix → most-common edition series name."""
    ser = w.get("series")
    if isinstance(ser, list) and ser:
        first = ser[0]
        if isinstance(first, str):         # older OL shape: ["The Expanse"]
            return _norm_series(first)
        key = (first.get("series") or {}).get("key") if isinstance(first, dict) else None
        if key:
            s = openlibrary(f"{key}.json")
            if s and s.get("name"):
                return s["name"].strip()
    suffix = _series_from_title(title)
    if suffix is not None:
        return suffix
    return _editions_series(olid or (w.get("key") or "").rsplit("/", 1)[-1])


def _ol_desc(olid):
    w = openlibrary(f"/works/{olid}.json") or {}
    desc = w.get("description")
    if isinstance(desc, dict):
        desc = desc.get("value")
    return (desc or "")[:1400], (w.get("subjects") or [])[:6], w


@app.get("/api/book/hc/{hc_id}")
def book_preview(hc_id: int, user=Depends(current_user)):
    """Search-result preview page for an untracked Hardcover book."""
    with db() as con:
        row = con.execute("SELECT id FROM books WHERE hardcover_id=?", (hc_id,)).fetchone()
    if row:
        return book_detail(row["id"], user)
    with hc_scope(budget=12) as hc:
        it = hc_book_by_id(hc_id)
    if not it and hc["failed"]:
        raise HTTPException(504, HC_DOWN)
    if not it:
        raise HTTPException(404, "unknown book")
    it["subjects"] = []
    return {"tracked": False, "kind": "book", "state": None, "sessions": [], "household": [],
            "item": it}


_toc_tried = {}


def _ol_chapters_for(b):
    """(chapter list, the book's details) from Open Library TOCs — kept solely because
    Hardcover has no chapter data. Matches the book by title to find an OL work, then
    scrapes. Looked up once and stored, "none" included, but only when Open Library
    answered: an outage is asked about again in ten minutes."""
    try:
        det = json.loads(b["details"] or "{}")
    except ValueError:
        det = {}
    if det.get("toc") and b["chapters"] is None:       # counted before, but never written down
        with db() as con:
            con.execute("UPDATE books SET chapters=? WHERE id=? AND chapters IS NULL", (len(det["toc"]), b["id"]))
    if "toc" in det or time.time() - _toc_tried.get(b["id"], 0) < 600:
        return det.get("toc") or [], det
    olid = b["olid"]
    try:
        if not olid:                      # Hardcover book — find an OL work by title+author
            doc = _ol_match(b["title"] or "", b["author"] or "")
            olid = doc["key"].rsplit("/", 1)[-1] if doc else None
        toc = _ol_toc(olid) if olid else []
    except httpx.HTTPError:
        toc = None
    if toc is None:
        _toc_tried[b["id"]] = time.time()
        return [], det
    det["toc"] = toc
    with db() as con:       # only these keys: a rematch may have changed the rest meanwhile
        con.execute("""UPDATE books SET details=json_set(COALESCE(details,'{}'),'$.toc',json(?),
            '$.olid_toc',?), chapters=COALESCE(?, chapters) WHERE id=?""",
            (json.dumps(toc), olid, len(toc) or None, b["id"]))
    return toc, det


@app.get("/api/book/{book_id}")
def book_detail(book_id: int, user=Depends(current_user)):
    uid = user["id"]
    with db() as con:
        b = con.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        if not b:
            raise HTTPException(404, "unknown book")
        st = con.execute("SELECT * FROM book_states WHERE user_id=? AND book_id=?",
                         (uid, book_id)).fetchone()
    # chapter TOC is the one thing Hardcover lacks — lazily pull it from OL and cache
    toc, det = _ol_chapters_for(b)
    item = {k: b[k] for k in b.keys() if k != "details"}
    item["community_rating"] = b["rating"]        # b.rating is the aggregate score
    item["hc_id"] = b["hardcover_id"]
    item.update(story_end_fields(b))
    item["chapters"] = item.get("chapters") or (len(toc) or None)
    item.update({"desc": det.get("desc") or "", "subjects": det.get("subjects") or [],
                 "toc": toc})
    summary = recent = None
    if st:
        with db() as con:
            rows = con.execute("""SELECT started_at, ended_at, active_seconds, source
                FROM reading_sessions WHERE user_id=? AND kind='book' AND item_id=?
                AND ended_at IS NOT NULL""", (uid, book_id)).fetchall()
            recent = recent_folio(con, uid, book_id)
        secs = [_ses_seconds(r) for r in rows]
        summary = {"minutes": round(sum(secs) / 60), "sessions": sum(1 for x in secs if x >= 180),
                   "folio": sum(1 for r in rows if r["source"] == "folio")}
    return {"tracked": bool(st), "kind": "book", "item": item,
            "state": dict(st) if st else None,
            "sessions": _sessions_for(uid, "book", book_id) if st else [],
            "household": _household_states(uid, "book", book_id),
            "reading": summary, "recent_folio": recent}


@app.get("/api/book/{book_id}/matches")
def book_matches(book_id: int, user=Depends(current_user)):
    """Candidate Hardcover records for a book already on the shelf — the list behind
    "wrong book?", for when automatic matching lands on a workbook or a boxed set."""
    with db() as con:
        b = con.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
    if not b:
        raise HTTPException(404, "unknown book")
    with hc_scope(budget=15) as hc:
        docs = hc_candidates(b["title"] or "", b["author"] or "")
    best = {}
    for d in docs:
        key = _book_key(d.get("title"))
        cur = best.get(key)
        if not cur or (d.get("users_count") or 0) > (cur.get("users_count") or 0):
            best[key] = d
    ranked = sorted(best.values(), key=lambda d: (
        not DERIVATIVE_RE.search(d.get("title") or ""),
        d.get("users_count") or 0), reverse=True)[:12]
    return {"current": b["hardcover_id"], "results": [_hc_row(d) for d in ranked],
            "unavailable": hc["failed"] and not ranked}


@app.post("/api/book/{book_id}/rematch")
def book_rematch(book_id: int, user=Depends(current_user), body=Depends(json_body)):
    """Re-point a shelf book at a different Hardcover record (or re-run the matcher),
    keeping the internal book id so states, sessions and reviews stay attached."""
    with db() as con:
        b = con.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        mine = con.execute("SELECT 1 FROM book_states WHERE user_id=? AND book_id=?",
                           (user["id"], book_id)).fetchone()
    if not b:
        raise HTTPException(404, "unknown book")
    if not mine:                 # the row is shared — only someone reading it may re-point it
        raise HTTPException(403, "that book isn't on your shelf")
    hc_id = int_or_400(body["hc_id"], "hc_id") if body.get("hc_id") else None
    with hc_scope(budget=15) as hc:
        if hc_id:
            it = hc_book_by_id(hc_id)
        else:
            doc = hc_best(b["title"] or "", b["author"] or "")
            it = _hc_row(doc) if doc else None
    if not it and hc["failed"]:
        raise HTTPException(504, HC_DOWN)
    if not it:
        raise HTTPException(404, "no Hardcover match")
    with db(write=True) as con:
        dup = con.execute("SELECT id, title FROM books WHERE hardcover_id=? AND id<>?",
                          (it["hc_id"], book_id)).fetchone()
        if dup:
            raise HTTPException(409, f"“{dup['title']}” is already that book")
        # the old TOC/chapter count belonged to the old match — let them re-resolve
        # keep the shelf's own title when it already names this book (nobody wants
        # "The Hobbit" relabelled "The Hobbit, or There and Back Again")
        title = b["title"] if _book_key(b["title"]) == _book_key(it["title"]) \
            else (it["title"] or b["title"])
        con.execute("""UPDATE books SET hardcover_id=?, title=?, author=?, series=?, series_pos=?,
            rating=?, slug=?, cover=COALESCE(?,cover), pages=COALESCE(?,pages),
            year=COALESCE(?,year), genres=COALESCE(?,genres), chapters=NULL,
            details=json_remove(json_set(COALESCE(details,'{}'),'$.desc',?),
                                '$.toc','$.olid_toc')
            WHERE id=?""",
            (it["hc_id"], title, it["author"] or b["author"],
             it["series"] or None, _num_or_none(it.get("series_pos")), it["rating"], it["slug"], it["cover"], it["pages"],
             it["year"], it["genres"] or None, it["desc"] or "", book_id))
        if it["pages"] and it["pages"] != b["pages"]:
            # a story end typed as a page belonged to the old edition's numbering (Folio's
            # fraction is of the file itself, so that one still holds)
            con.execute("UPDATE books SET end_page=NULL WHERE id=?", (book_id,))
        if it["pages"]:      # a 1,178-page omnibus → a 320-page novel: keep progress sane
            end = book_end(con.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone())
            con.execute("""UPDATE book_states
                SET progress = CASE WHEN state='finished' THEN ? ELSE MIN(progress,?) END
                WHERE book_id=?""", (end, it["pages"], book_id))
    return {"ok": True, "item": it}


@app.get("/api/manga/{manga_id}")
def manga_detail(manga_id: int, user=Depends(current_user)):
    uid = user["id"]
    with db() as con:
        m = con.execute("SELECT * FROM manga WHERE id=?", (manga_id,)).fetchone()
        st = con.execute("SELECT * FROM manga_states WHERE user_id=? AND manga_id=?",
                         (uid, manga_id)).fetchone() if m else None
    if m:
        try:
            det = json.loads(m["details"] or "{}")
        except ValueError:
            det = {}
        if st and not det.get("chlist"):   # lazy chapter-list fetch; retry while empty
            det["chlist"] = mangadex_chlist(manga_id, m["title"] or "", m["chapters"])
            new_total = max([n for n, _ in det["chlist"]], default=None)
            if det["chlist"]:
                with db() as con:
                    con.execute("""UPDATE manga SET details=json_set(COALESCE(details,'{}'),'$.chlist',json(?)),
                        chapters=COALESCE(chapters,?) WHERE id=?""",
                        (json.dumps(det["chlist"]), new_total, manga_id))
            if not m["chapters"] and new_total:
                m = dict(m); m["chapters"] = new_total
        item = {k: m[k] for k in m.keys() if k != "details"}
        item.update({"desc": det.get("desc") or "", "score": det.get("score"),
                     "genres": ",".join(det.get("genres") or []),
                     "chlist": det.get("chlist") or []})
    else:                                     # search-result preview, straight from AniList
        d = anilist("query($id:Int){Media(id:$id,type:MANGA){" + AL_MEDIA_FIELDS + "}}",
                    {"id": manga_id})
        md = (d or {}).get("Media")
        if not md:
            raise HTTPException(404, "not found")
        row = al_media_row(md)
        item = {**row, "genres": ",".join(row["genres"])}
    return {"tracked": bool(st), "kind": "manga", "item": item,
            "state": dict(st) if st else None,
            "sessions": _sessions_for(uid, "manga", manga_id) if st else [],
            "household": _household_states(uid, "manga", manga_id)}


# --- timed reading sessions: start now, end with where you got to -----------------

def _session_kind(kind):
    if kind not in ("book", "manga"):
        raise HTTPException(400, "bad kind")
    return ("book_states", "book_id") if kind == "book" else ("manga_states", "manga_id")


@app.post("/api/{kind}/{item_id}/restore")
def reading_restore(kind: str, item_id: int, user=Depends(current_user), body=Depends(json_body)):
    """Put a removed title back exactly as it was — the undo behind 'Removed Piranesi'."""
    tbl, col = _session_kind(kind)
    state = body.get("state")
    if state not in READING_STATES:
        raise HTTPException(400, "unknown reading state")
    cat = "books" if kind == "book" else "manga"
    with db() as con:
        if not con.execute(f"SELECT 1 FROM {cat} WHERE id=?", (item_id,)).fetchone():
            raise HTTPException(404, "unknown title")
        con.execute(f"""INSERT OR REPLACE INTO {tbl}(user_id,{col},state,progress,rating,
            started_at,finished_at,updated_at,mode) VALUES(?,?,?,?,?,?,?,?,?)""",
            (user["id"], item_id, state, max(0, int_or_400(body.get("progress") or 0, "progress")),
             rating_or_none(body.get("rating"), real=True),
             date_or_none(body.get("started_at"), "started_at"),
             date_or_none(body.get("finished_at"), "finished_at"),
             datetime.now().isoformat(), body.get("mode") if body.get("mode") in ("pages", "chapters", "pct") else None))
    return {"ok": True}


@app.post("/api/{kind}/{item_id}/session/start")
def session_start(kind: str, item_id: int, request: Request, user=Depends(current_user)):
    tbl, col = _session_kind(kind)
    uid, now = user["id"], datetime.now().isoformat()
    with db(write=True) as con:        # a double tap mustn't open two sessions
        cur = con.execute(f"SELECT * FROM {tbl} WHERE user_id=? AND {col}=?",
                          (uid, item_id)).fetchone()
        if not cur:
            raise HTTPException(404, "not tracked")
        live = con.execute("""SELECT * FROM reading_sessions WHERE user_id=? AND kind=?
            AND item_id=? AND ended_at IS NULL""", (uid, kind, item_id)).fetchone()
        if live:
            return {"ok": True, "session_id": live["id"], "started_at": live["started_at"]}
        if cur["state"] != "reading":
            con.execute(f"""UPDATE {tbl} SET state='reading',
                started_at=COALESCE(started_at,?), updated_at=? WHERE user_id=? AND {col}=?""",
                (now, now, uid, item_id))
        cur_pos = cur["progress"] or 0
        c = con.execute("""INSERT INTO reading_sessions(user_id,kind,item_id,started_at,start_pos,
            source) VALUES(?,?,?,?,?,?)""", (uid, kind, item_id, now, cur_pos, client_source(request)))
        return {"ok": True, "session_id": c.lastrowid, "started_at": now}


@app.post("/api/{kind}/{item_id}/session/end")
def session_end(kind: str, item_id: int, user=Depends(current_user), body=Depends(json_body)):
    tbl, col = _session_kind(kind)
    uid, now = user["id"], datetime.now().isoformat()
    with db(write=True) as con:
        live = con.execute("""SELECT * FROM reading_sessions WHERE user_id=? AND kind=?
            AND item_id=? AND ended_at IS NULL""", (uid, kind, item_id)).fetchone()
        if not live:
            raise HTTPException(404, "no live session")
        if body.get("discard"):
            con.execute("DELETE FROM reading_sessions WHERE id=?", (live["id"],))
            return {"ok": True, "discarded": True}
        pos = max(0, int_or_400(body.get("pos", live["start_pos"] or 0), "pos"))
        con.execute("UPDATE reading_sessions SET ended_at=?, end_pos=? WHERE id=?",
                    (now, pos, live["id"]))
        # bump shelf progress directly (the session row IS the history entry)
        con.execute(f"""UPDATE {tbl} SET progress=?, updated_at=? WHERE user_id=? AND {col}=?
            AND (progress IS NULL OR progress<?)""", (pos, now, uid, item_id, pos))
        # a session on something already marked finished can complete it (a manga series
        # read through to its final chapter) — idempotent, so nothing fires twice
        made = record_reading_milestones(con, uid, kind, item_id)
        return {"ok": True, "pos": pos,
                "celebrate": pending_celebrations(con, uid, made) if made else []}


@app.get("/api/reading/active")
def reading_active(user=Depends(current_user)):
    with db() as con:
        rows = con.execute("""SELECT rs.*, COALESCE(b.title, m.title) AS title,
            COALESCE(b.cover, m.cover) AS cover, b.pages, m.chapters,
            b.end_page, b.content_end,
            b.chapters AS book_chapters, COALESCE(bs.mode, ms2.mode) AS mode
            FROM reading_sessions rs
            LEFT JOIN books b ON rs.kind='book' AND b.id=rs.item_id
            LEFT JOIN manga m ON rs.kind='manga' AND m.id=rs.item_id
            LEFT JOIN book_states bs ON rs.kind='book' AND bs.book_id=rs.item_id AND bs.user_id=rs.user_id
            LEFT JOIN manga_states ms2 ON rs.kind='manga' AND ms2.manga_id=rs.item_id AND ms2.user_id=rs.user_id
            WHERE rs.user_id=? AND rs.ended_at IS NULL ORDER BY rs.started_at""",
            (user["id"],)).fetchall()
        recent = recent_folio(con, user["id"])
    out = []
    for r in rows:
        d = dict(r)
        for k in ("end_page", "content_end"):
            d.pop(k, None)
        if r["kind"] == "book":
            d.update(story_end_fields(r))
        out.append(d)
    return {"sessions": out, "recent_folio": recent}


@app.get("/api/reading/stats")
def reading_stats(user=Depends(current_user)):
    return compute_reading_stats(user["id"])


@app.get("/api/profile/{username}/reading/stats")
def reading_stats_public(username: str, user=Depends(current_user)):
    """A member's reading numbers for their profile — same audience as their watch
    stats, but only the shelves they keep (404 when they don't read in Marquee)."""
    with db() as con:
        u = resolve_member(con, username)
    kinds = reading_kinds(u)
    if not kinds:
        raise HTTPException(404, "no reading shelf")
    return compute_reading_stats(u["id"], kinds)


def compute_reading_stats(uid, kinds=("book", "manga")):
    """The in-depth numbers: totals / paces / streaks / clocks across timeframes,
    from the session log (timed sessions + zero-duration checkpoints). Kinds left
    out of `kinds` come back as None."""
    t = date.today()

    def crunch(kind, states_tbl, items_tbl, id_col, total_col):
        with db() as con:
            ses = con.execute("""SELECT item_id, started_at, ended_at, start_pos, end_pos,
                active_seconds, source FROM reading_sessions WHERE user_id=? AND kind=?
                AND ended_at IS NOT NULL ORDER BY item_id, started_at""", (uid, kind)).fetchall()
            st = con.execute(f"""SELECT s.*, i.title, {total_col} AS total
                FROM {states_tbl} s JOIN {items_tbl} i ON i.id=s.{id_col}
                WHERE s.user_id=?""", (uid,)).fetchall()
        daily, clock, wd = {}, [0.0] * 24, [0.0] * 7
        # days you actually opened the book (sessions + checkpoints). Levelled pages
        # (spread below) feed the charts, but a streak or a "biggest day" made of
        # imported books smeared across months was fiction — "best 41 days" with zero
        # sessions logged
        real = {}
        total_units = total_min = timed_units = 0
        timed = []

        def spread(units, first_day, last_day):
            """Distribute units evenly across [first_day, last_day] inclusive."""
            n = max(1, (last_day - first_day).days + 1)
            per = units / n
            for i in range(n):
                e = daily.setdefault((first_day + timedelta(days=i)).isoformat(),
                                     {"units": 0.0, "min": 0.0})
                e["units"] += per

        start_by_item = {r[id_col]: (r["started_at"] or "")[:10] for r in st}
        prev_by_item, sessioned = {}, set()
        for s in ses:
            sessioned.add(s["item_id"])
            delta = max(0, (s["end_pos"] or 0) - (s["start_pos"] or 0))
            day = s["started_at"][:10]
            try:
                d_obj = date.fromisoformat(day)
            except ValueError:
                continue
            m = _ses_seconds(s) / 60
            prev = prev_by_item.get(s["item_id"])
            if prev is None:
                sa = start_by_item.get(s["item_id"]) or ""
                try:
                    prev = date.fromisoformat(sa) if sa and sa < day else None
                except ValueError:
                    prev = None
            prev_by_item[s["item_id"]] = d_obj
            real[day] = real.get(day, 0) + delta
            total_units += delta; total_min += m
            daily.setdefault(day, {"units": 0.0, "min": 0.0})["min"] += m
            if m >= 3:                       # long enough to say something about pace and hours
                timed.append((m, delta)); timed_units += delta
                dt0 = datetime.fromisoformat(s["started_at"])
                clock[dt0.hour] += m; wd[dt0.weekday()] += m
            if delta and _is_checkin(s) and prev and (d_obj - prev).days > 1:
                # ad-hoc catch-up after a gap: level the pages across the gap days
                spread(delta, prev + timedelta(days=1), d_obj)
            else:
                daily[day]["units"] += delta
        # finished items with dates but no session log at all (imports + wizard):
        # level the whole book across started→finished so history feeds the charts
        for r in st:
            if r["state"] != "finished" or r[id_col] in sessioned or not r["total"]:
                continue
            sa, fa = (r["started_at"] or "")[:10], (r["finished_at"] or "")[:10]
            if not sa or not fa or sa > fa or sa == fa:
                continue
            try:
                spread(r["total"], date.fromisoformat(sa), date.fromisoformat(fa))
                total_units += r["total"]
            except ValueError:
                pass
        days_sorted = sorted(real)
        # streak: consecutive days (ending today or yesterday) with any real activity
        streak_cur = streak_max = 0
        run, prev = 0, None
        for dstr in days_sorted:
            dd = date.fromisoformat(dstr)
            run = run + 1 if prev and (dd - prev).days == 1 else 1
            streak_max = max(streak_max, run); prev = dd
        if days_sorted and (t - date.fromisoformat(days_sorted[-1])).days <= 1:
            streak_cur, i = 1, len(days_sorted) - 1
            while i > 0 and (date.fromisoformat(days_sorted[i]) - date.fromisoformat(days_sorted[i - 1])).days == 1:
                streak_cur += 1; i -= 1
        def units_since(days):
            lo = (t - timedelta(days=days)).isoformat()
            return round(sum(v["units"] for d, v in daily.items() if d >= lo))
        def min_since(days):
            lo = (t - timedelta(days=days)).isoformat()
            return sum(v["min"] for d, v in daily.items() if d >= lo)
        last30 = [( (t - timedelta(days=i)).isoformat(),
                    round(daily.get((t - timedelta(days=i)).isoformat(), {}).get("units", 0), 1))
                  for i in range(29, -1, -1)]
        monthly = {}
        for d0, v in daily.items():
            monthly[d0[:7]] = monthly.get(d0[:7], 0) + v["units"]
        monthly = {k: round(v) for k, v in monthly.items()}
        yearly = {}
        for d0, v in daily.items():
            yearly[d0[:4]] = yearly.get(d0[:4], 0) + v["units"]
        yearly = {k: round(v) for k, v in yearly.items()}
        fins = [r for r in st if r["state"] == "finished"]
        fin_year = sum(1 for r in fins if (r["finished_at"] or "").startswith(str(t.year)))
        fastest = longest = None
        for r in fins:
            if r["started_at"] and r["finished_at"] and r["finished_at"][:10] > r["started_at"][:10]:
                days = (date.fromisoformat(r["finished_at"][:10]) - date.fromisoformat(r["started_at"][:10])).days
                if not fastest or days < fastest["days"]:
                    fastest = {"title": r["title"], "days": days}
            if r["total"] and (not longest or r["total"] > longest["units"]):
                longest = {"title": r["title"], "units": r["total"]}
        big = max(((d0, daily[d0]) for d0 in real if d0 in daily),
                  key=lambda kv: kv[1]["units"], default=None)
        timed_min = sum(m for m, _ in timed)
        rating_hist = {}
        for r in st:
            if r["rating"]:
                rating_hist[r["rating"]] = rating_hist.get(r["rating"], 0) + 1
        return {
            "totals": {"week": units_since(7), "month": units_since(30), "year": units_since(365),
                       "all": round(total_units), "hours_all": round(total_min / 60, 1),
                       "hours_month": round(min_since(30) / 60, 1),
                       "sessions": len(ses), "timed_sessions": len(timed)},
            "pace": round(timed_units / (timed_min / 60), 1) if timed_min >= 15 else None,
            "avg_session_min": round(timed_min / len(timed)) if timed else None,
            "streak": {"current": streak_cur, "longest": streak_max},
            "daily30": last30,
            "monthly": sorted(monthly.items()),
            "yearly": sorted(yearly.items()),
            "clock": [round(x) for x in clock], "weekday": [round(x) for x in wd],
            "finished": {"all": len(fins), "year": fin_year},
            "reading_now": sum(1 for r in st if r["state"] == "reading"),
            "fastest": fastest, "longest": longest,
            "big_day": {"date": big[0], "units": round(big[1]["units"])} if big and round(big[1]["units"]) else None,
            "rating_hist": rating_hist,
        }

    with db() as con:
        goal = reading_goal(con, uid) if "book" in kinds else None
    return {"books": crunch("book", "book_states", "books", "book_id", book_end_sql("i"))
            if "book" in kinds else None,
            "manga": crunch("manga", "manga_states", "manga", "manga_id", "i.chapters")
            if "manga" in kinds else None,
            "goal": goal}


# --- yearly reading goal (opt-in: books per year) ----------------------------------

def reading_goal(con, uid, year=None):
    """Goal + progress for a year. `expected` is where an even pace would be today; the
    status is only ever encouraging — 'building' is the gentlest word for not-there-yet."""
    t = date.today()
    yr = year or t.year
    done = _books_finished_in(con, uid, yr)
    g = con.execute("SELECT books FROM reading_goals WHERE user_id=? AND year=?",
                    (uid, yr)).fetchone()
    target = g["books"] if g and g["books"] else None
    if not target:
        return {"year": yr, "target": None, "done": done}
    span = (date(yr + 1, 1, 1) - date(yr, 1, 1)).days
    elapsed = span if yr < t.year else 0 if yr > t.year else (t - date(yr, 1, 1)).days + 1
    expected = target * elapsed / span
    left = max(0, target - done)
    days_left = max(1, span - elapsed)
    status = ("reached" if done >= target else "ahead" if done >= expected + 1
              else "on_pace" if done >= int(expected) else "building")
    return {"year": yr, "target": target, "done": done, "left": left,
            "expected": round(expected, 1), "status": status,
            "per_month": round(left / (days_left / 30.44), 1) if left and yr == t.year else None}


@app.get("/api/reading/goal")
def get_reading_goal(user=Depends(current_user)):
    with db() as con:
        return reading_goal(con, user["id"])


@app.post("/api/reading/goal")
def set_reading_goal(user=Depends(current_user), body=Depends(json_body)):
    """{"books": n} sets this year's goal; 0 / null clears it."""
    raw = body.get("books")
    if raw in (None, "", 0, "0"):
        n = None
    else:
        try:
            n = int(raw)
        except (ValueError, TypeError):
            raise HTTPException(400, "books must be a whole number")
        if not 1 <= n <= 1000:
            raise HTTPException(400, "pick a goal between 1 and 1000 books")
    uid, yr = user["id"], date.today().year
    with db() as con:
        if n is None:
            con.execute("DELETE FROM reading_goals WHERE user_id=? AND year=?", (uid, yr))
        else:
            con.execute("""INSERT INTO reading_goals(user_id,year,books,updated_at) VALUES(?,?,?,?)
                ON CONFLICT(user_id,year) DO UPDATE SET books=excluded.books,
                  updated_at=excluded.updated_at""", (uid, yr, n, datetime.now().isoformat()))
            # a goal you've already passed isn't news — mark it met without the fanfare
            record_goal_milestone(con, uid, seen=True)
        return reading_goal(con, uid)


# ---------------------------------------------------------------- Folio (the e-reader)
# Folio is the household's own reader app on a Boox Palma. It pairs once with the
# ordinary pairing-code flow, then uploads finished reading sessions — sometimes days
# later, it's offline-first — to the account that owns its token. The wire format is
# fixed by docs/marquee-contract.md in the Folio repo: change both sides together.
# The integration is per account: everyone enables it and pairs their own reader.

FOLIO_BATCH_MAX = 200
FOLIO_RECENT_HOURS = 36          # "just read on Boox Palma" — how long that stays news


def _folio_err(status, msg):
    """The contract's error shape ({"error": …}), with `detail` alongside so Marquee's
    own clients, which read `detail`, still get the message. Returned rather than
    raised: the SPA fallback rewrites every raised /api 404 to "not found"."""
    return JSONResponse({"error": msg, "detail": msg}, status_code=status)


def _bearer_token(request):
    auth = request.headers.get("authorization") or ""
    return auth[7:].strip() if auth[:7].lower() == "bearer " else ""


def folio_prefs(con, uid):
    r = con.execute("SELECT enabled, auto_capture FROM folio_settings WHERE user_id=?",
                    (uid,)).fetchone()
    return {"enabled": bool(r and r["enabled"]),
            "auto_capture": bool(r["auto_capture"]) if r else True}


def folio_device_rows(con, uid):
    rows = con.execute("""SELECT d.*, s.token IS NOT NULL AS signed_in,
          (SELECT COUNT(*) FROM reading_sessions rs
            WHERE rs.user_id=d.user_id AND rs.device_id=d.id)
          + (SELECT COUNT(*) FROM folio_unmatched fu
            WHERE fu.user_id=d.user_id AND fu.device_id=d.id) AS synced
        FROM folio_devices d LEFT JOIN sessions s ON s.token=d.token
        WHERE d.user_id=? AND d.revoked_at IS NULL ORDER BY d.paired_at""", (uid,)).fetchall()
    return [{"id": r["id"], "name": r["name"], "platform": r["platform"],
             "app_version": r["app_version"], "paired_at": (r["paired_at"] or "")[:19] or None,
             "last_sync_at": (r["last_sync_at"] or "")[:19] or None, "sessions_synced": r["synced"],
             # signed out from the general Devices list: still listed, so it can be
             # unpaired properly or paired again
             "signed_in": bool(r["signed_in"])} for r in rows]


def folio_state(con, uid):
    return {**folio_prefs(con, uid), "devices": folio_device_rows(con, uid),
            # sittings that arrived but whose book isn't known yet (v1.1)
            "waiting": folio_waiting(con, uid)}


def _folio_device_for_token(con, uid, tok):
    if not tok:
        return None
    return con.execute("""SELECT * FROM folio_devices WHERE token=? AND user_id=?
        AND revoked_at IS NULL""", (tok, uid)).fetchone()


def _folio_register(con, uid, tok, name=None, platform=None, version=None):
    """Same token → same device, always. Names the session row too, so the general
    Devices list says "Boox Palma" rather than "Paired device"."""
    d = _folio_device_for_token(con, uid, tok)
    if d:
        con.execute("""UPDATE folio_devices SET name=COALESCE(?,name),
            platform=COALESCE(?,platform), app_version=COALESCE(?,app_version) WHERE id=?""",
            (name, platform, version, d["id"]))
        did = d["id"]
    else:
        s = con.execute("SELECT created_at FROM sessions WHERE token=?", (tok,)).fetchone()
        cur = con.execute("""INSERT INTO folio_devices(user_id,token,name,platform,app_version,
            paired_at) VALUES(?,?,?,?,?,?)""",
            (uid, tok, name or "Folio", platform, version,
             (s and s["created_at"]) or datetime.now().isoformat()))
        did = cur.lastrowid
    if name:
        con.execute("UPDATE sessions SET device_name=? WHERE token=?", (name, tok))
    return did


@app.get("/api/integrations/folio")
def folio_get(user=Depends(current_user)):
    with db() as con:
        return folio_state(con, user["id"])


@app.post("/api/integrations/folio")
def folio_set(user=Depends(current_user), body=Depends(json_body)):
    with db(write=True) as con:
        cur = folio_prefs(con, user["id"])
        en = bool(body["enabled"]) if "enabled" in body else cur["enabled"]
        ac = bool(body["auto_capture"]) if "auto_capture" in body else cur["auto_capture"]
        con.execute("""INSERT INTO folio_settings(user_id,enabled,auto_capture,updated_at)
            VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET enabled=excluded.enabled,
              auto_capture=excluded.auto_capture, updated_at=excluded.updated_at""",
            (user["id"], int(en), int(ac), datetime.now().isoformat()))
        return folio_state(con, user["id"])


@app.post("/api/integrations/folio/devices")
def folio_device_add(request: Request, user=Depends(current_user), body=Depends(json_body)):
    """Folio calls this once after pairing. Only a paired device's own Bearer token
    can register — a browser cookie registering itself would make "Unpair" sign the
    browser out."""
    tok = _bearer_token(request)
    if not tok:
        return _folio_err(400, "register with the device's own Bearer token")
    txt = lambda k, n: (str(body.get(k)).strip()[:n] or None) if body.get(k) is not None else None
    with db() as con:
        did = _folio_register(con, user["id"], tok, txt("name", 60), txt("platform", 20),
                              txt("app_version", 20))
    return {"device_id": did}


@app.delete("/api/integrations/folio/devices/{device_id}")
def folio_device_remove(device_id: int, user=Depends(current_user)):
    """Unpair: the device leaves the list and its session token stops working. The row
    itself is kept (marked revoked) so past sessions can still say which reader they
    came from."""
    with db() as con:
        d = con.execute("""SELECT * FROM folio_devices WHERE id=? AND user_id=?
            AND revoked_at IS NULL""", (device_id, user["id"])).fetchone()
        if not d:
            return _folio_err(404, "no such device")
        if d["token"]:
            con.execute("DELETE FROM sessions WHERE token=?", (d["token"],))
        con.execute("UPDATE folio_devices SET revoked_at=?, token=NULL WHERE id=?",
                    (datetime.now().isoformat(), device_id))
        return {"ok": True, **folio_state(con, user["id"])}


# --- book identity: a file on the reader → a book in the catalogue -----------------

# Other identifiers Folio reads from an EPUB's OPF. They're per-file or per-library
# ids, so they're only ever used to remember a mapping this user already has — never
# to search. Anything else Folio sends is ignored.
FOLIO_ID_SCHEMES = ("uuid", "calibre", "google", "amazon", "asin", "goodreads", "mobi-asin")
FOLIO_CHAPTERS_MAX = 400
FOLIO_HC_BUDGET = 15             # seconds of Hardcover a single request may spend
# Re-resolving a parked identity: 5 min, 30 min, 2 h, then every 12 h.
FOLIO_BACKOFF = (300, 1800, 7200, 43200)
FOLIO_HEAL_INTERVAL = 60         # background loop tick
FOLIO_HEAL_PER_TICK = 10         # identities re-asked of Hardcover per tick, at most


def _isbn(v):
    v = re.sub(r"[^0-9X]", "", str(v).upper())
    return v if len(v) in (10, 13) else None


def _folio_identity(raw):
    """A reader file's identity, tolerant of whatever shape arrives."""
    raw = raw if isinstance(raw, dict) else {}
    authors = raw.get("authors")
    if isinstance(authors, str):
        authors = [authors]
    if not isinstance(authors, list):
        authors = []
    authors = [str(a).strip()[:120] for a in authors if str(a or "").strip()][:5]
    isbns = raw.get("isbn")
    if isinstance(isbns, (str, int)):
        isbns = [isbns]
    if not isinstance(isbns, list):
        isbns = []
    ids = {}
    idents = raw.get("identifiers")
    if isinstance(idents, dict):
        for scheme, value in list(idents.items())[:30]:
            scheme = str(scheme or "").strip().lower()
            value = str(value or "").strip()[:120]
            if not scheme or not value:
                continue
            if scheme.startswith("isbn"):
                isbns.append(value)
            elif scheme in FOLIO_ID_SCHEMES:
                ids[scheme] = value
    cal = raw.get("calibre_id")
    if cal is None and ids.get("calibre", "").isdigit():
        cal = ids["calibre"]
    clean = [i for i in (_isbn(x) for x in isbns[:20]) if i]
    # 13-digit first, then sorted: the same book always yields the same first key
    clean = sorted(dict.fromkeys(clean), key=lambda i: (len(i) != 13, i))[:8]
    return {"title": str(raw.get("title") or "").strip()[:300], "authors": authors,
            "isbn": clean,
            "calibre_id": int(cal) if isinstance(cal, int) and not isinstance(cal, bool)
            or (isinstance(cal, str) and cal.isdigit()) else None,
            "ids": {k: v for k, v in ids.items() if k != "calibre"}}


def _folio_title_key(t):
    """Stricter than _book_key: a subtitle can be the whole difference between two
    books in a series ("Northline" vs "Northline: Undertow"), so only the noise is
    dropped — a trailing "(Series #2)" and a generic ": A Novel"."""
    t = re.sub(r"\s*\([^)]*\)\s*$", "", t or "")
    t = re.sub(r"\s*[:\-–—]\s*(a\s+)?(novel|memoir|thriller|novella)\s*$", "", t, flags=re.I)
    return _norm_txt(t)


def _folio_keys(ident):
    """(matched_by, key) pairs, strongest first. The first one is the identity's
    stable name: it groups parked sessions and keys their retry schedule."""
    keys = [("isbn", f"isbn:{i}") for i in ident.get("isbn") or []]
    if ident.get("calibre_id") is not None:
        keys.append(("calibre", f"calibre:{ident['calibre_id']}"))
    for scheme, value in sorted((ident.get("ids") or {}).items()):
        keys.append(("identifier", f"id:{scheme}:{value}"))
    if ident.get("title"):
        authors = ident.get("authors") or []
        surname = (_norm_txt(authors[0]).split() or [""])[-1] if authors else ""
        keys.append(("title", f"title:{_folio_title_key(ident['title'])}|{surname}"))
    return keys


def _folio_book_out(con, bid, matched_by):
    b = con.execute("SELECT id, title, author, cover, pages FROM books WHERE id=?", (bid,)).fetchone()
    return {"book_id": b["id"], "title": b["title"], "author": b["author"],
            "cover": b["cover"], "pages": b["pages"], "matched_by": matched_by}


def folio_resolve_local(con, uid, ident):
    """No network: this user's remembered mappings, then the household catalogue by
    title. Returns (book_id, matched_by) or (None, None)."""
    keys = _folio_keys(ident)
    for how, k in keys:
        r = con.execute("""SELECT m.book_id FROM book_identities m JOIN books b ON b.id=m.book_id
            WHERE m.user_id=? AND m.ident=?""", (uid, k)).fetchone()
        if r:
            return r["book_id"], how
    if ident.get("title"):
        want = _folio_title_key(ident["title"])
        author = (ident.get("authors") or [""])[0]
        hits = [r for r in con.execute("SELECT id, title, author FROM books")
                if _folio_title_key(r["title"]) == want and _author_overlap(r["author"], author)]
        if hits:
            shelf = {r["book_id"] for r in con.execute(
                "SELECT book_id FROM book_states WHERE user_id=?", (uid,))}
            return sorted(hits, key=lambda r: (r["id"] not in shelf, r["id"]))[0]["id"], "title"
    return None, None


def folio_resolve_remote(ident, budget=FOLIO_HC_BUDGET):
    """Hardcover by ISBN, then by title — the helpers /api/books/search and
    /api/books/add use. Returns (book_id, matched_by, status) where status is
    'ok', 'nomatch' (Hardcover answered: no such book) or 'unavailable' (it couldn't
    answer — down, slow, rate-limited, no token). Never raises."""
    try:
        with hc_scope(budget=budget, fast=True) as hc:
            doc = how = None
            for isbn in (ident.get("isbn") or [])[:2]:
                for h in hc_search_rows(isbn, 5):
                    d = h.get("document") or {}
                    if not d.get("id"):
                        continue
                    listed = [_isbn(x) for x in (d.get("isbns") or [])]
                    if isbn in listed or (not d.get("isbns") and ident.get("title")
                                          and _title_matches(_clean_title(ident["title"]), d.get("title") or "")):
                        doc, how = d, "isbn"
                        break
                if doc:
                    break
            if not doc and ident.get("title"):
                doc = hc_best(_clean_title(ident["title"]), (ident.get("authors") or [""])[0])
                how = "search" if doc else None
            if not doc:
                return None, None, ("unavailable" if hc["failed"] else "nomatch")
            item = hc_book_by_id(int(doc["id"])) or _hc_row(doc)
        with db() as con:
            existed = con.execute("SELECT 1 FROM books WHERE hardcover_id=?",
                                  (item["hc_id"],)).fetchone()
            bid = upsert_book(con, item)
        return bid, ("created" if how == "search" and not existed else how), "ok"
    except Exception:  # noqa: BLE001 — an outage must park, never 500
        log.exception("folio: Hardcover lookup failed")
        return None, None, "unavailable"


def folio_remember(con, uid, ident, bid, how):
    now = datetime.now().isoformat()
    for _, k in _folio_keys(ident):
        con.execute("""INSERT INTO book_identities(user_id,ident,book_id,matched_by,created_at)
            VALUES(?,?,?,?,?) ON CONFLICT(user_id,ident) DO UPDATE SET
              book_id=excluded.book_id, matched_by=excluded.matched_by""", (uid, k, bid, how, now))


def folio_is_ignored(con, uid, ident):
    keys = [k for _, k in _folio_keys(ident)]
    if not keys:
        return False
    return con.execute(f"""SELECT 1 FROM folio_identity_state WHERE user_id=? AND status='ignored'
        AND identity_key IN ({_ph(keys)}) LIMIT 1""", (uid, *keys)).fetchone() is not None


def _folio_due(con, uid, key):
    r = con.execute("""SELECT next_attempt_at FROM folio_identity_state WHERE user_id=?
        AND identity_key=? AND status='pending'""", (uid, key)).fetchone()
    return not r or not r["next_attempt_at"] or r["next_attempt_at"] <= datetime.now().isoformat()


def _folio_note_miss(con, uid, key, ident, status):
    """Schedule the next try. 'No match' climbs the backoff; an outage retries soon
    (it heals on its own) but never more often than the first step."""
    r = con.execute("""SELECT attempts FROM folio_identity_state WHERE user_id=?
        AND identity_key=?""", (uid, key)).fetchone()
    attempts = (r["attempts"] if r else 0) + 1
    step = FOLIO_BACKOFF[min(attempts, len(FOLIO_BACKOFF)) - 1] if status == "nomatch" \
        else FOLIO_BACKOFF[0]
    now = datetime.now()
    con.execute("""INSERT INTO folio_identity_state(user_id,identity_key,status,identity,attempts,
          next_attempt_at,last_error,updated_at) VALUES(?,?,'pending',?,?,?,?,?)
        ON CONFLICT(user_id,identity_key) DO UPDATE SET attempts=excluded.attempts,
          next_attempt_at=excluded.next_attempt_at, last_error=excluded.last_error,
          updated_at=excluded.updated_at
        WHERE folio_identity_state.status='pending'""",
        (uid, key, json.dumps(ident), attempts,
         (now + timedelta(seconds=step)).isoformat(timespec="seconds"),
         "no match" if status == "nomatch" else "unavailable", now.isoformat()))


def _folio_begin(con):
    """Each session is one IMMEDIATE transaction: the duplicate check and the writes
    happen under the write lock, so a retry racing the original can't double-insert,
    and a crash mid-batch leaves every session either fully applied or not at all."""
    con.execute("BEGIN IMMEDIATE")


def _folio_known(con, cid):
    """(table, user_id) if this client_id already arrived, as a session or parked."""
    r = con.execute("SELECT user_id FROM reading_sessions WHERE client_id=?", (cid,)).fetchone()
    if r:
        return "accepted", r["user_id"]
    r = con.execute("SELECT user_id FROM folio_unmatched WHERE client_id=?", (cid,)).fetchone()
    return ("parked", r["user_id"]) if r else (None, None)


@app.post("/api/reading/resolve")
def folio_resolve_ep(user=Depends(current_user), body=Depends(json_body)):
    """Map a reader file to a Marquee book, adding it to the catalogue if needed.
    Never touches the shelf — the first session does that."""
    ident = _folio_identity(body)
    return _folio_resolve_work(user["id"], ident)


def _folio_resolve_work(uid, ident):
    with db() as con:
        bid, how = folio_resolve_local(con, uid, ident)
        ignored = not bid and folio_is_ignored(con, uid, ident)
    status = "ok"
    if not bid and not ignored and _folio_keys(ident):
        bid, how, status = folio_resolve_remote(ident)
    if bid:
        with db() as con:
            folio_remember(con, uid, ident, bid, how)
        folio_heal_soon(uid)                 # this book may unlock parked sessions
        with db() as con:
            return _folio_book_out(con, bid, how)
    if ignored:
        return JSONResponse({"error": "no match", "detail": "ignored", "ignored": True}, 404)
    # 404 either way (Folio then sends sessions with the identity, and they park);
    # `retry` says whether that was a real "no" or Hardcover not answering.
    return JSONResponse({"error": "no match", "detail": "no match",
                         "retry": status == "unavailable"}, 404)


# --- the batch upload ---------------------------------------------------------------

def _folio_time(v, field):
    """Naive household-local, as the contract says. An offset or a Z is tolerated by
    converting into household time rather than storing UTC by mistake."""
    s = str(v or "").strip()
    if not s:
        raise ValueError(f"missing {field}")
    try:
        d = datetime.fromisoformat(s[:-1] + "+00:00" if s.endswith("Z") else s)
    except ValueError:
        raise ValueError(f"bad {field}")
    if d.tzinfo:
        d = d.astimezone().replace(tzinfo=None)
    return d.replace(microsecond=0)


def _frac(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if not math.isfinite(f) else round(min(1.0, max(0.0, f)), 5)


def _nonneg_int(v):
    try:
        return max(0, int(v)) if v is not None and not isinstance(v, bool) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _folio_parse(raw):
    """One uploaded session → a clean dict, or ValueError with the reason Folio gets.
    Unknown fields are ignored; malformed optional ones are dropped, not fatal."""
    started = _folio_time(raw.get("started_at"), "started_at")
    ended = _folio_time(raw.get("ended_at"), "ended_at")
    if ended < started:
        raise ValueError("ended_at is before started_at")
    if ended - started > timedelta(hours=24):
        raise ValueError("session longer than a day")
    if ended > datetime.now() + timedelta(hours=1):
        raise ValueError("ended_at is in the future")
    wall = int((ended - started).total_seconds())
    active = _nonneg_int(raw.get("active_seconds"))
    active = wall if active is None else min(active, wall)
    st, en = raw.get("start") or {}, raw.get("end") or {}
    st, en = (st if isinstance(st, dict) else {}), (en if isinstance(en, dict) else {})
    chapters = []
    chs = raw.get("chapters") if isinstance(raw.get("chapters"), list) else []
    for c in chs[:FOLIO_CHAPTERS_MAX]:          # truncated, never rejected
        if isinstance(c, dict) and str(c.get("title") or "").strip():
            ch = {"title": str(c["title"]).strip()[:120],
                  "seconds": _nonneg_int(c.get("seconds")) or 0,
                  "pages_turned": _nonneg_int(c.get("pages_turned")) or 0}
            sf, ef = _frac(c.get("start_fraction")), _frac(c.get("end_fraction"))
            if sf is not None and ef is not None:
                ch["start_fraction"], ch["end_fraction"] = sf, ef
            chapters.append(ch)
    meta = {k: v for k, v in (("start_chapter", str(st.get("chapter") or "").strip()[:120]),
                              ("end_chapter", str(en.get("chapter") or "").strip()[:120]),
                              ("chapters", chapters)) if v}
    bid = raw.get("book_id")
    return {"started": started.isoformat(), "ended": ended.isoformat(), "active": active,
            "start_f": _frac(st.get("fraction")), "end_f": _frac(en.get("fraction")),
            "pages_turned": _nonneg_int(raw.get("pages_turned")),
            "finished": raw.get("finished") is True, "meta": meta,
            "content_end": _frac(raw.get("content_end")),
            "book_id": bid if isinstance(bid, int) and not isinstance(bid, bool) else None,
            "book": _folio_identity(raw.get("book"))}


def _folio_apply(con, uid, device_id, client_id, bid, s):
    """Insert one session and move the shelf on. Returns milestone ids it earned.
    Runs inside the caller's transaction."""
    ce = s.get("content_end")
    if ce is not None and CONTENT_END_MIN <= ce < 1:
        # Folio read where the back matter starts off the epub: that's where the story
        # ends, for every number measured "through the book". The newest report wins
        # (a better detector, a re-downloaded file). A finish already logged on the old
        # end moves with it, so a re-read doesn't keep counting the index.
        old = con.execute("SELECT * FROM books WHERE id=?", (bid,)).fetchone()
        con.execute("UPDATE books SET content_end=? WHERE id=?", (ce, bid))
        if old:
            _move_finishes(con, old)
    b = con.execute("SELECT * FROM books WHERE id=?", (bid,)).fetchone()
    pages = b["pages"] if b else None
    end = book_end(b) if b else None
    pos = lambda f: round(f * pages) if pages and f is not None else None
    start_pos, end_pos = pos(s["start_f"]), pos(s["end_f"])
    if s["finished"] and end:
        end_pos = max(end_pos or 0, end)
    con.execute("""INSERT INTO reading_sessions(user_id,kind,item_id,started_at,ended_at,
        start_pos,end_pos,client_id,device_id,source,active_seconds,pages_turned,
        start_fraction,end_fraction,meta) VALUES(?,'book',?,?,?,?,?,?,?,'folio',?,?,?,?,?)""",
        (uid, bid, s["started"], s["ended"], start_pos, end_pos, client_id, device_id,
         s["active"], s["pages_turned"], s["start_f"], s["end_f"],
         json.dumps(s["meta"]) if s["meta"] else None))
    cur = con.execute("SELECT * FROM book_states WHERE user_id=? AND book_id=?",
                      (uid, bid)).fetchone()
    if not cur:
        state = "finished" if s["finished"] else "reading"
        con.execute("""INSERT INTO book_states(user_id,book_id,state,progress,started_at,
            finished_at,updated_at) VALUES(?,?,?,?,?,?,?)""",
            (uid, bid, state, end_pos or 0, s["started"],
             s["ended"] if s["finished"] else None, s["ended"]))
        return record_reading_milestones(con, uid, "book", bid, again=True) if s["finished"] else []
    state, finished_at = cur["state"], cur["finished_at"]
    progress = max(cur["progress"] or 0, end_pos or 0)        # forward only
    newer = s["ended"] > (cur["updated_at"] or "")
    finishing = s["finished"] and cur["state"] != "finished"
    if finishing:
        state, finished_at = "finished", s["ended"]
        progress = max(progress, end or 0)
    elif state == "want" or (state in ("paused", "dnf") and newer):
        state = "reading"                     # reading it again is picking it back up
    con.execute("""UPDATE book_states SET state=?, progress=?, finished_at=?,
        started_at=COALESCE(started_at, ?), updated_at=MAX(COALESCE(updated_at,''), ?)
        WHERE user_id=? AND book_id=?""",
        (state, progress, finished_at, s["started"], s["ended"], uid, bid))
    return record_reading_milestones(con, uid, "book", bid, again=True) if finishing else []


def folio_store(uid, device_id, cid, bid, s):
    """Apply one session atomically. 'accepted', or 'duplicate' if it got here first
    by another road (a parallel retry, a heal)."""
    with db() as con:
        _folio_begin(con)
        if _folio_known(con, cid)[0]:
            return "duplicate"
        try:
            _folio_apply(con, uid, device_id, cid, bid, s)
        except sqlite3.IntegrityError:
            con.rollback()
            return "duplicate"
        return "accepted"


def folio_park(uid, device_id, cid, s, raw):
    """Keep a session whose book can't be told yet. 'parked' or 'duplicate'."""
    keys = _folio_keys(s["book"])
    with db() as con:
        _folio_begin(con)
        if _folio_known(con, cid)[0]:
            return "duplicate"
        try:
            con.execute("""INSERT INTO folio_unmatched(user_id,device_id,client_id,identity_key,
                identity,session,started_at,active_seconds,created_at,attempts)
                VALUES(?,?,?,?,?,?,?,?,?,0)""",
                (uid, device_id, cid, keys[0][1], json.dumps(s["book"]), json.dumps(raw),
                 s["started"], s["active"], datetime.now().isoformat(timespec="seconds")))
        except sqlite3.IntegrityError:
            con.rollback()
            return "duplicate"
        return "parked"


def folio_import_parked(uid, key, bid):
    """Every parked session for one identity, through the same path as a fresh batch:
    oldest first, one transaction each, client_id still idempotent. Returns how many
    became sessions."""
    with db() as con:
        rows = con.execute("""SELECT id, client_id, device_id, session FROM folio_unmatched
            WHERE user_id=? AND identity_key=? ORDER BY started_at""", (uid, key)).fetchall()
    imported = 0
    for r in rows:
        try:
            s = _folio_parse(json.loads(r["session"]))
        except (ValueError, TypeError):
            s = None
        with db() as con:
            _folio_begin(con)
            gone = con.execute("SELECT 1 FROM folio_unmatched WHERE id=?", (r["id"],)).fetchone()
            if not gone:
                continue                       # another heal took it
            if s and not con.execute("SELECT 1 FROM reading_sessions WHERE client_id=?",
                                     (r["client_id"],)).fetchone():
                _folio_apply(con, uid, r["device_id"], r["client_id"], bid, s)
                imported += 1
            con.execute("DELETE FROM folio_unmatched WHERE id=?", (r["id"],))
    with db() as con:
        con.execute("""DELETE FROM folio_identity_state WHERE user_id=? AND identity_key=?
            AND status='pending'""", (uid, key))
    if imported:
        log.info("folio: imported %d parked session(s) for user %s (%s)", imported, uid, key)
    return imported


_folio_heal_locks = {}
_folio_heal_guard = threading.Lock()


def folio_heal(uid=None, remote=True, force_key=None, budget=FOLIO_HC_BUDGET, limit=None):
    """Re-resolve parked identities. Locally every time (a manual match or another
    session may have taught Marquee the book); of Hardcover only when an identity is
    due under its backoff (or `force_key` asks), within `budget` seconds."""
    with db() as con:
        q = "SELECT user_id, identity_key, MAX(identity) AS identity FROM folio_unmatched"
        args = []
        if uid is not None:
            q += " WHERE user_id=?"; args.append(uid)
        groups = con.execute(q + " GROUP BY user_id, identity_key ORDER BY MIN(created_at)",
                             args).fetchall()
    started, asked, healed = time.time(), 0, 0
    for g in groups:
        u, key = g["user_id"], g["identity_key"]
        with _folio_heal_guard:
            lock = _folio_heal_locks.setdefault((u, key), threading.Lock())
        if not lock.acquire(blocking=False):
            continue                           # someone's already on it
        try:
            with db() as con:
                variants = _folio_group_identities(con, u, key)
            if not variants:
                continue
            ident = variants[0]
            with db() as con:
                if folio_is_ignored(con, u, ident):
                    con.execute("DELETE FROM folio_unmatched WHERE user_id=? AND identity_key=?",
                                (u, key))
                    continue
                bid, how = folio_resolve_local(con, u, ident)
                due = force_key == key or _folio_due(con, u, key)
            status = "nomatch"
            if not bid and remote and due:
                left = budget - (time.time() - started)
                if left < 2 or (limit and asked >= limit):
                    continue
                asked += 1
                bid, how, status = folio_resolve_remote(ident, budget=left)
            if bid:
                with db() as con:
                    for variant in variants:
                        folio_remember(con, u, variant, bid, how)
                healed += folio_import_parked(u, key, bid)
            elif remote and due:
                with db() as con:
                    _folio_note_miss(con, u, key, ident, status)
                    con.execute("""UPDATE folio_unmatched SET attempts=attempts+1,
                        last_attempt_at=? WHERE user_id=? AND identity_key=?""",
                        (datetime.now().isoformat(timespec="seconds"), u, key))
        except Exception:  # noqa: BLE001 — one bad identity mustn't stop the others
            log.exception("folio: heal failed for %s", key)
        finally:
            lock.release()
    return healed


def folio_heal_soon(uid):
    """Kick a heal for one user off the request thread — a batch or resolve shouldn't
    wait on Hardcover for sessions it already has."""
    threading.Thread(target=folio_heal, kwargs={"uid": uid}, daemon=True).start()


def folio_heal_tick():
    """The background half of self-healing: parked identities are re-asked on their
    backoff schedule, so a Hardcover outage clears without anyone touching anything."""
    folio_heal(limit=FOLIO_HEAL_PER_TICK, budget=45)


@app.post("/api/reading/sessions/batch")
def folio_batch(request: Request, user=Depends(current_user), body=Depends(json_body)):
    """Folio's outbox, emptied. Every session ends up accepted, parked (book not
    known yet), ignored (the user said so), a duplicate, or rejected — with `retry`
    saying whether resending could ever help. Hardcover being down parks; it never
    rejects and never 500s."""
    sessions = body.get("sessions")
    if not isinstance(sessions, list):
        return _folio_err(400, "sessions must be a list")
    if len(sessions) > FOLIO_BATCH_MAX:
        return _folio_err(413, f"at most {FOLIO_BATCH_MAX} sessions per batch")
    tok = _bearer_token(request)
    # the work blocks (SQLite, maybe Hardcover): off the event loop, so one slow
    # batch can't stall every other request
    return _folio_batch_work(user["id"], tok, body, sessions)


def _folio_batch_work(uid, tok, body, sessions):
    with db() as con:
        if not folio_prefs(con, uid)["enabled"]:
            return _folio_err(403, "integration disabled")
        dev = _folio_device_for_token(con, uid, tok)
        if not dev and isinstance(body.get("device_id"), int):
            dev = con.execute("""SELECT * FROM folio_devices WHERE id=? AND user_id=?
                AND revoked_at IS NULL""", (body["device_id"], uid)).fetchone()
        # the server forgot the device (or Folio skipped registering): adopt the token
        device_id = dev["id"] if dev else (_folio_register(con, uid, tok) if tok else None)
    out = {"accepted": [], "parked": [], "ignored": [], "duplicates": [], "rejected": []}
    reject = lambda cid, msg, retry=False: out["rejected"].append(
        {"client_id": cid or None, "error": msg, "retry": retry})
    seen, todo = set(), []
    for raw in sessions:
        cid = str(raw.get("client_id") or "").strip()[:100] if isinstance(raw, dict) else ""
        if not cid:
            reject(None, "missing client_id")
            continue
        # a retry is a duplicate whatever it now says — checked before validation, so
        # an id that was accepted once can never also come back rejected
        if cid in seen:
            out["duplicates"].append(cid)
            continue
        seen.add(cid)
        with db() as con:
            where, owner = _folio_known(con, cid)
        if where:
            if owner == uid:
                out["duplicates"].append(cid)
            else:
                reject(cid, "client_id already used")
            continue
        try:
            s = _folio_parse(raw)
        except ValueError as e:
            reject(cid, str(e))
            continue
        if not s["book_id"] and not _folio_keys(s["book"]):
            reject(cid, "no book identity")
            continue
        todo.append((cid, s, raw))
    # one Hardcover answer per identity per batch, within one shared time budget
    answers, started = {}, time.time()
    # oldest first, so a finish uploaded alongside the sessions before it lands last
    for cid, s, raw in sorted(todo, key=lambda t: t[1]["started"]):
        try:
            bid = s["book_id"]
            if bid:
                with db() as con:
                    bid = bid if con.execute("SELECT 1 FROM books WHERE id=?", (bid,)).fetchone() else None
            if not bid:
                keys = _folio_keys(s["book"])
                if not keys:
                    reject(cid, "unknown book_id")
                    continue
                key = keys[0][1]
                with db() as con:
                    bid, how = folio_resolve_local(con, uid, s["book"])
                    if not bid and folio_is_ignored(con, uid, s["book"]):
                        out["ignored"].append(cid)
                        continue
                    due = _folio_due(con, uid, key)
                if not bid and key in answers:
                    bid = answers[key]
                elif not bid and due:
                    left = FOLIO_HC_BUDGET - (time.time() - started)
                    status = "unavailable"
                    if left >= 2:
                        bid, how, status = folio_resolve_remote(s["book"], budget=left)
                    answers[key] = bid
                    with db() as con:
                        if bid:
                            folio_remember(con, uid, s["book"], bid, how)
                        else:
                            _folio_note_miss(con, uid, key, s["book"], status)
            if bid:
                result = folio_store(uid, device_id, cid, bid, s)
                out["accepted" if result == "accepted" else "duplicates"].append(cid)
            else:
                result = folio_park(uid, device_id, cid, s, raw)
                out["parked" if result == "parked" else "duplicates"].append(cid)
        except Exception:  # noqa: BLE001 — a transient failure for this one session only
            log.exception("folio: session %s failed", cid)
            reject(cid, "server error, send again later", retry=True)
    with db() as con:
        if device_id:
            con.execute("UPDATE folio_devices SET last_sync_at=? WHERE id=?",
                        (datetime.now().replace(microsecond=0).isoformat(), device_id))
        pending = con.execute("SELECT 1 FROM folio_unmatched WHERE user_id=? LIMIT 1",
                              (uid,)).fetchone()
    if pending:
        folio_heal_soon(uid)
    return out


# --- Settings: books Folio is still waiting on ---------------------------------------

def folio_waiting(con, uid):
    rows = con.execute("""SELECT u.identity_key, MAX(u.identity) AS identity, COUNT(*) AS n,
          SUM(COALESCE(u.active_seconds,0)) AS secs, MIN(u.started_at) AS first_at,
          MAX(u.started_at) AS last_at, s.next_attempt_at, s.last_error, s.attempts
        FROM folio_unmatched u LEFT JOIN folio_identity_state s
          ON s.user_id=u.user_id AND s.identity_key=u.identity_key
        WHERE u.user_id=? GROUP BY u.identity_key ORDER BY MAX(u.started_at) DESC""",
        (uid,)).fetchall()
    out = []
    for r in rows:
        try:
            ident = json.loads(r["identity"] or "{}")
        except ValueError:
            ident = {}
        out.append({"key": r["identity_key"], "title": ident.get("title") or "Untitled",
                    "authors": ident.get("authors") or [], "isbn": (ident.get("isbn") or [None])[0],
                    "sittings": r["n"], "minutes": round((r["secs"] or 0) / 60),
                    "first_at": r["first_at"], "last_at": r["last_at"],
                    "next_attempt_at": r["next_attempt_at"],
                    # 'no match' | 'unavailable' | None (not asked yet)
                    "reason": r["last_error"], "attempts": r["attempts"] or 0})
    return out


def _folio_group_identities(con, uid, key):
    """Every distinct identity parked under one key — one file can arrive with an
    ISBN and a uuid once and with only a title the next time. Richest first."""
    out = []
    for r in con.execute("""SELECT DISTINCT identity FROM folio_unmatched
            WHERE user_id=? AND identity_key=?""", (uid, key)):
        try:
            out.append(json.loads(r["identity"]))
        except (TypeError, ValueError):
            pass
    return sorted(out, key=lambda i: -len(_folio_keys(i)))


def _folio_waiting_identity(con, uid, key):
    r = con.execute("""SELECT MAX(identity) AS identity, COUNT(*) AS n FROM folio_unmatched
        WHERE user_id=? AND identity_key=?""", (uid, key)).fetchone()
    if not r["n"]:
        return None
    try:
        return json.loads(r["identity"])
    except (TypeError, ValueError):
        return {}


@app.post("/api/integrations/folio/waiting/match")
def folio_waiting_match(user=Depends(current_user), body=Depends(json_body)):
    """Link a waiting identity to a book by hand — one already on the shelf
    (`book_id`) or a Hardcover search result (`hc_id`, as /api/books/add takes) —
    and import its parked sittings."""
    return _folio_match_work(user["id"], body)


def _folio_match_work(uid, body):
    key = str(body.get("key") or "")
    with db() as con:
        ident = _folio_waiting_identity(con, uid, key)
    if ident is None:
        return _folio_err(404, "nothing waiting for that book")
    bid = None
    if isinstance(body.get("book_id"), int):
        with db() as con:
            r = con.execute("SELECT id FROM books WHERE id=?", (body["book_id"],)).fetchone()
        bid = r["id"] if r else None
    elif body.get("hc_id"):
        item = _hc_item_or_scrubbed(body, budget=FOLIO_HC_BUDGET, fast=True)
        with db() as con:
            bid = upsert_book(con, item)
    if not bid:
        return _folio_err(400, "pick a book")
    with db() as con:
        for variant in _folio_group_identities(con, uid, key) or [ident]:
            folio_remember(con, uid, variant, bid, "manual")
    n = folio_import_parked(uid, key, bid)
    folio_heal(uid=uid, remote=False)          # the same book may unlock other groups
    with db() as con:
        b = con.execute("SELECT title FROM books WHERE id=?", (bid,)).fetchone()
        return {"ok": True, "imported": n, "book_id": bid, "title": b["title"] if b else None,
                **folio_state(con, uid)}


@app.post("/api/integrations/folio/waiting/ignore")
def folio_waiting_ignore(user=Depends(current_user), body=Depends(json_body)):
    """Not a book — a personal document. Drop what's parked for it and answer
    `ignored` for it from now on."""
    uid, key = user["id"], str(body.get("key") or "")
    with db() as con:
        ident = _folio_waiting_identity(con, uid, key)
        if ident is None:
            return _folio_err(404, "nothing waiting for that book")
        now = datetime.now().isoformat(timespec="seconds")
        keys = {k for v in _folio_group_identities(con, uid, key) for _, k in _folio_keys(v)}
        for k in keys or {key}:
            con.execute("""INSERT INTO folio_identity_state(user_id,identity_key,status,identity,
                  attempts,updated_at) VALUES(?,?,'ignored',?,0,?)
                ON CONFLICT(user_id,identity_key) DO UPDATE SET status='ignored',
                  next_attempt_at=NULL, updated_at=excluded.updated_at""",
                (uid, k, json.dumps(ident), now))
        n = con.execute("DELETE FROM folio_unmatched WHERE user_id=? AND identity_key=?",
                        (uid, key)).rowcount
        return {"ok": True, "dropped": n, **folio_state(con, uid)}


@app.post("/api/integrations/folio/waiting/retry")
def folio_waiting_retry(user=Depends(current_user), body=Depends(json_body)):
    """"Look again" — ask Hardcover about one waiting book now, backoff or not."""
    key = str(body.get("key") or "")
    n = folio_heal(user["id"], True, key)
    with db() as con:
        return {"ok": True, "imported": n, **folio_state(con, user["id"])}


# --- one book's reading, in depth (the per-book stats page) -------------------------

SOURCE_LABELS = {"folio": "Folio", "ios": "iPhone", "android": "Android", "web": "Web"}


def _wall_seconds(r):
    try:
        return max(0.0, (datetime.fromisoformat(r["ended_at"])
                         - datetime.fromisoformat(r["started_at"])).total_seconds())
    except (ValueError, TypeError):
        return 0


def _ses_seconds(r):
    """Reading time for one session row: Folio's active time when it sent one (idle
    gaps already taken out), otherwise the wall clock from start to end."""
    a = r["active_seconds"] if "active_seconds" in r.keys() else None
    return max(0, a) if a is not None else _wall_seconds(r)


def _ses_source(r):
    """(source, label) for a session — the reader it came from by name when we know it."""
    src = r["source"] if "source" in r.keys() else None
    if src == "folio":
        dev = r["device_name"] if "device_name" in r.keys() else None
        return "folio", dev or "Folio"
    return (src or "marquee"), SOURCE_LABELS.get(src, "Marquee")


def _ses_meta(r):
    try:
        return json.loads(r["meta"]) if "meta" in r.keys() and r["meta"] else {}
    except ValueError:
        return {}


def recent_folio(con, uid, book_id=None):
    """The newest Folio session within FOLIO_RECENT_HOURS — what lets a page say
    "read on Boox Palma 40 min ago" without the user opening anything."""
    cut = (datetime.now() - timedelta(hours=FOLIO_RECENT_HOURS)).isoformat()
    q = """SELECT rs.*, d.name AS device_name, b.title, b.cover, b.pages
        FROM reading_sessions rs LEFT JOIN folio_devices d ON d.id=rs.device_id
        JOIN books b ON b.id=rs.item_id
        WHERE rs.user_id=? AND rs.kind='book' AND rs.source='folio' AND rs.ended_at>=?"""
    args = [uid, cut]
    if book_id:
        q += " AND rs.item_id=?"; args.append(book_id)
    r = con.execute(q + " ORDER BY rs.ended_at DESC LIMIT 1", args).fetchone()
    if not r:
        return None
    meta = _ses_meta(r)
    return {"book_id": r["item_id"], "title": r["title"], "cover": r["cover"],
            "device": r["device_name"] or "Folio", "ended_at": r["ended_at"],
            "minutes": round(_ses_seconds(r) / 60),
            "pages": max(0, (r["end_pos"] or 0) - (r["start_pos"] or 0)) if r["end_pos"] is not None else None,
            "end_fraction": r["end_fraction"], "chapter": meta.get("end_chapter")}


@app.get("/api/book/{book_id}/stats")
def book_stats(book_id: int, user=Depends(current_user)):
    """Everything about how you've read one book: time, pace, a finish forecast, the
    session history (with where each came from), a day-by-day calendar and — when
    Folio sent chapter detail — pace per chapter."""
    uid = user["id"]
    with db() as con:
        b = con.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        if not b:
            raise HTTPException(404, "unknown book")
        st = con.execute("SELECT * FROM book_states WHERE user_id=? AND book_id=?",
                         (uid, book_id)).fetchone()
        rows = con.execute("""SELECT rs.*, d.name AS device_name FROM reading_sessions rs
            LEFT JOIN folio_devices d ON d.id=rs.device_id
            WHERE rs.user_id=? AND rs.kind='book' AND rs.item_id=?
            ORDER BY rs.started_at""", (uid, book_id)).fetchall()
        recent = recent_folio(con, uid, book_id)
        paced = add_reading_pace(con, uid, [{"id": book_id, "state": st["state"] if st else None,
                                              "pages": b["pages"], "story_end": book_end(b),
                                              "progress": st["progress"] if st else 0}],
                                 "book")[0]
    pages = b["pages"]
    end = book_end(b)                       # how far "through the book" is measured to
    end_frac = (end / pages if end and pages else
                (b["content_end"] if b["content_end"] else 1.0))
    sessions, days, clock = [], {}, [0.0] * 24
    chapters, sources = {}, {}
    tot_s = timed_s = timed_units = 0.0
    timed_frac = frac_s = 0.0
    units_all = 0
    live = None
    for r in rows:
        if not r["ended_at"]:
            live = {"session_id": r["id"], "started_at": r["started_at"], "from": r["start_pos"] or 0}
            continue
        secs = _ses_seconds(r)
        src, label = _ses_source(r)
        meta = _ses_meta(r)
        has_pos = r["end_pos"] is not None
        units = max(0, (r["end_pos"] or 0) - (r["start_pos"] or 0)) if has_pos else 0
        fgain = (max(0.0, r["end_fraction"] - r["start_fraction"])
                 if r["end_fraction"] is not None and r["start_fraction"] is not None
                 else (units / pages if pages else None))
        timed = secs >= 180
        tot_s += secs
        units_all += units
        day = (r["started_at"] or "")[:10]
        e = days.setdefault(day, {"date": day, "minutes": 0.0, "pages": 0.0, "sessions": 0})
        e["minutes"] += secs / 60; e["sessions"] += 1 if timed else 0
        if timed:
            timed_s += secs; timed_units += units
            if fgain is not None:
                timed_frac += fgain; frac_s += secs
            try:
                clock[datetime.fromisoformat(r["started_at"]).hour] += secs / 60
            except ValueError:
                pass
            so = sources.setdefault(label, {"source": src, "label": label, "sessions": 0, "minutes": 0.0})
            so["sessions"] += 1; so["minutes"] += secs / 60
        for c in meta.get("chapters") or []:
            ch = chapters.setdefault(c["title"], {"title": c["title"], "seconds": 0,
                                                  "pages_turned": 0, "sessions": 0,
                                                  "_fsecs": 0, "_fgain": 0.0})
            ch["seconds"] += c.get("seconds") or 0
            ch["pages_turned"] += c.get("pages_turned") or 0
            ch["sessions"] += 1
            # v1.1: where in the book this chapter's reading ran — printed-page pace
            if c.get("start_fraction") is not None and c.get("end_fraction") is not None:
                ch["_fsecs"] += c.get("seconds") or 0
                ch["_fgain"] += max(0.0, c["end_fraction"] - c["start_fraction"])
        sessions.append({
            "id": r["id"], "started_at": r["started_at"], "ended_at": r["ended_at"],
            "minutes": round(secs / 60), "seconds": round(secs),
            "wall_minutes": round(_wall_seconds(r) / 60),
            "from": r["start_pos"] or 0, "to": r["end_pos"] if has_pos else (r["start_pos"] or 0),
            "pages": units if has_pos else None,
            "start_fraction": r["start_fraction"], "end_fraction": r["end_fraction"],
            "pages_turned": r["pages_turned"], "source": src, "source_label": label,
            "checkpoint": not timed, "start_chapter": meta.get("start_chapter"),
            "end_chapter": meta.get("end_chapter"), "chapters": meta.get("chapters") or []})
    # Pages per calendar day: sittings on their day, check-ins levelled across the days
    # since the previous entry. Days that only carry levelled pages are marked estimated.
    daily, logged = _daily_progress(rows, st["started_at"] if st else None)
    for d, u in daily.items():
        e = days.setdefault(d.isoformat(), {"date": d.isoformat(), "minutes": 0.0, "pages": 0.0, "sessions": 0})
        e["pages"] += u
    for e in days.values():
        e["estimated"] = date.fromisoformat(e["date"]) not in logged
    sessions.reverse()                      # newest first, like the reading log
    progress = (st["progress"] or 0) if st else 0
    last_frac = next((s["end_fraction"] for s in sessions if s["end_fraction"] is not None), None)
    fraction = (min(1.0, progress / end) if end else
                (min(1.0, last_frac / end_frac) if last_frac is not None else None)) if st else None
    if st and st["state"] == "finished":
        fraction = 1.0
    pph = round(timed_units / (timed_s / 3600), 1) if pages and timed_s >= 900 and timed_units else None
    pct_ph = round(100 * timed_frac / (frac_s / 3600), 1) if frac_s >= 900 and timed_frac else None
    forecast = None
    if st and st["state"] == "reading":
        if paced.get("finish_days"):
            forecast = {"days": paced["finish_days"], "per_day": paced.get("pace"), "unit": "pages"}
        elif fraction is not None and fraction < 1 and not (end and paced.get("pace") is not None):
            # no page count: the same three-week window, in fractions of the book
            cut = (datetime.now() - timedelta(days=PACE_DAYS)).isoformat()
            recent_rows = [s for s in sessions if s["started_at"] >= cut
                           and s["start_fraction"] is not None and s["end_fraction"] is not None]
            gained = sum(max(0, s["end_fraction"] - s["start_fraction"]) for s in recent_rows)
            if gained > 0:
                span = max(1, (datetime.now() - datetime.fromisoformat(
                    min(s["started_at"] for s in recent_rows))).days + 1)
                per_day = gained / span
                left = max(1, round((1 - fraction) * end_frac / per_day))
                if left <= FORECAST_MAX_DAYS:
                    forecast = {"days": left, "per_day": _shown_pace(per_day * 100), "unit": "pct"}
        if forecast:
            forecast["date"] = (date.today() + timedelta(days=forecast["days"])).isoformat()
            left_h = None
            if pph and end:
                left_h = max(0, end - progress) / pph
            elif pct_ph and fraction is not None:
                left_h = (1 - fraction) * end_frac * 100 / pct_ph
            forecast["hours_left"] = round(left_h, 1) if left_h is not None else None
    timed_list = [s for s in sessions if not s["checkpoint"]]
    try:
        toc = (json.loads(b["details"] or "{}").get("toc")) or []
    except ValueError:
        toc = []
    ch_rows = []
    for c in chapters.values():
        fsecs, fgain = c.pop("_fsecs"), c.pop("_fgain")
        c["minutes"] = round(c["seconds"] / 60, 1)
        c["per_hour"], c["pace_unit"] = None, None
        if fsecs >= 60 and fgain > 0:
            # printed pages an hour when the book has a page count, else percent
            c["per_hour"] = round(fgain * (pages or 100) / (fsecs / 3600), 1)
            c["pace_unit"] = "pages" if pages else "pct"
        elif c["seconds"] >= 60 and c["pages_turned"]:
            c["per_hour"] = round(c["pages_turned"] / (c["seconds"] / 3600), 1)
            c["pace_unit"] = "screens"           # fallback: screens turned on the reader
        ch_rows.append(c)
    return {
        "book": {"id": b["id"], "title": b["title"], "author": b["author"], "cover": b["cover"],
                 "pages": pages, "chapters": b["chapters"],
                 "toc_count": len(toc), **story_end_fields(b)},
        "tracked": bool(st),
        "state": {"state": st["state"], "progress": progress, "mode": st["mode"],
                  "started_at": st["started_at"], "finished_at": st["finished_at"],
                  "fraction": round(fraction, 4) if fraction is not None else None} if st else None,
        "totals": {"minutes": round(tot_s / 60), "sessions": len(timed_list),
                   "checkpoints": len(sessions) - len(timed_list),
                   "days": len(logged),
                   "pages": units_all,
                   "avg_minutes": round(timed_s / 60 / len(timed_list)) if timed_list else None,
                   "longest_minutes": max((s["minutes"] for s in timed_list), default=None),
                   "first_at": rows[0]["started_at"] if rows else None,
                   "last_at": sessions[0]["ended_at"] if sessions else None},
        "pace": {"pages_per_hour": pph, "pct_per_hour": pct_ph,
                 "unit": "pages" if pph else ("pct" if pct_ph else None),
                 "per_day": paced.get("pace")},
        "forecast": forecast,
        "sessions": sessions,
        "days": sorted(({**d, "minutes": round(d["minutes"], 1), "pages": round(d["pages"])} for d in days.values()),
                       key=lambda d: d["date"]),
        "clock": [round(x) for x in clock],
        "chapters": ch_rows,
        "sources": sorted(({**v, "minutes": round(v["minutes"])} for v in sources.values()),
                          key=lambda v: -v["minutes"]),
        "live": live, "recent_folio": recent,
    }


# ---------------------------------------------------------------- search + add

def _tmdb_search(v):
    def fetch():
        d = tmdb("/search/multi", query=v)
        return None if d is None else (d.get("results") or [])
    return _search_cached(f"tmdb:{_skey(v)}", fetch) or []


def _screen_score(q, r):
    return _search_score(q, [r.get("title") or r.get("name"), r.get("original_title") or r.get("original_name")],
                         0.82 * _pop(r.get("vote_count"), 30000) + 0.25 * _pop(r.get("popularity"), 300),
                         (r.get("release_date") or r.get("first_air_date") or "")[:4])


@app.get("/api/search")
def search(q: str, user=Depends(current_user)):
    core, _ = _split_year(q)
    batches = _fanout(core, lambda v, loud: _tmdb_search(v))
    seen, scored, people = set(), [], []
    for bi, batch in enumerate(batches):
        for r in batch:
            mt = r.get("media_type")
            if mt == "person":
                people.append(r)
                continue
            if mt not in ("movie", "tv"):
                continue
            key = (mt, r["id"])
            if key in seen:
                continue
            seen.add(key)
            # a hit only a loosened query found is a weaker answer
            scored.append((_screen_score(q, r) - (120 if bi else 0), r))
    for p in people:
        # "Tom Hanks": a well-known person who matches the query brings their best-known
        # work, just under anything whose own title matched
        if _match_score(core, [p.get("name")]) < 560 or (p.get("popularity") or 0) < 3:
            continue
        for k in p.get("known_for") or []:
            key = (k.get("media_type"), k.get("id"))
            if key[0] in ("movie", "tv") and key not in seen:
                seen.add(key)
                scored.append((350 + 800 * _pop(k.get("vote_count"), 30000), k))
    scored.sort(key=lambda x: -x[0])
    uid = user["id"]
    out = []
    with db() as con:
        followed = {r["show_id"] for r in con.execute(
            "SELECT show_id FROM follows WHERE user_id=?", (uid,))}
        mstates = {r["movie_id"]: r["state"] for r in con.execute(
            "SELECT movie_id, state FROM movie_states WHERE user_id=?", (uid,))}
    for sc, r in scored[:24]:
        if r.get("media_type") == "tv":
            out.append({"type": "show", "id": r["id"], "title": r.get("name"),
                        "year": (r.get("first_air_date") or "")[:4], "poster": img(r.get("poster_path")),
                        "followed": r["id"] in followed, "rank": round(sc, 1)})
        else:
            out.append({"type": "movie", "id": r["id"], "title": r.get("title"),
                        "year": (r.get("release_date") or "")[:4], "poster": img(r.get("poster_path")),
                        "state": mstates.get(r["id"]), "rank": round(sc, 1)})
    return {"results": out}


@app.post("/api/add")
def add(user=Depends(current_user), body=Depends(json_body)):
    tmdb_id = int_or_400(body.get("id"), "id")
    if body.get("type") not in ("show", "movie"):
        raise HTTPException(400, "type must be show or movie")
    state = body.get("state") or "watchlist"
    if body["type"] == "movie" and state not in ("watched", "watchlist"):
        raise HTTPException(400, "state must be watched or watchlist")
    with db() as con:
        if body["type"] == "show":
            if not con.execute("SELECT 1 FROM shows WHERE id=?", (tmdb_id,)).fetchone():
                if not upsert_show(con, tmdb_id):
                    raise HTTPException(404, "show not found on TMDB")
            con.execute("INSERT OR IGNORE INTO follows(user_id,show_id,added_at) VALUES(?,?,?)",
                        (user["id"], tmdb_id, datetime.now().isoformat()))
        else:
            if not con.execute("SELECT 1 FROM movies WHERE id=?", (tmdb_id,)).fetchone():
                if not upsert_movie(con, tmdb_id):
                    raise HTTPException(404, "movie not found on TMDB")
            now = datetime.now().isoformat()
            con.execute("""INSERT INTO movie_states(user_id,movie_id,state,watched_at,added_at)
                VALUES(?,?,?,?,?) ON CONFLICT(user_id,movie_id) DO UPDATE SET state=excluded.state,
                watched_at=CASE WHEN movie_states.state='watched' AND excluded.state='watched'
                                THEN COALESCE(movie_states.watched_at, excluded.watched_at)
                                ELSE excluded.watched_at END""",
                (user["id"], tmdb_id, state, now if state == "watched" else None, now))
    return {"ok": True}


# ---------------------------------------------------------------- people

@app.get("/api/person/{person_id}")
def person_detail(person_id: int, user=Depends(current_user)):
    return _cached_get(f"person:{person_id}", lambda: fetch_person(person_id), ttl=86400)


def fetch_person(person_id):
    d = tmdb(f"/person/{person_id}", append_to_response="combined_credits")
    if not d:
        raise HTTPException(404, "person not found")
    seen = {}
    for c in (d.get("combined_credits") or {}).get("cast", []):
        mt = c.get("media_type")
        if mt not in ("movie", "tv"):
            continue
        key = (mt, c["id"])
        released = c.get("release_date") or c.get("first_air_date") or ""
        if key not in seen or (c.get("vote_count", 0) > seen[key]["_vc"]):
            seen[key] = {
                "type": "show" if mt == "tv" else "movie", "id": c["id"],
                "title": c.get("title") or c.get("name"),
                "year": released[:4], "poster": img(c.get("poster_path")),
                "character": c.get("character"), "vote": round(c.get("vote_average") or 0, 1),
                "_vc": c.get("vote_count", 0), "_date": released}
    # rank by how widely-seen the title is (vote count), so signature roles lead
    credits = sorted(seen.values(), key=lambda x: (-x["_vc"], x["_date"] or "0"))
    for c in credits:
        del c["_vc"], c["_date"]
    return {
        "id": d["id"], "name": d.get("name"),
        "bio": d.get("biography"), "birthday": d.get("birthday"),
        "deathday": d.get("deathday"), "place": d.get("place_of_birth"),
        "known_for": d.get("known_for_department"),
        "img": img(d.get("profile_path"), "w342"),
        "imdb_id": d.get("imdb_id"),
        "credits": credits,
    }


# ---------------------------------------------------------------- discover

@app.get("/api/discover")
def discover(user=Depends(current_user)):
    return build_discover(user["id"])


def build_discover(uid):
    with db() as con:
        followed = {r["show_id"] for r in con.execute(
            "SELECT show_id FROM follows WHERE user_id=?", (uid,))}
        have_movies = {r["movie_id"] for r in con.execute(
            "SELECT movie_id FROM movie_states WHERE user_id=?", (uid,))}
        recent = con.execute("""SELECT s.id, s.title FROM watches w JOIN shows s ON s.id=w.show_id
            WHERE w.user_id=? ORDER BY w.watched_at DESC LIMIT 1""", (uid,)).fetchone()
        top = con.execute("""SELECT s.id, s.title, COUNT(*) c FROM watches w
            JOIN shows s ON s.id=w.show_id WHERE w.user_id=? GROUP BY s.id
            ORDER BY c DESC LIMIT 2""", (uid,)).fetchall()
    seeds = []
    if recent:
        seeds.append(dict(recent))
    for t in top:
        if not any(s["id"] == t["id"] for s in seeds):
            seeds.append({"id": t["id"], "title": t["title"]})
    seeds = seeds[:2]

    def tv_items(res):
        return [{"type": "show", "id": r["id"], "title": r.get("name"),
                 "year": (r.get("first_air_date") or "")[:4],
                 "poster": img(r.get("poster_path")), "vote": round(r.get("vote_average") or 0, 1)}
                for r in (res or {}).get("results", []) if r["id"] not in followed][:14]

    def movie_items(res):
        return [{"type": "movie", "id": r["id"], "title": r.get("title"),
                 "year": (r.get("release_date") or "")[:4],
                 "poster": img(r.get("poster_path")), "vote": round(r.get("vote_average") or 0, 1)}
                for r in (res or {}).get("results", []) if r["id"] not in have_movies][:14]

    # TMDB's answers are the same for everyone and cached; what each member already has is
    # taken out afterwards, so something just added stops being suggested straight away
    rails = [("Trending shows this week", tv_items, "/trending/tv/week", {})]
    rails += [(f"Because you watched {s['title']}", tv_items, f"/tv/{s['id']}/recommendations", {}) for s in seeds]
    rails += [("Popular right now", movie_items, "/movie/popular", {}),
              ("Trending movies", movie_items, "/trending/movie/week", {}),
              # vote_count threshold keeps these to recognizable, widely-rated titles
              ("Acclaimed television", tv_items, "/discover/tv",
               {"sort_by": "vote_average.desc", "vote_count.gte": 800, "without_genres": "10767,10763"}),
              ("Critically adored movies", movie_items, "/discover/movie",
               {"sort_by": "vote_average.desc", "vote_count.gte": 4000})]
    down = []

    def ask(rail):
        _, _, path, params = rail
        try:
            return _cached_get(f"disc:{path}", lambda: tmdb(path, **params))
        except httpx.HTTPError as e:
            down.append(e)
            return None
    sections = [{"title": title, "items": items(res)}
                for (title, items, _, _), res in zip(rails, _parallel(ask, rails))]
    sections = [s for s in sections if s["items"]]
    if down and not sections:
        raise down[0]
    return {"sections": sections}


# ---------------------------------------------------------------- stats

# A watched_at shared by this many episodes is a batch mark (TV Time import /
# "mark whole season"), not real-time viewing — exclude it from binge/biggest-day
# stats so an import doesn't masquerade as a 1,300-episode "day".
BULK_MARK = 5
# binds the user id, then BULK_MARK
NOT_BULK = "watched_at NOT IN (SELECT watched_at FROM watches WHERE user_id=? GROUP BY watched_at HAVING COUNT(*)>=?)"


def top_genres(con, uid, limit, lo=None, hi=None):
    """The genres of the episodes watched, most watched first, over all time or between
    two timestamps."""
    when, args = (" AND w.watched_at>=? AND w.watched_at<=?", (uid, lo, hi)) if lo else ("", (uid,))
    rows = con.execute(f"""SELECT s.genres FROM watches w JOIN shows s ON s.id=w.show_id
        WHERE w.user_id=? AND s.genres!=''{when}""", args)
    counts = Counter(g for r in rows for g in r["genres"].split(","))
    return [{"name": k, "count": v} for k, v in counts.most_common(limit)]


def longest_run(days):
    """The longest run of consecutive days in an ordered list of dates, as (length,
    first day, last day). The earliest run wins a tie."""
    best, run, prev = (0, None, None), 0, None
    for d in days:
        run = run + 1 if prev and (d - prev).days == 1 else 1
        if run > best[0]:
            best = (run, d - timedelta(days=run - 1), d)
        prev = d
    return best


def biggest_binge(con, uid, lo=None, hi=None):
    """Biggest genuine single-day binge (date, episode count, top show), ignoring
    bulk import/season-mark timestamps. Returns None if there's no real viewing."""
    where, args = "w.user_id=?", [uid]
    if lo:
        where += " AND w.watched_at>=?"; args.append(lo)
    if hi:
        where += " AND w.watched_at<=?"; args.append(hi)
    row = con.execute(
        f"""SELECT substr(w.watched_at,1,10) d, COUNT(*) c FROM watches w
            WHERE {where} AND {NOT_BULK} GROUP BY d ORDER BY c DESC LIMIT 1""",
        (*args, uid, BULK_MARK)).fetchone()
    if not row:
        return None
    top = con.execute(
        f"""SELECT s.title FROM watches w JOIN shows s ON s.id=w.show_id
            WHERE w.user_id=? AND substr(w.watched_at,1,10)=? AND {NOT_BULK}
            GROUP BY s.id ORDER BY COUNT(*) DESC LIMIT 1""",
        (uid, row["d"], uid, BULK_MARK)).fetchone()
    return {"date": row["d"], "count": row["c"], "top": top["title"] if top else None}


def _heat_by_year(rows):
    """Fold the (year, dow, hour, count) rows into {'all': [[dow,hour,count]…],
    '<year>': [...], …} — the all-time grid plus one grid per year, for the
    watch-clock year selector."""
    years, allc = {}, {}
    for r in rows:
        key = (int(r["d"]), int(r["h"]))
        years.setdefault(r["y"], {})
        years[r["y"]][key] = years[r["y"]].get(key, 0) + r["c"]
        allc[key] = allc.get(key, 0) + r["c"]
    flat = lambda m: [[d, h, c] for (d, h), c in m.items()]
    out = {y: flat(m) for y, m in years.items()}
    out["all"] = flat(allc)
    return out


def compute_stats(uid):
    with db() as con:
        eps_total = con.execute("SELECT COUNT(*) c FROM watches WHERE user_id=?", (uid,)).fetchone()["c"]
        tv, mov = watch_totals(con, uid)
        shows_n = con.execute("SELECT COUNT(*) c FROM follows WHERE user_id=?", (uid,)).fetchone()["c"]
        monthly = con.execute("""
          SELECT substr(watched_at,1,7) ym, COUNT(*) c FROM watches WHERE user_id=?
            AND watched_at >= date('now','localtime','start of month','-23 months') GROUP BY ym
          UNION ALL
          SELECT substr(watched_at,1,7) ym, COUNT(*) c FROM movie_states WHERE user_id=?
            AND state='watched' AND watched_at IS NOT NULL
            AND watched_at >= date('now','localtime','start of month','-23 months') GROUP BY ym""",
          (uid, uid)).fetchall()
        agg = {}
        for r in monthly:
            if r["ym"]:
                agg[r["ym"]] = agg.get(r["ym"], 0) + r["c"]
        top = con.execute("""SELECT s.title, s.poster, COUNT(*) eps,
              SUM(COALESCE(e.runtime, s.avg_runtime, 30)) mins
            FROM watches w JOIN shows s ON s.id=w.show_id
            LEFT JOIN episodes e ON e.show_id=w.show_id AND e.season=w.season AND e.number=w.number
            WHERE w.user_id=? GROUP BY s.id ORDER BY mins DESC LIMIT 10""", (uid,)).fetchall()
        genres = top_genres(con, uid, 8)
        yr = date.today().year
        this_year = con.execute("""SELECT COUNT(*) c FROM watches WHERE user_id=?
            AND watched_at>=?""", (uid, f"{yr}-01-01")).fetchone()["c"]
        movies_this_year = con.execute("""SELECT COUNT(*) c FROM movie_states WHERE user_id=?
            AND state='watched' AND watched_at>=?""", (uid, f"{yr}-01-01")).fetchone()["c"]
        top_this_year = con.execute("""SELECT s.title, COUNT(*) eps,
              SUM(COALESCE(e.runtime, s.avg_runtime, 30)) mins
            FROM watches w JOIN shows s ON s.id=w.show_id
            LEFT JOIN episodes e ON e.show_id=w.show_id AND e.season=w.season AND e.number=w.number
            WHERE w.user_id=? AND w.watched_at>=? GROUP BY s.id
            ORDER BY mins DESC LIMIT 5""", (uid, f"{yr}-01-01")).fetchall()

        # streaks + records from distinct watch dates
        dates = [r["d"] for r in con.execute("""
            SELECT DISTINCT substr(watched_at,1,10) d FROM watches WHERE user_id=?
            UNION SELECT DISTINCT substr(watched_at,1,10) FROM movie_states
              WHERE user_id=? AND state='watched' AND watched_at IS NOT NULL
            ORDER BY d""", (uid, uid)) if r["d"]]
        longest, _, longest_end = longest_run([date.fromisoformat(d) for d in dates])
        current_streak = 0
        if dates:
            t = date.today()
            ds = set(dates)
            probe = t if t.isoformat() in ds else t - timedelta(days=1)
            while probe.isoformat() in ds:
                current_streak += 1
                probe -= timedelta(days=1)
        big_day = biggest_binge(con, uid)
        first = con.execute("""SELECT w.watched_at, s.title FROM watches w JOIN shows s ON s.id=w.show_id
            WHERE w.user_id=? ORDER BY w.watched_at LIMIT 1""", (uid,)).fetchone()

        yearly = con.execute("""SELECT substr(watched_at,1,4) y, COUNT(*) c FROM watches
            WHERE user_id=? GROUP BY y ORDER BY y""", (uid,)).fetchall()
        heat = con.execute("""SELECT strftime('%Y', watched_at) y,
              strftime('%w', watched_at) d,
              strftime('%H', watched_at) h, COUNT(*) c
            FROM watches WHERE user_id=? GROUP BY y, d, h""", (uid,)).fetchall()

        # completion buckets over followed shows
        comp = {"finished": 0, "in_progress": 0, "up_to_date": 0, "dropped": 0, "not_started": 0}
        for r in con.execute(f"""
            SELECT f.archived, s.status,
              (SELECT COUNT(*) FROM episodes e WHERE e.show_id=s.id AND e.season>0
                 AND e.air_date IS NOT NULL AND e.air_date<=date('now','localtime')) aired,
              (SELECT COUNT(*) FROM watches w WHERE w.user_id=f.user_id AND w.show_id=s.id
                 AND w.season>0) watched,
              {aired_watched("f.user_id", "s.id")} watched_aired
            FROM follows f JOIN shows s ON s.id=f.show_id WHERE f.user_id=?""", (today(), uid)):
            if r["archived"]:
                comp["dropped"] += 1
            elif r["watched"] == 0:
                comp["not_started"] += 1
            elif r["watched_aired"] >= r["aired"]:
                comp["finished" if r["status"] in ("Ended", "Canceled") else "up_to_date"] += 1
            else:
                comp["in_progress"] += 1

        decades = con.execute("""SELECT (m.year/10)*10 dec, COUNT(*) c FROM movie_states ms
            JOIN movies m ON m.id=ms.movie_id WHERE ms.user_id=? AND ms.state='watched'
            AND m.year IS NOT NULL GROUP BY dec ORDER BY dec""", (uid,)).fetchall()
        rating_hist = con.execute("""SELECT rating r, COUNT(*) c FROM (
            SELECT rating FROM movie_states WHERE user_id=? AND rating IS NOT NULL
            UNION ALL SELECT rating FROM follows WHERE user_id=? AND rating IS NOT NULL)
            GROUP BY rating ORDER BY rating""", (uid, uid)).fetchall()
        top_rated = con.execute("""SELECT title, rating FROM (
            SELECT m.title, ms.rating FROM movie_states ms JOIN movies m ON m.id=ms.movie_id
              WHERE ms.user_id=? AND ms.rating IS NOT NULL
            UNION ALL SELECT s.title, f.rating FROM follows f JOIN shows s ON s.id=f.show_id
              WHERE f.user_id=? AND f.rating IS NOT NULL)
            ORDER BY rating DESC, title LIMIT 8""", (uid, uid)).fetchall()

    days_active = max((date.today() - date.fromisoformat(dates[0])).days, 1) if dates else 1
    heat_years = _heat_by_year(heat)
    return {
        "episodes": eps_total, "tv_minutes": tv["m"], "movies": mov["c"],
        "movie_minutes": mov["m"], "shows": shows_n,
        "this_year": {"episodes": this_year, "movies": movies_this_year,
                      "top": [dict(r) for r in top_this_year]},
        "monthly": [{"ym": k, "count": v} for k, v in sorted(agg.items())],
        "yearly": [{"y": r["y"], "c": r["c"]} for r in yearly if r["y"]],
        "top_shows": [dict(r) for r in top],
        "genres": genres,
        "heatmap": heat_years.get("all", []),
        "heat_years": heat_years,
        "streak": {"current": current_streak, "longest": longest,
                   "longest_end": longest_end.isoformat() if longest_end else None},
        "big_day": big_day,
        "first_watch": dict(first) if first else None,
        "per_day": round((eps_total + mov["c"]) / days_active, 2),
        "completion": comp,
        "movie_decades": [{"dec": r["dec"], "c": r["c"]} for r in decades],
        "rating_hist": {r["r"]: r["c"] for r in rating_hist},
        "top_rated": [dict(r) for r in top_rated],
    }


@app.get("/api/stats")
def stats(user=Depends(current_user)):
    return compute_stats(user["id"])


@app.get("/api/profile/{username}/stats")
def stats_public(username: str, user=Depends(current_user)):
    with db() as con:
        u = resolve_member(con, username)
    return compute_stats(u["id"])


# ------------------------------------------------- advanced stats (Trakt-VIP parity)

COUNTRY_NAMES = {
    "US": "United States", "GB": "United Kingdom", "CA": "Canada", "JP": "Japan",
    "KR": "South Korea", "FR": "France", "DE": "Germany", "ES": "Spain", "IT": "Italy",
    "AU": "Australia", "NZ": "New Zealand", "IN": "India", "CN": "China", "TW": "Taiwan",
    "HK": "Hong Kong", "BR": "Brazil", "MX": "Mexico", "AR": "Argentina", "SE": "Sweden",
    "NO": "Norway", "DK": "Denmark", "FI": "Finland", "IS": "Iceland", "NL": "Netherlands",
    "BE": "Belgium", "IE": "Ireland", "RU": "Russia", "PL": "Poland", "TR": "Turkey",
    "IL": "Israel", "ZA": "South Africa", "TH": "Thailand", "PH": "Philippines",
    "ID": "Indonesia", "SG": "Singapore", "MY": "Malaysia", "VN": "Vietnam", "PT": "Portugal",
    "GR": "Greece", "AT": "Austria", "CH": "Switzerland", "CZ": "Czechia", "HU": "Hungary",
    "CO": "Colombia", "CL": "Chile", "UA": "Ukraine", "AE": "UAE", "SA": "Saudi Arabia",
    "EG": "Egypt", "NG": "Nigeria", "RO": "Romania", "LU": "Luxembourg",
}


def compute_advanced(con, uid, backfill=False):
    show_eps = {r["show_id"]: r["c"] for r in con.execute(
        "SELECT show_id, COUNT(*) c FROM watches WHERE user_id=? GROUP BY show_id", (uid,))}
    networks, countries = {}, {}
    actors, directors = {}, {}
    if show_eps:
        ids = list(show_eps)
        rows = con.execute(f"SELECT id,title,details FROM shows WHERE id IN ({_ph(ids)})", ids).fetchall()
        for r in rows:
            eps = show_eps.get(r["id"], 0)
            det = json.loads(r["details"]) if r["details"] else {}
            for n in (det.get("networks") or []):
                networks[n] = networks.get(n, 0) + eps
            for iso in (det.get("origin") or "").split(","):
                iso = iso.strip()
                if iso:
                    countries[iso] = countries.get(iso, 0) + eps
            for c in (det.get("cast") or [])[:10]:
                a = actors.setdefault(c["id"], {"name": c["name"], "img": c.get("img"),
                                                "shows": 0, "movies": 0})
                a["shows"] += 1
            for name in (det.get("created_by") or []):
                directors[name] = directors.get(name, 0) + 1

    mov_ids = [r["movie_id"] for r in con.execute(
        "SELECT movie_id FROM movie_states WHERE user_id=? AND state='watched'", (uid,))]
    if backfill:
        backfill_movie_details(con, mov_ids)
    studios = {}
    if mov_ids:
        rows = con.execute(f"SELECT id,title,details FROM movies WHERE id IN ({_ph(mov_ids)})",
                           mov_ids).fetchall()
        for r in rows:
            det = json.loads(r["details"]) if r["details"] else {}
            for n in (det.get("companies") or []):
                studios[n] = studios.get(n, 0) + 1
            for iso in (det.get("countries") or []):
                countries[iso] = countries.get(iso, 0) + 1
            for c in (det.get("cast") or [])[:10]:
                a = actors.setdefault(c["id"], {"name": c["name"], "img": c.get("img"),
                                                "shows": 0, "movies": 0})
                a["movies"] += 1
            for name in (det.get("directors") or []):
                directors[name] = directors.get(name, 0) + 1

    def top(d, n=10):
        return sorted(d.items(), key=lambda kv: -kv[1])[:n]

    people = sorted(actors.values(), key=lambda a: -(a["shows"] + a["movies"]))
    people = [a for a in people if (a["shows"] + a["movies"]) > 1][:12] or people[:12]
    return {
        "networks": [{"name": k, "count": v} for k, v in top(networks)],
        "studios": [{"name": k, "count": v} for k, v in top(studios)],
        "countries": [{"code": k, "name": COUNTRY_NAMES.get(k, k), "count": v}
                      for k, v in top(countries, n=12)],
        "actors": [{"name": a["name"], "img": a["img"],
                    "shows": a["shows"], "movies": a["movies"]} for a in people],
        "directors": [{"name": k, "count": v} for k, v in top(directors)],
        "movies_enriched": con.execute(
            f"SELECT COUNT(*) c FROM movies WHERE id IN ({_ph(mov_ids)}) AND details IS NOT NULL",
            mov_ids).fetchone()["c"] if mov_ids else 0,
        "movies_total": len(mov_ids),
    }


@app.get("/api/stats/advanced")
def stats_advanced(user=Depends(current_user)):
    with db() as con:
        return compute_advanced(con, user["id"], backfill=True)


@app.get("/api/profile/{username}/stats/advanced")
def stats_advanced_public(username: str, user=Depends(current_user)):
    with db() as con:
        u = resolve_member(con, username)
        return compute_advanced(con, u["id"])


# ------------------------------------------------- year in review (shareable recap)

def _reading_kinds(con, uid):
    return reading_kinds(con.execute("SELECT features FROM users WHERE id=?", (uid,)).fetchone())


def recap_reading(con, uid, year):
    """The reading half of a recap, or None when it's off (or there's nothing to tell).
    Pages come from the session log; a finish with no sessions at all (imports, the
    dates wizard) counts its whole length in the month it was finished."""
    kinds = _reading_kinds(con, uid)
    if not kinds:
        return None
    y = str(year)
    lo, hi = f"{y}-01-01", f"{y}-12-31T23:59:59.999999"
    out = {"books": None, "manga": None, "pages": None, "chapters": None}
    fins_all, minutes, units_by_kind = [], 0.0, {}
    for kind in kinds:
        book = kind == "book"
        tbl, col, items = (("book_states", "book_id", "books") if book
                           else ("manga_states", "manga_id", "manga"))
        extra = f"i.author, {book_end_sql('i')} AS total" if book else "NULL AS author, i.chapters AS total"
        fins = [dict(r, kind=kind) for r in con.execute(f"""SELECT s.rating AS user_rating,
              s.started_at, s.finished_at, i.id, i.title, i.cover, {extra}
            FROM {tbl} s JOIN {items} i ON i.id=s.{col}
            WHERE s.user_id=? AND s.state='finished' AND s.finished_at>=? AND s.finished_at<=?
            ORDER BY s.finished_at""", (uid, lo, hi))]
        months = [0] * 12
        for s in con.execute("""SELECT started_at, ended_at, start_pos, end_pos, active_seconds FROM reading_sessions
                WHERE user_id=? AND kind=? AND ended_at IS NOT NULL
                AND started_at>=? AND started_at<=?""", (uid, kind, lo, hi)):
            if (s["started_at"] or "")[5:7].isdigit():
                months[int(s["started_at"][5:7]) - 1] += max(0, (s["end_pos"] or 0) - (s["start_pos"] or 0))
            minutes += _ses_seconds(s) / 60
        logged = {r["item_id"] for r in con.execute(
            "SELECT DISTINCT item_id FROM reading_sessions WHERE user_id=? AND kind=?", (uid, kind))}
        for r in fins:
            if r["id"] not in logged and r["total"] and r["finished_at"][5:7].isdigit():
                months[int(r["finished_at"][5:7]) - 1] += r["total"]
        out["books" if book else "manga"] = len(fins)
        out["pages" if book else "chapters"] = sum(months)
        units_by_kind[kind] = months
        fins_all += fins
    if not fins_all and not any(sum(v) for v in units_by_kind.values()):
        return None
    books = [r for r in fins_all if r["kind"] == "book"]
    authors = {}
    for r in books:
        if r["author"]:
            a = authors.setdefault(r["author"], {"name": r["author"], "count": 0, "pages": 0})
            a["count"] += 1
            a["pages"] += r["total"] or 0
    top_author = max(authors.values(), key=lambda a: (a["count"], a["pages"]), default=None)
    longest = max((r for r in books if r["total"]), key=lambda r: r["total"], default=None)
    fastest = None
    for r in books or fins_all:
        try:
            d = (date.fromisoformat(r["finished_at"][:10]) - date.fromisoformat(r["started_at"][:10])).days
        except (ValueError, TypeError):
            continue
        if d >= 0 and (not fastest or d < fastest["days"]):
            fastest = {"title": r["title"], "cover": r["cover"], "kind": r["kind"],
                       "days": d, "units": r["total"]}
    rated = [r for r in fins_all if r["user_rating"]]
    fav = max(rated, key=lambda r: (r["user_rating"], r["finished_at"]), default=None)
    # the busiest month is told in whichever unit leads: pages if there are any, else chapters
    unit_kind = next((k for k in ("book", "manga") if sum(units_by_kind.get(k) or [0])), None)
    months = units_by_kind.get(unit_kind) or [0] * 12
    busiest = max(range(12), key=lambda i: months[i]) if any(months) else None

    def pick(r, **extra):
        return {"title": r["title"], "cover": r["cover"], "kind": r["kind"], "id": r["id"],
                "author": r["author"], **extra} if r else None

    goal = reading_goal(con, uid, year) if "book" in kinds else None
    out.update({
        "minutes": round(minutes),
        "covers": [{"title": r["title"], "cover": r["cover"], "kind": r["kind"]}
                   for r in reversed(fins_all) if r["cover"]][:9],
        "top_author": {k: top_author[k] for k in ("name", "count", "pages")}
                      if top_author and top_author["count"] > 1 else None,
        "longest": pick(longest, pages=longest["total"]) if longest else None,
        "fastest": fastest,
        "favourite": pick(fav, rating=fav["user_rating"]) if fav else None,
        "months": months, "unit": "pages" if unit_kind == "book" else "chapters",
        "busiest_month": MONTH_ABBR[busiest] if busiest is not None else None,
        "busiest_month_units": months[busiest] if busiest is not None else 0,
        "goal": goal if goal and goal.get("target") else None,
    })
    return out


RECAP_RELEASE_DEFAULT = "12-26"
RECAP_AUTOSHOW_UNTIL = (2, 1)      # (month, day) of the following year
MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def recap_rhythm(con, uid, lo, hi):
    """When the year's watching happened: hour of day, day of week, how many days had
    any, and the longest run of consecutive days. Bulk marks (a season ticked off at
    once, an import) carry no real time of day, so they're left out."""
    rows = con.execute(f"""SELECT watched_at FROM watches WHERE user_id=? AND watched_at>=? AND watched_at<=?
          AND {NOT_BULK}
        UNION ALL SELECT watched_at FROM movie_states WHERE user_id=? AND state='watched'
          AND watched_at>=? AND watched_at<=?""",
        (uid, lo, hi, uid, BULK_MARK, uid, lo, hi)).fetchall()
    hours, weekdays, days = [0] * 24, [0] * 7, set()
    for r in rows:
        try:
            t = datetime.fromisoformat(r["watched_at"])
        except (ValueError, TypeError):
            continue
        hours[t.hour] += 1
        weekdays[t.weekday()] += 1
        days.add(t.date())
    streak, start, end = longest_run(sorted(days))
    total = sum(hours)
    return {
        "hours": hours, "weekdays": weekdays, "days_watched": len(days),
        "streak": {"days": streak, "start": start.isoformat(), "end": end.isoformat()} if streak > 1 else None,
        "peak_hour": max(range(24), key=lambda h: hours[h]) if total else None,
        "peak_weekday": WEEKDAY_NAMES[max(range(7), key=lambda i: weekdays[i])] if total else None,
        "_total": total,
    }


def recap_persona(d, rhythm):
    """One playful label for the year, from the strongest signal in it. Thresholds are
    deliberately generous: everyone gets one, and the line under it says why."""
    total = rhythm["_total"]
    hours, weekdays = rhythm["hours"], rhythm["weekdays"]
    R = d.get("reading") or {}
    watch_min = d["minutes"] or 0
    cands = []
    if R.get("minutes") and R["minutes"] > watch_min:
        cands.append((3.0, "bookworm", "The Bookworm", "More hours with a book than with the TV."))
    if total >= 10:
        late = sum(hours[h] for h in (22, 23, 0, 1, 2, 3)) / total
        early = sum(hours[h] for h in range(5, 11)) / total
        weekend = (weekdays[5] + weekdays[6]) / total
        if late >= 0.35:
            cands.append((late * 3, "owl", "The Night Owl", f"{round(late * 100)}% of it after 10 pm."))
        if early >= 0.3:
            cands.append((early * 3, "lark", "The Early Bird", f"{round(early * 100)}% of it before 11 am."))
        if weekend >= 0.5:
            cands.append((weekend * 2.4, "weekender", "The Weekender",
                          f"{round(weekend * 100)}% of it on Saturdays and Sundays."))
    if watch_min and d["movie_minutes"] / watch_min >= 0.4:
        share = d["movie_minutes"] / watch_min
        cands.append((share * 2.6, "cinephile", "The Cinephile", f"Movies were {round(share * 100)}% of the hours."))
    binge = d.get("binge") or {}
    if binge.get("count", 0) >= 6:
        cands.append((1 + binge["count"] / 10, "binger", "The Binger",
                      f"{binge['count']} episodes in one day{(' of ' + binge['top']) if binge.get('top') else ''}."))
    top = (d.get("top_shows") or [None])[0]
    if top and d["tv_minutes"] and top["mins"] / d["tv_minutes"] >= 0.45:
        share = top["mins"] / d["tv_minutes"]
        cands.append((share * 2.2, "devotee", "The Devotee", f"{round(share * 100)}% of your TV time went to {top['title']}."))
    if (d.get("new_shows") or 0) >= 6:
        cands.append((1 + d["new_shows"] / 12, "explorer", "The Explorer", f"{d['new_shows']} shows you'd never started before."))
    if not cands:
        if not watch_min and not R:
            return None
        ph = rhythm.get("peak_hour")
        line = f"Most often around {_hour_label(ph)}." if ph is not None else "Steady, all year."
        cands.append((0, "regular", "The Regular", line))
    score, key, title, line = max(cands)
    return {"key": key, "title": title, "line": line}


def _hour_label(h):
    return "midnight" if h == 0 else "noon" if h == 12 else f"{h % 12} {'am' if h < 12 else 'pm'}"


def recap_household(con, uid, lo, hi):
    """Where this member's hours sit in the household, when there's a household."""
    totals = []
    for u in con.execute("SELECT id FROM users"):
        m = sum(r["m"] for r in watch_totals(con, u["id"], lo, hi))
        if m:
            totals.append((m, u["id"]))
    if len(totals) < 2 or uid not in {i for _, i in totals}:
        return None
    totals.sort(reverse=True)
    return {"rank": [i for _, i in totals].index(uid) + 1, "of": len(totals)}


def compute_recap(con, uid, year):
    y = str(year)
    lo, hi = f"{y}-01-01", f"{y}-12-31T23:59:59.999999"
    eps, mov = watch_totals(con, uid, lo, hi)
    top_shows = con.execute("""SELECT s.id, s.title, s.poster, COUNT(*) eps,
          SUM(COALESCE(e.runtime, s.avg_runtime, 30)) mins
        FROM watches w JOIN shows s ON s.id=w.show_id
        LEFT JOIN episodes e ON e.show_id=w.show_id AND e.season=w.season AND e.number=w.number
        WHERE w.user_id=? AND w.watched_at>=? AND w.watched_at<=?
        GROUP BY s.id ORDER BY mins DESC LIMIT 5""", (uid, lo, hi)).fetchall()
    top_movies = con.execute("""SELECT m.id, m.title, m.poster, ms.rating
        FROM movie_states ms JOIN movies m ON m.id=ms.movie_id
        WHERE ms.user_id=? AND ms.state='watched' AND ms.watched_at>=? AND ms.watched_at<=?
        ORDER BY ms.rating IS NULL, ms.rating DESC, ms.watched_at DESC LIMIT 5""",
        (uid, lo, hi)).fetchall()
    monthly = con.execute("""SELECT substr(watched_at,6,2) mo, COUNT(*) c FROM watches
        WHERE user_id=? AND watched_at>=? AND watched_at<=? GROUP BY mo""", (uid, lo, hi)).fetchall()
    months = [0] * 12
    for r in monthly:
        if r["mo"]:
            months[int(r["mo"]) - 1] += r["c"]
    binge = biggest_binge(con, uid, lo, hi)
    first = con.execute("""SELECT w.watched_at, s.title, s.poster FROM watches w JOIN shows s ON s.id=w.show_id
        WHERE w.user_id=? AND w.watched_at>=? AND w.watched_at<=? ORDER BY w.watched_at LIMIT 1""",
        (uid, lo, hi)).fetchone()
    last = con.execute("""SELECT w.watched_at, s.title, s.poster FROM watches w JOIN shows s ON s.id=w.show_id
        WHERE w.user_id=? AND w.watched_at>=? AND w.watched_at<=? ORDER BY w.watched_at DESC LIMIT 1""",
        (uid, lo, hi)).fetchone()
    new_shows = con.execute("""SELECT COUNT(*) c FROM (
        SELECT show_id, MIN(watched_at) f FROM watches WHERE user_id=? GROUP BY show_id
        HAVING f>=? AND f<=?)""", (uid, lo, hi)).fetchone()["c"]
    busiest = max(range(12), key=lambda i: months[i]) if any(months) else None
    reading = recap_reading(con, uid, year)
    rhythm = recap_rhythm(con, uid, lo, hi)
    d = {
        "year": year,
        "has_data": (eps["c"] + mov["c"]) > 0 or bool(reading),
        "final": datetime.now() >= datetime(year + 1, 1, 1),
        "reading": reading,
        "episodes": eps["c"], "movies": mov["c"],
        "minutes": eps["m"] + mov["m"], "tv_minutes": eps["m"], "movie_minutes": mov["m"],
        "top_shows": [dict(r) for r in top_shows],
        "top_movies": [dict(r) for r in top_movies],
        "genres": top_genres(con, uid, 5, lo, hi),
        "months": months,
        "busiest_month": MONTH_ABBR[busiest] if busiest is not None else None,
        "busiest_month_count": months[busiest] if busiest is not None else 0,
        "binge": binge,
        "first_watch": dict(first) if first else None,
        "last_watch": dict(last) if last else None,
        "new_shows": new_shows,
        "hours": rhythm["hours"], "weekdays": rhythm["weekdays"],
        "peak_hour": rhythm["peak_hour"], "peak_weekday": rhythm["peak_weekday"],
        "days_watched": rhythm["days_watched"], "streak": rhythm["streak"],
        "household": recap_household(con, uid, lo, hi),
    }
    d["persona"] = recap_persona(d, rhythm)
    return d


def _parse_release_md(md):
    """(month, day) from "MM-DD"; ValueError when it isn't a day a recap can open on."""
    m, dd = (int(x) for x in md.split("-"))
    date(2000, m, dd)
    if m < 10:                 # it has to fall late in the year it reviews
        raise ValueError
    return m, dd


def recap_release_md(con):
    """The month and day each year's recap goes live, from the admin setting ("MM-DD").
    Boxing Day by default: late enough that the year is nearly all in, early enough to
    land in the quiet days between Christmas and New Year."""
    try:
        return _parse_release_md(setting(con, "recap_release") or RECAP_RELEASE_DEFAULT)
    except ValueError:
        return _parse_release_md(RECAP_RELEASE_DEFAULT)


def recap_release_at(year, con):
    return datetime(year, *recap_release_md(con))


def recap_year_unlocked(year, con):
    """A year's recap opens on its release day (see recap_release_md) and stays open —
    any past year, or the current one once the day has come. The numbers keep counting
    until the year ends; `final` on the recap says when they've stopped."""
    now = datetime.now()
    return year < now.year or (year == now.year and now >= recap_release_at(year, con))


def available_recap_years(con, uid, preview=False):
    """Years this user actually watched (or read) something in that are also unlocked,
    newest first. An admin's preview counts the current year too."""
    years = set()
    for tbl, cond in (("watches", ""), ("movie_states", " AND state='watched'")):
        for r in con.execute(f"SELECT DISTINCT substr(watched_at,1,4) y FROM {tbl} "
                             f"WHERE user_id=? AND watched_at IS NOT NULL{cond}", (uid,)):
            if r["y"] and r["y"].isdigit():
                years.add(int(r["y"]))
    for kind in _reading_kinds(con, uid):      # a year spent reading counts too
        tbl = "book_states" if kind == "book" else "manga_states"
        rows = con.execute(f"""SELECT substr(finished_at,1,4) y FROM {tbl}
            WHERE user_id=? AND state='finished' UNION SELECT substr(started_at,1,4) FROM
            reading_sessions WHERE user_id=? AND kind=?""", (uid, uid, kind)).fetchall()
        years.update(int(r["y"]) for r in rows if r["y"] and r["y"].isdigit())
    cy = datetime.now().year
    return sorted((y for y in years if y <= cy and (recap_year_unlocked(y, con) or (preview and y == cy))),
                  reverse=True)


def recap_current_pending(con, uid):
    """The recap to present once, by itself, the next time this member opens Marquee:
    the newest released year they haven't seen, while it's still fresh — from release
    day until the end of January. Someone who doesn't open the app until New Year's Day
    still gets theirs. Otherwise None."""
    now = datetime.now()
    years = available_recap_years(con, uid)
    for y in (now.year, now.year - 1):
        if y not in years:
            continue
        if now >= datetime(y + 1, *RECAP_AUTOSHOW_UNTIL):
            continue
        seen = con.execute("SELECT 1 FROM recap_seen WHERE user_id=? AND year=?", (uid, y)).fetchone()
        return None if seen else y
    return None


def recap_schedule(con):
    return {"release": recap_release_at(datetime.now().year, con).date().isoformat(),
            "release_md": "%02d-%02d" % recap_release_md(con)}


@app.get("/api/recap")
def recap_index(user=Depends(current_user)):
    with db() as con:
        return {"years": available_recap_years(con, user["id"]),
                "autoshow": recap_current_pending(con, user["id"]), **recap_schedule(con)}


def _recap_payload(con, uid, year, preview):
    if not (recap_year_unlocked(year, con) or preview):
        return {"year": year, "locked": True, "has_data": False, **recap_schedule(con),
                "years": available_recap_years(con, uid)}
    d = compute_recap(con, uid, year)
    d["years"] = available_recap_years(con, uid, preview=preview)
    if preview and not recap_year_unlocked(year, con):
        d["preview"] = True
    return d


@app.get("/api/recap/{year}")
def recap(year: int, preview: int = 0, user=Depends(current_user)):
    if not 1 <= year <= 9998:
        raise HTTPException(404, "no recap for that year")
    with db() as con:
        return _recap_payload(con, user["id"], year, bool(preview and user["is_admin"]))


@app.post("/api/recap/{year}/seen")
def recap_seen_mark(year: int, user=Depends(current_user)):
    with db() as con:
        if recap_year_unlocked(year, con):          # an admin's preview never counts as seen
            con.execute("INSERT OR IGNORE INTO recap_seen(user_id,year,seen_at) VALUES(?,?,?)",
                        (user["id"], year, datetime.now().isoformat()))
    return {"ok": True}


@app.get("/api/profile/{username}/recap/{year}")
def recap_public(username: str, year: int, user=Depends(current_user)):
    if not 1 <= year <= 9998:
        raise HTTPException(404, "no recap for that year")
    with db() as con:
        u = resolve_member(con, username)
        d = _recap_payload(con, u["id"], year, False)
        if not d.get("locked"):
            d.pop("household", None)                # your rank is yours to see
        return d


@app.get("/api/admin/recap")
def admin_recap_get(_=Depends(admin_user)):
    with db() as con:
        return recap_schedule(con)


@app.post("/api/admin/recap")
def admin_recap_set(_=Depends(admin_user), body=Depends(json_body)):
    md = str(body.get("release_md") or "").strip()
    try:
        m, dd = _parse_release_md(md)
    except ValueError:
        raise HTTPException(400, "pick a day between October 1 and December 31")
    with db() as con:
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('recap_release',?)", ("%02d-%02d" % (m, dd),))
        return recap_schedule(con)


# ---------------------------------------------------------------- history

READ_HISTORY_PAGE = 300


def reading_history(con, user, cursor=""):
    """The Reading tab of History: the session log (timed sessions + progress
    checkpoints) folded into one row per book per day — earliest start position →
    latest end position, minutes summed. Cursor is "started_at|session id", so a
    burst of checkpoints stamped in the same instant can't straddle a page edge;
    a day+item split across pages comes back as two groups the client merges."""
    kinds = reading_kinds(user)
    if not kinds:
        return {"items": [], "cursor": None}
    q = f"""SELECT rs.id, rs.kind, rs.item_id, rs.started_at, rs.ended_at, rs.start_pos, rs.end_pos,
              rs.active_seconds, COALESCE(b.title, m.title) AS title, COALESCE(b.cover, m.cover) AS cover,
              b.author, COALESCE({book_end_sql("b")}, m.chapters) AS total
            FROM reading_sessions rs
            LEFT JOIN books b ON rs.kind='book' AND b.id=rs.item_id
            LEFT JOIN manga m ON rs.kind='manga' AND m.id=rs.item_id
            WHERE rs.user_id=? AND rs.ended_at IS NOT NULL
              AND rs.kind IN ({_ph(kinds)})
              AND COALESCE(b.id, m.id) IS NOT NULL"""
    params = [user["id"], *kinds]
    at, _, sid = cursor.partition("|")
    if sid.isdigit():
        q += " AND (rs.started_at, rs.id) < (?, ?)"
        params += [at, int(sid)]
    elif at:
        q += " AND rs.started_at < ?"
        params.append(at)
    q += f" ORDER BY rs.started_at DESC, rs.id DESC LIMIT {READ_HISTORY_PAGE}"
    rows = con.execute(q, params).fetchall()
    groups, order = {}, []
    for r in rows:                 # newest first: the first row seen holds the day's end
        day = r["started_at"][:10]
        key = (day, r["kind"], r["item_id"])
        mins = _ses_seconds(r) / 60
        if key not in groups:
            groups[key] = {"day": day, "kind": r["kind"], "id": r["item_id"], "title": r["title"],
                           "cover": r["cover"], "author": r["author"], "total": r["total"],
                           "to": r["end_pos"] or 0, "minutes": 0.0, "sessions": 0,
                           "last_at": r["ended_at"]}
            order.append(key)
        g = groups[key]
        g["from"] = r["start_pos"] or 0          # keeps walking back to the day's first
        g["minutes"] += mins if mins >= 1 else 0  # checkpoints are instant — not reading time
        g["sessions"] += 1
    items = [{**groups[k], "minutes": round(groups[k]["minutes"])} for k in order]
    last = rows[-1] if len(rows) == READ_HISTORY_PAGE else None
    return {"items": items, "cursor": f'{last["started_at"]}|{last["id"]}' if last else None}


@app.get("/api/history")
def history(user=Depends(current_user), type: str = "tv", cursor: str = ""):
    uid = user["id"]
    with db() as con:
        if type == "movie":
            q = """SELECT m.id, m.title, m.poster, m.year, ms.rating, ms.watched_at,
                     COALESCE(m.runtime, 110) runtime
                   FROM movie_states ms JOIN movies m ON m.id=ms.movie_id
                   WHERE ms.user_id=? AND ms.state='watched' AND ms.watched_at IS NOT NULL"""
            params = [uid]
            # cursor is "watched_at|id": films logged in the same instant (an import)
            # would otherwise straddle a page edge and vanish
            if cursor:
                at, _, mid = cursor.partition("|")
                if mid.isdigit():
                    q += " AND (ms.watched_at, m.id) < (?, ?)"
                    params += [at, int(mid)]
                else:
                    q += " AND ms.watched_at < ?"
                    params.append(at)
            q += " ORDER BY ms.watched_at DESC, m.id DESC LIMIT 120"
            rows = [dict(r) for r in con.execute(q, params)]
            return {"items": rows, "cursor": f'{rows[-1]["watched_at"]}|{rows[-1]["id"]}'
                    if len(rows) == 120 else None}
        if type == "reading":
            return reading_history(con, user, cursor)

        q = """SELECT w.show_id, w.season, w.number, w.watched_at, s.title, s.poster,
                 e.title AS ep_title, COALESCE(e.runtime, s.avg_runtime, 30) runtime
               FROM watches w JOIN shows s ON s.id=w.show_id
               LEFT JOIN episodes e ON e.show_id=w.show_id AND e.season=w.season AND e.number=w.number
               WHERE w.user_id=?"""
        params = [uid]
        # "watched_at|show|season|number" when paging inside one huge day: a bulk mark
        # stamps hundreds of rows with the same instant, and a bare timestamp cursor
        # skipped every one of them past the page edge
        parts = cursor.split("|")
        if len(parts) == 4 and all(x.lstrip("-").isdigit() for x in parts[1:]):
            q += " AND (w.watched_at, w.show_id, w.season, w.number) < (?, ?, ?, ?)"
            params += [parts[0], *map(int, parts[1:])]
        elif cursor:
            q += " AND w.watched_at < ?"
            params.append(cursor)
        q += " ORDER BY w.watched_at DESC, w.show_id DESC, w.season DESC, w.number DESC LIMIT 600"
        rows = con.execute(q, params).fetchall()
    hit_limit = len(rows) == 600
    last_day = rows[-1]["watched_at"][:10] if rows else None
    # if one enormous day fills the whole page, paginate inside it by timestamp
    single_day = hit_limit and rows and rows[0]["watched_at"][:10] == last_day
    groups, order = {}, []
    for r in rows:
        day = r["watched_at"][:10]
        if hit_limit and not single_day and day == last_day:
            continue        # trailing day may be incomplete — refetched whole next page
        key = (day, r["show_id"])
        if key not in groups:
            groups[key] = {"day": day, "show_id": r["show_id"], "title": r["title"],
                           "poster": r["poster"], "eps": [], "minutes": 0,
                           "last_at": r["watched_at"]}
            order.append(key)
        g = groups[key]
        g["eps"].append([r["season"], r["number"], r["ep_title"]])
        g["minutes"] += r["runtime"] or 30
    items = [groups[k] for k in order]
    next_cursor = None
    if hit_limit:
        last = rows[-1]
        next_cursor = (f'{last["watched_at"]}|{last["show_id"]}|{last["season"]}|{last["number"]}'
                       if single_day else last_day + "T23:59:59.999999")
    return {"items": items, "cursor": next_cursor}


# ---------------------------------------------------------------- imports

IMPORT_STATUS = {}
_import_lock = threading.Lock()


IMPORT_PATIENCE = 600           # seconds an import waits for the catalogue to come back


class ImportStopped(Exception):
    """The import can't go on; the message is for the person who started it."""


def _import_item(st, who, probe, work):
    """Run one import item, waiting out an outage: "couldn't ask" must never be filed as "no
    such title". `work` raises httpx.HTTPError when `who` didn't answer; `probe` says
    whether it's answering now. An item that fails three times while everything else works
    is that item's own problem, and is raised to be listed like any other miss."""
    for attempt in range(3):
        try:
            return work()
        except httpx.HTTPError as e:
            if attempt == 2:
                raise
            log.warning("import: %s: %s", who, _err_text(e))
        began = time.time()
        st["waiting"] = True
        while not probe():
            if time.time() - began >= IMPORT_PATIENCE:
                raise ImportStopped(f"{who} stopped answering, so the import couldn't finish. Import the same file "
                                    "again later. What's already in won't be added twice.")
            time.sleep(15)
        st["waiting"] = False


def _import_failed(st, e):
    st["state"], st["waiting"] = "failed", False
    if isinstance(e, ImportStopped):
        st["error"] = str(e)
    else:
        log.error("import failed", exc_info=e)
        st["error"] = "That file couldn't be read."
        st["errors"].append(str(e))


def _tmdb_answers():
    try:
        return tmdb("/configuration") is not None
    except httpx.HTTPError:
        return False


def _hc_answers():
    with hc_scope(fast=True):
        return hardcover(HC_SEARCH, {"q": "dune", "n": 1}) is not None


def _import_tvtime(uid, zbytes):
    st = IMPORT_STATUS[uid] = {"state": "running", "done": 0, "total": 0, "errors": []}
    try:
        zf = zipfile.ZipFile(BytesIO(zbytes))
        names = {os.path.basename(n): n for n in zf.namelist()}
        movies_j = json.loads(zf.read(names["movies.json"])) if "movies.json" in names else []
        shows_j = json.loads(zf.read(names["shows.json"])) if "shows.json" in names else []
        acts = {}
        if "activity_history.csv" in names:
            for r in csv.DictReader(zf.read(names["activity_history.csv"]).decode().splitlines()):
                if r["type"] == "show" and r["tvdb_id"]:
                    acts[int(r["tvdb_id"])] = r
        st["total"] = len(movies_j) + len(shows_j)
        with db() as con:
            if not (setting(con, "tmdb_token") or os.environ.get("TMDB_TOKEN")):
                raise ImportStopped("TMDB isn't set up, so nothing can be matched. An admin adds its token first.")

        def import_movie(con, m):
            found = None
            imdb = m["id"].get("imdb")
            if imdb and imdb != "-1":
                r = tmdb(f"/find/{imdb}", external_source="imdb_id")
                if r and r.get("movie_results"):
                    found = r["movie_results"][0]
            if not found and m.get("title"):
                r = tmdb("/search/movie", query=m["title"])
                cands = (r or {}).get("results") or []
                exact = [c for c in cands if (c.get("title") or "").lower() == m["title"].lower()]
                found = max(exact or cands, key=lambda c: c.get("vote_count", 0)) if cands else None
            if not found:
                st["errors"].append(f"movie not matched: {m.get('title')}")
                return
            if not upsert_movie(con, found["id"]):
                st["errors"].append(f"movie not matched: {m.get('title')}")
                return
            w = utc_to_local((m.get("watched_at") or "").rstrip("Z").split(".")[0] or None)
            con.execute("""INSERT INTO movie_states(user_id,movie_id,state,watched_at,rating)
                VALUES(?,?,?,?,?) ON CONFLICT(user_id,movie_id) DO NOTHING""",
                (uid, found["id"], "watched" if m.get("is_watched") else "watchlist", w,
                 m.get("rating")))

        def import_show(con, sh):
            tvdb = sh["id"].get("tvdb")
            meta = acts.get(tvdb, {})
            found = None
            if tvdb:
                r = tmdb(f"/find/{tvdb}", external_source="tvdb_id")
                if r and r.get("tv_results"):
                    found = r["tv_results"][0]
            if not found and meta.get("title"):
                r = tmdb("/search/tv", query=meta["title"])
                if r and r.get("results"):
                    found = r["results"][0]
            if not found:
                st["errors"].append(f"show not matched: {meta.get('title') or tvdb}")
                return
            sid = found["id"]
            if not con.execute("SELECT 1 FROM shows WHERE id=?", (sid,)).fetchone() and not upsert_show(con, sid):
                st["errors"].append(f"show not matched: {meta.get('title') or tvdb}")
                return
            archived = 1 if meta.get("status") == "stopped" else 0
            con.execute("""INSERT OR IGNORE INTO follows(user_id,show_id,added_at,archived,rating)
                VALUES(?,?,?,?,?)""", (uid, sid, datetime.now().isoformat(), archived,
                                       int(meta["rating"]) if meta.get("rating") else None))
            rows = []
            for se in sh.get("seasons", []):
                for e in se.get("episodes", []):
                    if e.get("is_watched"):
                        w = utc_to_local((e.get("watched_at") or "").rstrip("Z").split(".")[0]) \
                            or datetime.now().isoformat()
                        rows.append((uid, sid, se["number"], e["number"], w))
            con.executemany("""INSERT OR IGNORE INTO watches(user_id,show_id,season,number,watched_at)
                VALUES(?,?,?,?,?)""", rows)

        # each item commits on its own, so one unmatched title or TMDB hiccup can't roll
        # back everything already imported
        for fn_, items in ((import_movie, movies_j), (import_show, shows_j)):
            for it in items:
                def work():
                    with db() as con:
                        fn_(con, it)
                try:
                    _import_item(st, "TMDB", _tmdb_answers, work)
                except ImportStopped:
                    raise
                except Exception as e:  # noqa: BLE001
                    log.warning("tvtime import item failed: %s", e)
                    st["errors"].append(f"skipped one item: {e}")
                st["done"] += 1
        st["state"] = "done"
    except Exception as e:  # noqa: BLE001
        _import_failed(st, e)


def _start_import(worker, file, user):
    data = file.file.read()
    with _import_lock:           # claimed here, not by the thread: a double tap would start two
        if IMPORT_STATUS.get(user["id"], {}).get("state") == "running":
            raise HTTPException(409, "an import is already running")
        IMPORT_STATUS[user["id"]] = {"state": "running", "done": 0, "total": 0, "errors": []}
    threading.Thread(target=worker, args=(user["id"], data), daemon=True).start()
    return {"ok": True}


@app.post("/api/import/tvtime")
def import_tvtime(file: UploadFile, user=Depends(current_user)):
    return _start_import(_import_tvtime, file, user)


@app.get("/api/import/status")
def import_status(user=Depends(current_user)):
    return IMPORT_STATUS.get(user["id"], {"state": "idle"})


def _ol_match(title, author):
    """Open Library lookup that survives Goodreads title decoration: curly quotes,
    '(Series, #3)' suffixes, and colossal subtitles (Kindle rows export no ISBN,
    so title search is all we get)."""
    t = re.sub(r"\s*\([^)]*\)\s*$", "", title.replace("’", "'")).strip()
    surname = author.split()[-1] if author else ""
    attempts = [{"title": t, "author": surname} if surname else {"q": t}]
    if ":" in t:
        attempts.append({"title": t.split(":")[0].strip(), "author": surname}
                        if surname else {"q": t.split(":")[0].strip()})
    attempts.append({"q": f"{t} {author}".strip()})
    unanswered = False
    for params in attempts:
        d = openlibrary("/search.json", limit=1,
                        fields="key,title,author_name,first_publish_year,cover_i,number_of_pages_median",
                        **params)
        docs = (d or {}).get("docs") or []
        if docs:
            return docs[0]
        unanswered = unanswered or d is None
    if unanswered:
        raise httpx.ConnectError("Open Library isn't answering")
    return None


def _import_goodreads(uid, raw):
    """Goodreads library-export CSV → books + book_states, matched on Hardcover by
    title and author. Shelf map: read → finished, currently-reading → reading,
    to-read → want. GR stars (0-5) ×2 → /10."""
    st = IMPORT_STATUS[uid] = {"state": "running", "done": 0, "total": 0, "errors": []}
    try:
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace"))))
        st["total"] = len(rows)
        shelf_map = {"read": "finished", "currently-reading": "reading", "to-read": "want"}
        now = datetime.now().isoformat()

        def match(title, author):
            with hc_scope() as hc:
                doc = hc_best(_clean_title(title), author)
            # even with a hit: with only some of the searches answered it may be the wrong book
            if hc["failed"]:
                if not _hc_token():
                    raise ImportStopped("Hardcover isn't set up, so nothing can be matched. An admin adds its token first.")
                raise httpx.ConnectError("no answer")
            return doc

        for n, r in enumerate(rows):
            st["done"] = n
            title = (r.get("Title") or "").strip()
            author = (r.get("Author") or "").strip()
            state = shelf_map.get((r.get("Exclusive Shelf") or "").strip())
            if not title or not state:
                continue
            # as in _import_tvtime: one bad row mustn't end the import
            try:
                doc = _import_item(st, "Hardcover", _hc_answers, lambda: match(title, author))
                item = _hc_row(doc) if doc else None
                if not item:
                    st["errors"].append(title)
                    continue
                if not item.get("pages") and (r.get("Number of Pages") or "").strip().isdigit():
                    item["pages"] = int(r["Number of Pages"])
                gr_rating = int(r["My Rating"]) * 2 if (r.get("My Rating") or "").strip().isdigit() \
                    and int(r["My Rating"]) > 0 else None
                try:                 # plain date, no tz shift
                    date_read = date_or_none((r.get("Date Read") or "").strip().replace("/", "-"))
                except HTTPException:
                    date_read = None
                with db() as con:
                    bid = upsert_book(con, item)
                    con.execute("""INSERT INTO book_states(user_id,book_id,state,progress,rating,
                        started_at,finished_at,updated_at) VALUES(?,?,?,?,?,?,?,?)
                        ON CONFLICT(user_id,book_id) DO UPDATE SET
                          -- importing again mustn't send a book started since back to the want shelf
                          state=CASE WHEN excluded.state='want' THEN book_states.state ELSE excluded.state END,
                          progress=MAX(COALESCE(book_states.progress,0), COALESCE(excluded.progress,0)),
                          rating=COALESCE(excluded.rating, book_states.rating),
                          finished_at=COALESCE(excluded.finished_at, book_states.finished_at),
                          updated_at=excluded.updated_at""",
                        (uid, bid, state, item.get("pages") if state == "finished" else 0,
                         gr_rating, None, date_read if state == "finished" else None, now))
            except ImportStopped:
                raise
            except Exception as e:  # noqa: BLE001
                log.warning("goodreads import: %r failed: %s", title, e)
                st["errors"].append(title)
        st["done"], st["state"] = len(rows), "done"
    except Exception as e:  # noqa: BLE001
        _import_failed(st, e)
    with db() as con:     # an import that crosses the goal, finished or not, marks it met quietly
        record_goal_milestone(con, uid, seen=True)


@app.post("/api/import/goodreads")
def import_goodreads(file: UploadFile, user=Depends(current_user)):
    return _start_import(_import_goodreads, file, user)


# ---------------------------------------------------------------- plex account linking (PIN flow)

def plex_client_id(con):
    cid = setting(con, "plex_client_id")
    if not cid:
        cid = secrets.token_hex(12)
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('plex_client_id',?)", (cid,))
    return cid


def plex_headers(cid):
    return {"X-Plex-Product": "Marquee", "X-Plex-Version": "1.0",
            "X-Plex-Client-Identifier": cid, "X-Plex-Device-Name": "Marquee",
            "Accept": "application/json"}


@app.post("/api/plex/pin")
def plex_pin(user=Depends(current_user)):
    with db() as con:
        cid = plex_client_id(con)
    r = httpx.post("https://plex.tv/api/v2/pins", data={"strong": "true"},
                   headers=plex_headers(cid), timeout=30)
    r.raise_for_status()
    d = r.json()
    auth_url = ("https://app.plex.tv/auth#?clientID=" + cid +
                "&code=" + d["code"] +
                "&context%5Bdevice%5D%5Bproduct%5D=Marquee")
    return {"id": d["id"], "code": d["code"], "url": auth_url}


@app.get("/api/plex/pin/{pin_id}")
def plex_pin_poll(pin_id: int, user=Depends(current_user)):
    with db() as con:
        cid = plex_client_id(con)
    r = httpx.get(f"https://plex.tv/api/v2/pins/{pin_id}", headers=plex_headers(cid), timeout=30)
    if r.status_code == 404:
        raise HTTPException(410, "That sign-in expired. Start again.")
    r.raise_for_status()
    tok = r.json().get("authToken")
    if not tok:
        return {"linked": False}
    acct = httpx.get("https://plex.tv/api/v2/user",
                     headers={**plex_headers(cid), "X-Plex-Token": tok}, timeout=30)
    acct.raise_for_status()
    a = acct.json()
    username = a.get("username") or a.get("title")
    with db() as con:
        con.execute("UPDATE users SET plex_username=?, plex_token=? WHERE id=?",
                    (username, tok, user["id"]))
    return {"linked": True, "username": username, "thumb": a.get("thumb"),
            "email": a.get("email")}


@app.post("/api/plex/unlink")
def plex_unlink(user=Depends(current_user)):
    with db() as con:
        con.execute("UPDATE users SET plex_username=NULL, plex_token=NULL WHERE id=?", (user["id"],))
    return {"ok": True}


@app.get("/api/plex/status")
def plex_status(user=Depends(current_user)):
    with db() as con:
        me = con.execute("SELECT plex_username, plex_token FROM users WHERE id=?",
                         (user["id"],)).fetchone()
        token = plex_owner_token(con)
        return {"plex_username": me["plex_username"],
                "has_own_token": bool(me["plex_token"]),
                "direct_sync": bool(token),
                "last_event": setting(con, "webhook_last"),
                "last_event_user": setting(con, "webhook_last_user"),
                "last_poll": setting(con, "plex_last_poll")}


# ---------------------------------------------------------------- plex direct sync

PLEX_URL = os.environ.get("PLEX_URL", "http://192.168.10.42:32400")
_plex_meta_cache = {}     # ratingKey -> tmdb id
_plex_accounts = {"at": 0, "map": {}, "complete": True}


def plex_get(path, token, **params):
    # the token goes in a header: in the URL it would end up in every error message
    r = _http.get(f"{PLEX_URL}{path}", params=params,
                  headers={"Accept": "application/json", "X-Plex-Token": token}, timeout=20)
    r.raise_for_status()
    return r.json()


def plex_owner_token(con):
    r = con.execute("""SELECT plex_token FROM users
        WHERE plex_token IS NOT NULL ORDER BY is_admin DESC LIMIT 1""").fetchone()
    return r["plex_token"] if r else None


def plex_account_map(token, refresh=False):
    """plex accountID -> plex username (owner id 1 + real id + everyone the server is shared
    with). Cached 12h, or ten minutes when `refresh` asks again. When plex.tv can't give all
    of it, _plex_accounts["complete"] is False and it's asked again in ten minutes."""
    age = time.time() - _plex_accounts["at"]
    if _plex_accounts["map"] and age < (600 if refresh else 43200):
        return _plex_accounts["map"]
    with db() as con:
        headers = {**plex_headers(plex_client_id(con)), "X-Plex-Token": token}
        owner = con.execute("SELECT plex_username FROM users WHERE plex_token=?", (token,)).fetchone()
    # whoever linked the token is account 1 on their own server, whether or not plex.tv is up
    m, complete = ({1: owner["plex_username"]} if owner else {}), True
    try:
        r = httpx.get("https://plex.tv/api/v2/user", headers=headers, timeout=20)
        r.raise_for_status()
        me = r.json()
        m[1] = m[me["id"]] = me.get("username")
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
        log.warning("plex account: %s", _err_text(e))
        complete = False
    try:
        # XML, and older than /api/v2/friends, which plex.tv now answers 410 Gone
        r = httpx.get("https://plex.tv/api/users", headers=headers, timeout=20)
        r.raise_for_status()
        for u in ET.fromstring(r.content).iter("User"):
            m[int(u.get("id"))] = u.get("username") or u.get("title")
    except (httpx.HTTPError, ET.ParseError, ValueError, TypeError) as e:
        log.warning("plex friends: %s", _err_text(e))
        complete = False
    if not complete:
        m = {**_plex_accounts["map"], **m}
    _plex_accounts.update(at=time.time() - (0 if complete else 43200 - 600), map=m, complete=complete)
    return m


def plex_tmdb_id(rating_key, token):
    if rating_key in _plex_meta_cache:
        return _plex_meta_cache[rating_key]
    try:
        d = plex_get(f"/library/metadata/{rating_key}", token, includeGuids=1)
        guids = (d["MediaContainer"]["Metadata"][0].get("Guid") or [])
    except Exception:  # noqa: BLE001
        return None           # transient (Plex asleep, timeout) — ask again next time
    for g in guids:
        mm = re.match(r"tmdb://(\d+)", g.get("id", ""))
        if mm:
            _plex_meta_cache[rating_key] = int(mm.group(1))
            return _plex_meta_cache[rating_key]
    _plex_meta_cache[rating_key] = None   # Plex answered: this item has no TMDB match
    return None


def show_alias(con, tmdb_id):
    """A household can track a series under a different entry than the one Plex
    resolves to — One Pace's custom edit vs TMDB's own listing of the same fan
    project. The alias map in settings pins the resolved id onto the tracked one,
    so a re-matched Plex library can't quietly grow a duplicate show. Applied by
    the poller and the webhook both."""
    if not tmdb_id:
        return tmdb_id
    try:
        aliases = json.loads(setting(con, "show_aliases") or "{}")
    except ValueError:
        aliases = {}
    return int(aliases.get(str(tmdb_id)) or tmdb_id)


def catalogue_plex_item(mtype, tmdb_id):
    """Make sure what was played is in the catalogue. Kept apart from recording the play,
    so the TMDB calls happen before anything holds the write lock."""
    if not tmdb_id:
        return
    with db() as con:
        if mtype == "movie":
            if not con.execute("SELECT 1 FROM movies WHERE id=?", (tmdb_id,)).fetchone():
                upsert_movie(con, tmdb_id)
        else:
            tmdb_id = show_alias(con, tmdb_id)
            if not con.execute("SELECT 1 FROM shows WHERE id=?", (tmdb_id,)).fetchone():
                upsert_show(con, tmdb_id)


def record_plex_watch(con, uid, mtype, tmdb_id, season, number, watched_at=None):
    """Returns True only when this creates a *genuinely new* watch (so callers can notify)."""
    now = watched_at or datetime.now().isoformat()
    if mtype == "movie" and tmdb_id:
        prev = con.execute("SELECT state FROM movie_states WHERE user_id=? AND movie_id=?",
                           (uid, tmdb_id)).fetchone()
        con.execute("""INSERT INTO movie_states(user_id,movie_id,state,watched_at)
            VALUES(?,?,?,?) ON CONFLICT(user_id,movie_id) DO UPDATE SET state='watched',
            watched_at=CASE WHEN movie_states.state='watched'
                            THEN COALESCE(movie_states.watched_at, excluded.watched_at)
                            ELSE excluded.watched_at END""",
            (uid, tmdb_id, "watched", now))
        return not (prev and prev["state"] == "watched")
    if mtype == "episode" and tmdb_id and number:
        tmdb_id = show_alias(con, tmdb_id)
        con.execute("INSERT OR IGNORE INTO follows(user_id,show_id,added_at) VALUES(?,?,?)",
                    (uid, tmdb_id, now))
        cur = con.execute("""INSERT OR IGNORE INTO watches(user_id,show_id,season,number,watched_at)
            VALUES(?,?,?,?,?)""", (uid, tmdb_id, season or 0, number, now))
        return cur.rowcount > 0
    return False


def record_webhook_watch(con, uid, mtype, tmdb_id, season=None, number=None):
    """One watch pushed by a webhook. A new one is announced and its milestones banked here:
    the poll that later sees the same play finds it already recorded and says nothing."""
    new = record_plex_watch(con, uid, mtype, tmdb_id, season, number)
    if new:
        notify_auto_tracked(con, [(uid, mtype, tmdb_id, season, number)])
        if mtype == "episode":
            record_milestones(con, uid, tmdb_id)
    return new


def check_webhook_secret(request):
    with db() as con:
        secret = setting(con, "webhook_secret")
    if not secret or not _same_secret(request.query_params.get("secret"), secret):
        raise HTTPException(403, "bad secret")


def mark_webhook(con, who):
    """When Plex last told us something, and for whom (the admin page shows it)."""
    for k, v in (("webhook_last", datetime.now().isoformat()), ("webhook_last_user", who)):
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))


def plex_poll_once():
    with db() as con:
        token = plex_owner_token(con)
        if not token:
            return "no linked plex account with a token"
        cursor = int(setting(con, "plex_history_cursor") or 0)
        users_by_plex = {(r["plex_username"] or "").lower(): r["id"] for r in
                         con.execute("SELECT id, plex_username FROM users WHERE plex_username IS NOT NULL")}
    if not cursor:
        cursor = int(time.time())   # start from now on first run
    amap = plex_account_map(token)
    d = plex_get("/status/sessions/history/all", token, sort="viewedAt:asc",
                 **{"viewedAt>": cursor, "X-Plex-Container-Size": 100})
    # Plex reads that filter as "at or after", so the last play handled comes back every time.
    # Taken again, it would undo someone un-marking the thing they just watched.
    entries = [e for e in d.get("MediaContainer", {}).get("Metadata", []) or []
               if int(e.get("viewedAt") or 0) > cursor]
    if any(e.get("accountID") not in amap for e in entries):
        amap = plex_account_map(token, refresh=True)      # a friend added since it was cached
    # someone here whose account we can't recognise right now: an unknown play may be theirs
    unnamed = not _plex_accounts["complete"] and \
        set(users_by_plex) - {(name or "").lower() for name in amap.values()}
    newest = cursor
    # first everything that asks Plex or TMDB, then the writes in one go: SQLite has a
    # single write lock, and nobody's tap should wait for TMDB behind it
    plays = []
    for e in entries:
        if unnamed and e.get("accountID") not in amap:
            log.warning("plex poll: can't tell whose play this is yet, waiting")
            break     # passing it over would lose it for good
        uid = users_by_plex.get((amap.get(e.get("accountID")) or "").lower())
        mtype = e.get("type")
        if uid and mtype in ("movie", "episode"):
            # history entries carry grandparentKey (a path) but NOT grandparentRatingKey,
            # so derive the show's ratingKey from the path when the field is absent
            key = e.get("ratingKey") if mtype == "movie" else (
                e.get("grandparentRatingKey") or (e.get("grandparentKey") or "").rsplit("/", 1)[-1])
            tid = plex_tmdb_id(key, token) if key else None
            if key and tid is None and key not in _plex_meta_cache:
                break     # Plex didn't answer for this one — stop here, retry it next poll
            try:
                catalogue_plex_item(mtype, tid)
            except httpx.HTTPError as ex:
                log.warning("plex poll: %s", _err_text(ex))
                break     # same for TMDB
            when = datetime.fromtimestamp(int(e["viewedAt"])).isoformat() if e.get("viewedAt") else None
            plays.append((uid, mtype, tid, int(e.get("parentIndex") or 0), int(e.get("index") or 0), when))
        newest = max(newest, int(e.get("viewedAt") or 0))
    marked, new_watches = 0, []
    with db(write=True) as con:
        for uid, mtype, tid, s, n, when in plays:
            if mtype == "episode":
                tid = show_alias(con, tid)
            if record_plex_watch(con, uid, mtype, tid, s, n, when):
                marked += 1
                new_watches.append((uid, mtype, tid, s, n))
        if new_watches:
            notify_auto_tracked(con, new_watches)
            # Plex can finish a season for you while the app is closed — bank the
            # milestone now, the app celebrates it next time it's opened
            for uid, tid in {(w[0], w[2]) for w in new_watches if w[1] == "episode" and w[2]}:
                record_milestones(con, uid, tid)
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('plex_history_cursor',?)",
                    (str(newest),))
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('plex_last_poll',?)",
                    (datetime.now().isoformat(),))
        if marked:
            mark_webhook(con, "plex history")
    return f"marked {marked} of {len(entries)} new history entries"


def plex_poll_tick():
    try:
        log.debug("plex poll: %s", plex_poll_once())
    except httpx.HTTPError as e:          # Plex restarting is no news: one line, not a traceback
        log.warning("plex poll: %s", _err_text(e))


@app.post("/api/webhook/plex")
async def plex_native_webhook(request: Request):
    """Native Plex webhook (Plex Pass): multipart form with a `payload` JSON field.
    Same shared secret as the Tautulli hook (`?secret=`) — without it anyone who can
    reach the server could mark anything watched for any mapped user."""
    check_webhook_secret(request)
    form = await request.form()
    try:
        p = json.loads(form.get("payload", "{}"))
    except (ValueError, TypeError):
        p = None
    if not isinstance(p, dict):
        raise HTTPException(400, "bad payload")
    if p.get("event") != "media.scrobble":
        return {"ok": True, "ignored": p.get("event")}
    return await run_in_threadpool(_plex_scrobble, p)


def _webhook_play(account, mtype, tmdb_id, season=None, number=None):
    """Record one play a webhook reported. True when it was a new watch."""
    catalogue_plex_item(mtype, tmdb_id)
    with db(write=True) as con:
        u = con.execute("SELECT id FROM users WHERE plex_username=? COLLATE NOCASE", (account,)).fetchone()
        if mtype == "episode":
            tmdb_id = show_alias(con, tmdb_id)
        return bool(u) and record_webhook_watch(con, u["id"], mtype, tmdb_id, season, number)


def _webhook_user(account, always=False):
    """Whether this Plex account is someone here. Notes that Plex got in touch, if so (or
    `always`)."""
    with db() as con:
        u = con.execute("SELECT id FROM users WHERE plex_username=? COLLATE NOCASE", (account,)).fetchone()
        if u or always:
            mark_webhook(con, account)
    return bool(u)


def _plex_scrobble(p):
    account = ((p.get("Account") or {}).get("title") or "").strip()
    md = p.get("Metadata") or {}
    if not _webhook_user(account):
        return {"ok": False, "reason": f"no user mapped to plex account {account}"}
    with db() as con:
        token = plex_owner_token(con)
    if md.get("type") == "movie":
        tid = None
        for g in (md.get("Guid") or []):
            mm = re.match(r"tmdb://(\d+)", g.get("id", ""))
            if mm:
                tid = int(mm.group(1))
        if not tid and token:
            tid = plex_tmdb_id(md.get("ratingKey"), token)
        return {"ok": _webhook_play(account, "movie", tid)}
    if md.get("type") == "episode":
        tid = plex_tmdb_id(md.get("grandparentRatingKey"), token) if token else None
        if not tid:
            r = tmdb("/search/tv", query=md.get("grandparentTitle", ""))
            tid = r["results"][0]["id"] if r and r.get("results") else None
        return {"ok": _webhook_play(account, "episode", tid, int(md.get("parentIndex") or 0),
                                    int(md.get("index") or 0))}
    return {"ok": False, "reason": "unhandled type"}


# ---------------------------------------------------------------- plex (tautulli webhook)

@app.post("/api/webhook/tautulli")
def tautulli(request: Request, body=Depends(json_body)):
    check_webhook_secret(request)
    account = str(body.get("user") or "").strip()
    mtype = body.get("media_type")
    if not _webhook_user(account, always=True):
        return {"ok": False, "reason": f"no user mapped to plex account {account}"}
    # an episode's own guid can carry the episode's TMDB id; the show's is the one that counts
    keys = ("grandparent_guid", "grandparent_guids", "guids", "guid") if mtype == "episode" else ("guids", "guid")
    m = re.search(r"tmdb://(\d+)", " ".join(str(body.get(k) or "") for k in keys))
    tmdb_id = int(m.group(1)) if m else None
    if mtype == "movie":
        if not tmdb_id:
            r = tmdb("/search/movie", query=body.get("title", ""), year=body.get("year"))
            tmdb_id = r["results"][0]["id"] if r and r.get("results") else None
        if not tmdb_id:
            return {"ok": False, "reason": "movie not matched"}
        _webhook_play(account, "movie", tmdb_id)
        return {"ok": True, "marked": f"movie {tmdb_id}"}
    if mtype == "episode":
        season, number = int_or_400(body.get("season") or 0, "season"), int_or_400(body.get("episode") or 0, "episode")
        if not tmdb_id:
            r = tmdb("/search/tv", query=body.get("grandparent_title", ""))
            tmdb_id = r["results"][0]["id"] if r and r.get("results") else None
        if not tmdb_id or not number:
            return {"ok": False, "reason": "episode not matched"}
        _webhook_play(account, "episode", tmdb_id, season, number)
        with db() as con:
            tmdb_id = show_alias(con, tmdb_id)
        return {"ok": True, "marked": f"s{season}e{number} of {tmdb_id}"}
    return {"ok": False, "reason": f"unhandled media_type {mtype}"}


# ---------------------------------------------------------------- overseerr (requests)

def overseerr_cfg(con):
    return setting(con, "overseerr_url"), setting(con, "overseerr_key")


OVERSEERR_STATUS = {1: "none", 2: "pending", 3: "processing", 4: "partial", 5: "available"}
SEASON_PRIO = {"none": 0, "pending": 1, "processing": 2, "partial": 3, "downloading": 4, "available": 5}
_ov_user_cache = {"at": 0, "map": {}}


def overseerr_user_id(url, key, plex_username):
    """Match a Marquee user's Plex username -> Overseerr user id, or None when Overseerr has
    nobody by that name. Cached 1h, but a name that isn't there is asked about again after a
    minute, so someone just added can request. Raises httpx.HTTPError or ValueError when
    Overseerr can't say: that must never read as "nobody"."""
    name, age = plex_username.lower(), time.time() - _ov_user_cache["at"]
    if age > 3600 or (age > 60 and name not in _ov_user_cache["map"]):
        users, size = {}, 100
        for page in range(20):
            r = _http.get(f"{url}/api/v1/user", params={"take": size, "skip": page * size},
                          headers={"X-Api-Key": key}, timeout=15)
            r.raise_for_status()
            d = r.json()
            if not isinstance(d, dict) or not isinstance(d.get("results"), list):
                raise ValueError("not a list of users")
            users.update({u["plexUsername"].lower(): u["id"] for u in d["results"] if u.get("plexUsername")})
            if len(d["results"]) < size:
                break
        _ov_user_cache.update(at=time.time(), map=users)
    return _ov_user_cache["map"].get(name)


# why someone can't request: (what Settings says, what a refused request says)
REQUESTER_PROBLEMS = {
    "plex_not_linked": ("Link your Plex account first.",
                        "Link your Plex account in Settings to request this."),
    "not_in_overseerr": ("Your Plex account isn't set up in Overseerr. Ask the server's owner to add it.",
                         "Your Plex account isn't set up in Overseerr yet. Ask the server's owner to add it."),
    "unavailable": ("Overseerr isn't answering. Try again in a minute.",
                    "Overseerr isn't answering. Try again in a minute."),
}


def overseerr_requester(url, key, plex_username):
    """(Overseerr user id, None), or (None, a REQUESTER_PROBLEMS key). A request sent without
    a user is filed under the API key's owner and approved on the spot, so there is no
    falling back to that."""
    if not plex_username:
        return None, "plex_not_linked"
    try:
        oid = overseerr_user_id(url, key, plex_username)
    except (httpx.HTTPError, ValueError) as e:
        log.warning("overseerr users: %s", _err_text(e))
        return None, "unavailable"
    return (oid, None) if oid else (None, "not_in_overseerr")


@app.get("/api/overseerr/me")
def overseerr_me(user=Depends(current_user)):
    """The Overseerr account this Marquee user maps to (via Plex identity). When there is
    none, `problem` says which of REQUESTER_PROBLEMS it is and `reason` says it in words."""
    with db() as con:
        url, key = overseerr_cfg(con)
        u = con.execute("SELECT plex_username FROM users WHERE id=?", (user["id"],)).fetchone()
    if not url or not key:
        return {"enabled": False}
    plex = u["plex_username"] if u else None
    _, problem = overseerr_requester(url, key, plex)
    if problem:
        return {"enabled": True, "linked": False, "problem": problem, "reason": REQUESTER_PROBLEMS[problem][0]}
    return {"enabled": True, "linked": True, "account": plex}


def _dl_progress(items):
    """(average percent, first ETA) over some in-flight downloads."""
    ps, eta = [], None
    for x in items:
        sz, left = x.get("size") or 0, x.get("sizeLeft") or 0
        if sz:
            ps.append(100 * (sz - left) / sz)
        eta = eta or x.get("timeLeft")
    return round(sum(ps) / len(ps)) if ps else 0, eta


@app.get("/api/request/status/{item_type}/{tmdb_id}")
def request_status(item_type: str, tmdb_id: int, user=Depends(current_user)):
    with db() as con:
        url, key = overseerr_cfg(con)
    if not url or not key:
        return {"enabled": False}
    kind = "movie" if item_type == "movie" else "tv"
    try:
        r = _http.get(f"{url}/api/v1/{kind}/{tmdb_id}", headers={"X-Api-Key": key}, timeout=15)
        r.raise_for_status()
        d = r.json()
        info = d.get("mediaInfo") or {}
        status = OVERSEERR_STATUS.get(info.get("status", 1), "none")
        out = {"enabled": True, "status": status}
        # download progress from Sonarr/Radarr (via Overseerr). Only genuinely in-flight
        # grabs count — Sonarr also lists "warning"/"queued"/"completed" items (e.g. a stuck
        # upgrade for an episode that already hasFile) which must NOT read as "downloading".
        dl = info.get("downloadStatus") or []
        active = [x for x in dl if x.get("status") == "downloading" and (x.get("sizeLeft") or 0) > 0]
        if active:
            progress, eta = _dl_progress(active)
            out["download"] = {"active": len(active), "progress": progress, "eta": eta}
        if kind == "tv":
            season_status = {s["seasonNumber"]: OVERSEERR_STATUS.get(s.get("status", 1), "none")
                             for s in (info.get("seasons") or [])}
            # A just-approved season isn't reflected in mediaInfo.seasons yet, so fold in the
            # request state — otherwise a requested season reads "none", looks un-requested,
            # and the user re-requests it (Overseerr request enum: 1=pending, 2=approved).
            REQ_SEASON = {1: "pending", 2: "processing"}
            for rq in (info.get("requests") or []):
                rst = REQ_SEASON.get(rq.get("status"))
                if not rst:
                    continue
                for s in (rq.get("seasons") or []):
                    sn = s.get("seasonNumber")
                    if sn is not None and SEASON_PRIO.get(rst, 0) > SEASON_PRIO.get(season_status.get(sn, "none"), 0):
                        season_status[sn] = rst
            # per-season download progress, keyed off the Sonarr episode.seasonNumber
            dl_by_season = {}
            for x in active:
                sn = (x.get("episode") or {}).get("seasonNumber")
                if sn is not None:
                    dl_by_season.setdefault(sn, []).append(x)
            seasons = []
            for s in d.get("seasons", []):
                sn = s.get("seasonNumber", 0)
                if sn <= 0:
                    continue
                row = {"number": sn, "episodes": s.get("episodeCount", 0),
                       "status": season_status.get(sn, "none")}
                if sn in dl_by_season:
                    row["status"] = "downloading"
                    row["progress"], eta = _dl_progress(dl_by_season[sn])
                    if eta:
                        row["eta"] = eta
                seasons.append(row)
            out["seasons"] = seasons
        return out
    except (httpx.HTTPError, ValueError):
        return {"enabled": True, "status": "unknown"}


def _overseerr_failed(e):
    """What to tell whoever asked. Overseerr's own words when it refused (a request limit,
    say), as a 400 because the web app replaces the text of a 5xx with its own."""
    log.warning("overseerr: %s", _err_text(e))
    if isinstance(e, httpx.HTTPStatusError) and e.response.status_code < 500:
        try:
            why = str(e.response.json().get("message") or "")[:200]
        except (ValueError, AttributeError):
            why = ""
        return HTTPException(400, f"Overseerr refused: {why}" if why else "Overseerr refused the request.")
    return HTTPException(504, "Overseerr isn't answering. Try again in a minute.")


@app.post("/api/request")
def make_request(user=Depends(current_user), body=Depends(json_body)):
    item_type, tmdb_id = body.get("item_type"), int_or_400(body.get("item_id"), "item_id")
    if item_type not in ("show", "movie"):
        raise HTTPException(400, "item_type must be show or movie")
    seasons = body.get("seasons")
    if seasons == []:        # nothing ticked must never mean every season
        raise HTTPException(400, "Pick at least one season.")
    with db() as con:
        url, key = overseerr_cfg(con)
        u = con.execute("SELECT plex_username FROM users WHERE id=?", (user["id"],)).fetchone()
    if not url or not key:
        raise HTTPException(400, "Overseerr isn't configured")
    payload = {"mediaType": "movie" if item_type == "movie" else "tv", "mediaId": tmdb_id}
    if item_type == "show":
        payload["seasons"] = seasons or "all"     # list of season numbers or "all"
    payload["userId"], problem = overseerr_requester(url, key, u["plex_username"] if u else None)
    if problem:      # always a 400: the web app replaces the text of a 5xx with its own
        raise HTTPException(400, REQUESTER_PROBLEMS[problem][1])
    try:
        r = httpx.post(f"{url}/api/v1/request", json=payload, headers={"X-Api-Key": key}, timeout=20)
        if r.status_code in (202, 409):      # 202: every season asked for is already in
            return {"ok": True, "status": "already requested"}
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise _overseerr_failed(e)
    return {"ok": True, "status": "requested"}


REQ_STATUS_LABEL = {1: "Waiting for approval", 2: "Approved", 3: "Declined", 4: "Failed", 5: "Completed"}


def _fmt_bytes(n):
    try:
        n = float(n or 0)
    except (TypeError, ValueError):
        return None
    if n <= 0:
        return None
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit in ("GB", "TB") else f"{n:.0f} {unit}"
        n /= 1024


def _res_label(r):
    r = str(r or "").lower()
    return {"4k": "4K", "2160": "4K", "1080": "1080p", "720": "720p", "576": "576p", "480": "480p",
            "sd": "SD"}.get(r, r.upper() if r else None)


def plex_file_details(rating_key, kind):
    """What's actually on Plex, at a glance: resolution, codecs, HDR, size. For a show,
    the most common resolution across its episodes and the total size."""
    with db() as con:
        token = plex_owner_token(con)
    if not token or not rating_key:
        return None
    try:
        if kind == "movie":
            md = (plex_get(f"/library/metadata/{rating_key}", token).get("MediaContainer") or {}).get("Metadata") or []
            medias = (md[0].get("Media") or []) if md else []
            if not medias:
                return None
            m = max(medias, key=lambda x: int(x.get("bitrate") or 0))
            parts = m.get("Part") or [{}]
            streams = parts[0].get("Stream") or []
            hdr = any(s.get("streamType") == 1 and (s.get("DOVIPresent") or "hdr" in str(s.get("displayTitle", "")).lower()
                                                     or s.get("colorTrc") in ("smpte2084", "arib-std-b67"))
                      for s in streams)
            return {"resolution": _res_label(m.get("videoResolution")),
                    "video": (m.get("videoCodec") or "").upper() or None,
                    "audio": " ".join(x for x in [(m.get("audioCodec") or "").upper(),
                                                  {1: "mono", 2: "stereo", 6: "5.1", 8: "7.1"}.get(int(m.get("audioChannels") or 0))] if x) or None,
                    "hdr": "Dolby Vision" if any(s.get("DOVIPresent") for s in streams) else ("HDR" if hdr else None),
                    "container": (m.get("container") or "").upper() or None,
                    "size": _fmt_bytes(sum(int(p.get("size") or 0) for p in parts)),
                    "bitrate": f"{round(int(m.get('bitrate') or 0) / 1000, 1)} Mbps" if m.get("bitrate") else None,
                    "copies": len(medias)}
        leaves = (plex_get(f"/library/metadata/{rating_key}/allLeaves", token).get("MediaContainer") or {}).get("Metadata") or []
        if not leaves:
            return None
        res, size = {}, 0
        for ep in leaves:
            for m in (ep.get("Media") or [])[:1]:
                lbl = _res_label(m.get("videoResolution"))
                if lbl:
                    res[lbl] = res.get(lbl, 0) + 1
                size += sum(int(p.get("size") or 0) for p in (m.get("Part") or []))
        top = max(res, key=res.get) if res else None
        return {"resolution": top, "mixed": len(res) > 1, "episodes": len(leaves), "size": _fmt_bytes(size)}
    except Exception as e:  # noqa: BLE001
        log.info("plex file details failed: %s", e)
        return None


@app.get("/api/request/detail/{item_type}/{tmdb_id}")
def request_detail(item_type: str, tmdb_id: int, user=Depends(current_user)):
    """Everything behind a film's or show's request pill: who asked and when, what's
    downloading (the release name says the quality), and what's on Plex now."""
    with db() as con:
        url, key = overseerr_cfg(con)
        me = con.execute("SELECT plex_username FROM users WHERE id=?", (user["id"],)).fetchone()
    if not url or not key:
        return {"enabled": False}
    kind = "movie" if item_type == "movie" else "tv"
    try:
        r = _http.get(f"{url}/api/v1/{kind}/{tmdb_id}", headers={"X-Api-Key": key}, timeout=15)
        r.raise_for_status()
        d = r.json()
    except (httpx.HTTPError, ValueError):
        return {"enabled": True, "unavailable": True}
    info = d.get("mediaInfo") or {}
    mine = ((me["plex_username"] if me else "") or "").lower()
    reqs = []
    for rq in info.get("requests") or []:
        by = rq.get("requestedBy") or {}
        is_mine = bool(mine) and (by.get("plexUsername") or "").lower() == mine
        reqs.append({"id": rq.get("id"), "status": REQ_STATUS_LABEL.get(rq.get("status"), "Requested"),
                     "requested_by": by.get("displayName") or by.get("plexUsername") or by.get("username"),
                     "created_at": rq.get("createdAt"), "is4k": bool(rq.get("is4k")),
                     "seasons": sorted(s.get("seasonNumber") for s in (rq.get("seasons") or []) if s.get("seasonNumber")),
                     "mine": is_mine, "can_delete": bool(user["is_admin"]) or is_mine})
    downloads = []
    for x in info.get("downloadStatus") or []:
        sz, left = x.get("size") or 0, x.get("sizeLeft") or 0
        ep = x.get("episode") or {}
        downloads.append({"title": x.get("title"), "status": x.get("status"), "size": _fmt_bytes(sz),
                          "progress": round(100 * (sz - left) / sz) if sz else None, "eta": x.get("timeLeft"),
                          "season": ep.get("seasonNumber"), "episode": ep.get("episodeNumber")})
    status = OVERSEERR_STATUS.get(info.get("status", 1), "none")
    file = plex_file_details(info.get("ratingKey"), item_type) if status in ("available", "partial") else None
    return {"enabled": True, "status": status, "requests": reqs, "downloads": downloads, "file": file}


@app.post("/api/request/{request_id}/delete")
def request_delete(request_id: int, user=Depends(current_user)):
    """Withdraw a film or show request in Overseerr (what's already on Plex stays)."""
    with db() as con:
        url, key = overseerr_cfg(con)
        me = con.execute("SELECT plex_username FROM users WHERE id=?", (user["id"],)).fetchone()
    if not url or not key:
        raise HTTPException(400, "Overseerr isn't configured")
    try:
        r = _http.get(f"{url}/api/v1/request/{request_id}", headers={"X-Api-Key": key}, timeout=15)
        r.raise_for_status()
        by = (r.json().get("requestedBy") or {}).get("plexUsername") or ""
        if not user["is_admin"] and (not me or not me["plex_username"] or by.lower() != me["plex_username"].lower()):
            raise HTTPException(403, "only the person who asked for it (or an admin) can delete it")
        r = httpx.delete(f"{url}/api/v1/request/{request_id}", headers={"X-Api-Key": key}, timeout=15)
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise _overseerr_failed(e)
    return {"ok": True}


@app.get("/api/request/config")
def request_config(user=Depends(current_user)):
    with db() as con:
        url, key = overseerr_cfg(con)
    return {"enabled": bool(url and key), "url": url or None}


# ---------------------------------------------------------------- book requests (Shelfmark)
#
# Shelfmark finds ebooks through Prowlarr, downloads them with the household's download
# client and drops them into Calibre's ingest folder. Marquee talks to it server-side only
# (it has no login of its own), behind Marquee's login, the way Overseerr requests work.
# The URL is an admin setting (`shelfmark_url`), never in code.
#
# A request is a persisted job: find copies (Prowlarr fans out to every indexer, which
# takes half a minute to two), rank them, queue the best, follow it to Calibre. When a
# copy fails (stalled, a format Calibre can't import) it falls back to near-best copies,
# up to three tries; after that the requester picks a copy from the list.

SM_MAX_TRIES = 3
SM_FALLBACK_WINDOW = 3.0          # only fall back to copies within this many points of the best
SM_STALL_MINUTES = 12             # "Stalled" this long counts as a failed copy
SM_DEAD_MINUTES = 3               # …or this long when it's stalled with no seeders at all
SM_LOST_MINUTES = 3               # a queued copy Shelfmark no longer lists
SM_TICK = 2                       # the goal is request to "In Calibre" in 30 s
SM_DCC_STALL_SECONDS = 25         # an IRC bot that hasn't started sending by now: try another bot
# Asked first, on their own: IRCHighway #ebooks answers in ~10 s and a bot sends the file in
# seconds (2026-12-10: 13 MB EPUB in Calibre 9 s after queueing). Prowlarr alone takes minutes.
SM_FAST_SOURCES = ("irc",)
# Asked on their own when nothing else has a good copy: LibGen has new ebooks long before
# anyone seeds a torrent, but downloads at ~35 KB/s.
SM_DIRECT_SOURCES = ("libgen",)

_SM_STOP = {"the", "a", "an", "of", "and", "or", "in", "on", "to", "for", "with", "by", "at", "from", "de", "la", "le"}
_SM_JARGON = {"epub", "mobi", "azw", "azw3", "pdf", "txt", "ebook", "ebooks", "book", "retail", "kindle", "edition",
              "ed", "english", "eng", "true", "scan", "ocr", "fixed", "converted", "repack", "by", "novel",
              "illustrated", "annotated", "unabridged", "version"}
_SM_AUDIO_FMT = {"m4b", "mp3", "cbz", "cbr", "flac", "aac"}
_SM_BUNDLE = re.compile(r"\b(collection|box ?set|boxed set|omnibus|complete series|books? \d+ ?(-|to) ?\d+|"
                        r"\d+ (novels|editions|versions|books)|trilogy|series|pack)\b")


def _sm_words(s):
    return [w for w in re.split(r"[^\w]+|_", (s or "").lower()) if w]


def sm_main_title(title):
    """The title without its subtitle: "Frankenstein; or, The Modern Prometheus" -> "Frankenstein"."""
    head = re.split(r"[:;(\[]|,\s*or\b|\s+-\s+", title or "", flags=re.I)[0].strip()
    return head or (title or "")


def _sm_key_words(s):
    return [w for w in _sm_words(sm_main_title(s)) if w not in _SM_STOP and (len(w) > 1 or w.isdigit())]


def sm_release_format(rel):
    f = (rel.get("format") or "").lower()
    if f:
        return f
    m = re.search(r"\b(epub|azw3|mobi|pdf|cbz|cbr|m4b|mp3)\b", (rel.get("title") or "").lower())
    return m.group(1) if m else ""


def sm_score_release(rel, title, authors):
    """How well a release fits the book as an ebook, or None when it's clearly wrong (an
    audiobook, a film, another book). Ported from Folio's scorer (Shelfmark.kt), which was
    tuned on real Prowlarr results; Prowlarr's own order is by indexer, not relevance."""
    t = (rel.get("title") or "").lower()
    tw = set(_sm_words(t))
    want = _sm_key_words(title)
    if not want:
        return None
    hit = sum(1 for w in want if w in tw) / len(want)
    if hit < 0.75:
        return None
    fmt = sm_release_format(rel)
    if fmt in _SM_AUDIO_FMT:
        return None
    if re.search(r"audio ?book|\bunabridged\b|\bnarrated\b|\b(64|128|192|256)\s?kbps\b", t):
        return None
    size = int(rel.get("size_bytes") or 0)
    if size > 80_000_000 or 0 < size <= 40_000:
        return None
    s = hit * 4
    s += {"epub": 6.0, "azw3": 3.0, "mobi": 3.0, "pdf": 1.0, "": 1.5}.get(fmt, -2.0)
    first = (authors or [None])[0]
    surname = (_sm_words(first) or [None])[-1] if first else None
    if surname:
        # IRC releases keep the author out of the title and in extra.author
        by = set(_sm_words((rel.get("extra") or {}).get("author") or "")) if isinstance(rel.get("extra"), dict) else set()
        s += 3.0 if (surname in tw or surname in by) else -1.5
    if re.search(r"\bretail\b", t):
        s += 0.5
    # omnibuses and packs aren't the book you asked for, unless you asked for one
    if _SM_BUNDLE.search(t) and not _SM_BUNDLE.search((title or "").lower()):
        s -= 4
    # real words beyond the title and author usually mean another book ("Dune Messiah");
    # release jargon and the scene group's tag don't count
    bare = set(_sm_words(re.sub(r"-[a-z0-9]+\s*$", "", t)))
    author_words = set(_sm_words(", ".join(authors or [])))
    extra = [w for w in bare - set(want) - _SM_STOP - _SM_JARGON - author_words if len(w) > 2 and not w.isdigit()]
    s -= min(len(extra), 8) * 2.0
    if re.search(r"\b(summary|study guide|workbook|sparknotes)\b", t):
        s -= 6
    seeds = rel.get("seeders")
    if seeds is None:
        # an IRC bot sends the whole file in seconds; LibGen never stalls but crawls
        s += {"usenet": 2.0, "dcc": 5.0, "http": 3.0, "https": 3.0}.get(rel.get("protocol"), 0.0)
    elif int(seeds) == 0:
        s -= 5
    else:
        s += min(math.log(int(seeds) + 1) / math.log(2), 5.0)
    return s


def sm_rank_releases(releases, title, authors):
    """Acceptable releases, best first, as (score, release)."""
    scored = [(sm_score_release(r, title, authors), r) for r in releases]
    scored = [(s, r) for s, r in scored if s is not None]
    scored.sort(key=lambda x: (-x[0], -int(x[1].get("seeders") or 0)))
    return scored


def sm_looks_like_ebook(rel):
    """Loose filter for copies offered by hand: not a film, audiobook or comic, ebook-sized."""
    t = (rel.get("title") or "").lower()
    if sm_release_format(rel) in _SM_AUDIO_FMT:
        return False
    if re.search(r"audio ?book|\b(m4b|mp3|cbr|cbz|xvid|x264|h264|hevc|brrip|bluray|webrip|1080p|720p|480p)\b", t):
        return False
    size = int(rel.get("size_bytes") or 0)
    return size == 0 or 20_000 <= size <= 80_000_000


def sm_cover_url(rel_url):
    """Shelfmark proxies covers as /api/covers/<key>?url=<base64 of the original>. Hand out
    the original (Open Library's public cover) so clients never need to reach Shelfmark."""
    if not rel_url:
        return None
    if rel_url.startswith("http"):
        return rel_url
    m = re.search(r"[?&]url=([^&]+)", rel_url)
    if not m:
        return None
    try:
        raw = m.group(1)
        out = base64.b64decode(raw + "=" * (-len(raw) % 4)).decode()
        return out if out.startswith("https://") else None
    except (ValueError, UnicodeDecodeError):
        return None


def shelfmark_url(con=None):
    return (setting(con, "shelfmark_url") or "").rstrip("/") or None


def _sm_json(text):
    # Shelfmark's JSON carries raw control characters inside strings
    return json.loads("".join(ch if ch >= " " else " " for ch in (text or "")) or "{}")


def sm_call(method, path, base=None, timeout=20, **kw):
    base = base or shelfmark_url()
    if not base:
        raise HTTPException(400, "Book requests aren't set up")
    r = (_http if method == "GET" else httpx).request(method, base + path, timeout=timeout, **kw)
    r.raise_for_status()
    return _sm_json(r.text) if r.content else {}


def _sm_cancel_task(task_id, base=None):
    """Best effort: a download Shelfmark no longer knows, or can't be reached about, is let go."""
    try:
        sm_call("DELETE", f"/api/download/{task_id}/cancel", base=base, timeout=15)
    except Exception as e:  # noqa: BLE001
        log.info("shelfmark cancel of %s failed: %s", task_id, e)


def sm_search(query, base=None):
    """Shelfmark's metadata search (Open Library), retried once — it sometimes answers
    empty the first time — and without the "Summary of …" spam unless that was asked for."""
    params = {"query": query.strip(), "limit": 24, "content_type": "ebook"}
    books = []
    for _ in range(2):
        books = (sm_call("GET", "/api/metadata/search", base=base, timeout=30, params=params) or {}).get("books") or []
        if books:
            break
    guides = re.search(r"summary|guide|study", query, re.I)
    out, seen = [], set()
    for b in books:
        t = b.get("title") or ""
        if not b.get("provider_id") or not t:
            continue
        if not guides and re.search(r"^(summary|study guide|workbook|analysis)\b|\bsummary of\b", t, re.I):
            continue
        key = (_book_key(sm_main_title(t)), ((_sm_words((b.get("authors") or [""])[0]) or [""])[-1]))
        if key in seen:          # Open Library lists every edition and translation as its own work
            continue
        seen.add(key)
        out.append({"provider": b.get("provider") or "openlibrary", "provider_id": b["provider_id"],
                    "title": t, "authors": b.get("authors") or [], "year": b.get("publish_year") or None,
                    "cover": sm_cover_url(b.get("cover_url"))})
    return out


def _sm_row(r, viewer_id=None, with_choices=False):
    d = {k: r[k] for k in ("id", "user_id", "book_id", "provider_id", "title", "author", "year", "cover",
                           "state", "message", "attempts", "created_at", "updated_at", "finished_at")}
    d["progress"] = round(r["progress"] or 0)
    d["requested_by"] = r["requested_by"]
    d["mine"] = viewer_id is not None and r["user_id"] == viewer_id
    rel = json.loads(r["release"]) if r["release"] else None
    d["copy"] = {"title": rel.get("title"), "size": rel.get("size"), "format": sm_release_format(rel) or None,
                 "seeders": rel.get("seeders")} if rel else None
    if with_choices:
        tried = set(json.loads(r["tried"] or "[]"))
        d["choices"] = [{"source_id": c["source_id"], "title": c.get("title"), "size": c.get("size"),
                         "format": sm_release_format(c) or None, "seeders": c.get("seeders"),
                         "indexer": c.get("indexer"), "score": c.get("_score"),
                         "tried": c["source_id"] in tried, "recommended": c.get("_score") is not None}
                        for c in json.loads(r["candidates"] or "[]")]
    return d


def _sm_set(con, rid, **fields):
    fields["updated_at"] = datetime.now().isoformat()
    con.execute("UPDATE book_requests SET %s WHERE id=?" % ",".join(f"{k}=?" for k in fields),
                (*fields.values(), rid))


class RequestChanged(Exception):
    """The request was cancelled, retried or removed while the downloader was being asked."""


def _sm_update(req, **fields):
    """Write to a request only if nobody has touched it since `req` was read. Talking to the
    downloader takes seconds, and a cancel in that time has to win."""
    with db(write=True) as con:
        cur = con.execute("SELECT state, task_id FROM book_requests WHERE id=?", (req["id"],)).fetchone()
        if not cur or (cur["state"], cur["task_id"]) != (req["state"], req["task_id"]):
            return False
        _sm_set(con, req["id"], **fields)
        return True


def _sm_queue(req, rel, base, **extra):
    """Hand one copy to Shelfmark. Its queue id is the release's source_id. Never called with
    a transaction open: Shelfmark can take half a minute to answer."""
    body = {k: v for k, v in rel.items() if not k.startswith("_")}
    body.update({"author": req["author"] or "", "year": str(req["year"] or ""), "content_type": "ebook"})
    if req["cover"]:
        body["preview"] = req["cover"]
    res = sm_call("POST", "/api/releases/download", base=base, timeout=30, json=body)
    if (res or {}).get("status") != "queued":
        raise RuntimeError((res or {}).get("error") or "Shelfmark didn't queue it")
    tried = json.loads(req["tried"] or "[]") + [rel["source_id"]]
    if not _sm_update(req, **{"state": "downloading", "task_id": rel["source_id"], "release": json.dumps(body),
                              "tried": json.dumps(tried), "attempts": (req["attempts"] or 0) + 1, "progress": 0,
                              "message": "Queued", "stalled_since": None, "lost_since": None,
                              "queued_at": datetime.now().isoformat(), **extra}):
        _sm_cancel_task(rel["source_id"], base)
        raise RequestChanged


# ---- what's already in Calibre ----------------------------------------------------
# Calibre-Web's OPDS catalogue, read with a view-only account (`calibre_url`,
# `calibre_user`, `calibre_password` in settings, all admin-set), so a book that came
# in some other way (the Palma, a manual import) shows "In Calibre" instead of offering
# a request. Calibre-Web-Automated trusts each file's own metadata, so titles can
# arrive mangled (author and title swapped); the match is on title and author together.

_CAL_TTL = 300
_cal_cache = {}
_ATOM = "{http://www.w3.org/2005/Atom}"


def calibre_cfg(con=None):
    url = (setting(con, "calibre_url") or "").rstrip("/")
    return (url, setting(con, "calibre_user") or "", setting(con, "calibre_password") or "") if url else None


_cal_down = {"until": 0.0}


def _calibre_search(query, cfg):
    key, now = (cfg[0], query.lower()), time.time()
    hit = _cal_cache.get(key)
    if hit and now - hit[0] < _CAL_TTL:
        return hit[1]
    for k in [k for k, (at, _) in list(_cal_cache.items()) if now - at >= _CAL_TTL]:
        _cal_cache.pop(k, None)
    url, user, pw = cfg
    r = _http.get(f"{url}/opds/search/{urllib.parse.quote(query, safe='')}",
                  auth=(user, pw) if user else None, timeout=10)
    r.raise_for_status()
    out = []
    for e in ET.fromstring(r.content).iter(_ATOM + "entry"):
        title = (e.findtext(_ATOM + "title") or "").strip()
        authors = [(a.findtext(_ATOM + "name") or "").strip() for a in e.findall(_ATOM + "author")]
        cid, formats, size = None, [], 0
        for ln in e.findall(_ATOM + "link"):
            href = ln.get("href") or ""
            m = re.search(r"/opds/(?:download|cover|thumb)/(\d+)", href)
            if m and cid is None:
                cid = int(m.group(1))
            if "acquisition" in (ln.get("rel") or ""):
                fm = re.search(r"/opds/download/\d+/([a-z0-9]+)", href)
                if fm:
                    formats.append(fm.group(1).upper())
                size += int(ln.get("length") or 0)
        out.append({"id": cid, "title": title, "authors": [a for a in authors if a],
                    "formats": formats, "size": _fmt_bytes(size)})
    _cal_cache[key] = (time.time(), out)
    return out


def calibre_match(title, author, cfg=None):
    """The Calibre copy of a book, or None. All of the book's main-title words and the
    author's surname have to turn up in the entry's title and authors put together."""
    cfg = cfg or calibre_cfg()
    want = _sm_key_words(title or "")
    if not cfg or not want:
        return None
    first = (author or "").split(",")[0].strip()
    surname = (_sm_words(first) or [""])[-1]
    # a subtitle with real words names a particular book: "Dungeon Crawler Carl: The Gate
    # of the Feral Gods" is book 4, not the first one, whose title also starts that way
    sub = [w for w in set(_sm_words(title)) - set(_sm_words(sm_main_title(title))) - _SM_STOP - _SM_JARGON
           if len(w) > 2 and not w.isdigit()]
    # by title first; then by the author, for copies whose metadata came in mangled
    queries = [sm_main_title(title)] + ([surname] if surname and len(surname) > 2 else [])
    for q in queries:
        if time.time() < _cal_down["until"]:
            return None
        try:
            found = _calibre_search(q, cfg)
        except (httpx.HTTPError, ET.ParseError) as e:
            log.info("calibre lookup failed: %s", _err_text(e) if isinstance(e, httpx.HTTPError) else e)
            _cal_down["until"] = time.time() + 60     # a dozen results shouldn't each wait it out
            return None
        hit = _calibre_pick(found, want, surname, first, sub)
        if hit:
            return hit
    return None


def _calibre_pick(entries, want, surname, first, sub=()):
    for en in entries:
        words = set(_sm_words(en["title"] + " " + " ".join(en["authors"])))
        if sub and sum(1 for w in sub if w in words) < 0.6 * len(sub):
            continue
        if all(w in words for w in want) and (not surname or surname in words):
            # not a different book that merely contains the title ("Dune Messiah")
            extra = set(_sm_words(sm_main_title(en["title"]))) - set(want) - _SM_STOP \
                - set(_sm_words(first)) - _SM_JARGON
            if len([w for w in extra if len(w) > 2 and not w.isdigit()]) <= 1:
                return {"id": en["id"], "title": en["title"], "authors": en["authors"],
                        "formats": en.get("formats") or [], "size": en.get("size")}
    return None


_sm_finding = set()
_sm_lock = threading.Lock()


def _sm_get_releases(base, params, timeout=240):
    return (sm_call("GET", "/api/releases", base=base, timeout=timeout, params=params) or {}).get("releases") or []


def sm_find_releases(base, params, title, authors, refresh=False):
    """Every copy worth considering, fastest sources first. IRC answers in seconds; when it
    has a good copy, Prowlarr's minutes-long search is skipped. Otherwise all sources
    together, then the direct ones (LibGen) on their own, so a slow Prowlarr can't starve
    them. `refresh` asks IRC afresh: Shelfmark caches even an empty IRC answer for 30 days."""
    rels, seen = [], set()

    def merge(found):
        for r in found:
            sid = r.get("source_id") or ""
            if not sid or sid not in seen:
                seen.add(sid)
                rels.append(r)

    for src in SM_FAST_SOURCES:
        try:
            merge(_sm_get_releases(base, {**params, "source": src, **({"expand_search": "true"} if refresh else {})}, timeout=60))
        except Exception as e:  # noqa: BLE001 — IRC down or slow just means the slow path
            log.info("book search: %s failed: %s", src, e)
    if sm_rank_releases(rels, title, authors):
        return rels
    # Shelfmark's server drops a long-running request (~100 s) while Prowlarr is still
    # fanning out, but keeps going and caches the answer: asking again gets it fast.
    combined, first_error = [], None
    for attempt in range(3):
        try:
            combined = _sm_get_releases(base, params)
            break
        except httpx.TransportError as e:
            if attempt == 2:
                first_error = e
            else:
                time.sleep(10 * (attempt + 1))
        except httpx.HTTPStatusError as e:   # an indexer timing out: the direct sources may still have it
            first_error = e
            break
    if first_error is None and not combined:
        # Some indexers file ebooks under Other (8000), not Books (7000), and
        # Shelfmark's own auto-expand is skipped whenever any indexer times out.
        try:
            try:
                combined = _sm_get_releases(base, {**params, "expand_search": "true"})
            except (httpx.RemoteProtocolError, httpx.ReadTimeout):
                time.sleep(10)        # dropped while still searching: the answer is cached
                combined = _sm_get_releases(base, {**params, "expand_search": "true"})
        except httpx.HTTPStatusError:
            pass
        except httpx.TransportError as e:    # the direct sources may still have it
            first_error = e
    merge(combined)
    if sm_rank_releases(rels, title, authors):
        return rels
    for src in SM_DIRECT_SOURCES:
        try:
            merge(_sm_get_releases(base, {**params, "source": src}, timeout=120))
        except Exception as e:  # noqa: BLE001
            log.info("book search: %s failed: %s", src, e)
    if not rels and isinstance(first_error, httpx.TransportError):
        raise first_error        # never got an answer: that isn't "no copies found"
    return rels


def _sm_find(rid):
    """Find and rank copies for one request, then queue the best. Runs on its own thread:
    IRC answers in ~10 s, but the fallback through Prowlarr takes 30 s to 2 min."""
    try:
        base = shelfmark_url()
        with db() as con:
            req = con.execute("SELECT * FROM book_requests WHERE id=?", (rid,)).fetchone()
        if not req or req["state"] != "finding" or not base:
            return
        authors = [a.strip() for a in (req["author"] or "").split(",") if a.strip()]
        params = {"provider": req["provider"] or "openlibrary", "book_id": req["provider_id"],
                  "content_type": "ebook", "title": req["title"], "author": authors[0] if authors else ""}
        rels = sm_find_releases(base, params, req["title"], authors, refresh=bool(req["refresh"]))
        ranked = sm_rank_releases(rels, req["title"], authors)
        picks = [dict(r, _score=round(s, 2)) for s, r in ranked[:12]]
        seen = {r["source_id"] for r in picks}
        loose = [dict(r) for r in rels if r.get("source_id") not in seen and sm_looks_like_ebook(r)]
        loose.sort(key=lambda r: -int(r.get("seeders") or 0))
        candidates = (picks + loose)[:30]
        with db() as con:
            cur = con.execute("SELECT * FROM book_requests WHERE id=?", (rid,)).fetchone()
            if not cur or cur["state"] != "finding":
                return                                       # cancelled while we looked
            _sm_set(con, rid, candidates=json.dumps(candidates), refresh=0)
            if not picks:
                _sm_set(con, rid, state="pick" if candidates else "failed",
                        message=("No copy matched well enough. Pick one from the list." if candidates
                                 else f"No copies found ({len(rels)} results, none were ebooks)."))
                return
            cur = con.execute("SELECT * FROM book_requests WHERE id=?", (rid,)).fetchone()
        _sm_queue(cur, picks[0], base)
    except RequestChanged:
        pass
    except Exception as e:  # noqa: BLE001
        if isinstance(e, httpx.HTTPError):
            log.warning("book request %s: finding failed: %s", rid, e)
            why = "Couldn't reach the book downloader. Try again in a minute."
        elif isinstance(e, RuntimeError):      # _sm_queue: Shelfmark said no, and why
            log.warning("book request %s: not queued: %s", rid, e)
            why = f"The downloader didn't take it: {e}"
        else:
            log.exception("book request %s: finding failed", rid)
            why = "Something went wrong looking for a copy. Try again in a minute."
        with db(write=True) as con:
            cur = con.execute("SELECT state FROM book_requests WHERE id=?", (rid,)).fetchone()
            if cur and cur["state"] == "finding":      # not one cancelled meanwhile
                _sm_set(con, rid, state="failed", message=why)
    finally:
        with _sm_lock:
            _sm_finding.discard(rid)


def _sm_next_copy(req):
    """The next near-best copy to try on our own, or None. Copies from an indexer (an IRC
    bot) that already let this request down go last."""
    cands = json.loads(req["candidates"] or "[]")
    tried = set(json.loads(req["tried"] or "[]"))
    best = max((c.get("_score") for c in cands if c.get("_score") is not None), default=None)
    if best is None or (req["attempts"] or 0) >= SM_MAX_TRIES or req["manual"]:
        return None
    bad = {c.get("indexer") for c in cands if c["source_id"] in tried and c.get("indexer")}
    ok = [c for c in cands if c.get("_score") is not None and c["source_id"] not in tried
          and c["_score"] >= best - SM_FALLBACK_WINDOW]
    ok.sort(key=lambda c: c.get("indexer") in bad)     # stable: score order within each group
    return ok[0] if ok else None


def _sm_fail_copy(req, why, base):
    """A copy didn't make it: fall back to a near-best one, or hand the choice over."""
    _sm_cancel_task(req["task_id"], base)
    c = _sm_next_copy(req)
    if c is not None:
        try:
            _sm_queue(req, c, base, message=f"Trying another copy ({why.lower()})")
            return
        except RequestChanged:
            return
        except Exception as e:  # noqa: BLE001
            log.warning("book request %s: fallback failed: %s", req["id"], e)
    _sm_update(req, state="pick", task_id=None, message=f"{why}. Pick another copy.")


def _sm_bot_stalled(req, bucket, it, now):
    """An IRC copy that hasn't started sending SM_DCC_STALL_SECONDS after it was queued."""
    rel = json.loads(req["release"]) if req["release"] else {}
    if rel.get("protocol") != "dcc" or not req["queued_at"]:
        return False
    if bucket not in ("queued", "resolving", "locating", "downloading"):
        return False
    if float(it.get("progress") or 0) > 0 or (req["progress"] or 0) > 0:
        return False
    return (now - datetime.fromisoformat(req["queued_at"])).total_seconds() > SM_DCC_STALL_SECONDS


def shelfmark_tick():
    base = shelfmark_url()
    if not base:
        return
    with db() as con:
        rows = con.execute("SELECT * FROM book_requests WHERE state IN ('finding','downloading','importing')").fetchall()
    for r in rows:
        if r["state"] == "finding":
            with _sm_lock:
                if r["id"] in _sm_finding:
                    continue
                _sm_finding.add(r["id"])
            threading.Thread(target=_sm_find, args=(r["id"],), daemon=True).start()
    active = [r for r in rows if r["state"] in ("downloading", "importing") and r["task_id"]]
    if not active:
        return
    try:
        status = sm_call("GET", "/api/status", base=base, timeout=15) or {}
    except Exception as e:  # noqa: BLE001
        log.info("shelfmark status unavailable: %s", e)
        return
    where = {}
    for bucket, items in status.items():
        for tid, it in (items or {}).items():
            where[tid] = (bucket, it or {})
    now = datetime.now()
    # one short write per request, never across a call to Shelfmark
    for r in active:
        with db() as con:
            req = con.execute("SELECT * FROM book_requests WHERE id=?", (r["id"],)).fetchone()
        if not req or req["state"] not in ("downloading", "importing"):
            continue
        hit = where.get(req["task_id"])
        if not hit:
            lost = req["lost_since"] or now.isoformat()
            if not req["lost_since"]:
                _sm_update(req, lost_since=lost)
            elif now - datetime.fromisoformat(lost) > timedelta(minutes=SM_LOST_MINUTES):
                _sm_fail_copy(req, "The downloader lost track of it", base)
            continue
        bucket, it = hit
        msg = re.sub(r"\s+", " ", it.get("status_message") or "").strip()
        if bucket == "complete":
            _sm_update(req, state="done", progress=100, message="In Calibre",
                    finished_at=now.isoformat(), lost_since=None)
        elif bucket in ("error", "cancelled"):
            why = "Calibre can't import that format" if "format not supported" in msg.lower() else \
                  ("That copy was canceled" if bucket == "cancelled" else (msg or "That copy failed"))
            _sm_fail_copy(req, why, base)
        elif _sm_bot_stalled(req, bucket, it, now) and _sm_next_copy(req) is not None:
            # Shelfmark would wait 2 minutes for a bot that's offline or has its own queue;
            # another bot with the same file is seconds away. With no other copy, keep waiting.
            _sm_fail_copy(req, "That bot didn't answer", base)
        else:
            prog = max(req["progress"] or 0, float(it.get("progress") or 0))   # only ever forward
            state = "importing" if "waiting for completed" in msg.lower() else "downloading"
            if state == "importing":
                prog = max(prog, 99)
            stalled = req["stalled_since"]
            if msg.lower().startswith("stalled"):
                stalled = stalled or now.isoformat()
                # nobody seeding is hopeless sooner than a slow swarm
                limit = SM_DEAD_MINUTES if re.search(r"\b0 seeds?\b", msg.lower()) else SM_STALL_MINUTES
                if now - datetime.fromisoformat(stalled) > timedelta(minutes=limit):
                    _sm_fail_copy(req, "That copy stalled", base)
                    continue
            else:
                stalled = None
            _sm_update(req, state=state, progress=prog, message=msg or bucket.capitalize(),
                    stalled_since=stalled, lost_since=None)


def _sm_list(con, where="1=1", args=()):
    return con.execute(f"""SELECT r.*, COALESCE(NULLIF(u.display_name,''), u.username) AS requested_by
        FROM book_requests r LEFT JOIN users u ON u.id=r.user_id WHERE {where}
        ORDER BY r.created_at DESC""", args).fetchall()


@app.get("/api/book-requests/config")
def book_requests_config(user=Depends(current_user)):
    return {"enabled": bool(shelfmark_url())}


@app.get("/api/book-requests/search")
def book_requests_search(q: str, user=Depends(current_user)):
    if not q.strip():
        return {"results": []}
    try:
        results = sm_search(q)
    except httpx.HTTPError:
        return {"results": [], "unavailable": True}
    with db() as con:
        live = {r["provider_id"]: r for r in _sm_list(con, "r.state NOT IN ('cancelled','failed')")}
    cfg = calibre_cfg()
    for b in results:
        r = live.get(b["provider_id"])
        b["request"] = {"id": r["id"], "state": r["state"]} if r else None
        b["in_calibre"] = None
    # the first dozen are worth a look in Calibre (cached; the LAN answers fast)
    look = [b for b in results[:12] if not b["request"]] if cfg else []
    for b, hit in zip(look, _parallel(lambda b: calibre_match(b["title"], ", ".join(b["authors"]), cfg), look)):
        b["in_calibre"] = hit
    return {"results": results}


def _sm_match_book(con, book_id):
    """The Open Library work for a book on Marquee's shelf: search by title and author,
    keep the first result whose main title and author surname both match."""
    b = con.execute("SELECT id,title,author,year,cover FROM books WHERE id=?", (book_id,)).fetchone()
    if not b:
        raise HTTPException(404, "no such book")
    title, author = b["title"] or "", (b["author"] or "").split(",")[0].strip()
    want = _sm_key_words(title)
    surname = (_sm_words(author) or [""])[-1]
    try:
        found = sm_search(f"{sm_main_title(title)} {author}".strip())
    except httpx.HTTPError:
        raise HTTPException(504, "The book downloader isn't answering. Try again in a minute.")
    for f in found:
        fw = set(_sm_words(sm_main_title(f["title"])))
        aw = set(_sm_words(" ".join(f["authors"])))
        if want and all(w in fw for w in want) and (not surname or surname in aw):
            return b, f
    raise HTTPException(404, "Couldn't find that book to request. Try searching for it instead.")


@app.post("/api/book-requests")
def book_request_create(user=Depends(current_user), body=Depends(json_body)):
    if not shelfmark_url():
        raise HTTPException(400, "Book requests aren't set up")

    book_id = int_or_400(body["book_id"], "book_id") if body.get("book_id") else None
    if book_id and not body.get("provider_id"):
        with db() as con:
            b, f = _sm_match_book(con, book_id)
        found = {**f, "cover": b["cover"] or f["cover"]}
    else:
        if not body.get("provider_id") or not body.get("title"):
            raise HTTPException(400, "provider_id and title required")
        authors = body.get("authors") or []
        cover = body.get("cover")
        found = {"provider": str(body.get("provider") or "openlibrary"), "provider_id": str(body["provider_id"]),
                 "title": str(body["title"]), "authors": [str(a) for a in authors] if isinstance(authors, list) else [],
                 "year": body.get("year"),
                 "cover": cover if isinstance(cover, str) and cover.startswith("https://") else None}
    with db(write=True) as con:         # two taps must find each other here
        dup = con.execute("""SELECT id FROM book_requests WHERE provider_id=? AND state NOT IN
            ('cancelled','failed') ORDER BY created_at DESC LIMIT 1""", (found["provider_id"],)).fetchone()
        if dup:
            rid = dup["id"]
        else:
            now = datetime.now().isoformat()
            rid = con.execute("""INSERT INTO book_requests(user_id,book_id,provider,provider_id,title,author,year,
                cover,state,message,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (user["id"], book_id, found["provider"], found["provider_id"], found["title"],
                 ", ".join(found["authors"]), str(found["year"] or "") or None, found["cover"], "finding",
                 "Looking for copies", now, now)).lastrowid
        r = _sm_list(con, "r.id=?", (rid,))[0]
    return {**_sm_row(r, user["id"]), "already": bool(dup)}


@app.get("/api/book-requests")
def book_requests_list(book_id: int = 0, user=Depends(current_user)):
    with db() as con:
        if book_id:
            b = con.execute("SELECT title, author FROM books WHERE id=?", (book_id,)).fetchone()
            rows = _sm_list(con, "r.book_id=? AND r.state!='cancelled'", (book_id,))
            if not rows and b:      # requested from search rather than from this page
                key = _book_key(b["title"] or "")
                rows = [r for r in _sm_list(con, "r.state!='cancelled'") if _book_key(r["title"]) == key]
            out = {"requests": [_sm_row(r, user["id"]) for r in rows[:1]], "enabled": bool(shelfmark_url())}
            live = rows and rows[0]["state"] not in ("cancelled", "failed")
            if b and not live:
                out["in_calibre"] = calibre_match(b["title"], b["author"])
            return out
        rows = _sm_list(con, "r.state!='cancelled' OR r.updated_at>=?",
                        ((datetime.now() - timedelta(days=1)).isoformat(),))
        return {"requests": [_sm_row(r, user["id"]) for r in rows[:60]], "enabled": bool(shelfmark_url())}


def _sm_owned(con, rid, user):
    r = con.execute("SELECT * FROM book_requests WHERE id=?", (rid,)).fetchone()
    if not r:
        raise HTTPException(404, "no such request")
    if r["user_id"] != user["id"] and not user["is_admin"]:
        raise HTTPException(403, "only the person who asked for it (or an admin) can change it")
    return r


@app.get("/api/book-requests/{rid}")
def book_request_get(rid: int, user=Depends(current_user)):
    with db() as con:
        rows = _sm_list(con, "r.id=?", (rid,))
        if not rows:
            raise HTTPException(404, "no such request")
        return _sm_row(rows[0], user["id"], with_choices=True)


@app.post("/api/book-requests/{rid}/cancel")
def book_request_cancel(rid: int, user=Depends(current_user)):
    with db() as con:
        r = _sm_owned(con, rid, user)
        if r["task_id"] and r["state"] in ("downloading", "importing"):
            _sm_cancel_task(r["task_id"])
        _sm_set(con, rid, state="cancelled", message="Canceled", task_id=None)
        return _sm_row(_sm_list(con, "r.id=?", (rid,))[0], user["id"])


@app.post("/api/book-requests/{rid}/retry")
def book_request_retry(rid: int, user=Depends(current_user)):
    """Look for copies again from scratch (indexers change; a stalled torrent may be back)."""
    with db() as con:
        r = _sm_owned(con, rid, user)
    if r["task_id"] and r["state"] in ("downloading", "importing"):
        _sm_cancel_task(r["task_id"])      # else it finishes too, as a second copy
    with db() as con:
        _sm_set(con, rid, state="finding", message="Looking for copies", candidates=None, tried="[]",
                attempts=0, progress=0, task_id=None, release=None, manual=0, finished_at=None,
                refresh=1)        # ask IRC afresh: Shelfmark keeps even an empty IRC answer for 30 days
        return _sm_row(_sm_list(con, "r.id=?", (rid,))[0], user["id"])


@app.post("/api/book-requests/{rid}/delete")
def book_request_delete(rid: int, user=Depends(current_user)):
    """Remove a request altogether (cancelling its download first if one's running).
    A book that already reached Calibre stays there."""
    with db() as con:
        r = _sm_owned(con, rid, user)
        if r["task_id"] and r["state"] in ("downloading", "importing"):
            _sm_cancel_task(r["task_id"])
        con.execute("DELETE FROM book_requests WHERE id=?", (rid,))
    return {"ok": True}


@app.post("/api/book-requests/{rid}/pick")
def book_request_pick(rid: int, user=Depends(current_user), body=Depends(json_body)):
    with db() as con:
        r = _sm_owned(con, rid, user)
        base = shelfmark_url(con)
    cand = next((c for c in json.loads(r["candidates"] or "[]") if c["source_id"] == body.get("source_id")), None)
    if not cand:
        raise HTTPException(404, "That copy isn't in the list any more.")
    if r["task_id"] and r["state"] in ("downloading", "importing"):
        _sm_cancel_task(r["task_id"])
    try:
        _sm_queue(r, cand, base, manual=1, message="Queued the copy you picked")
    except RequestChanged:
        raise HTTPException(409, "This request just changed. Have another look.")
    except RuntimeError as e:            # Shelfmark said no, and why
        raise HTTPException(400, f"The downloader didn't take it: {e}")
    except httpx.HTTPError as e:
        log.warning("book request %s: pick failed: %s", rid, _err_text(e))
        raise HTTPException(504, "The book downloader isn't answering. Try again in a minute.")
    with db() as con:
        return _sm_row(_sm_list(con, "r.id=?", (rid,))[0], user["id"], with_choices=True)


@app.get("/api/admin/shelfmark")
def admin_shelfmark_get(_=Depends(admin_user)):
    with db() as con:
        cal = calibre_cfg(con)
        return {"url": shelfmark_url(con), "calibre_url": cal[0] if cal else None,
                "calibre_user": cal[1] if cal else None, "calibre_password_set": bool(cal and cal[2])}


@app.post("/api/admin/calibre")
def admin_calibre_set(_=Depends(admin_user), body=Depends(json_body)):
    """Calibre-Web's address and a view-only login, for "already in Calibre"."""
    url = str(body.get("url") or "").strip().rstrip("/")
    if url and not re.match(r"^https?://", url):
        raise HTTPException(400, "the URL needs to start with http:// or https://")
    with db() as con:
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('calibre_url',?)", (url,))
        if "user" in body:
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('calibre_user',?)", (str(body.get("user") or "").strip(),))
        if body.get("password"):
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('calibre_password',?)", (str(body["password"]),))
        cfg = calibre_cfg(con)
    ok = None
    if cfg:
        _cal_cache.clear()
        try:
            _calibre_search("a", cfg)
            ok = True
        except Exception:  # noqa: BLE001
            ok = False
    return {"url": url or None, "reachable": ok}


@app.post("/api/admin/shelfmark")
def admin_shelfmark_set(_=Depends(admin_user), body=Depends(json_body)):
    url = str(body.get("url") or "").strip().rstrip("/")
    if url and not re.match(r"^https?://", url):
        raise HTTPException(400, "the URL needs to start with http:// or https://")
    ok = None
    if url:
        try:
            sm_call("GET", "/api/status", url, 10)
            ok = True
        except Exception:  # noqa: BLE001
            ok = False
    with db() as con:
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('shelfmark_url',?)", (url,))
    return {"url": url or None, "reachable": ok}


# ---------------------------------------------------------------- admin

@app.get("/api/users")
def list_users(_=Depends(admin_user)):
    with db() as con:
        return [dict(r) for r in con.execute(
            "SELECT id, username, display_name, avatar, is_admin, plex_username, created_at FROM users")]


@app.get("/api/admin/registration")
def get_registration(_=Depends(admin_user)):
    with db() as con:
        return {"closed": setting(con, "registration_closed") == "1"}


@app.post("/api/admin/registration")
def set_registration(_=Depends(admin_user), body=Depends(json_body)):
    with db() as con:
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('registration_closed',?)",
                    ("1" if body.get("closed") else "0",))
    return {"ok": True}


@app.post("/api/users")
def create_or_update_user(_=Depends(admin_user), body=Depends(json_body)):
    password = str(body.get("password") or "")
    if password and len(password) < 4:
        raise HTTPException(400, "The password needs at least 4 characters.")
    hashed = hash_pw(password) if password else None
    if body.get("id"):
        body["id"] = int_or_400(body["id"], "id")
    with db(write=True) as con:
        if body.get("id"):
            if hashed:
                con.execute("UPDATE users SET pass=? WHERE id=?", (hashed, body["id"]))
            if "plex_username" in body:
                con.execute("UPDATE users SET plex_username=? WHERE id=?",
                            (str(body["plex_username"] or "").strip() or None, body["id"]))
        else:
            username = str(body.get("username") or "").strip()
            if not username or not hashed:
                raise HTTPException(400, "Give them a username and a password of at least 4 characters.")
            if con.execute("SELECT 1 FROM users WHERE username=? COLLATE NOCASE",
                           (username,)).fetchone():
                raise HTTPException(409, "that username is taken")
            cur = con.execute("""INSERT INTO users(username,pass,is_admin,plex_username,created_at)
                VALUES(?,?,?,?,?)""", (username, hashed,
                1 if body.get("is_admin") else 0, str(body.get("plex_username") or "").strip() or None,
                datetime.now().isoformat()))
            ensure_default_list(con, cur.lastrowid)
    return {"ok": True}


# ---------------------------------------------------------------- refresh loop

def refresh_catalog():
    """Refetch episode lists for shows that may still change."""
    with db() as con:
        ids = [r["id"] for r in con.execute("""
            SELECT DISTINCT s.id FROM shows s JOIN follows f ON f.show_id=s.id
            WHERE (COALESCE(s.status,'') NOT IN ('Ended','Canceled')
               OR EXISTS (SELECT 1 FROM episodes e WHERE e.show_id=s.id
                          AND (e.air_date IS NULL OR e.air_date>date('now','localtime'))))
            AND NOT EXISTS (SELECT 1 FROM episodes e WHERE e.show_id=s.id AND e.source='custom')""")]
    log.info("refresh: %d shows", len(ids))
    for sid in ids:
        try:
            with db() as con:
                upsert_show(con, sid)
        except Exception:  # noqa: BLE001
            log.exception("refresh failed for %s", sid)


def refresh_upcoming_movies():
    """Films on a watchlist that aren't out yet, or only just: release dates move, and
    nothing else asks TMDB about a film again once it's here."""
    since = (date.today() - timedelta(days=14)).isoformat()
    with db() as con:
        ids = [r["id"] for r in con.execute("""SELECT DISTINCT m.id FROM movies m
            JOIN movie_states s ON s.movie_id=m.id AND s.state='watchlist'
            WHERE COALESCE(m.release_date,'')='' OR m.release_date>=?""", (since,))]
    for mid in ids:
        try:
            with db() as con:
                upsert_movie(con, mid)
        except Exception as e:  # noqa: BLE001
            log.warning("refresh failed for movie %s: %s", mid, e)


# ---------------------------------------------------------------- static

app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"),
                        headers={"Cache-Control": "no-cache"})


@app.get("/api/build")
def build_id():
    return {"build": BUILD}


# ---------------------------------------------------------------- android app
# The sideloaded Android app is served from here, so Settings can offer it and the
# app can update itself. android/publish.sh drops the signed APK and its metadata into
# DATA/android/ (outside git, so a deploy never touches it). Both routes need a
# session: the household gets it, a stranger on the public URL does not. They sit
# under /api/ so the service worker never caches the download.
ANDROID_DIR = os.path.join(DATA, "android")


def android_release():
    try:
        with open(os.path.join(ANDROID_DIR, "latest.json")) as f:
            meta = json.load(f)
    except (OSError, ValueError):
        return None
    if not os.path.isfile(os.path.join(ANDROID_DIR, "marquee.apk")):
        return None
    return meta


@app.get("/api/android/latest")
def android_latest(user=Depends(current_user)):
    meta = android_release()
    if not meta:
        raise HTTPException(404, "no Android build published")
    return {**meta, "url": "/api/android/marquee.apk"}


@app.get("/api/android/marquee.apk")
def android_apk(user=Depends(current_user)):
    meta = android_release()
    if not meta:
        raise HTTPException(404, "no Android build published")
    return FileResponse(os.path.join(ANDROID_DIR, "marquee.apk"),
                        media_type="application/vnd.android.package-archive",
                        filename=f"Marquee-{meta.get('version_name', 'latest')}.apk",
                        headers={"Cache-Control": "no-cache"})


@app.get("/sw.js")
def service_worker():
    # served from root so its scope covers "/" (a /static/ worker could not control navigations)
    return FileResponse(os.path.join(STATIC, "sw.js"), media_type="application/javascript",
                        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})


# ---------------------------------------------------------------- games (opt-in)
# Video games, per-user opt-in like reading (users.features {"games": 1}). Catalogue and
# art come from IGDB (Twitch client credentials, admin-set in Settings › Admin). Play
# can arrive three ways: logged by hand, Riot match history (League of Legends + TFT,
# one game_sessions row per match) and Steam playtime deltas. game_states.minutes is the
# running total for a game; every session that lands adds its minutes to it, deleting
# one takes them back off, and editing the total by hand just moves the baseline.

# "played" holds imported history: games with hours from before linking that nobody has
# sorted into Beaten or Dropped
GAME_STATES = ("want", "playing", "paused", "finished", "dropped", "played")
IGDB_API = "https://api.igdb.com/v4"
IGDB_IMG = "https://images.igdb.com/igdb/image/upload"
_igdb_lock = threading.Lock()
_igdb_tok = {"token": None, "exp": 0.0, "cid": None}
_igdb_last = [0.0]
# IGDB game_type ids worth keeping in search: drop mods, forks, packs and updates
GM_SKIP_TYPES = (5, 12, 13, 14)
GM_TYPE_LABEL = {1: "DLC", 2: "Expansion", 3: "Bundle", 4: "Standalone expansion", 6: "Episode",
                 7: "Season", 8: "Remake", 9: "Remaster", 10: "Expanded edition", 11: "Port"}
GM_FIELDS = ("name,slug,cover.image_id,first_release_date,platforms.name,platforms.abbreviation,"
             "genres.name,themes.name,game_modes.name,involved_companies.company.name,"
             "involved_companies.developer,involved_companies.publisher,summary,total_rating,"
             "total_rating_count,game_type,version_parent,parent_game.name,franchises.name,"
             "collections.name,artworks.image_id,screenshots.image_id,url")


def igdb_creds(con=None):
    cid, sec = setting(con, "igdb_client_id"), setting(con, "igdb_client_secret")
    return (cid, sec) if cid and sec else None


def _igdb_token(cid, secret, force=False):
    """A Twitch app token (client-credentials, ~60 days). Kept in memory and in settings,
    so a restart doesn't mint a new one."""
    if not force and _igdb_tok["token"] and _igdb_tok["cid"] == cid and _igdb_tok["exp"] > time.time() + 600:
        return _igdb_tok["token"]
    if not force:
        with db() as con:
            tok, exp = setting(con, "igdb_token"), float(setting(con, "igdb_token_exp") or 0)
            if tok and exp > time.time() + 600 and setting(con, "igdb_token_cid") == cid:
                _igdb_tok.update(token=tok, exp=exp, cid=cid)
                return tok
    r = httpx.post("https://id.twitch.tv/oauth2/token", timeout=20, params={
        "client_id": cid, "client_secret": secret, "grant_type": "client_credentials"})
    r.raise_for_status()
    d = r.json()
    exp = time.time() + int(d.get("expires_in") or 3600)
    _igdb_tok.update(token=d["access_token"], exp=exp, cid=cid)
    with db() as con:
        for k, v in (("igdb_token", d["access_token"]), ("igdb_token_exp", str(exp)), ("igdb_token_cid", cid)):
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
    return d["access_token"]


def igdb(endpoint, query, creds=None, raise_errors=False):
    """POST an Apicalypse query to IGDB. Returns the list it answers with, or None when
    IGDB isn't configured or is unreachable. Paced under IGDB's 4 requests a second."""
    creds = creds or igdb_creds()
    if not creds:
        if raise_errors:
            raise HTTPException(503, "Game search isn't set up. An admin adds the IGDB key on the web, in Settings › Admin.")
        return None
    cid, secret = creds
    for attempt in (0, 1):
        try:
            tok = _igdb_token(cid, secret, force=attempt == 1)
            with _igdb_lock:
                wait = 0.27 - (time.time() - _igdb_last[0])
                if wait > 0:
                    time.sleep(wait)
                _igdb_last[0] = time.time()
            r = _http.post(f"{IGDB_API}/{endpoint}", content=query.encode(), timeout=20, headers={
                "Client-ID": cid, "Authorization": f"Bearer {tok}", "Accept": "application/json"})
            if r.status_code == 401 and attempt == 0:
                continue
            if r.status_code == 429 and attempt == 0:
                time.sleep(1.0)
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001 — a flaky catalogue must never take a page down
            if attempt == 1 or not isinstance(e, httpx.HTTPStatusError):
                log.warning("igdb %s failed: %s", endpoint, e)
                if raise_errors:
                    raise HTTPException(502, "IGDB isn't answering. Try again in a minute.")
                return None


def _igdb_img(image_id, size="t_cover_big_2x"):
    return f"{IGDB_IMG}/{size}/{image_id}.jpg" if image_id else None


def igdb_row(g):
    """One IGDB game as Marquee's row: flat fields for the shelf, the rest in details."""
    ts = g.get("first_release_date")
    # midnight UTC on the day: read as household time it would be the evening before
    rel = datetime.fromtimestamp(ts, timezone.utc).date().isoformat() if ts else None
    comps = g.get("involved_companies") or []
    dev = [c["company"]["name"] for c in comps if c.get("developer") and c.get("company")]
    pub = [c["company"]["name"] for c in comps if c.get("publisher") and c.get("company")]
    plats = [{"name": p.get("name"), "abbr": p.get("abbreviation") or p.get("name")}
             for p in g.get("platforms") or [] if p.get("name")]
    art = (g.get("artworks") or []) + (g.get("screenshots") or [])
    gt = g.get("game_type")
    gt = gt.get("id") if isinstance(gt, dict) else gt
    franchise = ((g.get("franchises") or [{}])[0].get("name")
                 or (g.get("collections") or [{}])[0].get("name"))
    return {
        "id": g["id"], "title": g.get("name"), "slug": g.get("slug"),
        "cover": _igdb_img((g.get("cover") or {}).get("image_id")),
        "backdrop": _igdb_img(art[0].get("image_id"), "t_1080p") if art else None,
        "year": int(rel[:4]) if rel else None, "release_date": rel,
        "platforms": plats, "genres": [x["name"] for x in g.get("genres") or [] if x.get("name")],
        "themes": [x["name"] for x in g.get("themes") or [] if x.get("name")],
        "modes": [x["name"] for x in g.get("game_modes") or [] if x.get("name")],
        "developer": ", ".join(dev[:2]) or None, "publisher": ", ".join(pub[:2]) or None,
        "franchise": franchise, "rating": round(g["total_rating"] / 10, 1) if g.get("total_rating") else None,
        "rating_count": g.get("total_rating_count") or 0, "game_type": gt or 0,
        "type_label": GM_TYPE_LABEL.get(gt or 0),
        "parent": (g.get("parent_game") or {}).get("name") if isinstance(g.get("parent_game"), dict) else None,
        "summary": g.get("summary") or "", "url": g.get("url"),
        "screens": [_igdb_img(s.get("image_id"), "t_screenshot_big") for s in art[:8] if s.get("image_id")],
    }


def _gm_rank(q, r):
    """IGDB's own search order surfaces obscure ports and fan games; a title match and how
    many people have rated it are a far better guess at the game somebody meant."""
    s = _search_score(q, [r["title"]], _pop(r["rating_count"], 2500), r.get("year"))
    if r["game_type"] in (0, 8, 9, 10):
        s += 60
    elif r["game_type"] in (1, 6, 7, 3):
        s -= 150
    if r["release_date"] and r["release_date"] > date.today().isoformat():
        s += 20          # an upcoming game is what people go looking for
    return s


def upsert_game(con, g):
    """Write an igdb_row into the shared catalogue."""
    con.execute("""INSERT INTO games(id,title,slug,cover,backdrop,year,release_date,platforms,genres,
          developer,publisher,franchise,rating,rating_count,game_type,details,last_refreshed)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
          title=excluded.title, slug=excluded.slug, cover=COALESCE(excluded.cover,games.cover),
          backdrop=COALESCE(excluded.backdrop,games.backdrop), year=excluded.year,
          release_date=excluded.release_date, platforms=excluded.platforms, genres=excluded.genres,
          developer=excluded.developer, publisher=excluded.publisher, franchise=excluded.franchise,
          rating=excluded.rating, rating_count=excluded.rating_count, game_type=excluded.game_type,
          details=excluded.details, last_refreshed=excluded.last_refreshed""",
        (g["id"], g["title"], g["slug"], g["cover"], g["backdrop"], g["year"], g["release_date"],
         json.dumps(g["platforms"]), ", ".join(g["genres"][:4]), g["developer"], g["publisher"],
         g["franchise"], g["rating"], g["rating_count"], g["game_type"],
         json.dumps({k: g[k] for k in ("summary", "themes", "modes", "screens", "url", "parent", "type_label")}),
         datetime.now().isoformat()))


def igdb_game(gid, raise_errors=False):
    d = igdb("games", f"fields {GM_FIELDS}; where id = {int(gid)};", raise_errors=raise_errors)
    return igdb_row(d[0]) if d else None


def igdb_ttb(gid):
    """How long it takes to beat (hours): main story, main + extras, completionist."""
    d = igdb("game_time_to_beats", f"fields hastily,normally,completely,count; where game_id = {int(gid)};")
    if d is None:
        return None              # IGDB didn't answer
    if not d:
        return {}                # nobody has said
    t = d[0]
    hrs = lambda s: round(s / 3600, 1) if s else None
    return {"main": hrs(t.get("hastily")), "extra": hrs(t.get("normally")),
            "complete": hrs(t.get("completely")), "count": t.get("count")}


def ensure_game(con, gid):
    """The catalogue row for an IGDB id, fetched on first use. Returns False if IGDB doesn't know it."""
    if con.execute("SELECT 1 FROM games WHERE id=?", (gid,)).fetchone():
        return True
    g = igdb_game(gid)
    if not g:
        return False
    upsert_game(con, g)
    return True


def _game_out(r):
    """A games row (optionally joined with the member's game_states) as the client sees it."""
    out = {"id": r["id"], "title": r["title"], "cover": r["cover"], "backdrop": r["backdrop"],
           "year": r["year"], "release_date": r["release_date"], "genres": r["genres"] or "",
           "developer": r["developer"], "platforms": json.loads(r["platforms"] or "[]"),
           "community_rating": r["rating"], "ttb_main": r["ttb_main"]}
    if "state" in r.keys():
        out.update({"state": r["state"], "platform": r["platform"], "minutes": r["minutes"] or 0,
                    "rating": r["user_rating"], "completed": bool(r["completed"]), "started_at": r["started_at"],
                    "finished_at": r["finished_at"], "last_played_at": r["last_played_at"],
                    "added_at": r["added_at"]})
    return out


def _gm_last_sessions(con, uid, ids):
    """The newest session per game — a card's "Win · Ahri 7/2/9" or "2 h yesterday"."""
    if not ids:
        return {}
    out = {}
    for r in con.execute(f"""SELECT s.* FROM game_sessions s JOIN (SELECT game_id, MAX(started_at) m
            FROM game_sessions WHERE user_id=? AND game_id IN ({_ph(ids)}) GROUP BY game_id) x
            ON x.game_id=s.game_id AND x.m=s.started_at WHERE s.user_id=?""", (uid, *ids, uid)):
        out[r["game_id"]] = {"minutes": r["minutes"], "started_at": r["started_at"], "ended_at": r["ended_at"],
                             "source": r["source"], "meta": json.loads(r["meta"]) if r["meta"] else None}
    return out


def _gm_require(user):
    if not user_feats(user).get("games"):
        raise HTTPException(403, "Game tracking is off. Turn it on in Settings.")


@app.get("/api/games/search")
def games_search(q: str, user=Depends(current_user)):
    q = re.sub(r'["\\]', "", q).strip()
    if len(q) < 2:
        return {"results": []}
    skip = ",".join(map(str, GM_SKIP_TYPES))

    def fetch(v, loud=False):
        return _search_cached(f"igdb:{_skey(v)}", lambda: igdb(
            "games", f'search "{v}"; fields {GM_FIELDS}; '
                     f"where version_parent = null & game_type != ({skip}); limit 40;",
            raise_errors=loud)) or []
    rows, seen = [], set()
    for d in _fanout(_split_year(q)[0], fetch):
        for g in d:
            if g["id"] not in seen:
                seen.add(g["id"]); rows.append(igdb_row(g))
    rows.sort(key=lambda r: -_gm_rank(q, r))
    with db() as con:
        mine = {r["game_id"]: r["state"] for r in con.execute(
            "SELECT game_id, state FROM game_states WHERE user_id=?", (user["id"],))}
    return {"results": [{**{k: r[k] for k in ("id", "title", "cover", "year", "release_date", "developer",
                                                "rating", "type_label", "parent")},
                         "platforms": [p["abbr"] for p in r["platforms"]][:5],
                         "state": mine.get(r["id"]),
                         "rank": round(_gm_rank(q, r), 1)}
                        for r in rows[:30]]}


def _gm_add_state(con, uid, gid, state, platform=None, minutes=0, when=None):
    now = when or datetime.now().isoformat()
    con.execute("""INSERT INTO game_states(user_id,game_id,state,platform,minutes,started_at,finished_at,
          last_played_at,added_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(user_id,game_id) DO UPDATE SET state=excluded.state,
          platform=COALESCE(excluded.platform, game_states.platform),
          started_at=COALESCE(game_states.started_at, excluded.started_at),
          finished_at=COALESCE(excluded.finished_at, game_states.finished_at),
          updated_at=excluded.updated_at""",
        (uid, gid, state, platform, minutes, now if state in ("playing", "finished") else None,
         now if state == "finished" else None, None, now, now))


@app.post("/api/games/add")
def games_add(user=Depends(current_user), body=Depends(json_body)):
    gid = int_or_400(body.get("id"), "id")
    state = body.get("state") or "want"
    if state not in GAME_STATES:
        raise HTTPException(400, "unknown game state")
    platform = str(body.get("platform") or "").strip()[:40] or None
    g = igdb_game(gid, True)
    if not g:
        raise HTTPException(404, "IGDB doesn't know that game")
    with db() as con:
        upsert_game(con, g)
        _gm_add_state(con, user["id"], gid, state, platform)
    return {"ok": True, "id": gid}


@app.get("/api/games")
def games_shelf(user=Depends(current_user)):
    uid = user["id"]
    with db() as con:
        rows = [_game_out(r) for r in con.execute("""
            SELECT g.*, s.state, s.platform, s.minutes, s.rating AS user_rating, s.completed,
                   s.started_at, s.finished_at, s.last_played_at, s.added_at
            FROM game_states s JOIN games g ON g.id=s.game_id WHERE s.user_id=?
            ORDER BY COALESCE(s.last_played_at, s.updated_at) DESC""", (uid,))]
        # the last fortnight per game — "3 h this week" is what makes a Playing card useful
        recent = {r["game_id"]: r for r in con.execute("""
            SELECT game_id, SUM(minutes) mins, COUNT(*) n FROM game_sessions
            WHERE user_id=? AND started_at >= ? GROUP BY game_id""",
            (uid, (datetime.now() - timedelta(days=14)).isoformat()))}
        accts = [dict(r) for r in con.execute(
            "SELECT provider, display, last_ok_at, last_error FROM game_accounts WHERE user_id=?", (uid,))]
        last = _gm_last_sessions(con, uid, [r["id"] for r in rows if r["state"] == "playing"])
    for r in rows:
        r["last"] = last.get(r["id"])
        x = recent.get(r["id"])
        r["recent_minutes"], r["recent_sessions"] = (x["mins"] or 0, x["n"]) if x else (0, 0)
    today = date.today().isoformat()
    shelves = {st: [r for r in rows if r["state"] == st] for st in GAME_STATES}
    # wishlist titles that aren't out yet sort by release, soonest first
    shelves["want"].sort(key=lambda r: (not (r["release_date"] and r["release_date"] > today),
                                        r["release_date"] or "9999"))
    return {"games": shelves, "accounts": accts,
            "totals": {"games": len(rows), "minutes": sum(r["minutes"] for r in rows),
                       "finished": len(shelves["finished"])}}


def _gm_riot_summary(con, uid, gid):
    """Win rate, form and favourite champions from synced League matches; placements for TFT."""
    rows = con.execute("""SELECT minutes, started_at, meta FROM game_sessions
        WHERE user_id=? AND game_id=? AND source='riot' ORDER BY started_at DESC LIMIT 20000""",
        (uid, gid)).fetchall()
    if not rows:
        return None
    ms = [{**json.loads(r["meta"] or "{}"), "minutes": r["minutes"]} for r in rows]
    # hidden games (ARAM: Mayhem, seen only through mastery) have no result or KDA, so they
    # count as games and show as a queue, but stay out of the win rate, form and champion lines
    hidden = [m for m in ms if m.get("product") == "lol" and m.get("hidden")]
    lol = [m for m in ms if m.get("product") == "lol" and not m.get("remake") and not m.get("hidden")]
    tft = [m for m in ms if m.get("product") == "tft"]
    out = {"matches": len(ms)}
    if lol or hidden:
        wins = sum(1 for m in lol if m.get("win"))
        champs = {}
        for m in lol:
            c = champs.setdefault(m.get("champion") or "?", {"name": m.get("champion") or "?", "games": 0, "wins": 0,
                                                             "k": 0, "d": 0, "a": 0})
            c["games"] += 1; c["wins"] += 1 if m.get("win") else 0
            c["k"] += m.get("k") or 0; c["d"] += m.get("d") or 0; c["a"] += m.get("a") or 0
        top = sorted(champs.values(), key=lambda c: (-c["games"], -c["wins"]))[:5]
        for c in top:
            c["kda"] = round((c["k"] + c["a"]) / max(1, c["d"]), 2)
        queues = {}
        for m in lol + hidden:
            q = m.get("queue") or "Other"
            queues[q] = queues.get(q, 0) + 1
        out["lol"] = {"games": len(lol), "hidden": len(hidden), "wins": wins, "form": [bool(m.get("win")) for m in lol[:10]],
                      "champions": top, "queues": sorted(queues.items(), key=lambda x: -x[1])[:4],
                      "kda": round(sum((m.get("k") or 0) + (m.get("a") or 0) for m in lol)
                                   / max(1, sum(m.get("d") or 0 for m in lol)), 2)}
    if tft:
        pl = [m["placement"] for m in tft if m.get("placement")]
        out["tft"] = {"games": len(tft), "top4": sum(1 for p in pl if p <= 4), "wins": sum(1 for p in pl if p == 1),
                      "avg": round(sum(pl) / len(pl), 2) if pl else None, "form": pl[:10]}
    return out


LEAGUE_BREAK_MINUTES = 45
LEAGUE_SESSIONS_PAGE = 6


def _league_history(con, uid, gid, before=None):
    """Infer sittings from the complete timeline, then page whole sittings newest first."""
    groups = []
    latest_end = None
    for row in con.execute("""SELECT id, started_at, ended_at, minutes, meta FROM game_sessions
            WHERE user_id=? AND game_id=? AND source='riot' AND json_extract(meta,'$.product')='lol'
            ORDER BY started_at, id""", (uid, gid)):
        if not row["started_at"]:
            continue
        start = datetime.fromisoformat(row["started_at"])
        length = timedelta(minutes=row["minutes"] or 0)
        end = datetime.fromisoformat(row["ended_at"]) if row["ended_at"] else start + length
        if end <= start:
            end = start + length
        if latest_end is None or start - latest_end >= timedelta(minutes=LEAGUE_BREAK_MINUTES):
            groups.append({"started_at": row["started_at"], "matches": [], "estimated": False,
                           "active_seconds": 0})
            latest_end = start
        group = groups[-1]
        # Mastery gives an estimated start. Overlapping match intervals count only once.
        group["active_seconds"] += max(0, (end - max(start, latest_end)).total_seconds())
        latest_end = max(end, latest_end)
        group["ended_at"] = latest_end.isoformat(timespec="seconds")
        meta = json.loads(row["meta"])
        group["estimated"] |= bool(meta.get("hidden"))
        group["matches"].append({"id": row["id"], "started_at": row["started_at"],
                                 "ended_at": end.isoformat(timespec="seconds"), "minutes": row["minutes"] or 0,
                                 "source": "riot", "meta": meta})

    total = 0
    for group in groups:
        first = datetime.fromisoformat(group["started_at"])
        last = datetime.fromisoformat(group["ended_at"])
        group["minutes"] = round((last - first).total_seconds() / 60)
        group["active_minutes"] = round(group.pop("active_seconds") / 60)
        group["matches"].reverse()
        total += group["minutes"]
    eligible = [g for g in reversed(groups) if before is None or g["ended_at"] < before]
    page = eligible[:LEAGUE_SESSIONS_PAGE]
    return {"groups": page, "next": page[-1]["started_at"] if len(eligible) > len(page) else None,
            "count": len(groups), "minutes": total, "estimated": any(g["estimated"] for g in groups),
            "break_minutes": LEAGUE_BREAK_MINUTES}


@app.get("/api/game/{gid}/league-sessions")
def league_sessions(gid: int, before: str, user=Depends(current_user)):
    with db() as con:
        return _league_history(con, user["id"], gid, date_or_none(before, "before"))


def _gm_refresh_ttb(gid):
    t = igdb_ttb(gid)
    if t is None:
        return
    with db() as con:
        con.execute("UPDATE games SET ttb_main=?, ttb_extra=?, ttb_complete=?, ttb_checked=? WHERE id=?",
                    (t.get("main"), t.get("extra"), t.get("complete"), datetime.now().isoformat(), gid))


_gm_refreshing = set()


def _gm_refresh(gid, ttb):
    """Bring a known game up to date behind the page that's showing it."""
    if gid in _gm_refreshing:
        return
    _gm_refreshing.add(gid)

    def go():
        try:
            g = igdb_game(gid)
            if g:
                with db() as con:
                    upsert_game(con, g)
            if ttb:
                _gm_refresh_ttb(gid)
        except Exception as e:  # noqa: BLE001
            log.warning("game %s refresh: %s", gid, e)
        finally:
            _gm_refreshing.discard(gid)
    threading.Thread(target=go, daemon=True).start()


@app.get("/api/game/{gid}")
def game_detail(gid: int, user=Depends(current_user)):
    uid = user["id"]
    ago = lambda days: (datetime.now() - timedelta(days=days)).isoformat()
    with db() as con:
        r = con.execute("SELECT last_refreshed, ttb_checked FROM games WHERE id=?", (gid,)).fetchone()
    if not r:
        g = igdb_game(gid)
        if not g:
            raise HTTPException(404, "game not found")
        with db() as con:
            upsert_game(con, g)
        _gm_refresh_ttb(gid)
    elif (r["last_refreshed"] or "") < ago(14) or (r["ttb_checked"] or "") < ago(30):
        _gm_refresh(gid, ttb=(r["ttb_checked"] or "") < ago(30))
    with db() as con:
        r = con.execute("SELECT * FROM games WHERE id=?", (gid,)).fetchone()
        item = _game_out(r)
        try:
            det = json.loads(r["details"] or "{}")
        except ValueError:
            det = {}
        item.update({"summary": det.get("summary") or "", "themes": det.get("themes") or [],
                     "modes": det.get("modes") or [], "screens": det.get("screens") or [],
                     "url": det.get("url"), "slug": r["slug"], "publisher": r["publisher"],
                     "franchise": r["franchise"], "type_label": det.get("type_label"), "parent": det.get("parent"),
                     "ttb": {"main": r["ttb_main"], "extra": r["ttb_extra"], "complete": r["ttb_complete"]}})
        st = con.execute("SELECT * FROM game_states WHERE user_id=? AND game_id=?", (uid, gid)).fetchone()
        state = None
        if st:
            state = {k: st[k] for k in ("state", "platform", "minutes", "rating", "started_at",
                                        "finished_at", "last_played_at")}
            state["completed"] = bool(st["completed"])
        sessions = [{"id": s["id"], "started_at": s["started_at"], "ended_at": s["ended_at"],
                     "minutes": s["minutes"] or 0, "source": s["source"] or "manual",
                     "meta": json.loads(s["meta"]) if s["meta"] else None}
                    for s in con.execute("""SELECT * FROM game_sessions WHERE user_id=? AND game_id=?
                        ORDER BY started_at DESC LIMIT 40""", (uid, gid))]
        agg = con.execute("""SELECT COUNT(*) n, COALESCE(SUM(minutes),0) m, MIN(started_at) first
            FROM game_sessions WHERE user_id=? AND game_id=?""", (uid, gid)).fetchone()
        house = [{**user_public(h), "state": h["state"], "rating": h["rating"], "minutes": h["minutes"] or 0}
                 for h in con.execute("""SELECT u.*, s.state, s.rating, s.minutes FROM game_states s
                     JOIN users u ON u.id=s.user_id WHERE s.game_id=? AND s.user_id<>?""", (gid, uid))
                 if user_feats(h).get("games")]
        riot = _gm_riot_summary(con, uid, gid)
        league = _league_history(con, uid, gid) if riot else None
    return {"item": item, "tracked": bool(st), "state": state, "sessions": sessions,
            "totals": {"sessions": agg["n"], "minutes": agg["m"], "first": agg["first"]},
            "household": house, "riot": riot, "league_sessions": league if league and league["count"] else None}


def _gm_bump(con, uid, gid, minutes, played_at):
    """A session landed: add its time to the total and keep last-played current."""
    con.execute("""UPDATE game_states SET minutes=COALESCE(minutes,0)+?,
        last_played_at=MAX(COALESCE(last_played_at,''), ?), updated_at=? WHERE user_id=? AND game_id=?""",
        (max(0, minutes or 0), played_at, datetime.now().isoformat(), uid, gid))


def _gm_promote_playing(con, uid, gid, started):
    """Playing it means you're playing it — a wishlist or paused game moves to Playing."""
    con.execute("""UPDATE game_states SET state='playing', started_at=COALESCE(started_at, ?)
        WHERE user_id=? AND game_id=? AND state IN ('want','paused','dropped','played')""", (started, uid, gid))


def _gm_add_growth(con, uid, gid, source, ext, ended, delta, meta, now):
    """A lifetime total grew by `delta` minutes between polls: log it as play ending at `ended`."""
    end = datetime.fromisoformat(ended)
    started = (end - timedelta(minutes=delta)).isoformat(timespec="seconds")
    # one sitting spread over several polls stays one session
    last = con.execute("""SELECT * FROM game_sessions WHERE user_id=? AND game_id=? AND source=?
        ORDER BY ended_at DESC LIMIT 1""", (uid, gid, source)).fetchone()
    if last and last["ended_at"] and \
            datetime.fromisoformat(last["ended_at"]) >= end - timedelta(minutes=delta + 45):
        con.execute("UPDATE game_sessions SET ended_at=?, minutes=minutes+? WHERE id=?",
                    (max(last["ended_at"], ended), delta, last["id"]))
    else:
        con.execute("""INSERT INTO game_sessions(user_id,game_id,started_at,ended_at,minutes,source,ext_id,meta,created_at)
            VALUES(?,?,?,?,?,?,?,?,?)""", (uid, gid, started, ended, delta, source,
            f"{source}:{ext}:{uid}:{int(now.timestamp())}", json.dumps(meta), now.isoformat()))
    _gm_bump(con, uid, gid, delta, ended)
    _gm_promote_playing(con, uid, gid, started)


def _sync_error(e, who):
    """What a failed sync says in Settings. An httpx error's own text is a URL, and Steam's
    carries the household's API key."""
    if isinstance(e, httpx.HTTPError):
        log.warning("%s: %s", who, _err_text(e))
        return f"{who} isn't answering. Marquee will try again."
    if isinstance(e, (KeyError, ValueError)):
        log.warning("%s: unexpected answer: %r", who, e)
        return f"{who} sent something Marquee couldn't read. It will try again."
    return getattr(e, "detail", None) or str(e)


def _record_sync(uid, provider, err):
    now = datetime.now().isoformat()
    with db() as con:
        con.execute("""UPDATE game_accounts SET last_sync_at=?, last_error=?,
            last_ok_at=CASE WHEN ? IS NULL THEN ? ELSE last_ok_at END WHERE user_id=? AND provider=?""",
            (now, err, err, now, uid, provider))


@app.post("/api/game/{gid}/state")
def game_state(gid: int, user=Depends(current_user), body=Depends(json_body)):
    uid, now = user["id"], datetime.now().isoformat()
    if body.get("state") != "none":
        with db() as con:                 # may ask IGDB, so before the write lock is taken
            if not ensure_game(con, gid):
                raise HTTPException(404, "game not found")
    with db(write=True) as con:
        if body.get("state") == "none":
            snap = con.execute("SELECT * FROM game_states WHERE user_id=? AND game_id=?", (uid, gid)).fetchone()
            con.execute("DELETE FROM game_states WHERE user_id=? AND game_id=?", (uid, gid))
            # sessions stay: they're history (Riot/Steam would only send theirs again), and
            # keeping them makes Undo exact — the snapshot's total still matches its log
            return {"ok": True, "snapshot": dict(snap) if snap else None}
        cur = con.execute("SELECT * FROM game_states WHERE user_id=? AND game_id=?", (uid, gid)).fetchone()
        if not cur:
            _gm_add_state(con, uid, gid, body.get("state") or "want")
            cur = con.execute("SELECT * FROM game_states WHERE user_id=? AND game_id=?", (uid, gid)).fetchone()
        state = body.get("state") or cur["state"]
        if state not in GAME_STATES:
            raise HTTPException(400, "unknown game state")
        rating = rating_or_none(body["rating"]) if "rating" in body else cur["rating"]
        platform = (str(body.get("platform") or "").strip()[:40] or None) if "platform" in body else cur["platform"]
        minutes = max(0, int_or_400(body["minutes"], "minutes")) if "minutes" in body else cur["minutes"]
        completed = (1 if body["completed"] else 0) if "completed" in body else cur["completed"]
        if "started_at" in body:
            started = date_or_none(body["started_at"], "started_at")
        else:
            started = cur["started_at"] or (now if state in ("playing", "finished") else None)
        if "finished_at" in body:
            finished = date_or_none(body["finished_at"], "finished_at") if state == "finished" else None
        else:
            finished = (now if cur["state"] != "finished" else cur["finished_at"]) if state == "finished" else None
        con.execute("""UPDATE game_states SET state=?, rating=?, platform=?, minutes=?, completed=?,
            started_at=?, finished_at=?, updated_at=? WHERE user_id=? AND game_id=?""",
            (state, rating, platform, minutes, completed, started, finished, now, uid, gid))
    return {"ok": True}


@app.post("/api/game/{gid}/undo")
def game_restore(gid: int, user=Depends(current_user), body=Depends(json_body)):
    """Undo a removal: put the shelf entry back exactly as it was."""
    s = body
    if not isinstance(s, dict) or (s.get("state") or "") not in GAME_STATES:
        raise HTTPException(400, "unknown game state")
    with db() as con:
        if not ensure_game(con, gid):
            raise HTTPException(404, "game not found")
        con.execute("""INSERT OR REPLACE INTO game_states(user_id,game_id,state,platform,minutes,rating,completed,
            started_at,finished_at,last_played_at,added_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (user["id"], gid, s["state"], (s.get("platform") or "").strip()[:40] or None,
             max(0, int_or_400(s.get("minutes") or 0, "minutes")),
             rating_or_none(s.get("rating")), 1 if s.get("completed") else 0,
             date_or_none(s.get("started_at")), date_or_none(s.get("finished_at")),
             date_or_none(s.get("last_played_at")), date_or_none(s.get("added_at")) or datetime.now().isoformat(),
             datetime.now().isoformat()))
    return {"ok": True}


@app.post("/api/game/{gid}/session")
def game_log_session(gid: int, user=Depends(current_user), body=Depends(json_body)):
    """Log a sitting by hand: a date (or start time) and how long."""
    minutes = int_or_400(body.get("minutes"), "minutes")
    if not 1 <= minutes <= 24 * 60:
        raise HTTPException(400, "minutes must be between 1 and 1440")
    when = date_or_none(body.get("date") or datetime.now().isoformat(), "date")
    start = datetime.fromisoformat(when)
    if len(when) == 10:      # a bare date: say it ended now-ish on that day
        start = start.replace(hour=20) if start.date() != date.today() else datetime.now() - timedelta(minutes=minutes)
    end = start + timedelta(minutes=minutes)
    uid = user["id"]
    with db() as con:
        if not con.execute("SELECT 1 FROM game_states WHERE user_id=? AND game_id=?", (uid, gid)).fetchone():
            if not ensure_game(con, gid):
                raise HTTPException(404, "game not found")
            _gm_add_state(con, uid, gid, "playing", when=start.isoformat())
        con.execute("""INSERT INTO game_sessions(user_id,game_id,started_at,ended_at,minutes,source,meta,created_at)
            VALUES(?,?,?,?,?,'manual',?,?)""", (uid, gid, start.isoformat(timespec="seconds"),
            end.isoformat(timespec="seconds"), minutes,
            json.dumps({"note": str(body.get("note") or "").strip()[:200]}) if body.get("note") else None,
            datetime.now().isoformat()))
        _gm_bump(con, uid, gid, minutes, end.isoformat(timespec="seconds"))
        _gm_promote_playing(con, uid, gid, start.isoformat(timespec="seconds"))
    return {"ok": True}


@app.post("/api/game/session/{sid}")
def game_edit_session(sid: int, user=Depends(current_user), body=Depends(json_body)):
    with db(write=True) as con:       # deleting twice mustn't take its minutes off twice
        s = con.execute("SELECT * FROM game_sessions WHERE id=? AND user_id=?", (sid, user["id"])).fetchone()
        if not s:
            raise HTTPException(404)
        if body.get("delete"):
            con.execute("DELETE FROM game_sessions WHERE id=?", (sid,))
            con.execute("""UPDATE game_states SET minutes=MAX(0, COALESCE(minutes,0)-?)
                WHERE user_id=? AND game_id=?""", (s["minutes"] or 0, user["id"], s["game_id"]))
            return {"ok": True}
        if s["source"] != "manual":
            raise HTTPException(400, "synced sessions can be removed but not edited")
        minutes = int_or_400(body.get("minutes", s["minutes"]), "minutes")
        if not 1 <= minutes <= 24 * 60:
            raise HTTPException(400, "minutes must be between 1 and 1440")
        start = datetime.fromisoformat(s["started_at"])
        if body.get("date"):
            d = date.fromisoformat(date_or_none(body["date"])[:10])
            start = start.replace(year=d.year, month=d.month, day=d.day)
        con.execute("UPDATE game_sessions SET started_at=?, ended_at=?, minutes=? WHERE id=?",
                    (start.isoformat(timespec="seconds"),
                     (start + timedelta(minutes=minutes)).isoformat(timespec="seconds"), minutes, sid))
        con.execute("""UPDATE game_states SET minutes=MAX(0, COALESCE(minutes,0)+?)
            WHERE user_id=? AND game_id=?""", (minutes - (s["minutes"] or 0), user["id"], s["game_id"]))
    return {"ok": True}


@app.get("/api/games/stats")
def games_stats(user=Depends(current_user)):
    uid = user["id"]
    today = date.today()
    start = today - timedelta(days=7 * 25 + today.weekday())       # 26 Monday-weeks, this one last
    with db() as con:
        ses = con.execute("""SELECT s.game_id, s.started_at, s.minutes, s.source, g.title, g.cover
            FROM game_sessions s JOIN games g ON g.id=s.game_id
            WHERE s.user_id=? AND s.started_at >= ?""", (uid, start.isoformat())).fetchall()
        states = con.execute("""SELECT s.*, g.title, g.cover, g.platforms, g.genres FROM game_states s
            JOIN games g ON g.id=s.game_id WHERE s.user_id=?""", (uid,)).fetchall()
    weeks = [0] * 26
    by_game, by_source, by_dow, by_hour = {}, {}, [0] * 7, [0] * 24
    for s in ses:
        try:
            t = datetime.fromisoformat(s["started_at"])
        except (TypeError, ValueError):
            continue
        i = (t.date() - start).days // 7
        if 0 <= i < 26:
            weeks[i] += s["minutes"] or 0
        g = by_game.setdefault(s["game_id"], {"id": s["game_id"], "title": s["title"], "cover": s["cover"], "minutes": 0})
        g["minutes"] += s["minutes"] or 0
        src = s["source"] or "manual"
        by_source[src] = by_source.get(src, 0) + (s["minutes"] or 0)
        by_dow[t.weekday()] += s["minutes"] or 0
        by_hour[t.hour] += s["minutes"] or 0
    yr = str(today.year)
    plat = {}
    for s in states:
        if s["platform"]:
            plat[s["platform"]] = plat.get(s["platform"], 0) + (s["minutes"] or 0)
    genres = {}
    for s in states:
        for gname in (s["genres"] or "").split(", "):
            if gname:
                genres[gname] = genres.get(gname, 0) + 1
    all_time = sorted(({"id": s["game_id"], "title": s["title"], "cover": s["cover"], "minutes": s["minutes"] or 0}
                       for s in states if s["minutes"]), key=lambda x: -x["minutes"])[:8]
    return {
        "weeks": [{"start": (start + timedelta(days=7 * i)).isoformat(), "minutes": m} for i, m in enumerate(weeks)],
        "top_recent": sorted(by_game.values(), key=lambda x: -x["minutes"])[:6],
        "top_all": all_time,
        "sources": by_source, "dow": by_dow, "hours": by_hour,
        "platforms": sorted(plat.items(), key=lambda x: -x[1])[:6],
        "genres": sorted(genres.items(), key=lambda x: -x[1])[:6],
        "totals": {"minutes": sum(s["minutes"] or 0 for s in states), "games": len(states),
                   "finished_year": sum(1 for s in states if s["state"] == "finished" and (s["finished_at"] or "")[:4] == yr),
                   "finished": sum(1 for s in states if s["state"] == "finished"),
                   "completed": sum(1 for s in states if s["completed"]),
                   "minutes_26w": sum(weeks)},
    }


# --- admin: catalogue + integration keys ------------------------------------------

def _key_hint(v):
    return f"…{v[-4:]}" if v and len(v) > 6 else ("set" if v else None)


@app.get("/api/admin/games")
def admin_games_get(_=Depends(admin_user)):
    with db() as con:
        return {"igdb_client_id": setting(con, "igdb_client_id"),
                "igdb_secret": _key_hint(setting(con, "igdb_client_secret")),
                "riot_key": _key_hint(setting(con, "riot_api_key")),
                "riot_key_at": setting(con, "riot_api_key_at"),
                "steam_key": _key_hint(setting(con, "steam_api_key"))}


@app.post("/api/admin/games")
def admin_games_set(_=Depends(admin_user), body=Depends(json_body)):
    """Set any of the IGDB client id/secret, the Riot key and the Steam key, and test each
    one that changed. An empty string clears a key."""
    with db() as con:
        for k in ("igdb_client_id", "igdb_client_secret", "riot_api_key", "steam_api_key"):
            if k in body:
                v = str(body.get(k) or "").strip()
                con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
                if k == "riot_api_key" and v:
                    # dev keys die after 24 h — remember when it was set so Settings can say so
                    con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('riot_api_key_at',?)",
                                (datetime.now().isoformat(),))
    out = {}
    if "igdb_client_id" in body or "igdb_client_secret" in body:
        _igdb_tok.update(token=None, exp=0, cid=None)
        def t_igdb():
            c = igdb_creds()
            if not c:
                return None
            try:
                _igdb_token(*c, force=True)
                return bool(igdb("games", "fields name; where id = 1942;", creds=c))
            except Exception:  # noqa: BLE001
                return False
        out["igdb"] = t_igdb()
    if body.get("riot_api_key"):
        def t_riot():
            try:
                r = httpx.get("https://americas.api.riotgames.com/riot/account/v1/accounts/by-riot-id/Riot/NA1",
                              timeout=15, headers={"X-Riot-Token": str(body["riot_api_key"]).strip()})
            except httpx.HTTPError:
                return False
            if r.status_code in (200, 404):
                return True
            # Riot answers "Unknown apikey" for the first minute or so of a brand-new key
            return "pending" if r.status_code == 401 else False

        def sync_when_live():
            for _ in range(8):
                if t_riot() is True:
                    break
                time.sleep(20)
            riot_sync_all(force=True)
        out["riot"] = t_riot()
        threading.Thread(target=riot_sync_all if out["riot"] is True else sync_when_live,
                         kwargs={"force": True} if out["riot"] is True else {}, daemon=True).start()
    if body.get("steam_api_key"):
        def t_steam():
            try:
                r = httpx.get("https://api.steampowered.com/ISteamWebAPIUtil/GetSupportedAPIList/v1/",
                              timeout=15, params={"key": str(body["steam_api_key"]).strip()})
                return r.status_code == 200 and "IPlayerService" in r.text
            except httpx.HTTPError:
                return False
        out["steam"] = t_steam()
    return {"ok": True, "tested": out}


# --- linked accounts (Riot, Steam) --------------------------------------------------

RIOT_REGIONS = ("americas", "europe", "asia", "sea")
RIOT_QUEUES = {0: "Custom", 400: "Normal Draft", 420: "Ranked Solo/Duo", 430: "Normal Blind",
               440: "Ranked Flex", 450: "ARAM", 480: "Swiftplay", 490: "Quickplay", 700: "Clash",
               720: "ARAM Clash", 830: "Co-op vs AI", 840: "Co-op vs AI", 850: "Co-op vs AI",
               870: "Co-op vs AI", 880: "Co-op vs AI", 890: "Co-op vs AI", 900: "ARURF", 1020: "One for All",
               1300: "Nexus Blitz", 1400: "Ultimate Spellbook", 1700: "Arena", 1710: "Arena", 1900: "URF",
               2300: "Brawl", 2400: "ARAM Mayhem", 3100: "Custom"}
TFT_QUEUES = {1090: "Normal", 1100: "Ranked", 1130: "Hyper Roll", 1160: "Double Up", 1170: "Fortune's Favor",
              1180: "Choncc's Treasure", 1210: "Tocker's Trials", 6000: "Normal", 6100: "Ranked"}
RIOT_SLUGS = {"lol": "league-of-legends", "tft": "teamfight-tactics"}
_riot_last = [0.0]
_riot_lock = threading.Lock()
_sync_running = {"riot": False, "steam": False}


class RiotError(Exception):
    pass


class RiotForbidden(RiotError):
    """A 403. An expired key gets these everywhere, but a personal key registered for League
    only gets them just for TFT, so the sync decides which it is."""


RIOT_REFUSED = "The Riot API key was refused. Development keys expire after 24 hours."


def riot_get(path, region="americas", params=None, key=None):
    """GET a Riot API path, paced for a personal key (100 calls / 2 min) and patient with 429s.
    Returns JSON, or None for a 404."""
    if not key:
        with db() as con:
            key = setting(con, "riot_api_key")
    if not key:
        raise RiotError("no Riot API key")
    for _ in range(4):
        with _riot_lock:
            wait = 1.25 - (time.time() - _riot_last[0])
            if wait > 0:
                time.sleep(wait)
            _riot_last[0] = time.time()
        r = httpx.get(f"https://{region}.api.riotgames.com{path}", params=params, timeout=20,
                      headers={"X-Riot-Token": key})
        if r.status_code == 429:
            time.sleep(min(120, int(r.headers.get("Retry-After") or 10)))
            continue
        if r.status_code == 404:
            return None
        if r.status_code == 403:
            raise RiotForbidden(RIOT_REFUSED)
        if r.status_code == 401:
            raise RiotError(RIOT_REFUSED)
        if r.status_code == 400 and "decrypt" in r.text.lower():
            raise RiotError("decrypt")
        if r.status_code >= 500:
            time.sleep(3)
            continue
        r.raise_for_status()
        return r.json()
    raise RiotError("Riot kept asking us to slow down")


def _key_fp(key):
    return hashlib.sha256((key or "").encode()).hexdigest()[:12]


def riot_resolve(riot_id, region):
    name, _, tag = riot_id.partition("#")
    if not name.strip() or not tag.strip():
        raise HTTPException(400, "a Riot ID looks like Name#TAG")
    try:
        acc = riot_get(f"/riot/account/v1/accounts/by-riot-id/{urllib.parse.quote(name.strip())}/"
                       f"{urllib.parse.quote(tag.strip())}", region)
    except RiotError as e:
        raise HTTPException(502, str(e))
    if not acc:
        raise HTTPException(404, f"Riot doesn't know {riot_id}")
    return acc["puuid"], f'{acc.get("gameName") or name}#{acc.get("tagLine") or tag}'


def _riot_game_id(con, product):
    """The IGDB id for League / TFT, looked up once by slug and remembered."""
    r = con.execute("SELECT game_id FROM game_external WHERE source='riot' AND ext=?", (product,)).fetchone()
    if r and r["game_id"]:
        return r["game_id"]
    d = igdb("games", f'fields {GM_FIELDS}; where slug = "{RIOT_SLUGS[product]}";')
    if not d:
        return None
    g = igdb_row(d[0])
    upsert_game(con, g)
    con.execute("INSERT OR REPLACE INTO game_external(source,ext,game_id) VALUES('riot',?,?)", (product, g["id"]))
    return g["id"]


def _ms_local(ms):
    return datetime.fromtimestamp(ms / 1000).isoformat(timespec="seconds") if ms else None


def _riot_lol_session(m, puuid):
    info = m.get("info") or {}
    me = next((p for p in info.get("participants") or [] if p.get("puuid") == puuid), None)
    if not me:
        return None
    start = info.get("gameStartTimestamp") or info.get("gameCreation")
    dur = info.get("gameDuration") or 0
    if not info.get("gameEndTimestamp"):      # pre-11.20 matches reported milliseconds
        dur = dur / 1000
    q = info.get("queueId")
    return {"started_at": _ms_local(start),
            "ended_at": _ms_local(info.get("gameEndTimestamp") or (start + dur * 1000 if start else None)),
            "minutes": max(1, round(dur / 60)),
            "meta": {"product": "lol", "match": m["metadata"]["matchId"], "champion": me.get("championName"),
                     "win": bool(me.get("win")), "k": me.get("kills"), "d": me.get("deaths"), "a": me.get("assists"),
                     "cs": (me.get("totalMinionsKilled") or 0) + (me.get("neutralMinionsKilled") or 0),
                     "role": me.get("teamPosition") or me.get("individualPosition") or None,
                     "queue": RIOT_QUEUES.get(q, info.get("gameMode", "").title() or "Other"), "queue_id": q,
                     "remake": bool(me.get("gameEndedInEarlySurrender")), "level": me.get("champLevel")}}


def _riot_tft_session(m, puuid):
    info = m.get("info") or {}
    me = next((p for p in info.get("participants") or [] if p.get("puuid") == puuid), None)
    if not me:
        return None
    length = info.get("game_length") or 0
    # game_datetime is when the lobby finished; a player is done when they're knocked out
    end_ms = info.get("game_datetime")
    start_ms = info.get("gameCreation") or (end_ms - length * 1000 if end_ms else None)
    played = me.get("time_eliminated") or length
    q = info.get("queue_id") or info.get("queueId")
    return {"started_at": _ms_local(start_ms), "ended_at": _ms_local(start_ms + played * 1000 if start_ms else end_ms),
            "minutes": max(1, round(played / 60)),
            "meta": {"product": "tft", "match": m["metadata"]["match_id"], "placement": me.get("placement"),
                     "level": me.get("level"), "queue": TFT_QUEUES.get(q, "TFT"), "queue_id": q,
                     "set": info.get("tft_set_number"),
                     "win": (me.get("placement") or 9) <= (2 if info.get("tft_game_type") == "pairs" else 4)}}


RIOT_RECENT_DAYS = 30        # the first sync's window, and how recent a match must be to mean "playing"
RIOT_SYNC_MINUTES = 15
RIOT_PAGE = 100
_acct_busy = set()
_acct_busy_lock = threading.Lock()


@contextmanager
def _acct_claim(key):
    """One sync per account and job at a time: a link, the loop and "Sync now" can all fire at once."""
    with _acct_busy_lock:
        got = key not in _acct_busy
        _acct_busy.add(key)
    try:
        yield got
    finally:
        if got:
            with _acct_busy_lock:
                _acct_busy.discard(key)


def _acct_history(a):
    try:
        return json.loads(a["history"] or "{}") if a else {}
    except (ValueError, TypeError):
        return {}


def _save_history(uid, provider, h):
    with db() as con:
        con.execute("UPDATE game_accounts SET history=? WHERE user_id=? AND provider=?", (json.dumps(h), uid, provider))


def _riot_ids_path(product, puuid):
    return (f"/lol/match/v5/matches/by-puuid/{puuid}/ids" if product == "lol"
            else f"/tft/match/v1/matches/by-puuid/{puuid}/ids")


def _riot_match(product, mid, region):
    return riot_get(f"/lol/match/v5/matches/{mid}" if product == "lol" else f"/tft/match/v1/matches/{mid}", region)


def _riot_known(uid, ids):
    if not ids:
        return set()
    with db() as con:
        return {r["ext_id"] for r in con.execute(f"SELECT ext_id FROM game_sessions WHERE ext_id IN ({_ph(ids)})",
                                                 [f"riot:{i}:{uid}" for i in ids])}


def _riot_store(uid, product, mid, s):
    """Record one match as a session; True if it was new. A match from the last month means the
    game is being played. Older ones (the history import) only fill in the record, so a game
    last touched in 2023 arrives on Played rather than Playing."""
    recent = s["started_at"] >= (datetime.now() - timedelta(days=RIOT_RECENT_DAYS)).isoformat()
    now = datetime.now().isoformat()
    with db() as con:
        gid = _riot_game_id(con, product)
        if not gid:
            raise RiotError("IGDB isn't set up, so matches have no game to land on")
        con.execute("""INSERT OR IGNORE INTO game_states(user_id,game_id,state,platform,minutes,started_at,added_at,updated_at)
            VALUES(?,?,?,'PC',0,?,?,?)""", (uid, gid, "playing" if recent else "played", s["started_at"], now, now))
        ins = con.execute("""INSERT OR IGNORE INTO game_sessions(user_id,game_id,started_at,ended_at,
            minutes,source,ext_id,meta,created_at) VALUES(?,?,?,?,?,'riot',?,?,?)""",
            (uid, gid, s["started_at"], s["ended_at"], s["minutes"], f"riot:{mid}:{uid}", json.dumps(s["meta"]), now))
        if not ins.rowcount:
            return False
        _gm_bump(con, uid, gid, s["minutes"], s["ended_at"] or s["started_at"])
        con.execute("""UPDATE game_states SET started_at=? WHERE user_id=? AND game_id=?
            AND (started_at IS NULL OR started_at > ?)""", (s["started_at"], uid, gid, s["started_at"]))
        if recent:
            con.execute("""UPDATE game_states SET state='playing' WHERE user_id=? AND game_id=?
                AND state IN ('want','paused','dropped','played')""", (uid, gid))
    return True


def _riot_parse(product, m, puuid):
    s = (_riot_lol_session if product == "lol" else _riot_tft_session)(m, puuid)
    return s if s and s["started_at"] else None


# ARAM: Mayhem (and whatever modes Riot keeps private next) never appears in match-v5: those
# games 403 and are missing from the match list on purpose, so stats sites can't solve them.
# Champion mastery still sees them, because every game stamps its champion's lastPlayTime
# with the moment it ended. A stamp with no listed match ending within a few minutes of it
# is a hidden game. Its length and result aren't published, so it's logged at a typical
# length with no result. Mastery keeps only each champion's last game, so the first look
# can recover one game per champion. After that, polling every 15 minutes catches each one.
RIOT_HIDDEN_MINUTES = 18          # a typical Mayhem game
RIOT_HIDDEN_QUEUE = "ARAM: Mayhem"
RIOT_HIDDEN_SETTLE = 30 * 60      # give the match list this long to show a game before calling it hidden
RIOT_MATCH_SLACK = 5 * 60
RIOT_PLATFORMS = {"americas": "na1", "europe": "euw1", "asia": "kr", "sea": "oc1"}
_ddragon = {"at": 0, "champs": {}}


def riot_champions():
    """championId -> Data Dragon id (the name match-v5 reports, e.g. MasterYi), refreshed daily."""
    if time.time() - _ddragon["at"] > 86400 or not _ddragon["champs"]:
        try:
            ver = httpx.get("https://ddragon.leagueoflegends.com/api/versions.json", timeout=15).json()[0]
            d = httpx.get(f"https://ddragon.leagueoflegends.com/cdn/{ver}/data/en_US/champion.json", timeout=20).json()
            _ddragon.update(at=time.time(), champs={int(v["key"]): v["id"] for v in d["data"].values()})
        except (httpx.HTTPError, ValueError, KeyError, IndexError):
            pass
    return _ddragon["champs"]


def _riot_platform(uid, region):
    """The platform host (na1, euw1…) mastery lives on, read off a synced match id like NA1_123."""
    with db() as con:
        for r in con.execute("""SELECT ext_id FROM game_sessions WHERE user_id=? AND source='riot'
                ORDER BY started_at DESC LIMIT 20""", (uid,)):
            mid = (r["ext_id"] or "").split(":")[1] if (r["ext_id"] or "").count(":") >= 2 else ""
            if "_" in mid:
                return mid.split("_")[0].lower()
    return RIOT_PLATFORMS.get(region, "na1")


def _riot_hidden_games(uid, puuid, region, cur):
    """Log games mastery saw that the match list didn't. Returns how many were added."""
    try:
        ms = riot_get(f"/lol/champion-mastery/v4/champion-masteries/by-puuid/{puuid}",
                      _riot_platform(uid, region)) or []
    except RiotForbidden:
        return 0
    ms = [m for m in ms if isinstance(m, dict)] if isinstance(ms, list) else []
    if not ms:
        return 0
    champs = riot_champions()
    if not champs:
        return 0                          # can't name them yet; the snapshot waits for next time
    seen = cur.get("mastery")
    first = seen is None
    seen = dict(seen or {})
    now = time.time()
    with db() as con:
        r = con.execute("SELECT MIN(started_at) m FROM game_sessions WHERE user_id=? AND source='riot'", (uid,)).fetchone()
    # the first look only reaches back as far as the match list does: anything older is
    # outside Riot's history, and covered by whatever estimate already stands in for it
    floor = datetime.fromisoformat(r["m"]).timestamp() if r and r["m"] else now - RIOT_RECENT_DAYS * 86400
    added = 0
    for m in sorted(ms, key=lambda m: m.get("lastPlayTime") or 0):
        cid, lpt = str(m.get("championId")), (m.get("lastPlayTime") or 0) / 1000
        if not lpt or seen.get(cid, 0) >= lpt:
            continue
        if now - lpt < RIOT_HIDDEN_SETTLE:
            continue                      # too fresh: not snapshotted, so it's looked at again
        seen[cid] = lpt
        name = champs.get(int(cid))
        if not name or (first and lpt < floor):
            continue
        end = datetime.fromtimestamp(lpt)
        lo = (end - timedelta(seconds=RIOT_MATCH_SLACK)).isoformat(timespec="seconds")
        hi = (end + timedelta(seconds=RIOT_MATCH_SLACK)).isoformat(timespec="seconds")
        with db() as con:
            listed = con.execute("""SELECT 1 FROM game_sessions WHERE user_id=? AND source='riot'
                AND ended_at BETWEEN ? AND ? AND json_extract(meta,'$.hidden') IS NULL LIMIT 1""", (uid, lo, hi)).fetchone()
            prev = con.execute("""SELECT MAX(ended_at) e FROM game_sessions WHERE user_id=? AND source='riot' AND ended_at < ?""",
                               (uid, end.isoformat(timespec="seconds"))).fetchone()
        if listed:
            continue
        start = end - timedelta(minutes=RIOT_HIDDEN_MINUTES)
        if prev and prev["e"] and prev["e"] > start.isoformat():
            start = datetime.fromisoformat(prev["e"])
        minutes = max(5, round((end - start).total_seconds() / 60))
        start = end - timedelta(minutes=minutes)
        mid = f"mastery-{cid}-{int(lpt)}"
        s = {"started_at": start.isoformat(timespec="seconds"), "ended_at": end.isoformat(timespec="seconds"),
             "minutes": minutes,
             "meta": {"product": "lol", "match": mid, "champion": name, "queue": RIOT_HIDDEN_QUEUE,
                      "hidden": True}}
        added += _riot_store(uid, "lol", mid, s)
    cur["mastery"] = seen
    return added


def riot_sync_account(uid):
    """Pull new League + TFT matches for one linked account into game_sessions."""
    with _acct_claim(("riot", uid)) as got:
        if not got:
            return {"added": 0, "busy": True}
        return _riot_sync(uid)


def _riot_sync(uid):
    with db() as con:
        a = con.execute("SELECT * FROM game_accounts WHERE user_id=? AND provider='riot'", (uid,)).fetchone()
        key = setting(con, "riot_api_key")
        feats_on = user_feats(con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()).get("games")
    if not a or not key or not feats_on:
        return {"added": 0}
    region = a["region"] or "americas"
    puuid = a["account_id"]
    added, err = 0, None
    try:
        if a["key_fp"] != _key_fp(key):
            # PUUIDs are encrypted per API key: a new key (24-hour dev key → personal key)
            # needs the Riot ID looked up again before anything else works
            puuid, disp = riot_resolve(a["display"], region)
            with db() as con:
                con.execute("UPDATE game_accounts SET account_id=?, display=?, key_fp=? WHERE user_id=? AND provider='riot'",
                            (puuid, disp, _key_fp(key), uid))
        try:
            cur = json.loads(a["cursor"] or "{}")
        except ValueError:
            cur = {}
        forbidden = []
        for product in ("lol", "tft"):
            since = int(cur.get(product) or (time.time() - RIOT_RECENT_DAYS * 86400))
            try:
                ids = riot_get(_riot_ids_path(product, puuid), region, {"startTime": since, "count": 100}) or []
            except RiotForbidden:
                forbidden.append(product)
                continue
            have = _riot_known(uid, ids)
            newest = since
            for mid in reversed(ids):           # oldest first, so the cursor only moves forward
                if f"riot:{mid}:{uid}" in have:
                    continue
                m = _riot_match(product, mid, region)
                s = _riot_parse(product, m, puuid) if m else None
                if not s:
                    continue
                added += _riot_store(uid, product, mid, s)
                # a second on: the list includes startTime itself, so a latest match someone
                # had deleted from their log would come straight back
                newest = max(newest, int(datetime.fromisoformat(s["started_at"]).timestamp()) + 1)
            cur[product] = newest
            with db() as con:
                con.execute("UPDATE game_accounts SET cursor=? WHERE user_id=? AND provider='riot'",
                            (json.dumps(cur), uid))
        if len(forbidden) == 2:
            raise RiotError(RIOT_REFUSED)
        # refused for one game but not the other: the key just doesn't cover it (a personal key
        # registered for League only), so sync what it does cover and let the history walk skip it
        cur["no_access"] = forbidden
        if "lol" not in forbidden:
            added += _riot_hidden_games(uid, puuid, region, cur)
        with db() as con:
            con.execute("UPDATE game_accounts SET cursor=? WHERE user_id=? AND provider='riot'", (json.dumps(cur), uid))
    except (RiotError, HTTPException, httpx.HTTPError) as e:
        err = _sync_error(e, "Riot")
        if err == "decrypt":
            err = "Riot couldn't read the saved account. Unlink it and link it again."
        log.warning("riot sync for user %s: %s", uid, err)
    _record_sync(uid, "riot", err)
    return {"added": added, "error": err}


def riot_history_account(uid, budget=300):
    """Walk an account's whole match history backwards, a page at a time, for up to `budget`
    seconds. Resumable: the offsets live in game_accounts.history, so a restart or an expired
    key only pauses it. Paging by offset rather than date reaches matches from before Riot's
    matchlist kept timestamps, and matches played meanwhile only push the list along — a few
    repeat (and are skipped), none are missed. Returns True if it got anywhere."""
    with _acct_claim(("riot-history", uid)) as got:
        if not got:
            return False
        with db() as con:
            a = con.execute("SELECT * FROM game_accounts WHERE user_id=? AND provider='riot'", (uid,)).fetchone()
            key = setting(con, "riot_api_key")
            on = a and user_feats(con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()).get("games")
        # a changed key means a stale PUUID: the regular sync looks it up again first
        if not a or not key or not on or a["key_fp"] != _key_fp(key):
            return False
        h = _acct_history(a)
        if h.get("done"):
            return False
        region, puuid, t0, moved = a["region"] or "americas", a["account_id"], time.time(), False
        try:
            no_access = json.loads(a["cursor"] or "{}").get("no_access") or []
        except ValueError:
            no_access = []
        try:
            for product in ("lol", "tft"):
                p = h.setdefault(product, {"start": 0, "done": False, "n": 0})
                if product in no_access and not p["done"]:
                    p.update(done=True, skipped="the Riot key doesn't cover it")
                while not p["done"] and time.time() - t0 < budget:
                    ids = riot_get(_riot_ids_path(product, puuid), region, {"start": p["start"], "count": RIOT_PAGE}) or []
                    have = _riot_known(uid, ids)
                    fetched = gone = 0
                    for mid in ids:
                        if f"riot:{mid}:{uid}" in have:
                            continue
                        fetched += 1
                        m = _riot_match(product, mid, region)
                        s = _riot_parse(product, m, puuid) if m else None
                        if not m:
                            gone += 1
                        elif s:
                            p["n"] += _riot_store(uid, product, mid, s)
                    p["start"] += len(ids)
                    # the end of the list, or a stretch so old Riot no longer has the matches
                    p["done"] = len(ids) < RIOT_PAGE or (fetched >= 10 and gone >= 0.9 * fetched)
                    h.pop("error", None)
                    moved = True
                    _save_history(uid, "riot", h)
            if all(h.get(x, {}).get("done") for x in ("lol", "tft")):
                h.update(done=True, finished_at=datetime.now().isoformat())
                log.info("riot history for user %s: %s League, %s TFT matches", uid, h["lol"]["n"], h["tft"]["n"])
        except (RiotError, httpx.HTTPError) as e:
            h["error"] = _sync_error(e, "Riot")
            log.warning("riot history for user %s: %s", uid, e)
        _save_history(uid, "riot", h)
        return moved


def riot_sync_all(force=False):
    if _sync_running["riot"]:
        return
    _sync_running["riot"] = True
    try:
        stale = (datetime.now() - timedelta(minutes=RIOT_SYNC_MINUTES - 1)).isoformat()
        with db() as con:
            uids = [r["user_id"] for r in con.execute("""SELECT user_id FROM game_accounts WHERE provider='riot'
                AND (? OR last_sync_at IS NULL OR last_sync_at < ?)""", (1 if force else 0, stale))]
        for uid in uids:
            riot_sync_account(uid)
    finally:
        _sync_running["riot"] = False


def riot_link_job(uid):
    """After linking: the last month straight away, then the rest of the history."""
    riot_sync_account(uid)
    riot_history_account(uid, budget=12 * 3600)


# Steam: one household Web API key; each member links a public profile. Playtime only
# moves forward, so every poll's difference becomes (or extends) a session.
STEAM_API = "https://api.steampowered.com"
STEAM_SYNC_MINUTES = 15
STEAM_RECENT_DAYS = 14


def steam_get(path, **params):
    with db() as con:
        key = setting(con, "steam_api_key")
    if not key:
        raise HTTPException(503, "Steam isn't set up. An admin adds the key on the web, in Settings › Admin.")
    r = httpx.get(f"{STEAM_API}{path}", params={"key": key, "format": "json", **params}, timeout=20)
    if r.status_code in (401, 403):
        raise HTTPException(502, "Steam refused the API key")
    r.raise_for_status()
    return r.json()


def steam_resolve(text):
    """A SteamID64, a profile URL or a custom URL name → (steamid, persona, public?)."""
    t = (text or "").strip().rstrip("/")
    m = re.search(r"(7656\d{13})", t)
    sid = m.group(1) if m else None
    if not sid:
        vanity = re.sub(r"^.*steamcommunity\.com/id/", "", t)
        d = steam_get("/ISteamUser/ResolveVanityURL/v1/", vanityurl=vanity).get("response") or {}
        if d.get("success") != 1:
            raise HTTPException(404, "Steam doesn't know that profile. Paste the profile link.")
        sid = d["steamid"]
    p = ((steam_get("/ISteamUser/GetPlayerSummaries/v2/", steamids=sid).get("response") or {}).get("players") or [{}])[0]
    if not p:
        raise HTTPException(404, "Steam doesn't know that profile")
    return sid, p.get("personaname") or sid, p.get("communityvisibilitystate") == 3


def steam_owned(sid):
    d = steam_get("/IPlayerService/GetOwnedGames/v1/", steamid=sid, include_appinfo=1,
                  include_played_free_games=1).get("response") or {}
    return d.get("games")       # None when the profile's game details are private


def steam_game_id(con, appid, name):
    """IGDB id for a Steam app: IGDB's own Steam cross-reference, then an exact-title search."""
    r = con.execute("SELECT game_id FROM game_external WHERE source='steam' AND ext=?", (str(appid),)).fetchone()
    if r:
        return r["game_id"]
    gid = None
    d = igdb("external_games", f'fields game; where uid = "{appid}" & external_game_source = 1; limit 1;')
    if d:
        gid = d[0].get("game")
    if not gid and name:
        n = name.replace('"', "")
        d = igdb("games", f'search "{n}"; fields {GM_FIELDS}; where version_parent = null; limit 10;')
        for h in d or []:
            if _norm_txt(h.get("name")) == _norm_txt(name):
                gid = h["id"]; break
    if gid and not con.execute("SELECT 1 FROM games WHERE id=?", (gid,)).fetchone():
        g = igdb_game(gid)
        if g:
            upsert_game(con, g)
        else:
            gid = None
    if d is not None or gid:       # don't cache a miss caused by IGDB being down
        con.execute("INSERT OR REPLACE INTO game_external(source,ext,game_id) VALUES('steam',?,?)", (str(appid), gid))
    return gid


def steam_prefetch(appids):
    """Resolve many Steam apps to IGDB games in a handful of queries — an import can be
    hundreds of games. Hits are remembered in game_external; misses are left for
    steam_game_id's one-at-a-time title search. False if IGDB didn't answer."""
    apps = [str(x) for x in appids]
    if not apps:
        return True
    ok_all = True
    with db() as con:
        known = {r["ext"] for r in con.execute(
            f"SELECT ext FROM game_external WHERE source='steam' AND ext IN ({_ph(apps)})", apps)}
    todo = [x for x in apps if x not in known]
    for i in range(0, len(todo), 200):
        chunk = ",".join(f'"{x}"' for x in todo[i:i + 200])
        d = igdb("external_games", f"fields game,uid; where uid = ({chunk}) & external_game_source = 1; limit 500;")
        ok_all = ok_all and d is not None
        hits = {}
        for x in d or []:
            if x.get("game") and x.get("uid"):
                hits.setdefault(x["uid"], x["game"])
        need = sorted(set(hits.values()))
        if not need:
            continue
        with db() as con:
            have = {r["id"] for r in con.execute(f"SELECT id FROM games WHERE id IN ({_ph(need)})", need)}
        missing = [g for g in need if g not in have]
        for j in range(0, len(missing), 100):
            rows = igdb("games", f"fields {GM_FIELDS}; where id = ({','.join(map(str, missing[j:j + 100]))}); limit 100;")
            ok_all = ok_all and rows is not None
            with db() as con:
                for g in rows or []:
                    upsert_game(con, igdb_row(g))
        with db() as con:
            ok = {r["id"] for r in con.execute(f"SELECT id FROM games WHERE id IN ({_ph(need)})", need)}
            for ext, gid in hits.items():
                if gid in ok:
                    con.execute("INSERT OR REPLACE INTO game_external(source,ext,game_id) VALUES('steam',?,?)", (ext, gid))
    return ok_all


STEAM_IMPORT_MIN = 30        # minutes: below this an old game was only tried, so it stays off the shelf


def steam_sync_account(uid):
    with _acct_claim(("steam", uid)) as got:
        if not got:
            return {"added": 0, "busy": True}
        return _steam_sync(uid)


def _steam_sync(uid):
    """Steam keeps no play-by-play, only each game's lifetime minutes and when it was last
    played. So the first sync imports the history as it stands — every game played for a
    while lands with its lifetime total (recently played on Playing, the rest on Played) —
    and from then on each poll's difference becomes, or extends, a session."""
    with db() as con:
        a = con.execute("SELECT * FROM game_accounts WHERE user_id=? AND provider='steam'", (uid,)).fetchone()
        u = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not a or not user_feats(u).get("games"):
        return {"added": 0}
    hist = _acct_history(a)
    importing, catalogue_ok = not hist.get("done"), True
    err, added, imported = None, 0, 0
    try:
        owned = steam_owned(a["account_id"])
        if owned is None:
            raise HTTPException(400, "Your Steam game details are private. Set them to Public in Steam's privacy settings.")
        now = datetime.now()
        with db() as con:
            snap = {r["appid"]: r for r in con.execute("SELECT * FROM steam_playtime WHERE user_id=?", (uid,))}
        plan = []
        for g in owned:
            appid, total = g["appid"], g.get("playtime_forever") or 0
            last = g.get("rtime_last_played") or 0
            prev = snap.get(appid)
            delta = total - (prev["minutes"] if prev else 0)
            recent = bool(last and last > time.time() - STEAM_RECENT_DAYS * 86400)
            track = (delta > 0 and prev is not None) or \
                    (importing and total > 0 and (recent or total >= STEAM_IMPORT_MIN))
            plan.append((g, appid, total, last, prev, delta, recent, track))
        if importing:
            catalogue_ok = steam_prefetch([p[1] for p in plan if p[7] and not (p[4] and p[4]["game_id"])])
        for g, appid, total, last, prev, delta, recent, track in plan:
            gid = prev["game_id"] if prev and prev["game_id"] else None
            if track and not gid:
                with db() as con:
                    gid = steam_game_id(con, appid, g.get("name"))
            with db() as con:
                con.execute("""INSERT INTO steam_playtime(user_id,appid,minutes,last_played,game_id,name,polled_at)
                    VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id,appid) DO UPDATE SET minutes=excluded.minutes,
                    last_played=excluded.last_played, game_id=COALESCE(excluded.game_id, steam_playtime.game_id),
                    name=excluded.name, polled_at=excluded.polled_at""",
                    (uid, appid, total, last, gid, g.get("name"), now.isoformat()))
                if not track or not gid:
                    continue
                ended = datetime.fromtimestamp(last) if last else now
                played = ended.isoformat(timespec="seconds") if last or delta > 0 else None
                # new to the shelf: it arrives with its whole Steam history as the total, less
                # whatever this poll adds as a session below
                base = total - (delta if prev and delta > 0 else 0)
                ins = con.execute("""INSERT OR IGNORE INTO game_states(user_id,game_id,state,platform,minutes,
                    started_at,last_played_at,added_at,updated_at) VALUES(?,?,?,'PC',?,?,?,?,?)""",
                    (uid, gid, "playing" if recent or (prev and delta > 0) else "played", base,
                     played if recent else None, played, now.isoformat(), now.isoformat()))
                imported += ins.rowcount
                if prev is None or delta <= 0:
                    continue
                _gm_add_growth(con, uid, gid, "steam", appid, played, delta, {"appid": appid}, now)
                added += 1
        if importing:
            # with IGDB down, games couldn't be matched: keep importing on the next poll
            _save_history(uid, "steam", {"done": catalogue_ok, "games": (hist.get("games") or 0) + imported,
                                         "finished_at": now.isoformat() if catalogue_ok else None})
    except (HTTPException, httpx.HTTPError) as e:
        err = _sync_error(e, "Steam")
        log.warning("steam sync for user %s: %s", uid, err)
    _record_sync(uid, "steam", err)
    return {"added": added, "imported": imported, "error": err}


def steam_sync_all():
    if _sync_running["steam"]:
        return
    _sync_running["steam"] = True
    try:
        stale = (datetime.now() - timedelta(minutes=STEAM_SYNC_MINUTES - 1)).isoformat()
        with db() as con:
            if not setting(con, "steam_api_key"):
                return
            uids = [r["user_id"] for r in con.execute("""SELECT user_id FROM game_accounts WHERE provider='steam'
                AND (last_sync_at IS NULL OR last_sync_at < ?)""", (stale,))]
        for uid in uids:
            steam_sync_account(uid)
    finally:
        _sync_running["steam"] = False


# PlayStation and Nintendo: like Steam, each reports a lifetime total per game, so every
# poll's difference becomes a session. Unofficial endpoints (the ones Sony's and Nintendo's
# own apps use), signed in per member; tokens live in game_accounts.token.
PLAYTIME_SOURCES = ("psn", "nintendo")
PLAYTIME_RECENT_DAYS = 14
IGDB_PLATFORMS = {"PS4": 48, "PS5": 167, "Switch": 130, "Switch 2": 508}
PLATFORM_YEAR = {"PS4": 2013, "PS5": 2020, "Switch": 2017, "Switch 2": 2025}
# store titles that aren't games: demos and media apps stay off the shelf
GM_NOT_A_GAME = re.compile(r"\b(demo|trial|beta)\b|youtube|netflix|sharefactory|hulu|disney\+|spotify|twitch|"
                           r"prime video|crunchyroll|plex|nintendo switch online|entertainment system|"
                           r"nintendo classics|media player", re.I)


def _gm_clean_title(n):
    """A store title as a search term: no trademark marks or edition/platform tails."""
    n = re.sub(r"[™®©]", " ", n or "")
    n = re.sub(r"\s*(PS4\s*&\s*PS5|\((PlayStation\s*5|PS[45])\)|[–-]\s*Nintendo Switch 2 Edition.*$|Trophy Set|Trophies)\s*",
               " ", n, flags=re.I)
    return re.sub(r"\s+", " ", n).strip(" -:–")


def _gm_match_name(con, source, ext, name, platform=None):
    """(IGDB id or None, whether that's IGDB's answer) for a store title by name, remembered
    in game_external. Only a title match is trusted; a miss is cached too, unless IGDB
    didn't answer."""
    r = con.execute("SELECT game_id FROM game_external WHERE source=? AND ext=?", (source, str(ext))).fetchone()
    if r:
        return r["game_id"], True
    q = _gm_clean_title(name).replace('"', "")
    if not q:
        return None, True
    skip = ",".join(map(str, GM_SKIP_TYPES))
    pid = IGDB_PLATFORMS.get(platform or "")
    gid, answered = None, True
    for where in ([f" & platforms = ({pid})"] if pid else []) + [""]:
        d = igdb("games", f'search "{q}"; fields {GM_FIELDS}; where version_parent = null & game_type != ({skip}){where}; limit 20;')
        if d is None:
            answered = False
            continue
        rows = sorted((igdb_row(g) for g in d), key=lambda x: -_gm_rank(q, x))
        if not where and platform in PLATFORM_YEAR:
            # without the platform filter, a game older than the console can't be the one played on it
            rows = [x for x in rows if not x["year"] or x["year"] >= PLATFORM_YEAR[platform] - 1]
        nq = _norm_txt(q)
        hit = next((x for x in rows if _norm_txt(x["title"]) == nq), None)
        if not hit:
            # "Snipperclips" → "Snipperclips: Cut It Out, Together!" is safe; a bare "Call of
            # Duty" prefixes a dozen games, so a partial match only counts when it's the only one
            part = [x for x in rows if _norm_txt(x["title"]).startswith(nq) or nq.startswith(_norm_txt(x["title"]))]
            hit = part[0] if len(part) == 1 else None
        if hit:
            upsert_game(con, hit)
            gid = hit["id"]
            break
    if answered or gid:
        con.execute("INSERT OR REPLACE INTO game_external(source,ext,game_id) VALUES(?,?,?)", (source, str(ext), gid))
    return gid, bool(answered or gid)


def _playtime_sync(uid, source, rows, importing):
    """Fold one poll of lifetime totals into the shelf. rows: dicts with ext, name, total
    (minutes), last and first (local ISO or None) and platform. On the first sync
    (`importing`), a title not matched to a game before brings its lifetime total, added to
    the game's shelf entry so the same game on two platforms sums. After that, growth becomes
    a session. Returns (sessions added, titles imported, whether IGDB answered for them all)."""
    now = datetime.now()
    with db() as con:
        snap = {r["ext"]: r for r in con.execute("SELECT * FROM game_playtime WHERE user_id=? AND source=?", (uid, source))}
    added = imported = 0
    catalogue_ok = True
    for g in rows:
        ext, total = str(g["ext"]), int(g.get("total") or 0)
        prev = snap.get(ext)
        delta = total - (prev["minutes"] or 0) if prev else 0
        gid = prev["game_id"] if prev and prev["game_id"] else None
        lifetime = importing and not gid and total > 0
        track = (lifetime or (prev is not None and delta > 0)) and not GM_NOT_A_GAME.search(g.get("name") or "")
        with db() as con:
            if track and not gid:
                gid, answered = _gm_match_name(con, source, ext, g.get("name"), g.get("platform"))
                if not answered:
                    # saving this total would make its minutes look counted: leave it for the next poll
                    catalogue_ok = False
                    continue
            con.execute("""INSERT INTO game_playtime(user_id,source,ext,name,platform,minutes,last_played,game_id,polled_at)
                VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(user_id,source,ext) DO UPDATE SET name=excluded.name,
                platform=excluded.platform, minutes=excluded.minutes, last_played=excluded.last_played,
                game_id=COALESCE(excluded.game_id, game_playtime.game_id), polled_at=excluded.polled_at""",
                (uid, source, ext, g.get("name"), g.get("platform"), total, g.get("last"), gid, now.isoformat()))
            if not track or not gid:
                continue
            last = g.get("last") or now.isoformat(timespec="seconds")
            recent = last >= (now - timedelta(days=PLAYTIME_RECENT_DAYS)).isoformat()
            if lifetime:
                # lifetime arrives as the total: no session, since there's no telling when
                st = con.execute("SELECT 1 FROM game_states WHERE user_id=? AND game_id=?", (uid, gid)).fetchone()
                if st:
                    con.execute("""UPDATE game_states SET minutes=COALESCE(minutes,0)+?,
                        started_at=CASE WHEN ? IS NOT NULL AND (started_at IS NULL OR started_at>?) THEN ? ELSE started_at END,
                        last_played_at=MAX(COALESCE(last_played_at,''), ?),
                        state=CASE WHEN ? AND state IN ('want','paused','dropped','played') THEN 'playing' ELSE state END,
                        platform=COALESCE(platform, ?), updated_at=? WHERE user_id=? AND game_id=?""",
                        (total, g.get("first"), g.get("first"), g.get("first"), last, recent, g.get("platform"),
                         now.isoformat(), uid, gid))
                else:
                    con.execute("""INSERT INTO game_states(user_id,game_id,state,platform,minutes,started_at,last_played_at,
                        added_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)""", (uid, gid, "playing" if recent else "played",
                        g.get("platform"), total, g.get("first"), last, now.isoformat(), now.isoformat()))
                imported += 1
                continue
            if not con.execute("SELECT 1 FROM game_states WHERE user_id=? AND game_id=?", (uid, gid)).fetchone():
                _gm_add_state(con, uid, gid, "playing", platform=g.get("platform"), when=last)
            _gm_add_growth(con, uid, gid, source, ext, last, delta, {"title": ext, "platform": g.get("platform")}, now)
            added += 1
    return added, imported, catalogue_ok


def _utc_local(s):
    """Sony/Nintendo UTC timestamps as household-local naive ISO, like everything else."""
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(re.sub(r"(\.\d{1,6})\d*", r"\1", s.replace("Z", "+00:00")))
    except ValueError:
        return None
    return (dt.astimezone().replace(tzinfo=None) if dt.tzinfo else dt).isoformat(timespec="seconds")


def _iso_minutes(d):
    """PlayStation's playDuration ("PT228H56M33S") in whole minutes."""
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?", d or "")
    return (int(m.group(1) or 0) * 1440 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)) if m else 0


class LinkError(Exception):
    pass


PSN_AUTH = "https://ca.account.sony.com/api/authz/v3/oauth"
PSN_CLIENT = "09515159-7237-4370-9b40-3806e67c0891"
PSN_BASIC = "MDk1MTUxNTktNzIzNy00MzcwLTliNDAtMzgwNmU2N2MwODkxOnVjUGprYTV0bnRCMktxc1A="
PSN_REDIRECT = "com.scee.psxandroid.scecompcall://redirect"
PSN_UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) PlayStationApp"}


def _psn_token_call(form):
    r = httpx.post(f"{PSN_AUTH}/token", data=form, timeout=20, headers={**PSN_UA, "Authorization": f"Basic {PSN_BASIC}"})
    if r.status_code != 200:
        raise LinkError("PlayStation sign-in has expired. Paste a new npsso in Settings › Game accounts.")
    d = r.json()
    return {"access": d["access_token"], "access_exp": time.time() + int(d.get("expires_in") or 3600) - 60,
            "refresh": d.get("refresh_token"),
            "refresh_exp": time.time() + int(d.get("refresh_token_expires_in") or 5_184_000)}


def psn_sign_in(npsso):
    """npsso (from ca.account.sony.com/api/v1/ssocookie) → tokens, the same way the PS App signs in."""
    r = httpx.get(f"{PSN_AUTH}/authorize", timeout=20, follow_redirects=False, headers={**PSN_UA, "Cookie": f"npsso={npsso}"},
                  params={"access_type": "offline", "client_id": PSN_CLIENT, "redirect_uri": PSN_REDIRECT,
                          "response_type": "code", "scope": "psn:mobile.v2.core psn:clientapp"})
    code = urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get("location") or "").query).get("code", [None])[0]
    if not code:
        raise LinkError("Sony didn't accept that npsso. Sign in at playstation.com and copy a fresh one.")
    return _psn_token_call({"code": code, "redirect_uri": PSN_REDIRECT, "grant_type": "authorization_code", "token_format": "jwt"})


def _psn_access(uid, tok):
    if tok.get("access") and tok.get("access_exp", 0) > time.time():
        return tok["access"]
    if not tok.get("refresh") or tok.get("refresh_exp", 0) < time.time():
        raise LinkError("PlayStation sign-in has expired. Paste a new npsso in Settings › Game accounts.")
    new = _psn_token_call({"refresh_token": tok["refresh"], "grant_type": "refresh_token", "token_format": "jwt",
                           "scope": "psn:mobile.v2.core psn:clientapp"})
    if not new.get("refresh"):
        new.update(refresh=tok["refresh"], refresh_exp=tok["refresh_exp"])
    tok.update(new)
    with db() as con:
        con.execute("UPDATE game_accounts SET token=? WHERE user_id=? AND provider='psn'", (json.dumps(tok), uid))
    return tok["access"]


def psn_get(access, path):
    r = httpx.get(f"https://m.np.playstation.com/api{path}", timeout=30, headers={**PSN_UA, "Authorization": f"Bearer {access}"})
    if r.status_code in (401, 403):
        raise LinkError("PlayStation refused the saved sign-in. Paste a new npsso in Settings › Game accounts.")
    r.raise_for_status()
    return r.json()


def psn_profile(access):
    """The member's PSN online ID for display. Best effort: linking never fails over a name."""
    tries = (("https://m.np.playstation.com/api/userProfile/v1/internal/users/me/profiles", "onlineId"),
             ("https://us-prof.np.community.playstation.net/userProfile/v1/users/me/profile2?fields=onlineId", "profile"))
    for url, key in tries:
        try:
            r = httpx.get(url, timeout=15, headers={**PSN_UA, "Authorization": f"Bearer {access}"})
            if r.status_code == 200:
                d = r.json()
                name = d.get("onlineId") or (d.get(key) or {}).get("onlineId") if isinstance(d, dict) else None
                if name:
                    return name
            log.info("psn profile %s: HTTP %s", url.split("/")[2], r.status_code)
        except (httpx.HTTPError, ValueError) as e:
            log.info("psn profile: %r", e)
    return None


def psn_titles(access):
    out, off = [], 0
    while True:
        d = psn_get(access, f"/gamelist/v2/users/me/titles?categories=ps4_game,ps5_native_game&limit=200&offset={off}")
        for t in d.get("titles") or []:
            out.append({"ext": t["titleId"], "name": t.get("name"), "total": _iso_minutes(t.get("playDuration")),
                        "first": _utc_local(t.get("firstPlayedDateTime")), "last": _utc_local(t.get("lastPlayedDateTime")),
                        "platform": "PS5" if t.get("category") == "ps5_native_game" else "PS4"})
        if not d.get("nextOffset"):
            return out
        off = d["nextOffset"]


NS_CLIENT = "5c38e31cd085304b"
NS_REDIRECT = f"npf{NS_CLIENT}://auth"
NS_ACCOUNTS = "https://accounts.nintendo.com/connect/1.0.0"
NS_HEADERS = {"User-Agent": "marquee/1.0", "Accept": "application/json"}
_ns_pending = {}


def nintendo_auth_url(uid):
    """A Nintendo Account sign-in (the Nintendo Store app's, PKCE) whose "Select this person"
    link the member pastes back. The verifier lives in memory for 20 minutes."""
    v, st = secrets.token_urlsafe(32), secrets.token_urlsafe(36)
    _ns_pending[uid] = {"v": v, "s": st, "exp": time.time() + 1200}
    ch = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()
    return f"{NS_ACCOUNTS}/authorize?" + urllib.parse.urlencode({
        "state": st, "redirect_uri": NS_REDIRECT, "client_id": NS_CLIENT,
        "scope": "openid user user.mii user.email user.links[].id", "response_type": "session_token_code",
        "session_token_code_challenge": ch, "session_token_code_challenge_method": "S256"})


def nintendo_sign_in(uid, link):
    p = _ns_pending.get(uid)
    if not p or p["exp"] < time.time():
        raise LinkError("That sign-in has timed out. Press Open Nintendo sign-in again.")
    frag = urllib.parse.parse_qs(link.split("#", 1)[1]) if "#" in (link or "") else {}
    if frag.get("state", [None])[0] != p["s"] or not frag.get("session_token_code"):
        raise LinkError(f"That isn't the link from the button. It starts with {NS_REDIRECT}#")
    r = httpx.post(f"{NS_ACCOUNTS}/api/session_token", timeout=20, headers=NS_HEADERS, data={
        "client_id": NS_CLIENT, "session_token_code": frag["session_token_code"][0], "session_token_code_verifier": p["v"]})
    if r.status_code != 200:
        raise LinkError("Nintendo didn't accept that link. Links work once, for a few minutes.")
    _ns_pending.pop(uid, None)
    return {"session": r.json()["session_token"]}


def _ns_access(tok):
    if tok.get("access") and tok.get("access_exp", 0) > time.time():
        return tok["access"]
    r = httpx.post(f"{NS_ACCOUNTS}/api/token", timeout=20, headers=NS_HEADERS, json={
        "client_id": NS_CLIENT, "session_token": tok["session"],
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer-session-token"})
    if r.status_code != 200:
        raise LinkError("Nintendo sign-in has expired. Link it again in Settings › Game accounts.")
    d = r.json()
    tok.update(access=d["access_token"], access_exp=time.time() + int(d.get("expires_in") or 900) - 60)
    return tok["access"]


def nintendo_titles(access):
    r = httpx.get("https://app-api.znej.nintendo.com/api/v2.0/users/me/play_histories", timeout=30,
                  headers={**NS_HEADERS, "Authorization": f"Bearer {access}", "gentry-locale": "en-US"})
    if r.status_code in (401, 403):
        raise LinkError("Nintendo refused the saved sign-in. Link it again in Settings › Game accounts.")
    r.raise_for_status()
    return [{"ext": g["titleId"], "name": g.get("titleName"), "total": g.get("totalPlayedMinutes") or 0,
             "first": _utc_local(g.get("firstPlayedAt")), "last": _utc_local(g.get("lastPlayedAt")),
             "platform": "Switch 2" if (g.get("platform") or g.get("deviceType")) == "BEE" else "Switch"}
            for g in r.json().get("playHistories") or []]


def nintendo_profile(access):
    try:
        r = httpx.get("https://api.accounts.nintendo.com/2.0.0/users/me", timeout=20,
                      headers={**NS_HEADERS, "Authorization": f"Bearer {access}"})
        return r.json().get("nickname") if r.status_code == 200 else None
    except httpx.HTTPError:
        return None


def playtime_sync_account(uid, source):
    with _acct_claim((source, uid)) as got:
        if not got:
            return {"added": 0, "busy": True}
        with db() as con:
            a = con.execute("SELECT * FROM game_accounts WHERE user_id=? AND provider=?", (uid, source)).fetchone()
            u = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if not a or not user_feats(u).get("games"):
            return {"added": 0}
        hist = _acct_history(a)
        err, added, imported = None, 0, 0
        try:
            tok = json.loads(a["token"] or "{}")
            if source == "psn":
                rows = psn_titles(_psn_access(uid, tok))
            else:
                rows = nintendo_titles(_ns_access(tok))
            added, imported, catalogue_ok = _playtime_sync(uid, source, rows, importing=not hist.get("done"))
            if not hist.get("done"):
                # as with Steam: titles IGDB couldn't be asked about are imported on the next poll
                _save_history(uid, source, {"done": catalogue_ok, "games": (hist.get("games") or 0) + imported,
                                            "finished_at": datetime.now().isoformat() if catalogue_ok else None})
        except (LinkError, httpx.HTTPError, ValueError, KeyError) as e:
            err = _sync_error(e, "PlayStation" if source == "psn" else "Nintendo")
            log.warning("%s sync for user %s: %s", source, uid, err)
        _record_sync(uid, source, err)
        return {"added": added, "imported": imported, "error": err}


def playtime_sync_all():
    stale = (datetime.now() - timedelta(minutes=STEAM_SYNC_MINUTES - 1)).isoformat()
    with db() as con:
        accts = [(r["user_id"], r["provider"]) for r in con.execute(f"""SELECT user_id, provider FROM game_accounts
            WHERE provider IN ({_ph(PLAYTIME_SOURCES)}) AND (last_sync_at IS NULL OR last_sync_at < ?)""",
            (*PLAYTIME_SOURCES, stale))]
    for uid, src in accts:
        playtime_sync_account(uid, src)


def games_history_loop():
    """Riot history imports, resumed after a restart or a new key: five minutes per account
    per round, so one long history never holds up another member's."""
    time.sleep(150)
    while True:
        moved = False
        try:
            with db() as con:
                if setting(con, "riot_api_key"):
                    uids = [r["user_id"] for r in con.execute(
                        "SELECT user_id, history FROM game_accounts WHERE provider='riot'")
                        if not _acct_history(r).get("done")]
                else:
                    uids = []
            for uid in uids:
                moved = riot_history_account(uid, budget=300) or moved
        except Exception:  # noqa: BLE001
            log.exception("games history loop failed")
        time.sleep(30 if moved else 600)


@app.get("/api/games/accounts")
def games_accounts(user=Depends(current_user)):
    with db() as con:
        rows = con.execute("SELECT * FROM game_accounts WHERE user_id=?", (user["id"],)).fetchall()
        avail = {"riot": bool(setting(con, "riot_api_key")), "steam": bool(setting(con, "steam_api_key")),
                 "igdb": bool(igdb_creds(con)), "psn": True, "nintendo": True}
        counts = {r["source"]: (r["n"], r["first"]) for r in con.execute("""SELECT source, COUNT(*) n,
            MIN(started_at) first FROM game_sessions WHERE user_id=? GROUP BY source""", (user["id"],))}
        # games each lifetime-total source is following (matched to IGDB), whether they came
        # in on the first sync or were already on the shelf from an earlier import
        tracked = {r["source"]: r["n"] for r in con.execute("""SELECT source, COUNT(*) n FROM game_playtime
            WHERE user_id=? AND game_id IS NOT NULL GROUP BY source""", (user["id"],))}
        tracked["steam"] = con.execute("SELECT COUNT(*) FROM steam_playtime WHERE user_id=? AND game_id IS NOT NULL",
                                       (user["id"],)).fetchone()[0]
    def hist(r):
        h = _acct_history(r)
        return {"done": bool(h.get("done")), "error": h.get("error"), "games": tracked.get(r["provider"], h.get("games")),
                "oldest": counts.get(r["provider"], (0, None))[1]}
    return {"available": avail, "regions": RIOT_REGIONS,
            "accounts": [{"provider": r["provider"], "display": r["display"], "region": r["region"],
                          "linked_at": r["linked_at"], "last_sync_at": r["last_sync_at"],
                          "last_ok_at": r["last_ok_at"], "error": r["last_error"],
                          "sessions": counts.get(r["provider"], (0, None))[0], "history": hist(r)} for r in rows]}


@app.post("/api/games/accounts/{provider}")
def games_link(provider: str, user=Depends(current_user), body=Depends(json_body)):
    _gm_require(user)
    uid, now = user["id"], datetime.now().isoformat()
    if provider == "riot":
        region = body.get("region") or "americas"
        if region not in RIOT_REGIONS:
            raise HTTPException(400, "unknown region")
        with db() as con:
            key = setting(con, "riot_api_key")
        if not key:
            raise HTTPException(503, "Riot isn't set up. An admin adds the key on the web, in Settings › Admin.")
        puuid, disp = riot_resolve(str(body.get("riot_id") or "").strip(), region)
        with db() as con:
            con.execute("""INSERT OR REPLACE INTO game_accounts(user_id,provider,account_id,display,region,key_fp,
                linked_at,cursor) VALUES(?,?,?,?,?,?,?,NULL)""", (uid, "riot", puuid, disp, region, _key_fp(key), now))
        threading.Thread(target=riot_link_job, args=(uid,), daemon=True).start()
        return {"ok": True, "display": disp}
    if provider == "steam":
        sid, persona, public = steam_resolve(str(body.get("profile") or ""))
        if not public:
            raise HTTPException(400, f"{persona}'s Steam profile is private. Set it to Public first.")
        with db() as con:
            con.execute("""INSERT OR REPLACE INTO game_accounts(user_id,provider,account_id,display,region,key_fp,
                linked_at) VALUES(?,?,?,?,NULL,NULL,?)""", (uid, "steam", sid, persona, now))
            con.execute("DELETE FROM steam_playtime WHERE user_id=?", (uid,))
        threading.Thread(target=steam_sync_account, args=(uid,), daemon=True).start()
        return {"ok": True, "display": persona}
    if provider in PLAYTIME_SOURCES:
        try:
            if provider == "psn":
                # the Sony page shows {"npsso":"…"}: take the value whether or not the JSON came along
                raw = str(body.get("npsso") or "")
                m = re.search(r"[A-Za-z0-9]{64}", raw)
                tok = psn_sign_in(m.group(0) if m else raw.strip())
                disp = psn_profile(tok["access"]) or "PlayStation"
            else:
                tok = nintendo_sign_in(uid, str(body.get("link") or "").strip())
                disp = nintendo_profile(_ns_access(tok)) or "Nintendo"
        except LinkError as e:
            raise HTTPException(400, str(e))
        except httpx.HTTPError as e:
            log.warning("%s link for user %s: %r", provider, uid, e)
            # a 4xx, so the app shows this rather than its generic "restarting" message
            raise HTTPException(400, f"The {'PlayStation' if provider == 'psn' else 'Nintendo'} sign-in "
                                     "didn't go through. Try again in a minute.")
        with db() as con:
            # keeps game_playtime: a relink carries on from the last totals rather than re-importing
            con.execute("""INSERT INTO game_accounts(user_id,provider,account_id,display,linked_at,token)
                VALUES(?,?,?,?,?,?) ON CONFLICT(user_id,provider) DO UPDATE SET display=excluded.display,
                token=excluded.token, last_error=NULL""", (uid, provider, disp, disp, now, json.dumps(tok)))
        threading.Thread(target=playtime_sync_account, args=(uid, provider), daemon=True).start()
        return {"ok": True, "display": disp}
    raise HTTPException(404, "unknown provider")


@app.get("/api/games/accounts/nintendo/start")
def games_nintendo_start(user=Depends(current_user)):
    _gm_require(user)
    return {"url": nintendo_auth_url(user["id"])}


@app.post("/api/games/accounts/{provider}/sync")
def games_sync_now(provider: str, user=Depends(current_user)):
    _gm_require(user)
    if provider == "riot":
        return riot_sync_account(user["id"])
    if provider == "steam":
        return steam_sync_account(user["id"])
    if provider in PLAYTIME_SOURCES:
        return playtime_sync_account(user["id"], provider)
    raise HTTPException(404, "unknown provider")


@app.post("/api/games/accounts/{provider}/unlink")
def games_unlink(provider: str, user=Depends(current_user), body=Depends(json_body)):
    """Stop syncing. Play already recorded stays unless asked to go too."""
    with db(write=True) as con:
        con.execute("DELETE FROM game_accounts WHERE user_id=? AND provider=?", (user["id"], provider))
        if provider == "steam":
            con.execute("DELETE FROM steam_playtime WHERE user_id=?", (user["id"],))
        if body.get("forget"):
            # PlayStation and Nintendo add each title's lifetime total to the shelf, sessions
            # included, so that total is what comes off. Sessions alone would leave the rest
            # behind, and linking again would add it a second time.
            tbl, own = (("game_playtime", " AND game_id IS NOT NULL") if provider in PLAYTIME_SOURCES
                        else ("game_sessions", ""))
            gone = con.execute(f"""SELECT game_id, SUM(minutes) m FROM {tbl} WHERE user_id=? AND source=?{own}
                    GROUP BY game_id""", (user["id"], provider)).fetchall()
            con.execute("DELETE FROM game_playtime WHERE user_id=? AND source=?", (user["id"], provider))
            for r in gone:
                con.execute("UPDATE game_states SET minutes=MAX(0, COALESCE(minutes,0)-?) WHERE user_id=? AND game_id=?",
                            (r["m"] or 0, user["id"], r["game_id"]))
            con.execute("DELETE FROM game_sessions WHERE user_id=? AND source=?", (user["id"], provider))
    return {"ok": True}


@app.exception_handler(404)
async def spa_fallback(request: Request, exc):
    if request.url.path.startswith(("/api/", "/static/", "/avatars/", "/banners/")):
        # a handler that said why keeps its words; an unknown path only has Starlette's
        why = getattr(exc, "detail", None)
        return JSONResponse({"detail": why if why and why != "Not Found" else "not found"}, status_code=404)
    return FileResponse(os.path.join(STATIC, "index.html"), headers={"Cache-Control": "no-cache"})


def seed_milestones(con):
    """Everything already finished when this feature shipped is recorded as *seen* —
    years of history must not turn into a confetti storm on first launch. Runs once."""
    if setting(con, "milestones_seeded"):
        return
    pairs = con.execute("""SELECT DISTINCT user_id, show_id FROM watches WHERE season>0""").fetchall()
    for p in pairs:
        record_milestones(con, p["user_id"], p["show_id"], seen=True)
    con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('milestones_seeded',?)",
                (datetime.now().isoformat(),))
    log.info("seeded milestones for %d user/show pairs", len(pairs))


def fix_game_release_dates(con):
    """Release dates used to be read off IGDB's midnight-UTC stamps in household time, so west
    of Greenwich every one was stored a day early. Runs once."""
    if setting(con, "igdb_dates_utc"):
        return
    n = 0
    for r in con.execute("SELECT id, release_date FROM games WHERE release_date IS NOT NULL").fetchall():
        try:
            d = datetime.combine(date.fromisoformat(r["release_date"]), datetime.min.time())
        except ValueError:
            continue
        # the stored day began the evening before only if midnight UTC falls on it here
        nxt = d + timedelta(days=1)
        if nxt.replace(tzinfo=timezone.utc).astimezone().date() == d.date():
            con.execute("UPDATE games SET release_date=?, year=? WHERE id=?",
                        (nxt.date().isoformat(), nxt.year, r["id"]))
            n += 1
    con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('igdb_dates_utc',?)", (datetime.now().isoformat(),))
    if n:
        log.info("moved %d game release dates to the right day", n)


def run_every(interval, delay, *fns):
    """Call fns in turn on a background thread: first after `delay` seconds, so startup can
    settle, then with `interval` seconds between rounds. One that raises is logged and
    doesn't stop the others."""
    def loop():
        time.sleep(delay)
        while True:
            for fn in fns:
                try:
                    fn()
                except Exception:  # noqa: BLE001
                    log.exception("%s failed", fn.__name__)
            time.sleep(interval)
    threading.Thread(target=loop, daemon=True).start()


@app.on_event("startup")
def startup():
    with db() as con:
        con.execute("PRAGMA journal_mode=WAL")       # remembered by the database file itself
        con.executescript(SCHEMA)
        for stmt in ("ALTER TABLE episodes ADD COLUMN overview TEXT",
                     "ALTER TABLE episodes ADD COLUMN still TEXT",
                     "ALTER TABLE users ADD COLUMN plex_token TEXT",
                     "ALTER TABLE sessions ADD COLUMN device_name TEXT",
                     "ALTER TABLE sessions ADD COLUMN last_seen TEXT",
                     "ALTER TABLE episodes ADD COLUMN source TEXT DEFAULT 'tmdb'",
                     "ALTER TABLE shows ADD COLUMN details TEXT",
                     "ALTER TABLE episodes ADD COLUMN details TEXT",
                     "ALTER TABLE episodes ADD COLUMN rating REAL",
                     "ALTER TABLE users ADD COLUMN avatar TEXT",
                     "ALTER TABLE users ADD COLUMN display_name TEXT",
                     "ALTER TABLE movies ADD COLUMN details TEXT",
                     "ALTER TABLE users ADD COLUMN banner TEXT",
                     "ALTER TABLE users ADD COLUMN features TEXT",
                     "ALTER TABLE books ADD COLUMN genres TEXT",
                     "ALTER TABLE books ADD COLUMN chapters INTEGER",
                     "ALTER TABLE books ADD COLUMN series TEXT",
                     "ALTER TABLE books ADD COLUMN series_pos REAL",
                     "ALTER TABLE books ADD COLUMN hardcover_id INTEGER",
                     "ALTER TABLE books ADD COLUMN rating REAL",
                     "ALTER TABLE books ADD COLUMN slug TEXT",
                     # where the story ends, before the back matter (see book_end)
                     "ALTER TABLE books ADD COLUMN content_end REAL",
                     "ALTER TABLE books ADD COLUMN end_page INTEGER",
                     "CREATE UNIQUE INDEX IF NOT EXISTS idx_books_hc ON books(hardcover_id)",
                     "ALTER TABLE book_states ADD COLUMN mode TEXT",
                     "ALTER TABLE manga_states ADD COLUMN mode TEXT",
                     "ALTER TABLE lists ADD COLUMN visibility TEXT DEFAULT 'private'",
                     "ALTER TABLE shows ADD COLUMN imdb_id TEXT",
                     "ALTER TABLE shows ADD COLUMN imdb_rating REAL",
                     "ALTER TABLE shows ADD COLUMN imdb_votes INTEGER",
                     "ALTER TABLE shows ADD COLUMN imdb_checked TEXT",
                     "ALTER TABLE movies ADD COLUMN imdb_id TEXT",
                     "ALTER TABLE movies ADD COLUMN imdb_rating REAL",
                     "ALTER TABLE movies ADD COLUMN imdb_votes INTEGER",
                     "ALTER TABLE episodes ADD COLUMN imdb_rating REAL",
                     "ALTER TABLE episodes ADD COLUMN imdb_votes INTEGER",
                     "ALTER TABLE movie_states ADD COLUMN added_at TEXT",
                     "ALTER TABLE manga ADD COLUMN md_uuid TEXT",
                     "ALTER TABLE manga ADD COLUMN latest_ch INTEGER",
                     "ALTER TABLE manga ADD COLUMN latest_at TEXT",
                     "ALTER TABLE manga ADD COLUMN latest_checked TEXT",
                     "CREATE INDEX IF NOT EXISTS idx_watches_time ON watches(watched_at)",
                     "CREATE INDEX IF NOT EXISTS idx_watches_show ON watches(show_id, season, number)",
                     "CREATE INDEX IF NOT EXISTS idx_shows_imdb ON shows(imdb_id)",
                     "CREATE INDEX IF NOT EXISTS idx_movies_imdb ON movies(imdb_id)",
                     # Folio sessions (and where any session came from)
                     "ALTER TABLE reading_sessions ADD COLUMN client_id TEXT",
                     "ALTER TABLE reading_sessions ADD COLUMN device_id INTEGER",
                     "ALTER TABLE reading_sessions ADD COLUMN source TEXT",
                     "ALTER TABLE reading_sessions ADD COLUMN active_seconds INTEGER",
                     "ALTER TABLE reading_sessions ADD COLUMN pages_turned INTEGER",
                     "ALTER TABLE reading_sessions ADD COLUMN start_fraction REAL",
                     "ALTER TABLE reading_sessions ADD COLUMN end_fraction REAL",
                     "ALTER TABLE reading_sessions ADD COLUMN meta TEXT",
                     "ALTER TABLE book_requests ADD COLUMN refresh INTEGER DEFAULT 0",
                     "ALTER TABLE book_requests ADD COLUMN queued_at TEXT",
                     "ALTER TABLE game_accounts ADD COLUMN history TEXT",
                     "ALTER TABLE game_accounts ADD COLUMN token TEXT",
                     # SQLite can't ADD a UNIQUE column; a unique index is the same
                     # guarantee, and NULLs (every pre-Folio row) don't collide
                     "CREATE UNIQUE INDEX IF NOT EXISTS idx_rsessions_client ON reading_sessions(client_id)",
                     "CREATE INDEX IF NOT EXISTS idx_rsessions_item ON reading_sessions(user_id, kind, item_id)"):
            try:
                con.execute(stmt)
            except sqlite3.OperationalError:
                pass
        for u in con.execute("SELECT id FROM users").fetchall():
            ensure_default_list(con, u["id"])
        seed_milestones(con)
        fix_game_release_dates(con)
    os.makedirs(os.path.join(DATA, "avatars"), exist_ok=True)
    os.makedirs(os.path.join(DATA, "banners"), exist_ok=True)
    ensure_vapid()
    run_every(12 * 3600, 120, purge_removed_shows, refresh_catalog, refresh_upcoming_movies)
    run_every(75, 90, plex_poll_tick)
    run_every(1800, 150, notif_scan)
    run_every(60, 150, airing_tick)
    run_every(6 * 3600, 25, imdb_tick)
    run_every(3 * 3600, 240, refresh_manga_releases)
    run_every(FOLIO_HEAL_INTERVAL, 40, folio_heal_tick)
    run_every(SM_TICK, 8, shelfmark_tick)
    run_every(300, 90, riot_sync_all, steam_sync_all, playtime_sync_all)
    threading.Thread(target=_backfill_series_pos, daemon=True).start()
    threading.Thread(target=games_history_loop, daemon=True).start()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)
