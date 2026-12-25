/* Marquee SPA v3 */
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const view = $("#view"), topbar = $("#topbar"), tabbar = $("#tabbar");
let ME = null;
const CACHE = {};
const BUILD = "20261210b";   // must match main.py BUILD; a mismatch means this code is stale

/* ---------- icons (drawn, never emoji) ---------- */
const I = {
  check: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="m4.5 12.8 5 5L19.5 6.6" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  plus: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>`,
  download: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 19.5h14" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  x: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M6 6l12 12M18 6 6 18" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"/></svg>`,
  chev: `<svg class="chev" viewBox="0 0 24 24" fill="none"><path d="m9 5.5 7 6.5-7 6.5" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  chevS: `<svg viewBox="0 0 24 24" fill="none"><path d="m9 5.5 7 6.5-7 6.5" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  star: `<svg viewBox="0 0 24 24"><path d="M12 3.6l2.5 5.2 5.7.7-4.2 4 1.1 5.7L12 16.4l-5.1 2.8 1.1-5.7-4.2-4 5.7-.7z" fill="currentColor"/></svg>`,
  uptohere: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M19 12H7M11 7.5 6.5 12l4.5 4.5M4.5 5.5v13" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  ticket: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M4 8.5A2.5 2.5 0 0 1 6.5 6h11A2.5 2.5 0 0 1 20 8.5v1.2a2.3 2.3 0 0 0 0 4.6v1.2a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 4 15.5v-1.2a2.3 2.3 0 0 0 0-4.6z" stroke="currentColor" stroke-width="1.8"/></svg>`,
  share: `<svg class="ico" viewBox="0 0 24 24" fill="none"><circle cx="18" cy="5.5" r="2.6" stroke="currentColor" stroke-width="1.9"/><circle cx="6" cy="12" r="2.6" stroke="currentColor" stroke-width="1.9"/><circle cx="18" cy="18.5" r="2.6" stroke="currentColor" stroke-width="1.9"/><path d="m8.3 10.7 7.4-4M8.3 13.3l7.4 4" stroke="currentColor" stroke-width="1.9"/></svg>`,
  listadd: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M4 7h11M4 12h7M4 17h7" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/><path d="M17 14v6M14 17h6" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>`,
  bookmark: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M6 4.5h12v15l-6-4-6 4z" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg>`,
  bookmarkfill: `<svg class="ico" viewBox="0 0 24 24"><path d="M6 4.5h12v15l-6-4-6 4z" fill="currentColor"/></svg>`,
  edit: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M14.5 5.5l4 4M4 20l1-4L16 5a1.5 1.5 0 0 1 2 0l1 1a1.5 1.5 0 0 1 0 2L8 19z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`,
  trash: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M5 7h14M10 7V5h4v2M6.5 7l.8 12h9.4l.8-12" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  camera: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M4 8h3l1.5-2h7L17 8h3v11H4z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><circle cx="12" cy="13" r="3.2" stroke="currentColor" stroke-width="1.8"/></svg>`,
  image: `<svg class="ico" viewBox="0 0 24 24" fill="none"><rect x="3.5" y="5" width="17" height="14" rx="2.2" stroke="currentColor" stroke-width="1.8"/><circle cx="8.5" cy="10" r="1.7" fill="currentColor"/><path d="m5 17 4.5-4.5 3.5 3.5 3-2.5 3 3" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`,
  chevR: `<svg viewBox="0 0 24 24" fill="none"><path d="m9 5.5 7 6.5-7 6.5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  chevL: `<svg viewBox="0 0 24 24" fill="none"><path d="m15 5.5-7 6.5 7 6.5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  play: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M7.5 5.2v13.6a.7.7 0 0 0 1.06.6l11.1-6.8a.7.7 0 0 0 0-1.2L8.56 4.6a.7.7 0 0 0-1.06.6Z" fill="currentColor"/></svg>`,
  eye: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="12" r="3.2" stroke="currentColor" stroke-width="1.8"/></svg>`,
  flag: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M5 21V4" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/><path d="M5 4.5h13l-2.4 4 2.4 4H5z" fill="currentColor" opacity=".55"/></svg>`,
  reply: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M10 8V4.5L3.5 11 10 17.5V14c5 0 8 1.6 10 5 0-6-3.5-11-10-11z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`,
  bell: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M6 9a6 6 0 0 1 12 0c0 5 1.8 6.5 2.5 7.3.4.5.1 1.2-.6 1.2H4.1c-.7 0-1-.7-.6-1.2C4.2 15.5 6 14 6 9Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M9.5 20a2.5 2.5 0 0 0 5 0" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`,
  lock: `<svg class="ico" viewBox="0 0 24 24" fill="none"><rect x="5" y="10.5" width="14" height="9.5" rx="2.4" stroke="currentColor" stroke-width="1.8"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/><circle cx="12" cy="15" r="1.5" fill="currentColor"/></svg>`,
  globe: `<svg class="ico" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="8.6" stroke="currentColor" stroke-width="1.8"/><path d="M3.5 12h17M12 3.4c2.4 2.3 3.7 5.4 3.7 8.6S14.4 18.3 12 20.6c-2.4-2.3-3.7-5.4-3.7-8.6S9.6 5.7 12 3.4Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`,
  swap: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M4 8.5h13.5M14 5l3.5 3.5L14 12M20 15.5H6.5M10 12l-3.5 3.5L10 19" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  users: `<svg class="ico" viewBox="0 0 24 24" fill="none"><circle cx="9" cy="8" r="3.3" stroke="currentColor" stroke-width="1.8"/><path d="M3.5 19.5c0-3 2.5-5 5.5-5s5.5 2 5.5 5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/><path d="M16 5.5a3.2 3.2 0 0 1 0 6.2M17.5 14.6c1.9.5 3.4 2.2 3.4 4.9" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`,
  sort: `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M7 5v14M7 19l-3.2-3.2M7 5l3.2 3.2M17 19V5M17 5l3.2 3.2M17 19l-3.2-3.2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
};
const isEnded = st => st === "Ended" || st === "Canceled";

/* source brand logos (inline SVG) */
const SRC_LOGO = {
  Trakt: `<svg class="srclogo trakt" viewBox="0 0 24 24" aria-label="Trakt"><circle cx="12" cy="12" r="11.2" fill="#ed1c24"/><path d="M5.2 16.8 13 9l-1.1-1.1-8 8zM8 6.2l6.6 6.6M18.8 7.4 12.4 13.8l6 6" fill="none" stroke="#fff" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round" opacity=".95"/></svg>`,
  TMDB: `<svg class="srclogo tmdb" viewBox="0 0 62 16" aria-label="TMDB"><defs><linearGradient id="tmdbg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#90cea1"/><stop offset=".56" stop-color="#3cbec9"/><stop offset="1" stop-color="#01b4e4"/></linearGradient></defs><rect width="62" height="16" rx="3.2" fill="url(#tmdbg)"/><text x="31" y="11.6" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-weight="800" font-size="9.5" letter-spacing=".3" fill="#0d253f">TMDB</text></svg>`,
  IMDb: `<svg class="srclogo imdb" viewBox="0 0 48 24" aria-label="IMDb"><rect width="48" height="24" rx="4" fill="#f5c518"/><text x="24" y="17.4" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-weight="900" font-size="13" letter-spacing="-.3" fill="#000">IMDb</text></svg>`,
  MyAnimeList: `<svg class="srclogo mal" viewBox="0 0 48 16" aria-label="MyAnimeList"><rect width="48" height="16" rx="3" fill="#2e51a2"/><text x="24" y="11.8" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-weight="800" font-size="9.5" letter-spacing=".4" fill="#fff">MAL</text></svg>`,
};

/* One rating chip, one rule: IMDb when the dataset has it (with its vote count),
   TMDB otherwise — the fallback keeps small/foreign titles from going blank. */
const kVotes = n => n >= 1e6 ? (n / 1e6).toFixed(n < 1e7 ? 1 : 0) + "M"
  : n >= 1000 ? Math.round(n / 1000) + "k" : String(n || "");
function ratingChip(info) {
  const im = info && info.imdb;
  if (im && im.rating)
    return `<span class="chip star imdb" title="IMDb${im.votes ? ` · ${im.votes.toLocaleString()} votes` : ""}">${
      SRC_LOGO.IMDb}${im.rating.toFixed(1)}${im.votes ? `<i>${kVotes(im.votes)}</i>` : ""}</span>`;
  return info && info.vote ? `<span class="chip star" title="TMDB">${I.star} ${info.vote}</span>` : "";
}

/* ---------- utils ---------- */
async function api(path, opts = {}) {
  if (opts.body && !(opts.body instanceof FormData)) {
    opts.headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
    opts.body = JSON.stringify(opts.body);
    opts.method = opts.method || "POST";
  }
  let r;
  try { r = await fetch("/api" + path, opts); }
  catch (e) {
    // a write that never reached the server must not look like it worked
    if (opts.method && opts.method !== "GET") toast(navigator.onLine ? "Couldn’t reach Marquee — not saved" : "You’re offline — not saved");
    throw e;
  }
  if (r.status === 401 && path !== "/login") { ME = null; routes.login(); throw new Error("auth"); }
  if (!r.ok) {
    let msg = "";
    try { msg = (await r.json()).detail || ""; } catch {}
    if (typeof msg !== "string") msg = "";
    if (!msg || r.status >= 500) msg = r.status === 502 || r.status === 503
      ? "Marquee is restarting — try again in a moment" : msg && r.status < 500 ? msg : "Something went wrong on the server";
    if (!opts.quiet) toast(msg);
    const err = new Error(msg); err.status = r.status; throw err;
  }
  const data = await r.json();
  // any endpoint that finishes a season/series hands back a celebration — catching it
  // here means every punch, mark-all and season toggle triggers the fanfare
  if (data && data.celebrate && data.celebrate.length) celebrate(data.celebrate);
  return data;
}
function cached(path) {
  const stale = CACHE[path], live = routeGuard();
  const fresh = api(path).then(d => { CACHE[path] = d; return d; });
  return {
    stale,
    /* call cb(freshData, animate=false) only if the user is still there AND data changed;
       onFail(error) only when there was nothing cached to show in the meantime */
    refresh(isCurrent, cb, onFail) {
      fresh.then(d => {
        if (!isCurrent()) return;
        if (stale && JSON.stringify(d) === JSON.stringify(stale)) return;   // no double flash
        cb(d);
      }, e => {
        if (onFail && !stale && live() && isCurrent() && e.message !== "auth") onFail(e);
      });
    },
  };
}
// numbers that came from the database go into markup as numbers, never as text
const num = v => (v == null || v === "" || isNaN(+v)) ? "" : +v;
const esc = s => (s ?? "").toString().replace(/[&<>"']/g, c =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function toast(msg) {
  const t = $("#toast"); t.textContent = msg; t.classList.remove("has-act"); t.classList.add("show");
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 2400);
}
// rich "episode watched" toast with cover art → tap to rate & comment
let _etT = null;
function episodeDoneToast(showId, season, number, title, img) {
  let el = document.getElementById("eptoast");
  if (!el) { el = document.createElement("div"); el.id = "eptoast"; document.body.appendChild(el); }
  el.classList.remove("show");
  el.innerHTML = `<a class="et-card" href="#/show/${showId}/e/${season}/${number}">
      <span class="et-art"${img ? ` style="background-image:url('${esc(img)}')"` : ""}></span>
      <span class="et-body">
        <span class="et-badge">${I.check}<i>Watched</i></span>
        <span class="et-title">${esc(title || "Episode " + number)}</span>
        <span class="et-sub">${sxe(season, number)} · Rate &amp; see comments</span>
      </span>
      <span class="et-go">${I.star}</span></a>`;
  void el.offsetWidth;                 // force a reflow so the slide-in always animates
  el.classList.add("show");
  clearTimeout(_etT); _etT = setTimeout(() => el.classList.remove("show"), 5500);
  $(".et-card", el).onclick = () => { clearTimeout(_etT); el.classList.remove("show"); };
}
const fmtDate = d => d ? new Date(d.length <= 10 ? d + "T00:00" : d)
  .toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }) : "";
// naive local-time stamp "YYYY-MM-DDTHH:MM:SS" — the DB convention (household tz, not UTC)
const nowStamp = () => { const d = new Date(), p = n => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`; };
const fmtHours = m => m >= 6000 ? `${(m / 1440).toFixed(1)} days` : `${Math.round(m / 60)} hrs`;
const sxe = (s, n) => `S${s} · E${n}`;
const POSTER = p => p ? esc(p) : "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 2 3'%3E%3Crect width='2' height='3' fill='%231f1a13'/%3E%3C/svg%3E";
const skRows = n => Array.from({ length: n }, () => `<div class="sk row-sk"></div>`).join("");
// show a loading skeleton only if the fetch is actually slow — keeps back-navigation
// (which reads fast, local data) from flashing a skeleton over the previous screen
function deferSkeleton(html, ms = 160) {
  let done = false;
  const t = setTimeout(() => { if (!done) view.innerHTML = html; }, ms);
  return () => { done = true; clearTimeout(t); };
}
function sparks(el) {
  const r = el.getBoundingClientRect();
  for (let i = 0; i < 8; i++) {
    const s = document.createElement("i");
    s.className = "spark";
    s.style.left = r.left + r.width / 2 + "px";
    s.style.top = r.top + r.height / 2 + "px";
    const a = (Math.PI * 2 * i) / 8 + Math.random() * .5;
    s.style.setProperty("--dx", Math.cos(a) * (24 + Math.random() * 16) + "px");
    s.style.setProperty("--dy", Math.sin(a) * (24 + Math.random() * 16) + "px");
    document.body.appendChild(s);
    setTimeout(() => s.remove(), 520);
  }
}

/* ---------- shared: avatar, share, lists, reviews ---------- */
function avatarHTML(u, cls = "") {
  const name = u.display_name || u.username || "?";
  if (u.avatar) return `<span class="avatar ${cls}"><img src="${esc(u.avatar)}" alt=""></span>`;
  const initial = name.trim()[0].toUpperCase();
  const hue = [...name].reduce((a, c) => a + c.charCodeAt(0), 0) % 360;
  return `<span class="avatar ${cls}" style="--ah:${hue}">${initial}</span>`;
}

// image fallback chain — first available wins (e.g. episode still → season poster → show backdrop → poster)
const pickImg = (...cands) => cands.find(Boolean) || "";

function castStrip(people) {
  if (!people || !people.length) return "";
  return `<div class="cast-strip">${people.map(c => {
    const inner = `<div class="face">${c.img ? `<img loading="lazy" src="${esc(c.img)}" alt="">` : personGlyph()}</div>
      <div class="cn">${esc(c.name)}</div><div class="cc">${esc(c.character || "")}</div>`;
    return c.id ? `<a class="cast" href="#/person/${c.id}">${inner}</a>`
      : `<div class="cast">${inner}</div>`;
  }).join("")}</div>`;
}
const personGlyph = () => `<svg viewBox="0 0 24 24" class="pglyph"><circle cx="12" cy="8.5" r="4" fill="currentColor"/><path d="M4.5 20c0-4.1 3.4-6.5 7.5-6.5s7.5 2.4 7.5 6.5z" fill="currentColor"/></svg>`;

/* square-crop + compress an image file -> Blob (jpeg). Drag to pan, slider to zoom. */
function cropImage(file) {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      URL.revokeObjectURL(url);
      const s = sheet(`<div class="sh-t">Adjust your photo</div>
        <div class="cropwrap" id="cw"><canvas id="cc"></canvas><div class="crop-ring"></div></div>
        <div class="crop-z">${I.plus}<input type="range" id="cz" min="1" max="4" step="0.01" value="1"></div>
        <button class="btn pri" data-a="save">Save photo</button>
        <button class="btn ghost" data-a="cancel">Cancel</button>`, { cls: "cropsheet", onClose: () => resolve(null) });
      const cv = $("#cc", s.el), ctx = cv.getContext("2d");
      const V = Math.min(300, s.el.clientWidth - 40); cv.width = V; cv.height = V;
      const base = Math.max(V / img.naturalWidth, V / img.naturalHeight);
      let zoom = 1, tx = 0, ty = 0;
      const clamp = () => {
        const w = img.naturalWidth * base * zoom, h = img.naturalHeight * base * zoom;
        const mx = Math.max(0, (w - V) / 2), my = Math.max(0, (h - V) / 2);
        tx = Math.max(-mx, Math.min(mx, tx)); ty = Math.max(-my, Math.min(my, ty));
      };
      const draw = () => {
        clamp();
        const eff = base * zoom, w = img.naturalWidth * eff, h = img.naturalHeight * eff;
        ctx.clearRect(0, 0, V, V);
        ctx.drawImage(img, V / 2 - w / 2 + tx, V / 2 - h / 2 + ty, w, h);
      };
      draw();
      let drag = false, px, py;
      const down = e => { drag = true; const p = e.touches ? e.touches[0] : e; px = p.clientX; py = p.clientY; };
      const move = e => {
        if (!drag) return; e.preventDefault();
        const p = e.touches ? e.touches[0] : e;
        const k = cv.width / (cv.clientWidth || cv.width);   // display px -> canvas px
        tx += (p.clientX - px) * k; ty += (p.clientY - py) * k; px = p.clientX; py = p.clientY; draw();
      };
      const up = () => { drag = false;
        window.removeEventListener("mousemove", move); window.removeEventListener("mouseup", up); };
      // on window only while the mouse is held, so no way of leaving the sheet strands them
      cv.addEventListener("mousedown", e => { down(e);
        window.addEventListener("mousemove", move); window.addEventListener("mouseup", up); });
      cv.addEventListener("touchstart", down, { passive: true });
      cv.addEventListener("touchmove", move, { passive: false }); cv.addEventListener("touchend", up);
      $("#cz", s.el).oninput = e => { zoom = +e.target.value; draw(); };
      s.el.addEventListener("click", ev => {
        const a = ev.target.closest("[data-a]"); if (!a) return;
        if (a.dataset.a === "cancel") return s.close();
        // export at 480px
        const OUT = 480, out = document.createElement("canvas"); out.width = out.height = OUT;
        const octx = out.getContext("2d");
        const eff = base * zoom * (OUT / V), w = img.naturalWidth * eff, h = img.naturalHeight * eff;
        octx.drawImage(img, OUT / 2 - w / 2 + tx * (OUT / V), OUT / 2 - h / 2 + ty * (OUT / V), w, h);
        out.toBlob(b => { resolve(b); s.close(); }, "image/jpeg", 0.85);
      });
    };
    img.src = url;
  });
}

async function share(title, path) {
  const url = location.origin + "/#/" + path;
  if (navigator.share) {
    try { await navigator.share({ title: "Marquee · " + title, url }); return; } catch { return; }
  }
  try { await navigator.clipboard.writeText(url); toast("Link copied"); }
  catch { toast(url); }
}

function sheet(innerHTML, { cls = "", onClose = () => {} } = {}) {
  const el = document.createElement("div");
  el.className = "sheetwrap";
  el.innerHTML = `<div class="sheet ${cls}">${innerHTML}</div>`;
  document.body.appendChild(el);
  requestAnimationFrame(() => el.classList.add("show"));
  const onKey = e => { if (e.key === "Escape") close(); };
  const close = () => { removeEventListener("keydown", onKey); el.classList.remove("show"); setTimeout(() => el.remove(), 240); onClose(); };
  addEventListener("keydown", onKey);
  el.addEventListener("click", e => { if (e.target === el) close(); });
  return { el, close };
}

/* Which titles already sit on one of your lists — one small fetch, reused by every
   tile and detail page so "is this on a list?" is answerable at a glance. */
let LISTSET = null;
async function ensureListSet() {
  if (LISTSET) return LISTSET;
  try { LISTSET = new Map(Object.entries((await api("/lists/members")).members)); }
  catch { LISTSET = new Map(); }
  return LISTSET;
}
function listCount(type, id) { return (LISTSET && LISTSET.get(`${type}:${id}`)) || 0; }
function listMark(type, id) {
  const n = listCount(type, id);
  return n ? `<span class="listmark" title="On ${n} of your list${n > 1 ? "s" : ""}">${
    I.bookmarkfill}${n > 1 ? `<i>${n}</i>` : ""}</span>` : "";
}
function paintListMarks(root = document) {
  $$("[data-listmark]", root).forEach(el => {
    const [type, id] = el.dataset.listmark.split(":");
    el.innerHTML = listMark(type, id);
  });
  $$("[data-listbtn]", root).forEach(paintListBtn);
}
// after any list edit: refetch the set, then repaint the marks already on screen
async function refreshListSet() {
  LISTSET = null;
  await ensureListSet();
  paintListMarks();
}
function paintListBtn(btn) {
  const [type, id] = btn.dataset.listbtn.split(":");
  const n = listCount(type, id);
  btn.classList.toggle("on", !!n);
  const lbl = $("span", btn);
  if (lbl) lbl.textContent = n ? (n > 1 ? `In ${n} lists` : "In a list") : "List";
  const ic = btn.querySelector("svg");
  if (ic) ic.outerHTML = n ? I.bookmarkfill : I.listadd;
}

async function addToListMenu(itemType, itemId, title) {
  const { lists } = await api(`/item/${itemType}/${itemId}/lists`);
  const render = ls => ls.map(l => `
    <button class="list-opt ${l.has ? "on" : ""}" data-id="${l.id}">
      <span class="lo-ic">${l.collab ? I.users : l.has ? I.bookmarkfill : I.bookmark}</span>
      <span class="lo-name">${esc(l.name)}${l.collab ? `<i class="lo-shared">shared by ${esc(l.owner || "a member")}</i>` : ""}</span>
      ${l.has ? `<span class="lo-check">${I.check}</span>` : ""}</button>`).join("");
  const s = sheet(`<div class="sh-t">Add “${esc(title)}” to…</div>
    <div id="listopts">${render(lists)}</div>
    <div class="newlist"><input id="nl" placeholder="New list name…" maxlength="60">
      <button class="btn" id="nladd">${I.plus}</button></div>
    <button class="btn pri" data-v="done">${I.check} Done</button>`, { cls: "listsheet" });
  const refresh = async () => {
    const { lists } = await api(`/item/${itemType}/${itemId}/lists`);
    $("#listopts", s.el).innerHTML = render(lists);
  };
  s.el.addEventListener("click", async e => {
    if (e.target.closest('[data-v="done"]')) return s.close();
    const opt = e.target.closest(".list-opt");
    if (opt) {
      const has = opt.classList.contains("on");
      await api(`/list/${opt.dataset.id}/item`, { body: { item_type: itemType, item_id: itemId, remove: has } });
      if (!has) sparks(opt);
      delete CACHE["/lists"];
      await refresh();
      await refreshListSet();
    }
  });
  $("#nladd", s.el).onclick = async () => {
    const name = $("#nl", s.el).value.trim();
    if (!name) return;
    const l = await api("/lists", { body: { name } });
    await api(`/list/${l.id}/item`, { body: { item_type: itemType, item_id: itemId } });
    $("#nl", s.el).value = "";
    delete CACHE["/lists"];
    await refresh();
    await refreshListSet();
    toast(`Added to ${name}`);
  };
}

let SEER = null;   // {enabled, url}
const OV_ICON = `<svg class="ico ov" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="8.4" stroke="currentColor" stroke-width="1.9"/><path d="M12 8v5.4M9.4 11.2 12 13.8l2.6-2.6" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const ST_LABEL = { none: "Not on server", pending: "Requested", processing: "Processing", partial: "Partial", available: "On Plex", downloading: "Downloading" };

/* Download progress is live data — while something is actually downloading, keep
   asking Overseerr so the bar moves instead of sitting where it was when the page
   loaded. Stops as soon as it finishes, the page changes, or the app is backgrounded. */
const DL_POLL_MS = 8000;
let _dlTimer = null;
function stopReqPolling() { clearTimeout(_dlTimer); _dlTimer = null; }

async function mountRequest(slot, itemType, tmdbId, { poll = true } = {}) {
  if (!slot) return;
  if (SEER === null) { try { SEER = await api("/request/config"); } catch { return; } }
  if (!SEER.enabled) return;
  let st;
  try { st = await api(`/request/status/${itemType}/${tmdbId}`); } catch { return; }
  if (!slot.isConnected) return;             // navigated away mid-flight
  paintReq(slot, itemType, tmdbId, st);
  if (itemType === "show") paintSeasonStates(st.seasons || []);
  if (!poll) return;
  stopReqPolling();
  const busy = !!st.download || (st.seasons || []).some(x => x.status === "downloading")
    || ["pending", "processing"].includes(st.status);
  if (busy) _dlTimer = setTimeout(() => {
    if (!slot.isConnected) return stopReqPolling();
    if (document.hidden) { _dlTimer = setTimeout(() => mountRequest(slot, itemType, tmdbId), DL_POLL_MS); return; }
    mountRequest(slot, itemType, tmdbId);
  }, DL_POLL_MS);
}
// per-season availability/request badge inside each season accordion header
function paintSeasonStates(seasons) {
  const map = {}; seasons.forEach(s => (map[s.number] = s));
  $$("[data-reqs]").forEach(el => {
    const s = map[+el.dataset.reqs];
    if (!s || s.status === "none") { el.className = "seas-state"; el.innerHTML = ""; return; }
    if (s.status === "downloading") {
      const p = s.progress ?? 0;
      el.className = "seas-state dl";
      el.innerHTML = `<span class="ss-bar"><i style="width:${p}%"></i></span><span class="ss-t">${p}%${s.eta ? " · " + esc(s.eta) : ""}</span>`;
      el.title = `Downloading — ${p}%${s.eta ? " · " + s.eta + " left" : ""}`;
    } else if (s.status === "available") {
      el.className = "seas-state plex";
      el.innerHTML = `${I.check}<span class="ss-t">On Plex</span>`;
    } else {   // pending / processing / partial
      el.className = "seas-state req";
      el.innerHTML = `${OV_ICON}<span class="ss-t">${ST_LABEL[s.status]}</span>`;
    }
  });
}
// the live line under the request button: what's happening, in words, with a real bar
function dlPill(dl) {
  if (!dl) return "";
  const p = dl.progress;
  return `<span class="rq-live dl"><span class="rq-live-t"><span class="brq-dot"></span><b>Downloading</b>${p != null ? `<em>${p}%</em>` : ""}${dl.eta ? `<i>${esc(dl.eta)} left</i>` : ""}</span>
    <span class="rq-live-bar"><i style="width:${Math.max(3, p || 0)}%"></i></span></span>`;
}
const rqWaiting = (what, rest) => `<span class="rq-live req"><span class="rq-live-t"><span class="brq-dot"></span><b>${what}</b><i>${rest}</i></span></span>`;
function paintReq(slot, itemType, tmdbId, st) {
  const status = st.status;
  if (itemType === "movie") {
    if (status === "available") slot.innerHTML = `<button class="btn onplex" data-rqd>${I.check} On Plex</button>`;
    else if (["pending", "processing", "partial"].includes(status))
      slot.innerHTML = `<button class="btn requested" data-rqd>${OV_ICON} Requested</button>${st.download ? dlPill(st.download)
        : status === "processing" ? rqWaiting("Approved", "waiting for a download")
        : status === "partial" ? rqWaiting("Partly on Plex", "the rest is on its way") : rqWaiting("Waiting", "for approval")}`;
    else {
      slot.innerHTML = `<button class="btn seerbtn">${OV_ICON} Request</button>`;
      slot.querySelector("button").onclick = async () => {
        const b = slot.querySelector("button"); b.disabled = true; b.innerHTML = "Requesting…";
        try {
          await api("/request", { body: { item_type: itemType, item_id: tmdbId } });
          toast("Requested on Overseerr");
          paintReq(slot, itemType, tmdbId, { status: "pending" });   // optimistic
          setTimeout(() => mountRequest(slot, itemType, tmdbId), 2500);   // real status soon after
        } catch { b.disabled = false; b.innerHTML = `${OV_ICON} Request`; }
      };
    }
    // the On Plex / Requested pill opens what's behind it
    const db = slot.querySelector("[data-rqd]");
    if (db) db.onclick = () => reqDetailSheet("movie", tmdbId, $("h1")?.textContent || "", () => mountRequest(slot, itemType, tmdbId));
    return;
  }
  // show: open a season picker
  const label = status === "available" ? `${I.check} On Plex`
    : status === "none" ? `${OV_ICON} Request` : `${OV_ICON} Manage request`;
  slot.innerHTML = `<button class="btn ${status === "available" ? "onplex" : "seerbtn"}">${label}</button>${st.download ? dlPill(st.download) : ""}`;
  slot.querySelector("button").onclick = () =>
    seasonRequestSheet(tmdbId, st, () => mountRequest(slot, itemType, tmdbId));
}
// one clear state badge per season, the way Overseerr surfaces it
function reqStateBadge(s) {
  if (s.status === "downloading") {
    const p = s.progress ?? 0;
    return `<span class="rq-state dl" title="Downloading${s.eta ? " · " + s.eta + " left" : ""}">
      <span class="rq-bar"><i style="width:${p}%"></i></span><span class="rq-pct">${p}%</span></span>`;
  }
  const M = { available: ["plex", `${I.check}On Plex`], partial: ["part", "Partial"],
              processing: ["req", "Processing"], pending: ["req", "Requested"] };
  const m = M[s.status];
  return m ? `<span class="rq-state ${m[0]}">${m[1]}</span>` : "";
}
function seasonRequestSheet(tmdbId, st, done) {
  const seasons = st.seasons || [];
  const canSelect = s => s.status === "none";
  const anyOpen = seasons.some(canSelect);
  const avail = seasons.filter(s => s.status === "available").length;
  const dling = seasons.filter(s => s.status === "downloading").length;
  const reqd = seasons.filter(s => ["pending", "processing", "partial"].includes(s.status)).length;
  // overall one-line summary
  let head, hcls;
  if (seasons.length && avail === seasons.length) { head = `All ${seasons.length} seasons on Plex`; hcls = "plex"; }
  else if (dling) { head = `Downloading ${dling} season${dling > 1 ? "s" : ""}`; hcls = "dl"; }
  else if (avail) { head = `${avail} of ${seasons.length} seasons on Plex`; hcls = "part"; }
  else if (reqd) { head = "Requested — waiting to download"; hcls = "req"; }
  else { head = "Not on Plex yet"; hcls = "none"; }
  const oBar = st.download && st.download.progress != null
    ? `<div class="rq-obar"><i style="width:${st.download.progress}%"></i></div>
       <span class="rq-osub">${st.download.progress}% overall${st.download.eta ? ` · ${esc(st.download.eta)} left` : ""}</span>` : "";
  const row = s => `<label class="rq-row ${s.status}${canSelect(s) ? " sel" : " locked"}" data-n="${s.number}">
      ${canSelect(s) ? `<input type="checkbox" data-n="${s.number}"><span class="rq-check">${I.check}</span>`
                     : `<span class="rq-dot ${s.status}"></span>`}
      <span class="rq-info"><b>Season ${s.number}</b><span class="rq-sub">${s.episodes} episode${s.episodes === 1 ? "" : "s"}</span></span>
      ${reqStateBadge(s)}</label>`;
  const sh = sheet(`<div class="sh-t">Request${anyOpen ? " seasons" : ""}</div>
    <div class="rq-overall ${hcls}"><span class="rq-ohead">${head}</span>${oBar}</div>
    <div class="rqd" id="rqdshow"></div>
    <div class="rq-list">${seasons.map(row).join("") || '<div class="hint">No seasons found.</div>'}</div>
    ${anyOpen ? `<label class="rq-all"><input type="checkbox" id="seasall"><span class="rq-check">${I.check}</span> Select all not on Plex</label>
    <button class="btn pri" data-a="req" disabled>Request selected</button>` : ""}
    <button class="btn ghost" data-a="cancel">${anyOpen ? "Cancel" : "Close"}</button>`, { cls: "editor rqsheet" });
  reqDetailHTML("show", tmdbId).then(html => {
    const host = $("#rqdshow", sh.el); if (!host || !html) return;
    host.innerHTML = html; wireReqDeletes(host, () => { sh.close(); done(); });
  });
  const updateBtn = () => {
    const n = $$(".rq-row input:checked", sh.el).length, b = $('[data-a="req"]', sh.el);
    if (b) { b.disabled = !n; b.textContent = n ? `Request ${n} season${n > 1 ? "s" : ""}` : "Request selected"; }
  };
  if ($("#seasall", sh.el)) $("#seasall", sh.el).onchange = e => {
    $$(".rq-row.sel input", sh.el).forEach(c => { c.checked = e.target.checked; c.closest(".rq-row").classList.toggle("on", e.target.checked); });
    updateBtn();
  };
  sh.el.addEventListener("change", e => { const o = e.target.closest(".rq-row"); if (o) o.classList.toggle("on", e.target.checked); updateBtn(); });
  sh.el.addEventListener("click", async ev => {
    const a = ev.target.closest("[data-a]"); if (!a) return;
    if (a.dataset.a === "cancel") return sh.close();
    if (a.dataset.a === "req") {
      const sel = $$(".rq-row input:checked", sh.el).map(c => +c.dataset.n);
      if (!sel.length) return;
      a.disabled = true; a.textContent = "Requesting…";
      try {
        await api("/request", { body: { item_type: "show", item_id: tmdbId, seasons: sel } });
        sel.forEach(n => {
          const r = $(`.rq-row[data-n="${n}"]`, sh.el);
          if (r) r.outerHTML = `<div class="rq-row pending locked"><span class="rq-dot pending"></span>
            <span class="rq-info"><b>Season ${n}</b><span class="rq-sub">just requested</span></span>
            <span class="rq-state req">Requested</span></div>`;
        });
        toast(`Requested ${sel.length} season${sel.length > 1 ? "s" : ""}`);
        a.textContent = "Requested ✓";
        setTimeout(() => { sh.close(); done(); }, 900);
        setTimeout(done, 3500);   // re-confirm from Overseerr in case the first refetch was too early
      } catch { a.disabled = false; a.textContent = "Request selected"; }
    }
  });
}

const RSTARS = (n, cls = "") => `<span class="rstars ${cls}">${[1,2,3,4,5,6,7,8,9,10].map(i =>
  `<i class="${n >= i ? "on" : ""}" data-v="${i}">${I.star}</i>`).join("")}</span>`;

/* ---------- spoiler veil ----------
   One reusable "frosted curtain" used everywhere spoilers are hidden — unwatched
   episode overviews AND review/comment bodies. If `watched` is true the content is
   auto-uncovered (returned plain, never veiled — you've already seen the thing);
   otherwise it's blurred behind a tap/keyboard reveal. Revealing is handled once,
   globally, by the delegated listeners below. */
function veil(inner, { watched = false, cls = "", label = "Contains spoilers", sub = "Tap to reveal" } = {}) {
  if (watched) return inner;
  return `<div class="spoiler ${cls}" role="button" tabindex="0" aria-expanded="false"
      aria-label="${esc(label)} — press to reveal">
    <div class="spoiler-inner">${inner}</div>
    <div class="spoiler-veil" aria-hidden="true"><span class="spoiler-cue">${I.eye}<b>${esc(label)}</b><small>${esc(sub)}</small></span></div>
  </div>`;
}
function revealSpoiler(sp) {
  sp.classList.add("revealed");
  sp.setAttribute("aria-expanded", "true");
  sp.removeAttribute("role");
  sp.removeAttribute("tabindex");
  sp.removeAttribute("aria-label");
}
document.addEventListener("click", e => {
  const sp = e.target.closest?.(".spoiler:not(.revealed)");
  if (sp) { e.preventDefault(); revealSpoiler(sp); }
});
document.addEventListener("keydown", e => {
  if (e.key !== "Enter" && e.key !== " " && e.key !== "Spacebar") return;
  const sp = document.activeElement?.closest?.(".spoiler:not(.revealed)");
  if (sp) { e.preventDefault(); revealSpoiler(sp); }
});

async function reviewsBlock(itemType, itemId, { watched = true } = {}) {
  const wrap = document.createElement("div");
  wrap.className = "reviews";
  const load = async () => {
    const { reviews } = await api(`/reviews/${itemType}/${itemId}`);
    const mine = reviews.find(r => r.mine);
    wrap.innerHTML = `
      <div class="section"><h2>Reviews</h2><div class="rule"></div>
        <span class="cnt">${reviews.length}</span></div>
      <div class="myreview" id="myrev">
        ${mine ? renderReview(mine, true) : `
          <button class="btn addrev" id="writerev">${I.edit} Write a review</button>`}
      </div>
      <div class="rev-list">${reviews.filter(r => !r.mine).map(r => renderReview(r)).join("")
        || (mine ? "" : `<div class="empty" style="padding:18px">No reviews from the house yet — be the first.</div>`)}</div>
      <div id="ext-reviews"></div>`;
    if ($("#writerev", wrap)) $("#writerev", wrap).onclick = () => openEditor();
    $$(".rev-edit", wrap).forEach(b => b.onclick = () => openEditor(mine));
    $$(".rev-del", wrap).forEach(b => b.onclick = async () => {
      if (await ask("Delete your review? Replies to it go too.", "Delete", null) === "primary") { await api(`/review/${b.dataset.id}`, { method: "DELETE" }); load(); }
    });
    $$(".reply-btn", wrap).forEach(b => b.onclick = () => openReplyEditor(+b.dataset.rid));
    $$(".reply-del", wrap).forEach(b => b.onclick = async () => {
      if (await ask("Delete this reply?", "Delete", null) === "primary") { await api(`/reply/${b.dataset.id}`, { method: "DELETE" }); load(); }
    });
    loadExternal();
  };
  async function loadExternal() {
    let ext;
    try { ext = (await api(`/external_reviews/${itemType}/${itemId}`)).reviews; } catch { return; }
    const host = $("#ext-reviews", wrap);
    if (!host || !ext || !ext.length) return;
    host.innerHTML = `
      <div class="section ext-h"><h2>From the community</h2><div class="rule"></div>
        <span class="cnt">${ext.length}</span></div>
      ${ext.map(r => `<div class="review ext">
        <div class="rev-head"><span class="src-av">${srcGlyph(r.source)}</span>
          <div class="rev-who"><b>${esc(r.author || "someone")}</b>
            <span class="rev-date">${r.date ? fmtDate(r.date) : ""} · via ${esc(r.source)}</span></div>
          ${r.rating ? `<span class="rev-rating">${I.star} ${num(r.rating)}</span>` : ""}
          ${r.likes ? `<span class="rev-likes">♥ ${r.likes}</span>` : ""}</div>
        ${veil(`<p class="rev-body">${esc(r.body)}</p>`, { watched, cls: "sp-rev", label: "Spoiler" })}
        <button class="read-more" type="button">Read more</button>
        <span class="src-tag">${esc(r.source)}</span></div>`).join("")}`;
    // only clamp reviews that actually overflow; make them expandable
    // (skip veiled ones — the curtain handles overflow; they show in full once revealed)
    $$(".review.ext", host).forEach(el => {
      if ($(".spoiler", el)) return;
      const body = $(".rev-body", el);
      if (body.scrollHeight > 230) {
        el.classList.add("clamped");
        $(".read-more", el).onclick = () => {
          const exp = el.classList.toggle("expanded");
          $(".read-more", el).textContent = exp ? "Show less" : "Read more";
        };
      }
    });
  }
  const srcGlyph = s => `<span class="src-logo">${SRC_LOGO[s] || SRC_LOGO.TMDB}</span>`;
  function renderReply(rp) {
    return `<div class="reply ${rp.mine ? "mine" : ""}" id="reply-${rp.id}">
      ${avatarHTML(rp.author, "xs")}
      <div class="reply-main">
        <div class="reply-top"><b>${esc(rp.author.display_name)}</b>
          <span class="rev-date">${fmtDate(rp.created_at.slice(0, 10))}</span>
          ${rp.mine ? `<button class="reply-del" data-id="${rp.id}" title="Delete">${I.trash}</button>` : ""}</div>
        <p>${esc(rp.body)}</p>
      </div></div>`;
  }
  function renderReview(r, isMine = false) {
    const replies = (r.replies || []).map(renderReply).join("");
    return `<div class="review ${isMine ? "mine" : ""}" id="rev-${r.id}">
      <div class="rev-head">${avatarHTML(r.author, "sm")}
        <div class="rev-who"><b>${esc(r.author.display_name)}</b>
          <span class="rev-date">${fmtDate((r.updated_at || r.created_at).slice(0, 10))}</span></div>
        ${r.rating ? `<span class="rev-rating">${I.star} ${num(r.rating)}<small>/10</small></span>` : ""}
        ${isMine ? `<span class="rev-actions"><button class="rev-edit">${I.edit}</button>
          <button class="rev-del" data-id="${r.id}">${I.trash}</button></span>` : ""}
      </div>
      ${r.body ? veil(`<p class="rev-body">${esc(r.body)}</p>`,
        { watched: isMine || watched, cls: "sp-rev", label: "Spoiler" }) : ""}
      ${replies ? `<div class="replies">${replies}</div>` : ""}
      <button class="reply-btn" data-rid="${r.id}">${I.reply}<span>Reply</span></button>
    </div>`;
  }
  function openReplyEditor(reviewId) {
    const s = sheet(`<div class="sh-t">Reply</div>
      <textarea id="replybody" rows="4" placeholder="Add a reply…"></textarea>
      <button class="btn pri" data-v="save">Post reply</button>
      <button class="btn ghost" data-v="cancel">Cancel</button>`, { cls: "reveditor" });
    setTimeout(() => $("#replybody", s.el)?.focus(), 60);
    s.el.addEventListener("click", async e => {
      if (e.target.closest('[data-v="cancel"]')) return s.close();
      if (e.target.closest('[data-v="save"]')) {
        const body = $("#replybody", s.el).value.trim();
        if (!body) { toast("Write something first"); return; }
        await api(`/review/${reviewId}/reply`, { body: { body } });
        s.close(); load();
      }
    });
  }
  function openEditor(existing) {
    let rating = existing?.rating || 0;
    const s = sheet(`<div class="sh-t">${existing ? "Edit your review" : "Write a review"}</div>
      <div class="rate-row">Your rating <span class="hint">(optional)</span> ${RSTARS(rating, "big")}<span class="rate-num">${rating || "–"}</span></div>
      <textarea id="revbody" rows="5" placeholder="What did you think? (rating optional — words optional too)">${esc(existing?.body || "")}</textarea>
      <button class="btn pri" data-v="save">${existing ? "Save" : "Post review"}</button>
      <button class="btn ghost" data-v="cancel">Cancel</button>`, { cls: "reveditor" });
    $(".rstars", s.el).onclick = e => {
      const v = e.target.closest("[data-v]")?.dataset.v;
      if (!v) return;
      rating = +v === rating ? 0 : +v;
      $(".rstars", s.el).outerHTML = RSTARS(rating, "big");
      $(".rate-num", s.el).textContent = rating || "–";
    };
    s.el.addEventListener("click", async e => {
      if (e.target.closest('[data-v="cancel"]')) return s.close();
      if (e.target.closest('[data-v="save"]')) {
        const body = $("#revbody", s.el).value.trim();
        if (!body && !rating) { toast("Add a rating or some words"); return; }
        await api(`/reviews/${itemType}/${itemId}`, { body: { rating: rating || null, body } });
        s.close(); load();
      }
    });
  }
  load();
  return wrap;
}

/* ---------- router ---------- */
const routes = {};
function seg() { return location.hash.replace(/^#\/?/, "").split("/"); }
/* every navigation gets a number; a screen that awaited the network checks it's still
   the current one before painting, so a slow show page can't land on top of Movies */
let ROUTE_SEQ = 0;
const routeGuard = () => { const n = ROUTE_SEQ; return () => n === ROUTE_SEQ; };
function parseHash() {
  const p = seg();
  if (!ME) return routes.login();
  ROUTE_SEQ++;
  $$(".sheetwrap").forEach(el => el.remove());   // navigating away dismisses any open sheet
  $$(".lightbox").forEach(el => el.remove());
  document.body.style.overflow = "";             // a lightbox closed by Back left the page locked
  // screen-level handlers are assigned per screen; clear them so Home's punch handler
  // can't fire on Reading's cards (and the show page's long-press can't outlive it)
  view.onclick = view.onpointerdown = view.onpointerup = view.onpointermove =
    view.onpointercancel = view.oncontextmenu = null;
  stopReqPolling();
  window.scrollTo(0, 0);
  navDepth();
  if (p[0] === "show" && p[2] === "e") routes.episode(p[1], p[3], p[4]);
  else if (p[0] === "show") routes.show(p[1]);
  else if (p[0] === "movie") routes.movie(p[1]);
  else if (p[0] === "books" && (p[1] === "author" || p[1] === "series")) routes.bookBrowse(p[1], p[2]);
  else if (p[0] === "book" && p[1] === "hc") routes.bookhc(p[2]);
  else if (p[0] === "book" && p[2] === "stats") routes.bookStats(p[1]);
  else if (p[0] === "book") routes.book(p[1]);
  else if (p[0] === "person") routes.person(p[1]);
  else if (p[0] === "list") routes.list(p[1]);
  else if (p[0] === "u" && p[2] === "watched") routes.watched(p[1], p[3]);
  else if (p[0] === "watched") routes.watched(null, p[1]);
  else if (p[0] === "u" && p[2] === "recap") routes.recap(p[1], p[3]);
  else if (p[0] === "u") routes.profile(p[1]);
  else if (p[0] === "recap") routes.recap(null, p[1]);
  else (routes[p[0]] || routes.home)(p[1]);
  const active = { list: "lists", movie: "library", movies: "library", shows: "library", show: "home", u: "profile",
    recap: "profile", stats: "profile", watched: "profile", book: "library",
    books: "library", manga: "library", reading: "library", games: "library", game: "library" }[p[0]] || p[0] || "home";
  $$("#nav a, #tabbar a, .gear, .bell").forEach(a =>
    a.classList.toggle("on", a.dataset.r === active));
}
window.addEventListener("hashchange", parseHash);
/* fetch a screen's data: null if the user has moved on (don't paint), or if it failed —
   in which case the screen says so, with a way back and a retry, instead of leaving a
   skeleton shimmering forever */
async function screenData(path, stop) {
  const live = routeGuard();
  try {
    const d = await api(path, { quiet: true });   // the screen itself reports failure
    if (stop) stop();
    return live() ? d : null;
  } catch (e) {
    if (stop) stop();
    if (live() && e.message !== "auth") errorScreen(e);
    return null;
  }
}
function errorScreen(e) {
  const offline = !navigator.onLine || e instanceof TypeError;
  view.innerHTML = `<div class="page-head">${crumb("#/", "Watch Next")}</div>
    <div class="errstate">
      <svg viewBox="0 0 24 24" fill="none"><path d="M12 8v5M12 16.5v.01" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/><circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="1.8"/></svg>
      <h2>${offline ? "You’re offline" : e.status === 404 ? "Nothing here" : "Couldn’t load this"}</h2>
      <p>${offline ? "Marquee can’t reach the server right now."
        : e.status === 404 ? "This page doesn’t exist — it may have been removed."
        : e.status >= 500 || !e.status ? "Something went wrong on the server — often a hiccup reaching TMDB. Try again in a moment."
        : esc(e.message)}</p>
      ${e.status === 404 ? `<a class="btn pri" href="#/">Back to Watch Next</a>` : `<button class="btn pri" id="retry">Try again</button>`}</div>`;
  if (!$("#retry")) return;
  $("#retry").onclick = () => parseHash();
}

/* ---------- artwork gallery ----------
   Tap the cover on a show or film and you get every poster and backdrop TMDB has,
   full screen, swipeable. */
async function openGallery(itemType, id, title) {
  const d = await api(`/images/${itemType}/${id}`).catch(() => null);
  if (!d || !d.count) { toast("No other artwork for this one"); return; }
  lightbox([...d.posters, ...d.backdrops], 0, title);
}
function lightbox(imgs, start, title) {
  let i = Math.max(0, Math.min(start, imgs.length - 1));
  const el = document.createElement("div");
  el.className = "lightbox";
  el.innerHTML = `
    <div class="lb-top">
      <span class="lb-title">${esc(title || "")}</span>
      <span class="lb-count"></span>
      <button class="lb-x" aria-label="Close">${I.x}</button>
    </div>
    <button class="lb-nav prev" aria-label="Previous">${I.chevS}</button>
    <div class="lb-stage"><img alt=""></div>
    <button class="lb-nav next" aria-label="Next">${I.chevS}</button>
    <div class="lb-strip">${imgs.map((p, n) =>
      `<button class="lb-th" data-i="${n}"><img loading="lazy" src="${esc(p.thumb)}" alt=""></button>`).join("")}</div>`;
  document.body.appendChild(el);
  document.body.style.overflow = "hidden";
  const stage = $("img", $(".lb-stage", el));
  const strip = $(".lb-strip", el);
  const show = n => {
    i = (n + imgs.length) % imgs.length;
    stage.classList.remove("in");
    stage.src = imgs[i].full;
    stage.classList.toggle("wide", imgs[i].kind === "backdrop");
    requestAnimationFrame(() => stage.classList.add("in"));
    $(".lb-count", el).textContent = `${i + 1} / ${imgs.length}`;
    $$(".lb-th", el).forEach(b => b.classList.toggle("on", +b.dataset.i === i));
    const th = $(`.lb-th[data-i="${i}"]`, el);
    if (th) strip.scrollTo({ left: th.offsetLeft - strip.clientWidth / 2 + th.clientWidth / 2,
                             behavior: "smooth" });
    [1, -1].forEach(d => { const p = imgs[(i + d + imgs.length) % imgs.length];
      if (p) { const pre = new Image(); pre.src = p.full; } });   // neighbours ready
  };
  const close = () => {
    el.classList.remove("show");
    document.body.style.overflow = "";
    removeEventListener("keydown", onKey);
    setTimeout(() => el.remove(), 200);
  };
  const onKey = e => {
    if (e.key === "Escape") close();
    else if (e.key === "ArrowRight") show(i + 1);
    else if (e.key === "ArrowLeft") show(i - 1);
  };
  addEventListener("keydown", onKey);
  el.onclick = e => {
    if (e.target.closest(".lb-x")) return close();
    const nav = e.target.closest(".lb-nav");
    if (nav) return show(i + (nav.classList.contains("next") ? 1 : -1));
    const th = e.target.closest(".lb-th");
    if (th) return show(+th.dataset.i);
    if (!e.target.closest(".lb-stage img") && !e.target.closest(".lb-strip")) close();
  };
  let x0 = null;
  el.addEventListener("touchstart", e => { x0 = e.touches[0].clientX; }, { passive: true });
  el.addEventListener("touchend", e => {
    if (x0 == null) return;
    const dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 45) show(i + (dx < 0 ? 1 : -1));
    x0 = null;
  }, { passive: true });
  show(i);
  requestAnimationFrame(() => el.classList.add("show"));
  hapticTick();
}

/* ---------- back navigation ----------
   Hash routing gives every screen a history entry, so the browser already knows the
   way back — it just isn't reachable on a phone in standalone PWA mode (no chrome, no
   swipe on some launchers). Each screen stamps its depth into history.state, so any
   page can tell whether there IS a previous screen in this session, and name it. */
let NAV_DEPTH = 0, NAV_FIRST = true;
const NAV_TRAIL = [];       // NAV_TRAIL[depth] = {hash, label}

function navDepth() {
  const st = history.state;
  if (st && typeof st.mqd === "number") NAV_DEPTH = st.mqd;
  else {
    NAV_DEPTH = NAV_FIRST ? 0 : NAV_DEPTH + 1;
    try { history.replaceState({ ...(st || {}), mqd: NAV_DEPTH }, ""); } catch { /* ignore */ }
  }
  NAV_FIRST = false;
  NAV_TRAIL[NAV_DEPTH] = null;   // cleared until this screen names itself
}
// routes call this once they know what they are, so the screen below can be named
function navHere(label) {
  NAV_TRAIL[NAV_DEPTH] = { hash: location.hash || "#/", label };
  NAV_TRAIL.length = NAV_DEPTH + 1;      // forward entries are stale once you branch
}
const navPrev = () => (NAV_DEPTH > 0 ? NAV_TRAIL[NAV_DEPTH - 1] : null);
/* A crumb that means "back where I came from": it follows real history when there is
   any, and falls back to the section's home when the page was opened cold (a shared
   link, a notification, a reload). */
function crumb(fallbackHref, fallbackLabel) {
  const prev = navPrev();
  const label = (prev && prev.label) || fallbackLabel;
  return `<a class="crumb" href="${prev ? prev.hash : fallbackHref}"
    data-back="${fallbackHref}">${I.chevS} ${esc(label)}</a>`;
}
document.addEventListener("click", e => {
  const a = e.target.closest("a.crumb[data-back]");
  if (!a) return;
  e.preventDefault();
  if (NAV_DEPTH > 0) history.back();
  else location.hash = a.dataset.back;
});

/* ---------- login / register ---------- */
let SIGNUP_OPEN = null;
routes.login = async (mode = "login") => {
  topbar.hidden = true; tabbar.hidden = true;
  if (SIGNUP_OPEN === null) { try { SIGNUP_OPEN = (await api("/signup_open")).open; } catch { SIGNUP_OPEN = false; } }
  const isReg = mode === "register" && SIGNUP_OPEN;
  view.innerHTML = `<div class="login">
    <span class="wordmark">Marquee</span>
    <div class="sub">${isReg ? "create your account" : "now showing · your shows"}</div>
    <form id="loginform" autocomplete="on">
      <input id="u" name="username" placeholder="username" type="text" autocomplete="username"
        autocapitalize="none" autocorrect="off" spellcheck="false" enterkeyhint="next">
      <input id="p" name="password" placeholder="password" type="password"
        autocomplete="${isReg ? "new-password" : "current-password"}" enterkeyhint="go">
      <button class="btn pri" type="submit" id="go">${isReg ? "Create account" : "Take your seat"}</button>
    </form>
    <div class="err" id="err"></div>
    ${SIGNUP_OPEN ? `<div class="switch">${isReg
      ? `Already have an account? <a id="tolog">Sign in</a>`
      : `New here? <a id="toreg">Create an account</a>`}</div>` : ""}
  </div>`;
  const go = async () => {
    $("#err").textContent = "";
    const u = $("#u").value.trim(), p = $("#p").value;
    if (!u || !p) { $("#err").textContent = "Enter a username and password"; return; }
    try {
      ME = await api(isReg ? "/register" : "/login", { body: { username: u, password: p }, quiet: true });
      topbar.hidden = false; tabbar.hidden = false;
      resetUserState();
      if (!seg()[0]) location.hash = "#/";   // keep a shared deep link through login
      boot();
    } catch (e) {
      $("#err").textContent = e.status === 401 ? "Wrong username or password"
        : e.status ? e.message : "Couldn’t reach Marquee — try again";
    }
  };
  $("#loginform").onsubmit = e => { e.preventDefault(); go(); };
  if ($("#toreg")) $("#toreg").onclick = () => routes.login("register");
  if ($("#tolog")) $("#tolog").onclick = () => routes.login("login");
  $("#u").focus();
};

/* ---------- home ---------- */
function bigCard(it, { punch = true, badge = "" } = {}) {
  const ep = it.next_ep;
  const pct = it.aired ? Math.round(100 * it.watched / it.aired) : 0;
  const epLine = ep ? `<b>${sxe(ep.season, ep.number)}</b>  ${esc(ep.title || "")}`
    : it.next_air ? `returns ${fmtDate(it.next_air)}`
    : (it.status === "Ended" || it.status === "Canceled") ? "series complete" : "waiting for new episodes";
  const hoursLeft = it.remaining && it.avg_runtime ? it.remaining * it.avg_runtime / 60 : 0;
  const subline = it.remaining
    ? `${it.remaining} left${hoursLeft >= 1 ? ` · ${hoursLeft < 10 ? hoursLeft.toFixed(1) : Math.round(hoursLeft)} hrs to go` : ""}`
    : "";
  return `<div class="bcard" data-id="${it.id}">
    <img class="poster" loading="lazy" src="${POSTER(it.poster)}" alt="">
    <div class="scrim"></div>
    <a class="fill" href="#/show/${it.id}" aria-label="${esc(it.title)}"></a>
    ${badge ? `<span class="badge">${badge}</span>` : ""}
    ${isEnded(it.status) ? `<span class="ended-tag">${I.flag} Ended</span>` : ""}
    ${punch && ep ? `<button class="punch" title="Mark ${sxe(ep.season, ep.number)} watched"
        data-s="${ep.season}" data-n="${ep.number}">${I.check}</button>` : ""}
    <div class="info">
      <div class="t">${esc(it.title)}</div>
      <div class="ep">${epLine}</div>
      ${subline ? `<div class="sub">${subline}</div>` : ""}
      <div class="pbar" title="${it.watched} of ${it.aired} watched">
        <div class="pbar-track"><div class="pbar-fill" style="--p:${pct}%"></div></div>
        <div class="pbar-num">${pct}%</div>
      </div>
    </div>
  </div>`;
}
function railHead(title, more) {
  return `<div class="rail-head"><h2>${title}</h2>${more
    ? `<a class="rail-more" href="${more}">All ${I.chevR}</a>` : ""}</div>`;
}
function watchedCard(it, { by = false, past = false } = {}) {
  const shortDate = d => new Date(d.slice(0, 10) + "T00:00")
    .toLocaleDateString(undefined, { month: "short", day: "numeric" });
  const href = past && it.season != null
    ? `#/show/${it.show_id}/e/${it.season}/${it.number}` : `#/show/${it.show_id}`;
  return `<a class="wcard${past ? " past" : ""}" href="${href}">
    <div class="wc-shot"><img loading="lazy" src="${POSTER(it.poster)}" alt="">
      ${by && it.by ? `<span class="wc-by">${avatarHTML(it.by, "tiny")}</span>` : ""}
      ${it.count > 1 ? `<span class="wc-count">${it.count}</span>` : ""}
      ${past ? `<span class="wc-date">${shortDate(it.watched_at)}</span>` : ""}</div>
    <div class="wc-t">${esc(it.title)}</div>
    <div class="wc-s">${it.season ? sxe(it.season, it.number) : ""}${it.count > 1 ? ` +${it.count - 1}` : ""}</div>
    ${by && it.by ? `<div class="wc-who">${esc(it.by.display_name)} · ${fmtDate(it.watched_at.slice(0,10))}</div>` : ""}
  </a>`;
}
/* history strip that lives off-screen to the LEFT of Up Next: oldest → newest in DOM
   order, each time-bucket capped on its right by a vertical divider naming it, so
   scrolling back (leftward) reads "Today ‹ Yesterday ‹ Last week ‹ Last month" */
function pastStrip(recent) {
  if (!recent || !recent.length) return "";
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const bucket = it => {
    const days = Math.round((today - new Date(it.watched_at.slice(0, 10) + "T00:00")) / 864e5);
    return days <= 0 ? "Today" : days === 1 ? "Yesterday" : days < 7 ? "This week"
      : days < 14 ? "Last week" : days < 31 ? "Last month" : "Earlier";
  };
  const groups = [];          // recent arrives newest→oldest
  for (const it of recent) {
    const b = bucket(it);
    if (!groups.length || groups[groups.length - 1].label !== b) groups.push({ label: b, items: [] });
    groups[groups.length - 1].items.push(it);
  }
  return groups.reverse().map(g =>
    g.items.reverse().map(x => watchedCard(x, { past: true })).join("") +
    `<div class="tdiv"><b>${g.label}</b></div>`).join("");
}
/* park the Up Next rail so the first queue card sits at the gutter and history is
   off-screen left. iOS Safari clobbers programmatic scrollLeft on scroll-snap
   containers back to 0 after layout, so: snap off while positioning, then re-assert
   over a few frames — backing off forever once the user touches the rail. */
function anchorUpRail() {
  const up = $(".hrail.up");
  if (!up) return;
  const place = () => {
    if (up._touched || !up.isConnected) return;
    const first = $(".bcard", up);
    const target = first
      ? first.getBoundingClientRect().left - up.getBoundingClientRect().left
        + up.scrollLeft - parseFloat(getComputedStyle(up).paddingLeft)
      : up.scrollWidth;
    if (Math.abs(up.scrollLeft - target) < 1) return;
    up.style.scrollSnapType = "none";
    up.scrollLeft = target;
    requestAnimationFrame(() => { up.style.scrollSnapType = ""; });
  };
  ["pointerdown", "touchstart", "wheel"].forEach(ev =>
    up.addEventListener(ev, () => { up._touched = true; }, { passive: true, once: true }));
  place();
  requestAnimationFrame(place);
  setTimeout(place, 150);
  setTimeout(place, 500);
}
/* redraw the history strip in place after a punch, shifting scrollLeft by the width
   delta so whatever is on screen doesn't move */
function refreshPastStrip() {
  const up = $(".hrail.up");
  const rec = (CACHE["/dashboard"] || {}).recent;
  if (!up || !rec) return;
  const before = up.scrollWidth;
  $$(".wcard.past,.tdiv", up).forEach(n => n.remove());
  up.insertAdjacentHTML("afterbegin", pastStrip(rec));
  up.style.scrollSnapType = "none";
  up.scrollLeft += up.scrollWidth - before;
  requestAnimationFrame(() => { up.style.scrollSnapType = ""; });
}
// a show you've added but not begun — the home-screen door into the Shows watchlist
function wlCard(s) {
  return `<a class="wcard" href="#/show/${s.id}">
    <div class="wc-shot"><img loading="lazy" src="${POSTER(s.poster)}" alt=""></div>
    <div class="wc-t">${esc(s.title)}</div>
    <div class="wc-s">${esc(!s.aired && s.next_air ? `Premieres ${shortDay(s.next_air)}`
      : [s.prov ? s.prov.name : s.network, hrs(s.total_min)].filter(Boolean).join(" · ") || String(s.year || ""))}</div></a>`;
}
/* Continue reading — a book or manga in progress, built like an Up Next card: the
   cover fills it, progress sits inside, the round button logs reading. Manga and
   chapter-mode books step +1 chapter; page books open the scrubber (one tap must
   never "finish" a 400-page book). */
function homeReadCard(it) {
  const kind = it.kind, total = kind === "book" ? bkEnd(it) : it.chapters;
  const pct = total && it.progress ? Math.min(100, Math.round(100 * it.progress / total)) : 0;
  const plusable = kind === "manga" || (it.mode === "chapters" && it.chapters && it.pages);
  const live = (RD_ACTIVE || []).find(s => s.item_id === it.id && s.kind === kind);
  const behind = kind === "manga" && it.latest_ch && it.latest_ch > (it.progress || 0) ? it.latest_ch - (it.progress || 0) : 0;
  const sub = live ? `<span class="rc-live"><i></i>Reading now · <b class="rd-el" data-t="${esc(live.started_at)}"></b></span>`
    : behind ? `<b class="amb">${behind} new chapter${behind === 1 ? "" : "s"}</b>`
    : it.finish_days ? `~${it.finish_days} day${it.finish_days === 1 ? "" : "s"} left at your pace`
    : esc(kind === "book" ? it.author || "" : it.origin || "manga");
  return `<div class="bcard rcard${live ? " live" : ""}" data-id="${it.id}" data-kind="${kind}">
    <img class="poster" loading="lazy" src="${POSTER(it.cover)}" alt="">
    <div class="scrim"></div>
    <a class="fill" href="#/${kind}/${it.id}" aria-label="${esc(it.title)}"></a>
    <span class="badge rc-kind">${kind === "book" ? "Book" : esc(it.origin || "Manga")}</span>
    <button class="punch rpunch" data-a="${plusable ? "plus" : "log"}"
      aria-label="${plusable ? `+1 chapter of ${esc(it.title)}` : `Log pages for ${esc(it.title)}`}">${plusable ? I.plus : I.edit}</button>
    <div class="info">
      <div class="t">${esc(it.title)}</div>
      <div class="ep">${rdProgLabel(it, kind)}</div>
      <div class="sub">${sub}</div>
      ${total ? `<div class="pbar rc-bar" title="${rdProgLabel(it, kind)}">
        <div class="pbar-track"><div class="pbar-fill" style="--p:${pct}%"></div></div>
        <div class="pbar-num">${pct}%</div></div>` : ""}
    </div>
  </div>`;
}
async function homeReadAction(card, a) {
  const kind = card.dataset.kind, id = +card.dataset.id;
  const it = ((CACHE["/dashboard"] || {}).reading || []).find(x => x.id === id && x.kind === kind);
  if (!it) return;
  const total = kind === "book" ? bkEnd(it) : it.chapters;
  const repaint = () => { const n = document.createElement("div"); n.innerHTML = homeReadCard(it);
    card.replaceWith(n.firstElementChild); rdTickTimers(); };
  const save = (body, done) => {
    delete CACHE["/reading"]; delete CACHE["/reading/stats"];
    api(`/${kind}/${id}/state`, { body }).then(done).catch(() => {});
  };
  if (a === "plus") {
    const body = kind === "book"
      ? { progress: Math.min(it.pages, Math.round((rdChOf(it) + 1) / it.chapters * it.pages)) }
      : { progress: Math.min(total || 1e9, (it.progress || 0) + 1) };
    sparks($(".rpunch", card));
    const prev = it.progress;
    it.progress = body.progress; repaint();
    save(body, () => toast(`${it.title} — ${rdProgLabel(it, kind)}`));
    if (total && body.progress >= total) homeReadFinish(it, kind, prev);
    return;
  }
  const live = (RD_ACTIVE || []).find(x => x.item_id === id && x.kind === kind);
  if (live) {        // mid-session, logging progress IS ending the session
    rdEndSession({ ...live, cur: it.progress, item_state: it.state },
      () => { delete CACHE["/dashboard"]; if (seg()[0] === "") routes.home(); });
    return;
  }
  rdScrubber({ kind, title: it.title, cover: it.cover, total, pages: it.pages, chapters: it.chapters,
    mode: it.mode, cur: it.progress || 0, state: it.state, session: null,
    onSave: (p, fx) => {
      it.progress = p;
      if (fx.finished) { save(rdFinishBody(p, fx), () => {}); card.classList.add("gone");
        setTimeout(() => card.remove(), 380); toast(`Finished ${it.title}`); }
      else { repaint(); save({ progress: p }, () => {}); }
    } });
}
// stepping onto the last chapter asks rather than assumes — ongoing series end there too
async function homeReadFinish(it, kind, prev) {
  if (await ask(`That’s the last chapter of ${esc(it.title)}. Mark it finished?`, "Finished it", null) !== "primary") return;
  await api(`/${kind}/${it.id}/state`, { body: { state: "finished", progress: it.progress } }).catch(() => {});
  delete CACHE["/dashboard"]; if (seg()[0] === "") routes.home();
}
function calCard(e) {
  return `<a class="wcard" href="#/show/${e.show_id}/e/${e.season}/${e.number}">
    <div class="wc-shot"><img loading="lazy" src="${POSTER(e.poster)}" alt="">
      <span class="wc-date">${fmtDate(e.air_date).replace(/,.*/, "")}</span></div>
    <div class="wc-t">${esc(e.show_title)}</div>
    <div class="wc-s">${sxe(e.season, e.number)}</div></a>`;
}

function renderHome(d, animate = true) {
  navHere("Watch Next");
  const rv = animate ? "reveal" : "";
  const railOf = (title, arr, render, more) => arr && arr.length ? `
    ${railHead(title, more)}<div class="hrail ${rv}">${arr.map(render).join("")}</div>` : "";
  const greeting = (() => { const h = new Date().getHours();
    return h < 5 ? "Late show" : h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Tonight’s feature"; })();
  view.innerHTML = `
    <div class="home-hi"><h1>${greeting}, ${esc((ME.display_name || ME.username).split(" ")[0])}</h1></div>
    ${d.up_next.length || (d.recent || []).length ? `${railHead("Up Next")}
      <div class="hrail up ${rv}">${pastStrip(d.recent)}${d.up_next.map(x => bigCard(x)).join("")}</div>` : ""}
    ${(d.reading || []).length ? `${railHead("Continue reading", "#/reading")}
      <div class="hrail ${rv}">${d.reading.map(homeReadCard).join("")}</div>` : ""}
    ${(d.playing || []).length ? `${railHead("Now playing", "#/games")}
      <div class="hrail ${rv}">${d.playing.map(homeGameCard).join("")}</div>` : ""}
    ${d.up_next.length ? "" : (d.watchlist || []).length
      ? `<a class="lib-pick home-nudge" href="#/shows/watchlist">${I.check}<span><b>All caught up.</b> ${d.watchlist.length} show${d.watchlist.length === 1 ? "" : "s"} waiting on your watchlist</span>${I.chevS}</a>`
      : (d.recent || []).length ? `<div class="empty">Nothing in the queue — everything is crossed off.</div>`
      : `<div class="empty">Nothing here yet. Add a show from <a class="tlink" href="#/search">Discover</a> and it’ll wait on your watchlist until you start it.</div>`}
    ${railOf("Haven’t watched in a while", d.stale, x => bigCard(x))}
    ${railOf("On your watchlist", d.watchlist, wlCard, "#/shows/watchlist")}
    ${railOf("On the calendar", d.calendar, calCard, "#/upcoming")}
    <div id="home-recs"></div>
    ${railOf("Around the house", d.social, x => watchedCard(x, { by: true }))}
    ${d.reviews && d.reviews.length ? `${railHead("Fresh reviews")}
      <div class="home-revs ${rv}">${d.reviews.slice(0, 4).map(r => `
        <a class="hrev" href="#/${r.link || `${r.type}/${r.id}`}">
          <img loading="lazy" src="${POSTER(r.poster)}" alt="">
          <div class="hrev-b"><div class="hrev-top">${avatarHTML(r.by, "tiny")}
            <b>${esc(r.by.display_name)}</b>${r.rating ? `<span class="hrev-rate">${I.star}${num(r.rating)}</span>` : ""}</div>
            <div class="hrev-t">${esc(r.title)}</div>
            ${r.body ? `<div class="hrev-x">${esc(r.body)}</div>` : ""}</div></a>`).join("")}</div>` : ""}`;

  anchorUpRail();
  if ((d.reading || []).length)                   // which of those is being read right now
    api("/reading/active").then(a => {
      RD_ACTIVE = a.sessions || [];
      if (seg()[0] !== "") return;
      $$(".rcard").forEach(c => { const it = d.reading.find(x => x.id === +c.dataset.id && x.kind === c.dataset.kind);
        if (it) { const n = document.createElement("div"); n.innerHTML = homeReadCard(it); c.replaceWith(n.firstElementChild); } });
      rdTickTimers();
    }).catch(() => {});

  homePunchHandler();
  // lazy Recommended rail from discover
  const rc = CACHE["/discover"];
  const paintRecs = dd => {
    const sec = (dd.sections || []).find(s => /because you watched/i.test(s.title)) || (dd.sections || [])[0];
    if (sec && sec.items.length && $("#home-recs")) {
      $("#home-recs").innerHTML = `${railHead(sec.title, "#/search")}
        <div class="hrail">${sec.items.slice(0, 14).map(posterTile).join("")}</div>`;
      wireTiles($("#home-recs"), () => routes.home());
    }
  };
  if (rc) paintRecs(rc);
  else api("/discover").then(dd => { CACHE["/discover"] = dd; if (seg()[0] === "") paintRecs(dd); }).catch(() => {});
}

function homePunchHandler() {
  view.onclick = async e => {
    const gp = e.target.closest(".gmcard .rpunch");
    if (gp) {
      e.preventDefault();
      const it = ((CACHE["/dashboard"] || {}).playing || []).find(x => x.id === +gp.closest(".gmcard").dataset.id);
      if (it) gmLogSheet(it, () => { it.minutes = (it.minutes || 0); delete CACHE["/dashboard"]; routes.home(); });
      return;
    }
    const rp = e.target.closest(".rpunch"), rb = !rp && e.target.closest(".rc-bar");
    if (rp || rb) { e.preventDefault(); homeReadAction((rp || rb).closest(".rcard"), rp ? rp.dataset.a : "log"); return; }
    const b = e.target.closest(".punch");
    if (!b) return;
    e.preventDefault();
    const card = b.closest(".bcard");
    const showId = card.dataset.id, mS = +b.dataset.s, mN = +b.dataset.n;
    // grab the episode being marked (for the toast) before the card swaps to the next one
    const dash = CACHE["/dashboard"] || {};
    let item;
    for (const k of ["up_next", "stale", "not_started", "archived"]) {
      item = (dash[k] || []).find(x => String(x.id) === String(showId)); if (item) break;
    }
    b.classList.add("done"); b.disabled = true; sparks(b);
    episodeDoneToast(showId, mS, mN, item?.next_ep?.title || "",
      pickImg(item?.next_ep?.still, item?.backdrop, item?.poster, card.querySelector(".poster")?.getAttribute("src")));
    try {
      const r = await api(`/show/${card.dataset.id}/watch`,
        { body: { season: +b.dataset.s, number: +b.dataset.n } });
      const s = r.show;
      ["up_next", "stale"].forEach(k => {
        const arr = (CACHE["/dashboard"] || {})[k] || [];
        const i = arr.findIndex(x => x.id === s.id);
        if (i >= 0) { if (s.next_ep) arr[i] = s; else arr.splice(i, 1); }
      });
      // fold this watch into the cached recent feed so the history strip updates live
      const rec = (CACHE["/dashboard"] || {}).recent;
      if (rec) {
        const ts = nowStamp();
        let h = rec.find(x => String(x.show_id) === String(showId)
          && x.watched_at.slice(0, 10) === ts.slice(0, 10));
        if (h) { h.count++; h.season = mS; h.number = mN; h.watched_at = ts;
                 h.ep_title = item?.next_ep?.title || h.ep_title; }
        else if (item) h = { show_id: +showId, title: item.title, poster: item.poster,
          season: mS, number: mN, ep_title: item.next_ep?.title || "", watched_at: ts, count: 1 };
        if (h) {
          const i = rec.indexOf(h); if (i > -1) rec.splice(i, 1);
          rec.unshift(h);
          refreshPastStrip();
        }
      }
      if (s.next_ep) {
        const info = $(".info", card);
        const tmp = document.createElement("div");
        tmp.innerHTML = bigCard(s);
        info.classList.add("swapout");
        setTimeout(() => {
          info.innerHTML = tmp.querySelector(".info").innerHTML;
          const np = tmp.querySelector(".punch");
          b.dataset.s = np.dataset.s; b.dataset.n = np.dataset.n; b.title = np.title;
          b.disabled = false; b.classList.remove("done");
          info.classList.remove("swapout"); info.classList.add("swapin");
          const fill = $(".pbar-fill", info);
          if (fill) { const p = fill.style.getPropertyValue("--p"); fill.style.setProperty("--p", "0%");
            requestAnimationFrame(() => fill.style.setProperty("--p", p)); }
          setTimeout(() => info.classList.remove("swapin"), 320);
        }, 190);
      } else {
        toast(`${s.title} — all caught up`);
        card.classList.add("gone");
        setTimeout(() => card.remove(), 380);
      }
    } catch { b.disabled = false; b.classList.remove("done"); }
  };
}
routes.home = () => {
  const c = cached("/dashboard");
  if (c.stale) renderHome(c.stale);
  else view.innerHTML = `<div class="home-hi"><h1>Loading…</h1></div>
    <div class="hrail">${Array.from({ length: 5 }, () => `<div class="sk" style="width:168px;aspect-ratio:2/3;flex:none;border-radius:14px"></div>`).join("")}</div>`;
  c.refresh(() => seg()[0] === "", d => renderHome(d, !c.stale), errorScreen);
};

/* ---------- upcoming ---------- */
function renderUpcoming(d, animate = true) {
  navHere("Upcoming");
  const items = [
    ...d.episodes.map(e => ({ date: e.air_date, html: `
      <a class="up-row" href="#/show/${e.show_id}/e/${e.season}/${e.number}">
        <img loading="lazy" src="${POSTER(e.poster)}" alt="">
        <div class="mid"><div class="t">${esc(e.show_title)}</div>
        <div class="s">${sxe(e.season, e.number)} · ${esc(e.title || "TBA")}</div></div>
        <span class="tag">EPISODE</span><span class="go">${I.chevS}</span></a>` })),
    ...d.movies.map(m => ({ date: m.release_date, html: `
      <a class="up-row" href="#/movie/${m.id}">
        <img loading="lazy" src="${POSTER(m.poster)}" alt="">
        <div class="mid"><div class="t">${esc(m.title)}</div><div class="s">release day</div></div>
        <span class="tag">MOVIE</span><span class="go">${I.chevS}</span></a>` })),
  ].sort((a, b) => a.date.localeCompare(b.date));
  // manga doesn't announce dates, so the reading side of Upcoming is what's already
  // out that you haven't read yet
  const ch = (d.chapters || []).length ? `<div class="day"><h3>New chapters out</h3>${d.chapters.map(m => `
      <a class="up-row" href="#/manga/${m.id}">
        <img loading="lazy" src="${POSTER(m.cover)}" alt="">
        <div class="mid"><div class="t">${esc(m.title)}</div>
        <div class="s">Chapter ${num(m.latest_ch)} · you’re ${num(m.latest_ch - (m.progress || 0))} behind</div></div>
        <span class="tag">MANGA</span><span class="go">${I.chevS}</span></a>`).join("")}</div>` : "";
  if (!items.length) { view.innerHTML = `<h1>Upcoming</h1>${ch}<div class="empty">Nothing scheduled in the next 90 days.</div>`; return; }
  const days = {};
  items.forEach(i => (days[i.date] = days[i.date] || []).push(i.html));
  const today = nowStamp().slice(0, 10);
  const label = d0 => {
    const diff = Math.round((new Date(d0) - new Date(today)) / 864e5);
    if (diff <= 0) return "Tonight"; if (diff === 1) return "Tomorrow";
    if (diff < 7) return new Date(d0 + "T00:00").toLocaleDateString(undefined, { weekday: "long" });
    return fmtDate(d0);
  };
  view.innerHTML = `<h1>Upcoming</h1>${ch}<div class="${animate ? "reveal" : ""}">` + Object.entries(days).map(([d0, rows]) =>
    `<div class="day"><h3>${label(d0)}${label(d0) !== fmtDate(d0) ? ` <small>· ${fmtDate(d0)}</small>` : ""}</h3>${rows.join("")}</div>`).join("") + "</div>";
}
routes.upcoming = () => {
  const c = cached("/upcoming");
  if (c.stale) renderUpcoming(c.stale);
  else view.innerHTML = `<h1>Upcoming</h1>${skRows(7)}`;
  c.refresh(() => seg()[0] === "upcoming", d => renderUpcoming(d, !c.stale), errorScreen);
};

/* ---------- show page ---------- */
function seasonHTML(se, today, showId) {
  return `<div class="eps">${se.episodes.map(e => `
    <div class="ep-row ${e.watched ? "w" : ""} ${e.air_date && e.air_date > today ? "future" : ""}"
         data-s="${e.season}" data-n="${e.number}">
      <span class="n">${e.number}</span>
      <a class="et" href="#/show/${showId}/e/${e.season}/${e.number}"><span class="nm">${esc(e.title || "Episode " + e.number)}</span>
        <span class="ews">${e.watched && e.watched_at ? "Watched " + fmtDate(e.watched_at.slice(0, 10)) : ""}</span></a>
      <span class="date">${e.air_date ? fmtDate(e.air_date) : "TBA"}</span>
      <button class="tick" aria-label="toggle watched">${I.check}</button>
    </div>`).join("")}</div>`;
}

function episodeEditor(showId, defaultSeason) {
  return new Promise(resolve => {
    const el = document.createElement("div");
    el.className = "sheetwrap";
    el.innerHTML = `<div class="sheet editor">
      <div class="sh-t">Add missing episodes</div>
      <div class="hint" style="margin:-4px 0 8px">For fan edits or gaps in TMDB. If TMDB later adds these
        same numbers, its titles and artwork take over automatically — your watch marks stay.</div>
      <label>Season number</label><input id="ce-season" type="number" min="0" value="${defaultSeason}">
      <label>How many episodes <span class="hint">(numbering continues after the last existing one)</span></label>
      <input id="ce-count" type="number" min="1" max="200" placeholder="e.g. 8">
      <label>…or paste titles, one per line <span class="hint">(overrides the count)</span></label>
      <textarea id="ce-titles" rows="4" placeholder="Romance Dawn 01&#10;Romance Dawn 02"></textarea>
      <label>Air date for these <span class="hint">(optional — defaults to today so they count as aired)</span></label>
      <input id="ce-date" type="date">
      <button class="btn pri" data-v="save">Add episodes</button>
      <button class="btn ghost" data-v="cancel">Cancel</button></div>`;
    document.body.appendChild(el);
    requestAnimationFrame(() => el.classList.add("show"));
    const onKey = e => { if (e.key === "Escape") done(null); };
    addEventListener("keydown", onKey);
    const done = v => { removeEventListener("keydown", onKey); el.classList.remove("show"); setTimeout(() => el.remove(), 220); resolve(v); };
    el.onclick = async e => {
      const b = e.target.closest("[data-v]");
      if (!b && e.target === el) return done(null);
      if (!b) return;
      if (b.dataset.v === "cancel") return done(null);
      const payload = {
        season: +$("#ce-season", el).value,
        count: +$("#ce-count", el).value || 0,
        titles: $("#ce-titles", el).value,
        air_date: $("#ce-date", el).value,
      };
      try {
        const r = await api(`/show/${showId}/episodes/custom`, { body: payload });
        toast(`Added ${r.added} episode${r.added === 1 ? "" : "s"} to season ${r.season}`);
        done(r);
      } catch { /* toast already shown */ }
    };
  });
}

/* bottom sheet asking how to mark when skipping ahead */
function ask(title, primary, secondary) {
  return new Promise(resolve => {
    const el = document.createElement("div");
    el.className = "sheetwrap";
    el.innerHTML = `<div class="sheet">
      <div class="sh-t">${title}</div>
      <button class="btn pri" data-v="primary">${primary}</button>
      ${secondary ? `<button class="btn" data-v="secondary">${secondary}</button>` : ""}
      <button class="btn ghost" data-v="cancel">Cancel</button></div>`;
    document.body.appendChild(el);
    requestAnimationFrame(() => el.classList.add("show"));
    const onKey = e => { if (e.key === "Escape") done("cancel"); };
    addEventListener("keydown", onKey);
    const done = v => { removeEventListener("keydown", onKey); el.classList.remove("show"); setTimeout(() => el.remove(), 220); resolve(v); };
    el.onclick = e => {
      const b = e.target.closest("[data-v]");
      if (b) done(b.dataset.v);
      else if (e.target === el) done("cancel");
    };
  });
}

async function ratingsPanel(id) {
  const host = $("#show-ratings"); if (!host) return;
  let d;
  try { d = await api(`/show/${id}/ratings`); } catch { return; }
  const eps = d.episodes || [];
  if (eps.length < 4) { host.innerHTML = ""; return; }
  const rs = eps.map(e => e.rating);
  let lo = Math.max(0, Math.floor(Math.min(...rs)));
  let hi = Math.min(10, Math.ceil(Math.max(...rs)));
  if (hi - lo < 2) { lo = Math.max(0, lo - 1); hi = Math.min(10, hi + 1); }
  const avg = (rs.reduce((a, b) => a + b, 0) / rs.length).toFixed(1);
  const sa = d.season_avg || [];
  const bySeason = {};
  eps.forEach(e => (bySeason[e.season] = bySeason[e.season] || []).push(e));
  const seasons = Object.keys(bySeason).map(Number).sort((a, b) => a - b);
  const grade = v => `hsl(38 ${Math.round(45 + (v - lo) / (hi - lo) * 42)}% ${Math.round(40 + (v - lo) / (hi - lo) * 18)}%)`;
  let active = seasons[0];

  // rendered at the container's true pixel width (W) so axis text is never down-scaled
  function seasonSvg(sn, W) {
    const es = bySeason[sn].slice().sort((a, b) => a.number - b.number);
    const H = 138, pl = 26, pr = 12, pt = 12, pb = 22, pw = W - pl - pr, ph = H - pt - pb, N = es.length;
    const X = i => pl + (N === 1 ? pw / 2 : (i / (N - 1)) * pw);
    const Y = r => pt + (1 - (r - lo) / (hi - lo)) * ph;
    // faint gridline at each integer; y-labels only at the extremes to keep it clean
    let grid = "";
    for (let g = Math.ceil(lo); g <= Math.floor(hi); g++)
      grid += `<line class="grid-l" x1="${pl}" x2="${W - pr}" y1="${Y(g).toFixed(1)}" y2="${Y(g).toFixed(1)}"/>`;
    const labels = [lo, hi].map(g => `<text class="ax" x="${pl - 6}" y="${(Y(g) + 3.5).toFixed(1)}" text-anchor="end">${g}</text>`).join("");
    // dashed season-average reference line
    const savg = (sa.find(x => x.season === sn) || {}).avg;
    const avgLine = savg != null ? `<line class="ravg" x1="${pl}" x2="${W - pr}" y1="${Y(savg).toFixed(1)}" y2="${Y(savg).toFixed(1)}"/>` : "";
    // x-labels spaced for legibility (~min px gap), always show first & last
    let xl = "";
    const step = Math.max(1, Math.ceil((N - 1) / Math.max(1, Math.floor(pw / 40))));
    es.forEach((e, i) => { if (i % step === 0 || i === N - 1) xl += `<text class="ax" x="${X(i).toFixed(1)}" y="${H - 5}" text-anchor="middle">${e.number}</text>`; });
    const line = es.map((e, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(e.rating).toFixed(1)}`).join(" ");
    const area = `M${X(0).toFixed(1)} ${H - pb} ` + es.map((e, i) => `L${X(i).toFixed(1)} ${Y(e.rating).toFixed(1)}`).join(" ") + ` L${X(N - 1).toFixed(1)} ${H - pb} Z`;
    const r = N <= 24 ? 2.4 : 1.8;
    const dots = es.map((e, i) => `<circle class="pt ${e.src === "tmdb" ? "tmdb" : ""}" cx="${X(i).toFixed(1)}" cy="${Y(e.rating).toFixed(1)}" r="${r}"><title>E${e.number}${e.title ? " · " + esc(e.title) : ""} · ${e.rating}${e.votes ? " · " + e.votes.toLocaleString() + " votes" : ""}${e.src === "tmdb" ? " (TMDB)" : ""}</title></circle>`).join("");
    const peak = es.reduce((m, e, i) => e.rating > es[m].rating ? i : m, 0);
    return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" class="ratspark">${grid}${avgLine}` +
      `<path class="rarea" d="${area}"/><path class="rline" d="${line}"/>${dots}` +
      `<circle class="rpeak" cx="${X(peak).toFixed(1)}" cy="${Y(es[peak].rating).toFixed(1)}" r="3"/>${labels}${xl}</svg>`;
  }

  const capHTML = sn => { const s = sa.find(x => x.season === sn) || {};
    return `Season ${sn}${bySeason[sn] ? " · " + bySeason[sn].length + " episodes" : ""}
      <span class="rat-savg">avg ${s.avg != null ? (+s.avg).toFixed(2) : "–"}</span>
      ${s.src === "tmdb" ? `<i class="rat-mix">TMDB</i>` : ""}`; };

  const srcLogo = d.source === "imdb" ? SRC_LOGO.IMDb : SRC_LOGO.TMDB;
  const mixed = d.imdb_count && d.imdb_count < d.count;
  host.innerHTML = `<div class="section"><h2>Ratings</h2><div class="rule"></div>
      <span class="cnt" ${mixed ? `title="${d.imdb_count} of ${d.count} episodes rated on IMDb — the rest fall back to TMDB"` : ""}>${avg} avg · ${srcLogo}${mixed ? `<i class="rat-mix">+TMDB</i>` : ""}</span></div>
    <div class="ratings">
      ${sa.length > 1 ? `<div class="savg-strip">${sa.map(s => `
        <button class="savg ${s.season === active ? "on" : ""} ${s.src === "tmdb" ? "tmdb" : ""}" data-s="${s.season}" title="Season ${s.season} average: ${s.avg}${s.src === "imdb" ? " (IMDb, weighted by votes)" : " (TMDB)"}">
          <span class="savg-s">S${s.season}</span><span class="savg-v">${(+s.avg).toFixed(2)}</span>
          <span class="savg-u"><i style="width:${Math.round((s.avg - lo) / (hi - lo) * 100)}%;background:${grade(s.avg)}"></i></span>
        </button>`).join("")}</div>` : ""}
      <div class="rat-cap" id="ratcap">${capHTML(active)}</div>
      <div class="seasvg" id="seasvg"></div>
    </div>`;
  const capEl = $("#ratcap", host), svgEl = $("#seasvg", host);
  const draw = () => { svgEl.innerHTML = seasonSvg(active, Math.max(260, Math.round(svgEl.clientWidth) || 600)); };
  draw();
  // keep the chart crisp across viewport resizes; detach the listener once the panel is gone
  const onResize = () => { if (document.body.contains(svgEl)) draw(); else removeEventListener("resize", onResize); };
  addEventListener("resize", onResize);
  $$(".savg", host).forEach(b => b.onclick = () => {
    const sn = +b.dataset.s;
    if (sn === active) return;
    active = sn;
    $$(".savg", host).forEach(x => x.classList.toggle("on", +x.dataset.s === sn));
    capEl.innerHTML = capHTML(sn);
    draw();                                    // swap only the graph — instant, no flash
  });
}


/* ---------- where to watch: streaming availability (TMDB / JustWatch) ---------- */
// Lazy, non-blocking: fetched after the main detail render. Plex-first — if the title is
// already on the household server we lead with that, then surface streaming/rent/buy.
async function watchNow(itemType, id, hostId) {
  const host = document.getElementById(hostId); if (!host) return;
  let d;
  try { d = await api(`/watch_providers/${itemType}/${id}`); } catch { return; }
  // Does Plex already have it? Reuse the Overseerr status (only when a server is configured).
  let onPlex = false;
  if (SEER === null) { try { SEER = await api("/request/config"); } catch { /* asked again next time */ } }
  if (SEER && SEER.enabled) {
    try { const st = await api(`/request/status/${itemType}/${id}`); onPlex = st.status === "available"; } catch {}
  }
  const groups = [
    ["flatrate", onPlex ? "Also streaming" : "Stream"],
    ["rent", "Rent"],
    ["buy", "Buy"],
  ].filter(([k]) => (d[k] || []).length);
  if (!onPlex && !groups.length) { host.innerHTML = ""; return; }   // nothing worth showing
  const link = d.link || "";
  const prov = p => {
    const inner = `<span class="wn-logo">${p.logo
        ? `<img loading="lazy" src="${esc(p.logo)}" alt="${esc(p.name || "")}">`
        : `<span class="wn-ph">${esc((p.name || "?").trim()[0] || "?")}</span>`}</span>
      <span class="wn-name">${esc(p.name || "")}</span>`;
    return link
      ? `<a class="wn-prov" href="${esc(link)}" target="_blank" rel="noopener" title="${esc(p.name || "")} — open on JustWatch">${inner}</a>`
      : `<span class="wn-prov">${inner}</span>`;
  };
  const groupHTML = ([k, label]) => `<div class="wn-group">
      <div class="wn-glabel"><span class="wn-dot ${k}"></span>${esc(label)}</div>
      <div class="wn-logos">${d[k].map(prov).join("")}</div></div>`;
  const plexLead = onPlex ? `<div class="wn-plex">${PLEX_LOGO}
      <div class="wn-plex-t"><b>On your Plex</b>
        <span>Ready to play now${groups.length ? " — also streaming below" : ""}</span></div>
      ${I.check}</div>` : "";
  const bodyGroups = groups.map(groupHTML).join("")
    || `<div class="hint wn-none">No streaming, rent, or buy options listed for the US right now.</div>`;
  // Summarise it while closed — "Stream on Hulu, Paramount+ and 4 more" tells you
  // what you need most of the time without a wall of logos on every show page.
  const names = groups.flatMap(([k]) => d[k].map(p => p.name)).filter(Boolean);
  const uniq = [...new Set(names)];
  const summary = onPlex ? "Ready to play on your Plex"
    : uniq.length ? `${uniq.slice(0, 2).join(", ")}${uniq.length > 2 ? ` and ${uniq.length - 2} more` : ""}`
    : "Nothing listed in the US right now";
  host.innerHTML = `<div class="section"><h2>Where to watch</h2><div class="rule"></div>
      <span class="cnt">${link
        ? `<a class="wn-jw" href="${esc(link)}" target="_blank" rel="noopener">US · JustWatch ${I.chevR}</a>`
        : "US"}</span></div>
    <button class="wn-toggle" id="wntoggle" aria-expanded="false" aria-controls="wnbody">
      <span class="wn-tico">${onPlex ? PLEX_LOGO : I.ticket}</span>
      <span class="wn-tt"><b>${onPlex ? "On your Plex" : "See where to watch"}</b>
        <i>${esc(summary)}</i></span>
      <span class="wn-chev">${I.chevR}</span>
    </button>
    <div class="watchnow collapsed" id="wnbody">${plexLead}${bodyGroups}</div>`;
  const btn = $("#wntoggle", host), body = $("#wnbody", host);
  btn.onclick = () => {
    const open = body.classList.toggle("collapsed") === false;
    btn.setAttribute("aria-expanded", open);
    btn.classList.toggle("open", open);
    $(".wn-tt b", btn).textContent = open
      ? (onPlex ? "On your Plex" : "Where to watch") : (onPlex ? "On your Plex" : "See where to watch");
    hapticTick();
  };
}


routes.show = async id => {
  const stop = deferSkeleton(`<div class="backdrop"><div class="hero">
      <div class="sk" style="width:136px;aspect-ratio:2/3"></div>
      <div style="flex:1"><div class="sk line-sk" style="max-width:260px;height:26px"></div>
      <div class="sk line-sk" style="max-width:180px;margin-top:12px"></div></div></div></div>${skRows(4)}`);
  const s = await screenData(`/show/${id}`, stop);
  if (!s) return;
  s.seasons = s.seasons.filter(se => se.episodes.length);   // hide empty (unproduced) seasons
  const today = nowStamp().slice(0, 10);
  const watchable = s.seasons.flatMap(se => se.episodes)
    .filter(e => e.season > 0 && e.air_date && e.air_date <= today);
  let watched = watchable.filter(e => e.watched).length;
  const nextEp = watchable.find(e => !e.watched);
  const openSeason = nextEp ? nextEp.season : (s.seasons.at(-1)?.season ?? 1);
  const stars = r => [1, 2, 3, 4, 5].map(i =>
    `<span data-v="${i * 2}" class="${(r || 0) >= i * 2 ? "b" : ""}" role="button" tabindex="0"
      aria-label="Rate ${i} of 5${(r || 0) === i * 2 ? " (tap again to clear)" : ""}">${I.star}</span>`).join("");

  const info = s.info || {};
  const yearsSpan = info.first_air ? info.first_air.slice(0, 4) +
    (info.last_air && info.last_air.slice(0, 4) !== info.first_air.slice(0, 4)
      ? "–" + (s.status === "Returning Series" ? "" : info.last_air.slice(0, 4)) : "") : s.year || "";
  const ended = isEnded(s.status);
  const endYear = info.last_air ? info.last_air.slice(0, 4) : "";
  // progress-bar colour: red if the user stopped watching, purple if a finished series is 100% done
  const pbarCls = s.archived ? "stopped" : (watchable.length > 0 && watched >= watchable.length && ended) ? "done" : "";
  const chips = [
    ended ? `<span class="chip ended">${I.flag} Ended${endYear ? " · " + endYear : ""}</span>` : "",
    info.content_rating && `<span class="chip">${esc(info.content_rating)}</span>`,
    ratingChip(info),
    info.networks?.length && `<span class="chip">${esc(info.networks.join(" · "))}</span>`,
    info.n_episodes && `<span class="chip">${info.n_seasons} season${info.n_seasons > 1 ? "s" : ""} · ${info.n_episodes} eps</span>`,
    info.origin && `<span class="chip">${esc(info.origin)}</span>`,
  ].filter(Boolean).join("");
  navHere(s.title);
  view.innerHTML = `
    <div class="backdrop">${s.backdrop ? `<div class="bg" style="background-image:url('${esc(s.backdrop)}')"></div>` : ""}
      <div class="hero">
        <div class="page-head hero-crumb">${crumb("#/", "Watch Next")}</div>
        <button class="poster-btn" id="artbtn" title="See the artwork">
          <img class="poster" src="${POSTER(s.poster)}" alt="">
          <span class="art-hint">${I.image} Artwork</span></button>
        <div class="hbody"><h1>${esc(s.title)}</h1>
          ${info.tagline ? `<div class="tagline">${esc(info.tagline)}</div>` : ""}
          <div class="chips">${chips}</div>
          <div class="facts">
            ${esc(s.status || "")}${yearsSpan ? " · " + yearsSpan : ""}
            ${esc(s.genres ? " · " + s.genres : "")}${info.created_by?.length ? ` · by ${esc(info.created_by.join(", "))}` : ""}<br>
            <span class="stars" id="stars">${stars(s.rating)}</span>
          </div>
        </div>
        <div class="hextra">
          <div class="showprog">
            <div class="pbar-track big"><div class="pbar-fill ${pbarCls}" style="--p:${watchable.length ? Math.round(100 * watched / watchable.length) : 0}%"></div></div>
            <div class="showprog-lbl"><b id="progline">${watched}</b> / ${watchable.length} watched
              ${watchable.length - watched > 0 ? `<span class="dim">· ${watchable.length - watched} to go</span>` : `<span class="done-tag">${I.check} complete</span>`}</div>
          </div>
          <div class="actions">
            <div class="act-main">
              ${!s.followed ? `<button class="btn pri" id="follow">${I.plus} Add to watchlist</button>`
                : s.archived ? `<button class="btn pri" id="arch">Resume watching</button>`
                : !watched ? `<button class="btn on-wl" id="unwl" aria-label="On your watchlist — tap to remove">${I.check} On your watchlist</button>`
                : `<button class="btn on-wl" id="watchmenu" aria-haspopup="true">Watching <svg class="ico" viewBox="0 0 24 24" fill="none"><path d="m7 10 5 5 5-5" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg></button>`}
              <span id="reqslot" data-req="show:${id}"></span>
            </div>
            <div class="act-row">
              <button class="chip-btn fav-chip" id="favchip" aria-pressed="false">${I.star}<span id="favchiplbl">Favorite</span></button>
              <button class="chip-btn" id="addlist" data-listbtn="show:${id}">${I.listadd}<span>List</span></button>
              <button class="chip-btn" id="shareshow">${I.share}<span>Share</span></button>
              ${ME.is_admin ? `<button class="chip-btn" id="epedit">${I.edit}<span>Episodes</span></button>` : ""}
              ${info.imdb_id ? `<a class="chip-btn imdb" href="https://www.imdb.com/title/${info.imdb_id}/" target="_blank" rel="noopener"><b>IMDb</b></a>` : ""}
              ${s.followed ? `<button class="chip-btn danger" id="unfollow">${I.trash}<span>Remove</span></button>` : ""}
            </div>
          </div>
        </div>
      </div>
    </div>
    <div class="dbody">
    ${info.overview ? `<p class="overview clamp" id="ov">${esc(info.overview)}</p>` : ""}
    <div id="upnext-host"></div>
    <div id="watch-now"></div>
    ${info.cast?.length ? `<div class="section"><h2>Cast</h2><div class="rule"></div></div>${castStrip(info.cast)}` : ""}
    <div id="show-ratings"></div>
    ${s.seasons.length ? `<div class="section"><h2>Episodes</h2><div class="rule"></div>
      <span class="cnt ep-hint">${matchMedia("(hover:hover)").matches ? "right-click" : "press and hold"} an episode to change when you watched it</span></div>` : ""}
    <div class="reveal">
    ${s.seasons.map(se => {
      const eps = se.episodes, w = eps.filter(e => e.watched).length;
      const open = se.season === openSeason;
      const sname = (info.season_names || {})[se.season]
        || (se.season === 0 ? "Specials" : "Season " + se.season);
      return `<div class="season ${open ? "open" : ""} ${w === eps.length && eps.length ? "done" : ""}" data-season="${se.season}" data-total="${eps.length}">
      <header>
        <div class="s-top">${I.chev}
          <h3>${esc(sname)}</h3>
          <span class="prog"><b class="wc">${w}</b>/${eps.length}</span>
          <button class="all${w === eps.length ? " un" : ""}" data-un="${w === eps.length ? 1 : ""}">${w === eps.length ? "unmark all" : "mark all"}</button>
        </div>
        <div class="s-bot"><span class="mini"><i style="--p:${eps.length ? Math.round(100 * w / eps.length) : 0}%"></i></span>
          <span class="seas-state" data-reqs="${se.season}"></span></div>
      </header>
      ${open ? seasonHTML(se, today, id) : ""}
      </div>`;
    }).join("")}</div>
    <div id="show-reviews"></div>
    </div>`;

  // "continue watching" — a swipeable carousel of episodes around your current spot
  function unBadge(e, isNext) { return e.watched ? "Watched" : isNext ? "Continue watching" : "Up next"; }
  function upNextCard(e, isNext) {
    const img = pickImg(e.still, s.info?.season_posters?.[e.season], s.backdrop, s.poster);
    return `<div class="upnext un-slide${e.watched ? " done" : ""}" data-s="${e.season}" data-n="${e.number}">
      <div class="un-still" style="${img ? `background-image:url('${esc(img)}')` : ""}">
        <div class="un-holes"></div><div class="un-holes r"></div><div class="un-scrim"></div>
        <span class="un-badge"><i></i>${unBadge(e, isNext)}</span>
      </div>
      <div class="un-body">
        <div class="un-text">
          <div class="un-sxe">${sxe(e.season, e.number)}${e.air_date ? ` · ${fmtDate(e.air_date)}` : ""}</div>
          <a class="un-title" href="#/show/${id}/e/${e.season}/${e.number}">${esc(e.title || "Episode " + e.number)}</a>
        </div>
        <div class="un-actions">
          <button class="btn ${e.watched ? "" : "pri"} un-toggle">${I.check} ${e.watched ? "Watched" : "Mark watched"}</button>
          <a class="btn" href="#/show/${id}/e/${e.season}/${e.number}">Details</a>
        </div>
      </div></div>`;
  }
  let unWindow = null;
  function nextIndex() { return watchable.findIndex(x => !x.watched); }
  function renderUpNext() {
    const host = $("#upnext-host"); if (!host) return;
    const nx = nextIndex();
    if (watched === 0 || nx < 0) { host.innerHTML = ""; unWindow = null; return; }   // not in progress
    const lo = Math.max(0, nx - 12), hi = Math.min(watchable.length, nx + 13);
    unWindow = { lo, hi };
    host.innerHTML = `<div class="un-carousel">${watchable.slice(lo, hi)
      .map((e, i) => upNextCard(e, lo + i === nx)).join("")}</div>`;
    $$(".un-slide", host).forEach(slide => $(".un-toggle", slide).onclick = () => {
      const season = +slide.dataset.s, number = +slide.dataset.n, e = epIndex.get(`${season}:${number}`);
      const on = !(e && e.watched);
      if (on) { sparks($(".un-toggle", slide));
        episodeDoneToast(id, season, number, e?.title, pickImg(e?.still, s.info?.season_posters?.[season], s.backdrop, s.poster)); }
      toggleEpisode(season, number, on);
      syncUpNext();
    });
    scrollUpNextToNext(host, false);
  }
  function scrollUpNextToNext(host, smooth) {
    const track = $(".un-carousel", host), ne = watchable[nextIndex()]; if (!track || !ne) return;
    const slide = $(`.un-slide[data-s="${ne.season}"][data-n="${ne.number}"]`, track);
    if (slide) track.scrollTo({ left: slide.offsetLeft - track.offsetLeft, behavior: smooth ? "smooth" : "auto" });
  }
  // keep the carousel in sync when episodes are (un)marked from anywhere (list, sheet, itself)
  function syncUpNext() {
    const host = $("#upnext-host"); if (!host) return;
    const nx = nextIndex();
    if (watched === 0 || nx < 0) { host.innerHTML = ""; unWindow = null; return; }
    if (!unWindow || nx < unWindow.lo + 2 || nx > unWindow.hi - 3 || !$(".un-carousel", host)) { renderUpNext(); return; }
    $$(".un-slide", host).forEach(slide => {
      const e = epIndex.get(`${+slide.dataset.s}:${+slide.dataset.n}`); if (!e) return;
      slide.classList.toggle("done", !!e.watched);
      $(".un-badge", slide).innerHTML = `<i></i>${unBadge(e, watchable[nx] === e)}`;
      const t = $(".un-toggle", slide);
      t.className = `btn ${e.watched ? "" : "pri"} un-toggle`;
      t.innerHTML = `${I.check} ${e.watched ? "Watched" : "Mark watched"}`;
    });
    scrollUpNextToNext(host, true);
  }
  function toggleEpisode(season, number, on) {
    const row = view.querySelector(`.ep-row[data-s="${season}"][data-n="${number}"]`);
    if (row) { const d = setRow(row, on); patchTotals(d); patchSeasonHeader(row.closest(".season")); }
    else {
      const e = epIndex.get(`${season}:${number}`);
      if (e && e.watched !== on) { e.watched = on; if (on && !e.watched_at) e.watched_at = nowStamp(); patchTotals(on ? 1 : -1); }
      const box = view.querySelector(`.season[data-season="${season}"]`); if (box) patchSeasonHeader(box);
    }
    delete CACHE["/dashboard"];
    api(`/show/${id}/watch`, { body: { season, number, unwatch: !on } }).catch(() => { if (seg()[0] === "show" && seg()[1] === String(id) && !seg()[2]) routes.show(id); });
  }
  ratingsPanel(id);
  watchNow("show", +id, "watch-now");
  // show-level reviews stay veiled until you're caught up on every aired episode
  reviewsBlock("show", +id, { watched: watchable.length > 0 && watched === watchable.length })
    .then(el => { const c = $("#show-reviews"); if (c) c.appendChild(el); });
  mountRequest($("#reqslot"), "show", +id);
  if ($("#shareshow")) $("#shareshow").onclick = () => share(s.title, `show/${id}`);
  wireFavChip("show", +id);
  if ($("#addlist")) {
    $("#addlist").onclick = () => addToListMenu("show", +id, s.title);
    ensureListSet().then(() => { const b = $("#addlist"); if (b) paintListBtn(b); });
  }

  const seasonsByNum = Object.fromEntries(s.seasons.map(se => [se.season, se]));
  const epIndex = new Map();
  s.seasons.forEach(se => se.episodes.forEach(e => epIndex.set(`${e.season}:${e.number}`, e)));
  const earlierUnwatched = (season, number) => [...epIndex.values()].filter(e =>
    e.season > 0 && !e.watched && e.air_date && e.air_date <= today &&
    (e.season < season || (e.season === season && e.number < number))).length;
  function patchSeasonHeader(box) {
    const rows = $$(".ep-row", box);
    if (!rows.length) return;
    const w = rows.filter(r => r.classList.contains("w")).length;
    const total = +box.dataset.total;
    $(".wc", box).textContent = w;
    $(".mini i", box).style.setProperty("--p", (total ? Math.round(100 * w / total) : 0) + "%");
    box.classList.toggle("done", w === total && total > 0);
    const all = $(".all", box);
    all.dataset.un = w === total ? 1 : "";
    all.textContent = w === total ? "unmark all" : "mark all";
    all.classList.toggle("un", w === total);
  }
  function patchTotals(delta) {
    watched = Math.max(0, watched + delta);
    const pl = $("#progline");
    if (pl) {
      pl.textContent = watched;
      const lbl = pl.parentElement;
      const left = watchable.length - watched;
      const tail = lbl.querySelector(".dim, .done-tag");
      if (tail) tail.outerHTML = left > 0
        ? `<span class="dim">· ${left} to go</span>`
        : `<span class="done-tag">${I.check} complete</span>`;
      const fill = $(".showprog .pbar-fill");
      if (fill) fill.style.setProperty("--p", (watchable.length ? Math.round(100 * watched / watchable.length) : 0) + "%");
    }
  }
  const setRow = (row, on) => {
    const e = epIndex.get(`${+row.dataset.s}:${+row.dataset.n}`);
    if (e) { e.watched = on; if (on && !e.watched_at) e.watched_at = nowStamp(); }
    const ews = $(".ews", row);
    if (ews) ews.textContent = on && e?.watched_at ? "Watched " + fmtDate(e.watched_at.slice(0, 10)) : "";
    if (row.classList.contains("w") === on) return 0;
    row.classList.toggle("w", on);
    return on ? 1 : -1;
  };
  function openEpSheet(row) {
    const season = +row.dataset.s, number = +row.dataset.n;
    const e = epIndex.get(`${season}:${number}`);
    const watched = row.classList.contains("w");
    const s = sheet(`<div class="sh-t">${sxe(season, number)} · ${esc(e?.title || "Episode " + number)}</div>
      <button class="btn" data-a="toggle">${watched ? "Mark unwatched" : "Mark watched"}</button>
      ${watched ? `<label>Watched on</label>
        <input type="date" id="wd" value="${(e?.watched_at || "").slice(0, 10)}" max="${nowStamp().slice(0,10)}">
        <button class="btn pri" data-a="savedate">Save date</button>` : ""}
      <a class="btn" href="#/show/${id}/e/${season}/${number}" data-a="open">Episode details</a>
      <button class="btn ghost" data-a="cancel">Close</button>`, { cls: "editor" });
    s.el.addEventListener("click", async ev => {
      const a = ev.target.closest("[data-a]"); if (!a) return;
      const act = a.dataset.a;
      if (act === "cancel" || act === "open") return s.close();
      if (act === "toggle") {
        const on = !watched;
        setRow(row, on); if (season > 0) patchTotals(on ? 1 : -1);
        patchSeasonHeader(row.closest(".season"));
        if (on) sparks(row.querySelector(".tick"));
        delete CACHE["/dashboard"];
        api(`/show/${id}/watch`, { body: { season, number, unwatch: !on } }).catch(() => { if (seg()[0] === "show" && seg()[1] === String(id) && !seg()[2]) routes.show(id); });
        syncUpNext();
        s.close();
      }
      if (act === "savedate") {
        const d = $("#wd", s.el).value; if (!d) return;
        const iso = d + "T12:00:00";
        if (e) e.watched_at = iso;
        const ews = $(".ews", row); if (ews) ews.textContent = "Watched " + fmtDate(d);
        await api(`/show/${id}/watch`, { body: { season, number, set_date: iso } });
        delete CACHE["/dashboard"];
        toast("Watched date updated"); s.close();
      }
    });
  }
  // long-press (touch) / right-click (desktop) an episode row -> action sheet
  let lpT = null, lpFired = false;
  view.onpointerdown = ev => {
    const row = ev.target.closest(".ep-row");
    if (!row || ev.target.closest(".tick")) return;
    lpFired = false;
    lpT = setTimeout(() => { lpFired = true; if (navigator.vibrate) navigator.vibrate(8); openEpSheet(row); }, 480);
  };
  const cancelLp = () => clearTimeout(lpT);
  view.onpointerup = cancelLp; view.onpointermove = cancelLp; view.onpointercancel = cancelLp;
  view.oncontextmenu = ev => {
    const row = ev.target.closest(".ep-row");
    if (row) { ev.preventDefault(); openEpSheet(row); }
  };
  const markEarlier = (season, number) => {
    let delta = 0;
    // update data for every earlier ep (rendered or not), then patch rendered rows
    epIndex.forEach(e => {
      if (e.season > 0 && !e.watched && e.air_date && e.air_date <= today &&
          (e.season < season || (e.season === season && e.number < number))) {
        e.watched = true; delta++;
      }
    });
    $$(".season", view).forEach(sb => {
      $$(".ep-row", sb).forEach(r => {
        const e = epIndex.get(`${+r.dataset.s}:${+r.dataset.n}`);
        if (e) r.classList.toggle("w", !!e.watched);
      });
      patchSeasonHeader(sb);
    });
    return delta;
  };

  if ($("#ov")) $("#ov").onclick = () => $("#ov").classList.toggle("clamp");
  if ($("#epedit")) $("#epedit").onclick = async () => {
    const maxSeason = Math.max(...s.seasons.map(se => se.season), 1);
    const r = await episodeEditor(id, maxSeason);
    if (r) { delete CACHE["/dashboard"]; routes.show(id); }
  };
  if ($("#artbtn")) $("#artbtn").onclick = () => openGallery("show", id, s.title);
  const libDirty = () => { delete CACHE["/dashboard"]; delete CACHE["/shows"]; delete CACHE["/upcoming"]; };
  if ($("#follow")) $("#follow").onclick = async () => {
    await api(`/show/${id}/follow`, { body: {} }); libDirty(); routes.show(id);
    undoToast(`${s.title} is on your watchlist`, () => { location.hash = "#/shows/watchlist"; }, "See it");
  };
  if ($("#unwl")) $("#unwl").onclick = async () => {
    const at = s.added_at;
    await api(`/show/${id}/follow`, { body: { unfollow: true } }); libDirty(); routes.show(id);
    undoToast(`Off your watchlist`, async () => {
      await api(`/show/${id}/follow`, { body: { added_at: at || undefined } }); libDirty(); routes.show(id); });
  };
  if ($("#watchmenu")) $("#watchmenu").onclick = () => {
    const sh = sheet(`<div class="sh-t">${esc(s.title)}</div>
      <div class="sortopts"><button class="sortopt" data-x="stop"><span>Stop watching<br><small class="hint">Moves it out of Up Next, onto your Stopped shelf</small></span></button></div>`,
      { cls: "editor" });
    sh.el.addEventListener("click", async e => {
      if (!e.target.closest("[data-x=stop]")) return;
      sh.close();
      await api(`/show/${id}/follow`, { body: { archived: true } }); libDirty(); routes.show(id);
      undoToast(`Stopped watching ${s.title}`, async () => {
        await api(`/show/${id}/follow`, { body: { archived: false } }); libDirty(); routes.show(id); });
    });
  };
  if ($("#arch")) $("#arch").onclick = async () => {
    await api(`/show/${id}/follow`, { body: { archived: false } }); libDirty(); routes.show(id); };
  if ($("#unfollow")) $("#unfollow").onclick = async () => {
    if (await ask(`Remove ${esc(s.title)} and all its watch history?`, "Remove", null) !== "primary") return;
    await api(`/show/${id}/follow`, { body: { unfollow: true } }); libDirty();
    if (NAV_DEPTH > 0) history.back(); else location.hash = "#/shows";
  };
  $("#stars").onclick = e => {
    const v = e.target.closest("[data-v]")?.dataset.v;
    if (!v) return;
    if (!s.followed) { toast("Add it to your watchlist first, then rate it"); return; }
    const next = +v === s.rating ? null : +v;           // tap your current rating to clear it
    s.rating = next;
    $("#stars").innerHTML = stars(next);
    api(`/show/${id}/follow`, { body: { rating: next } })
      .then(() => toast(next ? `Rated ${next / 2} of 5` : "Rating cleared")).catch(() => {});
  };
  $("#stars").onkeydown = e => { if ((e.key === "Enter" || e.key === " ") && e.target.dataset.v) { e.preventDefault(); e.target.click(); } };

  view.onclick = async e => {
    if (lpFired) { lpFired = false; e.preventDefault(); return; }   // swallow the click after a long-press
    const box = e.target.closest(".season");
    if (!box) return;
    const season = +box.dataset.season;
    if (e.target.closest(".all")) {
      const un = !!$(".all", box).dataset.un;
      // unmarking throws away every watch date in the season — the server can't undo
      // that, so ask first (marking is cheap to reverse; it doesn't ask)
      if (un && await ask(`Unmark all of ${season ? `Season ${season}` : "Specials"}? The dates you watched them are lost.`,
                          "Unmark all", null) !== "primary") return;
      if (!$(".eps", box)) box.insertAdjacentHTML("beforeend", seasonHTML(seasonsByNum[season], today, id));
      let delta = 0;
      $$(".ep-row", box).forEach(r => { if (!r.classList.contains("future") || un) delta += setRow(r, !un); });
      patchSeasonHeader(box); if (season > 0) patchTotals(delta);
      if (!un) sparks($(".all", box));
      delete CACHE["/dashboard"];
      api(`/show/${id}/season/${season}/watch`, { body: { unwatch: un } }).catch(() => { if (seg()[0] === "show" && seg()[1] === String(id) && !seg()[2]) routes.show(id); });
      syncUpNext();
      return;
    }
    const row = e.target.closest(".ep-row");
    if (row && e.target.closest(".custdel")) {
      if (!confirm(`Delete custom episode ${sxe(season, row.dataset.n)}?`)) return;
      await api(`/show/${id}/episodes/custom/delete`,
        { body: { season, number: +row.dataset.n } });
      const ep = epIndex.get(`${season}:${+row.dataset.n}`);
      if (ep?.watched) patchTotals(-1);
      epIndex.delete(`${season}:${+row.dataset.n}`);
      row.remove(); box.dataset.total = +box.dataset.total - 1;
      patchSeasonHeader(box);
      delete CACHE["/dashboard"];
      return;
    }
    if (row && e.target.closest(".tick")) {
      const on = !row.classList.contains("w");
      const number = +row.dataset.n;
      const tick = e.target.closest(".tick");
      if (on && season > 0) {
        const behind = earlierUnwatched(season, number);
        if (behind > 0) {
          const v = await ask(`You're ahead — ${behind} earlier episode${behind > 1 ? "s aren't" : " isn't"} marked yet.`,
            `Mark all ${behind + 1} up to here`, "Just this episode");
          if (v === "cancel") return;
          if (v === "primary") {
            let delta = markEarlier(season, number) + setRow(row, true);
            patchSeasonHeader(box); patchTotals(delta); sparks(tick);
            delete CACHE["/dashboard"];
            api(`/show/${id}/watch`, { body: { season, number, previous: true } })
              .catch(() => { if (seg()[0] === "show" && seg()[1] === String(id) && !seg()[2]) routes.show(id); });
            syncUpNext();
            return;
          }
        }
      }
      const delta = setRow(row, on);
      if (season > 0) patchTotals(delta);
      patchSeasonHeader(box);
      if (on) {
        sparks(tick);
        const ep = epIndex.get(`${season}:${number}`);
        episodeDoneToast(id, season, number, ep?.title,
          pickImg(ep?.still, s.info?.season_posters?.[season], s.backdrop, s.poster));
      }
      delete CACHE["/dashboard"];
      api(`/show/${id}/watch`, { body: { season, number, unwatch: !on } })
        .catch(() => { if (seg()[0] === "show" && seg()[1] === String(id) && !seg()[2]) routes.show(id); });
      syncUpNext();
      return;
    }
    if (e.target.closest("header") && !e.target.closest(".all")) {
      const willOpen = !box.classList.contains("open");
      if (willOpen && !$(".eps", box)) box.insertAdjacentHTML("beforeend", seasonHTML(seasonsByNum[season], today, id));
      box.classList.toggle("open", willOpen);
    }
  };
  renderUpNext();
};

/* ---------- episode page ---------- */
routes.episode = async (id, season, number) => {
  const stop = deferSkeleton(`<div class="ephero"><div class="sk" style="aspect-ratio:16/8.2;border-radius:0"></div></div>
    <div class="sk line-sk" style="max-width:280px;height:24px"></div>`);
  const e = await screenData(`/show/${id}/episode/${season}/${number}`, stop);
  if (!e) return;
  navHere(`${sxe(e.season, e.number)} · ${e.show_title}`);
  const dur = e.runtime ? `${e.runtime} min · ` : "";
  const x = e.extra || {};
  view.innerHTML = `
    <div class="ephero">${(() => {
      const img = pickImg(e.still, e.season_poster, e.show_backdrop, e.show_poster);
      return img ? `<img class="still" src="${esc(img)}" alt="">` : `<div class="nostill"></div>`;
    })()}</div>
    <div class="epbody reveal">
      ${crumb(`#/show/${id}`, e.show_title)}
      <h1>${esc(e.title || "Episode " + e.number)}</h1>
      <div class="epmeta"><b>${sxe(e.season, e.number)}</b> · ${dur}${e.air_date ? fmtDate(e.air_date) : "TBA"}
        ${(() => { const c = ratingChip({ vote: x.vote || e.rating,
          imdb: e.imdb_rating ? { rating: e.imdb_rating, votes: e.imdb_votes } : null });
          return c ? ` · ${c}` : ""; })()}
        ${e.watched && e.watched_at ? ` · watched ${fmtDate(e.watched_at)}` : ""}</div>
      ${e.overview ? veil(`<p class="overview">${esc(e.overview)}</p>`,
        { watched: e.watched, cls: "sp-overview", label: "Episode spoilers" }) : ""}
      ${x.directors?.length || x.writers?.length ? `<div class="credits">
        ${x.directors?.length ? `<span><b>Directed by</b> ${esc(x.directors.join(", "))}</span>` : ""}
        ${x.writers?.length ? `<span><b>Written by</b> ${esc(x.writers.join(", "))}</span>` : ""}</div>` : ""}
      <div class="ep-actions">
        <button class="bigmark ${e.watched ? "on" : ""}" id="mark">${I.check}
          <span>${e.watched ? "Watched" : "Mark watched"}</span></button>
        <button class="iconbtn lg" id="epshare" title="Share">${I.share}</button>
      </div>
      <div id="ep-reviews"></div>
      ${x.guests?.length ? `<div class="sub-h">Guest stars</div>${castStrip(x.guests)}` : ""}
      <div class="epnav">
        ${e.prev ? `<a class="btn" href="#/show/${id}/e/${e.prev.season}/${e.prev.number}">Previous</a>` : ""}
        <span class="spacer"></span>
        ${e.next ? `<a class="btn" href="#/show/${id}/e/${e.next.season}/${e.next.number}">Next episode</a>` : ""}
      </div>
    </div>`;
  const epKey = (+id) * 1000000 + (+season) * 1000 + (+number);
  reviewsBlock("episode", epKey, { watched: !!e.watched }).then(el => { const c = $("#ep-reviews"); if (c) c.appendChild(el); });
  $("#epshare").onclick = () => share(`${e.show_title} — ${sxe(e.season, e.number)}`, `show/${id}/e/${season}/${number}`);
  $("#mark").onclick = async () => {
    const b = $("#mark");
    const on = !b.classList.contains("on");
    let previous = false;
    if (on && +season > 0 && e.earlier_unwatched > 0) {
      const v = await ask(`You're ahead — ${e.earlier_unwatched} earlier episode${e.earlier_unwatched > 1 ? "s aren't" : " isn't"} marked yet.`,
        `Mark all ${e.earlier_unwatched + 1} up to here`, "Just this episode");
      if (v === "cancel") return;
      previous = v === "primary";
    }
    const paint = w => {
      b.classList.toggle("on", w);
      $("span", b).textContent = w ? "Watched" : "Mark watched";
    };
    paint(on);
    if (on) {
      sparks(b);
      episodeDoneToast(id, season, number, e.title,
        pickImg(e.still, e.season_poster, e.show_backdrop, e.show_poster));
    }
    delete CACHE["/dashboard"];
    api(`/show/${id}/watch`, { body: { season: +season, number: +number, unwatch: !on, previous } })
      .then(() => { e.watched = on; if (previous) e.earlier_unwatched = 0; }, () => paint(!!e.watched));
  };
};

/* ---------- library: every show and film you've put your hand on ----------
   One tab, two sides. Each side has shelves; the Watchlist is the one people live in,
   so it opens there and gets the most help choosing: grouped by when you can actually
   start something, with the size of the commitment, where it streams and who else in
   the house is into it, all on the row. */
const LIB = {
  shows: {
    path: "/shows", noun: ["show", "shows"], def: "watchlist",
    shelves: [["watchlist", "Watchlist"], ["watching", "Watching"], ["caught_up", "Caught up"],
              ["finished", "Finished"], ["stopped", "Stopped"]],
    empty: {
      watchlist: `Shows you add land here until you start them. Find one in <a class="tlink" href="#/search">Discover</a>.`,
      watching: "Nothing in progress — start something from your watchlist.",
      caught_up: "No shows waiting on new episodes.",
      finished: "No finished series yet.",
      stopped: "Nothing you’ve stopped watching.",
    },
  },
  movies: {
    path: "/movies", noun: ["film", "films"], def: "watchlist",
    shelves: [["watchlist", "Watchlist"], ["watched", "Watched"]],
    empty: {
      watched: `No films logged yet. Find one in <a class="tlink" href="#/search">Discover</a>.`,
      watchlist: `Films you want to see land here. Find one in <a class="tlink" href="#/search">Discover</a>.`,
    },
  },
};
// sorts offered per shelf — "My rating" means nothing on a list of things you haven't seen
const LIB_SORTS = {
  "shows.watchlist": [["added", "Recently added"], ["short", "Shortest first"], ["house", "Household picks"], ["imdb", "Highest rated"], ["title", "Title A–Z"]],
  "shows.watching": [["recent", "Recently watched"], ["short", "Least left"], ["title", "Title A–Z"]],
  "movies.watchlist": [["added", "Recently added"], ["short", "Shortest first"], ["house", "Household picks"], ["imdb", "Highest rated"], ["year", "Newest"], ["title", "Title A–Z"]],
  other: [["recent", "Recent"], ["title", "Title A–Z"], ["year", "Year"], ["rating", "My rating"]],
};
const libSorts = (kind, shelf) => LIB_SORTS[`${kind}.${shelf}`] || LIB_SORTS.other;
const libPref = (k, d) => { try { return localStorage.getItem("mq.lib." + k) || d; } catch { return d; } };
const libSave = (k, v) => { try { localStorage.setItem("mq.lib." + k, v); } catch { /* private mode */ } };
const libView = (kind, shelf) => libPref(`view.${kind}.${shelf}`,
  shelf === "watchlist" || shelf === "watching" ? "list" : "grid");
let LIBQ = "";                               // the filter box survives switching shelves
const libFind = (d, id) => {
  for (const k of Object.keys(d)) {
    const i = (d[k] || []).findIndex(x => x.id === +id);
    if (i > -1) return [k, i];
  }
  return [null, -1];
};
const minsOf = it => it.left_min != null ? it.left_min : it.runtime || 0;
function libSort(arr, by) {
  const a = arr.slice();
  const t = x => stripArticle(x.title);
  if (by === "title") a.sort((x, y) => t(x).localeCompare(t(y)));
  else if (by === "year") a.sort((x, y) => (y.year || 0) - (x.year || 0));
  else if (by === "rating") a.sort((x, y) => (y.rating || 0) - (x.rating || 0));
  else if (by === "imdb") a.sort((x, y) => (y.imdb || y.vote || 0) - (x.imdb || x.vote || 0));
  else if (by === "house") a.sort((x, y) => (y.household || []).length - (x.household || []).length);
  else if (by === "short") a.sort((x, y) => (minsOf(x) || 1e9) - (minsOf(y) || 1e9));
  return a;                                  // "added" / "recent" is the server's order
}
const hrs = m => !m ? "" : m < 60 ? `${Math.round(m)} min` : m < 600 ? `~${(m / 60).toFixed(m < 180 ? 1 : 0).replace(/\.0$/, "")} hrs` : `~${Math.round(m / 60)} hrs`;
const hm = m => !m ? "" : m < 60 ? `${m}m` : `${Math.floor(m / 60)}h${m % 60 ? ` ${m % 60}m` : ""}`;
const shortDay = d => {
  const diff = Math.round((new Date(d + "T00:00") - new Date(nowStamp().slice(0, 10) + "T00:00")) / 864e5);
  return diff <= 0 ? "today" : diff === 1 ? "tomorrow"
    : diff < 7 ? new Date(d + "T00:00").toLocaleDateString(undefined, { weekday: "short" })
    : fmtDate(d).replace(/, \d{4}$/, "");
};
/* where a watchlist title sits: can you start it tonight, is it still airing, or not out */
function libGroupOf(kind, it) {
  if (kind === "movies") return it.release_date && it.release_date > nowStamp().slice(0, 10) ? "soon" : "out";
  if (!it.aired) return "soon";
  return it.next_air ? "airing" : "binge";
}
const LIB_GROUPS = {
  shows: [["binge", "Ready to binge"], ["airing", "Airing now"], ["soon", "Coming soon"]],
  movies: [["out", "Out now"], ["soon", "Coming soon"]],
};
/* "Mia finished it · ★9", "On Mia & Jo’s watchlists too" — the household on one line */
function houseLine(kind, it) {
  const hh = it.household || [];
  if (!hh.length) return "";
  const names = ps => ps.length === 1 ? ps[0].name : ps.length === 2 ? `${ps[0].name} & ${ps[1].name}`
    : `${ps[0].name} +${ps.length - 1}`;
  const star = p => p.rating ? ` · ${I.star}${num(p.rating)}` : "";
  let want, done, on = [];
  if (kind === "movies") {
    want = hh.filter(p => p.state === "watchlist"); done = hh.filter(p => p.state === "watched");
  } else {
    want = hh.filter(p => !p.watched && !p.stopped);
    done = hh.filter(p => p.watched && it.aired && p.watched >= it.aired);
    on = hh.filter(p => p.watched && !(it.aired && p.watched >= it.aired) && !p.stopped && p.last_ep);
  }
  const bits = [];
  if (done.length) bits.push(done.length === 1
    ? `<b>${esc(done[0].name)}</b> ${kind === "movies" ? "watched" : "finished"} it${star(done[0])}`
    : `<b>${esc(names(done))}</b> ${kind === "movies" ? "watched" : "finished"} it`);
  if (on.length && bits.length < 2) {
    const [s, n] = on[0].last_ep.split(":");
    bits.push(`<b>${esc(on[0].name)}</b> is on ${sxe(s, n)}`);
  }
  if (want.length && bits.length < 2) bits.push(want.length === 1 && !bits.length
    ? `On <b>${esc(want[0].name)}</b>’s watchlist too` : `<b>${esc(names(want))}</b> want${want.length === 1 ? "s" : ""} it too`);
  const faces = [...done, ...on, ...want].slice(0, 3);
  return `<span class="lr-h"><span class="lr-faces">${faces.map(p =>
    avatarHTML({ display_name: p.name, avatar: p.avatar }, "xs")).join("")}</span><span>${bits.join(" · ")}</span></span>`;
}
const housePips = it => (it.household || []).length ? `<span class="lt-faces">${it.household.slice(0, 2).map(p =>
  avatarHTML({ display_name: p.name, avatar: p.avatar }, "xs")).join("")}</span>` : "";
function provHTML(it, kind) {
  const net = kind === "shows" && it.network;
  if (it.prov) return `<span class="lr-prov">${it.prov.logo ? `<img src="${esc(it.prov.logo)}" alt="" loading="lazy">` : ""}${esc(it.prov.name)}</span>`;
  return net ? `<span class="lr-prov dim">${esc(net)}</span>` : "";
}
const scoreHTML = it => it.imdb ? `<span class="lr-score">${SRC_LOGO.IMDb}${(+it.imdb).toFixed(1)}</span>`
  : it.vote ? `<span class="lr-score tm">${I.star}${it.vote}</span>` : "";
function libMeta(kind, it, shelf) {
  if (kind === "movies") return [hm(it.runtime), it.year, it.cert].filter(Boolean).map(esc).join(" · ");
  const ep = it.next_ep;
  if (shelf === "watching")
    return ep ? `<b class="amb">${sxe(ep.season, ep.number)}</b> next · ${it.remaining} left${it.left_min ? ` · <b>${hrs(it.left_min)}</b>` : ""}`
      : `${it.watched} / ${it.aired}`;
  if (!it.aired) return it.n_episodes ? `${it.n_episodes} episodes announced` : esc(it.network || "Not out yet");
  return [it.seasons ? `${it.seasons} season${it.seasons === 1 ? "" : "s"}` : "",
          `${it.aired} ep${it.aired === 1 ? "" : "s"}`,
          it.total_min ? `<b>${hrs(it.total_min)}</b>` : ""].filter(Boolean).join(" · ");
}
function libWhen(kind, it) {
  if (kind === "movies") return it.release_date && it.release_date > nowStamp().slice(0, 10)
    ? `<span class="lr-when">Out ${shortDay(it.release_date)}</span>` : "";
  if (!it.aired && it.next_air) return `<span class="lr-when">Premieres ${shortDay(it.next_air)}</span>`;
  if (it.next_air) return `<span class="lr-when">New ep ${shortDay(it.next_air)}</span>`;
  return "";
}
/* the big right-hand action: start / next episode / seen it — never on top of the art */
function libGo(kind, it, shelf) {
  if (kind === "movies") return shelf === "watchlist"
    ? `<button class="lr-go" data-a="watched" aria-label="Mark ${esc(it.title)} watched">${I.check}<small>Seen it</small></button>` : "";
  const ep = it.next_ep;
  if (ep && (shelf === "watchlist" || shelf === "watching"))
    return `<button class="lr-go" data-a="punch" data-s="${ep.season}" data-n="${ep.number}"
      aria-label="Mark ${esc(it.title)} ${sxe(ep.season, ep.number)} watched">${I.check}<small>S${ep.season} E${ep.number}</small></button>`;
  if (!it.aired && it.next_air)
    return `<span class="lr-go soon" aria-hidden="true">${I.bell}<small>${esc(shortDay(it.next_air))}</small></span>`;
  return "";
}
function libRow(kind, it, shelf) {
  const type = kind === "shows" ? "show" : "movie";
  const pct = it.aired ? Math.round(100 * Math.min(it.watched, it.aired) / it.aired) : 0;
  return `<div class="lrow-wrap" data-id="${it.id}">
    <button class="lr-del" data-a="remove" tabindex="-1" aria-hidden="true">${I.trash}<span>Remove</span></button>
    <div class="lrow${it.stale ? " paused" : ""}">
      <a class="lr-art" href="#/${type}/${it.id}" aria-hidden="true" tabindex="-1"><img loading="lazy" src="${POSTER(it.poster)}" alt="">
        <span data-listmark="${type}:${it.id}">${listMark(type, it.id)}</span></a>
      <a class="lr-body" href="#/${type}/${it.id}">
        <span class="lr-t">${esc(it.title)}${it.stale ? `<i class="lr-tag">Paused</i>` : ""}</span>
        <span class="lr-m">${libMeta(kind, it, shelf)}</span>
        ${shelf === "watching" && it.aired ? `<span class="lr-bar"><i style="width:${pct}%"></i></span>` : ""}
        ${libWhen(kind, it) || provHTML(it, kind) || scoreHTML(it) ? `<span class="lr-p">${libWhen(kind, it)}${provHTML(it, kind)}${scoreHTML(it)}</span>` : ""}
        ${houseLine(kind, it)}
      </a>
      ${libGo(kind, it, shelf)}
    </div></div>`;
}
function libTile(kind, it, shelf) {
  const type = kind === "shows" ? "show" : "movie";
  const sub = kind === "movies"
    ? (shelf === "watched" && it.watched_at ? fmtDate(it.watched_at.slice(0, 10)) : [it.prov && it.prov.name, hm(it.runtime) || it.year].filter(Boolean).join(" · "))
    : shelf === "watchlist" ? [it.prov ? it.prov.name : it.network, hrs(it.total_min)].filter(Boolean).join(" · ")
    : shelf === "caught_up" ? (it.next_air ? `New ep ${shortDay(it.next_air)}` : "Up to date")
    : shelf === "finished" ? `${it.watched} episode${it.watched === 1 ? "" : "s"}`
    : it.next_ep ? `${sxe(it.next_ep.season, it.next_ep.number)} · ${it.remaining} left` : `${it.watched} / ${it.aired}`;
  const bar = kind === "shows" && (shelf === "watching" || shelf === "stopped") && it.aired;
  const pct = it.aired ? Math.round(100 * Math.min(it.watched, it.aired) / it.aired) : 0;
  return `<div class="pcard lt" data-id="${it.id}">
    <div class="pshot"><a href="#/${type}/${it.id}" aria-label="${esc(it.title)}"><img class="poster" loading="lazy" src="${POSTER(it.poster)}" alt=""></a>
      ${it.rating ? `<span class="badge">${+it.rating}/10</span>` : ""}
      <span data-listmark="${type}:${it.id}">${listMark(type, it.id)}</span>
      ${housePips(it)}
      ${bar ? `<span class="lib-prog ${shelf === "stopped" ? "stopped" : ""}" style="--p:${pct}%"></span>` : ""}
    </div>
    <a class="t" href="#/${type}/${it.id}">${esc(it.title)}</a><div class="y">${esc(sub)}</div>
  </div>`;
}
const libCountsHTML = (kind, d, shelf) => LIB[kind].shelves
  .filter(([k]) => k === shelf || k === LIB[kind].def || k === "watching" || k === "watched" || (d[k] || []).length)
  .map(([k, lab]) => `<button data-t="${k}" class="${k === shelf ? "on" : ""}" role="tab"
     aria-selected="${k === shelf}">${lab} · ${(d[k] || []).length}</button>`).join("");
function libBodyHTML(kind, d, shelf, animate) {
  const all = d[shelf] || [];
  if (!all.length) return `<div class="empty">${LIB[kind].empty[shelf]}</div>`;
  const q = LIBQ.trim().toLowerCase();
  const sortBy = libPref(`sort.${kind}.${shelf}`, libSorts(kind, shelf)[0][0]);
  const arr = libSort(q ? all.filter(x => (x.title || "").toLowerCase().includes(q)) : all, sortBy);
  if (!arr.length) return `<div class="empty">Nothing on this shelf matches “${esc(LIBQ.trim())}”.</div>`;
  const lay = libView(kind, shelf), rv = animate ? "reveal" : "";
  const block = items => lay === "list"
    ? `<div class="lrows ${rv}">${items.map(x => libRow(kind, x, shelf)).join("")}</div>`
    : `<div class="pgrid ${rv}">${items.map(x => libTile(kind, x, shelf)).join("")}</div>`;
  if (shelf !== "watchlist") return block(arr);
  const groups = LIB_GROUPS[kind].map(([g, label]) => ({ g, label, items: arr.filter(x => libGroupOf(kind, x) === g) }))
    .filter(x => x.items.length);
  if (groups.length < 2 && groups[0] && groups[0].g !== "soon") return block(arr);
  return groups.map(({ g, label, items }) => {
    const total = g !== "soon" ? items.reduce((n, x) => n + (kind === "movies" ? x.runtime || 0 : x.total_min || 0), 0) : 0;
    return `<div class="lgroup${g === "soon" ? " soon" : ""}"><h3><b>${label}</b><span>${items.length}</span>${total >= 60 ? `<em>${hrs(total).replace("~", "")} in all</em>` : ""}</h3>
      ${block(items)}</div>`;
  }).join("");
}
function renderLibrary(kind, d, shelf, animate = true) {
  navHere(kind === "shows" ? "Shows" : "Movies");
  const all = d[shelf] || [];
  const sorts = libSorts(kind, shelf);
  const sortBy = libPref(`sort.${kind}.${shelf}`, sorts[0][0]);
  const lay = libView(kind, shelf);
  const canPick = shelf === "watchlist" && all.filter(x => libGroupOf(kind, x) !== "soon").length >= 3;
  view.innerHTML = `
    ${libHeadHTML(kind)}
    <div class="tabs scroll" role="tablist">${libCountsHTML(kind, d, shelf)}</div>
    ${all.length ? `<div class="lib-tools">
      ${all.length > 6 ? `<label class="lib-filter"><svg viewBox="0 0 24 24"><circle cx="10.6" cy="10.6" r="6.1" fill="none" stroke="currentColor" stroke-width="1.9"/><path d="m15.4 15.4 5.2 5.2" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"/></svg>
        <input id="libq" type="search" placeholder="Filter" aria-label="Filter your ${LIB[kind].noun[1]}" value="${esc(LIBQ)}" autocomplete="off" enterkeyhint="search"></label>` : `<span class="lib-sp"></span>`}
      <select id="libsort" aria-label="Sort">${sorts.map(([v, l]) =>
        `<option value="${v}" ${sortBy === v ? "selected" : ""}>${l}</option>`).join("")}</select>
      <div class="vt" role="group" aria-label="Layout">
        <button data-v="list" class="${lay === "list" ? "on" : ""}" aria-label="List" aria-pressed="${lay === "list"}"><svg viewBox="0 0 24 24"><path d="M9 6.5h11M9 12h11M9 17.5h11" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="4.6" cy="6.5" r="1.4" fill="currentColor"/><circle cx="4.6" cy="12" r="1.4" fill="currentColor"/><circle cx="4.6" cy="17.5" r="1.4" fill="currentColor"/></svg></button>
        <button data-v="grid" class="${lay === "grid" ? "on" : ""}" aria-label="Grid" aria-pressed="${lay === "grid"}"><svg viewBox="0 0 24 24"><rect x="4" y="4" width="6.5" height="6.5" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.9"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.9"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.9"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.9"/></svg></button>
      </div>
    </div>` : ""}
    ${canPick ? `<button class="lib-pick" id="libpick">${DICE_ICO}<span><b>Can’t decide?</b> Deal three from your watchlist</span>${I.chevS}</button>` : ""}
    <div id="libgrid">${libBodyHTML(kind, d, shelf, animate)}</div>`;
  const grid = $("#libgrid");
  const regrid = () => { grid.innerHTML = libBodyHTML(kind, d, shelf, false); paintListMarks(grid); libFillProviders(kind, d, grid); };
  wireLibHead(kind);
  $$(".tabs button").forEach(b => b.onclick = () => {
    libSave(kind + ".shelf", b.dataset.t);
    history.replaceState(history.state, "", `#/${kind}/${b.dataset.t}`);
    renderLibrary(kind, d, b.dataset.t);
  });
  if ($("#libq")) $("#libq").oninput = e => { LIBQ = e.target.value; regrid(); };
  if ($("#libsort")) $("#libsort").onchange = e => { libSave(`sort.${kind}.${shelf}`, e.target.value); regrid(); };
  $$(".vt button").forEach(b => b.onclick = () => {
    libSave(`view.${kind}.${shelf}`, b.dataset.v);
    $$(".vt button").forEach(x => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); });
    regrid();
  });
  if ($("#libpick")) $("#libpick").onclick = () => libDeal(kind, d);
  ensureListSet().then(() => paintListMarks(grid));
  libFillProviders(kind, d, grid);
  const act = (b, id) => (kind === "shows" ? libShowAction : libMovieAction)(d, shelf, id, b);
  grid.onclick = e => {
    const b = e.target.closest("[data-a]");
    if (!b || b.tagName !== "BUTTON") return;
    e.preventDefault();
    act(b, +b.closest("[data-id]").dataset.id);
  };
  libGestures(grid, id => libSheet(kind, d, shelf, id, act), (id, el) => act(el, id));
}
/* swipe a row left to reveal Remove; long-press (or right-click) anything for the sheet */
function libGestures(grid, onHold, onAct) {
  let lp = null, sx = 0, sy = 0, row = null, dx = 0, swiping = false, held = false;
  const reset = (r, keepOpen) => { if (!r) return; r.style.transition = ""; r.style.transform = keepOpen ? "translateX(-96px)" : ""; r.closest(".lrow-wrap").classList.toggle("open", !!keepOpen); };
  grid.onpointerdown = e => {
    const card = e.target.closest("[data-id]");
    if (!card || e.target.closest("button")) return;
    held = false;
    clearTimeout(lp);
    if (e.pointerType !== "mouse") lp = setTimeout(() => { held = true; if (navigator.vibrate) navigator.vibrate(8); onHold(+card.dataset.id); }, 480);
    $$(".lrow-wrap.open", grid).forEach(w => { if (!w.contains(e.target)) reset($(".lrow", w)); });
    row = e.pointerType === "touch" ? e.target.closest(".lrow") : null;
    sx = e.clientX; sy = e.clientY; dx = 0; swiping = false;
  };
  grid.onpointermove = e => {
    if (Math.abs(e.clientX - sx) > 8 || Math.abs(e.clientY - sy) > 8) clearTimeout(lp);
    if (!row) return;
    const mx = e.clientX - sx, my = e.clientY - sy;
    if (!swiping && Math.abs(mx) > 12 && Math.abs(mx) > Math.abs(my) * 1.4) swiping = true;
    if (!swiping) return;
    dx = Math.min(0, mx + (row.closest(".lrow-wrap").classList.contains("open") ? -96 : 0));
    row.style.transition = "none";
    row.style.transform = `translateX(${Math.max(dx, -150)}px)`;
  };
  const up = () => {
    clearTimeout(lp);
    if (row && swiping) {
      const w = row.closest(".lrow-wrap");
      if (dx < -140) { reset(row); onAct(+w.dataset.id, $(".lr-del", w)); }
      else reset(row, dx < -48);
    }
    row = null;
  };
  grid.onpointerup = up; grid.onpointercancel = up;
  grid.addEventListener("click", e => { if (held || swiping) { e.preventDefault(); e.stopPropagation(); held = false; swiping = false; } }, true);
  grid.oncontextmenu = e => {
    const card = e.target.closest("[data-id]");
    if (!card) return;
    e.preventDefault();
    if (held) return;                 // touch long-press already opened it
    clearTimeout(lp);
    onHold(+card.dataset.id);
  };
}
function libSheet(kind, d, shelf, id, act) {
  const [k, i] = libFind(d, id);
  if (i < 0) return;
  const it = d[k][i], type = kind === "shows" ? "show" : "movie";
  const ep = it.next_ep;
  const rows = [];
  if (kind === "shows" && ep && (k === "watchlist" || k === "watching"))
    rows.push(`<button class="sortopt" data-x="punch"><span>Mark ${sxe(ep.season, ep.number)} watched</span>${I.check}</button>`);
  if (kind === "movies" && k === "watchlist")
    rows.push(`<button class="sortopt" data-x="watched"><span>Mark watched</span>${I.check}</button>`);
  rows.push(`<button class="sortopt" data-x="list"><span>Add to a list</span>${I.listadd}</button>`);
  rows.push(`<button class="sortopt" data-x="open"><span>Open ${kind === "shows" ? "show" : "film"}</span>${I.chevS}</button>`);
  if (kind === "movies" || k === "watchlist")
    rows.push(`<button class="sortopt danger" data-x="remove"><span>${kind === "movies" ? "Remove from Library" : "Remove from watchlist"}</span>${I.trash}</button>`);
  const s = sheet(`<div class="lsh-head"><img src="${POSTER(it.poster)}" alt=""><div><div class="sh-t">${esc(it.title)}</div>
      <div class="hint">${libMeta(kind, it, k)}</div></div></div><div class="sortopts">${rows.join("")}</div>`, { cls: "editor" });
  s.el.addEventListener("click", e => {
    const o = e.target.closest("[data-x]"); if (!o) return;
    s.close();
    const x = o.dataset.x;
    if (x === "open") location.hash = `#/${type}/${id}`;
    else if (x === "list") addToListMenu(type, id, it.title);
    else {
      const fake = document.createElement("button");
      fake.dataset.a = x;
      if (ep) { fake.dataset.s = ep.season; fake.dataset.n = ep.number; }
      act(fake, id);
    }
  });
}
/* "Can't decide?" — three, not thirty: dealt from what you could start tonight */
function libDeal(kind, d) {
  const pool = (d.watchlist || []).filter(x => libGroupOf(kind, x) !== "soon");
  const deal = () => pool.map(it => [Math.random(), it]).sort((a, b) => a[0] - b[0]).slice(0, 3).map(([, it]) => it);
  const type = kind === "shows" ? "show" : "movie";
  const s = sheet(`<div class="sh-t">Tonight, maybe…</div><div class="deal"></div>
    <button class="btn" id="redeal">${DICE_ICO} Deal again</button>`, { cls: "editor dealsheet" });
  const paint = () => {
    $(".deal", s.el).innerHTML = deal().map((it, n) => `
      <a class="dcard" href="#/${type}/${it.id}" style="--i:${n}">
        <img src="${POSTER(it.poster)}" alt="">
        <span class="dc-t">${esc(it.title)}</span>
        <span class="dc-m">${kind === "shows" ? hrs(it.total_min) || `${it.aired} eps` : hm(it.runtime) || it.year || ""}</span>
        ${it.prov ? `<span class="dc-m">${esc(it.prov.name)}</span>` : ""}
      </a>`).join("");
  };
  paint();
  $("#redeal", s.el).onclick = () => { hapticTick(); paint(); };
  s.el.addEventListener("click", e => { if (e.target.closest(".dcard")) s.close(); });
}
/* streaming info is cached weekly server-side; rows that missed the cache ask for it as
   they scroll into view, four at a time, and patch themselves in place */
let _provQ = [], _provBusy = 0, _provObs = null;
function libFillProviders(kind, d, root) {
  const type = kind === "shows" ? "show" : "movie";
  if (_provObs) _provObs.disconnect();
  _provQ = [];
  _provObs = new IntersectionObserver(entries => entries.forEach(en => {
    if (!en.isIntersecting) return;
    _provObs.unobserve(en.target);
    _provQ.push(+en.target.dataset.id);
    pump();
  }), { rootMargin: "200px" });
  const need = new Set([].concat(...Object.values(d).filter(Array.isArray)).filter(x => !x.prov_known).map(x => x.id));
  $$("[data-id]", root).forEach(el => { if (need.has(+el.dataset.id)) _provObs.observe(el); });
  const pump = () => {
    while (_provBusy < 4 && _provQ.length) {
      const id = _provQ.shift();
      _provBusy++;
      api(`/watch_providers/${type}/${id}`).then(p => {
        const fl = (p && p.flatrate) || [];
        for (const arr of Object.values(d)) if (Array.isArray(arr)) arr.forEach(x => {
          if (x.id === id) { x.prov = fl[0] ? { name: fl[0].name, logo: fl[0].logo } : null; x.prov_known = true; }
        });
        const [k, i] = libFind(d, id);
        const el = root.isConnected && $(`[data-id="${id}"]`, root);
        if (el && i > -1) {
          const it = d[k][i], p2 = $(".lr-p", el), y = $(".y", el);
          if (p2) p2.innerHTML = libWhen(kind, it) + provHTML(it, kind) + scoreHTML(it);
          else if ($(".lr-body", el) && it.prov) $(".lr-m", el).insertAdjacentHTML("afterend", `<span class="lr-p">${provHTML(it, kind)}${scoreHTML(it)}</span>`);
          if (y && it.prov && /watchlist/.test(k) && !y.textContent.includes(it.prov.name))
            y.textContent = [it.prov.name, kind === "shows" ? hrs(it.total_min) : hm(it.runtime) || it.year].filter(Boolean).join(" · ");
        }
      }).catch(() => {}).finally(() => { _provBusy--; pump(); });
    }
  };
}
/* the Library header: Shows | Movies | Reading — one place for everything you track.
   Switching sides is a replace, not a new history entry, so Back still leaves Library */
function libHeadHTML(kind) {
  const f = (ME && ME.features) || {};
  const seg = (k, label) => `<button data-k="${k}" class="${kind === k ? "on" : ""}" role="tab" aria-selected="${kind === k}">${label}</button>`;
  return `<div class="lib-head"><h1>Library</h1>
    <div class="libswitch" role="tablist" aria-label="Library">
      ${seg("shows", "Shows")}${seg("movies", "Movies")}${f.books || f.manga ? seg("reading", READ_LABEL()) : ""}${f.games ? seg("games", "Games") : ""}
    </div></div>`;
}
function wireLibHead(kind) {
  $$(".libswitch button", view).forEach(b => b.onclick = () => {
    if (b.dataset.k === kind) return;
    libSave("kind", b.dataset.k);
    history.replaceState(history.state, "", `#/${b.dataset.k}`);
    routes[b.dataset.k]();
  });
}
const READ_LABEL = () => { const f = (ME && ME.features) || {};
  return f.books && f.manga ? "Reading" : f.books ? "Books" : "Manga"; };
const DICE_ICO = `<svg class="ico" viewBox="0 0 24 24" fill="none"><rect x="3.5" y="3.5" width="17" height="17" rx="4" stroke="currentColor" stroke-width="1.8"/><circle cx="8.5" cy="8.5" r="1.4" fill="currentColor"/><circle cx="15.5" cy="15.5" r="1.4" fill="currentColor"/><circle cx="12" cy="12" r="1.4" fill="currentColor"/><circle cx="15.5" cy="8.5" r="1.4" fill="currentColor"/><circle cx="8.5" cy="15.5" r="1.4" fill="currentColor"/></svg>`;
/* re-shelve locally, then draw — the server agrees a moment later */
function libRedraw(kind, d, shelf) {
  if (seg()[0] === kind) renderLibrary(kind, d, shelf, false);
}
/* a write failed: reload from the server, unless another screen is up by now */
function libResync(kind, shelf) {
  if (seg()[0] === kind) routes[kind](shelf);
}
function libMovieAction(d, shelf, id, b) {
  const [k, i] = libFind(d, id);
  if (i < 0) return;
  const [m] = d[k].splice(i, 1);
  delete CACHE["/upcoming"]; delete CACHE["/dashboard"];
  if (b.dataset.a === "watched") {
    if (b.isConnected) sparks(b);
    m.state = "watched"; m.watched_at = nowStamp(); d.watched.unshift(m);
    api(`/movie/${id}/state`, { body: { state: "watched" } }).catch(() => libResync("movies", shelf));
    undoToast(`${m.title} — watched`, () => {
      d.watched.splice(d.watched.indexOf(m), 1); m.state = "watchlist"; m.watched_at = null;
      d[k].splice(i, 0, m); libRedraw("movies", d, shelf);
      api(`/movie/${id}/state`, { body: { state: "watchlist" } }).catch(() => libResync("movies", shelf));
    });
  } else {
    // removing drops the rating and watch date with it, so the undo puts them back
    api(`/movie/${id}/state`, { body: { state: "none" } }).catch(() => libResync("movies", shelf));
    undoToast(`Removed ${m.title}`, () => {
      d[k].splice(i, 0, m); libRedraw("movies", d, shelf);
      api(`/movie/${id}/state`, { body: { state: m.state || k, watched_at: m.watched_at || undefined,
        rating: m.rating || undefined, added_at: m.added_at || undefined } }).catch(() => libResync("movies", shelf));
    });
  }
  libRedraw("movies", d, shelf);
}
async function libShowAction(d, shelf, id, b) {
  const [k, i] = libFind(d, id);
  if (i < 0) return;
  const s = d[k][i];
  delete CACHE["/dashboard"]; delete CACHE["/upcoming"];
  if (b.dataset.a === "remove") {
    d[k].splice(i, 1);
    libRedraw("shows", d, shelf);
    api(`/show/${id}/follow`, { body: { unfollow: true } }).catch(() => libResync("shows", shelf));
    undoToast(`Removed ${s.title}`, () => {
      d[k].splice(i, 0, s); libRedraw("shows", d, shelf);
      api(`/show/${id}/follow`, { body: { added_at: s.added_at || undefined } }).catch(() => libResync("shows", shelf));
    });
    return;
  }
  const mS = +b.dataset.s, mN = +b.dataset.n;
  if (b.isConnected) { b.disabled = true; b.classList.add("done"); sparks(b); }
  episodeDoneToast(id, mS, mN, s.next_ep?.title || "", pickImg(s.next_ep?.still, s.poster));
  try {
    const r = await api(`/show/${id}/watch`, { body: { season: mS, number: mN } });
    const ns = { ...s, ...r.show, stale: false,
      left_min: Math.max(0, (s.left_min || 0) - (s.avg_runtime || 0)) };
    // the row may have moved shelf, or been removed, while the watch was saving
    const [now, at] = libFind(d, id);
    if (at < 0) return;
    d[now].splice(at, 1);
    const dest = ns.next_ep ? "watching"
      : isEnded(ns.status) || (ns.status || "").toLowerCase() === "cancelled" ? "finished" : "caught_up";
    d[dest].unshift(ns);
    if (now === "watchlist" && dest === "watching") setTimeout(() => toast(`Started ${s.title} — it’s in Up Next`), 900);
    libRedraw("shows", d, shelf);
  } catch { if (b.isConnected) { b.disabled = false; b.classList.remove("done"); } }
}
// a toast with one action on it — for anything destructive done in a single tap
function undoToast(msg, undo, label = "Undo") {
  const t = $("#toast");
  t.innerHTML = `<span>${esc(msg)}</span><button class="toast-act">${esc(label)}</button>`;
  t.classList.add("show", "has-act");
  clearTimeout(t._h);
  const hide = () => { t.classList.remove("show"); setTimeout(() => t.classList.remove("has-act"), 250); };
  t._h = setTimeout(hide, 5000);
  $(".toast-act", t).onclick = () => { clearTimeout(t._h); hide(); undo(); };
}
function libRoute(kind, shelf) {
  const L = LIB[kind];
  if (!L.shelves.some(([k]) => k === shelf)) shelf = libPref(kind + ".shelf", L.def);
  if (!L.shelves.some(([k]) => k === shelf)) shelf = L.def;
  libSave("kind", kind);
  const c = cached(L.path);
  if (c.stale) renderLibrary(kind, c.stale, shelf);
  else view.innerHTML = `<div class="lib-head"><h1>Library</h1></div>
    <div class="lrows">${Array.from({ length: 6 }, () => `<div class="sk lrow-sk"></div>`).join("")}</div>`;
  c.refresh(() => seg()[0] === kind, d => renderLibrary(kind, d, seg()[1] || shelf, !c.stale), errorScreen);
}
routes.shows = shelf => libRoute("shows", shelf);
routes.movies = shelf => libRoute("movies", shelf);
routes.library = () => {
  const f = (ME && ME.features) || {};
  const pref = libPref("kind", "shows");
  const kind = pref === "movies" ? "movies" : pref === "reading" && (f.books || f.manga) ? "reading"
    : pref === "games" && f.games ? "games" : "shows";
  history.replaceState(history.state, "", `#/${kind}`);
  routes[kind]();
};

/* ---------- reading (books + manga/manhwa/manhua) — per-user opt-in ---------- */
const BOOK_ICO = `<svg viewBox="0 0 24 24"><path d="M4 5.5C6.7 4.6 9.6 4.9 12 6.6c2.4-1.7 5.3-2 8-1.1v12.9c-2.7-.9-5.6-.6-8 1.1-2.4-1.7-5.3-2-8-1.1z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><path d="M12 6.6v12.9" stroke="currentColor" stroke-width="1.9"/></svg>`;
// Reading lives in Library (Shows | Movies | Reading) and on Home — not as a sixth tab.
// Older builds injected a nav link; clear any that a cached shell still carries.
function applyFeatureNav() {
  $$('a[data-r="reading"]').forEach(a => a.remove());
}

/* author / series browse links — every name on a book page is a door into the rest
   of the shelf (and the rest of the bibliography) */
const SERIES_ICO = `<svg viewBox="0 0 24 24"><path d="M4.5 4.5h3.6v15H4.5zM10 4.5h3.4v15H10z" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="m16.2 5.4 3.4.9-3.6 13.6-3.4-.9z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>`;
const browseHref = (by, name) => `#/books/${by}/${encodeURIComponent(name)}`;
const authorLinks = a => (a || "").split(",").map(s => s.trim()).filter(Boolean)
  .map(n => `<a class="rdt-lk" href="${browseHref("author", n)}">${esc(n)}</a>`).join(", ");

/* mode-aware progress display: each title remembers whether its owner thinks in
   pages, percent or chapters (book_states.mode / manga_states.mode) */
// where a book's story ends: short of the printed page count when Folio found the back
// matter in the epub or you said where it ends (story_end), else the last page. Every
// "how far through" number runs to it; chapter maths still uses the printed pages.
const bkEnd = it => (it && (it.story_end || it.pages)) || 0;
// a finish from the scrubber; "finished it, right here" also says where the story ends
const rdFinishBody = (p, fx) => ({ state: "finished", progress: p, ...(fx.endHere ? { end_page: p } : {}) });
const rdChOf = it => it.pages && it.chapters
  ? Math.min(it.chapters, Math.round((it.progress || 0) / it.pages * it.chapters)) : (it.progress || 0);
function rdProgLabel(it, kind) {
  const total = kind === "book" ? bkEnd(it) : it.chapters;
  if (it.mode === "pct" && total)
    return `${Math.min(100, Math.round(100 * (it.progress || 0) / total))}%`;
  if (kind === "book" && it.mode === "chapters" && it.chapters)
    return `ch ${rdChOf(it)}/${it.chapters}`;
  return `${it.progress || 0}${total ? "/" + total : ""} ${kind === "book" ? "p" : "ch"}`;
}
// the line that makes a reading card useful: new chapters you haven't read, or when
// you'll finish at the pace you've actually been reading
function rdPaceLine(it, kind) {
  const behind = kind === "manga" && it.latest_ch && it.latest_ch > (it.progress || 0) ? it.latest_ch - (it.progress || 0) : 0;
  if (behind) return `<b class="amb">${behind} new chapter${behind === 1 ? "" : "s"}</b>`;
  if (it.finish_days) return `~${it.finish_days} day${it.finish_days === 1 ? "" : "s"} left at your pace`;
  return "";
}
/* "Reading now" card — same construction as the home page's Up Next bcards:
   poster-filling art, scrim, info + progress bar overlaid inside the artwork */
function rdBigCard(it, kind) {
  const total = kind === "book" ? bkEnd(it) : it.chapters;
  const pct = total && it.progress ? Math.min(100, Math.round(100 * it.progress / total)) : 0;
  const plusable = kind === "manga" || (it.mode === "chapters" && it.chapters && it.pages);
  return `<div class="bcard rdcard" data-id="${it.id}" data-kind="${kind}">
    <img class="poster" loading="lazy" src="${POSTER(it.cover)}" alt="">
    <div class="scrim"></div>
    <button class="punch" data-a="${plusable ? "plus" : "log"}"
      aria-label="${plusable ? "+1 chapter" : "Log progress"}" title="${plusable ? "+1 chapter" : "Log progress"}">${plusable ? I.plus : I.edit}</button>
    <div class="info">
      <div class="t">${esc(it.title)}</div>
      <div class="ep">${kind === "book" ? esc(it.author || "") : esc(it.origin || "manga")}${total ? "" : ` · ${rdProgLabel(it, kind)}`}</div>
      ${rdPaceLine(it, kind) ? `<div class="sub">${rdPaceLine(it, kind)}</div>` : ""}
      ${total ? `<div class="pbar" title="${rdProgLabel(it, kind)}">
        <div class="pbar-track"><div class="pbar-fill" style="--p:${pct}%"></div></div>
        <div class="pbar-num">${pct}%</div></div>` : ""}
    </div>
  </div>`;
}
function rdCard(it, kind, section, opts = {}) {
  const total = kind === "book" ? bkEnd(it) : it.chapters;
  const pct = total && it.progress ? Math.min(100, Math.round(100 * it.progress / total)) : 0;
  const sub = kind === "book" ? esc(it.author || "") :
    `<span class="o-chip">${esc(it.origin || "manga")}</span>${it.status ? " " + esc(it.status) : ""}`;
  const plusable = kind === "manga" || (it.mode === "chapters" && it.chapters && it.pages);
  const acts =
    section === "reading" ? (plusable ? `<button title="+1 chapter" data-a="plus">${I.plus}</button>` : "")
      + `<button title="Finished it" data-a="finish">${I.check}</button>`
    : section === "want" || section === "paused" ? `<button title="${section === "paused" ? "Pick it back up" : `Start ${kind === "book" ? "reading" : "it"}`}" aria-label="Start ${esc(it.title)}" data-a="start">${I.eye}</button>
        <button title="Remove" aria-label="Remove ${esc(it.title)}" data-a="none">${I.x}</button>`
    : `<button title="Remove" aria-label="Remove ${esc(it.title)}" data-a="none">${I.x}</button>`;
  const status = it.state === "finished" ? ["read", "Read", I.check]
    : it.state === "reading" ? ["reading", "Reading", null]
    : it.state === "paused" ? ["unread", "Paused", null]
    : it.state === "dnf" ? ["unread", "Didn’t finish", null]
    : ["unread", "Not read", null];
  return `<div class="pcard rdcard" data-id="${it.id}" data-kind="${kind}">
    <div class="pshot"><img class="poster" loading="lazy" src="${POSTER(it.cover)}" alt="">
      ${it.rating ? `<span class="badge">${num(it.rating)}/10</span>` : ""}
      ${opts.pos && it.series_pos ? `<span class="rd-pos">#${it.series_pos}</span>` : ""}
      <span class="rd-status ${status[0]}">${status[2] || ""}${status[1]}</span>
      ${opts.acts === false ? "" : `<div class="act">${acts}</div>`}
    </div>
    <a class="t" href="#/${kind}/${it.id}">${esc(it.title)}</a>
    <div class="y">${sub}${section === "reading" || section === "paused" || section === "dnf" ? ` · ${rdProgLabel(it, kind)}` : ""}${
      section === "finished" && it.finished_at ? ` · ${esc(fmtDate(it.finished_at.slice(0, 10)))}` : ""}</div>
    ${section === "reading" && total ? `<div class="pbar" title="${rdProgLabel(it, kind)}">
      <div class="pbar-track"><div class="pbar-fill" style="--p:${pct}%"></div></div>
      <div class="pbar-num">${pct}%</div></div>` : ""}
  </div>`;
}

/* shelf-cache patcher: keep CACHE["/reading"] coherent after detail-page changes
   without a refetch (the shelf redraws instantly from it on back-navigation) */
function patchShelf(kind, id, fn) {
  delete CACHE["/reading/stats"];
  const c = CACHE["/reading"]; if (!c) return;
  const dd = c[kind === "book" ? "books" : "manga"];
  let it = null;
  const shelves = ["reading", "want", "paused", "finished", "dnf"];
  for (const k of shelves) {
    dd[k] = dd[k] || [];
    const i = dd[k].findIndex(x => x.id === id);
    if (i > -1) { it = dd[k].splice(i, 1)[0]; break; }
  }
  const out = fn(it);
  if (out === null) return;                 // removed — the old `fn(it) || it` put it straight back
  it = out || it;
  if (it && shelves.includes(it.state)) dd[it.state].unshift(it);
}

/* ---------- full-screen detail page for a book / manga (shelf item or search hit) --- */
function renderRDetail(d) {
  const { kind, item: it } = d;
  navHere(it.title);
  const st = d.state || {};
  const total = kind === "book" ? bkEnd(it) : it.chapters;
  const unit = kind === "book" ? "pages" : "chapters";
  const rerun = () => (kind === "book"
    ? (d.tracked ? routes.book(it.id) : routes.bookhc(it.hc_id))
    : routes.manga(it.id));
  const live = d.tracked && RD_ACTIVE.find(s => s.item_id === it.id && s.kind === kind);
  const pct = d.tracked && total ? Math.min(100, Math.round(100 * (st.progress || 0) / total)) : 0;
  const genres = (it.genres || "").split(",").filter(Boolean);
  const series = kind === "book" ? seriesOf(it) : "";
  const stars = r => Array.from({ length: 5 }, (_, k) => `<span data-v="${(k + 1) * 2}"
    class="${(r || 0) >= (k + 1) * 2 ? "b" : ""}">${I.star}</span>`).join("");
  // reading-log rows speak the item's progress mode (pages / % / chapters)
  const modeNow = st.mode || (kind === "manga" ? "chapters" : "pages");
  const chConv = v => Math.min(it.chapters || 0, Math.round(v / (it.pages || 1) * (it.chapters || 0)));
  const lp = v => modeNow === "pct" && total ? Math.round(100 * v / total) + "%"
    : (kind === "book" && modeNow === "chapters" && it.chapters && it.pages) ? "ch" + chConv(v) : v;
  const lpDelta = (a, b2) => modeNow === "pct" && total
    ? Math.round(100 * Math.max(0, b2 - a) / total) + "%"
    : (kind === "book" && modeNow === "chapters" && it.chapters && it.pages)
      ? Math.max(0, chConv(b2) - chConv(a)) + " ch" : Math.max(0, b2 - a) + " " + unit;
  view.innerHTML = `
    <div class="rdt-hero">${it.cover ? `<img class="rdt-bg" src="${esc(it.cover)}" alt="">` : ""}
      <div class="rdt-head">
        <img class="rdt-cover" src="${POSTER(it.cover)}" alt="">
        <div class="rdt-meta reveal">
          ${crumb("#/reading", kind === "book" ? "Books" : "Manga")}
          <h1>${esc(it.title)}</h1>
          <div class="rdt-by">${kind === "book" ? authorLinks(it.author)
            : `<span class="o-chip">${esc(it.origin || "manga")}</span> ${esc(it.status || "")}`}${it.year ? ` · ${it.year}` : ""}</div>
          ${series ? `<a class="rdt-ser" href="${browseHref("series", series)}">${SERIES_ICO}
            <span>${esc(series)}</span>${it.series_pos ? `<i>#${it.series_pos}</i>` : ""}</a>` : ""}
          <div class="rdt-chips">
            ${total ? `<span class="chip">${kind === "book" ? it.pages || total : total} ${unit}</span>` : ""}
            ${it.volumes ? `<span class="chip">${it.volumes} vols</span>` : ""}
            ${it.community_rating ? `<span class="chip star">${I.star} ${num(it.community_rating)}</span>` : ""}
            ${it.score ? `<span class="chip star">${I.star} ${it.score}</span>` : ""}
            ${genres.slice(0, 3).map(g => `<span class="chip">${esc(g)}</span>`).join("")}
          </div>
        </div>
      </div></div>
    <div class="rdt-body reveal">
      ${rdActChips(kind, it)}
      ${d.tracked ? `
      <div id="rdtstates">
        <div class="rd-states">${[["want", "Want to read"], ["reading", "Reading"], ["finished", "Finished"]].map(([x, l]) =>
          `<button class="rd-st ${st.state === x ? "on" : ""}" data-st="${x}" aria-pressed="${st.state === x}">${l}</button>`).join("")}</div>
        <div class="rd-states rd-states2">${[["paused", "Paused"], ["dnf", "Didn’t finish"]].map(([x, l]) =>
          `<button class="rd-st ${st.state === x ? "on" : ""}" data-st="${x}" aria-pressed="${st.state === x}">${l}</button>`).join("")}</div></div>
      ${st.state !== "want" ? (() => {
        const mode = st.mode || (kind === "manga" ? "chapters" : "pages");
        const chAvail = kind === "book" && it.chapters && it.pages;
        const modes = kind === "book"
          ? [["pages", "Pages"], ...(it.pages ? [["pct", "%"]] : []), ...(chAvail ? [["chapters", "Chapters"]] : [])]
          : [["chapters", "Chapters"], ...(total ? [["pct", "%"]] : [])];
        return `
      <button class="rdt-progress" id="rdbar" aria-label="Update progress">
        ${total ? `<div class="rdt-bar big"><i id="rdbarfill" style="width:${pct}%"></i></div>` : ""}
        <div class="rdt-blabel"><b id="rdbig"></b><span class="rdt-upd">${I.edit} Update</span></div>
      </button>
      ${modes.length > 1 ? `<div class="tabs unitpick rdt-mode">${modes.map(([m, l]) =>
        `<button data-m="${m}" class="${mode === m ? "on" : ""}">${l}</button>`).join("")}</div>` : ""}
      ${kind === "book" && it.pages ? `<button class="rdt-end${it.story_end ? " set" : ""}" id="rdend">${it.story_end
        ? `<span>Story ends on <b>p. ${it.story_end}</b></span><i>of ${it.pages} · ${it.story_end_by === "folio" ? "found by Folio" : "set by you"}</i>`
        : `<span>Where does the story end?</span><i>skip the notes and index</i>`}${I.edit}</button>` : ""}`;
      })() : ""}
      <div class="rd-sesrow">${live
        ? `<span class="rd-livechip"><span class="rd-pulse"></span>reading for <b class="rd-el" data-t="${live.started_at}"></b></span>
           <button class="btn pri" id="sesend">End session</button>`
        : `<button class="btn" id="sesstart">${PLAY_ICO} Start a reading session</button>`}</div>
      ${!live && d.recent_folio ? `<div class="bk-synced" style="--h:${RS_HUE.folio}">${FOLIO_ICO}
        <span>Read on <b>${esc(d.recent_folio.device)}</b> ${rsAgo(d.recent_folio.ended_at)} — ${rsDur(d.recent_folio.minutes)}${
          d.recent_folio.pages ? `, ${d.recent_folio.pages} pages` : ""}${d.recent_folio.chapter ? `, up to ${esc(d.recent_folio.chapter)}` : ""}</span></div>` : ""}
      ${kind === "book" && d.reading && (d.reading.minutes || d.reading.sessions || d.sessions.length) ? `
      <a class="rdt-statlink" href="#/book/${it.id}/stats">${statsIcon()}
        <span><b>Reading stats</b><i>${d.reading.minutes ? `${rsDur(d.reading.minutes)} over ${d.reading.sessions} sitting${d.reading.sessions === 1 ? "" : "s"}`
          : "pace, calendar and every sitting"}${d.reading.folio ? ` · ${d.reading.folio} from Folio` : ""}</i></span>${I.chevR}</a>` : ""}
      <div class="rd-raterow"><label>My rating</label><span class="stars" id="rdstars">${stars(st.rating)}</span></div>
      <div class="rdw-dates">
        <label>Started<input type="date" id="rdstart" value="${(st.started_at || "").slice(0, 10)}" max="${nowStamp().slice(0, 10)}"></label>
        ${st.state === "finished" ? `<label>Finished<input type="date" id="rdfin" value="${(st.finished_at || "").slice(0, 10)}" max="${nowStamp().slice(0, 10)}"></label>` : ""}</div>`
      : `
      <div class="act-main">
        <button class="btn pri" data-add="reading">${PLAY_ICO} Start reading</button>
        <button class="btn" data-add="want">${I.bookmark} Want to read</button>
        <button class="btn" data-add="finished">${I.check} I\u2019ve read this</button>
      </div>`}
      ${d.tracked && kind === "manga" && (it.chapters || (it.chlist || []).length) ? (() => {
        const N = it.chapters || Math.max(...it.chlist.map(c => c[0]));
        const titles = Object.fromEntries(it.chlist || []);
        const cur = st.progress || 0;
        // a 1,100-chapter series is 1,100 buttons — show where you are, the rest on ask
        const lo = N > 80 && !it._allch ? Math.max(1, cur - 4) : 1;
        const hi = N > 80 && !it._allch ? Math.min(N, cur + 40) : N;
        return `<div class="sub-h" style="margin-top:22px">Chapters · ${N}
          <i class="rdt-edithint">tap to mark read up to there</i></div>
        ${lo > 1 ? `<button class="btn rdt-chmore" data-ch="all">Show chapters 1–${lo - 1}</button>` : ""}
        <div class="rdt-chs" id="rdchs">${Array.from({ length: hi - lo + 1 }, (_, i) => { const n = lo + i;
          return `<button class="rdt-ch ${n <= cur ? "read" : ""}" data-n="${n}">
            <i>${n}</i><span>${titles[n] ? esc(titles[n]) : "Chapter " + n}</span>
            ${n <= cur ? `<b>${I.check}</b>` : ""}</button>`; }).join("")}</div>
        ${hi < N ? `<button class="btn rdt-chmore" data-ch="all">Show all ${N} chapters</button>` : ""}`;
      })() : ""}
      ${it.desc ? `<div class="sub-h" style="margin-top:22px">About</div><p class="overview">${esc(it.desc)}</p>` : ""}
      ${(it.subjects || []).length ? `<div class="rdt-chips" style="margin-top:10px">${it.subjects.map(x => `<span class="chip">${esc(x)}</span>`).join("")}</div>` : ""}
      ${d.sessions.length ? `<div class="sub-h" style="margin-top:22px">Reading log <i class="rdt-edithint">tap a row to edit</i></div>
      <div class="rdt-log">${d.sessions.map(s => `
        <button class="rdt-lrow" data-sid="${s.id}"><b>${fmtDate(s.date)}</b>
          <span>${s.minutes >= 3 ? `${s.minutes} min \u00b7 ` : ""}${!total && s.end_fraction != null
            ? `${Math.round(100 * (s.start_fraction || 0))}% \u2192 ${Math.round(100 * s.end_fraction)}%`
            : s.from !== s.to
            ? `${lp(s.from)} \u2192 ${lp(s.to)}<i> \u00b7 ${lpDelta(s.from, s.to)}</i>` : `at ${lp(s.to)}`}</span>
          ${s.source && s.source !== "marquee" && s.minutes >= 3 ? rsPill(s) : ""}</button>`).join("")}</div>` : ""}
      ${(d.household || []).length ? `<div class="sub-h" style="margin-top:22px">Around the house</div><div class="rdt-house">${d.household.map(h => `
        <span class="rdt-hrow">${avatarHTML(h, "tiny")} <b>${esc(h.display_name || h.username)}</b>
          <i>${esc(h.state)}${h.rating ? ` \u00b7 \u2605${num(h.rating)}` : ""}</i></span>`).join("")}</div>` : ""}
      <div class="act-row" style="margin-top:18px">${kind === "book"
        ? `${d.tracked ? `<button class="chip-btn" id="rdtfix">${I.swap} Wrong book?</button>` : ""}
           ${it.slug || it.hc_id ? `<a class="chip-btn" target="_blank" rel="noopener" href="https://hardcover.app/books/${encodeURIComponent(it.slug || it.hc_id)}">Hardcover</a>` : ""}
           <a class="chip-btn" target="_blank" rel="noopener" href="https://www.goodreads.com/search?q=${encodeURIComponent((it.title || "") + " " + (it.author || ""))}"><b>goodreads</b></a>`
        : `<a class="chip-btn" target="_blank" rel="noopener" href="https://anilist.co/manga/${it.id}">AniList</a>`}
        ${d.tracked ? `<button class="chip-btn danger" id="rdtremove">${I.x} Remove</button>` : ""}</div>
      <div id="rd-reviews"></div>
    </div>`;

  const syncShelf = () => patchShelf(kind, it.id, sh => {
    if (sh) Object.assign(sh, { state: st.state, progress: st.progress, rating: st.rating,
      started_at: st.started_at, finished_at: st.finished_at, mode: st.mode });
    return sh;
  });
  const here = routeGuard();
  const post = body => { syncShelf();
    return api(`/${kind}/${it.id}/state`, { body }).catch(() => {
      delete CACHE["/reading"];                  // it holds the change that wasn't saved
      if (here()) rerun();
    }); };
  if (d.tracked) {
    $$("#rdtstates .rd-st").forEach(b => b.onclick = () => {
      st.state = b.dataset.st;
      if (st.state === "finished") { if (total) st.progress = total;
        if (!st.finished_at) st.finished_at = nowStamp(); }
      else st.finished_at = null;
      if (st.state !== "want" && !st.started_at) st.started_at = nowStamp();
      post({ state: st.state, progress: st.progress }); syncShelf();
      d.state = st; renderRDetail(d);
    });
    const mode = st.mode || (kind === "manga" ? "chapters" : "pages");
    $$(".rdt-mode button", view).forEach(b => b.onclick = () => {
      st.mode = b.dataset.m; post({ mode: st.mode }); d.state = st; renderRDetail(d);
    });
    const chAvail2 = kind === "book" && it.chapters && it.pages;
    // patch progress into the page in place — dragging a slider must not cost a
    // full re-render (it loses scroll position and feels like a page load)
    const progLabel = () => {
      const p = total ? Math.min(100, Math.round(100 * (st.progress || 0) / total)) : 0;
      if (mode === "pct" && total) return `${p}% · ${st.progress || 0} of ${total} ${unit}`;
      if (kind === "book" && mode === "chapters" && chAvail2)
        return `ch ${rdChOf({ ...it, progress: st.progress })} of ${it.chapters} · ${p}%`;
      return `${st.progress || 0}${total ? ` of ${total}` : ""} ${unit}${total ? ` · ${p}%` : ""}`;
    };
    const paintProg = () => {
      const p = total ? Math.min(100, Math.round(100 * (st.progress || 0) / total)) : 0;
      const f = $("#rdbarfill"); if (f) f.style.width = p + "%";
      const b2 = $("#rdbig"); if (b2) b2.textContent = progLabel();
      $$(".rdt-ch", view).forEach(row => {
        const n = +row.dataset.n, read = n <= (st.progress || 0);
        row.classList.toggle("read", read);
        const tick = row.querySelector("b");
        if (read && !tick) row.insertAdjacentHTML("beforeend", `<b>${I.check}</b>`);
        if (!read && tick) tick.remove();
      });
    };
    const setProg = v => { st.progress = Math.max(0, total ? Math.min(total, v) : v);
      post({ progress: st.progress }); d.state = st; paintProg(); };
    paintProg();
    const openScrub = () => rdScrubber({
      kind, title: it.title, cover: it.cover, total,
      pages: it.pages, chapters: it.chapters, toc: it.toc,
      mode, cur: st.progress || 0, state: st.state, session: null,
      onSave: (p, fx) => {
        if (fx.finished) {
          st.state = "finished"; st.progress = p;
          if (!st.finished_at) st.finished_at = nowStamp();
          if (fx.endHere) Object.assign(it, { story_end: p, story_end_by: "you" });
          post(rdFinishBody(p, fx)); d.state = st; renderRDetail(d);
          toast("Finished — nice one");
        } else setProg(p);
      },
    });
    if ($("#rdbar")) $("#rdbar").onclick = openScrub;
    if ($("#rdend")) $("#rdend").onclick = () => storyEndSheet(it, r => {
      Object.assign(it, { story_end: r.story_end, story_end_by: r.story_end_by });
      if (st.state === "finished") st.progress = bkEnd(it);
      patchShelf(kind, it.id, sh => sh && Object.assign(sh, { story_end: r.story_end, story_end_by: r.story_end_by,
        ...(st.state === "finished" ? { progress: st.progress } : {}) }));
      delete CACHE["/reading/stats"]; renderRDetail(d);
    });
    $$(".rdt-chmore", view).forEach(b => b.onclick = () => { it._allch = true; renderRDetail(d); });
    $$(".rdt-ch", view).forEach(row => row.onclick = () => {
      const n = +row.dataset.n;
      sparks(row);
      setProg(n === (st.progress || 0) ? n - 1 : n);   // tap current chapter = undo it
    });
    const chbox = $("#rdchs");
    if (chbox) {
      const last = [...chbox.querySelectorAll(".rdt-ch.read")].pop();
      if (last) chbox.scrollTop = Math.max(0, last.offsetTop - chbox.clientHeight / 2);
    }
    $("#rdstars").onclick = e => {
      const t = e.target.closest("[data-v]"); if (!t) return;
      st.rating = st.rating === +t.dataset.v ? null : +t.dataset.v;
      $$("#rdstars span").forEach(sp => sp.classList.toggle("b", (st.rating || 0) >= +sp.dataset.v));
      post({ rating: st.rating });
    };
    $("#rdstart").onchange = () => { st.started_at = $("#rdstart").value || null;
      post({ started_at: st.started_at }); };
    if ($("#rdfin")) $("#rdfin").onchange = () => { st.finished_at = $("#rdfin").value || null;
      post({ finished_at: st.finished_at }); };
    if ($("#sesstart")) $("#sesstart").onclick = async () => {
      const ok = await api(`/${kind}/${it.id}/session/start`, { body: {} }).then(() => true, () => false);
      if (!ok) return;
      toast("Session started \u2014 happy reading");
      if (st.state !== "reading") { st.state = "reading"; if (!st.started_at) st.started_at = nowStamp(); syncShelf(); }
      const a = await api("/reading/active").catch(() => null);
      if (a) RD_ACTIVE = a.sessions || [];
      renderRDetail(d);
    };
    if ($("#sesend")) $("#sesend").onclick = () =>
      rdEndSession({ ...live, pages: kind === "book" ? it.pages : null,
        chapters: kind === "manga" ? it.chapters : null, book_chapters: it.chapters,
        toc: it.toc, cur: st.progress, item_state: st.state,
        title: it.title, cover: it.cover }, rerun);
    if ($("#rdtfix")) $("#rdtfix").onclick = () => rdFixMatch(it);
    $("#rdtremove").onclick = async () => {
      const snap = { state: st.state, progress: st.progress, rating: st.rating, mode: st.mode,
        started_at: st.started_at, finished_at: st.finished_at };
      if (await api(`/${kind}/${it.id}/state`, { body: { state: "none" } }).then(() => false, () => true)) return;
      patchShelf(kind, it.id, () => null);
      undoToast(`Removed ${it.title}`, async () => {
        await api(`/${kind}/${it.id}/restore`, { body: snap }).catch(() => {});
        delete CACHE["/reading"]; location.hash = `#/${kind}/${it.id}`;
      });
      if (NAV_DEPTH > 0) history.back(); else location.hash = "#/reading";
    };
  } else {
    $$("[data-add]").forEach(b => b.onclick = async () => {
      b.disabled = true;
      const body = kind === "book"
        ? { hc_id: it.hc_id, title: it.title, author: it.author, year: it.year,
            pages: it.pages, cover: it.cover, series: it.series, rating: it.community_rating,
            genres: it.genres, slug: it.slug, desc: it.desc, state: b.dataset.add }
        : { id: it.id, state: b.dataset.add };
      const r = await api(kind === "book" ? "/books/add" : "/manga/add", { body }).catch(() => null);
      if (!r) { b.disabled = false; return; }
      toast(`${it.title} \u2014 on the shelf`);
      delete CACHE["/reading"]; delete CACHE["/reading/stats"];
      if (kind === "book") { it.id = r.id; routes.book(r.id); } else rerun();
    });
  }
  $$(".rdt-lrow", view).forEach(row => row.onclick = () => {
    const s = d.sessions.find(x => x.id === +row.dataset.sid);
    if (s) rdSessionSheet(s, { unit, mode: modeNow, total,
      chapters: it.chapters, pages: it.pages }, rerun);
  });
  if (it.id) reviewsBlock(kind, it.id, { watched: st.state === "finished" }).then(el => { const c = $("#rd-reviews"); if (c) c.appendChild(el); });
  wireRdActChips(kind, it);
  rdTickTimers();
  if (kind === "book" && it.id) mountBookRequest($("#brqslot"), it.id);
}
/* Favorite / List / Share for a book or manga — the same chips the show and movie
   pages carry. An untracked Hardcover preview has no Marquee id yet, so it can only
   be shared until it's on a shelf. */
function rdActChips(kind, it) {
  return `<div class="act-row rdt-acts">${it.id ? `
    <button class="chip-btn fav-chip" id="favchip" aria-pressed="false">${I.star}<span id="favchiplbl">Favorite</span></button>
    <button class="chip-btn" id="rdaddlist" data-listbtn="${kind}:${it.id}">${I.listadd}<span>List</span></button>` : ""}
    <button class="chip-btn" id="rdshare">${I.share}<span>Share</span></button>
    ${kind === "book" && it.id ? `<span id="brqslot" class="brq-inline"></span>` : ""}</div>`;
}
function wireRdActChips(kind, it) {
  const path = it.id ? `${kind}/${it.id}` : `book/hc/${it.hc_id}`;
  if ($("#rdshare")) $("#rdshare").onclick = () => share(it.title, path);
  if (!it.id) return;
  wireFavChip(kind, it.id);
  $("#rdaddlist").onclick = () => addToListMenu(kind, it.id, it.title);
  ensureListSet().then(() => { const b = $("#rdaddlist"); if (b) paintListBtn(b); });
}

/* edit/delete a past session or checkpoint from the reading log — fields speak the
   item's progress mode (pages / % / chapters) and convert back to canonical on save */
function rdSessionSheet(sess, ctx, rerun) {
  const { unit, mode, total, chapters, pages } = ctx;
  const pctMode = mode === "pct" && total;
  const chMode = mode === "chapters" && chapters && pages;
  const disp = v => pctMode ? Math.round(100 * v / total)
    : chMode ? Math.min(chapters, Math.round(v / pages * chapters)) : v;
  const back = v => pctMode ? Math.round(v / 100 * total)
    : chMode ? Math.round(v / chapters * pages) : v;
  const u = pctMode ? "%" : chMode ? "ch" : unit;
  const s = sheet(`<div class="rd-sheet"><div class="sh-t">Edit log entry</div>
    <div class="rdw-dates">
      <label>Date<input type="date" id="esd" value="${sess.date.slice(0, 10)}" max="${nowStamp().slice(0, 10)}"></label>
      <label>Minutes<input type="number" id="esm" min="0" value="${sess.minutes || 0}"></label></div>
    <div class="rdw-dates">
      <label>From · ${u}<input type="number" id="esf" min="0" ${pctMode ? `max="100"` : ""} value="${disp(sess.from)}"></label>
      <label>To · ${u}<input type="number" id="est" min="0" ${pctMode ? `max="100"` : ""} value="${disp(sess.to)}"></label></div>
    <div class="rdw-nav">
      <button class="btn danger ghost" id="esdel">${I.x} Delete</button>
      <button class="btn pri" id="essave">${I.check} Save</button></div></div>`);
  const done = () => { delete CACHE["/reading/stats"]; s.close(); rerun(); };
  $("#essave", s.el).onclick = async () => {
    // only convert fields the user actually changed, so display rounding can't
    // silently shift an untouched stored value
    const f = +$("#esf", s.el).value || 0, t2 = +$("#est", s.el).value || 0;
    const ok = await api(`/reading/session/${sess.id}`, { body: {
      date: $("#esd", s.el).value, minutes: +$("#esm", s.el).value || 0,
      from: f === disp(sess.from) ? sess.from : back(f),
      to: t2 === disp(sess.to) ? sess.to : back(t2) } }).then(() => true, () => false);
    if (!ok) return;                             // api() said why; keep the sheet and its edits
    toast("Log entry updated"); done();
  };
  $("#esdel", s.el).onclick = async () => {
    const ok = await api(`/reading/session/${sess.id}`, { body: { delete: true } }).then(() => true, () => false);
    if (!ok) return;
    toast("Log entry removed"); done();
  };
}
async function loadRDetail(kind, id) {
  const live = routeGuard();
  const un = deferSkeleton(`<div class="sk" style="height:320px;border-radius:18px"></div>`);
  const [d, a] = await Promise.all([screenData(`/${kind}/${id}`, un), api("/reading/active").catch(() => null)]);
  if (a) RD_ACTIVE = a.sessions || [];
  if (d && live() && seg()[0] === kind) renderRDetail(d);
}
routes.book = id => id ? loadRDetail("book", id) : routes.reading("books");
/* ---------- one book's reading, in depth (#/book/<id>/stats) ----------
   The finish date is the headline, set like an opening date on a marquee. Under it the
   whole book as one strip with every sitting laid across the stretch it covered, then
   the calendar, chapter pace (when Folio sent chapters) and the sittings themselves,
   editable, each saying where it came from. Two columns on a wide screen. */
// Folio's mark: the reader itself, a page of lines on a slim slab
const FOLIO_ICO = `<svg class="folio-ico" viewBox="0 0 24 24" fill="none" aria-hidden="true"><rect x="5.5" y="2.8" width="13" height="18.4" rx="2.6" stroke="currentColor" stroke-width="1.7"/><path d="M8.8 7.4h6.4M8.8 10.4h6.4M8.8 13.4h4.2" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><circle cx="12" cy="17.6" r=".9" fill="currentColor"/></svg>`;
const RS_HUE = { folio: "var(--c-aqua)", ios: "var(--c-blue)", android: "var(--c-pink)", web: "var(--c-violet)", marquee: "var(--c-yellow)" };
const rsDur = m => { m = Math.round(m || 0); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}`; };
const rsTime = iso => new Date(iso).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
const rsAgo = iso => {
  const m = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  return m < 2 ? "just now" : m < 60 ? `${m} min ago` : m < 1440 ? `${Math.round(m / 60)} hr ago` : fmtDate(iso.slice(0, 10));
};
// where a sitting starts and ends, as fractions of the book (Folio's own when it sent them)
const rsSpan = (s, pages) => [s.start_fraction ?? (pages ? s.from / pages : null),
  s.end_fraction ?? (pages ? s.to / pages : null)];
const rsPill = s => `<span class="bk-src" style="--h:${RS_HUE[s.source] || RS_HUE.marquee}">${esc(s.source_label)}</span>`;

function rsRibbon(d) {
  // shapes in a stretched SVG (so it spans any width); words and the marker in HTML,
  // positioned by percent, so the type never stretches with it
  const pages = d.book.pages, cur = d.state && d.state.fraction;
  // the ribbon is the whole printed book; state.fraction runs to where the story ends,
  // so the marker sits at fraction × that end, and the back matter after it is shaded
  const endF = d.book.story_end && pages ? d.book.story_end / pages : 1;
  const bars = d.sessions.slice().reverse().map(s => {
    const [a, b] = rsSpan(s, pages);
    if (a == null || b == null || b <= a) return "";
    const x = (a * 1000).toFixed(1), w = Math.max(3, (b - a) * 1000).toFixed(1);
    return `<rect x="${x}" y="${s.checkpoint ? 17 : 4}" width="${w}" height="${s.checkpoint ? 6 : 32}"
      fill="${s.checkpoint ? "var(--amber-dim)" : RS_HUE[s.source] || RS_HUE.marquee}" opacity="${s.checkpoint ? .75 : .92}">
      <title>${esc(fmtDate(s.started_at))} · ${esc(s.source_label)}${s.checkpoint ? "" : ` · ${rsDur(s.minutes)}`} · ${Math.round(a * 100)}–${Math.round(b * 100)}%</title></rect>`;
  }).join("");
  const ticks = [25, 50, 75].map(p => `<line x1="${p * 10}" x2="${p * 10}" y1="0" y2="40" class="bk-tick"/>`).join("");
  const here = cur != null && cur < 1 ? cur * endF * 100 : null;
  const back = endF < 1 ? `<rect x="${(endF * 1000).toFixed(1)}" y="4" width="${((1 - endF) * 1000).toFixed(1)}" height="32"
      class="bk-back"><title>Back matter — after the story ends on p. ${d.book.story_end}</title></rect>` : "";
  return `<div class="bk-ribbon" role="img" aria-label="Where in the book each sitting happened${cur != null ? `; you are ${Math.round(cur * 100)}% through` : ""}">
    <svg viewBox="0 0 1000 40" preserveAspectRatio="none"><rect x="0" y="4" width="1000" height="32" fill="var(--panel-2)"/>${back}${ticks}${bars}</svg>
    ${here != null ? `<span class="bk-here" style="left:${here.toFixed(2)}%"></span>` : ""}
    <div class="bk-scale"><span style="left:0">start</span>${[25, 50, 75].map(p => `<span style="left:${p}%">${p}%</span>`).join("")}${endF < 1
        ? `<span style="left:${(endF * 100).toFixed(2)}%" class="bk-send">story ends</span>` : `<span style="left:100%">end</span>`}
      ${here != null ? `<b style="left:${here.toFixed(2)}%" class="${here < 12 ? "l" : here > 88 ? "r" : ""}">you’re here</b>` : ""}</div></div>`;
}

function rsCalendar(days) {
  const byDay = Object.fromEntries(days.map(x => [x.date, x]));
  const today = new Date(nowStamp().slice(0, 10) + "T00:00");
  const first = days.length ? new Date(days[0].date + "T00:00") : today;
  const weeks = Math.min(26, Math.max(14, Math.ceil((today - first) / 864e5 / 7) + 1));
  const start = new Date(today); start.setDate(start.getDate() - start.getDay() - 7 * (weeks - 1));
  const max = Math.max(1, ...days.map(x => x.minutes));
  const iso = dt => `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}-${String(dt.getDate()).padStart(2, "0")}`;
  let cells = "", lastM = -1;
  const labels = [];
  for (let w = 0; w < weeks; w++) {
    const wk = new Date(start); wk.setDate(start.getDate() + 7 * w);
    if (wk.getMonth() !== lastM) {
      lastM = wk.getMonth();
      if (w < weeks - 1) labels.push([w, MONTHS[lastM]]);
    }
    for (let r = 0; r < 7; r++) {
      const dt = new Date(wk); dt.setDate(wk.getDate() + r);
      const k = iso(dt), e = byDay[k], future = dt > today;
      const a = e && e.minutes ? (0.18 + 0.82 * Math.sqrt(e.minutes / max)).toFixed(2) : e && e.pages ? ".12" : 0;
      cells += `<i class="${future ? "fut" : ""}${k === iso(today) ? " now" : ""}" style="--a:${a}"
        ${e ? `title="${esc(fmtDate(k))} · ${e.estimated ? `about ${e.pages} page${e.pages === 1 ? "" : "s"}, spread from your next progress update`
          : `${e.minutes >= 1 ? rsDur(e.minutes) : "progress update"}${e.pages ? ` · ${e.pages} pages` : ""}`}"` : ""}></i>`;
    }
  }
  // a partial first month would crowd the next label — keep a label only with room to breathe
  const months = labels.filter(([w], i) => !labels[i + 1] || labels[i + 1][0] - w >= 3)
    .map(([w, m]) => `<span style="grid-column:${w + 1} / span 3">${m}</span>`).join("");
  return `<div class="bk-cal" style="--w:${weeks}">
    <div class="bk-cal-m">${months}</div>
    <div class="bk-cal-g">${cells}</div>
    <div class="heat-legend"><span>less</span><i style="--a:.2"></i><i style="--a:.45"></i><i style="--a:.7"></i><i style="--a:1"></i><span>more time</span></div></div>`;
}

// printed pages when the book has a count, % when it doesn't, screens only as a fallback
const BK_PACE = { pages: v => `${Math.round(v)} p/hr`, pct: v => `${v < 10 ? v.toFixed(1) : Math.round(v)}%/hr`,
  screens: v => `${Math.round(v)} screens/hr` };
function rsChapters(ch) {
  const max = Math.max(...ch.map(c => c.minutes), 1);
  // "quicker / slower than usual" only compares like with like
  const avg = {};
  ch.filter(c => c.per_hour).forEach(c => { const u = c.pace_unit || "screens";
    (avg[u] = avg[u] || []).push(c.per_hour); });
  Object.keys(avg).forEach(u => { avg[u] = avg[u].reduce((a, b) => a + b, 0) / avg[u].length; });
  // a long book (or a 400-chapter anthology) shouldn't turn the page into a phone book
  const CAP = 12;
  return `<div class="bk-chs${ch.length > CAP ? " capped" : ""}">${ch.map((c, i) => {
    const u = c.pace_unit || "screens";
    const rel = c.per_hour && avg[u] ? c.per_hour / avg[u] : 1;
    return `<div class="bk-ch"${i >= CAP ? " data-more" : ""}>
      <span class="bk-ch-t">${esc(c.title)}</span>
      <span class="bk-ch-bar"><i style="width:${(100 * c.minutes / max).toFixed(1)}%"></i></span>
      <span class="bk-ch-n">${rsDur(c.minutes)}${c.per_hour ? `<em class="${rel > 1.12 ? "fast" : rel < 0.88 ? "slow" : ""}">${(BK_PACE[u] || BK_PACE.screens)(c.per_hour)}</em>` : ""}</span>
    </div>`; }).join("")}</div>
    ${ch.length > CAP ? `<button class="btn ghost bk-chmore">Show all ${ch.length} chapters</button>` : ""}`;
}

function rsTimeline(d) {
  const pages = d.book.pages;
  let month = "";
  return d.sessions.map(s => {
    const m = s.started_at.slice(0, 7);
    const head = m !== month ? (month = m, `<div class="bk-tl-m">${new Date(m + "-01T00:00")
      .toLocaleDateString(undefined, { month: "long", year: "numeric" })}</div>`) : "";
    const dt = new Date(s.started_at);
    const [a, b] = rsSpan(s, pages);
    const gain = pages && s.pages != null ? `+${s.pages} page${s.pages === 1 ? "" : "s"}`
      : a != null && b != null ? `+${Math.round((b - a) * 100)}%` : "";
    const range = pages && s.pages != null ? `p. ${s.from} → ${s.to}`
      : a != null && b != null ? `${Math.round(a * 100)}% → ${Math.round(b * 100)}%` : "";
    const ch = s.start_chapter && s.end_chapter && s.start_chapter !== s.end_chapter
      ? `${esc(s.start_chapter)} → ${esc(s.end_chapter)}` : esc(s.end_chapter || s.start_chapter || "");
    return `${head}<button class="bk-tl${s.checkpoint ? " cp" : ""}" data-sid="${s.id}" aria-label="Edit the sitting on ${esc(fmtDate(s.started_at))}">
      <span class="bk-tl-d"><b>${dt.getDate()}</b><i>${WD[dt.getDay()]}</i></span>
      <span class="bk-tl-main">
        <span class="bk-tl-l1">${s.checkpoint ? `Progress set${s.to ? ` to ${pages ? `page ${s.to}` : range}` : ""}`
          : `<b>${rsDur(s.minutes)}</b>${gain ? ` <em>${gain}</em>` : ""}`}</span>
        <span class="bk-tl-l2">${s.checkpoint ? rsTime(s.started_at) : `${rsTime(s.started_at)}${range ? ` · ${range}` : ""}`}${ch ? ` · ${ch}` : ""}
          ${s.source === "folio" && s.wall_minutes > s.minutes + 4 ? `<span class="bk-idle">${s.wall_minutes - s.minutes} min idle left out</span>` : ""}</span>
        ${a != null && b != null && b > a ? `<span class="bk-tl-bar"><i style="left:${(a * 100).toFixed(1)}%;width:${Math.max(1, (b - a) * 100).toFixed(1)}%;--h:${RS_HUE[s.source] || RS_HUE.marquee}"></i></span>` : ""}
      </span>
      ${rsPill(s)}</button>`;
  }).join("");
}

function renderBookStats(d) {
  const b = d.book, st = d.state || {}, T = d.totals, P = d.pace, F = d.forecast;
  navHere(`${b.title} · stats`);
  const pct = st.fraction != null ? Math.round(st.fraction * 100) : null;
  const where = st.state === "finished" ? `Finished ${fmtDate((st.finished_at || "").slice(0, 10))}`
    : pct != null ? `${pct}% read${b.pages ? ` · page ${st.progress} ${b.story_end
      ? `· story ends on ${b.story_end}` : `of ${b.pages}`}` : ""}` : "";
  const fdate = F ? new Date(F.date + "T00:00") : null;
  const headline = st.state === "finished" ? `<div class="bk-mq done"><span class="bk-mq-k">Finished</span>
      <span class="bk-mq-d">${new Date((st.finished_at || "").slice(0, 10) + "T00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" })}</span>
      <span class="bk-mq-s">${T.days} day${T.days === 1 ? "" : "s"} of reading, ${rsDur(T.minutes)} in all</span></div>`
    : F ? `<div class="bk-mq"><span class="bk-mq-k">Finishing around</span>
      <span class="bk-mq-d">${fdate.toLocaleDateString(undefined, { month: "short", day: "numeric" })}</span>
      <span class="bk-mq-s">${F.days} day${F.days === 1 ? "" : "s"} at your recent ${F.unit === "pct" ? `${F.per_day}% a day` : `${F.per_day} pages a day`}${
        F.hours_left != null ? ` — about ${rsDur(F.hours_left * 60)} of reading left` : ""}</span></div>`
    : st.state === "reading" ? `<div class="bk-mq quiet"><span class="bk-mq-k">No finish date yet</span>
      <span class="bk-mq-s">A forecast appears after a few sittings in the last three weeks.</span></div>` : "";
  const live = d.live ? `<div class="rd-livebar bk-live"><span class="rd-pulse"></span>
      <span class="rd-lb-t">Reading now · since ${rsTime(d.live.started_at)}</span>
      <b class="rd-el" data-t="${esc(d.live.started_at)}"></b></div>`
    : d.recent_folio ? `<div class="bk-synced" style="--h:${RS_HUE.folio}">${FOLIO_ICO}
      <span>Synced from <b>${esc(d.recent_folio.device)}</b> ${rsAgo(d.recent_folio.ended_at)} — ${rsDur(d.recent_folio.minutes)}${
        d.recent_folio.chapter ? `, up to ${esc(d.recent_folio.chapter)}` : ""}</span></div>` : "";
  const nums = [
    [rsDur(T.minutes), "reading time"],
    [T.sessions, T.sessions === 1 ? "sitting" : "sittings"],
    P.pages_per_hour ? [Math.round(P.pages_per_hour), "pages an hour"] : P.pct_per_hour ? [`${P.pct_per_hour}%`, "of the book an hour"] : ["—", "pace (needs timed sittings)"],
    [T.avg_minutes ? rsDur(T.avg_minutes) : "—", "typical sitting"],
  ];
  const timed = d.sessions.filter(s => !s.checkpoint).length;
  view.innerHTML = `
    <div class="bk-top">${crumb(`#/book/${b.id}`, b.title)}</div>
    <header class="bk-hero">
      <a class="bk-cover" href="#/book/${b.id}"><img src="${POSTER(b.cover)}" alt=""></a>
      <div class="bk-id"><h1>${esc(b.title)}</h1>
        <div class="bk-by">${esc(b.author || "")}</div>
        ${where ? `<div class="bk-where">${where}</div>` : ""}</div>
    </header>
    ${live}
    ${!d.sessions.length ? `<div class="bk-empty"><p>No sittings yet. Start a session on the book’s page, or read it in Folio —
        every sitting lands here with its time, pages and chapters.</p>
        <a class="btn pri" href="#/book/${b.id}">${PLAY_ICO} Go to the book</a></div>` : `
    <div class="bk-grid stats-wrap">
      <div class="bk-lead reveal">
        ${headline}
        <div class="bk-nums">${nums.map(([v, l]) => `<div><b>${v}</b><span>${l}</span></div>`).join("")}</div>
        <section class="bk-block"><div class="section"><h2>The book, sitting by sitting</h2><span class="rule"></span></div>
          ${rsRibbon(d)}
          <div class="bk-legend">${d.sources.map(s => `<span style="--h:${RS_HUE[s.source] || RS_HUE.marquee}"><i></i>${esc(s.label)}
            <em>${s.sessions} · ${rsDur(s.minutes)}</em></span>`).join("")}${T.checkpoints ? `<span class="cp"><i></i>progress updates <em>${T.checkpoints}</em></span>` : ""}</div>
        </section>
        <section class="bk-block"><div class="section"><h2>When you read it</h2><span class="rule"></span>
          <span class="cnt">${T.days} day${T.days === 1 ? "" : "s"}</span></div>
          ${rsCalendar(d.days)}</section>
        ${d.chapters.length ? `<section class="bk-block"><div class="section"><h2>Chapter by chapter</h2><span class="rule"></span></div>
          <p class="bk-note">Time in each chapter, from Folio, and how fast it went —
            <em class="fast">quicker</em> or <em class="slow">slower</em> than your usual for this book.</p>
          ${rsChapters(d.chapters)}</section>` : ""}
      </div>
      <div class="bk-facing">
        <div class="section"><h2>Sittings</h2><span class="rule"></span><span class="cnt">${timed}${T.checkpoints ? ` + ${T.checkpoints} updates` : ""}</span></div>
        <p class="bk-note">Tap one to fix its date, length or pages.</p>
        <div class="bk-tls">${rsTimeline(d)}</div>
      </div>
    </div>`}`;
  const rerun = () => routes.bookStats(b.id);
  const more = $(".bk-chmore", view);
  if (more) more.onclick = () => { $(".bk-chs", view).classList.remove("capped"); more.remove(); };
  $$(".bk-tl", view).forEach(row => row.onclick = () => {
    const s = d.sessions.find(x => x.id === +row.dataset.sid);
    if (s) rdSessionSheet({ ...s, date: s.started_at }, { unit: "pages", mode: st.mode || "pages",
      total: bkEnd(b), chapters: b.chapters, pages: b.pages }, rerun);
  });
  rdTickTimers();
}
routes.bookStats = async id => {
  if (!id) return routes.reading("books");
  const un = deferSkeleton(`<div class="sk" style="height:180px;border-radius:18px;margin-bottom:14px"></div>${skRows(4)}`);
  const d = await screenData(`/book/${id}/stats`, un);
  if (d && seg()[0] === "book" && seg()[2] === "stats") renderBookStats(d);
};
routes.bookhc = hcid => hcid ? loadRDetail("book", `hc/${hcid}`) : routes.reading("books");
/* Matching a shelf title to Hardcover is guesswork — a workbook, a boxed set or a
   "Summary of…" can win. This is the manual override: pick the real book. */
async function rdFixMatch(it) {
  const s = sheet(`<div class="rd-menu"><div class="sh-t">Which book is it?</div>
    <div class="hint" style="padding:0 10px 8px">Matching ${esc(it.title)} — your progress,
      dates and reviews stay put.</div>
    <div id="fixlist" class="fix-list"><div class="hint" style="padding:10px">Looking…</div></div></div>`);
  const r = await api(`/book/${it.id}/matches`).catch(() => null);
  const list = $("#fixlist", s.el);
  if (!list) return;
  const rows = (r && r.results) || [];
  if (!rows.length) { list.innerHTML = `<div class="hint" style="padding:10px">No other editions found.</div>`; return; }
  list.innerHTML = rows.map((x, i) => `
    <button class="list-opt fix-opt ${x.hc_id === r.current ? "on" : ""}" data-i="${i}">
      <img class="fix-cover" src="${POSTER(x.cover)}" alt="">
      <span class="lo-name"><b>${esc(x.title)}</b>
        <i>${esc(x.author || "")}${x.year ? ` · ${x.year}` : ""}${x.pages ? ` · ${x.pages}p` : ""}</i></span>
      ${x.hc_id === r.current ? `<span class="lo-ic">${I.check}</span>` : ""}
    </button>`).join("");
  $$(".fix-opt", s.el).forEach(b => b.onclick = async () => {
    const x = rows[+b.dataset.i];
    if (x.hc_id === r.current) { s.close(); return; }
    b.disabled = true;
    const res = await api(`/book/${it.id}/rematch`, { body: { hc_id: x.hc_id } }).catch(() => null);
    s.close();
    if (!res) { toast("Couldn’t switch that one"); return; }
    toast(`Now tracking ${x.title}`);
    delete CACHE["/reading"]; delete CACHE["/reading/stats"];
    routes.book(it.id);
  });
}

/* ---- everything by an author / everything in a series ---- */
function renderBrowse(d) {
  const isA = d.by === "author";
  navHere(d.name);
  const h = d.header || {};
  const shelf = d.shelf || [], more = d.more || [];
  const meta = [shelf.length ? `${shelf.length} on your shelf` : "",
    h.books_count ? `${h.books_count} ${isA ? "titles" : "volumes"} on Hardcover` : ""]
    .filter(Boolean).join(" · ");
  const moreCard = (x, i) => `<div class="pcard rdres" data-i="${i}">
    <div class="pshot"><img class="poster" loading="lazy" src="${POSTER(x.cover)}" alt="">
      ${!isA && x.series_pos ? `<span class="rd-pos">#${x.series_pos}</span>` : ""}
      ${x._added ? `<span class="badge">${I.check}</span>`
        : x.community_rating ? `<span class="badge">${I.star} ${num(x.community_rating)}</span>` : ""}
      ${x._added ? "" : `<div class="act"><button title="Want to read" data-a="want">${I.bookmark}</button>
        <button title="Start reading now" data-a="reading">${I.eye}</button></div>`}</div>
    <span class="t">${esc(x.title)}</span>
    <div class="y">${isA ? esc(x.series || "") : esc(x.author || "")}${
      x.year ? `${isA && !x.series ? "" : " · "}${x.year}` : ""}</div>
  </div>`;
  view.innerHTML = `${crumb("#/reading", "Books")}
    <div class="brs-hero reveal">
      ${isA ? `<div class="per-face">${h.image ? `<img src="${esc(h.image)}" alt="">` : personGlyph()}</div>`
        : `<div class="brs-glyph">${SERIES_ICO}</div>`}
      <div class="brs-body"><div class="brs-kind">${isA ? "Author" : "Series"}</div>
        <h1>${esc(d.name)}</h1>
        ${meta ? `<div class="brs-meta">${meta}</div>` : ""}
        ${h.slug ? `<div class="actions"><a class="btn" target="_blank" rel="noopener"
          href="https://hardcover.app/${isA ? "authors" : "series"}/${h.slug}">Hardcover</a></div>` : ""}
      </div>
    </div>
    ${h.bio ? `<p class="overview clamp" id="ov">${esc(h.bio)}</p>` : ""}
    ${shelf.length ? `<div class="sub-h">On your shelf · ${shelf.length}</div>
      <div class="pgrid reveal">${shelf.map(x =>
        rdCard(x, "book", null, { acts: false, pos: !isA })).join("")}</div>` : ""}
    ${more.length ? `<div class="sub-h" style="margin-top:22px">${isA
        ? `More by ${esc(d.name)}` : "Rest of the series"} · ${more.length}</div>
      <div class="pgrid reveal">${more.map(moreCard).join("")}</div>` : ""}
    ${shelf.length || more.length ? "" :
      `<div class="empty">Nothing found for “${esc(d.name)}”.</div>`}`;

  if ($("#ov")) $("#ov").onclick = () => $("#ov").classList.toggle("clamp");
  $$(".rdcard", view).forEach(card => card.onclick = () => {
    location.hash = `#/book/${card.dataset.id}`;
  });
  $$(".rdres", view).forEach(card => card.onclick = async e => {
    const x = more[+card.dataset.i];
    const b = e.target.closest(".act button");
    if (!b) { location.hash = `#/book/hc/${x.hc_id}`; return; }
    b.disabled = true; sparks(b);
    const r = await api("/books/add", { body: { ...x, state: b.dataset.a } }).catch(() => null);
    if (!r) { b.disabled = false; return; }
    toast(`${x.title} — ${b.dataset.a === "reading" ? "started" : "on the shelf"}`);
    x._added = true;
    delete CACHE["/reading"]; delete CACHE["/reading/stats"];
    renderBrowse(d);
  });
}
routes.bookBrowse = async (by, raw) => {
  const name = decodeURIComponent(raw || "");
  if (!name) return routes.reading("books");
  const un = deferSkeleton(`<div class="sk" style="height:120px;border-radius:18px"></div>${skRows(1)}`);
  try {
    const d = await api(`/books/browse?by=${by}&name=${encodeURIComponent(name)}`);
    un(); if (seg()[0] === "books") renderBrowse(d);
  } catch { un(); view.innerHTML = `<div class="empty">Couldn’t load ${esc(name)}.</div>`; }
};
routes.manga = id => id ? loadRDetail("manga", id) : routes.reading("manga");

/* ---- reading sessions: start/end timed sessions, ad-hoc progress in pages or % ---- */
let RD_ACTIVE = [];
const PLAY_ICO = `<svg viewBox="0 0 24 24"><path d="m8 5.5 10 6.5-10 6.5z" fill="currentColor"/></svg>`;
const rdElapsed = t => { const m = Math.max(1, Math.round((Date.now() - new Date(t).getTime()) / 60000));
  return m < 60 ? `${m}m` : `${Math.floor(m / 60)}h ${m % 60}m`; };
// what a session's progress is counted in — chapters for manga and chapter-mode books,
// percent in % mode, pages otherwise (the toast used to say "pages" for everything)
const rdUnit = (it, n) => {
  const u = it.kind === "manga" || it.mode === "chapters" ? "chapter" : it.mode === "pct" ? "%" : "page";
  return u === "%" ? "%" : u + (n === 1 ? "" : "s");
};
function rdTickTimers() {
  clearInterval(window._rdT);
  window._rdT = setInterval(() => {
    const els = $$(".rd-el");
    if (!els.length) { clearInterval(window._rdT); return; }   // nothing live on screen
    els.forEach(el => { el.textContent = rdElapsed(el.dataset.t); });
  }, 30000);
  $$(".rd-el").forEach(el => { el.textContent = rdElapsed(el.dataset.t); });
}
/* ---- the scrubber: one thumb-sized sheet for "where am I up to?" ----
   Replaces the old number-box flows (a stepper that moved one page per tap, and a
   bare type-a-number box at session end). A big drag-anywhere bar, quick +N chips,
   a tap-to-type readout, chapter snapping with TOC titles, and — when ending a
   session — the session's own numbers (elapsed, gained, pace) right above Save. */
function rdScrubber(o) {
  const kind = o.kind, total = o.total || 0;
  // the story can end before the last printed page; `total` is already that end
  const endKnown = kind === "book" && o.pages && total && total < o.pages;
  // "Finished it" on a page you dragged to, short of the end: finished right there,
  // and the rest is back matter (saved as the book's story end)
  let moved = false, endHere = false;
  const mode = o.mode || (kind === "manga" ? "chapters" : "pages");
  const chAvail = kind === "book" && o.chapters && o.pages;
  const unit = kind === "book" ? "pages" : "chapters";
  const chOf = p => chAvail ? Math.min(o.chapters, Math.round(p / o.pages * o.chapters)) : p;
  const chToPos = c => chAvail ? Math.round(c / o.chapters * o.pages) : c;
  const pctOf = p => total ? Math.min(100, Math.round(100 * p / total)) : 0;
  let pos = Math.max(0, Math.min(o.cur || 0, total || 1e9));

  const inChapters = kind === "manga" || (mode === "chapters" && chAvail);
  const big = p => mode === "pct" && total ? pctOf(p) + "%" : String(kind === "manga" ? p : inChapters ? chOf(p) : p);
  const bigUnit = () => mode === "pct" && total ? "read" : inChapters ? "chapter" : "page";
  const sub = p => {
    if (!total) return unit;
    if (endHere) return `finished on p ${p} · the rest is back matter`;
    if (mode === "pct") return `${p} of ${total} ${unit}${endKnown ? " of story" : ""}`;
    if (kind === "book" && inChapters) {
      const t = (o.toc || [])[chOf(p) - 1];
      return `${t ? String(t).slice(0, 40) + " · " : ""}p ${p} · ${pctOf(p)}%`;
    }
    return endKnown ? `${pctOf(p)}% · story ends on p ${total}` : `of ${total} ${unit} · ${pctOf(p)}%`;
  };
  // close to the last page of a book that doesn't know where its story ends: the
  // story may well be over, so make finishing the obvious tap
  const nearEnd = p => kind === "book" && !endKnown && total && p < total && p >= total * 0.85;
  const chipDefs = kind === "manga" ? [["+1 ch", p => p + 1], ["+5 ch", p => p + 5]]
    : (mode === "chapters" && chAvail) ? [["+1 ch", p => chToPos(chOf(p) + 1)]]
    : (mode === "pct" && total) ? [["+1%", p => p + Math.max(1, Math.round(total / 100))],
        ["+5%", p => p + Math.round(total / 20)], ["+10%", p => p + Math.round(total / 10)]]
    : [["+5", p => p + 5], ["+10", p => p + 10], ["+25", p => p + 25], ["+50", p => p + 50]];
  const delta = () => {
    if (!o.session) return "";
    const dp = pos - (o.session.start_pos || 0);
    const mins = Math.max(1, Math.round((Date.now() - new Date(o.session.started_at).getTime()) / 60000));
    const pace = dp > 0 && mins >= 3 ? Math.round(dp / (mins / 60)) : null;
    return dp > 0 ? `+${dp} ${unit} in ${rdElapsed(o.session.started_at)}${pace ? ` · ≈${pace} ${unit}/hr` : ""}`
      : `drag to where you stopped`;
  };

  const readHTML = () => `<button class="scrub-big" id="scrubbig"><b id="scrubnum">${big(pos)}</b><i id="scrubunit">${bigUnit()}</i></button>
      <span class="scrub-sub" id="scrubsub">${sub(pos)}</span>`;
  const s = sheet(`<div class="scrub">
    <div class="scrub-head">
      <img class="scrub-cover" src="${POSTER(o.cover)}" alt="">
      <div class="scrub-ht"><b>${esc(o.title || "")}</b>
        ${o.session ? `<span class="rd-livechip"><span class="rd-pulse"></span><b class="rd-el" data-t="${o.session.started_at}"></b> this session</span>`
                    : `<span class="scrub-sub2">Where are you up to?</span>`}</div>
    </div>
    <div class="scrub-read" id="scrubread">${readHTML()}</div>
    ${total ? `<div class="scrub-track" id="scrubtrack" aria-label="progress">
        ${o.session && o.session.start_pos ? `<div class="scrub-mark" style="left:${pctOf(o.session.start_pos)}%"></div>` : ""}
        <div class="scrub-fill" id="scrubfill"></div>
        <div class="scrub-thumb" id="scrubthumb"></div>
      </div>` : ""}
    <div class="scrub-chips">${chipDefs.map((c, i) => `<button class="chip-btn" data-c="${i}">${c[0]}</button>`).join("")}
      ${total ? `<button class="chip-btn done" id="scrubdone">${I.check} Finished it</button>` : ""}</div>
    ${o.session ? `<div class="scrub-delta" id="scrubdelta">${delta()}</div>` : ""}
    <button class="btn pri scrub-save" id="scrubsave">${I.check} ${o.session ? "End session & save" : "Save"}</button>
    ${o.session ? `<button class="btn ghost scrub-discard" id="scrubdiscard">Discard this session</button>` : ""}
  </div>`, { cls: "scrubsheet" });

  const paint = () => {
    const n = $("#scrubnum", s.el); if (n) n.textContent = big(pos);
    const su = $("#scrubsub", s.el); if (su) su.textContent = sub(pos);
    if (total) {
      $("#scrubfill", s.el).style.width = pctOf(pos) + "%";
      $("#scrubthumb", s.el).style.left = pctOf(pos) + "%";
      $("#scrubdone", s.el).classList.toggle("on", pos >= total || endHere);
      $("#scrubdone", s.el).classList.toggle("near", !endHere && nearEnd(pos));
    }
    const dl = $("#scrubdelta", s.el); if (dl) dl.textContent = delta();
  };
  let lastShown = big(pos), lastHap = 0;
  const setPos = (p, hap = true) => {
    pos = Math.max(0, Math.min(total || 1e9, Math.round(p || 0)));
    moved = true; endHere = false;
    if (kind === "book" && mode === "chapters" && chAvail) pos = chToPos(chOf(pos));
    const shown = big(pos);
    if (hap && shown !== lastShown && Date.now() - lastHap > 40) { hapticTick(); lastHap = Date.now(); }
    lastShown = shown;
    paint();
  };
  const track = $("#scrubtrack", s.el);
  if (track) {
    const fromEvent = e => {
      const r = track.getBoundingClientRect();
      return ((e.clientX - r.left) / r.width) * total;
    };
    let drag = false;
    track.addEventListener("pointerdown", e => { drag = true;
      try { track.setPointerCapture(e.pointerId); } catch { /* synthetic */ }
      setPos(fromEvent(e)); });
    track.addEventListener("pointermove", e => { if (drag) setPos(fromEvent(e)); });
    track.addEventListener("pointerup", () => { drag = false; });
    track.addEventListener("pointercancel", () => { drag = false; });
  }
  const wireBig = () => {
    $("#scrubbig", s.el).onclick = () => {
      const cur = mode === "pct" && total ? pctOf(pos) : inChapters ? chOf(pos) : pos;
      const box = $("#scrubread", s.el);
      box.innerHTML = `<input id="scrubin" type="number" inputmode="numeric" min="0" value="${cur}">
        <span class="scrub-sub">${mode === "pct" && total ? "% read" : inChapters ? "chapter number" : "page number"}</span>`;
      const inp = $("#scrubin", s.el);
      inp.focus(); inp.select();
      const commit = () => {
        const v = +inp.value || 0;
        const p = mode === "pct" && total ? Math.round(v / 100 * total)
          : kind === "book" && inChapters ? chToPos(v) : v;
        box.innerHTML = readHTML();
        wireBig(); setPos(p, false);
      };
      inp.onblur = commit;
      inp.onkeydown = e => { if (e.key === "Enter") inp.blur(); };
    };
  };
  wireBig();
  paint();      // the track renders with no inline width — fill it before first touch
  $$(".scrub-chips [data-c]", s.el).forEach(b => b.onclick = () => {
    setPos(chipDefs[+b.dataset.c][1](pos)); sparks(b);
  });
  if ($("#scrubdone", s.el)) $("#scrubdone", s.el).onclick = e => {
    if (kind === "book" && moved && pos > 0 && pos < total && pos >= total * 0.5) {
      endHere = !endHere; paint();
    } else setPos(total);
    if (pos >= total || endHere) sparks(e.currentTarget);
  };
  $("#scrubsave", s.el).onclick = () => {
    s.close();
    o.onSave(pos, { finished: !!(total && (pos >= total || endHere) && o.state !== "finished"),
                    endHere: endHere && o.state !== "finished" });
  };
  if ($("#scrubdiscard", s.el)) $("#scrubdiscard", s.el).onclick = () => { s.close(); o.onDiscard && o.onDiscard(); };
  rdTickTimers();
}
function rdEndSession(ses, refresh) {
  const isBook = ses.kind === "book";
  rdScrubber({
    kind: ses.kind, title: ses.title, cover: ses.cover,
    total: isBook ? bkEnd(ses) : ses.chapters,
    pages: ses.pages, chapters: isBook ? ses.book_chapters : ses.chapters,
    toc: ses.toc, mode: ses.mode, state: ses.item_state,
    cur: Math.max(ses.cur ?? 0, ses.start_pos || 0),
    session: { started_at: ses.started_at, start_pos: ses.start_pos || 0 },
    onSave: async (pos, fx) => {
      const ok = await api(`/${ses.kind}/${ses.item_id}/session/end`, { body: { pos } }).then(() => true, () => false);
      if (!ok) { refresh(); return; }             // api() already said why; don't claim success
      const allSaved = !fx.finished
        || await api(`/${ses.kind}/${ses.item_id}/state`, { body: rdFinishBody(pos, fx) }).then(() => true, () => false);
      const dp = pos - (ses.start_pos || 0);
      if (allSaved) toast(`Nice session — ${rdElapsed(ses.started_at)}${dp > 0 ? ` · ${dp} ${rdUnit(ses, dp)}` : ""}${fx.finished ? " · finished!" : ""}`);
      delete CACHE["/reading"]; delete CACHE["/reading/stats"]; refresh();
    },
    onDiscard: async () => {
      const ok = await api(`/${ses.kind}/${ses.item_id}/session/end`, { body: { discard: true } }).then(() => true, () => false);
      if (ok) toast("Session discarded");
      refresh();
    },
  });
}
function paintLive(refresh) {
  const box = $("#rdlive");
  if (box) box.innerHTML = RD_ACTIVE.map(s => `
    <div class="rd-livebar" data-sid="${s.id}">
      <span class="rd-pulse"></span>
      <span class="rd-lb-t">${esc(s.title)} · <b class="rd-el" data-t="${s.started_at}"></b></span>
      <button class="btn pri" data-a="end">End</button>
      <button class="iconbtn" data-a="discard" title="Discard session">${I.x}</button>
    </div>`).join("");
  $$(".rdcard").forEach(c => c.classList.toggle("live",
    RD_ACTIVE.some(s => s.item_id === +c.dataset.id && s.kind === c.dataset.kind)));
  if (box) $$(".rd-livebar button", box).forEach(b => b.onclick = async () => {
    const ses = RD_ACTIVE.find(s => s.id === +b.closest(".rd-livebar").dataset.sid);
    if (b.dataset.a === "end") rdEndSession(ses, refresh);
    else {
      if (await ask(`Throw away this ${rdElapsed(ses.started_at)} session? Nothing from it is saved.`, "Discard session", null) !== "primary") return;
      const ok = await api(`/${ses.kind}/${ses.item_id}/session/end`, { body: { discard: true } }).then(() => true, () => false);
      if (ok) toast("Session discarded");
      refresh(); }
  });
  rdTickTimers();
}

/* fill-in-dates wizard: steps through titles missing read dates (imports carry a
   Goodreads finish date at best — Goodreads never exports start dates) */
function rdNeedsDates(it) {
  const s10 = v => (v || "").slice(0, 10);
  if (it.state === "reading") return !it.started_at;
  if (it.state === "finished")
    return !it.finished_at || !it.started_at || s10(it.started_at) === s10(it.finished_at);
  return false;
}
function rdDatesWizard(items, kind, refresh, allItems) {
  let i = 0, saved = 0;
  const s = sheet(`<div class="rd-sheet rdw"><div id="rdwbody"></div></div>`);
  const s10 = v => (v || "").slice(0, 10);
  // reading-order inference: you probably started this book around the time you
  // finished the previous one. Recomputed each step so saves refine later guesses.
  const guessStart = it => {
    const pool = (allItems || items).filter(x => x !== it && x.finished_at).map(x => s10(x.finished_at));
    const anchor = it.state === "finished" ? s10(it.finished_at) : null;
    const before = anchor ? pool.filter(f => f <= anchor) : pool;
    if (!before.length) return "";
    const g = before.sort().pop();
    if (!anchor) return g;                       // currently-reading: latest finish overall
    // clamp: don't claim a single book took more than ~60 days
    const lo = new Date(anchor + "T00:00"); lo.setDate(lo.getDate() - 60);
    const loS = `${lo.getFullYear()}-${String(lo.getMonth() + 1).padStart(2, "0")}-${String(lo.getDate()).padStart(2, "0")}`;
    return g > loS ? g : loS;
  };
  const step = () => {
    if (i >= items.length) {
      toast(saved ? `Dates saved for ${saved} title${saved > 1 ? "s" : ""}` : "All done");
      s.close(); if (saved) refresh(); return;
    }
    const it = items[i];
    let startVal = s10(it.started_at) === s10(it.finished_at) ? "" : s10(it.started_at);
    const guessed = !startVal && (startVal = guessStart(it));
    $("#rdwbody", s.el).innerHTML = `
      <div class="rd-top"><img src="${POSTER(it.cover)}" alt="">
        <div class="rd-meta"><b>${esc(it.title)}</b>
          <span>${kind === "book" ? esc(it.author || "") : `<span class="o-chip">${esc(it.origin || "manga")}</span>`}</span>
          <span class="hint">${it.state === "finished" ? "When did you read it?" : "When did you start it?"}</span></div></div>
      <div class="rdw-dates">
        <label>Started${guessed ? `<i class="rdw-g">best guess</i>` : ""}<input type="date" id="rdws"
          value="${startVal}" max="${nowStamp().slice(0, 10)}" ${guessed ? 'data-guess="1"' : ""}></label>
        ${it.state === "finished" ? `<label>Finished<input type="date" id="rdwf"
          value="${s10(it.finished_at)}" max="${nowStamp().slice(0, 10)}"></label>` : ""}</div>
      <div class="rdw-nav">
        <button class="btn ghost" id="rdwskip">Skip</button>
        <span class="hint">${i + 1} of ${items.length}</span>
        <button class="btn pri" id="rdwsave">${I.check} Save${i + 1 < items.length ? " & next" : ""}</button>
      </div>`;
    $("#rdwskip", s.el).onclick = () => { i++; step(); };
    $("#rdwsave", s.el).onclick = async () => {
      const body = {};
      const sv = $("#rdws", s.el).value, fv = $("#rdwf", s.el)?.value;
      if (sv) body.started_at = sv;
      if (fv) body.finished_at = fv;
      if (Object.keys(body).length) {
        const ok = await api(`/${kind}/${it.id}/state`, { body }).then(() => true, () => false);
        if (!ok) return;                         // api() said why; stay here so it can be retried
        Object.assign(it, body); saved++;
        delete CACHE["/reading"]; delete CACHE["/reading/stats"];
      }
      i++; step();
    };
  };
  step();
}

/* shelf view state: sort + filters (author / series / genre / origin), per session */
let RD_VIEW = { sort: "recent", author: "", series: "", genre: "", origin: "" };
let RD_SEARCH = {};   // {tab, q, results} — survives soft re-renders of the shelf
const titleSeries = t => ((t || "").match(/\(([^,()#]+?),? *#?\d+\)\s*$/) || [])[1] || "";
// prefer the canonical series stored on the item (resolved from Open Library, shared
// across all volumes) over the flaky "(Series, #N)" title suffix
const seriesOf = it => (typeof it === "string" ? titleSeries(it)
  : (it.series || titleSeries(it.title)));
const stripArticle = t => (t || "").replace(/^(the|a|an)\s+/i, "");
function rdApplyView(arr, kind) {
  const v = RD_VIEW;
  let out = arr.filter(it =>
    (!v.author || kind !== "book" || it.author === v.author) &&
    (!v.series || kind !== "book" || seriesOf(it) === v.series) &&
    (!v.origin || kind !== "manga" || it.origin === v.origin) &&
    (!v.genre || (it.genres || "").split(",").includes(v.genre)));
  const by = {
    title: (a, b) => stripArticle(a.title).localeCompare(stripArticle(b.title)),
    author: (a, b) => (a.author || "~").localeCompare(b.author || "~") ||
      stripArticle(a.title).localeCompare(stripArticle(b.title)),
    year: (a, b) => (b.year || 0) - (a.year || 0),
    len: (a, b) => ((b.pages ?? b.chapters) || 0) - ((a.pages ?? a.chapters) || 0),
    rating: (a, b) => (b.rating || 0) - (a.rating || 0),
    finished: (a, b) => (b.finished_at || "").localeCompare(a.finished_at || ""),
  }[v.sort];
  if (by) out = out.slice().sort(by);
  return out;
}
const FILTER_ICO = `<svg viewBox="0 0 24 24"><path d="M4 5.5h16l-6.2 7v6l-3.6-2.2v-3.8z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg>`;
const GROUP_ICO = `<svg viewBox="0 0 24 24"><path d="m12 3.5 8.5 4.6-8.5 4.6-8.5-4.6z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><path d="m4.5 12.6 7.5 4 7.5-4M4.5 16.6l7.5 4 7.5-4" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg>`;
function rdDims(all, kind) {
  const uniq = f => [...new Set(all.map(f).filter(Boolean))].sort();
  return {
    authors: kind === "book" ? uniq(x => x.author) : [],
    series: kind === "book" ? uniq(x => seriesOf(x)) : [],
    genres: [...new Set(uniq(x => x.genres).flatMap(g => g.split(",")).filter(Boolean))].sort(),
    origins: kind === "manga" ? uniq(x => x.origin) : [],
    years: uniq(x => x.year),
    rated: all.some(x => x.rating),
  };
}
const GROUP_LABELS = { status: "Status", author: "Author", series: "Series",
  genre: "Genre", origin: "Origin", year: "Year", rating: "My rating" };
function rdToolbar(all, kind) {
  const dm = rdDims(all, kind);
  const filters = [["author", dm.authors], ["series", dm.series],
                   ["origin", dm.origins], ["genre", dm.genres]].filter(([, o]) => o.length > 1);
  const active = filters.filter(([k]) => RD_VIEW[k]).length;
  const group = RD_VIEW.group || "status";
  const groupable = rdGroupOptions(dm, kind).length > 1;
  return `<div class="rd-tools">
    <select id="rdsort">${[["recent", "Recent"], ["title", "Title A–Z"],
      ...(kind === "book" ? [["author", "Author"]] : []), ["year", "Year"],
      ["len", kind === "book" ? "Pages" : "Chapters"], ["rating", "My rating"],
      ["finished", "Date finished"]].map(([v, l]) =>
      `<option value="${v}" ${RD_VIEW.sort === v ? "selected" : ""}>${l}</option>`).join("")}</select>
    ${filters.length ? `<button class="rd-tbtn ${active ? "on" : ""}" id="rdfilter">
      ${FILTER_ICO}<span>Filter${active ? ` · ${active}` : ""}</span></button>` : ""}
    ${groupable ? `<button class="rd-tbtn ${group !== "status" ? "on" : ""}" id="rdgroup">
      ${GROUP_ICO}<span>${group !== "status" ? GROUP_LABELS[group] : "Group"}</span></button>` : ""}
  </div>`;
}
function rdGroupOptions(dm, kind) {
  return [["status", "Status"],
    ...(dm.authors.length > 1 ? [["author", "Author"]] : []),
    ...(dm.series.length ? [["series", "Series"]] : []),
    ...(dm.genres.length > 1 ? [["genre", "Genre"]] : []),
    ...(dm.origins.length > 1 ? [["origin", "Origin"]] : []),
    ...(dm.years.length > 1 ? [["year", "Year"]] : []),
    ...(dm.rated ? [["rating", "My rating"]] : [])];
}
function rdFilterSheet(all, kind, apply) {
  const dm = rdDims(all, kind);
  const sel = (key, label, opts) => opts.length > 1 ? `<label class="rdf-row">${label}
    <select data-f="${key}"><option value="">All</option>${opts.map(o =>
      `<option ${o === RD_VIEW[key] ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></label>` : "";
  const s = sheet(`<div class="rd-fsheet"><div class="sh-t">${FILTER_ICO} Filter</div>
    ${sel("author", "Author", dm.authors)}
    ${sel("series", "Series", dm.series)}
    ${sel("origin", "Origin", dm.origins)}
    ${sel("genre", "Genre", dm.genres)}
    <div class="rdw-nav"><button class="btn ghost" id="rdfclear">Clear all</button>
      <button class="btn pri" id="rdfdone">${I.check} Done</button></div></div>`);
  $$("select[data-f]", s.el).forEach(el => el.onchange = () => {
    RD_VIEW[el.dataset.f] = el.value; apply();   // live — shelf updates behind the sheet
  });
  $("#rdfclear", s.el).onclick = () => {
    ["author", "series", "origin", "genre"].forEach(k => { RD_VIEW[k] = ""; });
    $$("select[data-f]", s.el).forEach(el => { el.value = ""; });
    apply();
  };
  $("#rdfdone", s.el).onclick = s.close;
}
function rdGroupSheet(all, kind, apply) {
  const opts = rdGroupOptions(rdDims(all, kind), kind);
  const cur = RD_VIEW.group || "status";
  const s = sheet(`<div class="rd-fsheet"><div class="sh-t">${GROUP_ICO} Group by</div>
    <div class="rd-menu">${opts.map(([v, l]) => `
      <button class="list-opt ${cur === v ? "on" : ""}" data-g="${v}">
        <span class="lo-ic">${cur === v ? I.check : ""}</span><span class="lo-name">${l}</span></button>`).join("")}
    </div></div>`);
  $$("[data-g]", s.el).forEach(b => b.onclick = () => {
    RD_VIEW.group = b.dataset.g; s.close(); apply();
  });
}
// Books / Manga / Stats are one screen: swap in place, but keep the URL honest so a
// reload (or Back from a book) lands on the same tab
function wireReadingTabs() {
  $$(".tabs.rdtabs button", view).forEach(b => b.onclick = () => {
    history.replaceState(history.state, "", `#/reading/${b.dataset.t}`);
    routes.reading(b.dataset.t);
  });
}
function readingTabs(tab, f) {
  const pills = [];
  if (f.books) pills.push(["books", "Books"]);
  if (f.manga) pills.push(["manga", "Manga"]);
  pills.push(["stats", "Stats"]);
  return pills.length > 1 ? `<div class="tabs rdtabs">${pills.map(([t, l]) =>
    `<button data-t="${t}" class="${tab === t ? "on" : ""}">${l}</button>`).join("")}</div>` : "";
}
function renderReading(d, tab, animate = true) {
  navHere(tab === "books" ? "Books" : "Manga");
  const f = (ME && ME.features) || {};
  const both = f.books && f.manga;
  if (!f[tab]) tab = f.books ? "books" : "manga";
  const kind = tab === "books" ? "book" : "manga";
  const dd = d[tab];
  const rv = animate ? "reveal" : "";
  const section = (title, arr, sec) => arr.length
    ? (sec === "reading"
      ? `<div class="sub-h">${title} · ${arr.length}</div><div class="rd-biggrid ${rv}">${arr.map(x =>
          rdBigCard(x, kind)).join("")}</div>`
      : `<div class="sub-h">${title} · ${arr.length}</div><div class="pgrid ${rv}">${arr.map(x =>
          rdCard(x, kind, sec || x.state)).join("")}</div>`) : "";
  ["paused", "dnf"].forEach(k => { dd[k] = dd[k] || []; });     // older server: no such shelves
  const allShelf = [...dd.reading, ...dd.want, ...dd.paused, ...dd.finished, ...dd.dnf];
  const group = RD_VIEW.group || "status";
  const sectionsHtml = group === "status"
    ? section("Reading now", rdApplyView(dd.reading, kind), "reading")
      + section("Want to read", rdApplyView(dd.want, kind), "want")
      + section("Paused", rdApplyView(dd.paused || [], kind), "paused")
      + section("Finished", rdApplyView(dd.finished, kind), "finished")
      + section("Didn’t finish", rdApplyView(dd.dnf || [], kind), "dnf")
    : (() => {
      const keyFn = {
        author: x => x.author || "Unknown author",
        series: x => seriesOf(x) || "No series",
        genre: x => (x.genres || "").split(",")[0] || "No genre",
        origin: x => x.origin || "other",
        year: x => x.year || 0,
        rating: x => x.rating || 0,
      }[group];
      const m = new Map();
      rdApplyView(allShelf, kind).forEach(x => {
        const k = keyFn(x); if (!m.has(k)) m.set(k, []); m.get(k).push(x); });
      let keys = [...m.keys()];
      if (group === "year" || group === "rating") keys.sort((a, b) => b - a);
      else keys.sort((a, b) => String(a).localeCompare(String(b)));
      return keys.map(k => section(
        group === "rating" ? (k ? `★ ${k}/10` : "Unrated")
        : group === "year" ? (k || "Unknown year") : esc(String(k)),
        m.get(k), null)).join("");
    })();
  view.innerHTML = `${libHeadHTML("reading")}
    ${readingTabs(tab, f)}
    <div id="rdlive"></div>
    <div class="rd-search"><input id="rdq" type="search" enterkeyhint="search"
        placeholder="${tab === "books" ? "Search books to add" : "Search manga, manhwa, manhua"}">
      <button class="btn" id="rdgo">${I.plus} Add</button></div>
    <div id="rdresults"></div>
    ${(() => { const n = [...dd.reading, ...dd.finished].filter(rdNeedsDates).length;
      return n ? `<div class="rd-banner"><span><svg viewBox="0 0 24 24"><rect x="3.5" y="5" width="17" height="15" rx="2.4" fill="none" stroke="currentColor" stroke-width="1.9"/><path d="M8 3v4M16 3v4M3.5 10.3h17" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>
        ${n} title${n > 1 ? "s are" : " is"} missing read dates — they power your stats</span>
        <button class="btn pri" id="rddates">Fill in</button></div>` : ""; })()}
    ${allShelf.length > 3 ? rdToolbar(allShelf, kind) : ""}
    ${sectionsHtml}
    ${allShelf.length ? (rdApplyView(allShelf, kind).length ? "" :
      `<div class="empty">Nothing matches those filters.</div>`) :
      `<div class="empty">Nothing on the shelf yet — search above to add your first ${tab === "books" ? "book" : "series"}.</div>`}`;

  // hard = refetch everything; soft = redraw from local data (modals & quick actions
  // patch items in place, so closing a sheet never reloads the library)
  const hard = () => { delete CACHE["/reading"]; delete CACHE["/reading/stats"]; routes.reading(tab); };
  const SHELVES = ["reading", "want", "paused", "finished", "dnf"];
  const regroup = it => {
    SHELVES.forEach(k => { const i = dd[k].indexOf(it); if (i > -1) dd[k].splice(i, 1); });
    if (SHELVES.includes(it.state)) dd[it.state].unshift(it);
  };
  const soft = () => { renderReading(d, tab, false); paintLive(hard); };
  const vw = { soft, hard, regroup };
  if ($("#rddates")) $("#rddates").onclick = () =>
    rdDatesWizard([...dd.reading, ...dd.finished].filter(rdNeedsDates), kind, soft,
      [...dd.reading, ...dd.want, ...dd.finished]);
  if ($("#rdsort")) $("#rdsort").onchange = () => { RD_VIEW.sort = $("#rdsort").value; soft(); };
  if ($("#rdfilter")) $("#rdfilter").onclick = () => rdFilterSheet(allShelf, kind, soft);
  if ($("#rdgroup")) $("#rdgroup").onclick = () => rdGroupSheet(allShelf, kind, soft);
  wireLibHead("reading"); wireReadingTabs();

  const addResult = async (x, state, btn) => {
    if (btn) { btn.disabled = true; sparks(btn); }
    const r = await api(tab === "books" ? "/books/add" : "/manga/add",
      { body: { ...x, state } }).catch(() => null);
    if (!r) { if (btn) btn.disabled = false; return; }
    toast(`${x.title} — ${state === "reading" ? "started" : state === "finished" ? "marked finished" : "on the shelf"}`);
    x._added = true;
    delete CACHE["/reading/stats"];
    dd[state].unshift({
      id: r.id, title: x.title, cover: x.cover, year: x.year, state,
      progress: state === "finished" ? (x.pages || x.chapters || 0) : 0, rating: null,
      finished_at: null, started_at: state === "reading" ? nowStamp() : null,
      ...(tab === "books"
        ? { hc_id: x.hc_id, author: x.author, pages: x.pages, series: x.series || "",
            community_rating: x.community_rating, genres: x.genres || "" }
        : { chapters: x.chapters, volumes: x.volumes, status: x.status, origin: x.origin,
            genres: Array.isArray(x.genres) ? x.genres.join(",") : (x.genres || "") }),
    });
    soft();   // search box + results are restored by renderReading via RD_SEARCH
  };
  const resultMenu = x => {
    const link = tab === "books"
      ? `https://www.goodreads.com/search?q=${encodeURIComponent(x.title + " " + (x.author || ""))}`
      : `https://anilist.co/manga/${x.id}`;
    const s = sheet(`<div class="rd-menu"><div class="sh-t">${esc(x.title)}</div>
      <button class="list-opt" data-a="detail"><span class="lo-ic">${BOOK_ICO}</span><span class="lo-name">View details</span></button>
      <button class="list-opt" data-a="want"><span class="lo-ic">${I.bookmark}</span><span class="lo-name">Want to read</span></button>
      <button class="list-opt" data-a="reading"><span class="lo-ic">${I.eye}</span><span class="lo-name">Start reading now</span></button>
      <button class="list-opt" data-a="finished"><span class="lo-ic">${I.check}</span><span class="lo-name">I’ve read this — add as finished</span></button>
      <a class="list-opt" href="${link}" target="_blank" rel="noopener"><span class="lo-ic">${I.globe}</span><span class="lo-name">Open on ${tab === "books" ? "Goodreads" : "AniList"}</span></a></div>`);
    $$(".list-opt[data-a]", s.el).forEach(b => b.onclick = () => {
      s.close();
      if (b.dataset.a === "detail")
        location.hash = tab === "books" ? `#/book/hc/${x.hc_id}` : `#/manga/${x.id}`;
      else addResult(x, b.dataset.a);
    });
  };
  const KEBAB = `<svg viewBox="0 0 24 24"><circle cx="12" cy="5.2" r="1.9" fill="currentColor"/><circle cx="12" cy="12" r="1.9" fill="currentColor"/><circle cx="12" cy="18.8" r="1.9" fill="currentColor"/></svg>`;
  const paintResults = results => {
    $("#rdresults").innerHTML = results.length ? `<div class="sub-h">Results</div>
      <div class="pgrid reveal">${results.map((x, i) => `
        <div class="pcard rdres" data-i="${i}">
          <div class="pshot"><img class="poster" loading="lazy" src="${POSTER(x.cover)}" alt="">
            ${x._added ? `<span class="badge">${I.check}</span>`
              : (x.community_rating || x.score) ? `<span class="badge">${I.star} ${x.community_rating || x.score}</span>` : ""}
            <div class="act">${x._added ? "" : `<button title="Want to read" data-a="want">${I.bookmark}</button>
              <button title="Start now" data-a="reading">${I.eye}</button>`}
              <button title="More" data-a="menu">${KEBAB}</button></div></div>
          <span class="t">${esc(x.title)}</span>
          <div class="y">${tab === "books" ? esc(x.author || "") : `<span class="o-chip">${esc(x.origin)}</span>`}${x.year ? ` · ${x.year}` : ""}</div>
        </div>`).join("")}</div>`
      : `<div class="empty">No matches for “${esc(RD_SEARCH.q)}”.</div>`;
    $$(".rdres", view).forEach(card => card.onclick = e => {
      const x = results[+card.dataset.i];
      const b = e.target.closest(".act button");
      if (!b) {   // tap the card itself → full detail page
        location.hash = tab === "books" ? `#/book/hc/${x.hc_id}` : `#/manga/${x.id}`;
        return;
      }
      if (b.dataset.a === "menu") resultMenu(x);
      else addResult(x, b.dataset.a, b);
    });
  };
  const doSearch = async () => {
    const q = $("#rdq").value.trim(); if (!q) return;
    $("#rdresults").innerHTML = `<div class="hint" style="margin:10px 0">Searching…</div>`;
    const r = await api(`/${tab === "books" ? "books" : "manga"}/search?q=${encodeURIComponent(q)}`, { quiet: true }).catch(() => null);
    if ($("#rdq")?.value.trim() !== q) return;   // stale response — user kept typing
    if (!r) {
      RD_SEARCH = {};
      $("#rdresults").innerHTML = `<div class="empty">Couldn’t search — try again in a moment.</div>`;
      return;
    }
    RD_SEARCH = { tab, q, results: r.results };
    paintResults(r.results);
  };
  $("#rdgo").onclick = doSearch;
  $("#rdq").onkeydown = e => { if (e.key === "Enter") doSearch(); };
  let qTimer;
  $("#rdq").oninput = () => {                    // search as you type
    clearTimeout(qTimer);
    const v = $("#rdq").value.trim();
    if (!v) { RD_SEARCH = {}; $("#rdresults").innerHTML = ""; return; }
    if (v.length < 3) return;
    qTimer = setTimeout(() => { if (v !== RD_SEARCH.q) doSearch(); }, 500);
  };
  if (RD_SEARCH.tab === tab && RD_SEARCH.q) {    // survive soft re-renders
    $("#rdq").value = RD_SEARCH.q;
    paintResults(RD_SEARCH.results || []);
  } else if (RD_SEARCH.tab !== tab) RD_SEARCH = {};

  $$(".rdcard", view).forEach(card => {
    const it = allShelf.find(x => x.id === +card.dataset.id);
    card.onclick = e => {
      const b = e.target.closest(".act button, .punch");
      e.preventDefault();
      if ((!b && e.target.closest(".pbar")) || (b && b.dataset.a === "log")) {   // bar or ✎ = update progress here
        rdScrubber({ kind, title: it.title, cover: it.cover,
          total: kind === "book" ? bkEnd(it) : it.chapters,
          pages: it.pages, chapters: it.chapters, mode: it.mode,
          cur: it.progress || 0, state: it.state, session: null,
          onSave: (p, fx) => {
            delete CACHE["/reading/stats"];
            const body = fx.finished ? rdFinishBody(p, fx) : { progress: p };
            api(`/${kind}/${it.id}/state`, { body }).catch(() => hard());
            it.progress = p;
            if (fx.finished) { it.state = "finished";
              if (!it.finished_at) it.finished_at = nowStamp(); regroup(it); }
            soft();
          } });
        return;
      }
      if (!b) { location.hash = kind === "book" ? `#/book/${it.id}` : `#/manga/${it.id}`; return; }
      const a = b.dataset.a;
      const total = kind === "book" ? bkEnd(it) : it.chapters;
      if (a === "none") {                        // remove: instant, with the way back
        const snap = { state: it.state, progress: it.progress, rating: it.rating, mode: it.mode,
          started_at: it.started_at, finished_at: it.finished_at };
        api(`/${kind}/${it.id}/state`, { body: { state: "none" } }).catch(() => hard());
        it.state = "none"; regroup(it); soft();
        undoToast(`Removed ${it.title}`, () => {
          Object.assign(it, snap); regroup(it); soft();
          api(`/${kind}/${it.id}/restore`, { body: snap }).catch(() => hard());
        });
        return;
      }
      const body = a === "plus" ? (kind === "book" && it.mode === "chapters" && it.chapters && it.pages
          ? { progress: Math.min(it.pages, Math.round((rdChOf(it) + 1) / it.chapters * it.pages)) }
          : { progress: Math.min(total || 1e9, (it.progress || 0) + 1) })
        : a === "finish" ? { state: "finished", progress: total || it.progress }
        : a === "start" ? { state: "reading" } : { state: "none" };
      if (a === "plus" || a === "finish") sparks(b);
      delete CACHE["/reading/stats"];
      api(`/${kind}/${it.id}/state`, { body }).then(() => {
        if (a === "plus") { it.progress = body.progress; soft();
        } else {
          if (a === "finish") { it.state = "finished"; it.progress = total || it.progress;
            if (!it.finished_at) it.finished_at = nowStamp();
            if (!it.started_at) it.started_at = it.finished_at; }
          else if (a === "start") { it.state = "reading"; if (!it.started_at) it.started_at = nowStamp(); }
          else it.state = "none";
          regroup(it); soft();
        }
      }).catch(() => hard());
    };
  });
}
function renderReadingStats(d, animate = true) {
  navHere("Reading");
  const f = (ME && ME.features) || {};
  const rv = animate ? "reveal" : "";
  const tile = (cls, hue, v, l, sub) =>
    `<div class="tile ${cls}" style="--tc:var(--c-${hue})"><div class="v">${v}</div>
      <div class="l">${l}</div>${sub ? `<div class="sub">${sub}</div>` : ""}</div>`;
  const monLabel = ym => { const [y, mo] = ym.split("-"); return MONTHS[+mo - 1] + " " + y; };
  const dayLabel = ds => fmtDate(ds).replace(/, \d+$/, "");
  const hourLabel = h => h === 0 ? "12a" : h < 12 ? h + "a" : h === 12 ? "12p" : (h - 12) + "p";

  const block = (name, s, unit) => {
    if (!s) return "";
    const T = s.totals;
    if (!T.all && !T.sessions && !s.finished.all)
      return `<div class="sub-h">${name}</div><div class="empty">No ${unit} logged yet — start a session or punch some progress.</div>`;
    // last-24-months line, padded with zero months
    const months = [];
    for (let i = 23; i >= 0; i--) { const dt = new Date(); dt.setDate(1); dt.setMonth(dt.getMonth() - i);
      months.push(`${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}`); }
    const byM = Object.fromEntries(s.monthly);
    const mVals = months.map(m => byM[m] || 0);
    const daily = s.daily30 || [];
    const clockOn = s.clock && s.clock.some(v => v);
    const ratings = Object.entries(s.rating_hist || {});
    return `
    <div class="sub-h" style="margin-top:26px">${name}</div>
    <div class="tiles ${rv}">
      ${tile("big", "amber", `${T.month.toLocaleString()}<small class="unit">${unit} / 30d</small>`,
        `${unit} this month`, `${T.week} this week · ${T.all.toLocaleString()} all-time${T.hours_month ? ` · ${T.hours_month}h in sessions` : ""}`)}
      ${tile("", "blue", s.finished.year, `finished this year`, `${s.finished.all} all-time · ${s.reading_now} in progress`)}
      ${tile("", "green", `${s.streak.current}<small class="unit">day${s.streak.current === 1 ? "" : "s"}</small>`, "reading streak", `best ${s.streak.longest} day${s.streak.longest === 1 ? "" : "s"}`)}
      ${s.pace ? tile("", "violet", `${s.pace}<small class="unit">${unit}/hr</small>`, "reading pace",
          s.avg_session_min ? `avg session ${s.avg_session_min} min · ${T.timed_sessions} timed` : "")
        : tile("", "violet", T.sessions, "progress updates", `${T.timed_sessions} timed sessions`)}
    </div>
    <div class="chart ${rv}"><div class="ch-head"><h3>Last 30 days</h3>
      <span class="ch-badge">${T.month.toLocaleString()} ${unit}</span></div>
      ${colBar(daily.map(([ds, v], i) => ({ label: dayLabel(ds), xlabel: i % 5 === 0 ? ds.slice(8) : "",
        v, color: "var(--c-amber)" })), unit)}</div>
    ${mVals.filter(Boolean).length > 1 ? `<div class="chart ${rv}"><div class="ch-head"><h3>Month by month</h3>
      <span class="ch-badge">${mVals.reduce((a, b) => a + b, 0).toLocaleString()} in 24 mo</span></div>
      <div class="sub">${unit} · drag across to read any month</div>
      ${lineChart(months, mVals, { yearMarks: true, series: unit, labelFmt: monLabel, valFmt: v => `${v} ${unit}` })}</div>` : ""}
    ${clockOn ? `<div class="chart ${rv}"><div class="ch-head"><h3>Reading clock</h3></div>
      <div class="sub">minutes in timed sessions by hour of day</div>
      ${colBar(s.clock.map((v, h) => ({ label: hourLabel(h), xlabel: h % 6 === 0 ? hourLabel(h) : "",
        v, color: "var(--c-blue)" })), "min")}</div>` : ""}
    <div class="statcols ${rv}">
      ${s.fastest ? tile("stat-rec", "orange", `${s.fastest.days}<small class="unit">days</small>`, "fastest finish", esc(s.fastest.title)) : ""}
      ${s.longest ? tile("stat-rec", "pink", `${s.longest.units.toLocaleString()}<small class="unit">${unit}</small>`, "longest finished", esc(s.longest.title)) : ""}
      ${s.big_day ? tile("stat-rec", "aqua", `${s.big_day.units}<small class="unit">${unit}</small>`, "biggest day", fmtDate(s.big_day.date)) : ""}
    </div>
    ${ratings.length ? `<div class="chart ${rv}"><div class="ch-head"><h3>Your ratings</h3></div>
      ${colBar(Array.from({ length: 10 }, (_, i) => ({ label: `${i + 1}/10`, xlabel: String(i + 1),
        v: s.rating_hist[i + 1] || 0, color: "var(--c-amber)" })))}</div>` : ""}`;
  };
  view.innerHTML = `${libHeadHTML("reading")}${readingTabs("stats", f)}
    <div class="stats-wrap" id="rdstats">
    ${f.books ? goalCard(d.goal, rv) : ""}
    ${f.books ? block("Books", d.books, "pages") : ""}
    ${f.manga ? block("Manga", d.manga, "chapters") : ""}</div>`;
  wireLibHead("reading"); wireReadingTabs();
  if ($("#rdgoal")) $("#rdgoal").onclick = () => goalSheet(d.goal, () => {
    delete CACHE["/reading/stats"]; routes.reading("stats"); });
  wireStats($("#rdstats"));
}

/* ---------- yearly reading goal (opt-in, books per year) ----------
   A ring, a count and one encouraging line. Wording is deliberately neutral: there is
   no "behind" — not-there-yet just says how many are left and the pace that gets there. */
function goalLine(g) {
  if (g.done >= g.target) return ["Goal reached", g.done > g.target
    ? `${g.done - g.target} past it — the rest are a bonus` : "Every book from here is a bonus"];
  const per = g.per_month ? `about ${g.per_month < 1 ? "one every " + Math.round(1 / g.per_month) + " months"
    : (g.per_month % 1 ? g.per_month.toFixed(1) : g.per_month) + " a month"} from here` : "";
  if (g.status === "ahead") return ["Ahead of pace", `${g.left} to go${per ? " · " + per : ""}`];
  if (g.status === "on_pace") return ["On pace", `${g.left} to go${per ? " · " + per : ""}`];
  return [`${g.left} to go`, per || "the year’s not over yet"];
}
function goalCard(g, rv = "") {
  if (!g) return "";
  if (!g.target) return `<button class="rgoal empty ${rv}" id="rdgoal">
      <svg class="rg-ring" viewBox="0 0 120 120" aria-hidden="true">
        <circle cx="60" cy="60" r="48" class="rg-track" stroke-dasharray="4 8"/>
        <path d="M60 46v28M46 60h28" class="rg-plus"/></svg>
      <span class="rg-txt"><span class="rg-k">${g.year} reading goal</span>
        <b>Set a yearly goal</b>
        <i>Optional — how many books you’d like to finish. ${g.done ? `${g.done} so far this year.` : ""}</i></span>
      <span class="rg-go">${I.chevR}</span></button>`;
  const C = 2 * Math.PI * 48, pct = Math.min(1, g.done / g.target);
  const exp = Math.min(1, (g.expected || 0) / g.target), ang = exp * 2 * Math.PI - Math.PI / 2;
  const [head, sub] = goalLine(g);
  const met = g.done >= g.target;
  return `<div class="rgoal ${met ? "met" : ""} ${rv}">
    <svg class="rg-ring" viewBox="0 0 120 120" role="img"
      aria-label="${g.done} of ${g.target} books read in ${g.year}">
      <circle cx="60" cy="60" r="48" class="rg-track"/>
      <circle cx="60" cy="60" r="48" class="rg-arc" transform="rotate(-90 60 60)"
        stroke-dasharray="${C.toFixed(1)}" style="--off:${(C * (1 - pct)).toFixed(1)};--c:${C.toFixed(1)}"/>
      ${!met && exp > 0 && exp < 1 ? `<circle class="rg-pace" r="3.4"
        cx="${(60 + 48 * Math.cos(ang)).toFixed(1)}" cy="${(60 + 48 * Math.sin(ang)).toFixed(1)}"><title>an even pace is here today</title></circle>` : ""}
      <text x="60" y="62" class="rg-n">${g.done}</text>
      <text x="60" y="80" class="rg-of">of ${g.target}</text></svg>
    <div class="rg-txt"><span class="rg-k">${g.year} reading goal</span>
      <b>${esc(head)}</b><i>${esc(sub)}</i>
      <span class="rg-meta">${g.done} of ${g.target} books</span></div>
    <button class="iconbtn rg-edit" id="rdgoal" aria-label="Edit reading goal">${I.edit}</button></div>`;
}
// where a book's story ends, before the acknowledgments / notes / index. Folio finds it in
// the epub on its own; this is for paper books, or when Folio got it wrong.
function storyEndSheet(it, onSaved) {
  const cur = it.story_end || "";
  const s = sheet(`<div class="sh-t">Where the story ends</div>
    <p class="hint" style="margin:0 0 12px">The last page of the story itself, before the acknowledgments,
      notes, index or a preview of the next book. Progress, finish forecasts and pages read
      count to here, not to page ${it.pages}.</p>
    <label class="rg-in"><span>Last page of the story</span>
      <input type="number" id="sepg" min="1" max="${it.pages}" inputmode="numeric" value="${cur}" placeholder="e.g. ${Math.round(it.pages * .94)}"></label>
    <button class="btn pri" id="sesave">${I.check} Save</button>
    ${it.story_end_by === "you" ? `<button class="btn ghost" id="seclear">Forget it — ${
      "use Folio’s, or the last page"}</button>` : ""}`, { cls: "rg-sheet" });
  const inp = $("#sepg", s.el);
  setTimeout(() => inp.focus(), 260);
  const save = async end_page => {
    const r = await api(`/book/${it.id}/end`, { body: { end_page } }).catch(() => null);
    if (!r) return;
    s.close();
    toast(r.story_end ? `Story ends on p. ${r.story_end}` : "Counting to the last page");
    onSaved && onSaved(r);
  };
  $("#sesave", s.el).onclick = () => {
    const n = parseInt(inp.value, 10);
    if (!(n >= 1 && n <= it.pages)) { toast(`Pick a page between 1 and ${it.pages}`); inp.focus(); return; }
    save(n);
  };
  inp.onkeydown = e => { if (e.key === "Enter") $("#sesave", s.el).click(); };
  if ($("#seclear", s.el)) $("#seclear", s.el).onclick = () => save(null);
}
// set / change / clear the goal — shared by the stats screen and Settings
function goalSheet(g, onSaved) {
  const cur = (g && g.target) || "";
  const s = sheet(`<div class="sh-t">${(g && g.year) || new Date().getFullYear()} reading goal</div>
    <p class="hint" style="margin:0 0 12px">How many books you’d like to finish this year. Just for you —
      it shows as a ring on your reading stats, and reaching it gets a moment.</p>
    <div class="rg-chips">${[12, 24, 36, 52].map(n =>
      `<button type="button" class="lead-chip ${+cur === n ? "on" : ""}" data-n="${n}">${n}</button>`).join("")}</div>
    <label class="rg-in"><span>Books this year</span>
      <input type="number" id="rgnum" min="1" max="1000" inputmode="numeric" value="${cur}" placeholder="e.g. 24"></label>
    <button class="btn pri" id="rgsave">${I.check} Save goal</button>
    ${cur ? `<button class="btn ghost" id="rgclear">Remove goal</button>` : ""}`, { cls: "rg-sheet" });
  const inp = $("#rgnum", s.el);
  $$(".lead-chip", s.el).forEach(b => b.onclick = () => {
    inp.value = b.dataset.n;
    $$(".lead-chip", s.el).forEach(x => x.classList.toggle("on", x === b));
  });
  inp.oninput = () => $$(".lead-chip", s.el).forEach(x => x.classList.toggle("on", x.dataset.n === inp.value));
  const save = async books => {
    const r = await api("/reading/goal", { body: { books } }).catch(() => null);
    if (!r) return;
    s.close();
    toast(r.target ? `Goal set — ${r.target} books in ${r.year}` : "Goal removed");
    onSaved && onSaved(r);
  };
  $("#rgsave", s.el).onclick = () => {
    const n = parseInt(inp.value, 10);
    if (!(n >= 1 && n <= 1000)) { toast("Pick a number between 1 and 1000"); inp.focus(); return; }
    save(n);
  };
  if ($("#rgclear", s.el)) $("#rgclear", s.el).onclick = () => save(null);
}
routes.reading = (tab) => {
  const f = (ME && ME.features) || {};
  if (!f.books && !f.manga) { location.hash = "#/"; return; }
  libSave("kind", "reading");
  tab = tab || (f.books ? "books" : "manga");
  if (tab === "stats") {
    const c = cached("/reading/stats");
    if (c.stale) renderReadingStats(c.stale);
    else view.innerHTML = `${libHeadHTML("reading")}<div class="tiles">${Array.from({ length: 4 }, () => `<div class="sk tile-sk"></div>`).join("")}</div>`;
    c.refresh(() => seg()[0] === "reading", d => renderReadingStats(d, !c.stale), errorScreen);
    return;
  }
  const c = cached("/reading");
  if (c.stale) renderReading(c.stale, tab);
  else view.innerHTML = `${libHeadHTML("reading")}<div class="pgrid">${Array.from({ length: 6 }, () => `<div class="sk pcard-sk"></div>`).join("")}</div>`;
  c.refresh(() => seg()[0] === "reading", d => renderReading(d, tab, !c.stale), errorScreen);
  api("/reading/active").then(a => {
    RD_ACTIVE = a.sessions || [];
    if (seg()[0] === "reading") paintLive(() => routes.reading(tab));
  }).catch(() => {});
};

/* ---------- video games — per-user opt-in (features.games) ----------
   IGDB catalogue; play arrives by hand, from Riot match history (League + TFT) or from
   Steam playtime. A game's total lives on its shelf entry; sessions are the history. */
const PAD_ICO = `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M7.2 7.5h9.6a4.6 4.6 0 0 1 4.5 3.7l.9 4.6a2.6 2.6 0 0 1-4.5 2.2l-2-2.3H8.3l-2 2.3a2.6 2.6 0 0 1-4.5-2.2l.9-4.6a4.6 4.6 0 0 1 4.5-3.7z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M7.5 10.6v3.2M5.9 12.2h3.2" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><circle cx="15.6" cy="11.3" r="1" fill="currentColor"/><circle cx="17.6" cy="13.3" r="1" fill="currentColor"/></svg>`;
const GM_STATES = [["want", "Want to play"], ["playing", "Playing"], ["finished", "Beaten"], ["paused", "Paused"], ["dropped", "Dropped"], ["played", "Played"]];
const GM_LABEL = Object.fromEntries(GM_STATES);
const GM_SRC = { riot: ["Riot", "var(--c-pink)"], steam: ["Steam", "var(--c-blue)"], psn: ["PlayStation", "var(--c-aqua)"],
  nintendo: ["Nintendo", "var(--c-red)"], manual: ["Logged", "var(--c-yellow)"] };
const gmHrs = m => { m = Math.round(m || 0);
  return m < 60 ? `${m} min` : m < 600 ? `${(m / 60).toFixed(1).replace(/\.0$/, "")} h` : `${Math.round(m / 60).toLocaleString()} h`; };
const gmPlats = it => (it.platforms || []).map(p => typeof p === "string" ? p : p.abbr).filter(Boolean);
const gmUpcoming = it => it.release_date && it.release_date > nowStamp().slice(0, 10);
const gmSoon = it => { const days = Math.round((new Date(it.release_date + "T00:00") - new Date(nowStamp().slice(0, 10) + "T00:00")) / 864e5);
  return days <= 0 ? "Out today" : days === 1 ? "Out tomorrow" : days < 45 ? `Out in ${days} days` : `Out ${fmtDate(it.release_date)}`; };
const ordinal = n => n + (["th", "st", "nd", "rd"][(n % 100 - 20) % 10] || ["th", "st", "nd", "rd"][n % 100] || "th");
// one line that says what last happened in a game: the League result, the TFT finish, the sitting
function gmLastLine(s) {
  if (!s) return "";
  const m = s.meta || {};
  if (m.product === "lol" && m.hidden) return `${esc(m.champion || "")} · ${esc(m.queue || "Private mode")}`;
  if (m.product === "lol") return `<b class="${m.remake ? "" : m.win ? "gm-w" : "gm-l"}">${m.remake ? "Remake" : m.win ? "Win" : "Loss"}</b> · ${esc(m.champion || "")} ${num(m.k)}/${num(m.d)}/${num(m.a)}`;
  if (m.product === "tft") return `<b class="${m.win ? "gm-w" : "gm-l"}">${ordinal(m.placement || 0)}</b> · ${esc(m.queue || "TFT")}`;
  return `Played ${rsAgo(s.ended_at || s.started_at)} · ${gmHrs(s.minutes)}`;
}

function gmBigCard(it) {
  const sub = it.last ? gmLastLine(it.last) : it.recent_minutes ? `${gmHrs(it.recent_minutes)} in the last 2 weeks` : "";
  const ttb = it.ttb_main && it.minutes ? Math.min(100, Math.round(100 * it.minutes / 60 / it.ttb_main)) : 0;
  return `<div class="bcard gmcard" data-id="${it.id}">
    <img class="poster" loading="lazy" src="${POSTER(it.cover)}" alt="">
    <div class="scrim"></div>
    <a class="fill" href="#/game/${it.id}" aria-label="${esc(it.title)}"></a>
    <button class="punch" data-a="log" aria-label="Log a session of ${esc(it.title)}" title="Log a session">${I.plus}</button>
    <div class="info">
      <div class="t">${esc(it.title)}</div>
      <div class="ep">${gmHrs(it.minutes)} played${it.platform ? ` · ${esc(it.platform)}` : ""}</div>
      ${sub ? `<div class="sub">${sub}</div>` : ""}
      ${ttb ? `<div class="pbar" title="${ttb}% of the main story's usual length">
        <div class="pbar-track"><div class="pbar-fill" style="--p:${ttb}%"></div></div>
        <div class="pbar-num">${ttb}%</div></div>` : ""}
    </div></div>`;
}
function gmCard(it, section) {
  const acts = section === "want" || section === "paused" || section === "played"
    ? `<button title="Start playing" aria-label="Start ${esc(it.title)}" data-a="start">${PLAY_ICO}</button>
       <button title="Remove" aria-label="Remove ${esc(it.title)}" data-a="none">${I.x}</button>`
    : `<button title="Remove" aria-label="Remove ${esc(it.title)}" data-a="none">${I.x}</button>`;
  const status = it.state === "finished" ? ["read", it.completed ? "100%" : "Beaten", I.check]
    : it.state === "playing" ? ["reading", "Playing", null] : it.state === "paused" ? ["unread", "Paused", null]
    : it.state === "dropped" ? ["unread", "Dropped", null] : it.state === "played" ? ["unread", "Played", null] : null;
  const line = section === "want" && gmUpcoming(it) ? `<b class="amb">${gmSoon(it)}</b>`
    : section === "finished" && it.finished_at ? `${gmHrs(it.minutes)} · ${esc(fmtDate(it.finished_at.slice(0, 10)))}`
    : it.minutes ? `${gmHrs(it.minutes)}${it.platform ? ` · ${esc(it.platform)}` : ""}`
    : esc(it.developer || gmPlats(it).slice(0, 3).join(" · "));
  return `<div class="pcard gmcard" data-id="${it.id}">
    <div class="pshot"><a href="#/game/${it.id}"><img class="poster" loading="lazy" src="${POSTER(it.cover)}" alt=""></a>
      ${it.rating ? `<span class="badge">${num(it.rating)}/10</span>` : ""}
      ${status ? `<span class="rd-status ${status[0]}">${status[2] || ""}${status[1]}</span>` : ""}
      <div class="act">${acts}</div></div>
    <a class="t" href="#/game/${it.id}">${esc(it.title)}</a>
    <div class="y">${line}</div></div>`;
}
/* keep CACHE["/games"] coherent after a change elsewhere, so Library redraws instantly */
function gmPatchShelf(id, fn) {
  delete CACHE["/games/stats"]; delete CACHE["/dashboard"];
  const c = CACHE["/games"]; if (!c) return;
  let it = null;
  for (const [k] of GM_STATES) {
    const arr = c.games[k] = c.games[k] || [];
    const i = arr.findIndex(x => x.id === id);
    if (i > -1) { it = arr.splice(i, 1)[0]; break; }
  }
  const out = fn(it);
  if (out === null || !(out || it)) return;
  it = out || it;
  if (GM_LABEL[it.state]) c.games[it.state].unshift(it);
}

/* log a sitting: how long, which day, an optional note */
function gmLogSheet(it, done) {
  const today = nowStamp().slice(0, 10);
  const s = sheet(`<div class="rd-sheet gm-log"><div class="sh-t">Log a session</div>
    <div class="gm-log-t"><img src="${POSTER(it.cover)}" alt=""><b>${esc(it.title)}</b></div>
    <div class="gm-quick">${[[30, "30 min"], [60, "1 h"], [90, "1½ h"], [120, "2 h"], [180, "3 h"]].map(([v, l]) =>
      `<button class="lead-chip ${v === 60 ? "on" : ""}" data-m="${v}">${l}</button>`).join("")}</div>
    <div class="rdw-dates">
      <label>Hours<input type="number" id="glh" min="0" max="24" step="1" value="1" inputmode="numeric"></label>
      <label>Minutes<input type="number" id="glm" min="0" max="59" step="5" value="0" inputmode="numeric"></label>
      <label>Day<input type="date" id="gld" value="${today}" max="${today}"></label></div>
    <label class="gm-note">Note <span class="hint">optional</span><input id="gln" maxlength="200" placeholder="Beat the Radahn fight…"></label>
    <div class="rdw-nav"><span></span><button class="btn pri" id="glsave">${I.check} Log it</button></div></div>`);
  const setM = v => { $("#glh", s.el).value = Math.floor(v / 60); $("#glm", s.el).value = v % 60;
    $$(".gm-quick .lead-chip", s.el).forEach(c => c.classList.toggle("on", +c.dataset.m === v)); };
  $$(".gm-quick .lead-chip", s.el).forEach(c => c.onclick = () => setM(+c.dataset.m));
  ["#glh", "#glm"].forEach(q => $(q, s.el).oninput = () => $$(".gm-quick .lead-chip", s.el).forEach(c => c.classList.remove("on")));
  $("#glsave", s.el).onclick = async () => {
    const minutes = (+$("#glh", s.el).value || 0) * 60 + (+$("#glm", s.el).value || 0);
    if (minutes < 1) { toast("How long did you play?"); return; }
    const b = $("#glsave", s.el); b.disabled = true;
    const d = $("#gld", s.el).value;
    const r = await api(`/game/${it.id}/session`, { body: { minutes, date: d === today ? nowStamp() : d,
      note: $("#gln", s.el).value.trim() } }).catch(() => null);
    if (!r) { b.disabled = false; return; }
    s.close(); toast(`${gmHrs(minutes)} of ${it.title} logged`);
    gmPatchShelf(it.id, x => { if (x) { x.minutes = (x.minutes || 0) + minutes; x.recent_minutes = (x.recent_minutes || 0) + minutes;
      if (["want", "paused", "dropped", "played"].includes(x.state)) x.state = "playing"; } return x; });
    done && done(minutes);
  };
}

function gmTabs(tab) {
  return `<div class="tabs rdtabs">${[["shelf", "Games"], ["stats", "Stats"]].map(([t, l]) =>
    `<button data-t="${t}" class="${tab === t ? "on" : ""}">${l}</button>`).join("")}</div>`;
}
function wireGmTabs() {
  $$(".tabs.rdtabs button", view).forEach(b => b.onclick = () => {
    history.replaceState(history.state, "", `#/games/${b.dataset.t}`); routes.games(b.dataset.t); });
}
function renderGames(d, animate = true) {
  navHere("Games");
  const rv = animate ? "reveal" : "";
  const g = d.games;
  const sec = (title, arr, key) => !arr.length ? "" : key === "playing"
    ? `<div class="sub-h">${title} · ${arr.length}</div><div class="rd-biggrid ${rv}">${arr.map(gmBigCard).join("")}</div>`
    : `<div class="sub-h">${title} · ${arr.length}</div><div class="pgrid ${rv}">${arr.map(x => gmCard(x, key)).join("")}</div>`;
  const total = GM_STATES.reduce((a, [k]) => a + (g[k] || []).length, 0);
  const T = d.totals || {};
  view.innerHTML = `${libHeadHTML("games")}${gmTabs("shelf")}
    ${total ? `<div class="gm-sum ${rv}"><span><b>${gmHrs(T.minutes)}</b> played</span><span><b>${num(T.finished)}</b> beaten</span>
      <span><b>${num(total)}</b> on the shelf</span>${(d.accounts || []).map(a => `<a class="gm-acct ${a.last_error ? "err" : ""}" href="#/settings"
        title="${esc(a.last_error || "Syncing automatically")}" style="--h:${(GM_SRC[a.provider] || GM_SRC.manual)[1]}"><i></i>${esc((GM_SRC[a.provider] || [a.provider])[0])}</a>`).join("")}</div>` : ""}
    ${sec("Playing", g.playing || [], "playing")}
    ${sec("Want to play", g.want || [], "want")}
    ${sec("Paused", g.paused || [], "paused")}
    ${sec("Beaten", g.finished || [], "finished")}
    ${sec("Dropped", g.dropped || [], "dropped")}
    ${sec("Played", g.played || [], "played")}
    ${total ? (d.accounts || []).length ? "" : `<a class="lib-pick home-nudge" href="#/settings">${PAD_ICO}<span><b>Play League, TFT or on Steam?</b> Link your account in Settings and play logs itself.</span>${I.chevS}</a>`
      : `<div class="empty gm-empty">${PAD_ICO}<b>No games yet.</b>Find one in <a class="tlink" href="#/search">Search</a>, or link Riot or Steam in <a class="tlink" href="#/settings">Settings</a> and what you play shows up here.</div>`}`;
  wireLibHead("games"); wireGmTabs();
  view.onclick = async e => {
    const b = e.target.closest(".gmcard [data-a]"); if (!b) return;
    e.preventDefault(); e.stopPropagation();
    const card = b.closest(".gmcard"), id = +card.dataset.id;
    const it = GM_STATES.flatMap(([k]) => g[k] || []).find(x => x.id === id); if (!it) return;
    if (b.dataset.a === "log") return gmLogSheet(it, () => renderGames(CACHE["/games"] || d, false));
    if (b.dataset.a === "start") {
      if (await api(`/game/${id}/state`, { body: { state: "playing" } }).then(() => false, () => true)) return;
      if (b.isConnected) sparks(b);
      gmPatchShelf(id, x => { x.state = "playing"; x.started_at = x.started_at || nowStamp(); return x; });
      renderGames(CACHE["/games"] || d, false); toast(`${it.title} — playing`);
    }
    if (b.dataset.a === "none") {
      const snap = { ...it };
      if (await api(`/game/${id}/state`, { body: { state: "none" } }).then(() => false, () => true)) return;
      gmPatchShelf(id, () => null); renderGames(CACHE["/games"] || d, false);
      undoToast(`Removed ${it.title}`, async () => {
        await api(`/game/${id}/undo`, { body: snap }).catch(() => {});
        delete CACHE["/games"]; routes.games();
      });
    }
  };
}
function renderGameStats(d, animate = true) {
  navHere("Games");
  const rv = animate ? "reveal" : "";
  const T = d.totals;
  const tile = (cls, hue, v, l, sub) => `<div class="tile ${cls}" style="--tc:var(--c-${hue})"><div class="v">${v}</div>
    <div class="l">${l}</div>${sub ? `<div class="sub">${sub}</div>` : ""}</div>`;
  const hrsUnit = m => `${Math.round(m / 60).toLocaleString()}<small class="unit">h</small>`;
  const wk = d.weeks.map(w => Math.round(w.minutes / 6) / 10);
  const hourLabel = h => h === 0 ? "12a" : h < 12 ? h + "a" : h === 12 ? "12p" : (h - 12) + "p";
  const DOW = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const srcs = Object.entries(d.sources || {}).filter(([, v]) => v);
  view.innerHTML = `${libHeadHTML("games")}${gmTabs("stats")}<div class="stats-wrap" id="gmstats">
    ${!T.games ? `<div class="empty">Nothing played yet — log a session or link an account and this fills in.</div>` : `
    <div class="tiles ${rv}">
      ${tile("big", "amber", hrsUnit(T.minutes), "hours played", `${gmHrs(T.minutes_26w)} in the last six months`)}
      ${tile("", "blue", T.finished_year, "beaten this year", `${T.finished} all-time${T.completed ? ` · ${T.completed} at 100%` : ""}`)}
      ${tile("", "green", T.games, "games on the shelf", "")}
      ${tile("", "violet", hrsUnit(d.weeks.slice(-4).reduce((a, w) => a + w.minutes, 0)), "last 4 weeks",
        `${gmHrs(d.weeks.slice(-1)[0].minutes)} this week`)}
    </div>
    ${wk.some(Boolean) ? `<div class="chart ${rv}"><div class="ch-head"><h3>Week by week</h3>
      <span class="ch-badge">${gmHrs(T.minutes_26w)} in 26 weeks</span></div>
      <div class="sub">hours played · drag across to read any week</div>
      ${lineChart(d.weeks.map(w => w.start.slice(5).replace("-", "/")), wk,
        { series: "hours", labelFmt: l => `Week of ${l}`, valFmt: v => `${v} h` })}</div>` : ""}
    ${d.top_recent.length ? `<div class="chart ${rv}"><div class="ch-head"><h3>Most played lately</h3></div>
      <div class="sub">the last six months</div>
      ${rankBars(d.top_recent.map(x => ({ name: x.title, v: x.minutes, label: gmHrs(x.minutes), img: x.cover })), { face: true, hue: "amber" })}</div>` : ""}
    ${d.top_all.length ? `<div class="chart ${rv}"><div class="ch-head"><h3>All-time</h3></div>
      ${rankBars(d.top_all.map(x => ({ name: x.title, v: x.minutes, label: gmHrs(x.minutes), img: x.cover })), { face: true, hue: "blue" })}</div>` : ""}
    ${d.dow.some(Boolean) ? `<div class="chart ${rv}"><div class="ch-head"><h3>When you play</h3></div>
      <div class="sub">minutes by day of the week</div>
      ${colBar(d.dow.map((v, i) => ({ label: DOW[i], v, color: "var(--c-violet)" })), "min")}
      <div class="sub" style="margin-top:14px">and by the hour a session starts</div>
      ${colBar(d.hours.map((v, h) => ({ label: hourLabel(h), xlabel: h % 6 === 0 ? hourLabel(h) : "", v, color: "var(--c-blue)" })), "min")}</div>` : ""}
    ${d.platforms.length > 1 || srcs.length > 1 ? `<div class="statcols ${rv}">
      ${d.platforms.length > 1 ? `<div class="chart"><div class="ch-head"><h3>Platforms</h3></div>
        ${segBar(d.platforms.map(([n, v], i) => ({ label: n, v: Math.round(v / 60), color: `var(--c-${["amber", "blue", "green", "violet", "pink", "aqua"][i]})` })))}</div>` : ""}
      ${srcs.length > 1 ? `<div class="chart"><div class="ch-head"><h3>How it got here</h3></div>
        ${segBar(srcs.map(([k, v]) => ({ label: (GM_SRC[k] || [k])[0], v: Math.round(v / 60), color: (GM_SRC[k] || GM_SRC.manual)[1] })))}</div>` : ""}
    </div>` : ""}`}</div>`;
  wireLibHead("games"); wireGmTabs();
  wireStats($("#gmstats"));
}
routes.games = (tab) => {
  const f = (ME && ME.features) || {};
  if (!f.games) { location.hash = "#/"; return; }
  libSave("kind", "games");
  if (tab === "stats") {
    const c = cached("/games/stats");
    if (c.stale) renderGameStats(c.stale);
    else view.innerHTML = `${libHeadHTML("games")}${gmTabs("stats")}<div class="tiles">${Array.from({ length: 4 }, () => `<div class="sk tile-sk"></div>`).join("")}</div>`;
    c.refresh(() => seg()[0] === "games", d => renderGameStats(d, !c.stale), errorScreen);
    return;
  }
  const c = cached("/games");
  if (c.stale) renderGames(c.stale);
  else view.innerHTML = `${libHeadHTML("games")}${gmTabs("shelf")}<div class="pgrid">${Array.from({ length: 6 }, () => `<div class="sk pcard-sk"></div>`).join("")}</div>`;
  c.refresh(() => seg()[0] === "games", d => renderGames(d, !c.stale), errorScreen);
};

/* ---------- one game ---------- */
function gmRiotHTML(r) {
  if (!r) return "";
  const L = r.lol, T = r.tft;
  return `${L ? `<div class="gm-riot">
      <div class="gm-riot-top">
        ${L.games ? `<div class="gm-wr"><b>${Math.round(100 * L.wins / Math.max(1, L.games))}<i>%</i></b><span>win rate</span></div>
        <div class="gm-wr"><b>${L.kda}</b><span>KDA</span></div>` : ""}
        <div class="gm-wr"><b>${num(L.games + (L.hidden || 0))}</b><span>games synced</span></div></div>
      <div class="gm-form" aria-label="Last ${L.form.length} games">${L.form.map(w => `<i class="${w ? "w" : "l"}">${w ? "W" : "L"}</i>`).join("")}</div>
      <div class="gm-champs">${L.champions.map(c => `<div class="gm-champ">
        <img loading="lazy" alt="" src="https://ddragon.leagueoflegends.com/cdn/img/champion/tiles/${encodeURIComponent(c.name)}_0.jpg" onerror="this.style.visibility='hidden'">
        <b>${esc(c.name)}</b><span>${c.games} game${c.games === 1 ? "" : "s"} · ${Math.round(100 * c.wins / c.games)}% · ${c.kda} KDA</span></div>`).join("")}</div>
      ${L.queues.length > 1 ? `<div class="rdt-chips">${L.queues.map(([q, n]) => `<span class="chip">${esc(q)} · ${n}</span>`).join("")}</div>` : ""}
      ${L.hidden ? `<p class="hint">Riot keeps ARAM: Mayhem private, so those games are logged from champion mastery: the champion and the time are real, the length is typical and there's no result.</p>` : ""}
    </div>` : ""}
    ${T ? `<div class="gm-riot">
      <div class="gm-riot-top">
        <div class="gm-wr"><b>${T.avg ?? "–"}</b><span>avg placement</span></div>
        <div class="gm-wr"><b>${Math.round(100 * T.top4 / Math.max(1, T.games))}<i>%</i></b><span>top four</span></div>
        <div class="gm-wr"><b>${num(T.wins)}</b><span>firsts</span></div></div>
      <div class="gm-form tft">${T.form.map(p => `<i class="${p <= 4 ? "w" : "l"}">${p}</i>`).join("")}</div></div>` : ""}`;
}
function gmChampArt(name) {
  const champ = name === "FiddleSticks" ? "Fiddlesticks" : name;
  return champ && /^[a-z0-9]+$/i.test(champ)
    ? `<img alt="" loading="lazy" decoding="async" class="gm-match-art" src="https://ddragon.leagueoflegends.com/cdn/img/champion/tiles/${champ}_0.jpg" onerror="this.hidden=true">` : "";
}
const gmDuration = m => m < 60 ? `${m} min` : `${Math.floor(m / 60)}h${m % 60 ? " " + (m % 60) + "m" : ""}`;
const gmClock = stamp => new Date(stamp).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
function gmLeagueGroup(group) {
  const games = group.matches;
  const first = Date.parse(group.started_at + "Z"), span = Date.parse(group.ended_at + "Z") - first;
  const timeline = games.length > 1 && span > 0 ? `<span class="gm-sitting-track" aria-hidden="true">${games.map(s => {
    const start = Date.parse(s.started_at + "Z"), end = Date.parse(s.ended_at + "Z");
    return `<i style="left:${100 * (start - first) / span}%;width:${100 * (end - start) / span}%"></i>`;
  }).join("")}</span>` : "";
  const day = fmtDate(group.started_at.slice(0, 10));
  const endDay = group.ended_at.slice(0, 10) !== group.started_at.slice(0, 10) ? fmtDate(group.ended_at.slice(0, 10)) + " " : "";
  return `<details class="gm-sitting"><summary>${gmChampArt(games[0].meta.champion)}
    <span><strong>${day}</strong><small>${gmClock(group.started_at)} – ${endDay}${gmClock(group.ended_at)}</small>${timeline}</span>
    <span class="gm-sitting-length"><strong>${group.estimated ? "Est. " : ""}${gmDuration(group.minutes)}</strong>
      <small>${games.length} match${games.length === 1 ? "" : "es"}</small></span>${I.chevS}</summary>
    <div class="gm-sitting-body"><p>${group.estimated ? "Est. " : ""}${gmDuration(group.active_minutes)} in matches · ${gmDuration(group.minutes - group.active_minutes)} between games</p>
      <div class="rdt-log">${games.map(gmLeagueRow).join("")}</div></div></details>`;
}
function gmLeagueHistory(history) {
  return `<section class="gm-history"><div class="sub-h">League sessions</div>
    <p class="gm-sitting-total"><b>${history.estimated ? "Est. " : ""}${gmDuration(history.minutes)}</b> across ${num(history.count)} session${history.count === 1 ? "" : "s"} · A ${history.break_minutes}-minute break starts a new session.</p>
    <div id="gm-groups">${history.groups.map(gmLeagueGroup).join("")}</div>
    ${history.next ? `<button class="btn rdt-chmore" id="gm-older">Older sessions</button>` : ""}</section>`;
}
function gmLeagueRow(s) {
  const m = s.meta;
  const result = m.hidden ? "Inferred" : m.remake ? "Remake" : m.win == null ? "Unreported" : m.win ? "Victory" : "Defeat";
  const champ = m.champion;
  const art = gmChampArt(champ);
  const kda = !m.hidden && [m.k, m.d, m.a].every(Number.isFinite)
    ? `<span class="gm-match-score">${m.k} / ${m.d} / ${m.a}<small>K / D / A</small></span>` : "";
  return `<button class="gm-lrow gm-match" data-result="${result}" data-sid="${s.id}">
    ${art}<span class="gm-match-name"><strong>${esc(champ || "Unknown champion")}</strong><small>${esc(m.queue || "League")}</small></span>
    <span class="gm-match-result">${result}</span>${kda}
    <span class="gm-match-when">${m.hidden ? "Est. " : ""}${s.minutes} min<small title="${fmtDate(s.started_at.slice(0, 10))}">${gmClock(s.started_at)}</small></span>
  </button>`;
}
function gmSessionRow(s) {
  const m = s.meta || {};
  if (m.product === "lol") return gmLeagueRow(s);
  const [lbl, hue] = GM_SRC[s.source] || GM_SRC.manual;
  const what = m.product === "tft" ? `<b class="${m.win ? "gm-w" : "gm-l"}">${ordinal(m.placement || 0)}</b> · ${esc(m.queue || "TFT")}${m.set ? ` · Set ${num(m.set)}` : ""}`
    : m.note ? esc(m.note) : "";
  return `<button class="rdt-lrow gm-lrow" data-sid="${s.id}"><b>${fmtDate(s.started_at.slice(0, 10))}</b>
    <span>${gmHrs(s.minutes)}${what ? ` · ${what}` : ""}</span>
    <span class="bk-src" style="--h:${hue}">${lbl}</span></button>`;
}
function gmSessionSheet(s, after) {
  const synced = s.source !== "manual";
  const sh = sheet(`<div class="rd-sheet"><div class="sh-t">${synced ? `From ${(GM_SRC[s.source] || [s.source])[0]}` : "Edit session"}</div>
    ${synced ? `<p class="hint">Synced play can't be edited, but you can take it off your history. It won't come back on the next sync.</p>`
      : `<div class="rdw-dates">
      <label>Day<input type="date" id="gsd" value="${s.started_at.slice(0, 10)}" max="${nowStamp().slice(0, 10)}"></label>
      <label>Minutes<input type="number" id="gsm" min="1" max="1440" value="${s.minutes}"></label></div>`}
    <div class="rdw-nav"><button class="btn danger ghost" id="gsdel">${I.x} Delete</button>
      ${synced ? "<span></span>" : `<button class="btn pri" id="gssave">${I.check} Save</button>`}</div></div>`);
  const done = () => { sh.close(); gmPatchShelf(-1, () => null); delete CACHE["/games"]; after(); };
  if ($("#gssave", sh.el)) $("#gssave", sh.el).onclick = async () => {
    const ok = await api(`/game/session/${s.id}`, { body: { date: $("#gsd", sh.el).value, minutes: +$("#gsm", sh.el).value || s.minutes } }).then(() => true, () => false);
    if (!ok) return;                             // api() said why; keep the sheet and its edits
    toast("Session updated"); done(); };
  $("#gsdel", sh.el).onclick = async () => {
    const ok = await api(`/game/session/${s.id}`, { body: { delete: true } }).then(() => true, () => false);
    if (!ok) return;
    toast("Session removed"); done(); };
}
function gmHoursSheet(st, after) {
  const sh = sheet(`<div class="rd-sheet"><div class="sh-t">Total time played</div>
    <p class="hint">For time from before Marquee, or another platform. Sessions you log add on top.</p>
    <div class="rdw-dates"><label>Hours<input type="number" id="gth" min="0" value="${Math.floor((st.minutes || 0) / 60)}" inputmode="numeric"></label>
      <label>Minutes<input type="number" id="gtm" min="0" max="59" value="${(st.minutes || 0) % 60}" inputmode="numeric"></label></div>
    <div class="rdw-nav"><span></span><button class="btn pri" id="gtsave">${I.check} Save</button></div></div>`);
  $("#gtsave", sh.el).onclick = () => { sh.close();
    after((+$("#gth", sh.el).value || 0) * 60 + (+$("#gtm", sh.el).value || 0)); };
}
function renderGame(d) {
  const it = d.item, st = d.state || {};
  navHere(it.title);
  const rerun = () => routes.game(it.id);
  const stars = r => Array.from({ length: 5 }, (_, k) => `<span data-v="${(k + 1) * 2}" class="${(r || 0) >= (k + 1) * 2 ? "b" : ""}">${I.star}</span>`).join("");
  const plats = gmPlats(it);
  const ttb = it.ttb || {};
  const hrs = (st.minutes || 0) / 60;
  const goal = st.completed || st.state === "finished" ? ttb.complete || ttb.extra || ttb.main : ttb.main || ttb.extra;
  const ttbPct = goal && hrs ? Math.min(100, Math.round(100 * hrs / goal)) : 0;
  const genres = (it.genres || "").split(",").map(s => s.trim()).filter(Boolean);
  const league = d.league_sessions;
  const sessions = league ? d.sessions.filter(s => s.meta?.product !== "lol") : d.sessions;
  const log = sessions.length ? `<div class="sub-h" style="margin-top:22px">Play log <i class="rdt-edithint">tap a session for details</i></div>
        <div class="rdt-log">${sessions.slice(0, d._all ? undefined : 8).map(gmSessionRow).join("")}</div>
        ${!d._all && sessions.length > 8 ? `<button class="btn rdt-chmore" id="gmmore">Show ${sessions.length - 8} more</button>` : ""}` : "";
  view.innerHTML = `
    <div class="rdt-hero gm-hero">${it.backdrop || it.cover ? `<img class="rdt-bg${it.backdrop ? " gm-bg" : ""}" src="${esc(it.backdrop || it.cover)}" alt="">` : ""}
      <div class="rdt-head">
        <img class="rdt-cover" src="${POSTER(it.cover)}" alt="">
        <div class="rdt-meta reveal">
          ${crumb("#/games", "Games")}
          <h1>${esc(it.title)}</h1>
          <div class="rdt-by">${esc(it.developer || it.publisher || "")}${it.release_date ? `${it.developer || it.publisher ? " · " : ""}${gmUpcoming(it) ? `<b class="amb">${gmSoon(it)}</b>` : it.year}` : ""}</div>
          ${it.franchise ? `<div class="rdt-ser gm-fr">${SERIES_ICO}<span>${esc(it.franchise)}</span></div>` : ""}
          <div class="rdt-chips">
            ${it.type_label ? `<span class="chip">${esc(it.type_label)}${it.parent ? ` · ${esc(it.parent)}` : ""}</span>` : ""}
            ${it.community_rating ? `<span class="chip star">${I.star} ${num(it.community_rating)}</span>` : ""}
            ${ttb.main ? `<span class="chip">~${num(ttb.main)} h to beat</span>` : ""}
            ${genres.slice(0, 3).map(g => `<span class="chip">${esc(g)}</span>`).join("")}
          </div>
          ${plats.length ? `<div class="gm-plats">${plats.slice(0, 8).map(p => `<span>${esc(p)}</span>`).join("")}</div>` : ""}
        </div></div></div>
    <div class="rdt-body reveal">
      <div class="act-row rdt-acts"><button class="chip-btn" id="gmshare">${I.share}<span>Share</span></button></div>
      ${d.tracked ? `
      <div id="gmstates">
        <div class="rd-states">${GM_STATES.slice(0, 3).map(([x, l]) => `<button class="rd-st ${st.state === x ? "on" : ""}" data-st="${x}" aria-pressed="${st.state === x}">${l}</button>`).join("")}</div>
        <div class="rd-states rd-states2">${GM_STATES.slice(3).map(([x, l]) => `<button class="rd-st ${st.state === x ? "on" : ""}" data-st="${x}" aria-pressed="${st.state === x}">${l}</button>`).join("")}</div></div>
      ${st.state !== "want" ? `
      <button class="rdt-progress gm-time" id="gmtime" aria-label="Edit total time played">
        ${ttbPct ? `<div class="rdt-bar big"><i style="width:${ttbPct}%"></i></div>` : ""}
        <div class="rdt-blabel"><b>${gmHrs(st.minutes)} played${goal ? `<i> · ${ttbPct >= 100 ? "past" : "of about"} ${num(goal)} h ${st.completed || st.state === "finished" ? (ttb.complete ? "to 100%" : "") : "for the main story"}</i>` : ""}</b>
          <span class="rdt-upd">${I.edit} Edit</span></div>
      </button>
      ${d.totals.sessions ? `<div class="hint gm-tot">${num(d.totals.sessions)} ${league ? "play record" : "session"}${d.totals.sessions === 1 ? "" : "s"} recorded since ${fmtDate(d.totals.first.slice(0, 10))}</div>` : ""}` : ""}
      <div class="rd-sesrow"><button class="btn pri" id="gmlog">${I.plus} Log a session</button>
        ${st.state === "finished" ? `<label class="gm-100"><input type="checkbox" id="gm100" ${st.completed ? "checked" : ""}> 100% completed</label>` : ""}</div>
      ${plats.length ? `<div class="gm-platpick"><label>Playing on</label><div class="lead-chips">${[...new Set([...(st.platform && !plats.includes(st.platform) ? [st.platform] : []), ...plats])].slice(0, 10).map(p =>
        `<button class="lead-chip ${st.platform === p ? "on" : ""}" data-p="${esc(p)}">${esc(p)}</button>`).join("")}</div></div>` : ""}
      <div class="rd-raterow"><label>My rating</label><span class="stars" id="gmstars">${stars(st.rating)}</span></div>
      <div class="rdw-dates">
        <label>Started<input type="date" id="gmstart" value="${(st.started_at || "").slice(0, 10)}" max="${nowStamp().slice(0, 10)}"></label>
        ${st.state === "finished" ? `<label>Beaten<input type="date" id="gmfin" value="${(st.finished_at || "").slice(0, 10)}" max="${nowStamp().slice(0, 10)}"></label>` : ""}</div>`
      : `<div class="act-main">
        <button class="btn pri" data-add="playing">${PLAY_ICO} Playing</button>
        <button class="btn" data-add="want">${I.bookmark} Want to play</button>
        ${gmUpcoming(it) ? "" : `<button class="btn" data-add="finished">${I.check} I’ve beaten this</button>`}
      </div>`}
      ${d.riot ? `<div class="sub-h" style="margin-top:22px">Your matches</div>${gmRiotHTML(d.riot)}` : ""}
      ${league ? gmLeagueHistory(league) : ""}
      ${it.summary ? `<div class="sub-h" style="margin-top:22px">About</div><p class="overview">${esc(it.summary)}</p>` : ""}
      ${(it.screens || []).length ? `<div class="gm-shots hrail">${it.screens.map((u, i) => `<button class="gm-shot" data-i="${i}"><img loading="lazy" src="${esc(u)}" alt=""></button>`).join("")}</div>` : ""}
      ${[...(it.modes || []), ...(it.themes || [])].length ? `<div class="rdt-chips" style="margin-top:10px">${[...(it.modes || []), ...(it.themes || [])].slice(0, 8).map(x => `<span class="chip">${esc(x)}</span>`).join("")}</div>` : ""}
      ${log}
      ${(d.household || []).length ? `<div class="sub-h" style="margin-top:22px">Around the house</div><div class="rdt-house">${d.household.map(h => `
        <span class="rdt-hrow">${avatarHTML(h, "tiny")} <b>${esc(h.display_name || h.username)}</b>
          <i>${esc(GM_LABEL[h.state] || h.state)}${h.minutes ? ` · ${gmHrs(h.minutes)}` : ""}${h.rating ? ` · ★${num(h.rating)}` : ""}</i></span>`).join("")}</div>` : ""}
      <div class="act-row" style="margin-top:18px">
        ${it.url ? `<a class="chip-btn" target="_blank" rel="noopener" href="${esc(it.url)}">IGDB</a>` : ""}
        <a class="chip-btn" target="_blank" rel="noopener" href="https://howlongtobeat.com/?q=${encodeURIComponent(it.title)}">HowLongToBeat</a>
        ${d.tracked ? `<button class="chip-btn danger" id="gmremove">${I.x} Remove</button>` : ""}</div>
      <div id="gm-reviews"></div>
    </div>`;

  const sync = () => gmPatchShelf(it.id, x => { if (x) Object.assign(x, { state: st.state, rating: st.rating, platform: st.platform,
    minutes: st.minutes, completed: st.completed, started_at: st.started_at, finished_at: st.finished_at }); return x; });
  const post = body => { sync(); return api(`/game/${it.id}/state`, { body }).catch(() => {}); };
  $("#gmshare").onclick = () => share(it.title, `game/${it.id}`);
  if ($("#gmlog")) $("#gmlog").onclick = () => gmLogSheet(it, rerun);
  if (d.tracked) {
    $$("#gmstates .rd-st").forEach(b => b.onclick = () => {
      st.state = b.dataset.st;
      if (st.state === "finished") st.finished_at = st.finished_at || nowStamp(); else st.finished_at = null;
      if (st.state !== "want" && !st.started_at) st.started_at = nowStamp();
      post({ state: st.state }); d.state = st; renderGame(d);
      if (st.state === "finished") { toast(`${it.title} — beaten`); sparks(view.querySelector(".rd-st.on")); }
    });
    if ($("#gmtime")) $("#gmtime").onclick = () => gmHoursSheet(st, m => { st.minutes = m; post({ minutes: m }); d.state = st; renderGame(d); });
    if ($("#gm100")) $("#gm100").onchange = () => { st.completed = $("#gm100").checked; post({ completed: st.completed }); d.state = st; renderGame(d); };
    $$(".gm-platpick .lead-chip").forEach(c => c.onclick = () => {
      st.platform = st.platform === c.dataset.p ? null : c.dataset.p;
      $$(".gm-platpick .lead-chip").forEach(x => x.classList.toggle("on", x.dataset.p === st.platform));
      post({ platform: st.platform });
    });
    $("#gmstars").onclick = e => {
      const t = e.target.closest("[data-v]"); if (!t) return;
      st.rating = st.rating === +t.dataset.v ? null : +t.dataset.v;
      $$("#gmstars span").forEach(sp => sp.classList.toggle("b", (st.rating || 0) >= +sp.dataset.v));
      post({ rating: st.rating });
    };
    $("#gmstart").onchange = () => { st.started_at = $("#gmstart").value || null; post({ started_at: st.started_at }); };
    if ($("#gmfin")) $("#gmfin").onchange = () => { st.finished_at = $("#gmfin").value || null; post({ finished_at: st.finished_at }); };
    $("#gmremove").onclick = async () => {
      const r = await api(`/game/${it.id}/state`, { body: { state: "none" } }).catch(() => null);
      if (!r) return;
      gmPatchShelf(it.id, () => null);
      undoToast(`Removed ${it.title}`, async () => {
        if (r.snapshot) await api(`/game/${it.id}/undo`, { body: r.snapshot }).catch(() => {});
        delete CACHE["/games"]; location.hash = `#/game/${it.id}`;
      });
      if (NAV_DEPTH > 0) history.back(); else location.hash = "#/games";
    };
  } else {
    $$("[data-add]").forEach(b => b.onclick = async () => {
      b.disabled = true;
      const r = await api("/games/add", { body: { id: it.id, state: b.dataset.add } }).catch(() => null);
      if (!r) { b.disabled = false; return; }
      delete CACHE["/games"]; delete CACHE["/games/stats"]; delete CACHE["/dashboard"];
      toast(`${it.title} — ${b.dataset.add === "want" ? "on your wishlist" : b.dataset.add === "finished" ? "beaten" : "playing"}`);
      rerun();
    });
  }
  const sessionById = new Map(d.sessions.map(s => [s.id, s]));
  const remember = groups => groups.forEach(g => g.matches.forEach(s => sessionById.set(s.id, s)));
  if (league) remember(league.groups);
  view.onclick = e => {
    const row = e.target.closest(".gm-lrow");
    if (row && sessionById.has(+row.dataset.sid)) gmSessionSheet(sessionById.get(+row.dataset.sid), rerun);
  };
  const older = $("#gm-older");
  if (older) older.onclick = async () => {
    older.disabled = true;
    try {
      const page = await api(`/game/${it.id}/league-sessions?before=${encodeURIComponent(league.next)}`);
      if (!older.isConnected) return;
      remember(page.groups);
      $("#gm-groups").insertAdjacentHTML("beforeend", page.groups.map(gmLeagueGroup).join(""));
      league.groups.push(...page.groups);
      league.next = page.next;
      if (!page.next) older.remove();
    } catch { toast("Couldn’t load older sessions. Try again."); }
    finally { older.disabled = false; }
  };
  if ($("#gmmore")) $("#gmmore").onclick = () => { d._all = true; renderGame(d); };
  $$(".gm-shot").forEach(b => b.onclick = () => lightbox(it.screens, +b.dataset.i, it.title));
  reviewsBlock("game", it.id, { watched: ["playing", "finished", "dropped", "played"].includes(st.state) })
    .then(el => { const c = $("#gm-reviews"); if (c) c.appendChild(el); });
}
routes.game = async id => {
  if (!id) return routes.games();
  const un = deferSkeleton(`<div class="sk" style="height:320px;border-radius:18px"></div>`);
  const d = await screenData(`/game/${+id}`, un);
  if (d && seg()[0] === "game") renderGame(d);
};

/* Home: what you're in the middle of */
function homeGameCard(it) {
  const sub = it.last ? gmLastLine(it.last) : it.last_played_at ? `played ${rsAgo(it.last_played_at)}` : esc(it.platform || "");
  return `<div class="bcard rcard gmcard" data-id="${it.id}">
    <img class="poster" loading="lazy" src="${POSTER(it.cover)}" alt="">
    <div class="scrim"></div>
    <a class="fill" href="#/game/${it.id}" aria-label="${esc(it.title)}"></a>
    <span class="badge rc-kind">Game</span>
    <button class="punch rpunch" data-a="log" aria-label="Log a session of ${esc(it.title)}">${I.plus}</button>
    <div class="info"><div class="t">${esc(it.title)}</div>
      <div class="ep">${gmHrs(it.minutes)} played${it.platform ? ` · ${esc(it.platform)}` : ""}</div>
      ${sub ? `<div class="sub">${sub}</div>` : ""}</div></div>`;
}

/* Search results */
function gameTile(x) {
  return `<div class="pcard gtile" data-id="${x.id}">
    <div class="pshot"><a href="#/game/${x.id}"><img class="poster" loading="lazy" src="${POSTER(x.cover)}" alt=""></a>
      <span class="badge">${esc((x.type_label || "Game").toUpperCase())}</span>
      ${x.rating ? `<span class="votebadge">${I.star} ${num(x.rating)}</span>` : ""}
      <div class="act">${x.state || x._added ? `<div class="have" title="On your shelf">${I.check}</div>`
        : `<button data-g="want" title="Want to play" aria-label="Add ${esc(x.title)} to Want to play">${I.plus}</button>`}</div></div>
    <a class="t" href="#/game/${x.id}">${esc(x.title)}</a>
    <div class="y">${[x.release_date && x.release_date > nowStamp().slice(0, 10) ? `<b class="amb">${gmSoon(x)}</b>` : x.year ? String(num(x.year)) : "",
      ...(x.platforms || []).slice(0, 3).map(esc)].filter(Boolean).join(" · ")}</div></div>`;
}
function wireGameTiles(root, games) {
  $$(".gtile .act button[data-g]", root).forEach(b => b.onclick = async e => {
    e.preventDefault();
    const c = b.closest(".gtile"), x = games.find(y => String(y.id) === c.dataset.id); if (!x) return;
    b.disabled = true; sparks(b);
    const r = await api("/games/add", { body: { id: x.id, state: "want" } }).catch(() => null);
    if (!r) { b.disabled = false; return; }
    x._added = true; delete CACHE["/games"]; delete CACHE["/games/stats"];
    $(".act", c).innerHTML = `<div class="have" title="On your shelf">${I.check}</div>`;
    undoToast("On your Want to play list", () => { location.hash = "#/games"; }, "See it");
  });
}

/* Settings › Games: link Riot and Steam */
// how far a linked account's history import has got
function gmHistLine(p, h) {
  if (!h) return "";
  const mon = d => new Date(d).toLocaleDateString(undefined, { month: "short", year: "numeric" });
  if (p !== "riot") return h.done ? `<span class="hint">Tracking ${num(h.games || 0)} game${h.games === 1 ? "" : "s"} · lifetime hours included</span>`
    : `<span class="hint">Importing your library…</span>`;
  if (h.done) return `<span class="hint">Full match history${h.oldest ? ` · back to ${mon(h.oldest)}` : ""}</span>`;
  return `<span class="hint">${h.error ? "History import paused" : "Importing match history"}${h.oldest ? ` · back to ${mon(h.oldest)} so far` : "…"}${
    h.error ? " — it picks up again once the Riot key works" : ""}</span>`;
}
function gmAccountsHTML(a) {
  if (!a) return "";
  const by = Object.fromEntries((a.accounts || []).map(x => [x.provider, x]));
  const row = (p, title, help, form) => {
    const x = by[p], avail = a.available[p];
    return `<div class="gm-link" data-p="${p}">
      <div class="gm-link-h"><span class="gm-dot" style="--h:${GM_SRC[p][1]}"></span><b>${title}</b>
        ${x ? `<span class="gm-link-st ${x.error ? "err" : ""}">${x.error ? "Needs attention" : "Linked"}</span>` : ""}</div>
      ${x ? `<div class="gm-link-b"><span><b>${esc(x.display)}</b> · ${num(x.sessions)} session${x.sessions === 1 ? "" : "s"} · ${
          x.last_ok_at ? `synced ${rsAgo(x.last_ok_at)}` : "first sync running…"}</span>
          ${gmHistLine(p, x.history)}
          ${x.error ? `<span class="hint gm-err">${esc(x.error)}</span>` : ""}
          <span class="gm-link-acts"><button class="btn" data-gsync="${p}">Sync now</button>
            <button class="btn ghost" data-gunlink="${p}">Unlink</button></span></div>`
        : avail ? `<div class="hint">${help}</div><div class="rowset gm-link-f">${form}<button class="btn" data-glink="${p}">Link</button></div>`
        : `<div class="hint">${title} isn't set up for the household yet${ME.is_admin ? " — add its key under Household below" : " — ask whoever runs Marquee"}.</div>`}
    </div>`;
  };
  return `<div class="panel gm-panel" id="gmpanel"><h3><span class="h3-ic">${PAD_ICO}</span> Game accounts</h3>
    <p class="hint">Optional. Your history comes across when you link, then new play is logged on its own about every 15 minutes. What you're playing now lands on Playing; older games go on Played.</p>
    ${row("riot", "Riot · League & TFT", "Your Riot ID, as it shows in the client. Every match Riot still keeps comes across — the last month first, then the rest in the background — and every new one after that.",
      `<input id="griot" placeholder="Name#TAG" autocapitalize="none" spellcheck="false">
       <select id="gregion" aria-label="Region">${a.regions.map(r => `<option value="${r}">${{ americas: "Americas", europe: "Europe", asia: "Asia", sea: "SEA" }[r] || r}</option>`).join("")}</select>`)}
    ${row("steam", "Steam", "Your profile link (or SteamID). The profile and its Game details need to be Public in Steam's privacy settings. Every game you've played comes across with its lifetime hours — Steam keeps no session-by-session record, so those hours have no dates; from then on each sitting is logged.",
      `<input id="gsteam" placeholder="steamcommunity.com/id/…" autocapitalize="none" spellcheck="false">`)}
    ${row("psn", "PlayStation", `Sign in at <a class="tlink" href="https://www.playstation.com" target="_blank" rel="noopener">playstation.com</a>, then open <a class="tlink" href="https://ca.account.sony.com/api/v1/ssocookie" target="_blank" rel="noopener">this Sony page</a> and paste the 64-character <b>npsso</b> value. Every PS4 and PS5 game comes across with its lifetime hours, then each sitting is logged. Sony's sign-in lasts about two months; Marquee says when it needs a fresh one.`,
      `<input id="gpsn" type="password" placeholder="npsso" autocomplete="off" autocapitalize="none" spellcheck="false">`)}
    ${row("nintendo", "Nintendo Switch", `Press <b>Open Nintendo sign-in</b> and sign in. On the “Select this person” page, don't press the button: right-click it (long-press on a phone), copy the link and paste it here. Every Switch game comes across with its lifetime hours, then each sitting is logged. Stays signed in for about two years.`,
      `<button class="btn ghost" id="gnsopen" type="button">Open Nintendo sign-in</button>
       <input id="gns" placeholder="npf5c38e31cd085304b://auth#…" autocomplete="off" autocapitalize="none" spellcheck="false">`)}
    <p class="hint">PlayStation and Nintendo use the same unofficial sign-in as Sony's and Nintendo's own apps, so they may stop working without warning.</p>
  </div>`;
}
function wireGmAccounts(refresh) {
  $$("[data-glink]", view).forEach(b => b.onclick = async () => {
    const p = b.dataset.glink;
    const body = p === "riot" ? { riot_id: $("#griot").value.trim(), region: $("#gregion").value }
      : p === "psn" ? { npsso: $("#gpsn").value.trim() } : p === "nintendo" ? { link: $("#gns").value.trim() }
      : { profile: $("#gsteam").value.trim() };
    if (!(body.riot_id || body.profile || body.npsso || body.link)) return;
    b.disabled = true;
    const r = await api(`/games/accounts/${p}`, { body }).catch(() => null);
    b.disabled = false;
    if (!r) return;
    toast(`Linked ${r.display} — your play is on its way`);
    delete CACHE["/games"]; refresh();
    setTimeout(refresh, 9000);
  });
  if ($("#gnsopen")) $("#gnsopen").onclick = async () => {
    const w = window.open("about:blank", "_blank");          // opened now, so popup blockers allow it
    const r = await api("/games/accounts/nintendo/start").catch(() => null);
    if (!r) { if (w) w.close(); return; }
    if (w) w.location = r.url; else location.href = r.url;
  };
  $$("[data-gsync]", view).forEach(b => b.onclick = async () => {
    b.disabled = true; b.textContent = "Syncing…";
    const r = await api(`/games/accounts/${b.dataset.gsync}/sync`, { body: {} }).catch(() => null);
    delete CACHE["/games"]; delete CACHE["/games/stats"];
    if (r) toast(r.error ? r.error : r.busy ? "Already syncing — check back in a minute"
      : r.imported ? `${r.imported} game${r.imported === 1 ? "" : "s"} imported` : r.added ? `${r.added} new session${r.added === 1 ? "" : "s"}` : "Up to date");
    refresh();
  });
  $$("[data-gunlink]", view).forEach(b => b.onclick = async () => {
    const p = b.dataset.gunlink;
    const pick = await ask(`Unlink ${(GM_SRC[p] || [p])[0]}?`, "Unlink, keep my history", "Unlink and remove synced play");
    if (!pick || pick === "cancel") return;
    await api(`/games/accounts/${p}/unlink`, { body: { forget: pick === "secondary" } }).catch(() => {});
    delete CACHE["/games"]; delete CACHE["/games/stats"]; refresh();
  });
}
function gmAdminHTML(g) {
  if (!g) return "";
  const devKey = g.riot_key_at && (Date.now() - new Date(g.riot_key_at)) > 20 * 3600e3;
  return `<div class="toggle-row sm-admin gm-admin"><span>Video games
      <span class="hint">IGDB (a free Twitch developer app) for the catalogue, plus optional Riot and Steam keys so people can link their accounts.${devKey ? " <b class=\"amb\">The Riot key is over 20 hours old — if it's a development key, it has expired.</b>" : ""}</span></span>
    <span class="sm-admin-pick cal-admin">
      <input id="gaigid" placeholder="IGDB client ID" value="${esc(g.igdb_client_id || "")}" autocapitalize="none" spellcheck="false">
      <input id="gaigsec" type="password" placeholder="${g.igdb_secret ? `client secret (${esc(g.igdb_secret)})` : "IGDB client secret"}" autocomplete="new-password">
      <input id="gariot" type="password" placeholder="${g.riot_key ? `Riot key (${esc(g.riot_key)})` : "Riot API key (optional)"}" autocomplete="new-password">
      <input id="gasteam" type="password" placeholder="${g.steam_key ? `Steam key (${esc(g.steam_key)})` : "Steam Web API key (optional)"}" autocomplete="new-password">
      <button class="btn" id="gasave">Save</button></span></div>`;
}
function wireGmAdmin() {
  if (!$("#gasave")) return;
  $("#gasave").onclick = async () => {
    const b = $("#gasave"), body = {};
    const id = $("#gaigid").value.trim();
    if (id !== ($("#gaigid").defaultValue || "")) body.igdb_client_id = id;
    [["#gaigsec", "igdb_client_secret"], ["#gariot", "riot_api_key"], ["#gasteam", "steam_api_key"]].forEach(([q, k]) => {
      const v = $(q).value.trim(); if (v) body[k] = v; });
    if (!Object.keys(body).length) { toast("Nothing changed"); return; }
    b.disabled = true;
    const r = await api("/admin/games", { body }).catch(() => null);
    b.disabled = false;
    if (!r) return;
    ["#gaigsec", "#gariot", "#gasteam"].forEach(q => { $(q).value = ""; });
    const t = r.tested || {}, bad = Object.entries(t).filter(([, v]) => v === false).map(([k]) => ({ igdb: "IGDB", riot: "Riot", steam: "Steam" }[k]));
    toast(bad.length ? `Saved, but ${bad.join(" and ")} didn't accept the key`
      : t.riot === "pending" ? "Saved. Riot takes about a minute to switch a new key on; Marquee syncs as soon as it does."
      : "Saved. Everything answered.");
  };
}

/* ---------- lists ---------- */
// one list summary card (reused on /lists and, via renderProfileLists, on profiles)
function listCard(l) {
  return `<a class="listcard" href="#/list/${l.id}">
    <div class="lc-covers">${(l.posters.length
      ? l.posters.slice(0, 4).map(p => `<img loading="lazy" src="${esc(p)}" alt="">`).join("")
      : `<div class="lc-empty">${I.bookmark}</div>`)}
      ${l.visibility === "public" ? `<span class="lc-vis">${I.globe}Public</span>`
        : l.visibility === "collab" ? `<span class="lc-vis collab">${I.users}Collab</span>` : ""}</div>
    <div class="lc-body"><div class="lc-name">${l.is_default ? I.bookmarkfill : ""} ${esc(l.name)}</div>
      <div class="lc-count">${l.count} ${l.count === 1 ? "title" : "titles"}${l.owner ? ` · ${esc(l.owner)}’s` : ""}</div></div>
  </a>`;
}
function renderLists(d, animate = true) {
  navHere("Lists");
  const rv = animate ? "reveal" : "";
  const shared = d.shared || [];
  view.innerHTML = `<div class="page-head">${crumb("#/profile", "Profile")}</div>
    <div class="page-head"><h1>Lists</h1>
    <button class="btn pri" id="newlist">${I.plus} New list</button></div>
    <div class="list-grid ${rv}">${d.lists.map(listCard).join("")}</div>
    ${shared.length ? `<div class="section" style="margin-top:26px"><h2>Shared with the house</h2><div class="rule"></div></div>
    <div class="list-grid ${rv}">${shared.map(listCard).join("")}</div>` : ""}`;
  $("#newlist").onclick = async () => {
    const s = sheet(`<div class="sh-t">New list</div>
      <input id="ln" placeholder="e.g. Weekend binges" maxlength="60" autofocus>
      <div class="vis-choice" id="vc">
        <button type="button" class="vis-opt on" data-vis="private">
          <span class="vis-ic">${I.lock}</span>
          <span class="vis-txt"><b>Private</b><i>Only you can see this list</i></span>
          <span class="vis-dot"></span>
        </button>
        <button type="button" class="vis-opt" data-vis="public">
          <span class="vis-ic">${I.globe}</span>
          <span class="vis-txt"><b>Public</b><i>Household members can see it on your profile</i></span>
          <span class="vis-dot"></span>
        </button>
        <button type="button" class="vis-opt" data-vis="collab">
          <span class="vis-ic">${I.users}</span>
          <span class="vis-txt"><b>Collaborative</b><i>Everyone in the household can add &amp; remove titles</i></span>
          <span class="vis-dot"></span>
        </button>
      </div>
      <div class="aud-row" id="nlaud" hidden><span class="aud-lbl">Shared with</span>
        <select id="nlaudsel" class="aud-sel">
          <option value="all">Everyone in the household</option>
          <option value="some">Specific people…</option>
        </select></div>
      <div id="nlaudpick" class="aud-pick" hidden></div>
      <button class="btn pri" data-v="save">Create list</button>
      <button class="btn ghost" data-v="cancel">Cancel</button>`, { cls: "editor listnew" });
    setTimeout(() => $("#ln", s.el)?.focus(), 60);
    let nlPicked = [];
    const nlMembers = () => {
      const box = $("#nlaudpick", s.el);
      if (box.dataset.done) return;
      audChips(box, nlPicked, ids => { nlPicked = ids; });
      box.dataset.done = 1;
    };
    $("#nlaudsel", s.el).onchange = e => {
      const some = e.target.value === "some";
      $("#nlaudpick", s.el).hidden = !some;
      if (some) nlMembers();
    };
    s.el.addEventListener("click", async e => {
      const opt = e.target.closest(".vis-opt");
      if (opt) {
        $$(".vis-opt", s.el).forEach(o => o.classList.toggle("on", o === opt));
        const shared = opt.dataset.vis !== "private";
        $("#nlaud", s.el).hidden = !shared;
        $("#nlaudpick", s.el).hidden = !shared || $("#nlaudsel", s.el).value !== "some";
        return;
      }
      if (e.target.closest('[data-v="cancel"]')) return s.close();
      if (e.target.closest('[data-v="save"]')) {
        const name = $("#ln", s.el).value.trim();
        if (!name) return;
        const visibility = $(".vis-opt.on", s.el)?.dataset.vis || "private";
        const shared_with = visibility !== "private" && $("#nlaudsel", s.el).value === "some"
          ? nlPicked : [];
        await api("/lists", { body: { name, visibility, shared_with } });
        delete CACHE["/lists"]; s.close(); routes.lists();
      }
    });
  };
}
routes.lists = () => {
  const c = cached("/lists");
  if (c.stale) renderLists(c.stale);
  else view.innerHTML = `<div class="page-head"><h1>Lists</h1></div>
    <div class="list-grid">${Array.from({ length: 4 }, () => `<div class="sk" style="height:150px;border-radius:14px"></div>`).join("")}</div>`;
  c.refresh(() => seg()[0] === "lists", d => renderLists(d, !c.stale), errorScreen);
};

// search-and-add sheet for putting titles onto a list (used by owners + collaborators)
function listAddSheet(listId, onDone) {
  const s = sheet(`<div class="sh-t">Add titles</div>
    <div class="fav-search"><input id="lq" placeholder="Search shows & movies…" autocapitalize="none" autocomplete="off"></div>
    <div id="lres" class="fav-results"><div class="fav-hint">Type to search TMDB.</div></div>
    <button class="btn ghost" data-v="done">Done</button>`, { cls: "favpicker" });
  const q = $("#lq", s.el), res = $("#lres", s.el);
  let t = null, last = "", added = false;   // last: the term whose results are on screen
  q.oninput = () => {
    clearTimeout(t); const v = q.value.trim();
    if (v.length < 2) { last = ""; res.innerHTML = `<div class="fav-hint">Keep typing…</div>`; return; }
    t = setTimeout(async () => {
      if (v === last) return; last = "";
      res.innerHTML = skRows(3);
      const data = await api("/search?q=" + encodeURIComponent(v), { quiet: true }).catch(() => null);
      if ($("#lq", s.el)?.value.trim() !== v) return;
      if (!data) { last = ""; res.innerHTML = `<div class="fav-hint">Couldn’t search — try again in a moment.</div>`; return; }
      last = v;
      const items = (data.results || []).filter(r => r.poster);
      res.innerHTML = items.length ? items.map(r => `
        <button class="fav-opt" data-t="${r.type}" data-id="${r.id}">
          <img loading="lazy" src="${POSTER(r.poster)}" alt="">
          <span class="fo-mid"><b>${esc(r.title)}</b><span class="fo-sub">${r.type === "show" ? "TV" : "Movie"}${r.year ? " · " + r.year : ""}</span></span>
          <span class="fo-add">${I.plus}</span></button>`).join("")
        : `<div class="fav-hint">No matches.</div>`;
    }, 260);
  };
  res.addEventListener("click", async e => {
    const opt = e.target.closest(".fav-opt"); if (!opt) return;
    opt.classList.add("busy");
    try {
      await api(`/list/${listId}/item`, { body: { item_type: opt.dataset.t, item_id: +opt.dataset.id } });
      refreshListSet();
      sparks(opt); toast("Added"); added = true; delete CACHE["/lists"];
      opt.querySelector(".fo-add").innerHTML = I.check;
      onDone && onDone();   // live-update the list behind the sheet so items appear immediately
    } catch { opt.classList.remove("busy"); }
  });
  s.el.addEventListener("click", e => {
    if (e.target.closest('[data-v="done"]')) { s.close(); if (added) onDone && onDone(); }
  });
  setTimeout(() => q.focus(), 80);
}

// Compact toggle chips for the shared-list audience picker (avatar + name in a
// wrapping row; tap to include/exclude). `wire` gets the array of selected ids
// after each toggle. Members are cached so re-opening the picker is instant.
let _membersCache = null;
async function audChips(box, selected, wire) {
  if (!_membersCache) _membersCache = (await api("/members")).members;
  const sel = new Set(selected || []);
  const others = _membersCache.filter(m => !m.is_me);
  box.innerHTML = `<div class="aud-chips">${others.map(m =>
    `<button type="button" class="aud-chip ${sel.has(m.id) ? "on" : ""}" data-id="${m.id}">
       ${avatarHTML(m, "xs")}<span>${esc(m.display_name)}</span></button>`).join("")}</div>
    <i class="aud-hint">No one picked = everyone.</i>`;
  $$(".aud-chip", box).forEach(c => c.onclick = () => {
    c.classList.toggle("on");
    wire($$(".aud-chip.on", box).map(x => +x.dataset.id));
  });
}

// list sorting (client-side; keys survive across list navigations)
let LISTSORT = "added";
const LIST_SORTS = [
  ["added", "Recently added", (a, b) => (b.added_at || "").localeCompare(a.added_at || "")],
  ["watched", "Recently watched", (a, b) => (b.last_watched || "").localeCompare(a.last_watched || "")],
  ["first", "First watched", (a, b) => (a.first_watched || "~").localeCompare(b.first_watched || "~")],
  ["released", "Newest release", (a, b) => (b.year || 0) - (a.year || 0)],
  ["title", "Title A–Z", (a, b) => (a.title || "").localeCompare(b.title || "")],
];
const listSortLabel = () => (LIST_SORTS.find(s => s[0] === LISTSORT) || LIST_SORTS[0])[1];
const listSortFn = () => (LIST_SORTS.find(s => s[0] === LISTSORT) || LIST_SORTS[0])[2];

// per-item progress: amber bar (in progress) · purple (complete + ended) · red (stopped watching)
function listSortSheet(onPick) {
  const s = sheet(`<div class="sh-t">Sort by</div>
    <div class="sortopts">${LIST_SORTS.map(([k, lab]) =>
      `<button class="sortopt ${k === LISTSORT ? "on" : ""}" data-k="${k}"><span>${lab}</span>${k === LISTSORT ? I.check : ""}</button>`).join("")}</div>`,
    { cls: "editor" });
  s.el.addEventListener("click", e => {
    const o = e.target.closest(".sortopt"); if (!o) return;
    LISTSORT = o.dataset.k; s.close(); onPick();
  });
}

routes.list = async (id, quiet) => {
  if (!quiet) view.innerHTML = `<div class="sk line-sk" style="width:200px;height:26px;margin-bottom:16px"></div>${skRows(4)}`;
  const l = await screenData(`/list/${id}`);
  if (!l) return;
  const owner = l.is_owner, canEdit = l.can_edit ?? owner, vis = l.visibility || "private";
  navHere(l.name);
  const crumbHTML = owner || vis === "collab"
    ? crumb("#/lists", "Lists")
    : crumb(`#/u/${encodeURIComponent(l.owner.username)}`, l.owner.display_name);
  const VIS = [["private", "Private", I.lock], ["public", "Public", I.globe], ["collab", "Collab", I.users]];
  const visNote = { private: "Only you can see this list.",
    public: "Household members can see this on your profile.",
    collab: "Household members can see it and add or remove titles." };
  // list items use the Watch-Next card look: poster + scrim + bottom info overlay w/ progress
  const itemCard = it => {
    const isShow = it.type === "show", total = it.total || 0;
    const watched = Math.min(it.watched || 0, total || (it.watched || 0));
    const complete = total > 0 && watched >= total;
    const pcls = it.archived ? "stopped" : (complete && it.ended) ? "done" : "";
    let line = "", bar = "";
    const isRead = it.type === "book" || it.type === "manga";
    if (isRead) {
      // books + manga speak shelf states; a book in progress gets the same amber bar
      const pct = total ? Math.min(100, Math.round(100 * watched / total)) : 0;
      if (it.state === "finished") line = `${I.check} Read`;
      else if (it.state === "reading") {
        line = total ? `${watched} / ${total} ${it.unit}` : `At ${it.unit === "pages" ? "p." : "ch."} ${it.watched || 0}`;
        if (total) bar = `<div class="pbar"><div class="pbar-track"><div class="pbar-fill" style="--p:${pct}%"></div></div><div class="pbar-num">${pct}%</div></div>`;
      } else line = it.state === "want" ? "Want to read" : (it.year ? "" + it.year : "");
    } else if (!isShow) {
      line = it.watched ? `${I.check} Watched` : (it.year ? "" + it.year : "");
    } else if (it.archived) {
      const pct = total ? Math.round(100 * watched / total) : 0;
      line = "Stopped watching";
      bar = `<div class="pbar"><div class="pbar-track"><div class="pbar-fill stopped" style="--p:${pct}%"></div></div><div class="pbar-num stopped">${pct}%</div></div>`;
    } else if (total) {
      const pct = Math.round(100 * watched / total);
      line = complete ? (it.ended ? "Series complete" : "All caught up") : `${watched} / ${total} watched`;
      bar = `<div class="pbar"><div class="pbar-track"><div class="pbar-fill ${pcls}" style="--p:${pct}%"></div></div><div class="pbar-num ${pcls}">${pct}%</div></div>`;
    } else {
      line = it.year ? "" + it.year : "";
    }
    return `<div class="bcard listcard" data-type="${it.type}" data-id="${it.id}">
      <img class="poster" loading="lazy" src="${POSTER(it.poster)}" alt="">
      <div class="scrim"></div>
      <a class="fill" href="#/${it.type}/${it.id}" aria-label="${esc(it.title)}"></a>
      ${it.ended ? `<span class="ended-tag">${I.flag} Ended</span>` : `<span class="badge">${
        isShow ? "TV" : isRead ? it.type.toUpperCase() : "FILM"}</span>`}
      ${canEdit ? `<button class="lc-rm rmlist" title="Remove from list">${I.x}</button>` : ""}
      <div class="info">
        <div class="t">${esc(it.title)}</div>
        ${line ? `<div class="ep">${line}</div>` : ""}
        ${bar}
      </div>
    </div>`;
  };
  const gridHTML = () => [...l.items].sort(listSortFn()).map(itemCard).join("");
  view.innerHTML = `<div class="page-head">
      ${crumbHTML}
      <div class="ph-actions">
        ${canEdit ? `<button class="iconbtn" id="addtitles" title="Add titles">${I.plus}</button>` : ""}
        <button class="iconbtn" id="sharelist" title="Share">${I.share}</button>
        ${owner && !l.is_default ? `<button class="iconbtn" id="dellist" title="Delete list">${I.trash}</button>` : ""}
      </div>
    </div>
    <h1>${l.is_default ? I.bookmarkfill : ""} ${esc(l.name)} <span class="cnt">· ${l.items.length}</span></h1>
    ${owner
      ? `<div class="vis-seg" id="visseg" role="group" aria-label="List visibility">
           ${VIS.map(([v, lab, ic]) => `<button class="vs-opt ${vis === v ? "on" : ""}" data-vis="${v}">${ic}<span>${lab}</span></button>`).join("")}
         </div>
         <div class="vis-note">${visNote[vis]}</div>
         ${vis !== "private" ? `
         <div class="aud-row"><span class="aud-lbl">Shared with</span>
           <select id="audsel" class="aud-sel">
             <option value="all"${l.shared_with?.length ? "" : " selected"}>Everyone in the household</option>
             <option value="some"${l.shared_with?.length ? " selected" : ""}>Specific people…</option>
           </select></div>
         <div id="audpick" class="aud-pick" ${l.shared_with?.length ? "" : "hidden"}></div>` : ""}`
      : `<div class="list-owner">${avatarHTML(l.owner, "sm")}
           <span class="lo-txt">Shared by <b>@${esc(l.owner.username)}</b></span>
           <span class="vis-pill ${vis}">${vis === "collab" ? `${I.users} Collaborative` : `${I.globe} Public`}</span></div>
         ${vis === "collab" ? `<div class="vis-note">You can add &amp; remove titles on this shared list.</div>` : ""}`}
    ${l.items.length ? `
      ${l.items.length > 1 ? `<div class="list-tools"><button class="ls-btn" id="lsort">${I.sort}<span id="lsortlbl">${listSortLabel()}</span></button></div>` : ""}
      <div class="pgrid reveal" id="listgrid">${gridHTML()}</div>`
      : `<div class="empty">${canEdit ? "This list is empty. Tap + to add titles, or add from any show or movie page." : "This list is empty."}</div>`}`;
  const wireItems = () => {
    if (!canEdit) return;
    $$(".rmlist", view).forEach(b => b.onclick = async e => {
      e.preventDefault(); e.stopPropagation();
      const c = b.closest(".bcard");
      await api(`/list/${id}/item`, { body: { item_type: c.dataset.type, item_id: +c.dataset.id, remove: true } });
      refreshListSet();
      c.style.opacity = ".3"; c.querySelector(".rmlist").disabled = true;
      delete CACHE["/lists"];
      setTimeout(() => routes.list(id, true), 220);
    });
  };
  $("#sharelist").onclick = () => share(l.name, `list/${id}`);
  if ($("#addtitles")) $("#addtitles").onclick = () => listAddSheet(id, () => routes.list(id, true));
  if ($("#lsort")) $("#lsort").onclick = () => listSortSheet(() => {
    const g = $("#listgrid"); if (g) g.innerHTML = gridHTML(); wireItems();
    const lbl = $("#lsortlbl"); if (lbl) lbl.textContent = listSortLabel();
  });
  if ($("#dellist")) $("#dellist").onclick = async () => {
    if (confirm(`Delete the list “${l.name}”?`)) {
      await api(`/list/${id}`, { method: "DELETE" }); delete CACHE["/lists"]; refreshListSet(); location.hash = "#/lists";
    }
  };
  if ($("#visseg")) $$(".vs-opt", view).forEach(b => b.onclick = async () => {
    const next = b.dataset.vis; if (next === vis) return;
    try {
      await api(`/list/${id}/visibility`, { body: { visibility: next } });
      delete CACHE["/lists"];
      toast(next === "collab" ? "Now collaborative" : next === "public" ? "Now public" : "Now private");
      routes.list(id);
    } catch {}
  });
  const renderAudPick = () => {
    const box = $("#audpick"); if (!box) return;
    audChips(box, l.shared_with, async ids => {
      await api(`/list/${id}/visibility`, { body: { visibility: vis, shared_with: ids } });
      l.shared_with = ids; delete CACHE["/lists"];
    });
  };
  if ($("#audsel")) {
    if (!$("#audpick").hidden) renderAudPick();
    $("#audsel").onchange = async e => {
      if (e.target.value === "all") {
        $("#audpick").hidden = true;
        await api(`/list/${id}/visibility`, { body: { visibility: vis, shared_with: [] } });
        l.shared_with = []; delete CACHE["/lists"];
        toast("Shared with everyone");
      } else { $("#audpick").hidden = false; renderAudPick(); }
    };
  }
  wireItems();
};

/* ---------- profile lists integration ----------
   Contract for the profile agent: window.renderProfileLists(username, isMe) -> Promise<htmlString>.
   Renders that user's lists (own → all; others → public only) as a self-contained section
   the profile page can drop into a #profile-lists slot. Cards are <a href> links, so no
   handler wiring is needed by the host. Returns "" when there's nothing to show. */
window.renderProfileLists = async (username, isMe) => {
  let data;
  try { data = await api(`/user/${encodeURIComponent(username)}/lists`); }
  catch { return ""; }
  const lists = data.lists || [];
  const label = isMe ? "My lists" : "Shared lists";
  if (!lists.length) {
    return isMe
      ? `<section class="prof-lists"><div class="section"><h2>${label}</h2><div class="rule"></div></div>
           <div class="empty">You haven't made any lists yet. <a class="tlink" href="#/lists">Create one</a></div></section>`
      : "";
  }
  return `<section class="prof-lists">
    <div class="section"><h2>${label}</h2><div class="rule"></div>
      <span class="cnt">${lists.length}</span></div>
    <div class="list-grid">${lists.map(listCard).join("")}</div></section>`;
};

/* ---------- movie detail ---------- */
routes.movie = async id => {
  const stop = deferSkeleton(`<div class="backdrop"><div class="hero">
    <div class="sk" style="width:136px;aspect-ratio:2/3"></div>
    <div style="flex:1"><div class="sk line-sk" style="max-width:240px;height:26px"></div></div></div></div>`);
  const m = await screenData(`/movie/${id}`, stop);
  if (!m) return;
  const i = m.info || {};
  const chips = [
    i.content_rating && `<span class="chip">${esc(i.content_rating)}</span>`,
    ratingChip(i),
    i.runtime && `<span class="chip">${Math.floor(i.runtime / 60)}h ${i.runtime % 60}m</span>`,
    (i.genres || []).length && `<span class="chip">${esc(i.genres.slice(0, 2).join(" · "))}</span>`,
  ].filter(Boolean).join("");
  navHere(m.title);
  view.innerHTML = `
    <div class="backdrop">${i.backdrop ? `<div class="bg" style="background-image:url('${esc(i.backdrop)}')"></div>` : ""}
      <div class="hero">
        <div class="page-head hero-crumb">${crumb("#/movies", "Movies")}</div>
        <button class="poster-btn" id="artbtn" title="See the artwork">
          <img class="poster" src="${POSTER(m.poster)}" alt="">
          <span class="art-hint">${I.image} Artwork</span></button>
        <div class="hbody"><h1>${esc(m.title)}</h1>
          ${i.tagline ? `<div class="tagline">${esc(i.tagline)}</div>` : ""}
          <div class="chips">${chips}</div>
          <div class="facts">${m.year || ""}${i.directors?.length ? ` · dir. ${esc(i.directors.join(", "))}` : ""}</div>
          <div class="actions">
            <div class="act-main">
              <button class="btn ${m.state === "watched" ? "" : "pri"}" id="mwatch">${I.check} ${m.state === "watched" ? "Watched" : "Mark watched"}</button>
              <span id="reqslot" data-req="movie:${id}"></span>
            </div>
            <div class="act-row">
              <button class="chip-btn fav-chip" id="favchip" aria-pressed="false">${I.star}<span id="favchiplbl">Favorite</span></button>
              <button class="chip-btn" id="maddlist" data-listbtn="movie:${id}">${I.listadd}<span>List</span></button>
              <button class="chip-btn" id="mshare">${I.share}<span>Share</span></button>
              ${i.imdb_id ? `<a class="chip-btn imdb" href="https://www.imdb.com/title/${i.imdb_id}/" target="_blank" rel="noopener"><b>IMDb</b></a>` : ""}
            </div>
          </div>
        </div>
      </div>
    </div>
    <div class="dbody">
    ${i.overview ? `<p class="overview clamp" id="ov">${esc(i.overview)}</p>` : ""}
    <div id="watch-now"></div>
    ${i.cast?.length ? `<div class="section"><h2>Cast</h2><div class="rule"></div></div>${castStrip(i.cast)}` : ""}
    <div id="movie-reviews"></div>
    </div>`;
  if ($("#ov")) $("#ov").onclick = () => $("#ov").classList.toggle("clamp");
  if ($("#artbtn")) $("#artbtn").onclick = () => openGallery("movie", id, m.title);
  $("#mwatch").onclick = () => {
    const b = $("#mwatch");
    const on = b.classList.contains("pri");
    const paint = w => {
      b.innerHTML = `${I.check} ${w ? "Watched" : "Mark watched"}`;
      b.classList.toggle("pri", !w);
    };
    paint(on);
    if (on) sparks(b);
    delete CACHE["/movies"]; delete CACHE["/dashboard"];
    api(`/movie/${id}/state`, { body: { state: on ? "watched" : "none" } })
      .then(() => { m.state = on ? "watched" : null; }, () => paint(m.state === "watched"));
  };
  $("#maddlist").onclick = () => addToListMenu("movie", +id, m.title);
  ensureListSet().then(() => { const b = $("#maddlist"); if (b) paintListBtn(b); });
  $("#mshare").onclick = () => share(m.title, `movie/${id}`);
  wireFavChip("movie", +id);
  mountRequest($("#reqslot"), "movie", +id);
  watchNow("movie", +id, "watch-now");
  $("#movie-reviews").appendChild(await reviewsBlock("movie", +id, { watched: m.state === "watched" }));
};

/* ---------- person / actor ---------- */
routes.person = async id => {
  view.innerHTML = `<div class="perhero"><div class="sk" style="width:120px;height:120px;border-radius:50%"></div>
    <div style="flex:1"><div class="sk line-sk" style="max-width:220px;height:26px"></div></div></div>${skRows(2)}`;
  const p = await screenData(`/person/${id}`);
  if (!p) return;
  navHere(p.name);
  const age = (b, d) => {
    if (!b) return "";
    const end = d ? new Date(d) : new Date();
    let a = end.getFullYear() - new Date(b).getFullYear();
    const m = end.getMonth() - new Date(b).getMonth();
    if (m < 0 || (m === 0 && end.getDate() < new Date(b).getDate())) a--;
    return a;
  };
  const meta = [
    p.known_for && `Known for ${esc(p.known_for)}`,
    p.birthday && `Born ${fmtDate(p.birthday)}${p.deathday ? "" : ` · ${age(p.birthday)}`}`,
    p.deathday && `Died ${fmtDate(p.deathday)} · ${age(p.birthday, p.deathday)}`,
    p.place && esc(p.place),
  ].filter(Boolean).join(" · ");
  view.innerHTML = `
    <div class="page-head">${crumb("#/search", "Search")}</div>
    <div class="perhero reveal">
      <div class="per-face">${p.img ? `<img src="${esc(p.img)}" alt="">` : personGlyph()}</div>
      <div class="per-body"><h1>${esc(p.name)}</h1>
        <div class="per-meta">${meta}</div>
        <div class="actions">
          <button class="iconbtn lg" id="pshare" title="Share">${I.share}</button>
          ${p.imdb_id ? `<a class="btn" href="https://www.imdb.com/name/${p.imdb_id}/" target="_blank" rel="noopener">IMDb</a>` : ""}
        </div>
      </div>
    </div>
    ${p.bio ? `<p class="overview clamp" id="ov">${esc(p.bio)}</p>` : ""}
    <div class="section"><h2>Filmography</h2><div class="rule"></div><span class="cnt">${p.credits.length}</span></div>
    <div class="pgrid reveal">${p.credits.map(c => `
      <div class="pcard"><div class="pshot"><a href="#/${c.type}/${c.id}"><img class="poster" loading="lazy" src="${POSTER(c.poster)}" alt=""></a>
        <span class="badge">${c.type === "show" ? "TV" : "FILM"}</span>
        ${c.vote ? `<span class="votebadge">${I.star} ${c.vote}</span>` : ""}</div>
        <div class="t">${esc(c.title)}</div>
        <div class="y">${c.character ? esc(c.character) : (c.year || "")}</div></div>`).join("")}</div>`;
  if ($("#ov")) $("#ov").onclick = () => $("#ov").classList.toggle("clamp");
  $("#pshare").onclick = () => share(p.name, `person/${id}`);
};

/* ---------- what you've watched: rails on the profile, grids behind them ---------- */
function watchedTile(it, kind) {
  // films, books and manga are dated by when you finished them; shows count episodes
  const sub = kind !== "shows"
    ? (it.watched_at ? fmtDate(it.watched_at.slice(0, 10)) : it.by || String(it.year || ""))
    : `${it.watched}${it.aired ? " / " + it.aired : ""} ${it.watched === 1 ? "episode" : "episodes"}`;
  return `<a class="wsc" href="#/${it.type}/${it.id}">
    <span class="wsc-art"><img class="poster" loading="lazy" src="${POSTER(it.poster)}" alt="">
      ${it.rating ? `<span class="badge">${num(it.rating)}/10</span>` : ""}
      ${kind === "shows" && it.aired && it.watched >= it.aired && it.ended
        ? `<span class="wsc-done" title="Finished">${I.check}</span>` : ""}
      <span data-listmark="${it.type}:${it.id}">${listMark(it.type, it.id)}</span></span>
    <span class="wsc-t">${esc(it.title)}</span>
    <span class="wsc-y">${esc(sub)}</span></a>`;
}
/* Grid split by the year you watched it — the same shape as the History timeline,
   so scrolling back through the years reads the way it does there. */
function watchedYearsHTML(items, kind, animate = true) {
  const groups = [];
  for (const it of items) {
    const y = (it.watched_at || "").slice(0, 4) || "?";
    const last = groups[groups.length - 1];
    if (last && last.year === y) last.items.push(it);
    else groups.push({ year: y, items: [it] });
  }
  return groups.map(g => `
    <div class="yr-div"><b>${g.year === "?" ? "No date" : g.year}</b>
      <span>${watchedNoun(kind, g.items.length)}</span>
      <i></i></div>
    <div class="pgrid ${animate ? "reveal" : ""}">${g.items.map(x => watchedTile(x, kind)).join("")}</div>`
  ).join("");
}
const watchedHref = (username, kind, me) =>
  me ? `#/watched/${kind}` : `#/u/${encodeURIComponent(username)}/watched/${kind}`;
const watchedNoun = (kind, n) => `${n} ${{ shows: "series", movies: n === 1 ? "film" : "films",
  books: n === 1 ? "book" : "books", manga: "manga" }[kind]}`;
// the grid's tabs: books / manga only exist for members who keep that shelf
const watchedKinds = feats => [["shows", "Shows"], ["movies", "Films"],
  ...(feats?.books ? [["books", "Books"]] : []), ...(feats?.manga ? [["manga", "Manga"]] : [])];

async function loadWatchedRails(username, me, host, feats = {}) {
  const slot = $("#watched-rails", host);
  if (!slot) return;
  const who = me ? "me" : username;
  const kinds = watchedKinds(feats).map(([k]) => k);
  const data = await Promise.all(kinds.map(k =>
    api(`/watched/${encodeURIComponent(who)}/${k}?limit=14`).catch(() => null)));
  const titles = me
    ? { shows: "Shows you've watched", movies: "Films you've watched", books: "Books you've read", manga: "Manga you've read" }
    : { shows: "Shows watched", movies: "Films watched", books: "Books read", manga: "Manga read" };
  const rail = (d, kind, title) => {
    if (!d || !d.items.length) return "";
    return `<div class="section"><h2>${title}</h2><div class="rule"></div>
        <a class="cnt seeall" href="${watchedHref(username, kind, me)}">${d.total} · Show all ${I.chevR}</a></div>
      <div class="wstrip">${d.items.map(x => watchedTile(x, kind)).join("")}</div>`;
  };
  if (!$("#watched-rails", host)) return;
  slot.innerHTML = kinds.map((k, i) => rail(data[i], k, titles[k])).join("");
  ensureListSet().then(() => paintListMarks(slot));
}

routes.watched = async (username, kind = "shows") => {
  if (!["shows", "movies", "books", "manga"].includes(kind)) kind = "shows";
  const me = !username || username.toLowerCase() === (ME.username || "").toLowerCase();
  const who = me ? "me" : username;
  view.innerHTML = `<div class="page-head">${crumb(me ? "#/profile" : `#/u/${username}`, "Profile")}</div>
    ${skRows(3)}`;
  let d;
  try { d = await api(`/watched/${encodeURIComponent(who)}/${kind}?limit=48`); }
  catch { view.innerHTML = `<div class="empty">Couldn’t load that.</div>`; return; }
  if (seg()[0] !== "watched" && seg()[2] !== "watched") return;
  const name = me ? "You" : (d.user.display_name || d.user.username);
  const kinds = watchedKinds(d.user.features);
  const what = kinds.length > 2 ? "watched & read" : "watched";
  navHere(`${name} · ${what}`);
  view.innerHTML = `<div class="page-head">${crumb(me ? "#/profile" : `#/u/${username}`, "Profile")}</div>
    <h1>${me ? what[0].toUpperCase() + what.slice(1) : esc(name) + "’s " + what}</h1>
    <div class="tabs">${kinds.map(([k, l]) =>
      `<button class="${kind === k ? "on" : ""}" data-k="${k}">${l}</button>`).join("")}</div>
    <div class="sub-h">${watchedNoun(kind, d.total)}</div>
    <div id="wbody">${watchedYearsHTML(d.items, kind)}</div>
    <div class="loadmore" id="wmore">${d.next != null
      ? `<button class="btn" id="wmorebtn">Load more</button>` : ""}</div>`;
  ensureListSet().then(() => paintListMarks(view));
  // the two tabs are one screen, not two: swap in place so Back still means "profile"
  $$(".tabs button", view).forEach(b => b.onclick = () => {
    const href = watchedHref(username, b.dataset.k, me);
    history.replaceState(history.state, "", href);
    routes.watched(username, b.dataset.k);
  });
  let next = d.next, items = d.items.slice();
  const wire = () => {
    const b = $("#wmorebtn"); if (!b) return;
    b.onclick = async () => {
      b.disabled = true; b.textContent = "Loading…";
      const more = await api(`/watched/${encodeURIComponent(who)}/${kind}?limit=48&offset=${next}`)
        .catch(() => null);
      if (!more) { b.disabled = false; b.textContent = "Load more"; return; }
      items = items.concat(more.items);
      next = more.next;
      // re-render the whole body: a new page can land inside a year that's already
      // on screen, so appending cards blindly would strand them under the wrong divider
      $("#wbody").innerHTML = watchedYearsHTML(items, kind, false);
      $("#wmore").innerHTML = next != null ? `<button class="btn" id="wmorebtn">Load more</button>` : "";
      paintListMarks(view);
      wire();
    };
  };
  wire();
};

/* ---------- profile hub ---------- */
/* ---------- profile hub (identity · favorites · stats · recap · other members) ---------- */
const STAR_O = `<svg viewBox="0 0 24 24" fill="none"><path d="M12 3.6l2.5 5.2 5.7.7-4.2 4 1.1 5.7L12 16.4l-5.1 2.8 1.1-5.7-4.2-4 5.7-.7z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`;
const PIN_ICON = `<svg viewBox="0 0 24 24" fill="none"><path d="M9 3h6l-1 6 3 3v2H7v-2l3-3-1-6z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M12 14v7" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>`;
const backIcon = `<svg viewBox="0 0 24 24" fill="none"><path d="M15 5.5 8 12l7 6.5" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

let FAVSET = null;
async function ensureFavSet() {
  if (FAVSET) return FAVSET;
  try { FAVSET = new Set((await api("/favorites")).favorites.map(f => f.type + ":" + f.id)); }
  catch { FAVSET = new Set(); }
  return FAVSET;
}
function syncFavSet(favs) { FAVSET = new Set(favs.map(f => f.type + ":" + f.id)); }

const headPill = (v, l) => `<div class="hp"><div class="hp-v">${v}</div><div class="hp-l">${l}</div></div>`;
function headPills(h) {
  // reading only arrives for members who keep a shelf: it gets its own band under the
  // watch numbers (two wide cells, or four when books and manga are both on)
  const rd = [["books", "books"], ["pages", "pages"], ["manga", "manga"], ["chapters", "chapters"]]
    .filter(([k]) => h[k] != null);
  return `<div class="headrow">
    ${headPill((h.shows || 0).toLocaleString(), "shows")}
    ${headPill((h.episodes || 0).toLocaleString(), "episodes")}
    ${headPill((h.movies || 0).toLocaleString(), "movies")}
    ${headPill((h.hours || 0).toLocaleString(), "hours")}
    ${rd.map(([k, l]) => `<div class="hp hp-rd${rd.length === 2 ? " wide" : ""}"><div class="hp-v">${
      (h[k] || 0).toLocaleString()}</div><div class="hp-l">${l}</div></div>`).join("")}
    ${h.games != null ? `<div class="hp hp-rd wide"><div class="hp-v">${(h.games || 0).toLocaleString()}</div><div class="hp-l">games</div></div>
      <div class="hp hp-rd wide"><div class="hp-v">${(h.game_hours || 0).toLocaleString()}</div><div class="hp-l">hours played</div></div>` : ""}</div>`;
}

function favCardHTML(f, me) {
  return `<div class="favcard" data-fk="${f.type}:${f.id}"${me ? ' draggable="true"' : ""}>
    <a class="favcard-link" href="#/${f.type}/${f.id}" aria-label="${esc(f.title)}">
      <span class="favposter"><img loading="lazy" src="${POSTER(f.poster)}" alt=""></span>
      <span class="fav-t">${esc(f.title)}</span>
      <span class="fav-y">${f.type === "book" || f.type === "manga"
        ? (f.type === "book" ? "Book" : "Manga") + (f.year ? " · " + f.year : "") : f.year || ""}</span></a>
    ${me ? `<div class="fav-edit">
      <button class="fav-pin" title="Pin to front" aria-label="Pin to front">${PIN_ICON}</button>
      <button class="fav-x" title="Remove favorite" aria-label="Remove favorite">${I.x}</button></div>` : ""}
  </div>`;
}
function favStripHTML(favs, me) {
  if (!favs.length && !me)
    return `<div class="fav-empty">No favorites picked yet.</div>`;
  return favs.map(f => favCardHTML(f, me)).join("") +
    (me ? `<button class="favadd" id="favadd"><span class="favadd-plus">${I.plus}</span><span>Add favorite</span></button>` : "");
}

function wireFavorites(host, me) {
  if (!me) return;
  const strip = $("#favstrip", host);
  const repaint = favs => { syncFavSet(favs); strip.innerHTML = favStripHTML(favs, me); wireFavAdd(); };
  const wireFavAdd = () => { const a = $("#favadd", strip); if (a) a.onclick = () => favPicker(repaint); };
  wireFavAdd();
  strip.addEventListener("click", async e => {
    const card = e.target.closest(".favcard"); if (!card) return;
    const [t, id] = card.dataset.fk.split(":");
    if (e.target.closest(".fav-x")) {
      e.preventDefault();
      try { repaint((await api(`/favorites/${t}/${id}`, { method: "DELETE" })).favorites); } catch {}
    } else if (e.target.closest(".fav-pin")) {
      e.preventDefault();
      const order = [[t, id], ...[...strip.querySelectorAll(".favcard")]
        .filter(c => c !== card).map(c => c.dataset.fk.split(":"))];
      try { repaint((await api("/favorites/reorder", { body: { order } })).favorites); } catch {}
    }
  });
  /* drag-to-reorder (desktop) */
  let dragging = null;
  strip.addEventListener("dragstart", e => { dragging = e.target.closest(".favcard"); if (dragging) dragging.classList.add("drag"); });
  strip.addEventListener("dragend", async () => {
    if (!dragging) return;
    dragging.classList.remove("drag");
    const order = [...strip.querySelectorAll(".favcard")].map(c => c.dataset.fk.split(":"));
    dragging = null;
    try { syncFavSet((await api("/favorites/reorder", { body: { order } })).favorites); } catch {}
  });
  strip.addEventListener("dragover", e => {
    if (!dragging) return; e.preventDefault();
    const after = [...strip.querySelectorAll(".favcard:not(.drag)")].find(c => {
      const r = c.getBoundingClientRect(); return e.clientX < r.left + r.width / 2;
    });
    if (after) strip.insertBefore(dragging, after);
    else strip.insertBefore(dragging, $("#favadd", strip));
  });
}

function favPicker(onDone) {
  // readers can also pin books / manga — picked from their own shelf (a book only
  // exists in Marquee once it's on someone's shelf, so search would dead-end)
  const f = (ME && ME.features) || {};
  const modes = [["screen", "Shows & movies"], ...(f.books ? [["book", "Books"]] : []),
    ...(f.manga ? [["manga", "Manga"]] : [])];
  let mode = "screen", shelf = null;
  const s = sheet(`<div class="sh-t">Add a favorite</div>
    ${modes.length > 1 ? `<div class="tabs fav-modes">${modes.map(([m, l]) =>
      `<button data-m="${m}" class="${m === mode ? "on" : ""}">${l}</button>`).join("")}</div>` : ""}
    <div class="fav-search"><span class="fs-ic">${I.eye && ""}</span>
      <input id="fq" placeholder="Search shows & movies…" autocapitalize="none" autocomplete="off"></div>
    <div id="fres" class="fav-results"><div class="fav-hint">Type to search TMDB.</div></div>`, { cls: "favpicker" });
  const q = $("#fq", s.el), res = $("#fres", s.el);
  let t = null, last = "", shelfFailed = false;   // last: the term whose results are on screen
  const shelfHTML = () => {
    if (!shelf) return shelfFailed ? `<div class="fav-hint">Couldn’t load your shelf — tap the tab to try again.</div>` : skRows(3);
    const v = q.value.trim().toLowerCase();
    const rank = { finished: 0, reading: 1, want: 2 };
    const rows = (mode === "book" ? shelf.books : shelf.manga);
    const all = [...rows.finished, ...rows.reading, ...rows.want]
      .filter(r => !v || (r.title || "").toLowerCase().includes(v) || (r.author || "").toLowerCase().includes(v))
      .sort((a, b) => rank[a.state] - rank[b.state]);
    return all.length ? all.slice(0, 40).map(r => `
      <button class="fav-opt" data-t="${mode}" data-id="${r.id}">
        <img loading="lazy" src="${POSTER(r.cover)}" alt="">
        <span class="fo-mid"><b>${esc(r.title)}</b><span class="fo-sub">${esc(
          r.state === "finished" ? "Read" : r.state === "reading" ? "Reading" : "Want to read")}${
          mode === "book" && r.author ? " · " + esc(r.author) : r.year ? " · " + r.year : ""}</span></span>
        <span class="fo-add">${I.plus}</span></button>`).join("")
      : `<div class="fav-hint">${v ? "Nothing on your shelf matches." : "Your shelf is empty."}</div>`;
  };
  $$(".fav-modes button", s.el).forEach(b => b.onclick = async () => {
    mode = b.dataset.m; last = "";
    $$(".fav-modes button", s.el).forEach(x => x.classList.toggle("on", x === b));
    q.placeholder = mode === "screen" ? "Search shows & movies…" : `Filter your ${mode === "book" ? "books" : "manga"}…`;
    if (mode === "screen") { q.oninput(); return; }
    shelfFailed = false;
    res.innerHTML = shelfHTML();
    if (!shelf) {
      try {
        shelf = await api("/reading", { quiet: true });
        ["books", "manga"].forEach(k => { shelf[k] = { finished: [], reading: [], want: [], ...shelf[k] }; });
      } catch { shelfFailed = true; }
      if (mode !== "screen") res.innerHTML = shelfHTML(); }
  });
  q.oninput = () => {
    if (mode !== "screen") { res.innerHTML = shelfHTML(); return; }
    clearTimeout(t); const v = q.value.trim();
    if (v.length < 2) { last = ""; res.innerHTML = `<div class="fav-hint">${v ? "Keep typing…" : "Type to search TMDB."}</div>`; return; }
    t = setTimeout(async () => {
      if (v === last || mode !== "screen") return; last = "";
      res.innerHTML = skRows(3);
      const data = await api("/search?q=" + encodeURIComponent(v), { quiet: true }).catch(() => null);
      if ($("#fq", s.el)?.value.trim() !== v || mode !== "screen") return;
      if (!data) { last = ""; res.innerHTML = `<div class="fav-hint">Couldn’t search — try again in a moment.</div>`; return; }
      last = v;
      const items = (data.results || []).filter(r => r.poster);
      res.innerHTML = items.length ? items.map(r => `
        <button class="fav-opt" data-t="${r.type}" data-id="${r.id}">
          <img loading="lazy" src="${POSTER(r.poster)}" alt="">
          <span class="fo-mid"><b>${esc(r.title)}</b><span class="fo-sub">${r.type === "show" ? "TV" : "Movie"}${r.year ? " · " + r.year : ""}</span></span>
          <span class="fo-add">${I.plus}</span></button>`).join("")
        : `<div class="fav-hint">No matches.</div>`;
    }, 260);
  };
  res.addEventListener("click", async e => {
    const opt = e.target.closest(".fav-opt"); if (!opt) return;
    opt.classList.add("busy");
    try {
      const r = await api("/favorites", { body: { item_type: opt.dataset.t, item_id: +opt.dataset.id } });
      toast("Added to favorites"); s.close();
      delete CACHE["/profile"]; onDone && onDone(r.favorites);
    } catch { opt.classList.remove("busy"); }
  });
  setTimeout(() => q.focus(), 80);
}

/* expose for future detail-page use (not wired into detail pages here — integration contract) */
window.favoriteBtn = (itemType, itemId, isFav) =>
  `<button class="favbtn ${isFav ? "on" : ""}" data-fav="${itemType}:${itemId}" aria-pressed="${!!isFav}"
     title="${isFav ? "In favorites" : "Add to favorites"}">${isFav ? I.star : STAR_O}</button>`;
window.toggleFavorite = async (itemType, itemId) => {
  const key = itemType + ":" + itemId, set = await ensureFavSet(), on = set.has(key);
  try {
    if (on) { await api(`/favorites/${itemType}/${itemId}`, { method: "DELETE" }); set.delete(key); toast("Removed from favorites"); }
    else { await api("/favorites", { body: { item_type: itemType, item_id: itemId } }); set.add(key); toast("Added to favorites"); }
  } catch { return; }
  delete CACHE["/profile"];
  $$(`[data-fav="${key}"]`).forEach(b => {
    const nowOn = set.has(key);
    b.classList.toggle("on", nowOn); b.setAttribute("aria-pressed", nowOn);
    b.innerHTML = nowOn ? I.star : STAR_O;
  });
  return set.has(key);
};

// well-integrated favorite chip for show / movie detail pages (id="favchip" in the action row)
async function wireFavChip(type, id) {
  const chip = $("#favchip"); if (!chip) return;
  const key = type + ":" + id;
  const paint = on => {
    chip.classList.toggle("on", on);
    chip.setAttribute("aria-pressed", on);
    const lbl = $("#favchiplbl"); if (lbl) lbl.textContent = on ? "Favorited" : "Favorite";
  };
  paint((await ensureFavSet()).has(key));
  chip.onclick = async () => { await toggleFavorite(type, id); paint((FAVSET || new Set()).has(key)); };
}

function recapTeaser(me, p) {
  const years = p.recap_years || [];
  const first = me ? "Your" : esc((p.username || "").split(" ")[0] || "Their") + "’s";
  if (years.length) {
    const y = years[0];
    const href = me ? `#/recap/${y}` : `#/u/${encodeURIComponent(p.username)}/recap/${y}`;
    return `<a class="recap-teaser reveal" href="${href}">
      <div class="rt-glow"></div>
      <div class="rt-body">
        <div class="rt-kicker">Year in Review</div>
        <div class="rt-title">${first} ${y}, now showing</div>
        <div class="rt-sub">The year in lights, with a quiz, a ticket and a few surprises</div>
      </div>
      <div class="rt-go">${I.chevR}</div></a>`;
  }
  if (me && p.recap_soon) {
    return `<div class="recap-teaser locked reveal">
      <div class="rt-glow"></div>
      <div class="rt-body">
        <div class="rt-kicker">Year in Review</div>
        <div class="rt-title">${p.recap_year || new Date().getFullYear()} is still being written</div>
        <div class="rt-sub">Premieres ${p.recap_release ? fmtDate(p.recap_release).replace(/,? \d{4}$/, "") : "in December"} ${I.lock}</div>
      </div>
      <div class="rt-go">${I.lock}</div></div>`;
  }
  return "";
}

async function loadMembers(host) {
  const slot = $("#members-strip", host); if (!slot) return;
  let data; try { data = await api("/members"); } catch { return; }
  const others = data.members;
  if (others.length <= 1) { slot.remove(); return; }
  slot.innerHTML = `<div class="section"><h2>Household</h2><div class="rule"></div>
      <span class="cnt">${others.length}</span></div>
    <div class="member-strip">${others.map(m => `
      <a class="member ${m.is_me ? "me" : ""}" href="#/${m.is_me ? "profile" : "u/" + encodeURIComponent(m.username)}">
        ${avatarHTML(m, "md")}<span class="mem-n">${esc(m.display_name)}${m.is_me ? " (you)" : ""}</span></a>`).join("")}</div>`;
}

async function loadProfileStats(statsPath, advPath, host) {
  const box = $("#prof-stats", host); if (!box) return;
  const c = cached(statsPath);
  const paint = d => { if ($("#prof-stats", host)) { box.innerHTML = statsSection(d); wireStats(box); } };
  if (c.stale) paint(c.stale);
  c.refresh(() => !!$("#prof-stats", host), paint);
  /* advanced stats stream in under the core numbers */
  try {
    const a = await api(advPath);
    const adv = $("#prof-adv", host);
    if (adv && a) { adv.innerHTML = advancedSection(a); wireStats(adv); }
  } catch { /* advanced is best-effort */ }
}

/* The reading corner of a profile — a compact cut of the Reading stats screen (same
   tiles + column chart vocabulary) for any member who keeps a shelf. The API 404s
   for members without one, which simply leaves the slot empty. */
function profileReadingHTML(d, me, first) {
  const tile = (hue, v, l, sub) =>
    `<div class="tile" style="--tc:var(--c-${hue})"><div class="v">${v}</div>
      <div class="l">${l}</div>${sub ? `<div class="sub">${sub}</div>` : ""}</div>`;
  const months = [];
  for (let i = 11; i >= 0; i--) { const dt = new Date(); dt.setDate(1); dt.setMonth(dt.getMonth() - i);
    months.push(`${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}`); }
  const block = (name, s, unit, both) => {
    if (!s) return "";
    const T = s.totals, byM = Object.fromEntries(s.monthly || []);
    const vals = months.map(m => byM[m] || 0);
    const yr = vals.reduce((a, b) => a + b, 0);
    if (!T.all && !s.finished.all && !s.reading_now)
      return `${both ? `<div class="sub-h">${name}</div>` : ""}<div class="empty prd-empty">No ${unit} logged yet.</div>`;
    return `${both ? `<div class="sub-h">${name}</div>` : ""}
      <div class="tiles prd-tiles">
        ${tile("amber", s.finished.year, "finished this year", `${s.finished.all} all-time · ${s.reading_now} on the go`)}
        ${tile("blue", `${yr.toLocaleString()}<small class="unit">${unit}</small>`, "last 12 months",
          `${T.month.toLocaleString()} in the last 30 days`)}
        ${tile("green", `${s.streak.current}<small class="unit">${s.streak.current === 1 ? "day" : "days"}</small>`,
          "reading streak", `best ${s.streak.longest}`)}
        ${s.pace ? tile("violet", `${s.pace}<small class="unit">${unit}/hr</small>`, "reading pace",
            s.avg_session_min ? `avg session ${s.avg_session_min} min` : "")
          : tile("violet", `${T.hours_all}<small class="unit">hrs</small>`, "in sessions", `${T.sessions} log entries`)}
      </div>
      ${yr ? `<div class="chart"><div class="ch-head"><h3>${unit[0].toUpperCase() + unit.slice(1)} by month</h3>
        <span class="ch-badge">${yr.toLocaleString()} ${unit}</span></div>
        ${colBar(months.map((m, i) => ({ label: MONTHS[+m.slice(5) - 1] + " " + m.slice(0, 4),
          xlabel: MONTHS[+m.slice(5) - 1].slice(0, 1), v: vals[i], color: "var(--c-amber)" })), unit)}</div>` : ""}`;
  };
  const both = !!(d.books && d.manga);
  return `<div class="section"><h2>${me ? "Your reading" : esc(first) + "’s reading"}</h2><div class="rule"></div>
      ${me ? `<a class="cnt seeall" href="#/reading/stats">All stats ${I.chevR}</a>` : ""}</div>
    ${block("Books", d.books, "pages", both)}${block("Manga", d.manga, "chapters", both)}`;
}
async function loadProfileReading(username, me, feats, first, host) {
  const box = $("#prof-reading", host);
  if (!box || !(feats && (feats.books || feats.manga))) return;
  const c = cached(`/profile/${encodeURIComponent(username)}/reading/stats`);
  const paint = d => { if (!$("#prof-reading", host)) return;
    box.innerHTML = profileReadingHTML(d, me, first); wireStats(box); };
  if (c.stale) paint(c.stale);
  c.refresh(() => !!$("#prof-reading", host), paint);
}

// Profile banner as a *true* progressive blur: several copies of the same image at
// stepped blur radii, each revealed by a feathered gradient mask so neighbouring
// blur levels crossfade into one continuous ramp — sharp at the top, dissolving
// (blur + dark) into the page by the bottom. A uniform filter:blur() can't do this.
function bannerLayers(url) {
  if (!url) return "";
  const u = `url('${esc(url)}')`;
  return `<div class="pb-stack" style="--img:${u}">
    <div class="pb-l pb-l0"></div><div class="pb-l pb-l1"></div><div class="pb-l pb-l2"></div>
    <div class="pb-l pb-l3"></div><div class="pb-l pb-l4"></div><div class="pb-tint"></div></div>`;
}

routes.profile = async (username) => {
  const me = !username || username.toLowerCase() === (ME.username || "").toLowerCase();
  const ppath = me ? "/profile" : "/profile/" + encodeURIComponent(username);
  const c = cached(ppath);
  const render = p => {
    syncFavSet(p.favorites || []);
    navHere(me ? "Profile" : p.display_name);
    const statsPath = me ? "/stats" : `/profile/${encodeURIComponent(username)}/stats`;
    const advPath = me ? "/stats/advanced" : `/profile/${encodeURIComponent(username)}/stats/advanced`;
    view.innerHTML = `
      ${me ? "" : `<div class="page-head">${crumb("#/profile", "Your profile")}</div>`}
      <div class="prof-hero reveal${p.banner ? " has-banner" : ""}">
        <div class="prof-banner" id="banner">${bannerLayers(p.banner)}</div>
        ${me ? `<a class="prof-gear" href="#/settings" title="Settings & Plex" aria-label="Settings">${gearIcon()}</a>
        <button class="banner-edit" id="banneredit" title="Change banner" aria-label="Change banner">${I.image}</button>` : ""}
        <div class="prof-av" id="avwrap">${avatarHTML(p, "xl")}
          ${me ? `<button class="av-edit" id="avedit" title="Change photo">${I.camera}</button>
          <input type="file" id="avfile" accept="image/png,image/jpeg,image/webp" hidden>` : ""}</div>
        <div class="prof-name">${esc(p.display_name)}</div>
        <div class="prof-sub">@${esc(p.username)}${p.is_admin ? " · admin" : ""}${p.member_since ? ` · since ${fmtDate(p.member_since.slice(0, 10))}` : ""}</div>
        ${headPills(p.headline || {})}
        ${me ? `<button class="btn" id="editprof">${I.edit} Edit profile</button>` : ""}
      </div>

      <div class="section reveal"><h2>Favorites</h2><div class="rule"></div></div>
      <div class="fav-shelf reveal"><div class="fav-strip" id="favstrip">${favStripHTML(p.favorites || [], me)}</div></div>

      ${recapTeaser(me, p)}

      <div id="watched-rails"></div>

      <div id="profile-lists"></div>

      ${me ? `<div class="hublinks reveal">
        <a class="hublink" href="#/lists">${I.bookmark}<span>My Lists</span>${I.chevR}</a>
        <a class="hublink" href="#/history">${I.ticket}<span>History</span>${I.chevR}</a>
        <a class="hublink" href="#/requests" data-brq-link hidden>${BRQ_ICO}<span>Book requests</span>${I.chevR}</a>
      </div>` : ""}

      <div id="members-strip"></div>

      <div class="section reveal"><h2>${me ? "Your numbers" : esc(p.display_name.split(" ")[0]) + "’s numbers"}</h2><div class="rule"></div></div>
      <div id="prof-stats">${statsSkeleton()}</div>
      <div id="prof-adv"></div>
      <div id="prof-reading" class="stats-wrap"></div>

      ${me ? `<button class="btn signout" id="signout">Sign out</button>` : ""}`;

    if (me) {
      $("#avedit").onclick = () => $("#avfile").click();
      $("#avfile").onchange = async () => {
        const f = $("#avfile").files[0]; if (!f) return;
        $("#avfile").value = "";
        const blob = await cropImage(f);
        if (!blob) return;
        const fd = new FormData(); fd.append("file", new File([blob], "avatar.jpg", { type: "image/jpeg" }));
        const r = await api("/profile/avatar", { method: "POST", body: fd });
        ME.avatar = r.avatar; p.avatar = r.avatar; delete CACHE["/profile"];
        $("#avwrap").querySelector(".avatar").outerHTML = avatarHTML({ ...p, avatar: r.avatar }, "xl");
        paintAvatars(); toast("Photo updated");
      };
      $("#editprof").onclick = () => editProfile(p);
      $("#banneredit").onclick = () => bannerSheet(p, url => {
        p.banner = url; delete CACHE[ppath];
        const bn = $("#banner");
        if (bn) bn.innerHTML = bannerLayers(url);
        $(".prof-hero")?.classList.toggle("has-banner", !!url);
      });
      $("#signout").onclick = async () => {
        if (await ask("Sign out of Marquee on this device?", "Sign out", null) !== "primary") return;
        await api("/logout", { body: {} }).catch(() => {}); ME = null; resetUserState(); routes.login(); };
    }
    wireFavorites(view, me);
    loadWatchedRails(p.username, me, view, p.features);
    loadMembers(view);
    brqEnabled().then(on => { const l = $("[data-brq-link]", view); if (l) l.hidden = !on; });
    loadProfileStats(statsPath, advPath, view);
    loadProfileReading(p.username, me, p.features, p.display_name.split(" ")[0], view);
    if (window.renderProfileLists) {
      window.renderProfileLists(p.username, me)
        .then(html => { const s = $("#profile-lists"); if (s) s.innerHTML = html; })
        .catch(() => { /* lists feature unavailable — leave the slot empty */ });
    }
  };

  if (c.stale) render(c.stale);
  else view.innerHTML = `<div class="prof-hero"><div class="sk" style="width:104px;height:104px;border-radius:50%;margin:12px auto"></div></div>${statsSkeleton()}`;
  c.refresh(() => { const s = seg(); return s[0] === "profile" || s[0] === "u"; }, render, errorScreen);
};

function editProfile(p) {
  const s = sheet(`<div class="sh-t">Edit profile</div>
    <label>Display name</label><input id="dn" value="${esc(p.display_name)}" maxlength="40">
    <label>Username</label><input id="un" value="${esc(p.username)}" autocapitalize="none">
    <label>New password <span class="hint">(leave blank to keep current)</span></label>
    <input id="pw" type="password" placeholder="••••••••" autocomplete="new-password">
    <button class="btn pri" data-v="save">Save changes</button>
    <button class="btn ghost" data-v="cancel">Cancel</button>`, { cls: "editor" });
  s.el.addEventListener("click", async e => {
    if (e.target.closest('[data-v="cancel"]')) return s.close();
    if (e.target.closest('[data-v="save"]')) {
      const body = { display_name: $("#dn", s.el).value, username: $("#un", s.el).value };
      if ($("#pw", s.el).value) body.password = $("#pw", s.el).value;
      try {
        await api("/profile", { body });
        ME.display_name = body.display_name || body.username;
        ME.username = body.username;
        delete CACHE["/profile"];
        s.close(); toast("Profile saved"); routes.profile();
      } catch {}
    }
  });
}
// Banner picker — upload your own, or riffle a Rolodex-style deck of curated
// widescreen stills from shows you watch. Drag/flick the top card to flip through
// on mobile; the deck fans open on hover on desktop. onSet(urlOrNull) applies.
async function bannerSheet(p, onSet) {
  const s = sheet(`<div class="sh-t">Profile banner</div>
    <div class="bn-actions">
      <button class="btn" id="bnupload">${I.camera} Upload your own</button>
      ${p.banner ? `<button class="btn ghost" id="bnclear">Remove banner</button>` : ""}
    </div>
    <input type="file" id="bnfile" accept="image/png,image/jpeg,image/webp" hidden>
    <div class="bn-cap">From shows you watch <span class="bn-hint">hold &amp; slide · tap to use</span></div>
    <div class="stack" id="stack"><div class="bn-load">Loading suggestions…</div></div>
    <button class="btn pri deck-use" id="duse" hidden>Use this banner</button>`,
    { cls: "editor bannersheet" });

  const stack = $("#stack", s.el);
  let opts = [], cards = [], active = null;

  const pick = async o => {
    try { await api("/profile/banner", { body: { url: o.backdrop } }); onSet(o.backdrop); s.close(); }
    catch { toast("Couldn't set banner"); }
  };
  const setActive = c => {
    if (c === active) return;
    active?.classList.remove("active");
    active = c; c.classList.add("active");
    const use = $("#duse", s.el); if (use) use.textContent = `Use ${c.dataset.title}`;
  };

  // Size the stack so N cards fill the fixed height exactly — no scroll. --ah is the
  // open card, --ch the shingled strips; N is capped so strips stay tappable/readable.
  const OV = 12;
  const sizeStack = render => {
    const H = Math.max(200, (stack.clientHeight || Math.round(innerHeight * 0.5)) - 20);  // 18px pad + 2px slack
    const ah = Math.max(128, Math.min(220, Math.round(H * 0.42)));
    if (render) {
      const maxN = Math.max(4, Math.floor((H - ah) / 26) + 1);
      opts = opts.slice(0, Math.min(opts.length, maxN, 16));
    }
    const n = opts.length;
    const ch = n > 1 ? OV + (H - ah) / (n - 1) : ah;
    stack.style.setProperty("--ov", OV + "px");
    stack.style.setProperty("--ah", ah + "px");
    stack.style.setProperty("--ch", ch.toFixed(1) + "px");
  };

  api("/profile/banner/options").then(({ options }) => {
    if (!stack.isConnected) return;
    opts = options;
    if (!opts.length) { stack.innerHTML = `<div class="bn-empty">Watch a few shows and their artwork shows up here.</div>`; return; }
    $("#duse", s.el).hidden = false;                            // unhide first so it's in the layout we measure
    requestAnimationFrame(() => {
      if (!stack.isConnected) return;
      sizeStack(true);                                          // decides how many fit + sets sizes
      stack.innerHTML = opts.map((o, i) => `<button class="stack-card" data-i="${i}" data-title="${esc(o.title)}">
        <img loading="lazy" src="${esc(o.backdrop)}" alt="" draggable="false"><span class="sc-bar"><span class="sc-t">${esc(o.title)}</span></span></button>`).join("");
      cards = $$(".stack-card", stack);
      if (matchMedia("(hover:hover)").matches)                  // desktop: hover pops a card open
        cards.forEach(c => c.addEventListener("pointerenter", () => setActive(c)));
      setActive(cards[0]);
    });

    // Press-and-drag scrub: the card under your finger opens as you slide up/down,
    // buzzing on every change, until you lift. A tap on the already-open card selects it.
    let scrub = null;
    const cardAt = (x, y) => document.elementFromPoint(x, y)?.closest?.(".stack-card");
    stack.addEventListener("pointerdown", e => {
      const c = cardAt(e.clientX, e.clientY) || active; if (!c) return;
      scrub = { y: e.clientY, i: cards.indexOf(c), moved: false, wasActive: c === active };
      setActive(c);
      try { stack.setPointerCapture(e.pointerId); } catch { /* synthetic */ }
    });
    stack.addEventListener("pointermove", e => {
      if (!scrub) return;
      const dy = e.clientY - scrub.y;
      if (Math.abs(dy) < 30) return;                            // one card per ~30px of travel
      const ni = Math.max(0, Math.min(cards.length - 1, scrub.i + (dy > 0 ? 1 : -1)));
      scrub.y = e.clientY;
      if (ni === scrub.i) return;
      scrub.i = ni; scrub.moved = true;
      setActive(cards[ni]);
      hapticTick();
    });
    const endScrub = () => {
      if (!scrub) return;
      const sc = scrub; scrub = null;
      if (!sc.moved && sc.wasActive) pick(opts[sc.i]);          // tapped the open card = choose it
    };
    stack.addEventListener("pointerup", endScrub);
    stack.addEventListener("pointercancel", endScrub);

    const use = $("#duse", s.el);
    use.onclick = () => { if (active) pick(opts[+active.dataset.i]); };
    const onResize = () => {                                     // keep it fitting on rotate/resize
      if (!stack.isConnected) return removeEventListener("resize", onResize);
      if (cards.length) sizeStack(false);
    };
    addEventListener("resize", onResize);
  }).catch(() => { if (stack.isConnected) stack.innerHTML = `<div class="bn-empty">Couldn't load suggestions.</div>`; });

  $("#bnupload", s.el).onclick = () => $("#bnfile", s.el).click();
  $("#bnfile", s.el).onchange = async () => {
    const f = $("#bnfile", s.el).files[0]; if (!f) return;
    try {
      const fd = new FormData(); fd.append("file", f);
      const r = await api("/profile/banner/upload", { method: "POST", body: fd });
      onSet(r.banner); s.close(); toast("Banner updated");
    } catch (e) { toast(e.message || "Upload failed"); }
  };
  if ($("#bnclear", s.el)) $("#bnclear", s.el).onclick = async () => {
    try { await api("/profile/banner", { body: { clear: true } }); onSet(null); s.close(); } catch {}
  };
}

const statsIcon = () => `<svg class="ico" viewBox="0 0 24 24"><path d="M5 20V11M12 20V4.5M19 20v-6.5" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>`;
const gearIcon = () => `<svg class="ico" viewBox="0 0 24 24"><path d="M12 8.6a3.4 3.4 0 1 0 0 6.8 3.4 3.4 0 0 0 0-6.8Zm8.6 3.4c0 .6-.05 1.1-.15 1.65l2 1.55-2 3.45-2.35-.95c-.85.7-1.5 1.1-2.5 1.45L15.2 21.7H8.8l-.4-2.55c-1-.35-1.65-.75-2.5-1.45l-2.35.95-2-3.45 2-1.55A9.2 9.2 0 0 1 3.4 12c0-.6.05-1.1.15-1.65l-2-1.55 2-3.45 2.35.95c.85-.7 1.5-1.1 2.5-1.45L8.8 2.3h6.4l.4 2.55c1 .35 1.65.75 2.5 1.45l2.35-.95 2 3.45-2 1.55c.1.55.15 1.05.15 1.65Z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>`;

/* ---------- notifications ---------- */
const NOTIF_ICON = { reply: I.reply, comment: I.edit, airing: I.bell, available: I.check, new_season: I.star, plex: I.eye };
async function refreshBell() {
  const el = $("#topbell"); if (!el) return;
  let n = 0;
  try { n = (await api("/notifications")).unread || 0; } catch { /* ignore */ }
  el.innerHTML = `${I.bell}${n ? `<span class="ndot">${n > 9 ? "9+" : n}</span>` : ""}`;
}
routes.inbox = async () => {
  navHere("Notifications");
  view.innerHTML = `<div class="page-head">${crumb("#/", "Watch Next")}</div>
    <h1>Notifications <span class="cnt" id="ncnt"></span></h1>
    <div id="nlist">${skRows(3)}</div>`;
  const data = await screenData("/notifications");
  if (!data) return;
  const host = $("#nlist"); if (!host) return;
  $("#ncnt").textContent = data.items.length || "";
  if (!data.items.length)
    host.innerHTML = `<div class="empty" style="padding:26px">Nothing yet. When someone replies to your reviews, or a followed show has news, it'll land here.<br><a href="#/settings" style="color:var(--amber)">Choose what you get notified about →</a></div>`;
  else
    host.innerHTML = data.items.map(n => `
      <a class="notif ${n.read ? "" : "unread"}" href="#/${n.link || ""}">
        <span class="n-ico">${NOTIF_ICON[n.type] || I.bell}</span>
        <span class="n-main"><b>${esc(n.title)}</b>${n.body ? `<span class="n-sub">${esc(n.body)}</span>` : ""}
          <span class="n-time">${fmtDate(n.created_at.slice(0, 10))}</span></span></a>`).join("");
  if (data.unread) api("/notifications/read", { body: {} }).then(refreshBell).catch(() => {});
};

/* ---------- web push (real OS notifications for the installed PWA) ---------- */
const pushSupported = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
function urlB64ToUint8(b64) {
  const pad = "=".repeat((4 - (b64.length % 4)) % 4);
  const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(raw, c => c.charCodeAt(0));
}
async function currentPushSub() {
  if (!pushSupported()) return null;
  try { return await (await navigator.serviceWorker.ready).pushManager.getSubscription(); } catch { return null; }
}
async function enablePush() {
  const perm = await Notification.requestPermission();
  if (perm !== "granted") { toast("Notifications are blocked — allow them in your device settings"); return false; }
  const { enabled, key } = await api("/push/pubkey");
  if (!enabled || !key) { toast("Push isn't set up on the server"); return false; }
  const reg = await navigator.serviceWorker.ready;
  const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: urlB64ToUint8(key) });
  await api("/push/subscribe", { body: sub.toJSON() });
  return true;
}
async function disablePush() {
  const sub = await currentPushSub();
  if (!sub) return;
  await api("/push/unsubscribe", { body: { endpoint: sub.endpoint } }).catch(() => {});
  await sub.unsubscribe().catch(() => {});
}
async function wirePush() {
  const hint = $("#pushhint"), toggle = $("#pushtoggle"), test = $("#pushtest");
  if (!hint) return;
  if (!pushSupported()) { hint.textContent = "This browser can't send push notifications. On iOS, add Marquee to your Home Screen first."; return; }
  const cfg = await api("/push/pubkey").catch(() => ({ enabled: false }));
  if (!cfg.enabled) { hint.textContent = "Push isn't available on the server right now."; return; }
  let on = !!(await currentPushSub());
  const paint = () => {
    toggle.hidden = false; toggle.classList.toggle("on", on); toggle.setAttribute("aria-checked", on);
    hint.textContent = on ? "On — you'll get alerts on this device even when Marquee is closed."
                          : "Off — turn on to get alerts on this device even when the app is closed.";
    test.hidden = !on;
  };
  paint();
  toggle.onclick = async () => {
    toggle.style.opacity = ".5";
    try {
      if (!on) { if (await enablePush()) { on = true; toast("Notifications on for this device"); } }
      else { await disablePush(); on = false; toast("Turned off for this device"); }
    } catch { toast("Couldn't change that — try again"); }
    toggle.style.opacity = ""; paint();
  };
  test.onclick = async () => {
    const r = await api("/push/test", { body: {} }).catch(() => null);
    if (r) toast(r.ok ? "Test sent — check your notifications" : "Turn on push for this device first");
  };
}

function paintAvatars() {
  const ta = $("#tabavatar .ta-ico");
  if (ta) ta.outerHTML = `<span class="ta-ico">${avatarHTML(ME).replace('class="avatar', 'class="avatar tiny')}</span>`;
  const top = $("#topavatar");
  if (top) top.innerHTML = avatarHTML(ME).replace('class="avatar', 'class="avatar tiny');
}

/* ---------- discover / search ---------- */
function posterTile(r) {
  return `<div class="pcard" data-id="${r.id}" data-type="${r.type}">
    <div class="pshot">
      <a href="#/${r.type}/${r.id}"><img class="poster" loading="lazy" src="${POSTER(r.poster)}" alt=""></a>
      <span class="badge">${r.type === "show" ? "TV" : "FILM"}</span>
      ${r.vote ? `<span class="votebadge">${I.star} ${r.vote}</span>` : ""}
      <span data-listmark="${r.type}:${r.id}">${listMark(r.type, r.id)}</span>
      <div class="act">
        ${r.type === "show"
          ? (r.followed ? `<div class="have" title="In your library">${I.check}</div>` : `<button title="Add to watchlist" aria-label="Add ${esc(r.title)} to your watchlist" data-a="follow">${I.plus}</button>`)
          : (r.state ? `<div class="have" title="In your library">${I.check}</div>` : `<button title="Add to watchlist" aria-label="Add ${esc(r.title)} to your watchlist" data-a="watchlist">${I.plus}</button>
             <button title="Mark watched" aria-label="Mark ${esc(r.title)} watched" data-a="watched">${I.check}</button>`)}
      </div>
    </div>
    <div class="t">${esc(r.title)}</div>
    <div class="y">${r.year || ""}${r.followed ? " · in library" : r.state ? " · " + r.state : ""}</div>
  </div>`;
}
function wireTiles(root, after) {
  ensureListSet().then(() => paintListMarks(root));
  $$(".act button", root).forEach(b => b.onclick = async e => {
    e.preventDefault();
    const c = b.closest(".pcard");
    const isShow = c.dataset.type === "show";
    const watched = b.dataset.a === "watched";
    b.disabled = true; sparks(b);
    try {
      await api("/add", { body: { type: isShow ? "show" : "movie", id: +c.dataset.id,
        state: watched ? "watched" : "watchlist" } });
    } catch { b.disabled = false; return; }
    delete CACHE["/dashboard"]; delete CACHE["/movies"]; delete CACHE["/shows"]; delete CACHE["/discover"]; delete CACHE["/lists"];
    // optimistic confirmation on the tile itself — no stale re-render
    const act = $(".act", c), y = $(".y", c);
    if (act) act.innerHTML = `<div class="have" title="${watched ? "Watched" : "On your watchlist"}">${I.check}</div>`;
    if (y) y.innerHTML = (y.textContent.split(" · ")[0]) + (watched ? " · watched" : " · watchlist");
    if (watched) toast("Marked watched");
    else undoToast("On your watchlist", () => { location.hash = isShow ? "#/shows/watchlist" : "#/movies/watchlist"; }, "See it");
  });
}

/* a book or manga in search results: opens its page; + puts it on Want to read */
function readTile(x, kind) {
  const href = kind === "book" ? `#/book/hc/${x.hc_id}` : `#/manga/${x.id}`;
  const score = x.community_rating || x.score;
  return `<div class="pcard rtile" data-kind="${kind}" data-id="${kind === "book" ? x.hc_id : x.id}">
    <div class="pshot"><a href="${href}"><img class="poster" loading="lazy" src="${POSTER(x.cover)}" alt=""></a>
      <span class="badge">${kind === "book" ? "BOOK" : esc((x.origin || "manga").toUpperCase())}</span>
      ${score ? `<span class="votebadge">${I.star} ${num(score)}</span>` : ""}
      <div class="act">${x.tracked || x._added ? `<div class="have" title="On your shelf">${I.check}</div>`
        : `<button data-r="want" title="Want to read" aria-label="Add ${esc(x.title)} to Want to read">${I.plus}</button>`}</div></div>
    <a class="t" href="${href}">${esc(x.title)}</a>
    <div class="y">${esc(kind === "book" ? x.author || "" : x.status || "")}${x.year ? ` · ${num(x.year)}` : ""}</div></div>`;
}
function wireReadTiles(root, books, manga) {
  $$(".rtile .act button[data-r]", root).forEach(b => b.onclick = async e => {
    e.preventDefault();
    const c = b.closest(".rtile"), kind = c.dataset.kind;
    const x = (kind === "book" ? books.find(y => String(y.hc_id) === c.dataset.id) : manga.find(y => String(y.id) === c.dataset.id));
    if (!x) return;
    b.disabled = true; sparks(b);
    const r = await api(kind === "book" ? "/books/add" : "/manga/add",
      { body: kind === "book" ? { hc_id: x.hc_id, title: x.title, author: x.author, cover: x.cover, state: "want" } : { id: x.id, state: "want" } }).catch(() => null);
    if (!r) { b.disabled = false; return; }
    x._added = true; delete CACHE["/reading"]; delete CACHE["/reading/stats"];
    $(".act", c).innerHTML = `<div class="have" title="On your shelf">${I.check}</div>`;
    undoToast("On your Want to read shelf", () => { location.hash = `#/reading/${kind === "book" ? "books" : "manga"}`; }, "See it");
  });
}
function renderDiscover(d) {
  const box = $("#res");
  box.innerHTML = d.sections.map(sec => `
    <div class="drow">
      <div class="drow-h">${esc(sec.title)}</div>
      <div class="rail">${sec.items.map(posterTile).join("")}</div>
    </div>`).join("") || `<div class="empty">Nothing to suggest yet — follow a few shows first.</div>`;
  wireTiles(box, () => routes.search());
}

function searchPlaceholder() {
  const f = (ME && ME.features) || {};
  const more = [...(f.books ? ["books"] : []), ...(f.manga ? ["manga"] : []), ...(f.games ? ["games"] : [])];
  return more.length ? `Search shows, movies${more.map((m, i) => i === more.length - 1 ? ` & ${m}` : `, ${m}`).join("")}…` : "Search shows & movies…";
}
routes.search = () => {
  navHere("Search");
  view.innerHTML = `<h1>Discover</h1>
    <div class="searchbar"><span class="s-ico"><svg viewBox="0 0 24 24"><circle cx="10.6" cy="10.6" r="6.1" fill="none" stroke="currentColor" stroke-width="1.9"/><path d="m15.4 15.4 5.2 5.2" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"/></svg></span>
      <input id="q" type="search" enterkeyhint="search" placeholder="${
        searchPlaceholder()}" autocomplete="off"></div>
    <div id="sfilt"></div>
    <div id="res"></div>`;
  const q = $("#q");
  const box = $("#res");
  let t;

  const showDiscover = () => {
    const c = cached("/discover");
    if (c.stale) renderDiscover(c.stale);
    else box.innerHTML = Array.from({ length: 3 }, () => `<div class="drow">
      <div class="sk line-sk" style="width:200px;margin-bottom:10px"></div>
      <div class="rail">${Array.from({ length: 6 }, () => `<div class="sk pcard-sk" style="width:120px;flex:none"></div>`).join("")}</div></div>`).join("");
    c.refresh(() => seg()[0] === "search" && !q.value.trim(), renderDiscover);
  };
  // one search box for everything you track: TV/film from TMDB, and — for people who
  // read — books (Hardcover) and manga (AniList) in the same results
  const f = ME.features || {};
  const kinds = [["all", "All"], ["screen", "Shows & films"], ...(f.books ? [["books", "Books"]] : []), ...(f.manga ? [["manga", "Manga"]] : []),
    ...(f.games ? [["games", "Games"]] : [])];
  let SF = "all";
  // Each source answers at its own pace (TMDB in ~200 ms, Hardcover/AniList can take a
  // second or more), so results paint as soon as the first ones land, the rest get a
  // short grace period to join in the right order, and anything slower is added below.
  // Answers are kept per query so backspacing is instant, and a newer keystroke cancels
  // the requests of the one before so they don't hog the browser's connections.
  const SRC = [
    { k: "screen", on: true, path: "/search", title: "Shows & films", more: null, tile: posterTile },
    { k: "books", on: !!f.books, path: "/books/search", title: "Books", more: "books", tile: x => readTile(x, "book") },
    { k: "manga", on: !!f.manga, path: "/manga/search", title: "Manga", more: "manga", tile: x => readTile(x, "manga") },
    { k: "games", on: !!f.games, path: "/games/search", title: "Games", more: "games", tile: gameTile }];
  const memo = new Map();          // `${k}:${term}` -> results array
  const skel = () => `<div class="pgrid">${Array.from({ length: 12 }, () => `<div class="sk pcard-sk"></div>`).join("")}</div>`;
  let ctl = null, gen = 0;
  const runSearch = async () => {
    const term = q.value.trim(), my = ++gen;
    if (ctl) ctl.abort();
    ctl = new AbortController();
    const signal = ctl.signal;
    $("#sfilt").innerHTML = kinds.length > 2 ? `<div class="tabs scroll sfilt">${kinds.map(([k, l]) =>
      `<button data-f="${k}" class="${SF === k ? "on" : ""}">${l}</button>`).join("")}</div>` : "";
    $$("#sfilt button").forEach(b => b.onclick = () => { SF = b.dataset.f; runSearch(); });
    const all = SF === "all" && kinds.length > 2;
    const srcs = SRC.filter(s => s.on && (SF === "all" || SF === s.k));
    const got = {}, shown = new Set();
    const cap = SF === "all" ? 6 : 30;
    // refining a search ("dun" → "dune") keeps the last results up, dimmed, rather than
    // blanking to skeletons, and swaps them in place without the entrance animation
    const fresh = !box.querySelector(".ssec");
    const top = k => Math.max(-1e9, ...(got[k] || []).slice(0, 3).map(x => x.rank || 0));
    const secHTML = s => {
      const rows = (got[s.k] || []).slice(0, s.k === "screen" ? 24 : cap);
      if (!rows.length) return "";
      return `<section class="ssec" data-k="${s.k}">${all ? `<div class="rail-head"><h2>${s.title}</h2>${
        s.more ? `<button class="rail-more" data-f="${s.more}">More ${I.chevR}</button>` : ""}</div>` : ""
      }<div class="pgrid${fresh ? " reveal" : ""}">${rows.map(s.tile).join("")}</div></section>`;
    };
    const wire = el => {
      $$(".rail-more[data-f]", el).forEach(b => b.onclick = () => { SF = b.dataset.f; runSearch(); });
      wireTiles(el, runSearch);
      wireReadTiles(el, (got.books || []).slice(0, cap), (got.manga || []).slice(0, cap));
      wireGameTiles(el, (got.games || []).slice(0, cap));
    };
    const live = () => my === gen && q.isConnected;
    const noneMsg = `<div class="empty">No matches for “${esc(term)}”.</div>`;
    // first paint: every source that's in, best match first (so a book title leads with books)
    const paint = () => {
      const ready = srcs.filter(s => s.k in got).sort((a, b) => top(b.k) - top(a.k));
      ready.forEach(s => shown.add(s.k));
      const html = ready.map(secHTML).join("");
      box.classList.remove("stale");
      box.innerHTML = html || (srcs.some(s => !(s.k in got)) ? skel() : noneMsg);
      if (html) wire(box);
    };
    // a straggler: added under what's already on screen, never shuffling it
    const append = s => {
      shown.add(s.k);
      const html = secHTML(s);
      const any = box.querySelector(".ssec");
      if (!html) {
        if (!any && srcs.every(x => x.k in got)) box.innerHTML = noneMsg;
        return;
      }
      if (!any) box.innerHTML = "";
      const tmp = document.createElement("div"); tmp.innerHTML = html;
      const el = tmp.firstElementChild; box.appendChild(el); wire(el);
    };
    let painted = false, grace = null;
    const settle = () => { if (!painted && live()) { painted = true; clearTimeout(grace); paint(); } };
    srcs.forEach(s => { if (memo.has(`${s.k}:${term}`)) got[s.k] = memo.get(`${s.k}:${term}`); });
    const todo = srcs.filter(s => !(s.k in got));
    if (!todo.length) { settle(); return; }
    if (todo.length < srcs.length) grace = setTimeout(settle, 350);
    else if (fresh) box.innerHTML = skel();
    else box.classList.add("stale");
    await Promise.all(todo.map(async s => {
      const d = await api(`${s.path}?q=${encodeURIComponent(term)}`, { quiet: s.k !== "screen", signal }).catch(() => null);
      if (!live()) return;
      if (d) memo.set(`${s.k}:${term}`, d.results || []);
      got[s.k] = (d && d.results) || [];
      if (painted) { append(s); return; }
      if (srcs.every(x => x.k in got)) settle();
      else if (!grace) grace = setTimeout(settle, 450);
    }));
    settle();
  };
  q.oninput = () => {
    clearTimeout(t);
    if (q.value.trim().length < 2) { gen++; if (ctl) ctl.abort(); box.classList.remove("stale"); showDiscover(); return; }
    t = setTimeout(runSearch, 180);
  };
  q.onkeydown = e => { if (e.key === "Enter" && q.value.trim().length >= 2) { clearTimeout(t); runSearch(); q.blur(); } };
  showDiscover();
};

/* ---------- history ---------- */
function epRuns(eps) {
  /* [[s,n,title?],...] -> "S2 E4–9 · S3 E1" */
  const bySeason = {};
  eps.forEach(([s, n]) => (bySeason[s] = bySeason[s] || []).push(n));
  return Object.entries(bySeason).map(([s, nums]) => {
    nums.sort((a, b) => a - b);
    const runs = [];
    let a = nums[0], b = nums[0];
    for (let i = 1; i <= nums.length; i++) {
      if (nums[i] === b + 1) b = nums[i];
      else { runs.push(a === b ? `E${a}` : `E${a}–${b}`); a = b = nums[i]; }
    }
    return `S${s} ${runs.join(", ")}`;
  }).join(" · ");
}
function epLine(eps) {
  /* range + episode name(s): single -> "S1 E5 · Title", run -> "S1 E5–9 · First → Last" */
  const sorted = [...eps].sort((x, y) => x[0] - y[0] || x[1] - y[1]);
  const range = epRuns(eps);
  const first = sorted[0][2], last = sorted[sorted.length - 1][2];
  if (sorted.length === 1) return first ? `${range} · ${esc(first)}` : range;
  if (first && last) return `${range} · ${esc(first)} → ${esc(last)}`;
  return range;
}
const dayLabel = d0 => {
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const diff = Math.round((today - new Date(d0 + "T00:00")) / 864e5);
  if (diff === 0) return "Today";
  if (diff === 1) return "Yesterday";
  return new Date(d0 + "T00:00").toLocaleDateString(undefined,
    { weekday: "short", month: "short", day: "numeric" });
};
const monthLabel = d0 => new Date(d0 + "T00:00").toLocaleDateString(undefined,
  { month: "long", year: "numeric" });

/* one book (or manga) on one day: where you started → where you got to, time spent */
function readRowHTML(it) {
  const book = it.kind === "book", d = Math.max(0, (it.to || 0) - (it.from || 0));
  const pre = book ? "pp." : "ch.";
  const span = it.from !== it.to ? `${pre} ${it.from} → ${it.to}` : `at ${book ? "p." : "ch."} ${it.to}`;
  const done = it.total && it.to >= it.total && it.from < it.total;
  const parts = [span, it.minutes ? `${it.minutes} min` : "", done ? "Finished" : ""].filter(Boolean);
  return `<a class="h-row h-read" data-k="${it.day}:${it.kind}:${it.id}" href="#/${it.kind}/${it.id}">
    <img loading="lazy" src="${POSTER(it.cover)}" alt="">
    <div class="mid"><div class="t">${esc(it.title)}</div>
      <div class="s">${parts.join(" · ")}</div></div>
    <div class="h-meta">${d ? `+${d.toLocaleString()}` : "—"}<small>${book
      ? (d === 1 ? "page" : "pages") : (d === 1 ? "chapter" : "chapters")}</small></div></a>`;
}
function historyChunkHTML(items, type, state) {
  let html = "";
  for (const it of items) {
    const day = type === "movie" ? it.watched_at.slice(0, 10) : it.day;
    const mon = day.slice(0, 7);
    if (mon !== state.mon) {
      state.mon = mon;
      html += `<div class="month-div"><span>${monthLabel(day)}</span></div>`;
    }
    if (day !== state.day) {
      state.day = day;
      html += `<div class="h-day">${dayLabel(day)}</div>`;
    }
    if (type === "movie") {
      html += `<a class="h-row" href="#/movie/${it.id}">
        <img loading="lazy" src="${POSTER(it.poster)}" alt="">
        <div class="mid"><div class="t">${esc(it.title)}</div>
          <div class="s">${it.year || ""}${it.runtime ? ` · ${Math.round(it.runtime / 60 * 10) / 10} hrs` : ""}</div></div>
        ${it.rating ? `<span class="h-rate">${num(it.rating)}<small>/10</small></span>` : ""}</a>`;
    } else if (type === "reading") {
      html += readRowHTML(it);
    } else {
      const n = it.eps.length;
      html += `<a class="h-row" data-k="${it.day}:${it.show_id}" href="#/show/${it.show_id}">
        <img loading="lazy" src="${POSTER(it.poster)}" alt="">
        <div class="mid"><div class="t">${esc(it.title)}</div>
          <div class="s">${epLine(it.eps)}</div></div>
        <div class="h-meta">${n} ep${n > 1 ? "s" : ""}<small>${(it.minutes / 60).toFixed(1)} hrs</small></div></a>`;
    }
  }
  return html;
}

routes.history = (tab = "tv") => {
  navHere("History");
  const f = (ME && ME.features) || {}, reads = !!(f.books || f.manga);
  if (tab === "reading" && !reads) tab = "tv";
  view.innerHTML = `<div class="page-head">${crumb("#/profile", "Profile")}</div>
    <h1>History</h1>
    <div class="tabs">
      <button data-t="tv" class="${tab === "tv" ? "on" : ""}">Shows</button>
      <button data-t="movie" class="${tab === "movie" ? "on" : ""}">Movies</button>
      ${reads ? `<button data-t="reading" class="${tab === "reading" ? "on" : ""}">Reading</button>` : ""}
    </div>
    <div id="hlist" class="hlist">${skRows(8)}</div>
    <div id="hmore"></div>`;
  $$(".tabs button", view).forEach(b => b.onclick = () => {
    history.replaceState(history.state, "", `#/history/${b.dataset.t}`);   // reload keeps the tab
    routes.history(b.dataset.t);
  });
  // a tab switch re-renders without a navigation — this render's pages must not land in
  // the next one's list
  const tok = routes.history._tok = (routes.history._tok || 0) + 1, live = routeGuard();
  const current = () => tok === routes.history._tok && live();
  if (routes.history._obs) routes.history._obs.disconnect();
  const state = { mon: null, day: null, cursor: "", done: false, loading: false, first: true, any: false };
  const seen = new Map();   // day:show -> element (merge split groups across pages)
  async function loadMore() {
    if (state.done || state.loading || !current()) return;
    state.loading = true;
    let d;
    try { d = await api(`/history?type=${tab}${state.cursor ? "&cursor=" + encodeURIComponent(state.cursor) : ""}`); }
    catch { if (current()) $("#hmore").innerHTML = `<div class="empty"><button class="btn" id="hretry">Couldn’t load — try again</button></div>`;
            if ($("#hretry")) $("#hretry").onclick = () => { $("#hmore").innerHTML = ""; loadMore(); };
            return; }
    finally { state.loading = false; }
    if (!current()) return;
    let items = d.items;
    if (items.length) state.any = true;
    if (tab === "tv") {
      items = items.filter(it => {
        const k = it.day + ":" + it.show_id;
        if (seen.has(k)) {   // merge continuation of a split giant day
          const prev = seen.get(k);
          prev.eps = prev.eps.concat(it.eps);
          prev.minutes += it.minutes;
          const el = $(`#hlist [data-k="${CSS.escape(k)}"]`);
          if (el) { $(".s", el).innerHTML = epLine(prev.eps);
            $(".h-meta", el).innerHTML = `${prev.eps.length} eps<small>${(prev.minutes / 60).toFixed(1)} hrs</small>`; }
          return false;
        }
        seen.set(k, it);
        return true;
      });
    } else if (tab === "reading") {
      items = items.filter(it => {
        const k = `${it.day}:${it.kind}:${it.id}`;
        if (seen.has(k)) {   // the same book+day carried over a page edge: extend it back
          const prev = seen.get(k);
          prev.from = it.from; prev.minutes += it.minutes; prev.sessions += it.sessions;
          const el = $(`#hlist [data-k="${CSS.escape(k)}"]`);
          if (el) el.outerHTML = readRowHTML(prev);
          return false;
        }
        seen.set(k, it);
        return true;
      });
    }
    if (state.first) { $("#hlist").innerHTML = ""; state.first = false; }
    $("#hlist").insertAdjacentHTML("beforeend", historyChunkHTML(items, tab, state));
    state.cursor = d.cursor;
    state.done = !d.cursor;
    $("#hmore").innerHTML = state.done
      ? (state.any ? `<div class="empty">That's everything.</div>`
        : `<div class="empty">${tab === "reading"
          ? "Nothing logged yet — start a reading session or update your progress." : "Nothing here yet."}</div>`)
      : "";
  }
  loadMore();
  const sentinel = routes.history._obs = new IntersectionObserver(es => {
    if (es.some(e => e.isIntersecting)) loadMore();
  }, { rootMargin: "600px" });
  sentinel.observe($("#hmore"));
};

/* ---------- stats ---------- */
/* ---------- data viz primitives (axis · grid · area fill · interactive hover) ---------- */
// Shared floating tooltip. Labels can be untrusted (show titles, genre names from
// TMDB) so every string goes in via textContent, never innerHTML concatenation.
let _vtip;
function vtipEl() {
  if (!_vtip) { _vtip = document.createElement("div"); _vtip.className = "viztip"; _vtip.hidden = true; document.body.appendChild(_vtip); }
  return _vtip;
}
function vtipShow(x, y, title, rows) {
  const t = vtipEl(); t.textContent = "";
  const h = document.createElement("div"); h.className = "vt-h"; h.textContent = title; t.appendChild(h);
  (rows || []).forEach(r => {
    const row = document.createElement("div"); row.className = "vt-r";
    if (r.color) { const k = document.createElement("span"); k.className = "vt-k"; k.style.background = r.color; row.appendChild(k); }
    const l = document.createElement("span"); l.className = "vt-l"; l.textContent = r.label; row.appendChild(l);
    const v = document.createElement("span"); v.className = "vt-v"; v.textContent = r.value; row.appendChild(v);
    t.appendChild(row);
  });
  t.hidden = false;
  const w = t.offsetWidth, hh = t.offsetHeight, pad = 8;
  let px = x + 14, py = y - hh - 14;
  if (px + w + pad > innerWidth) px = x - w - 14;
  px = Math.max(pad, Math.min(px, innerWidth - w - pad));
  if (py < pad) py = y + 20;
  t.style.left = px + "px"; t.style.top = py + "px";
}
function vtipHide() { if (_vtip) _vtip.hidden = true; }

// Light haptic tick. iOS Safari exposes no navigator.vibrate; a programmatic click
// on a <label> bound to a hidden <input switch> fires the system haptic (iOS 17.4+).
let _hapticLabel;
function hapticTick() {
  if (navigator.vibrate) { try { navigator.vibrate(8); } catch { /* denied */ } return; }  // Android / desktop
  // iOS Safari has no Vibration API. The only known trigger: toggle a hidden
  // <input type="checkbox" switch> via a *rendered* <label>. Key detail — hide the
  // INPUT (display:none), never the label, or no haptic fires. Works iOS 17.4–26.4
  // only (Apple patched it in 26.5). Must be clicked inside a user gesture.
  if (!_hapticLabel) {
    const label = document.createElement("label");
    label.setAttribute("aria-hidden", "true");
    label.style.cssText = "position:fixed;bottom:0;left:0;pointer-events:none";
    const input = document.createElement("input");
    input.type = "checkbox";
    input.setAttribute("switch", "");
    input.setAttribute("style", "display:none!important");
    label.appendChild(input);
    document.body.appendChild(label);
    _hapticLabel = label;
  }
  _hapticLabel.click();
}

let _chartSeq = 0;
const niceStep = x => {
  const e = Math.floor(Math.log10(x || 1)), f = (x || 1) / Math.pow(10, e);
  return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * Math.pow(10, e);
};
function niceTicks(max, count = 3) {
  const step = niceStep(max / count), out = [];
  for (let t = step; t <= max + step * 0.01; t += step) out.push(Math.round(t));
  return out.length ? out : [max];
}
/* Interactive area/line chart: gridlines, gradient fill, amber line, and a
   crosshair + tooltip that snaps to the nearest point on hover/drag (wired by
   wireLineChart after mount). labelFmt/valFmt shape the tooltip readout. */
function lineChart(labels, vals, { yearMarks = false, series = "watches", labelFmt = null, valFmt = null } = {}) {
  const n = vals.length || 1;
  const max = Math.max(...vals, 1);
  // drawn at roughly the width it'll be shown at: a fixed 720-wide viewBox shrunk onto a
  // phone took the 10px axis text down to ~4.6px
  const W = Math.round(Math.max(320, Math.min(720, (view.clientWidth || 720) - 34)));
  const H = W < 500 ? 196 : 224, padL = 36, padR = 16, padT = 18, padB = 32;
  const maxLbl = W < 500 ? 6 : 12;
  const iw = W - padL - padR, ih = H - padT - padB;
  const X = i => padL + (n <= 1 ? iw / 2 : iw * i / (n - 1));
  const Y = v => padT + ih * (1 - v / max);
  const ticks = niceTicks(max, 3);
  const grid = [0, ...ticks].map(t => `<line class="grid-l" x1="${padL}" x2="${W - padR}" y1="${Y(t).toFixed(1)}" y2="${Y(t).toFixed(1)}"/>`
    + (t ? `<text class="axis" x="${padL - 8}" y="${(Y(t) + 3.4).toFixed(1)}" text-anchor="end">${t}</text>` : "")).join("");
  const line = vals.map((v, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join(" ");
  const area = `M${X(0).toFixed(1)} ${Y(0).toFixed(1)} `
    + vals.map((v, i) => `L${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join(" ")
    + ` L${X(n - 1).toFixed(1)} ${Y(0).toFixed(1)} Z`;
  const lbls = labels.map((m, i) => {
    const show = yearMarks ? String(m).endsWith("-01") && (W >= 500 || +String(m).slice(2, 4) % 2 === 0 || n <= 48)
      : (n <= maxLbl || i % Math.ceil(n / maxLbl) === 0 || i === n - 1);
    return show ? `<text class="axis" x="${X(i).toFixed(1)}" y="${H - 10}" text-anchor="middle">${yearMarks ? String(m).slice(0, 4) : m}</text>` : "";
  }).join("");
  const e = n - 1, gid = "ag" + (++_chartSeq);
  const peakI = vals.indexOf(max);
  // peak marker (bright dot at the all-time high) — the one point worth calling out
  const peak = `<circle class="pt-peak" cx="${X(peakI).toFixed(1)}" cy="${Y(max).toFixed(1)}" r="3.2"/>`;
  const pts = JSON.stringify(vals.map((v, i) => ({
    x: +X(i).toFixed(1), y: +Y(v).toFixed(1),
    label: labelFmt ? labelFmt(labels[i]) : String(labels[i]),
    disp: valFmt ? valFmt(v) : String(v),
  })));
  return `<svg class="linechart" viewBox="0 0 ${W} ${H}" data-pts='${esc(pts)}' data-series="${esc(series)}"><defs>
    <linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="var(--amber)" stop-opacity=".34"/>
      <stop offset="1" stop-color="var(--amber)" stop-opacity="0"/></linearGradient></defs>
    ${grid}<path class="area" d="${area}" fill="url(#${gid})"/>
    <path class="aline" d="${line}"/>${peak}${lbls}
    <line class="xhair" x1="0" x2="0" y1="${padT}" y2="${padT + ih}" style="display:none"/>
    <circle class="xdot" r="4.4" style="display:none"/></svg>`;
}
function wireLineChart(svg) {
  let pts; try { pts = JSON.parse(svg.dataset.pts); } catch { return; }
  if (!pts.length) return;
  const xhair = svg.querySelector(".xhair"), dot = svg.querySelector(".xdot");
  const series = svg.dataset.series || "";
  let lastX = null;
  const move = ev => {
    const rect = svg.getBoundingClientRect();
    const vx = (ev.clientX - rect.left) / rect.width * svg.viewBox.baseVal.width;
    let best = pts[0];
    for (const p of pts) if (Math.abs(p.x - vx) < Math.abs(best.x - vx)) best = p;
    if (best.x !== lastX) {
      if (lastX !== null && ev.pointerType !== "mouse") hapticTick();  // buzz when the drag snaps to a new point
      lastX = best.x;
    }
    xhair.setAttribute("x1", best.x); xhair.setAttribute("x2", best.x); xhair.style.display = "";
    dot.setAttribute("cx", best.x); dot.setAttribute("cy", best.y); dot.style.display = "";
    vtipShow(ev.clientX, ev.clientY, best.label, [{ label: series, value: best.disp, color: "var(--amber)" }]);
  };
  const hide = () => { xhair.style.display = "none"; dot.style.display = "none"; lastX = null; vtipHide(); };
  svg.addEventListener("pointermove", move);
  svg.addEventListener("pointerdown", move);
  svg.addEventListener("pointerleave", hide);
  svg.addEventListener("pointercancel", hide);
  svg.addEventListener("pointerup", e => { if (e.pointerType !== "mouse") hide(); });
}

/* One segmented horizontal bar — a "shelf" of colored states (finished / dropped …),
   each carrying its own hover tooltip; legend rows sit below. */
function segBar(segments) {
  const total = segments.reduce((a, s) => a + s.v, 0) || 1;
  const bar = segments.filter(s => s.v).map(s =>
    `<span class="seg" data-tip-title="${esc(s.label)}" data-tip-val="${s.v} of ${total} · ${Math.round(100 * s.v / total)}%"
       data-tip-color="${s.color}" style="flex:${s.v};background:${s.color}"></span>`).join("");
  const legend = segments.map(s =>
    `<span class="seg-lg ${s.v ? "" : "off"}"><span class="seg-dot" style="background:${s.color}"></span>
       <span class="seg-nm">${esc(s.label)}</span><span class="seg-ct">${s.v}</span></span>`).join("");
  return `<div class="segbar">${bar}</div><div class="seg-legend">${legend}</div>`;
}

/* Vertical column chart with a per-column color ramp — used for the ratings
   histogram so score maps to a red→amber→green quality color. */
function colBar(rows, unit = "rated") {
  const max = Math.max(...rows.map(r => r.v), 1);
  return `<div class="colbars">${rows.map(r =>
    `<div class="colbar" data-tip-title="${esc(r.label)}" data-tip-val="${r.v} ${unit}" data-tip-color="${r.color}">
       <span class="col-track"><i style="height:${Math.max(3, Math.round(100 * r.v / max))}%;background:${r.color}"></i></span>
       <span class="col-x">${esc(r.xlabel ?? r.label)}</span></div>`).join("")}</div>`;
}

/* Wire interactivity onto a freshly-rendered stats container: crosshair line charts
   plus one delegated hover handler for the mark-based charts (heat cells, ranked
   bars, shelf segments, rating columns). Data/labels ride in data-* attributes and
   are read back via dataset, so untrusted titles never touch innerHTML. */
function wireStats(box) {
  box.querySelectorAll(".linechart").forEach(wireLineChart);
  // watch-clock year selector: swap the grid + caption for the picked year (no refetch)
  const ysel = box.querySelector("#heatyr");
  if (ysel) ysel.onchange = () => {
    const hb = box.querySelector("#heatbox"); if (!hb) return;
    let years; try { years = JSON.parse(hb.dataset.heat); } catch { return; }
    const { grid, caption } = heatInner(years[ysel.value] || []);
    hb.innerHTML = grid;
    const cap = box.querySelector("#heatcap"); if (cap) cap.textContent = caption;
  };
  if (box._statsWired) return;
  box._statsWired = true;
  const marks = ".heat-c[data-tip-title],.rbar[data-tip-title],.seg[data-tip-title],.colbar[data-tip-title]";
  let hot = null;
  const onMove = ev => {
    // line charts run their own crosshair tooltip; this bubbles up to the box, so
    // bail before the vtipHide() below clobbers the tooltip the chart just set.
    if (ev.target.closest(".linechart")) return;
    const el = ev.target.closest(marks);
    if (!el) { if (hot) { hot.classList.remove("hot"); hot = null; } vtipHide(); return; }
    if (el !== hot) { if (hot) hot.classList.remove("hot"); hot = el; el.classList.add("hot"); }
    const c = el.dataset.tipColor;
    vtipShow(ev.clientX, ev.clientY, el.dataset.tipTitle,
      [{ label: "", value: el.dataset.tipVal, color: c }]);
  };
  const leave = () => { if (hot) { hot.classList.remove("hot"); hot = null; } vtipHide(); };
  box.addEventListener("pointermove", onMove);
  box.addEventListener("pointerdown", onMove);
  box.addEventListener("pointerleave", leave);
  box.addEventListener("pointercancel", leave);
  box.addEventListener("pointerup", e => { if (e.pointerType !== "mouse") leave(); });
}
/* horizontal ranked bars — optional rank + face image, hover tooltip. A single
   `hue` tints the whole list (one series = one color); pass `colors` to give each
   bar its own categorical hue (identity, e.g. genres). tipUnit names the value. */
function rankBars(rows, { face = false, hue = "amber", colors = null, tipUnit = "" } = {}) {
  const max = Math.max(...rows.map(r => r.v), 1);
  return `<div class="rbars" style="--barc:var(--c-${hue})">${rows.map((r, i) => {
    const c = colors ? colors[i % colors.length] : null;
    const disp = r.label ?? String(r.v);
    return `<div class="rbar" data-tip-title="${esc(r.name)}" data-tip-val="${esc(disp)}${tipUnit ? " " + esc(tipUnit) : ""}"${c ? ` data-tip-color="${c}"` : ""}>
      <span class="rb-rank"${c ? ` style="color:${c}"` : ""}>${i + 1}</span>
      ${face ? `<span class="rb-face">${r.img ? `<img loading="lazy" src="${esc(r.img)}" alt="">` : personGlyph()}</span>` : ""}
      <span class="rb-body">
        <span class="rb-top"><span class="rb-name">${esc(r.name)}</span><span class="rb-num">${esc(disp)}</span></span>
        <span class="rb-track"><i style="width:${Math.max(4, Math.round(100 * r.v / max))}%${c ? `;background:${c}` : ""}"></i></span>
      </span></div>`;
  }).join("")}</div>`;
}

function statsSkeleton() {
  return `<div class="tiles">${Array.from({ length: 4 }, () => `<div class="sk tile-sk"></div>`).join("")}</div>
    <div class="sk" style="height:210px;border-radius:var(--r-s);margin-bottom:16px"></div>`;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
// fixed categorical hue order (identity charts, e.g. genres) — matches CVD-validated slots
const CAT_HUES = ["var(--c-blue)", "var(--c-aqua)", "var(--c-yellow)", "var(--c-green)",
  "var(--c-violet)", "var(--c-red)", "var(--c-pink)", "var(--c-orange)"];
// red→amber→green quality ramp for a 1–10 score
const RATE_RAMP = ["#e0524a", "#e2664a", "#e58248", "#e89c46", "#ecb544",
  "#d8c13f", "#a9c247", "#7dc157", "#57c06a", "#3fbf6f"];
const rateColor = s => RATE_RAMP[Math.max(1, Math.min(10, Math.round(s))) - 1];
const hourLbl = c => c === 0 ? "12 AM" : c < 12 ? c + " AM" : c === 12 ? "12 PM" : (c - 12) + " PM";
const WD = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const WD_FULL = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

// Build the watch-clock grid + a "busiest…" caption for one set of [dow,hour,count]
// cells (one year or all-time). Reused on every year-selector change.
function heatInner(cells) {
  const hm = Array.from({ length: 7 }, () => Array(24).fill(0));
  (cells || []).forEach(([dow, h, c]) => { hm[dow][h] = c; });
  const total = hm.flat().reduce((a, b) => a + b, 0);
  const max = Math.max(...hm.flat(), 1);
  let peak = { d: 0, h: 0, c: 0 };
  hm.forEach((row, r) => row.forEach((v, c) => { if (v > peak.c) peak = { d: r, h: c, c: v }; }));
  const grid = `<div class="heat"><div class="heat-grid">
      ${WD.map((n, r) => `<div class="heat-lbl">${n}</div>` + hm[r].map((v, c) =>
        `<div class="heat-c${r === peak.d && c === peak.h && v ? " peak" : ""}" style="--a:${v ? (0.12 + 0.88 * v / max).toFixed(2) : 0}"
          data-tip-title="${WD_FULL[r]} · ${hourLbl(c)}" data-tip-val="${v} watched · ${total ? Math.round(100 * v / total) : 0}% of the total"></div>`).join("")).join("")}
      <div></div>${[0, 6, 12, 18].map(h => `<div class="heat-h" style="grid-column:${h + 2} / span 6">${hourLbl(h)}</div>`).join("")}
    </div>
    <div class="heat-legend"><span>quieter</span><i style="--a:.16"></i><i style="--a:.42"></i><i style="--a:.7"></i><i style="--a:1"></i><span>busier</span></div></div>`;
  const caption = total
    ? `when you watch${peak.c ? ` · busiest ${WD_FULL[peak.d]} around ${hourLbl(peak.h)}` : ""} · hover a square`
    : "no watches recorded for this range";
  return { grid, caption };
}

function statsSection(d) {
  const months = [];
  for (let i = 23; i >= 0; i--) {
    const dt = new Date(); dt.setDate(1); dt.setMonth(dt.getMonth() - i);
    months.push(`${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}`);   // local, not UTC
  }
  const byM = Object.fromEntries(d.monthly.map(m => [m.ym, m.count]));
  const mVals = months.map(m => byM[m] || 0);
  const m24 = mVals.reduce((a, b) => a + b, 0);
  const monLabel = ym => { const [y, mo] = ym.split("-"); return MONTHS[+mo - 1] + " " + y; };
  const peakM = Math.max(...mVals) > 0 ? months[mVals.indexOf(Math.max(...mVals))] : null;   // no watches, no "busiest"

  const heatYears = d.heat_years || { all: d.heatmap || [] };
  const hYears = Object.keys(heatYears).filter(y => y !== "all").sort().reverse();
  const h0 = heatInner(heatYears.all || d.heatmap || []);

  const totalMin = d.tv_minutes + d.movie_minutes;
  const comp = d.completion || {};
  const compN = Object.values(comp).reduce((a, b) => a + b, 0), compTotal = compN || 1;
  const compSegs = [
    { label: "Finished", v: comp.finished || 0, color: "var(--c-green)" },
    { label: "Up to date", v: comp.up_to_date || 0, color: "var(--c-blue)" },
    { label: "In progress", v: comp.in_progress || 0, color: "var(--c-amber)" },
    { label: "Dropped", v: comp.dropped || 0, color: "var(--c-red)" },
    { label: "Not started", v: comp.not_started || 0, color: "var(--c-neutral)" },
  ];
  const ratings = Object.entries(d.rating_hist || {});
  const ratedTotal = ratings.reduce((a, [, c]) => a + c, 0);
  const ratedAvg = ratedTotal ? (ratings.reduce((a, [r, c]) => a + r * c, 0) / ratedTotal) : 0;

  const tile = (cls, hue, v, l, sub) =>
    `<div class="tile ${cls}" style="--tc:var(--c-${hue})"><div class="v">${v}</div>
      <div class="l">${l}</div>${sub ? `<div class="sub">${sub}</div>` : ""}</div>`;

  return `<div class="stats-wrap">
    <div class="tiles reveal">
      ${tile("big", "amber", fmtHours(totalMin), "in front of the screen", `${Math.round(totalMin / 60).toLocaleString()} hours all told`)}
      ${tile("", "blue", d.episodes.toLocaleString(), "episodes", `${fmtHours(d.tv_minutes)} of TV`)}
      ${tile("", "violet", d.movies.toLocaleString(), "movies", `${fmtHours(d.movie_minutes)} of film`)}
      ${tile("", "aqua", d.shows, "shows followed", `${comp.finished || 0} finished`)}
    </div>

    <div class="statcols reveal">
      ${tile("stat-rec", "green", `${d.streak.current || 0}<small class="unit">days</small>`, "current streak",
        `best ${d.streak.longest} days${d.streak.longest_end ? " · ended " + fmtDate(d.streak.longest_end) : ""}`)}
      ${d.big_day ? tile("stat-rec", "orange", `${d.big_day.count}<small class="unit">eps</small>`, "biggest binge day",
        `${fmtDate(d.big_day.date)}${d.big_day.top ? " · mostly " + esc(d.big_day.top) : ""}`) : ""}
      ${tile("stat-rec", "blue", d.per_day, "watches / day",
        `since ${d.first_watch ? fmtDate(d.first_watch.watched_at) : "the start"}`)}
      ${d.first_watch ? `<div class="tile stat-rec" style="--tc:var(--c-pink)"><div class="v tt">${esc(d.first_watch.title)}</div>
        <div class="l">first ever watch</div><div class="sub">${fmtDate(d.first_watch.watched_at)}</div></div>` : ""}
    </div>

    <div class="chart reveal"><div class="ch-head"><h3>Month by month</h3>
      <span class="ch-badge">${m24.toLocaleString()} in 24 mo</span></div>
      <div class="sub">episodes + movies · ${peakM ? "busiest was " + monLabel(peakM) : "last 24 months"} · drag across to read any month</div>
      ${lineChart(months, mVals, { yearMarks: true, series: "watched", labelFmt: monLabel, valFmt: v => v + (v === 1 ? " watch" : " watches") })}</div>

    <div class="chart reveal"><div class="ch-head"><h3>Your watching life</h3>
      ${d.yearly.length ? `<span class="ch-badge">since ${d.yearly[0].y}</span>` : ""}</div>
      <div class="sub">episodes per year, all time · drag to read a year</div>
      ${lineChart(d.yearly.map(y => y.y), d.yearly.map(y => y.c), { series: "episodes", valFmt: v => v.toLocaleString() + " episodes" })}</div>

    <div class="chart reveal"><div class="ch-head"><h3>The watch clock</h3>
      ${hYears.length ? `<select class="yr-sel" id="heatyr" aria-label="Year">
        <option value="all">All time</option>
        ${hYears.map(y => `<option value="${y}">${y}</option>`).join("")}</select>` : ""}</div>
      <div class="sub" id="heatcap">${h0.caption}</div>
      <div id="heatbox" data-heat='${esc(JSON.stringify(heatYears))}'>${h0.grid}</div></div>

    <div class="charts2 reveal">
      <div class="chart"><h3>Top shows by time</h3><div class="sub">your biggest commitments</div>
        ${rankBars(d.top_shows.map(s => ({ name: s.title, v: s.mins, label: fmtHours(s.mins) })), { hue: "amber" })}</div>
      <div class="chart"><h3>Genres</h3><div class="sub">episodes watched, by genre</div>
        ${rankBars(d.genres.map(g => ({ name: g.name, v: g.count })), { colors: CAT_HUES, tipUnit: "episodes" })}</div>
      <div class="chart wide"><h3>Show shelf</h3><div class="sub">where your ${compN} followed show${compN === 1 ? "" : "s"} stand</div>
        ${segBar(compSegs)}</div>
      <div class="chart"><h3>Movies by decade</h3><div class="sub">release decade of what you've seen</div>
        ${rankBars((d.movie_decades || []).map(x => ({ name: x.dec + "s", v: x.c })), { hue: "orange", tipUnit: "movies" })}</div>
      ${ratings.length ? `
      <div class="chart"><div class="ch-head"><h3>Your ratings</h3><span class="ch-badge">avg ${ratedAvg.toFixed(1)}</span></div>
        <div class="sub">${ratedTotal} scored · red low → green high</div>
        ${colBar(Array.from({ length: 10 }, (_, i) => {
          const s = i + 1, c = (d.rating_hist[s] || 0);
          return { label: s + "/10", xlabel: s, v: c, color: rateColor(s) };
        }))}</div>
      <div class="chart"><h3>All-timers</h3><div class="sub">your highest-rated</div>
        <div class="alltimers">${(d.top_rated || []).map(t => `<div class="at-row">
          <span class="at-name">${esc(t.title)}</span>
          <span class="at-score" style="color:${rateColor(t.rating)}">${num(t.rating)}<small>/10</small></span></div>`).join("")}</div></div>` : ""}
    </div></div>`;
}

function advancedSection(a) {
  const has = k => (a[k] && a[k].length);
  if (!has("networks") && !has("studios") && !has("actors") && !has("directors") && !has("countries")) return "";
  const enrichNote = a.movies_total && a.movies_enriched < a.movies_total
    ? `<div class="adv-note">Studios, film countries &amp; movie cast fill in gradually — ${a.movies_enriched}/${a.movies_total} movies enriched so far.</div>` : "";
  const netStudio = (has("networks") || has("studios")) ? `
    <div class="charts2">
      ${has("networks") ? `<div class="chart"><h3>Networks</h3><div class="sub">TV homes, by episodes watched</div>
        ${rankBars(a.networks.map(n => ({ name: n.name, v: n.count })), { hue: "blue", tipUnit: "episodes" })}</div>` : ""}
      ${has("studios") ? `<div class="chart"><h3>Studios</h3><div class="sub">film production companies, by titles</div>
        ${rankBars(a.studios.map(n => ({ name: n.name, v: n.count })), { hue: "violet", tipUnit: "movies" })}</div>` : ""}
    </div>` : "";
  const people = (has("actors") || has("directors")) ? `
    <div class="charts2">
      ${has("actors") ? `<div class="chart"><h3>Most-watched faces</h3><div class="sub">actors across your shows &amp; films</div>
        ${rankBars(a.actors.map(p => ({ name: p.name, img: p.img, v: p.shows + p.movies,
          label: [p.shows ? p.shows + " show" + (p.shows > 1 ? "s" : "") : "", p.movies ? p.movies + " film" + (p.movies > 1 ? "s" : "") : ""].filter(Boolean).join(" · ") })), { face: true, hue: "pink" })}</div>` : ""}
      ${has("directors") ? `<div class="chart"><h3>Creators &amp; directors</h3><div class="sub">whose work you keep coming back to</div>
        ${rankBars(a.directors.map(n => ({ name: n.name, v: n.count, label: n.count + " title" + (n.count > 1 ? "s" : "") })), { hue: "aqua" })}</div>` : ""}
    </div>` : "";
  const country = has("countries") ? `
    <div class="chart"><h3>Around the world</h3><div class="sub">where your stories are made</div>
      ${rankBars(a.countries.map(c => ({ name: c.name, v: c.count })), { hue: "green", tipUnit: "titles" })}</div>` : "";
  return `<div class="stats-wrap"><div class="section reveal"><h2>Deeper cuts</h2><div class="rule"></div></div>
    ${enrichNote}${netStudio}${people}${country}</div>`;
}

/* stats now live on the profile — keep old #/stats links working */
routes.stats = () => { history.replaceState(null, "", "#/profile"); parseHash(); };

/* ---------- year in review: a night at the pictures ---------- */
// A story-format slideshow told like a film: a countdown leader rolls it in, every
// slide is lit by its own stage gel, and the credits end on a ticket you can share.
// It lives in a 9:16 card sized with container units, so the same composition holds on
// a phone (full screen), a laptop (a card in the dark) or a tablet. Releases on a set
// day (admin setting, Boxing Day by default) and auto-presents once — checkRecapPopup().
routes.recap = async (username, year) => {
  const me = !username || username.toLowerCase() === (ME.username || "").toLowerCase();
  const yr = parseInt(year, 10) || new Date().getFullYear();
  const preview = me && ME.is_admin && /[?&]preview\b/.test(location.hash);
  const path = me ? `/recap/${yr}${preview ? "?preview=1" : ""}` : `/profile/${encodeURIComponent(username)}/recap/${yr}`;
  const who = me ? "profile" : "u/" + encodeURIComponent(username);
  view.innerHTML = `<div class="recap-load">${skRows(2)}</div>`;
  let d; try { d = await api(path); } catch { location.hash = "#/" + who; return; }
  if (seg()[0] !== "recap" && seg()[0] !== "u") return;
  renderRecapLanding(d, me, username, who, yr);
};

const RY_FIRST = (me, username) => me ? "Your" : esc((username || "").split(" ")[0] || "Their") + "’s";
const ryPlural = (n, one, many) => `${(n || 0).toLocaleString()} ${n === 1 ? one : (many || one + "s")}`;
const ryHourLabel = h => h == null ? "" : h === 0 ? "midnight" : h === 12 ? "noon" : `${h % 12} ${h < 12 ? "am" : "pm"}`;
const ryHours = m => Math.round((m || 0) / 60);
// a day inside the year being reviewed doesn't need the year again
const ryDay = d => d ? new Date(d.length <= 10 ? d + "T00:00" : d).toLocaleDateString(undefined, { month: "short", day: "numeric" }) : "";
const RY_GLYPH = { owl: "🦉", lark: "🌅", weekender: "🛋️", cinephile: "🎬", bookworm: "📚", binger: "🍿",
  devotee: "📺", explorer: "🧭", regular: "☕" };

function yrSwitch(years, cur, me, who) {
  years = (years && years.length) ? years : [cur];
  return `<nav class="rc-switch" aria-label="Other years">${years.map(y =>
    `<a class="rc-yr ${y === cur ? "on" : ""}" href="#/${me ? "recap" : who + "/recap"}/${y}" ${y === cur ? 'aria-current="page"' : ""}>${y}</a>`).join("")}</nav>`;
}

// what a number of hours is like — the line under the big reveal
function ryCompare(minutes) {
  const h = (minutes || 0) / 60;
  if (h < 1) return "";
  if (h < 8) return `About ${Math.max(1, Math.round(h / 2))} feature film${Math.round(h / 2) === 1 ? "" : "s"}' worth.`;
  if (h < 24) return `That's a whole waking day, start to finish.`;
  const days = h / 24, flights = Math.round(h / 22);
  return `That's ${days < 10 ? days.toFixed(1) : Math.round(days)} days back to back${flights >= 2
    ? ` — or ${flights} flights from London to Sydney` : ""}.`;
}

// three answers for the guessing game: the true one and two that are believably off
function ryQuiz(d) {
  const hrs = ryHours(d.minutes);
  const useHours = hrs >= 4;
  const truth = useHours ? hrs : (d.episodes || 0) + (d.movies || 0);
  if (truth < 2) return null;
  const nice = v => v < 20 ? Math.max(1, Math.round(v)) : v < 200 ? Math.round(v / 5) * 5 : Math.round(v / 10) * 10;
  let lo = nice(truth * 0.55), hi = nice(truth * 1.75);
  if (lo === truth) lo = Math.max(1, truth - 1);
  if (hi === truth) hi = truth + 2;
  const opts = [lo, truth, hi];
  const r = d.year % 3;                         // a stable shuffle, so replays match
  const order = [[1, 0, 2], [0, 2, 1], [2, 1, 0]][r].map(i => opts[i]);
  return { truth, unit: useHours ? "hours" : "things", order,
    q: useHours ? "How many hours do you think you spent watching?" : "How many episodes and films do you think you watched?" };
}

// the ticket: the summary that ends the show, sits on the landing, and gets shared
function ryTicket(d, me, username, { stub = true } = {}) {
  const R = d.reading, watched = (d.episodes || 0) + (d.movies || 0) > 0;
  const shows = (d.top_shows || []).slice(0, 5);
  const nums = [];
  if (watched) nums.push([ryHours(d.minutes).toLocaleString(), "hours watched"],
    [(d.episodes || 0).toLocaleString(), d.episodes === 1 ? "episode" : "episodes"],
    [(d.movies || 0).toLocaleString(), d.movies === 1 ? "film" : "films"]);
  if (R && R.books) nums.push([R.books, R.books === 1 ? "book" : "books"]);
  else if (R && R.manga) nums.push([R.manga, "manga"]);
  else if (watched) nums.push([d.days_watched || 0, "days with a show"]);
  const name = me ? (ME.display_name || ME.username) : username;
  return `<div class="ry-ticket">
    <div class="ryt-head"><span class="ryt-brand">Marquee</span><span class="ryt-year">${d.year}</span></div>
    ${d.persona ? `<div class="ryt-persona"><small>${me ? "You were" : "They were"}</small>${esc(d.persona.title)}</div>` : ""}
    ${shows.length ? `<ol class="ryt-shows">${shows.map(s => `<li><span>${esc(s.title)}</span><i>${fmtHours(s.mins)}</i></li>`).join("")}</ol>` : ""}
    ${R && !shows.length && (R.covers || []).length ? `<div class="ryt-covers">${R.covers.slice(0, 5).map(c =>
      `<img src="${POSTER(c.cover)}" alt="">`).join("")}</div>` : ""}
    <div class="ryt-nums">${nums.slice(0, 4).map(([v, l]) => `<div><b>${v}</b><span>${l}</span></div>`).join("")}</div>
    ${stub ? `<div class="ryt-stub"><span>Admit one</span><b>${esc(name || "")}</b></div>` : ""}
  </div>`;
}

function renderRecapLanding(d, me, username, who, yr) {
  const first = RY_FIRST(me, username);
  if (d.locked) {
    const rel = d.release && d.release.slice(0, 4) == yr ? d.release : null;
    view.innerHTML = `<div class="page-head">${crumb(`#/${who}`, "Profile")}</div>
      <div class="recap-gate">
        <div class="rg-year">${yr}</div>
        <div class="rg-t">Still in production</div>
        <div class="rg-s">${yr}'s Year in Review premieres ${rel ? `on <b>${fmtDate(rel)}</b>` : "at the end of the year"}. It'll pop up the next time you open Marquee after that.</div>
        ${d.years && d.years.length ? `<div class="rg-alt">Rewatch an earlier year</div>${yrSwitch(d.years, -1, me, who)}` : ""}
      </div>`;
    return;
  }
  const R = d.reading, watched = (d.episodes || 0) + (d.movies || 0) > 0;
  const art = (d.top_shows || []).find(s => s.poster) || ((R && R.covers) || [])[0];
  view.innerHTML = `<div class="page-head">${crumb(`#/${who}`, "Profile")}</div>
    <div class="ry-land">
      ${art ? `<div class="ryl-wash" style="background-image:url('${POSTER(art.poster || art.cover)}')"></div>` : ""}
      <div class="ryl-copy">
        <h1 class="ryl-year">${d.year}</h1>
        <p class="ryl-sub">${first} year ${!watched && R ? "between the covers"
          : R ? "at the movies, on the couch and between the covers" : "at the movies and on the couch"}.</p>
        ${d.preview ? `<p class="ryl-note">Admin preview — nobody else can see ${d.year} until it premieres.</p>`
          : !d.final && d.has_data ? `<p class="ryl-note">Still counting: everything you watch until New Year's Eve gets added.</p>` : ""}
        ${d.has_data ? `<button class="btn pri ryl-play" id="rcplay">${I.play || ""}<span>Play ${me ? "your" : "the"} ${d.year}</span></button>`
          : `<p class="empty" style="padding:8px 0 0">Nothing tracked in ${d.year}.</p>`}
        ${yrSwitch(d.years, d.year, me, who)}
      </div>
      ${d.has_data ? `<div class="ryl-ticket">${ryTicket(d, me, username)}</div>` : ""}
    </div>`;
  if ($("#rcplay")) $("#rcplay").onclick = () => {
    openRecap(d, { me, username });
    if (me && !d.preview) api(`/recap/${d.year}/seen`, { method: "POST", body: {} }).catch(() => {});
  };
}

// The slides, in order. Each is [gel, markup]; a quiet year simply gets fewer.
function recapSlides(d, me, username) {
  const first = RY_FIRST(me, username), you = me ? "you" : "they";
  const R = d.reading, watched = (d.episodes || 0) + (d.movies || 0) > 0;
  const S = [];
  const mS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"];

  // 1 · the countdown leader
  S.push(["amber", `<div class="ry-intro">
    <div class="ry-leader" aria-hidden="true"><span>3</span><span>2</span><span>1</span><i></i></div>
    <div class="ry-intro-t">
      <h2 class="ry-big-year">${d.year}</h2>
      <p class="ry-lede">${first} year in lights</p>
    </div>
    <p class="ry-tap">Tap to roll film</p></div>`]);

  // 2 · the guessing game
  const quiz = watched ? ryQuiz(d) : null;
  if (quiz) S.push(["velvet", `<div class="ry-quiz" data-truth="${quiz.truth}">
    <p class="ry-q">${me ? quiz.q : quiz.q.replace("do you think you", "do you think they")}</p>
    <div class="ry-opts">${quiz.order.map(v =>
      `<button class="ry-opt" data-v="${v}">${v.toLocaleString()}</button>`).join("")}</div>
    <div class="ry-answer">
      <p class="ry-num" data-count="${quiz.truth}">${quiz.truth.toLocaleString()}</p>
      <p class="ry-unit">${quiz.unit === "hours" ? "hours of watching" : "episodes and films"}</p>
      <p class="ry-say">${ryCompare(d.minutes)}</p>
    </div></div>`]);

  // 3 · the count
  if (watched) S.push(["amber", `<div class="ry-count">
    <p class="ry-say">${me ? "You pressed play on" : "They pressed play on"}</p>
    <p class="ry-num" data-count="${d.episodes || 0}">${(d.episodes || 0).toLocaleString()}</p>
    <p class="ry-unit">${d.episodes === 1 ? "episode" : "episodes"}</p>
    <ul class="ry-facts">
      ${d.movies ? `<li><b>${d.movies}</b> ${d.movies === 1 ? "film" : "films"}</li>` : ""}
      ${d.new_shows ? `<li><b>${d.new_shows}</b> new ${d.new_shows === 1 ? "show" : "shows"}</li>` : ""}
      ${d.days_watched ? `<li><b>${d.days_watched}</b> days with something on</li>` : ""}
    </ul></div>`]);

  // 4 · show of the year
  const top = (d.top_shows || [])[0];
  if (top) {
    const share = d.tv_minutes ? Math.round(100 * top.mins / d.tv_minutes) : 0;
    const rest = (d.top_shows || []).slice(1, 5);
    S.push(["teal", `<div class="ry-showtop">
      <p class="ry-say">Show of the year</p>
      <div class="ry-spot"><img class="ry-poster" src="${POSTER(top.poster)}" alt=""></div>
      <h3 class="ry-title">${esc(top.title)}</h3>
      <p class="ry-meta">${ryPlural(top.eps, "episode")}, ${fmtHours(top.mins)}${share >= 10 ? ` — ${share}% of ${me ? "your" : "their"} TV time` : ""}</p>
      ${rest.length ? `<ol class="ry-runners" start="2">${rest.map(s =>
        `<li><img src="${POSTER(s.poster)}" alt=""><span>${esc(s.title)}</span></li>`).join("")}</ol>` : ""}
    </div>`]);
  }

  // 5 · the persona
  if (d.persona) S.push(["violet", `<div class="ry-persona">
    <p class="ry-say">${me ? "This year, you were" : "This year, they were"}</p>
    <div class="ry-stamp" aria-hidden="true"><svg viewBox="0 0 200 200"><defs><path id="ry-ring" d="M100,100 m-78,0 a78,78 0 1,1 156,0 a78,78 0 1,1 -156,0"/></defs>
      <text><textPath href="#ry-ring" textLength="486">MARQUEE · CERTIFIED · ${d.year} · MARQUEE · CERTIFIED · ${d.year} ·</textPath></text></svg>
      <span>${RY_GLYPH[d.persona.key] || "🎟️"}</span></div>
    <h3 class="ry-title">${esc(d.persona.title)}</h3>
    <p class="ry-meta">${esc(d.persona.line)}</p></div>`]);

  // 6 · prime time (hour of day, the week, the streak)
  const hrs = d.hours || [];
  if (d.peak_hour != null && hrs.some(v => v)) {
    const mx = Math.max(...hrs, 1);
    const wk = d.weekdays || [];
    S.push(["blue", `<div class="ry-clock">
      <p class="ry-say">${first} prime time</p>
      <p class="ry-num ry-num-word">${ryHourLabel(d.peak_hour)}</p>
      <div class="ry-hours" aria-hidden="true">${hrs.map((v, h) =>
        `<i class="${h === d.peak_hour ? "hi" : ""}" style="--h:${Math.max(4, Math.round(100 * v / mx))}%"></i>`).join("")}</div>
      <div class="ry-hlabels" aria-hidden="true"><span>midnight</span><span>6am</span><span>noon</span><span>6pm</span></div>
      <ul class="ry-facts">
        ${d.peak_weekday && wk.some(v => v) ? `<li><b>${d.peak_weekday}s</b> were ${me ? "your" : "their"} night</li>` : ""}
        ${d.streak && d.streak.days >= 3 ? `<li><b>${d.streak.days} days</b> in a row, ${ryDay(d.streak.start)} to ${ryDay(d.streak.end)}</li>` : ""}
      </ul></div>`]);
  }

  // 7 · the shape of the year
  if ((d.months || []).some(v => v)) {
    const mx = Math.max(...d.months, 1), bi = d.months.indexOf(Math.max(...d.months));
    S.push(["amber", `<div class="ry-shape">
      <p class="ry-say">The big month was</p>
      <p class="ry-num ry-num-word">${MONTHS[bi]}</p>
      <p class="ry-unit">${ryPlural(d.months[bi], "episode")}</p>
      <div class="ry-months">${d.months.map((v, i) =>
        `<div class="${i === bi ? "hi" : ""}"><i style="--h:${Math.max(3, Math.round(100 * v / mx))}%"></i><span>${mS[i]}</span></div>`).join("")}</div>
    </div>`]);
  }

  // 8 · genres
  if ((d.genres || []).length >= 2) {
    const mx = Math.max(...d.genres.map(g => g.count), 1);
    S.push(["teal", `<div class="ry-genres">
      <p class="ry-say">${me ? "You kept coming back to" : "They kept coming back to"}</p>
      <p class="ry-num ry-num-word">${esc(d.genres[0].name)}</p>
      <ol class="ry-bars">${d.genres.map(g => `<li><span>${esc(g.name)}</span><i style="--w:${Math.max(4, Math.round(100 * g.count / mx))}%"></i></li>`).join("")}</ol>
    </div>`]);
  }

  // 9 · films
  const films = (d.top_movies || []).slice(0, 5);
  if (films.length) S.push(["velvet", `<div class="ry-films">
    <p class="ry-say">${films.some(f => f.rating) ? (me ? "Films you loved" : "Films they loved") : "On the big screen"}</p>
    <div class="ry-filmrow n${films.length}">${films.map((f, i) => `<figure style="--i:${i}">
      <img src="${POSTER(f.poster)}" alt="">${f.rating ? `<b>${num(f.rating)}</b>` : ""}
      <figcaption>${esc(f.title)}</figcaption></figure>`).join("")}</div>
  </div>`]);

  // 10 · reading
  if (R) S.push(...recapReadingSlides(R, me));

  // 11 · the household
  if (d.household && d.household.of > 1) {
    const { rank, of } = d.household;
    S.push(["violet", `<div class="ry-house">
      <p class="ry-say">In a household of ${of}</p>
      <p class="ry-num ry-num-word">${rank === 1 ? "No. 1" : rank === of ? "Last" : `No. ${rank}`}</p>
      <p class="ry-meta">${rank === 1 ? "Nobody in the house watched more. Someone has to hold the remote."
        : rank === of ? "Everyone else watched more. Maybe you were out living a life."
        : `${rank - 1} ${rank - 1 === 1 ? "person" : "people"} watched more, ${of - rank} watched less.`}</p></div>`]);
  }

  // 12 · for the record
  const rec = [];
  if (d.binge) rec.push(["Biggest binge", `${d.binge.count} episodes`, `${ryDay(d.binge.date)}${d.binge.top ? ", mostly " + esc(d.binge.top) : ""}`]);
  if (d.first_watch) rec.push(["Opened with", esc(d.first_watch.title), ryDay(d.first_watch.watched_at)]);
  if (d.last_watch && (!d.first_watch || d.last_watch.title !== d.first_watch.title || d.last_watch.watched_at !== d.first_watch.watched_at))
    rec.push([d.final ? "Closed with" : "Most recently", esc(d.last_watch.title), ryDay(d.last_watch.watched_at)]);
  if (rec.length) S.push(["blue", `<div class="ry-record">
    <p class="ry-say">For the record</p>
    <dl>${rec.map(([k, v, s]) => `<div><dt>${k}</dt><dd><b>${v}</b><span>${s}</span></dd></div>`).join("")}</dl></div>`]);

  // 13 · the credits, and the ticket
  S.push(["amber", `<div class="ry-outro">
    <p class="ry-say">That's a wrap on ${d.year}.</p>
    ${ryTicket(d, me, username)}
    <div class="ry-outro-acts">
      <button class="btn pri" id="rcshare">${I.share}<span>Share</span></button>
      <button class="btn" id="rcagain">Watch again</button>
    </div></div>`]);
  return S;
}

// reading in a recap: the year's shelf, then the record book
function recapReadingSlides(R, me) {
  const S = [];
  const total = (R.books || 0) + (R.manga || 0);
  const covers = (R.covers || []).slice(0, 7);
  const mid = (covers.length - 1) / 2;
  const b = R.books || 0, m = R.manga || 0;
  const what = b && m ? `${ryPlural(b, "book")} and ${m} manga` : b ? (b === 1 ? "book, cover to cover" : "books, cover to cover") : "manga, start to finish";
  const facts = [];
  if (R.pages) facts.push(`<li><b>${R.pages.toLocaleString()}</b> pages</li>`);
  else if (R.chapters) facts.push(`<li><b>${R.chapters.toLocaleString()}</b> chapters</li>`);
  if (R.minutes >= 60) facts.push(`<li><b>${ryHours(R.minutes).toLocaleString()} hours</b> reading</li>`);
  if (R.busiest_month && R.busiest_month_units) facts.push(`<li>most in <b>${esc(R.busiest_month)}</b></li>`);
  S.push(["teal", `<div class="ry-read">
    <p class="ry-say">Between the covers</p>
    ${covers.length ? `<div class="ry-fan" aria-hidden="true">${covers.map((c, i) => {
      const o = i - mid;
      return `<img src="${POSTER(c.cover)}" alt="" style="--o:${o};--a:${Math.abs(o)};z-index:${20 - Math.round(Math.abs(o) * 2)}">`;
    }).join("")}</div>` : ""}
    ${total ? `<p class="ry-num" data-count="${total}">${total}</p><p class="ry-unit">${what}</p>`
      : `<p class="ry-meta">Pages turned, nothing finished yet. The best kind of unfinished business.</p>`}
    ${facts.length ? `<ul class="ry-facts">${facts.join("")}</ul>` : ""}
    ${R.goal ? `<p class="ry-goal ${R.goal.done >= R.goal.target ? "met" : ""}">${R.goal.done >= R.goal.target
      ? `${I.check}<span>Goal of ${R.goal.target} books, reached</span>` : `<span>${R.goal.done} of a ${R.goal.target}-book goal</span>`}</p>` : ""}
  </div>`]);
  const fav = R.favourite, rec = [];
  if (R.top_author) rec.push(["Most-read author", esc(R.top_author.name), `${R.top_author.count} books, ${R.top_author.pages.toLocaleString()} pages`]);
  if (R.longest) rec.push(["Longest book", esc(R.longest.title), `${R.longest.pages.toLocaleString()} pages`]);
  if (R.fastest) rec.push(["Fastest finish", esc(R.fastest.title), R.fastest.days <= 1 ? "in a single day" : `in ${R.fastest.days} days`]);
  if (fav || rec.length) S.push(["velvet", `<div class="ry-record">
    <p class="ry-say">${me ? "Your" : "Their"} reading, on the record</p>
    ${fav ? `<div class="ry-fav"><img src="${POSTER(fav.cover)}" alt="">
      <div><small>Favourite read</small><b>${esc(fav.title)}</b>${fav.author ? `<span>${esc(fav.author)}</span>` : ""}<em>${fav.rating}<small>/10</small></em></div></div>` : ""}
    ${rec.length ? `<dl>${rec.map(([k, v, s]) => `<div><dt>${k}</dt><dd><b>${v}</b><span>${s}</span></dd></div>`).join("")}</dl>` : ""}
  </div>`]);
  return S;
}

async function shareRecap(d, me, username) {
  const R = d.reading, bits = [];
  if ((d.episodes || 0) + (d.movies || 0)) bits.push(`${ryHours(d.minutes)} hours watched, ${ryPlural(d.episodes, "episode")}, ${ryPlural(d.movies, "film")}`);
  if (R && R.books) bits.push(`${ryPlural(R.books, "book")} read`);
  if (R && R.manga) bits.push(`${R.manga} manga finished`);
  const top = (d.top_shows || [])[0];
  const text = `${me ? "My" : (username || "").split(" ")[0] + "’s"} ${d.year} on Marquee${d.persona ? ` (${d.persona.title})` : ""}: ${bits.join(", ")}.${top ? ` Show of the year: ${top.title}.` : ""}`;
  try {
    if (navigator.share) await navigator.share({ title: `Marquee ${d.year}`, text });
    else { await navigator.clipboard.writeText(text); toast("Copied to the clipboard"); }
  } catch { /* dismissed */ }
}

// count a big number up from zero when its slide arrives
function ryCountUp(el) {
  const to = +el.dataset.count;
  if (!to || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const t0 = performance.now(), dur = Math.min(1400, 500 + to * 4);
  const step = t => {
    const k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3);
    el.textContent = Math.round(to * e).toLocaleString();
    if (k < 1 && el.isConnected) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// The show: a 9:16 card in the dark. Tap the right side (or →, space) to go on, the left
// to go back; swipe; segments up top jump. The quiz holds the slide until it's answered.
function openRecap(d, opts = {}) {
  const { me = true, username = "" } = opts;
  const slides = recapSlides(d, me, username);
  const n = slides.length;
  const art = (d.top_shows || []).find(s => s.poster);
  const ov = document.createElement("div");
  ov.className = "ry";
  ov.setAttribute("role", "dialog");
  ov.setAttribute("aria-modal", "true");
  ov.setAttribute("aria-label", `Year in Review ${d.year}`);
  ov.addEventListener("error", e => { if (e.target.tagName === "IMG") e.target.style.visibility = "hidden"; }, true);
  ov.innerHTML = `
    ${art ? `<div class="ry-backdrop" style="background-image:url('${POSTER(art.poster)}')"></div>` : ""}
    <button class="ry-side prev" aria-label="Previous">${I.chevL || "‹"}</button>
    <div class="ry-card" tabindex="-1">
      <div class="ry-top">
        <div class="ry-segs">${slides.map((_, i) => `<button class="ry-seg" data-i="${i}" aria-label="Slide ${i + 1}"><i></i></button>`).join("")}</div>
        <button class="ry-close" aria-label="Close">${I.x}</button>
      </div>
      <div class="ry-stage">${slides.map(([gel, html], i) =>
        `<section class="ry-slide gel-${gel}" data-i="${i}" aria-hidden="true">${html}</section>`).join("")}</div>
    </div>
    <button class="ry-side next" aria-label="Next">${I.chevR}</button>`;
  document.body.appendChild(ov);
  document.body.classList.add("recap-open");
  const lastFocus = document.activeElement;
  requestAnimationFrame(() => ov.classList.add("in"));
  let idx = -1;
  const cur = () => $$(".ry-slide", ov)[idx];
  const locked = () => { const q = cur() && $(".ry-quiz", cur()); return q && !q.classList.contains("done"); };
  const show = i => {
    idx = Math.max(0, Math.min(n - 1, i));
    $$(".ry-slide", ov).forEach(s => {
      const on = +s.dataset.i === idx;
      s.classList.toggle("on", on);
      s.setAttribute("aria-hidden", on ? "false" : "true");
    });
    $$(".ry-seg", ov).forEach(s => {
      const j = +s.dataset.i; s.classList.toggle("done", j < idx); s.classList.toggle("cur", j === idx);
    });
    $$("[data-count]", cur()).forEach(el => { if (!el.closest(".ry-answer")) ryCountUp(el); });
    $(".ry-side.prev", ov).disabled = idx === 0;
  };
  const onKey = e => {
    if (e.key === "ArrowRight" || (e.key === " " && !e.target.closest("button"))) { e.preventDefault(); next(); }
    else if (e.key === "ArrowLeft") prev();
    else if (e.key === "Escape") close();
  };
  const close = () => {
    document.removeEventListener("keydown", onKey);
    ov.classList.remove("in");
    setTimeout(() => ov.remove(), 240);
    document.body.classList.remove("recap-open");
    if (lastFocus && lastFocus.focus) lastFocus.focus();
    opts.onClose && opts.onClose();
  };
  const next = () => { if (locked()) { const q = $(".ry-quiz", cur()); q.classList.add("nudge"); setTimeout(() => q.classList.remove("nudge"), 400); return; }
    if (idx >= n - 1) close(); else show(idx + 1); };
  const prev = () => show(idx - 1);
  $(".ry-close", ov).onclick = close;
  $(".ry-side.prev", ov).onclick = prev;
  $(".ry-side.next", ov).onclick = next;
  $$(".ry-seg", ov).forEach(s => s.onclick = e => { e.stopPropagation(); show(+s.dataset.i); });
  $$(".ry-quiz", ov).forEach(q => $$(".ry-opt", q).forEach(b => b.onclick = e => {
    e.stopPropagation();
    if (q.classList.contains("done")) return;
    const right = +b.dataset.v === +q.dataset.truth;
    $$(".ry-opt", q).forEach(o => { o.disabled = true; if (+o.dataset.v === +q.dataset.truth) o.classList.add("right"); });
    if (!right) b.classList.add("wrong");
    q.classList.add("done", right ? "got" : "missed");
    $(".ry-q", q).textContent = right ? "Spot on." : "Not quite.";
    ryCountUp($(".ry-answer [data-count]", q));
  }));
  const sb = $("#rcshare", ov); if (sb) sb.onclick = e => { e.stopPropagation(); shareRecap(d, me, username); };
  const ag = $("#rcagain", ov); if (ag) ag.onclick = e => { e.stopPropagation(); show(0); };
  const stage = $(".ry-stage", ov);
  let sx = 0, sy = 0, moved = false;
  stage.addEventListener("touchstart", e => { sx = e.touches[0].clientX; sy = e.touches[0].clientY; moved = false; }, { passive: true });
  stage.addEventListener("touchmove", e => { if (Math.abs(e.touches[0].clientX - sx) > 10) moved = true; }, { passive: true });
  stage.addEventListener("touchend", e => {
    const dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
    if (dy > 90 && Math.abs(dx) < 50) close();             // pull down to leave
    else if (Math.abs(dx) > 45) (dx < 0 ? next() : prev());
  });
  stage.addEventListener("click", e => {
    if (moved) { moved = false; return; }
    if (e.target.closest("a,button")) return;
    const r = stage.getBoundingClientRect();
    (e.clientX - r.left < r.width * 0.3) ? prev() : next();
  });
  document.addEventListener("keydown", onKey);
  show(0);
  $(".ry-card", ov).focus({ preventScroll: true });
  return { close };
}

// on boot: the newest released recap this member hasn't seen pops up once, then is
// marked seen on the server, so it won't pop again here or on their phone.
async function checkRecapPopup() {
  try {
    if (document.querySelector(".ry")) return;
    const r = await api("/recap");
    if (!r || !r.autoshow) return;
    const d = await api("/recap/" + r.autoshow);
    if (!d || !d.has_data || document.querySelector(".ry")) return;
    openRecap(d, { me: true, username: ME.username });
    api("/recap/" + r.autoshow + "/seen", { method: "POST", body: {} }).catch(() => {});
  } catch { /* never block boot on the recap */ }
}


/* ---------- book requests (Shelfmark): find an ebook, download it, land it in Calibre ----------
   One card does the whole story on a book's page and on the Requests page: what's happening
   in plain words, a bar that only ever moves forward, and the one action that makes sense
   right now (Request / Cancel / Choose a copy / Try again). Polls while something's moving. */
let BRQ_ON = null;   // is Shelfmark configured on the server?
const BRQ_ICO = `<svg class="ico" viewBox="0 0 24 24" fill="none"><path d="M12 4v10m0 0-4-4m4 4 4-4M5 19h14" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const BRQ_STATE = {
  finding: ["find", "Looking for copies", "Searching every indexer. This takes a minute or two."],
  downloading: ["dl", "Downloading", ""],
  importing: ["dl", "Adding to Calibre", "The file's in. Calibre picks it up within a few minutes."],
  done: ["ok", "In Calibre", ""],
  pick: ["warn", "Choose a copy", ""],
  failed: ["bad", "Couldn't get it", ""],
  cancelled: ["off", "Cancelled", ""],
};
async function brqEnabled() {
  if (BRQ_ON === null) { try { BRQ_ON = !!(await api("/book-requests/config")).enabled; } catch { BRQ_ON = false; } }
  return BRQ_ON;
}
const brqActive = r => r && ["finding", "downloading", "importing"].includes(r.state);
function brqCard(r, { compact = false, showBook = true } = {}) {
  const [tone, label, sub0] = BRQ_STATE[r.state] || ["off", r.state, ""];
  const sub = r.state === "downloading" ? (r.message || "") : r.state === "pick" || r.state === "failed" ? (r.message || sub0) : sub0;
  const pct = r.state === "done" ? 100 : r.progress || 0;
  const bar = r.state === "finding" ? `<div class="brq-bar find"><i></i></div>`
    : ["downloading", "importing", "done"].includes(r.state) ? `<div class="brq-bar"><i style="width:${Math.max(3, pct)}%"></i></div>` : "";
  const acts = [];
  if (r.state === "pick") acts.push(`<button class="btn pri sm" data-brq="pick">Choose a copy</button>`);
  if (r.state === "failed" || r.state === "cancelled") acts.push(`<button class="btn sm" data-brq="retry">Try again</button>`);
  if (brqActive(r) && r.mine) acts.push(`<button class="btn ghost sm" data-brq="cancel">Cancel</button>`);
  if (r.state === "downloading" && r.attempts > 0) acts.push(`<button class="btn ghost sm" data-brq="pick">Other copies</button>`);
  return `<div class="brq ${tone}${compact ? " compact" : ""}" data-rid="${r.id}">
    ${showBook ? `<img class="brq-cover" src="${POSTER(r.cover)}" alt="">` : ""}
    <div class="brq-main">
      ${showBook ? `<button class="brq-title" data-brq="details">${esc(r.title)}</button>
        <div class="brq-by">${esc(r.author || "")}${r.requested_by ? `<span>asked for by ${r.mine ? "you" : esc(r.requested_by)}</span>` : ""}</div>` : ""}
      <div class="brq-state"><span class="brq-dot"></span><b>${label}</b>${r.state === "downloading" ? `<em>${Math.round(pct)}%</em>` : ""}</div>
      ${bar}
      ${sub ? `<div class="brq-sub">${esc(sub)}</div>` : ""}
      ${r.copy && !compact && r.state !== "finding" ? `<div class="brq-copy">${esc(r.copy.title || "")}${r.copy.size ? ` · ${esc(r.copy.size)}` : ""}${r.copy.format ? ` · ${esc(r.copy.format.toUpperCase())}` : ""}</div>` : ""}
      ${acts.length ? `<div class="brq-acts">${acts.join("")}</div>` : ""}
    </div></div>`;
}
async function brqAct(rid, act, after) {
  if (act === "pick") return brqPickSheet(rid, after);
  if (act === "details") return brqDetailSheet(rid, after);
  try {
    await api(`/book-requests/${rid}/${act}`, { method: "POST", body: {} });
    toast(act === "cancel" ? "Request cancelled" : "Looking for copies again");
  } catch {}
  after && after();
}
function wireBrq(host, after) {
  host.onclick = e => {
    const b = e.target.closest("[data-brq]"); if (!b) return;
    const rid = +b.closest("[data-rid]").dataset.rid;
    b.disabled = true;
    brqAct(rid, b.dataset.brq, after);
  };
}
// every copy the indexers had, best first, with the ones already tried marked
async function brqPickSheet(rid, after) {
  let r; try { r = await api(`/book-requests/${rid}`); } catch { return; }
  const ch = r.choices || [];
  const row = (c, i) => `<button class="brq-ch${c.recommended ? " rec" : ""}${c.tried ? " tried" : ""}" data-i="${i}">
      <span class="brq-ch-t">${esc(c.title || "Untitled copy")}</span>
      <span class="brq-ch-m">${[c.format && c.format.toUpperCase(), c.size, c.seeders != null ? `${c.seeders} seeder${c.seeders === 1 ? "" : "s"}` : "usenet", c.indexer]
        .filter(Boolean).map(esc).join(" · ")}</span>
      ${c.tried ? `<span class="brq-tag">tried</span>` : i === 0 && c.recommended ? `<span class="brq-tag best">best match</span>` : ""}
    </button>`;
  const rec = ch.filter(c => c.recommended), rest = ch.filter(c => !c.recommended);
  const sh = sheet(`<div class="sh-t">Choose a copy</div>
    <p class="hint brq-ph">${esc(r.title)}${r.author ? ` by ${esc(r.author)}` : ""}. Copies that matched the book come first; the rest are everything else that looked like an ebook.</p>
    ${ch.length ? `${rec.length ? `<div class="brq-chg">Good matches</div>${rec.map(c => row(c, ch.indexOf(c))).join("")}` : ""}
      ${rest.length ? `<div class="brq-chg">Other copies</div>${rest.map(c => row(c, ch.indexOf(c))).join("")}` : ""}`
      : `<div class="empty">No copies to choose from. Try again later; indexers change.</div>`}
    <button class="btn ghost" data-a="close">Close</button>`, { cls: "editor brqsheet" });
  sh.el.addEventListener("click", async e => {
    if (e.target.closest('[data-a="close"]')) return sh.close();
    const b = e.target.closest(".brq-ch"); if (!b) return;
    const c = ch[+b.dataset.i];
    $$(".brq-ch", sh.el).forEach(x => (x.disabled = true));
    b.classList.add("going");
    try {
      await api(`/book-requests/${rid}/pick`, { body: { source_id: c.source_id } });
      toast("Downloading that copy"); sh.close(); after && after();
    } catch { $$(".brq-ch", sh.el).forEach(x => (x.disabled = false)); b.classList.remove("going"); }
  });
}

// tapping the green "In Calibre" pill: what Calibre has, and a way to ask for another copy
function brqInCalibreSheet(copy, onAnother) {
  const sh = sheet(`<div class="sh-t">In Calibre</div>
    <div class="rqd"><div class="rqd-block ok"><div class="rqd-h"><span class="brq-dot"></span><b>Already in the library</b></div>
      <div class="rqd-rel">${esc(copy.title || "This book")}${copy.authors && copy.authors.length ? ` by ${esc(copy.authors.join(", "))}` : ""}</div>
      ${(copy.formats && copy.formats.length) || copy.size ? `<div class="rqd-meta">${[(copy.formats || []).join(", "), copy.size].filter(Boolean).map(esc).join(" · ")}</div>` : ""}</div></div>
    <button class="btn" data-a="another">${BRQ_ICO} Request another copy</button>
    <button class="btn ghost" data-a="close">Close</button>`, { cls: "editor" });
  sh.el.addEventListener("click", e => {
    const a = e.target.closest("[data-a]"); if (!a) return;
    sh.close();
    if (a.dataset.a === "another") onAnother();
  });
}

// on a book's own page: a Request chip in the action row, right where films and shows
// keep theirs, and the same live line under it once something's happening
const BRQ_SHORT = { finding: "Finding a copy", downloading: "Downloading", importing: "Adding to Calibre",
  done: "In Calibre", pick: "Choose a copy", failed: "No copy yet", cancelled: "Request ebook" };
let _brqTimer = null;
async function mountBookRequest(slot, bookId) {
  clearTimeout(_brqTimer);
  if (!slot || !(await brqEnabled())) return;
  let d; try { d = await api(`/book-requests?book_id=${bookId}`, { quiet: true }); } catch { return; }
  if (!slot.isConnected) return;
  const r = (d.requests || [])[0];
  if ((!r || ["cancelled", "failed"].includes(r.state)) && d.in_calibre && !slot.dataset.anyway) {
    // already in the library (it came in some other way): nothing to request
    slot.innerHTML = `<button class="chip-btn brq-btn on ok" id="brqcal">${I.check}<span>In Calibre</span></button>`;
    $("#brqcal", slot).onclick = () => brqInCalibreSheet(d.in_calibre, () => { slot.dataset.anyway = "1"; mountBookRequest(slot, bookId); });
    return;
  }
  if (!r || r.state === "cancelled") {
    slot.innerHTML = `<button class="chip-btn brq-btn" id="brqgo">${BRQ_ICO}<span>Request ebook</span></button>`;
    $("#brqgo", slot).onclick = async e => {
      const b = e.currentTarget; b.disabled = true; b.innerHTML = `${BRQ_ICO}<span>Requesting…</span>`;
      try {
        const nr = await api("/book-requests", { body: { book_id: bookId }, quiet: true });
        toast(nr.already ? "Already requested. Following that one." : "Requested. Finding a copy.");
        mountBookRequest(slot, bookId);
      } catch (err) {
        b.disabled = false; b.innerHTML = `${BRQ_ICO}<span>Request ebook</span>`;
        slot.insertAdjacentHTML("beforeend", `<span class="rq-live bad"><span class="rq-live-t"><span class="brq-dot"></span>
          <b>${esc(err.message || "Couldn't request it.")}</b></span><span class="rq-live-acts"><a href="#/requests">Search for it instead</a></span></span>`);
      }
    };
    return;
  }
  const [tone] = BRQ_STATE[r.state] || ["off"];
  const pct = r.state === "done" ? 100 : r.progress || 0;
  // the chip names the state; the line under it only adds what's new
  const line = {
    finding: "Searching every indexer, about a minute",
    downloading: r.message || "",
    importing: "The file's in. Calibre picks it up in a few minutes.",
    done: "",
    pick: r.message || "None of the copies matched well enough.",
    failed: r.message || "No copies found.",
  }[r.state] || "";
  const acts = [];
  if (r.state === "failed") acts.push(`<button data-brq="retry">Try again</button>`);
  if (r.state === "downloading") acts.push(`<button data-brq="pick">Other copies</button>`);
  if (brqActive(r) && r.mine) acts.push(`<button data-brq="cancel">Cancel</button>`);
  const chipIco = r.state === "done" ? I.check : BRQ_ICO;
  const chip = r.state === "pick"
    ? `<button class="chip-btn brq-btn on ${tone}" data-brq="pick">${chipIco}<span>Choose a copy</span></button>`
    : r.state === "done" ? `<button class="chip-btn brq-btn on ok" id="brqcal">${chipIco}<span>In Calibre</span></button>`
    : `<button class="chip-btn brq-btn on ${tone}" id="brqcal">${chipIco}<span>${BRQ_SHORT[r.state] || "Requested"}</span></button>`;
  const quiet = !line && !acts.length && !["finding", "downloading", "importing"].includes(r.state) && (r.mine || !r.requested_by);
  slot.innerHTML = `${chip}${quiet ? "" : `
    <span class="rq-live ${tone}" data-rid="${r.id}">
      <span class="rq-live-t"><span class="brq-dot"></span>${r.state === "downloading" ? `<em>${Math.round(pct)}%</em>` : ""}<span class="rq-live-msg">${esc(line)}</span></span>
      ${r.state === "finding" ? `<span class="brq-bar find"><i></i></span>` : ["downloading", "importing"].includes(r.state) ? `<span class="rq-live-bar"><i style="width:${Math.max(3, pct)}%"></i></span>` : ""}
      ${acts.length || (!r.mine && r.requested_by) ? `<span class="rq-live-acts">${acts.join("")}${!r.mine && r.requested_by ? `<small>asked for by ${esc(r.requested_by)}</small>` : ""}</span>` : ""}
    </span>`}`;
  if ($("#brqcal", slot)) $("#brqcal", slot).onclick = () => brqDetailSheet(r.id, () => mountBookRequest(slot, bookId));
  // the chip is the pick button too
  slot.onclick = e => { const b = e.target.closest("[data-brq]"); if (b && b.dataset.brq === "pick" && !b.closest("[data-rid]")) brqPickSheet(r.id, () => mountBookRequest(slot, bookId)); };
  if ($(".rq-live", slot)) wireBrq($(".rq-live", slot), () => mountBookRequest(slot, bookId));
  if (brqActive(r)) _brqTimer = setTimeout(() => { if (slot.isConnected && !document.hidden) mountBookRequest(slot, bookId); else if (slot.isConnected) _brqTimer = setTimeout(() => mountBookRequest(slot, bookId), 4000); }, 4000);
}

// #/requests — search for any book, and everything the household has asked for
routes.requests = async () => {
  navHere("Requests");
  view.innerHTML = `<div class="page-head"><h1>Book requests</h1></div><div class="brq-page">${skRows(2)}</div>`;
  if (!(await brqEnabled())) {
    $(".brq-page").innerHTML = `<div class="empty">Book requests aren't set up. An admin can add the downloader's address in Settings › Household.</div>`;
    return;
  }
  $(".brq-page").innerHTML = `
    <form class="brq-search" id="brqform" autocomplete="off">
      <input id="brqq" type="search" placeholder="Search for a book to request" aria-label="Search for a book to request">
      <button class="btn pri" type="submit">Search</button>
    </form>
    <div id="brqres"></div>
    <div class="section"><h2>Requested</h2><div class="rule"></div></div>
    <div id="brqlist" class="brq-list">${skRows(1)}</div>`;
  let timer = null;
  const paintList = async () => {
    clearTimeout(timer);
    const host = $("#brqlist"); if (!host) return;
    let d; try { d = await api("/book-requests"); } catch { return; }
    if (!host.isConnected) return;
    const rs = (d.requests || []).filter(r => r.state !== "cancelled");
    host.innerHTML = rs.length ? rs.map(r => brqCard(r)).join("")
      : `<div class="empty">Nothing requested yet. Search above, or use Request ebook on any book's page.</div>`;
    wireBrq(host, paintList);
    if (rs.some(brqActive)) timer = setTimeout(() => { if (!document.hidden) paintList(); else timer = setTimeout(paintList, 5000); }, 4000);
  };
  $("#brqform").onsubmit = async e => {
    e.preventDefault();
    const q = $("#brqq").value.trim(), res = $("#brqres");
    if (!q) return;
    res.innerHTML = `<div class="brq-results">${skRows(2)}</div>`;
    let d; try { d = await api(`/book-requests/search?q=${encodeURIComponent(q)}`); } catch { res.innerHTML = ""; return; }
    if (d.unavailable) { res.innerHTML = `<div class="empty">The book downloader isn't answering. Try again in a minute.</div>`; return; }
    const rows = d.results || [];
    res.innerHTML = rows.length ? `<div class="brq-results">${rows.map((b, i) => `<div class="brq-hit">
        <img src="${POSTER(b.cover)}" alt="" loading="lazy">
        <div class="brq-hit-t"><b>${esc(b.title)}</b><span>${esc((b.authors || []).join(", "))}${b.year ? ` · ${b.year}` : ""}</span></div>
        ${b.request ? `<span class="brq-tag">${esc((BRQ_STATE[b.request.state] || [, b.request.state])[1])}</span>`
          : b.in_calibre ? `<span class="brq-tag ok">In Calibre</span>`
          : `<button class="btn sm" data-hit="${i}">${BRQ_ICO} Request</button>`}</div>`).join("")}</div>`
      : `<div class="empty">No books found for “${esc(q)}”.</div>`;
    res.onclick = async ev => {
      const b = ev.target.closest("[data-hit]"); if (!b) return;
      const hit = rows[+b.dataset.hit];
      b.disabled = true; b.textContent = "Requesting…";
      try {
        const r = await api("/book-requests", { body: hit });
        toast(r.already ? "Already requested" : `Requested ${hit.title}`);
        b.outerHTML = `<span class="brq-tag">${r.already ? "Already requested" : "Requested"}</span>`;
        paintList();
      } catch { b.disabled = false; b.innerHTML = `${BRQ_ICO} Request`; }
    };
  };
  paintList();
};

/* ---- what's behind a film's or show's request pill: what's on Plex, what's downloading,
   who asked — and a way to withdraw a request ---- */
const fmtReqDate = s => { try { return new Date(s).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }); } catch { return ""; } };
function reqFileLine(f, itemType) {
  if (!f) return "";
  const bits = itemType === "movie"
    ? [f.resolution, f.hdr, f.video, f.audio, f.size, f.copies > 1 ? `${f.copies} copies` : null]
    : [f.episodes ? `${f.episodes} episode${f.episodes === 1 ? "" : "s"}` : null, f.resolution && (f.mixed ? `mostly ${f.resolution}` : f.resolution), f.size];
  return bits.filter(Boolean).map(esc).join(" · ");
}
async function reqDetailHTML(itemType, tmdbId) {
  let d; try { d = await api(`/request/detail/${itemType}/${tmdbId}`, { quiet: true }); } catch { return ""; }
  if (!d || !d.enabled || d.unavailable) return "";
  const out = [];
  if (d.file) out.push(`<div class="rqd-block ok"><div class="rqd-h"><span class="brq-dot"></span><b>On Plex</b></div>
    <div class="rqd-file">${reqFileLine(d.file, itemType)}</div></div>`);
  if ((d.downloads || []).length) out.push(`<div class="rqd-block dl"><div class="rqd-h"><span class="brq-dot"></span><b>Downloading</b></div>
    ${d.downloads.map(x => `<div class="rqd-dl">
      <div class="rqd-rel">${esc(x.title || "")}</div>
      <div class="rqd-meta">${[x.season != null ? `S${x.season}${x.episode != null ? ` · E${x.episode}` : ""}` : null, x.size, x.progress != null ? `${x.progress}%` : null, x.eta ? `${esc(x.eta)} left` : null].filter(Boolean).join(" · ")}</div>
      ${x.progress != null ? `<span class="rq-live-bar"><i style="width:${Math.max(3, x.progress)}%"></i></span>` : ""}</div>`).join("")}</div>`);
  if ((d.requests || []).length) out.push(`<div class="rqd-block req"><div class="rqd-h"><span class="brq-dot"></span><b>Requests</b></div>
    ${d.requests.map(rq => `<div class="rqd-req">
      <div><b>${esc(rq.status)}</b>${rq.is4k ? " · 4K" : ""}${rq.seasons && rq.seasons.length ? ` · season${rq.seasons.length > 1 ? "s" : ""} ${rq.seasons.join(", ")}` : ""}
        <span>${rq.mine ? "You" : esc(rq.requested_by || "Someone")} asked ${fmtReqDate(rq.created_at)}</span></div>
      ${rq.can_delete ? `<button class="btn ghost sm rqd-del" data-rqdel="${rq.id}">Delete request</button>` : ""}</div>`).join("")}</div>`);
  return out.join("");
}
function wireReqDeletes(host, after) {
  host.addEventListener("click", async e => {
    const b = e.target.closest("[data-rqdel]"); if (!b) return;
    if (!confirm("Delete this request? Anything already on Plex stays.")) return;
    b.disabled = true;
    try { await api(`/request/${b.dataset.rqdel}/delete`, { method: "POST", body: {} }); toast("Request deleted"); after && after(); }
    catch { b.disabled = false; }
  });
}
async function reqDetailSheet(itemType, tmdbId, title, after) {
  const sh = sheet(`<div class="sh-t">${esc(title || "Request")}</div><div class="rqd">${skRows(2)}</div>
    <button class="btn ghost" data-a="close">Close</button>`, { cls: "editor rqdsheet" });
  sh.el.addEventListener("click", e => { if (e.target.closest('[data-a="close"]')) sh.close(); });
  const html = await reqDetailHTML(itemType, tmdbId);
  const host = $(".rqd", sh.el); if (!host) return;
  host.innerHTML = html || `<div class="hint">Nothing more to show for this one yet.</div>`;
  wireReqDeletes(host, () => { sh.close(); after && after(); });
}

/* ---- what's behind a book's pill: the copy, who asked, and the request's controls ---- */
async function brqDetailSheet(rid, after) {
  let r; try { r = await api(`/book-requests/${rid}`); } catch { return; }
  const c = r.copy;
  const acts = [];
  if (r.state === "downloading" || r.state === "pick") acts.push(`<button class="btn" data-a="pick">Choose another copy</button>`);
  if (r.state === "done" || r.state === "failed") acts.push(`<button class="btn" data-a="retry">${BRQ_ICO} Request another copy</button>`);
  if (brqActive(r) && r.mine) acts.push(`<button class="btn" data-a="cancel">Cancel download</button>`);
  if (r.mine || ME.is_admin) acts.push(`<button class="btn ghost danger" data-a="delete">Delete request</button>`);
  const [tone, label] = BRQ_STATE[r.state] || ["off", r.state];
  const sh = sheet(`<div class="sh-t">${esc(r.title)}</div>
    <div class="rqd">
      <div class="rqd-block ${tone}"><div class="rqd-h"><span class="brq-dot"></span><b>${esc(label)}</b>${r.state === "downloading" ? `<em>${Math.round(r.progress || 0)}%</em>` : ""}</div>
        ${r.message && !["done"].includes(r.state) ? `<div class="rqd-meta">${esc(r.message)}</div>` : ""}</div>
      ${c ? `<div class="rqd-block"><div class="rqd-h"><b>The copy</b></div>
        <div class="rqd-rel">${esc(c.title || "")}</div>
        <div class="rqd-meta">${[c.format && c.format.toUpperCase(), c.size, c.seeders != null ? `${c.seeders} seeder${c.seeders === 1 ? "" : "s"}` : null].filter(Boolean).map(esc).join(" · ")}</div></div>` : ""}
      <div class="rqd-block req"><div class="rqd-req"><div><b>${r.author ? esc(r.author) : "Requested"}</b>
        <span>${r.mine ? "You" : esc(r.requested_by || "Someone")} asked ${fmtReqDate(r.created_at)}${r.attempts > 1 ? ` · ${r.attempts} copies tried` : ""}</span></div></div></div>
    </div>
    ${acts.join("")}
    <button class="btn ghost" data-a="close">Close</button>`, { cls: "editor rqdsheet" });
  sh.el.addEventListener("click", async e => {
    const a = e.target.closest("[data-a]"); if (!a) return;
    const what = a.dataset.a;
    if (what === "close") return sh.close();
    if (what === "pick") { sh.close(); return brqPickSheet(rid, after); }
    if (what === "delete" && !confirm("Delete this request? A book already in Calibre stays there.")) return;
    a.disabled = true;
    try {
      await api(`/book-requests/${rid}/${what}`, { method: "POST", body: {} });
      toast({ delete: "Request deleted", cancel: "Download cancelled", retry: "Looking for another copy" }[what]);
      sh.close(); after && after();
    } catch { a.disabled = false; }
  });
}

/* ---------- settings ---------- */
const PLEX_LOGO = `<svg class="plexlogo" viewBox="0 0 24 24" aria-hidden="true">
  <rect x="1.5" y="1.5" width="21" height="21" rx="5" fill="#1a1a1a"/>
  <path d="M8.2 3.5h4.6L17.2 12l-4.4 8.5H8.2L12.6 12z" fill="#e5a00d"/></svg>`;

/* an import runs on the server whether or not Settings is open: keep asking until it's
   done (to say so), but only write progress into the page while it's on screen */
function pollImport(elId, missWord, done) {
  const poll = setInterval(async () => {
    let s;
    try { s = await api("/import/status"); } catch { return; }
    const el = document.getElementById(elId);
    if (el) el.textContent = `${s.state} — ${s.done || 0}/${s.total || "?"}` +
      (s.errors?.length ? ` · ${s.errors.length} ${missWord}` : "");
    if (s.state !== "running") { clearInterval(poll); done(s.state); }
  }, 2500);
}
routes.settings = async () => {
  navHere("Settings");
  const live = routeGuard();
  // independent fetches — in parallel, not one after another
  const [plex, oseer, np, imdb, folio] = await Promise.all([
    api("/plex/status").catch(() => ({})),
    api("/overseerr/me").catch(() => ({ enabled: false })),
    api("/notifications/prefs").catch(() => ({ prefs: [] })),
    api("/imdb/status").catch(() => null),
    ME.features?.books ? api("/integrations/folio").catch(() => null) : null]);
  if (!live()) return;
  const gacc = ME.features?.games ? await api("/games/accounts").catch(() => null) : null;
  if (!live()) return;
  const nprefs = np.prefs;
  let rgoal = ME.features?.books ? await api("/reading/goal").catch(() => null) : null;
  if (!live()) return;
  const LEADS = [["0", "When it airs"], ["1", "1 day before"], ["3", "3 days before"], ["7", "1 week before"]];
  const notifPanel = `<div class="panel notif-panel"><h3><span class="h3-ic">${I.bell}</span> Notifications</h3>
    <p class="hint">Off by default — switch on only what you want. Alerts appear in your bell inbox, and as push if you enable it below.</p>
    <div class="push-block">
      <div class="push-head">
        <div class="pd-txt"><b>Push to this device</b><span class="hint" id="pushhint">Checking…</span></div>
        <button class="switch-btn" id="pushtoggle" role="switch" aria-checked="false" hidden><span></span></button>
      </div>
      <button class="btn ghost np-test" id="pushtest" hidden>${I.bell}<span>Send a test notification</span></button>
    </div>
    <div class="notif-prefs">${nprefs.map(p => {
      const leads = String(p.value ?? "").split(",").map(s => s.trim()).filter(Boolean);
      return `<div class="np-row ${p.enabled ? "on" : ""}" data-type="${p.type}">
        <div class="np-main">
          <div class="np-txt"><b class="np-label">${esc(p.label)}</b><span class="np-help">${esc(p.help)}</span></div>
          <button class="switch-btn ${p.enabled ? "on" : ""}" role="switch" aria-checked="${p.enabled}" data-np="${p.type}"><span></span></button>
        </div>
        ${p.has_days ? `<div class="np-opts ${p.enabled ? "" : "hidden"}">
          <span class="np-opts-lbl">Remind me</span>
          <div class="lead-chips">${LEADS.map(([v, l]) =>
            `<button type="button" class="lead-chip ${leads.includes(v) ? "on" : ""}" data-lead="${v}">${l}</button>`).join("")}</div>
        </div>` : ""}
      </div>`;
    }).join("")}</div></div>`;
  let usersHtml = "";
  if (ME.is_admin) {
    const users = await api("/users");
    const reg = await api("/admin/registration").catch(() => ({ closed: false }));
    const rcs = await api("/admin/recap").catch(() => ({ release_md: "12-26" }));
    const smc = await api("/admin/shelfmark").catch(() => ({ url: null }));
    const gadm = await api("/admin/games").catch(() => null);
    const [rcm, rcd] = (rcs.release_md || "12-26").split("-").map(Number);
    usersHtml = `<div class="panel"><h3>Household</h3>
      <div class="userlist">${users.map(u => `
        <div class="userrow">
          ${avatarHTML({ display_name: u.display_name || u.username, username: u.username, avatar: u.avatar }, "md")}
          <div class="ur-mid"><b>${esc(u.display_name || u.username)}</b>
            <span class="ur-sub">@${esc(u.username)}${u.is_admin ? " · admin" : ""}${u.plex_username ? " · plex: " + esc(u.plex_username) : ""}</span></div>
        </div>`).join("")}</div>
      <label style="margin-top:14px">Add a family account</label>
      <div class="rowset">
        <input id="nu" placeholder="username" autocapitalize="none" style="max-width:150px">
        <input id="np" placeholder="password" style="max-width:150px">
        <button class="btn" id="mkuser">${I.plus} Create</button>
      </div>
      <label class="toggle-row"><span>Public sign-ups
        <span class="hint">${reg.closed ? "closed — only accounts you create can log in (safe for a public link)" : "OPEN — anyone with the link can register"}</span></span>
        <button class="switch-btn ${reg.closed ? "" : "on"}" id="regtoggle" role="switch" aria-checked="${!reg.closed}"><span></span></button>
      </label>
      <div class="toggle-row sm-admin"><span>Book downloader
        <span class="hint">The address of Shelfmark on your network, for book requests. Marquee talks to it from the server, so it never needs to be public.</span></span>
        <span class="sm-admin-pick"><input id="smurl" placeholder="http://…:8084" value="${esc(smc.url || "")}" autocapitalize="none" spellcheck="false">
          <button class="btn" id="smsave">Save</button></span>
      </div>
      <div class="toggle-row sm-admin"><span>Calibre library
        <span class="hint">Calibre-Web's address and a view-only login, so books already in the library show as "In Calibre" instead of offering a request.${smc.calibre_password_set ? " A password is saved." : ""}</span></span>
        <span class="sm-admin-pick cal-admin">
          <input id="calurl" placeholder="http://…:8083" value="${esc(smc.calibre_url || "")}" autocapitalize="none" spellcheck="false">
          <input id="caluser" placeholder="user" value="${esc(smc.calibre_user || "")}" autocapitalize="none" spellcheck="false">
          <input id="calpw" type="password" placeholder="${smc.calibre_password_set ? "unchanged" : "password"}" autocomplete="new-password">
          <button class="btn" id="calsave">Save</button></span>
      </div>
      ${gmAdminHTML(gadm)}
      <div class="toggle-row ry-admin"><span>Year in Review goes live
        <span class="hint">Everyone's recap opens on this day and pops up once the next time they visit. It keeps counting until New Year.</span></span>
        <span class="ry-admin-pick">
          <select id="rcmonth" aria-label="Month">${[[10, "Oct"], [11, "Nov"], [12, "Dec"]].map(([v, l]) =>
            `<option value="${v}" ${v === rcm ? "selected" : ""}>${l}</option>`).join("")}</select>
          <select id="rcday" aria-label="Day">${Array.from({ length: 31 }, (_, i) => i + 1).map(v =>
            `<option value="${v}" ${v === rcd ? "selected" : ""}>${v}</option>`).join("")}</select>
        </span>
      </div>
      <p class="hint" style="margin-top:-4px"><a class="ry-preview-link" href="#/recap/${new Date().getFullYear()}?preview">Preview ${new Date().getFullYear()} now</a> — only admins can, and it doesn't count as seen.</p>
      <p class="hint">Everyone manages their own name, photo and password from their profile.
        Plex links itself when each person taps “Link with Plex”.</p>
    </div>`;
  }
  const plexPanel = `<div class="panel plexpanel">
    <div class="plexhead">${PLEX_LOGO}
      <div><h3>Plex sync</h3>
      <div class="hint">Anything you watch in Plex gets crossed off here automatically.</div></div>
    </div>
    <div class="plexbody" id="plexbody">
      ${plex.plex_username ? `
        <div class="linked">${I.check}<div>
          <b>Linked to ${esc(plex.plex_username)}</b>
          <div class="hint">${plex.direct_sync
              ? `Direct connection to the Plex server is active — history checked every minute.`
              : `Linked by name only — hit “Re-link” once to enable the direct server connection.`}
            ${plex.last_event ? `<br>Last sync event ${fmtDate(plex.last_event)}${plex.last_event_user ? " · " + esc(plex.last_event_user) : ""}` : ""}</div></div>
          ${plex.has_own_token ? "" : `<button class="btn" id="plexlink">Re-link</button>`}
          <button class="btn danger" id="plexunlink">Unlink</button></div>
         <div class="hint" id="plexwait"></div>`
      : `<button class="btn plexbtn" id="plexlink">${PLEX_LOGO} Link with Plex</button>
         <div class="hint" id="plexwait"></div>`}
    </div>
    ${oseer.enabled ? `<div class="ov-sub">
      <span class="ov-mark">${OV_ICON}</span>
      <div class="ov-txt"><b>Requests${oseer.linked ? ` · ${esc(oseer.account)}` : ""}</b>
        <span class="hint">${oseer.linked
          ? "Your requests are sent to Overseerr as you."
          : (oseer.reason || "link your Plex account to request media")}</span></div>
      ${oseer.linked ? `<span class="ov-ok">${I.check}</span>` : ""}
    </div>` : ""}
  </div>`;
  // Devices: the app pairs with a short code generated here, so a phone never has to
  // be told the household password — and any device can be cut off from this list.
  const devicePanel = `<div class="panel devpanel"><h3><span class="h3-ic">${I.lock}</span> Devices</h3>
    <p class="hint">The Marquee app pairs with a six-digit code from this page — it never asks for your
      password. A code lasts five minutes and works once.</p>
    <div id="pairbox"><button class="btn pri" id="pairstart">${I.plus} Pair a new device</button></div>
    <div id="devlist" class="devlist">${skRows(2)}</div>
    <button class="btn ghost" id="revokeothers" hidden>Sign out every other device</button>
  </div>`;
  view.innerHTML = `<div class="page-head">${crumb("#/profile", "Profile")}</div>
    <h1>Settings</h1><div class="reveal">
    ${plexPanel}
    ${folio ? `<div class="panel folio" id="foliopanel">${folioPanelHTML(folio)}</div>` : ""}
    ${devicePanel}
    ${imdb ? `<div class="panel"><h3><span class="h3-ic imdb-ic">${SRC_LOGO.IMDb}</span> IMDb ratings</h3>
      <p class="hint">Episode, season, show and film ratings come from IMDb's daily dataset —
        no account, no API key. TMDB fills the gaps for anything IMDb hasn't rated.</p>
      <div class="imdb-row">
        <div class="imdb-stat"><b>${(imdb.episodes_rated || 0).toLocaleString()}</b>
          <span>of ${(imdb.episodes || 0).toLocaleString()} episodes rated</span></div>
        <div class="imdb-stat"><b>${imdb.last ? fmtDate(imdb.last.slice(0, 10)) : "never"}</b>
          <span>last sync${imdb.stats && imdb.stats.seconds ? ` · took ${imdb.stats.seconds}s` : ""}</span></div>
        ${ME.is_admin ? `<button class="btn" id="imdbsync" ${imdb.running ? "disabled" : ""}>
          ${imdb.running ? "Syncing…" : "Sync now"}</button>` : ""}
      </div></div>` : ""}
    ${notifPanel}
    <div class="panel"><h3><span class="h3-ic">${BOOK_ICO}</span> Tracking extras</h3>
      <p class="hint">Off by default. Switching one on adds a tab to your own menu — nobody else’s changes.</p>
      <label class="toggle-row"><span>Books
          <span class="hint">Reads, to-reads, page progress and ratings — search by Open Library, import your Goodreads library below.</span></span>
        <button class="switch-btn ${ME.features?.books ? "on" : ""}" data-feat="books" role="switch"
          aria-checked="${!!ME.features?.books}"><span></span></button></label>
      <div class="toggle-row rg-row" id="goalrow" ${ME.features?.books ? "" : "hidden"}>
        <span>Yearly reading goal
          <span class="hint">Optional — books you’d like to finish this year. Shows as a ring on your reading stats.</span></span>
        <button class="btn" id="goalbtn">${rgoal && rgoal.target ? `${rgoal.target} books` : "Set goal"}</button></div>
      <label class="toggle-row"><span>Manga · manhwa · manhua
          <span class="hint">Chapter-by-chapter progress via AniList — covers Japanese, Korean and Chinese series.</span></span>
        <button class="switch-btn ${ME.features?.manga ? "on" : ""}" data-feat="manga" role="switch"
          aria-checked="${!!ME.features?.manga}"><span></span></button></label>
      <label class="toggle-row"><span>Video games
          <span class="hint">A shelf for what you're playing, hours and ratings — from IGDB. Link Riot (League, TFT) or Steam and play logs itself.</span></span>
        <button class="switch-btn ${ME.features?.games ? "on" : ""}" data-feat="games" role="switch"
          aria-checked="${!!ME.features?.games}"><span></span></button></label>
    </div>
    ${gmAccountsHTML(gacc)}
    <div class="panel"><h3>Import</h3>
      <label>TV Time export (.zip)<span class="hint">Shows, movies, watch dates and ratings.</span></label>
      <input type="file" id="tvt" accept=".zip">
      <div class="hint" id="imps"></div>
      <div id="grblock" ${ME.features?.books ? "" : "hidden"}>
        <label style="margin-top:14px">Goodreads library (.csv)<span class="hint">From goodreads.com → My Books → Import/Export. Goodreads closed its API in 2020, so the CSV export is the official way out — shelves, ratings and read-dates come across.</span></label>
        <input type="file" id="grcsv" accept=".csv,text/csv">
        <div class="hint" id="grs"></div>
      </div>
    </div>${usersHtml}
    <div class="panel android-panel" id="androidpanel" hidden></div></div>
    <div class="build-tag">Marquee · build ${BUILD}</div>`;

  // Android app: only once a build is published, and not on an iPhone or iPad, where an
  // APK is useless. The app keeps itself up to date after this first install.
  if (!/iPhone|iPad|iPod/.test(navigator.userAgent) && !(navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1)) {
    api("/android/latest").then(a => {
      const box = $("#androidpanel"); if (!box || !a || !a.url) return;
      const mb = a.size ? ` · ${(a.size / 1048576).toFixed(1)} MB` : "";
      box.innerHTML = `<h3>Android app</h3>
        <p class="hint">The native Marquee app for Android 10 and later, with home-screen widgets and notifications.
          Open the download on your phone and allow the install when it asks. After that, the app updates itself.</p>
        <a class="btn pri" href="${esc(a.url)}" download="Marquee-${esc(a.version_name || "latest")}.apk">${I.download} Download the Android app</a>
        <p class="hint" style="margin-top:8px">Version ${esc(a.version_name || "?")}${mb}. Then pair it with a code from Devices above.</p>`;
      box.hidden = false;
    }).catch(() => {});
  }

  const relTime = iso => {
    if (!iso) return "";
    const m = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
    if (m < 2) return "just now";
    if (m < 60) return `${m} min ago`;
    if (m < 1440) return `${Math.round(m / 60)} hr ago`;
    return fmtDate(iso.slice(0, 10));
  };
  const loadDevices = async () => {
    const box = $("#devlist"); if (!box) return;
    const d = await api("/sessions").catch(() => null);
    if (!box.isConnected) return;
    if (!d) { box.innerHTML = ""; return; }
    box.innerHTML = d.sessions.map(s => `
      <div class="devrow ${s.current ? "cur" : ""}">
        <span class="dev-ic">${s.current ? I.check : I.lock}</span>
        <div class="dev-mid"><b>${esc(s.device_name)}${s.current ? " · this device" : ""}</b>
          <span class="hint">paired ${fmtDate(s.created_at.slice(0, 10))}${
            s.last_seen ? ` · last used ${relTime(s.last_seen)}` : ""}</span></div>
        <button class="iconbtn dev-x" data-sid="${s.id}" title="Sign this device out"
          aria-label="Sign out ${esc(s.device_name)}">${I.x}</button>
      </div>`).join("");
    const others = d.sessions.filter(s => !s.current).length;
    const all = $("#revokeothers");
    if (all) { all.hidden = others < 2; all.textContent = `Sign out ${others} other devices`; }
    $$(".dev-x", box).forEach(b => b.onclick = async () => {
      const row = b.closest(".devrow");
      const mine = row.classList.contains("cur");
      if (!confirm(mine ? "Sign this browser out of Marquee?" : "Sign that device out?")) return;
      const ok = await api(`/sessions/${b.dataset.sid}`, { method: "DELETE" }).then(() => true, () => false);
      if (!ok) return;                           // still signed in there, and api() said so
      if (mine) { ME = null; routes.login(); return; }
      toast("Device signed out"); loadDevices();
    });
  };
  loadDevices();
  if (folio) wireFolio(folio, loadDevices);
  if ($("#revokeothers")) $("#revokeothers").onclick = async () => {
    if (!confirm("Sign out every device except this one?")) return;
    const r = await api("/sessions/others", { method: "DELETE" }).catch(() => null);
    if (r) toast(`Signed out ${r.revoked} device${r.revoked === 1 ? "" : "s"}`);
    loadDevices();
  };
  if ($("#pairstart")) $("#pairstart").onclick = async () => {
    const box = $("#pairbox");
    box.innerHTML = `<div class="hint">Getting a code…</div>`;
    const p = await api("/pair/start", { body: {} }).catch(() => null);
    if (!p) { box.innerHTML = `<button class="btn pri" id="pairstart">${I.plus} Pair a new device</button>`; return routes.settings(); }
    const until = Date.now() + (p.expires_in || 300) * 1000;
    box.innerHTML = `<div class="paircode">
        <div class="pc-digits">${p.code.split("").map(c => `<b>${c}</b>`).join("")}</div>
        <div class="pc-help">Open Marquee on the new device, choose <b>Use a pairing code</b>,
          and type this in. <span class="pc-left"></span></div>
      </div>`;
    const tick = setInterval(() => {
      const left = Math.max(0, Math.round((until - Date.now()) / 1000));
      const el = $(".pc-left", box);
      if (!el || !box.isConnected) { clearInterval(tick); return; }
      if (!left) {
        clearInterval(tick);
        box.innerHTML = `<div class="hint">That code expired.</div>
          <button class="btn pri" id="pairstart">${I.plus} Pair a new device</button>`;
        routes.settings();
        return;
      }
      el.textContent = `Expires in ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}.`;
      if (left % 5 === 0) loadDevices();   // the row appears the moment the app claims it
    }, 1000);
  };
  if ($("#plexlink")) $("#plexlink").onclick = async () => {
    const b = $("#plexlink");
    b.disabled = true;
    try {
      const pin = await api("/plex/pin", { body: {} });
      window.open(pin.url, "plexauth", "width=720,height=760");
      $("#plexwait").textContent = "Waiting for you to approve in the Plex window…";
      const t0 = Date.now();
      const poll = setInterval(async () => {
        if (Date.now() - t0 > 150000) { clearInterval(poll); b.disabled = false;
          $("#plexwait").textContent = "Timed out — try again."; return; }
        try {
          const r = await api(`/plex/pin/${pin.id}`);
          if (r.linked) { clearInterval(poll); toast(`Plex linked — ${r.username}`);
            if (seg()[0] === "settings") routes.settings(); }
        } catch { clearInterval(poll); b.disabled = false; $("#plexwait").textContent = "Link expired — try again."; }
      }, 3000);
    } catch { b.disabled = false; }
  };
  if ($("#imdbsync")) $("#imdbsync").onclick = async e => {
    const b = e.currentTarget;
    b.disabled = true; b.textContent = "Syncing…";
    const idle = () => { b.textContent = "Sync now"; b.disabled = false; };
    if (await api("/imdb/sync", { body: {} }).then(() => false, () => true)) { idle(); return; }
    toast("Pulling IMDb ratings — this can take a few minutes");
    let st = null;
    for (let i = 0; i < 240 && ME && (!st || st.running); i++) {   // ten minutes at most
      await new Promise(r => setTimeout(r, 2500));
      st = await api("/imdb/status", { quiet: true }).catch(() => null);
    }
    idle();
    if (!st || st.running) return;
    // a sync that failed on the server leaves the last-sync date where it was
    toast(st.last === imdb.last ? "The IMDb sync didn’t finish — try again later"
      : `${(st.episodes_rated || 0).toLocaleString()} episodes rated from IMDb`);
    imdb.last = st.last;
  };
  if ($("#plexunlink")) $("#plexunlink").onclick = async () => {
    await api("/plex/unlink", { body: {} }); routes.settings();
  };
  $("#tvt").onchange = async () => {
    const f = $("#tvt").files[0]; if (!f) return;
    const fd = new FormData(); fd.append("file", f);
    await api("/import/tvtime", { method: "POST", body: fd });
    $("#imps").textContent = "Import running…";
    pollImport("imps", "skipped", st => { Object.keys(CACHE).forEach(k => delete CACHE[k]); toast("TV Time import " + st); });
  };
  $$(".switch-btn[data-feat]", view).forEach(btn => btn.onclick = async () => {
    const on = !btn.classList.contains("on");
    btn.classList.toggle("on", on); btn.setAttribute("aria-checked", on);
    const r = await api("/profile/features", { body: { [btn.dataset.feat]: on ? 1 : 0 } }).catch(() => null);
    if (!r) { btn.classList.toggle("on", !on); return; }
    ME.features = r.features;
    applyFeatureNav();
    if ($("#grblock")) $("#grblock").hidden = !ME.features.books;
    if ($("#goalrow")) $("#goalrow").hidden = !ME.features.books;
    delete CACHE["/reading"]; delete CACHE["/reading/stats"]; delete CACHE["/games"]; delete CACHE["/dashboard"];
    if (btn.dataset.feat === "games") {
      toast(on ? "Game tracking is on — it’s in Library, and on Home while you play" : "Turned off");
      routes.settings(); return;
    }
    toast(on ? `${btn.dataset.feat === "books" ? "Books" : "Manga"} tracking is on — it’s in Library, and on Home while you read` : "Turned off");
  });
  if ($("#goalbtn")) $("#goalbtn").onclick = async () => {
    rgoal = rgoal || await api("/reading/goal").catch(() => null);
    goalSheet(rgoal, r => {
      rgoal = r; delete CACHE["/reading/stats"];
      $("#goalbtn").textContent = r.target ? `${r.target} books` : "Set goal";
    });
  };
  if ($("#grcsv")) $("#grcsv").onchange = async () => {
    const f = $("#grcsv").files[0]; if (!f) return;
    const fd = new FormData(); fd.append("file", f);
    await api("/import/goodreads", { method: "POST", body: fd });
    $("#grs").textContent = "Matching your library…";
    pollImport("grs", "unmatched", st => { delete CACHE["/reading"]; delete CACHE["/reading/stats"]; toast("Goodreads import " + st); });
  };
  if ($("#mkuser")) $("#mkuser").onclick = async () => {
    const u = $("#nu").value.trim(), p = $("#np").value;
    if (!u || p.length < 4) { toast("Username + 4+ char password"); return; }
    try { await api("/users", { body: { username: u, password: p } }); toast(`Created ${u}`); routes.settings(); }
    catch {}
  };
  const saveRelease = async () => {
    const m = +$("#rcmonth").value, d = Math.min(+$("#rcday").value, new Date(2000, m, 0).getDate());
    try {
      const r = await api("/admin/recap", { body: { release_md: `${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}` } });
      $("#rcday").value = String(d);
      toast(`Year in Review goes live ${fmtDate(r.release)}`);
    } catch {}
  };
  if ($("#rcmonth")) { $("#rcmonth").onchange = saveRelease; $("#rcday").onchange = saveRelease; }
  if ($("#calsave")) $("#calsave").onclick = async () => {
    const b = $("#calsave"); b.disabled = true;
    const body = { url: $("#calurl").value.trim(), user: $("#caluser").value.trim() };
    if ($("#calpw").value) body.password = $("#calpw").value;
    try {
      const r = await api("/admin/calibre", { body });
      $("#calpw").value = "";
      toast(!r.url ? "Calibre check turned off" : r.reachable ? "Saved. Calibre answered." : "Saved, but Calibre didn't answer with that login");
    } catch {}
    b.disabled = false;
  };
  if ($("#smsave")) $("#smsave").onclick = async () => {
    const b = $("#smsave"); b.disabled = true;
    try {
      const r = await api("/admin/shelfmark", { body: { url: $("#smurl").value.trim() } });
      BRQ_ON = null;
      toast(!r.url ? "Book requests turned off" : r.reachable ? "Saved. The downloader answered." : "Saved, but the downloader didn't answer from the server");
    } catch {}
    b.disabled = false;
  };
  wireGmAccounts(() => { if (seg()[0] === "settings") routes.settings(); });
  wireGmAdmin();
  if ($("#regtoggle")) $("#regtoggle").onclick = async () => {
    const b = $("#regtoggle"), nowOn = b.classList.contains("on");   // on = sign-ups open
    await api("/admin/registration", { body: { closed: nowOn } });   // if currently open, close it
    SIGNUP_OPEN = !nowOn; routes.settings();
  };
  const saveNotif = (type) => {
    const row = view.querySelector(`.np-row[data-type="${type}"]`);
    const on = row.querySelector(".switch-btn[data-np]").classList.contains("on");
    let value;
    if (row.querySelector(".lead-chips"))
      value = [...row.querySelectorAll(".lead-chip.on")].map(c => c.dataset.lead).join(",");
    return api("/notifications/prefs", { body: { type, enabled: on, value } }).then(refreshBell);
  };
  $$(".switch-btn[data-np]", view).forEach(btn => btn.onclick = () => {
    const row = btn.closest(".np-row"), type = row.dataset.type, on = !btn.classList.contains("on");
    btn.classList.toggle("on", on); btn.setAttribute("aria-checked", on);
    row.classList.toggle("on", on);
    const opts = row.querySelector(".np-opts");
    if (opts) opts.classList.toggle("hidden", !on);
    saveNotif(type);
  });
  $$(".lead-chip", view).forEach(chip => chip.onclick = () => {
    const row = chip.closest(".np-row");
    chip.classList.toggle("on");
    if (!row.querySelector(".lead-chip.on")) chip.classList.add("on");   // keep at least one
    saveNotif(row.dataset.type);
  });
  wirePush();
};

/* ---------- Folio: the household's own e-reader, reporting in ----------
   Per account: you switch it on for yourself and pair your own reader. Pairing is
   the same six-digit code the phone app uses, typed into Folio's setup. */
function folioPanelHTML(f) {
  const devs = f.devices || [];
  return `<div class="fo-head">
      <span class="fo-mark">${FOLIO_ICO}</span>
      <div><h3>Folio</h3>
        <div class="hint">Your reader sends every sitting here — time, pages and chapters — and your shelf keeps up on its own.</div></div>
      <button class="switch-btn ${f.enabled ? "on" : ""}" id="fo-on" role="switch" aria-checked="${f.enabled}" aria-label="Send reading from Folio"><span></span></button>
    </div>
    <div class="fo-body" ${f.enabled ? "" : "hidden"}>
      <label class="toggle-row fo-row"><span>Record sittings automatically
          <span class="hint">This controls recording on the reader. On, Folio times a sitting from opening a book to putting it down. Off, it records only the sittings you start on the reader. Folio picks up a change the next time it syncs.</span></span>
        <button class="switch-btn ${f.auto_capture ? "on" : ""}" id="fo-auto" role="switch" aria-checked="${f.auto_capture}"><span></span></button></label>
      <div class="fo-devs">${devs.length ? devs.map(dv => `
        <div class="fo-dev${dv.signed_in ? "" : " off"}">
          <span class="fo-dev-ic">${FOLIO_ICO}</span>
          <div class="fo-dev-mid"><b>${esc(dv.name || "Folio")}</b>
            <span class="hint">${dv.signed_in
              ? (dv.last_sync_at ? `Synced ${rsAgo(dv.last_sync_at)}` : "Paired, waiting for its first sync")
              : "Signed out — unpair it, then pair it again"}${dv.app_version ? ` · Folio ${esc(dv.app_version)}` : ""}</span></div>
          <div class="fo-dev-n"><b>${dv.sessions_synced}</b><span>sitting${dv.sessions_synced === 1 ? "" : "s"}</span></div>
          <button class="btn ghost fo-unpair" data-dev="${dv.id}">Unpair</button>
        </div>`).join("") : `<p class="fo-none">No reader paired yet.</p>`}</div>
      <div id="fo-pair"><button class="btn" id="fo-pairbtn">${I.plus} Pair a reader</button></div>
      ${foWaitingHTML(f.waiting || [])}
    </div>`;
}
/* Sittings Folio sent for a file Marquee can't place yet. They're stored, so nothing
   is lost; Marquee keeps looking on its own, and Match / Ignore settle it by hand. */
const FO_TIME = iso => new Date(iso).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
function foWaitingWhy(w) {
  const when = w.next_attempt_at ? new Date(w.next_attempt_at) : null;
  const next = !when ? "" : when - Date.now() < 864e5 && when.getDate() === new Date().getDate()
    ? ` Looking again at ${FO_TIME(w.next_attempt_at)}.`
    : ` Looking again ${when.toLocaleDateString(undefined, { weekday: "long" })}.`;
  if (w.reason === "unavailable") return `Hardcover isn’t answering right now.${next}`;
  if (w.reason === "no match") return `Hardcover doesn’t know this file’s book.${next}`;
  return "Looking it up…";
}
function foWaitingHTML(list) {
  if (!list.length) return "";
  return `<section class="fo-wait" aria-labelledby="fo-wait-h">
    <div class="fo-wait-head"><h4 id="fo-wait-h">Waiting for a book</h4><span class="fo-wait-n">${list.length}</span></div>
    <p class="hint">Folio sent these sittings, but Marquee can’t tell which book they belong to yet.
      They’re kept safe. Match one to put its sittings on your shelf, or ignore personal documents.</p>
    ${list.map((w, i) => `
    <div class="fo-wrow">
      <span class="fo-wcover" aria-hidden="true">${esc((w.title || "?").trim().charAt(0).toUpperCase())}</span>
      <div class="fo-wmid">
        <b>${esc(w.title)}</b>
        <span class="fo-wby">${esc((w.authors || []).join(", ") || (w.isbn ? `ISBN ${w.isbn}` : "No author in the file"))}</span>
        <span class="fo-wmeta">${w.sittings} sitting${w.sittings === 1 ? "" : "s"}${w.minutes ? ` · ${rsDur(w.minutes)}` : ""} · since ${esc(fmtDate(w.first_at.slice(0, 10)).replace(/, \d{4}$/, ""))}</span>
        <span class="fo-wwhy">${esc(foWaitingWhy(w))}${w.reason ? ` <button class="fo-wagain" data-wi="${i}">Look now</button>` : ""}</span>
      </div>
      <div class="fo-wact">
        <button class="btn pri fo-wmatch" data-wi="${i}">Match</button>
        <button class="btn ghost fo-wignore" data-wi="${i}">Ignore</button>
      </div>
    </div>`).join("")}
  </section>`;
}
/* Which book is it? Your own shelf first (it works even while Hardcover is down),
   then Hardcover — the same picker rows as "Wrong book?". */
async function foMatchSheet(w, onDone) {
  const s = sheet(`<div class="rd-menu fo-msheet"><div class="sh-t">Which book is this?</div>
    <div class="hint fo-mfile">Folio’s file: <b>${esc(w.title)}</b>${(w.authors || []).length ? ` by ${esc(w.authors.join(", "))}` : ""}${w.isbn ? ` · ISBN ${esc(w.isbn)}` : ""}
      · ${w.sittings} sitting${w.sittings === 1 ? "" : "s"} waiting</div>
    <div class="searchbar fo-msearch"><input id="fomq" type="search" autocomplete="off" aria-label="Search for the book"
      value="${esc([w.title, (w.authors || [])[0]].filter(Boolean).join(" "))}"></div>
    <div id="fomlist" class="fix-list"></div></div>`);
  const list = $("#fomlist", s.el), input = $("#fomq", s.el);
  let shelf = null, seq = 0;
  const STOP = new Set(["the", "and", "for", "with", "from", "into", "book", "novel"]);
  const words = q => (q || "").toLowerCase().split(/\W+/).filter(x => x.length > 2 && !STOP.has(x));
  const row = (x, i, src) => `<button class="list-opt fix-opt" data-src="${src}" data-i="${i}">
      <img class="fix-cover" src="${POSTER(x.cover)}" alt="">
      <span class="lo-name"><b>${esc(x.title)}</b>
        <i>${esc(x.author || "")}${x.year ? ` · ${x.year}` : ""}${x.pages ? ` · ${x.pages}p` : ""}</i></span></button>`;
  const run = async () => {
    const q = input.value.trim(), mine = ++seq;
    if (!shelf) {
      const r = await api("/reading").catch(() => null);
      shelf = r ? Object.values(r.books || {}).flat() : [];
    }
    const ws = words(q);
    const local = ws.length ? shelf.filter(b => { const t = `${b.title} ${b.author || ""}`.toLowerCase();
      return ws.filter(x => t.includes(x)).length >= Math.max(1, Math.ceil(ws.length / 2)); }).slice(0, 6) : [];
    const paint = (hc, hcState) => {
      if (mine !== seq || !list.isConnected) return;
      list.innerHTML = `${local.length ? `<div class="fo-mgroup">On your shelf</div>${local.map((x, i) => row(x, i, "shelf")).join("")}` : ""}
        <div class="fo-mgroup">From Hardcover</div>
        ${hcState === "busy" ? `<div class="hint fo-mhint">Searching…</div>`
          : hcState === "down" ? `<div class="hint fo-mhint">Hardcover isn’t answering. Pick from your shelf, or try again later. The sittings stay safe either way.</div>`
          : hc.length ? hc.map((x, i) => row(x, i, "hc")).join("") : `<div class="hint fo-mhint">Nothing found. Try fewer words.</div>`}`;
      $$(".fix-opt", list).forEach(b => b.onclick = async () => {
        const x = b.dataset.src === "shelf" ? local[+b.dataset.i] : hc[+b.dataset.i];
        $$(".fix-opt", list).forEach(o => o.disabled = true);
        const body = b.dataset.src === "shelf" ? { key: w.key, book_id: x.id }
          : { key: w.key, hc_id: x.hc_id, title: x.title, author: x.author, year: x.year, pages: x.pages,
              cover: x.cover, series: x.series, rating: x.community_rating, genres: x.genres, slug: x.slug, desc: x.desc };
        const r = await api("/integrations/folio/waiting/match", { body }).catch(() => null);
        s.close();
        if (!r) { toast("Couldn’t match that — try again"); return; }
        toast(`${r.imported} sitting${r.imported === 1 ? "" : "s"} added to ${r.title || "your shelf"}`);
        delete CACHE["/reading"]; delete CACHE["/reading/stats"];
        onDone(r);
      });
    };
    paint([], "busy");
    if (!q) return paint([], "");
    const r = await api(`/books/search?q=${encodeURIComponent(q)}`).catch(() => null);
    paint((r && r.results) || [], r && !r.unavailable ? "" : "down");
  };
  let t = null;
  input.oninput = () => { clearTimeout(t); t = setTimeout(run, 350); };
  run();
}
function wireFolio(f, onDevicesChanged) {
  const box = $("#foliopanel"); if (!box) return;
  const paint = nf => { f = nf; box.innerHTML = folioPanelHTML(f); wire(); };
  const save = async body => {
    const r = await api("/integrations/folio", { body }).catch(() => null);
    if (r) paint(r); else paint(f);
    return r;
  };
  const wire = () => {
    $("#fo-on", box).onclick = async () => {
      const r = await save({ enabled: !f.enabled });
      if (r) toast(r.enabled ? "Folio is on — sittings from your reader land on your shelf" : "Folio is off — your reader keeps sittings until you switch it back on");
    };
    if ($("#fo-auto", box)) $("#fo-auto", box).onclick = () => save({ auto_capture: !f.auto_capture });
    $$(".fo-unpair", box).forEach(b => b.onclick = async () => {
      const dv = f.devices.find(x => x.id === +b.dataset.dev);
      if (!confirm(`Unpair ${dv ? dv.name : "this reader"}? It stops syncing until you pair it again. Sittings already here stay.`)) return;
      const r = await api(`/integrations/folio/devices/${b.dataset.dev}`, { method: "DELETE" }).catch(() => null);
      if (r) { toast(`${dv ? dv.name : "Reader"} unpaired`); paint(r); onDevicesChanged && onDevicesChanged(); }
    });
    const waiting = f.waiting || [];
    $$(".fo-wmatch", box).forEach(b => b.onclick = () => foMatchSheet(waiting[+b.dataset.wi], r => paint(r)));
    $$(".fo-wignore", box).forEach(b => b.onclick = async () => {
      const w = waiting[+b.dataset.wi];
      if (!confirm(`Ignore “${w.title}”? Its ${w.sittings} sitting${w.sittings === 1 ? " is" : "s are"} dropped, and Folio’s sittings in this file won’t be kept from now on. Use this for personal documents, not books.`)) return;
      const r = await api("/integrations/folio/waiting/ignore", { body: { key: w.key } }).catch(() => null);
      if (r) { toast(`Ignoring ${w.title}`); paint(r); }
    });
    $$(".fo-wagain", box).forEach(b => b.onclick = async () => {
      const w = waiting[+b.dataset.wi];
      b.disabled = true; b.textContent = "Looking…";
      const r = await api("/integrations/folio/waiting/retry", { body: { key: w.key } }).catch(() => null);
      if (!r) { b.disabled = false; b.textContent = "Look now"; return; }
      toast(r.imported ? `Found it — ${r.imported} sitting${r.imported === 1 ? "" : "s"} added` : "Still no match — Marquee will keep looking");
      paint(r);
    });
    const pb = $("#fo-pairbtn", box);
    if (pb) pb.onclick = async () => {
      const slot = $("#fo-pair", box);
      slot.innerHTML = `<div class="hint">Getting a code…</div>`;
      const p = await api("/pair/start", { body: {} }).catch(() => null);
      if (!p) { paint(f); return; }
      const until = Date.now() + (p.expires_in || 300) * 1000, known = f.devices.length;
      slot.innerHTML = `<div class="paircode fo-code">
          <div class="pc-digits">${p.code.split("").map(c => `<b>${c}</b>`).join("")}</div>
          <div class="pc-help">Type this into Folio when its setup asks for a <b>Marquee pairing code</b>.
            It works once. <span class="pc-left"></span></div></div>`;
      const tick = setInterval(async () => {
        const left = Math.max(0, Math.round((until - Date.now()) / 1000)), el = $(".pc-left", slot);
        if (!el || !slot.isConnected) { clearInterval(tick); return; }
        if (!left) { clearInterval(tick); paint(f); toast("That code expired — pair again for a new one"); return; }
        el.textContent = `Expires in ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}.`;
        if (left % 4 === 0) {        // the reader shows up the moment Folio registers
          const nf = await api("/integrations/folio").catch(() => null);
          if (nf && nf.devices.length > known && slot.isConnected) {
            clearInterval(tick); paint(nf); onDevicesChanged && onDevicesChanged();
            toast(`${nf.devices[nf.devices.length - 1].name} paired`);
          }
        }
      }, 1000);
    };
  };
  wire();
}

/* ---------- celebrations: you finished a season / a whole series ----------
   Milestones are recorded server-side, so one that happened while the app was closed
   (Plex marking your last episode) still gets its moment the next time you open it. */
let CELE_Q = [], CELE_BUSY = false;
const REDUCED = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

async function checkCelebrations() {
  if (!ME || document.hidden) return;
  try {
    const d = await api("/celebrations?reading=1");
    if (d.celebrations && d.celebrations.length) celebrate(d.celebrations);
  } catch { /* offline — they keep until next time */ }
}
function celebrate(list) {
  const queued = new Set(CELE_Q.map(c => c.id));
  list.forEach(c => { if (!queued.has(c.id)) CELE_Q.push(c); });
  if (!CELE_BUSY) celeNext();
}
function celeNext() {
  const c = CELE_Q.shift();
  if (!c) { CELE_BUSY = false; return; }
  CELE_BUSY = true;
  celeShow(c, () => setTimeout(celeNext, 220));
}
const celeHours = m => m >= 60
  ? `${Math.floor(m / 60)}h${m % 60 ? " " + (m % 60) + "m" : ""}` : `${m || 0}m`;
const celeSpan = d => d == null ? null
  : d <= 1 ? "in a single day" : d < 31 ? `over ${d} days`
  : d < 400 ? `over ${Math.round(d / 30.4)} months` : `over ${(d / 365).toFixed(1)} years`;
const celeOrdinal = n => {
  const s = ["th", "st", "nd", "rd"], v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
};

// what a celebration card says — TV (season / series) or reading (book, manga series,
// the yearly goal). Everything remote is escaped here; celeShow only lays it out.
function celeParts(c) {
  if (c.kind === "goal") {
    const covers = (c.covers || []).slice(0, 5), mid = (covers.length - 1) / 2;
    return {
      cls: "series reading goal", rich: true, kicker: "Reading goal",
      art: covers.length ? `<div class="cele-fan">${covers.map((u, i) =>
        `<img class="cele-poster" src="${POSTER(u)}" alt="" style="--o:${i - mid};--a:${Math.abs(i - mid)}">`).join("")}</div>`
        : `<div class="cele-goalnum">${c.count}</div>`,
      stamp: ["GOAL", "REACHED"],
      title: `${c.count} books in ${c.year}`,
      sub: `You set out to read ${c.goal} this year`,
      stats: [[c.count, c.count === 1 ? "book" : "books"],
              c.pages ? [c.pages.toLocaleString(), "pages"] : null,
              c.count > c.goal ? [`+${c.count - c.goal}`, "past it"] : null],
      nth: "every one of them counted", href: "#/reading/stats", go: "Reading stats",
    };
  }
  if (c.kind === "book" || c.kind === "manga") {
    const book = c.kind === "book", it = c.item || {};
    return {
      cls: `reading ${book ? "" : "series"}`, rich: !book, bg: it.cover,
      kicker: book ? "Book finished" : "Series complete",
      art: `<img class="cele-poster" src="${POSTER(it.cover)}" alt="">`,
      stamp: book ? ["THE", "END"] : ["FINAL", "CHAPTER"],
      title: it.title || "",
      sub: [book ? (it.author ? "by " + esc(it.author) : "") : "The complete series",
            c.days != null ? celeSpan(c.days) : ""].filter(Boolean).join(" · "),
      stats: [c.units ? [c.units.toLocaleString(), c.unit] : null,
              !book && c.volumes ? [c.volumes, c.volumes === 1 ? "volume" : "volumes"] : null,
              c.minutes ? [celeHours(c.minutes), "reading"] : null,     // the span's already in the sub
              c.rating ? [`${c.rating}<small>/10</small>`, "your rating"] : null],
      nth: `your ${celeOrdinal(c.nth_this_year)} ${book ? "book" : "series"} finished in ${c.year}`,
      href: `#/${c.kind}/${it.id}`, go: book ? "See the book" : "See the series",
    };
  }
  const isShow = c.kind === "show";
  return {
    cls: isShow ? "series" : "", rich: isShow, bg: c.show.backdrop,
    kicker: isShow ? "That’s a wrap" : "Season complete",
    art: `<img class="cele-poster" src="${POSTER(c.show.poster)}" alt="">`,
    stamp: [isShow ? "SERIES" : "SEASON", "COMPLETE"],
    title: c.show.title || "",
    sub: `${isShow ? "The complete series" : esc(c.season_name || "")}${c.days != null ? ` · ${celeSpan(c.days)}` : ""}`,
    stats: [[c.episodes, c.episodes === 1 ? "episode" : "episodes"], [celeHours(c.minutes), "watched"],
            isShow ? [c.seasons, c.seasons === 1 ? "season" : "seasons"] : null],
    nth: `your ${celeOrdinal(c.nth_this_year)} ${isShow ? "series" : "season"} finished in ${c.year}`,
    href: `#/show/${c.show.id}`, go: "See the show",
  };
}

function celeShow(c, done) {
  const P = celeParts(c);
  const wrap = document.createElement("div");
  wrap.className = `cele ${P.cls}`;
  wrap.innerHTML = `
    ${P.bg ? `<div class="cele-bg" style="background-image:url('${esc(P.bg)}')"></div>` : ""}
    <div class="cele-rays"></div>
    <div class="cele-card">
      <div class="cele-bulbs">${Array.from({ length: 26 }, (_, i) =>
        `<i style="--i:${i}"></i>`).join("")}</div>
      <div class="cele-kicker">${P.kicker}</div>
      <div class="cele-art">
        ${P.art}
        <div class="cele-stamp"><b>${P.stamp[0]}</b><span>${P.stamp[1]}</span></div>
      </div>
      <h2 class="cele-title">${(() => {   // letters drop in one by one; words never split
        let n = 0;
        return P.title.split(" ").map(w => `<i class="w">${[...w].map(ch =>
          `<span style="--i:${n++}">${esc(ch)}</span>`).join("")}</i>${(n++, "")}`).join(" ");
      })()}</h2>
      <div class="cele-sub">${P.sub}</div>
      <div class="cele-stats">${P.stats.filter(Boolean).map(([v, l]) =>
        `<span><b>${v}</b>${l}</span>`).join("")}</div>
      <div class="cele-nth">${P.nth}</div>
      <div class="cele-acts">
        <button class="btn pri" data-a="ok">Nice</button>
        <a class="btn" href="${P.href}" data-a="go">${P.go}</a>
      </div>
      <div class="cele-timer"></div>
    </div>
    <canvas class="cele-confetti"></canvas>`;
  document.body.appendChild(wrap);
  document.body.style.overflow = "hidden";

  const stopConfetti = REDUCED() ? () => {} : celeConfetti($(".cele-confetti", wrap), P.rich);
  if (!REDUCED()) {
    setTimeout(() => { hapticTick(); wrap.classList.add("stamped"); }, 620);
    setTimeout(hapticTick, 760);
  }
  requestAnimationFrame(() => wrap.classList.add("in"));

  let closed = false;
  const close = () => {
    if (closed) return;
    closed = true;
    clearTimeout(autoT);
    stopConfetti();
    wrap.classList.remove("in");
    wrap.classList.add("out");
    document.body.style.overflow = "";
    setTimeout(() => wrap.remove(), 420);
    api("/celebrations/seen", { body: { ids: [c.id] } }).catch(() => {});
    done();
  };
  const autoT = setTimeout(close, REDUCED() ? 4200 : 9000);
  wrap.onclick = e => {
    if (e.target.closest('[data-a="go"]')) { close(); return; }   // let the link through
    close();
  };
}

/* Canvas confetti — foil rectangles + discs, gravity, flutter. Two bursts, then it
   rains out. Returns a stop() that cancels the loop and frees the canvas. */
function celeConfetti(cv, rich) {
  const ctx = cv.getContext("2d");
  const dpr = Math.min(devicePixelRatio || 1, 2);
  let w, h;
  const size = () => {
    w = cv.clientWidth; h = cv.clientHeight;
    cv.width = w * dpr; cv.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  size();
  addEventListener("resize", size);
  const GOLD = ["#f0b544", "#ffd98a", "#c08118", "#f2ecdf"];
  const POP = rich ? ["#b0404f", "#8f7fe8", "#3987e5", "#22a85a"] : ["#b0404f", "#8f7fe8"];
  const bits = [];
  const spawn = (n, x, y, spread, power) => {
    for (let i = 0; i < n; i++) {
      const a = -Math.PI / 2 + (Math.random() - .5) * spread;
      const v = power * (.55 + Math.random() * .75);
      bits.push({
        x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v,
        w: 5 + Math.random() * 7, h: 9 + Math.random() * 12,
        rot: Math.random() * Math.PI, vr: (Math.random() - .5) * .34,
        col: (arr => arr[Math.floor(Math.random() * arr.length)])(
          Math.random() < (rich ? .34 : .22) ? POP : GOLD),
        disc: Math.random() < .22, life: 0,
      });
    }
  };
  spawn(70, w * .5, h * .52, 2.4, 15);                       // centre burst
  setTimeout(() => { spawn(46, 0, h, 1.1, 21); spawn(46, w, h, 1.1, 21); }, 260);   // cannons
  setTimeout(() => spawn(40, w * .5, -20, 3.1, 3), 1500);    // and then it rains
  const drift = setInterval(() => spawn(9, Math.random() * w, -20, 3.1, 2), 900);
  setTimeout(() => clearInterval(drift), 6000);
  let raf, last = performance.now();
  const tick = now => {
    const dt = Math.min(40, now - last) / 16.7;
    last = now;
    ctx.clearRect(0, 0, w, h);
    for (let i = bits.length - 1; i >= 0; i--) {
      const b = bits[i];
      b.life += dt;
      b.vy += .34 * dt;                       // gravity
      b.vx += Math.sin((b.life + b.rot) * .12) * .06 * dt;   // flutter
      b.vx *= .995; b.vy *= .992;
      b.x += b.vx * dt; b.y += b.vy * dt; b.rot += b.vr * dt;
      if (b.y > h + 40 || b.x < -60 || b.x > w + 60) { bits.splice(i, 1); continue; }
      ctx.save();
      ctx.translate(b.x, b.y);
      ctx.rotate(b.rot);
      ctx.globalAlpha = Math.max(0, Math.min(1, 1.6 - b.life / 190));
      ctx.fillStyle = b.col;
      const squash = Math.abs(Math.cos(b.life * .11));       // foil catching the light
      if (b.disc) { ctx.beginPath(); ctx.ellipse(0, 0, b.w / 2, b.w / 2 * squash, 0, 0, 7); ctx.fill(); }
      else ctx.fillRect(-b.w / 2, -b.h / 2 * squash, b.w, b.h * squash);
      ctx.restore();
    }
    raf = requestAnimationFrame(tick);
  };
  raf = requestAnimationFrame(tick);
  return () => { cancelAnimationFrame(raf); clearInterval(drift); removeEventListener("resize", size); };
}

/* ---------- boot ---------- */
// if the running JS is older than the server's build, clear caches and hard-reload once —
// permanently ends the "stale PWA didn't pick up new code" problem
async function checkBuild() {
  try {
    const { build } = await (await fetch("/api/build", { cache: "no-store" })).json();
    if (build && build !== BUILD && !sessionStorage.getItem("busted")) {
      sessionStorage.setItem("busted", "1");
      if (window.caches) { const ks = await caches.keys(); await Promise.all(ks.map(k => caches.delete(k))); }
      location.reload();
      return true;
    }
    if (build === BUILD) sessionStorage.removeItem("busted");
  } catch { /* offline — carry on with what we have */ }
  return false;
}
/* everything cached about the signed-in person — a shared iPad must not show the next
   person the last one's list marks, favourites or reading filters */
function resetUserState() {
  Object.keys(CACHE).forEach(k => delete CACHE[k]);
  LISTSET = null; FAVSET = null; _membersCache = null;
  RD_VIEW = { sort: "recent", author: "", series: "", genre: "", origin: "" }; RD_SEARCH = {};
  LIBQ = "";
}
async function boot() {
  if (location.pathname !== "/")    // shared pretty URL (/list/3 …) → hash route
    history.replaceState(null, "", "/#/" + location.pathname.replace(/^\/+/, ""));
  if (await checkBuild()) return;   // stale build → reloading with fresh code
  try { ME = await api("/me"); }
  catch (e) {
    if (e.message === "auth") return;          // api() already put the login form up
    errorScreen(e);
    // nobody is signed in yet, so the router would answer with the login form
    $(".page-head", view).remove(); $("#retry").onclick = boot;
    return;
  }
  topbar.hidden = false; tabbar.hidden = false;
  paintAvatars();
  applyFeatureNav();
  parseHash();
  refreshBell();
  clearInterval(boot._bell); boot._bell = setInterval(refreshBell, 60000);   // one, however many logins
  setTimeout(checkRecapPopup, 1400);   // December: auto-present this year's recap once
  setTimeout(checkCelebrations, 900);  // anything finished while the app was closed
  ensureListSet();
  setTimeout(() => ["/dashboard", "/upcoming", "/movies", "/lists", "/stats"].forEach(p =>
    api(p).then(d => { CACHE[p] = d; }).catch(() => {})), 600);
}
/* Service worker: installable PWA + offline shell. Registered from root ("/sw.js") so its
   scope covers navigations. It's network-first for HTML and SWR for versioned assets, so it
   won't re-create the old stale-cache trap. */
if ("serviceWorker" in navigator)
  addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
// a long-lived PWA never re-runs boot(), so it'd stay on old code until relaunched —
// re-check the build whenever the app returns to the foreground (or from bfcache)
document.addEventListener("visibilitychange", () => {
  if (document.hidden || !ME) return;
  checkBuild();
  checkCelebrations();   // Plex may have finished a season for you while you were away
  const slot = $("#reqslot");                // and a download may have moved on
  if (slot && slot.dataset.req) {
    const [t, id] = slot.dataset.req.split(":");
    mountRequest(slot, t, +id);
  }
});
addEventListener("pageshow", e => { if (e.persisted) checkBuild(); });
boot();
