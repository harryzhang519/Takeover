/* Evra public site (evra.ai). Reads data.json (schema v1, docs/public-export.md); writes nothing. */
"use strict";

const CFG = window.EVRA_SITE || {};
const $ = (id) => document.getElementById(id);
const PAGE = 25;                         // settled picks shown before "Show every pick"
const EARLY_SAMPLE = 30;                 // under this many settled picks, say it's early
const SEEN_KEY = "breeze.lastVisit";

const state = { doc: null, filter: "all", showAll: false };

// ------------------------------------------------------------------ formatting
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => (
  { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const sign = (n, d, unit = "") => (n == null ? "—"
  : `${n > 0 ? "+" : n < 0 ? "−" : ""}${Math.abs(n).toFixed(d)}${unit}`);
const odds = (a) => (a > 0 ? `+${a}` : `−${Math.abs(a)}`);
const units = (u) => `${Number(u).toFixed(2)}u`;
const tone = (n) => (n == null || n === 0 ? "" : n > 0 ? "up" : "down");

const fmt = (opts) => new Intl.DateTimeFormat(undefined, opts);
const F_TIME = fmt({ hour: "numeric", minute: "2-digit" });
const F_TIME_TZ = fmt({ hour: "numeric", minute: "2-digit", timeZoneName: "short" });
const F_DAY = fmt({ weekday: "short", month: "short", day: "numeric" });
const F_DATE = fmt({ month: "short", day: "numeric" });
const F_STAMP = fmt({ month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });

const dayKey = (d) => `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`;
function dayLabel(d) {
  const today = new Date();
  const tomorrow = new Date(today.getFullYear(), today.getMonth(), today.getDate() + 1);
  if (dayKey(d) === dayKey(today)) return "Today";
  if (dayKey(d) === dayKey(tomorrow)) return "Tomorrow";
  return F_DAY.format(d);
}
const RESULT = { WIN: "Win", LOSS: "Loss", PUSH: "Push", VOID: "Void" };

// ------------------------------------------------------------------ config
function discordUrl() {
  const url = String(CFG.DISCORD_URL || "");
  return /^https:\/\//.test(url) ? url : "#";
}

function dataUrl() {
  // ?data= swaps the source, for previewing fixture states on a local server only.
  const local = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
  const q = new URLSearchParams(location.search).get("data");
  if (local && q && !q.includes("//") && !/^[a-z]+:/i.test(q)) return q;
  return CFG.DATA_URL || "data.json";
}

function wireConfig() {
  document.querySelectorAll(".js-discord").forEach((a) => {
    a.href = discordUrl();
    a.rel = "noopener";
    a.target = "_blank";
  });
  $("affiliate").textContent = CFG.AFFILIATE_TEXT || "";
  if (/^https:\/\//.test(CFG.SITE_URL || "")) {
    const link = document.createElement("link");
    link.rel = "canonical";
    link.href = `${CFG.SITE_URL}/`;
    document.head.appendChild(link);
  }
}

// ------------------------------------------------------------------ the clock window
function setupDial() {
  const ticks = $("dial-ticks");
  let marks = "";
  for (let i = 0; i < 60; i += 1) {
    const major = i % 5 === 0;
    const a = (i / 60) * Math.PI * 2;
    const r1 = major ? 76 : 82;
    const x1 = 100 + Math.sin(a) * r1, y1 = 100 - Math.cos(a) * r1;
    const x2 = 100 + Math.sin(a) * 88, y2 = 100 - Math.cos(a) * 88;
    marks += `<line class="${major ? "tick-major" : "tick"}" x1="${x1.toFixed(2)}" y1="${y1.toFixed(2)}" x2="${x2.toFixed(2)}" y2="${y2.toFixed(2)}"/>`;
  }
  ticks.innerHTML = marks;
  const tick = () => {
    const now = new Date();
    const m = now.getMinutes() + now.getSeconds() / 60;
    const h = (now.getHours() % 12) + m / 60;
    $("hand-m").setAttribute("transform", `rotate(${m * 6} 100 100)`);
    $("hand-h").setAttribute("transform", `rotate(${h * 30} 100 100)`);
    $("dial-date").textContent = F_DAY.format(now).toUpperCase();
  };
  tick();
  setInterval(tick, 20000);
}

function setupFootage() {
  const win = $("window");
  const video = $("footage");
  const toggle = $("footage-toggle");
  const narrow = window.matchMedia("(max-width: 700px)").matches;
  const portrait = narrow && CFG.VIDEO_PORTRAIT ? CFG.VIDEO_PORTRAIT : "";
  const src = portrait || CFG.VIDEO_LANDSCAPE || "";
  if (!src) return;                                   // no footage: the clock stays
  const fail = () => {
    video.hidden = true;
    toggle.hidden = true;
    video.removeAttribute("src");
    win.classList.remove("has-video", "is-portrait");
  };
  video.addEventListener("error", fail);
  video.addEventListener("loadeddata", () => {
    video.hidden = false;
    toggle.hidden = false;
    win.classList.add("has-video");
    win.classList.toggle("is-portrait", Boolean(portrait));
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!still) video.play().catch(() => { toggle.textContent = "Play"; });
    else toggle.textContent = "Play";
  }, { once: true });
  if (CFG.VIDEO_POSTER) video.poster = CFG.VIDEO_POSTER;
  video.setAttribute("aria-label", "The Evra office: AI agents at work on the desk");
  video.src = src;
  toggle.addEventListener("click", () => {
    if (video.paused) { video.play(); toggle.textContent = "Pause"; }
    else { video.pause(); toggle.textContent = "Play"; }
  });
}

// The overview video opens in a modal dialog and plays; closing it (✕, a click on the backdrop or
// Escape) pauses it and rewinds it. Without dialog support the card stays a link to the file.
function setupWatch() {
  const trigger = $("watch");
  const dialog = $("watch-dialog");
  const video = $("watch-video");
  if (!trigger || !dialog || typeof dialog.showModal !== "function") return;
  trigger.setAttribute("role", "button");
  trigger.setAttribute("aria-controls", "watch-dialog");
  trigger.addEventListener("click", (e) => {
    e.preventDefault();
    if (dialog.open) return;
    dialog.showModal();
    video.play().catch(() => { /* blocked or not loaded yet: the controls are there */ });
  });
  $("watch-close").addEventListener("click", () => dialog.close());
  // the dialog box fills the dialog, so a click whose target is the dialog itself hit the backdrop
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
  dialog.addEventListener("close", () => {
    video.pause();
    video.currentTime = 0;
  });
  video.addEventListener("error", () => { $("watch-error").hidden = false; });
}

// ------------------------------------------------------------------ free plays
function lastVisit() {
  try { return Number(localStorage.getItem(SEEN_KEY)) || 0; } catch { return 0; }
}
function markVisit() {
  try { localStorage.setItem(SEEN_KEY, String(Date.now())); } catch { /* private mode */ }
}

function card(p, fresh) {
  const posted = new Date(p.posted_at);
  const start = new Date(p.starts_at);
  const started = start <= new Date();
  const writeup = p.writeup ? `<p class="writeup">${esc(p.writeup)}</p>` : "";
  return `<li class="card${fresh ? " fresh" : ""}">
    <article aria-label="${esc(p.pick)}, ${esc(p.league)} free play">
      <div class="card-print"><span>Free play</span><span>No. ${esc(p.id.slice(-6).toUpperCase())}</span></div>
      <p class="punch"><span class="punch-key">Dispatched</span>
        <time datetime="${esc(p.posted_at)}"><span class="punch-time">${esc(F_TIME.format(posted))}</span>
        <span class="punch-date">${esc(F_DATE.format(posted))}</span></time></p>
      <h3 class="pick">${esc(p.pick)}</h3>
      <p class="pick-meta">${[p.league, p.market, p.event].filter(Boolean).map(esc).join(" · ")}</p>
      <dl class="grid">
        <div><dt>Odds</dt><dd><span class="big">${odds(p.odds_american)}</span><span class="small">${p.odds_decimal.toFixed(2)}</span></dd></div>
        <div><dt>Book</dt><dd><span class="big book">${esc(p.book || "—")}</span></dd></div>
        <div><dt>Units</dt><dd><span class="big">${units(p.units)}</span></dd></div>
      </dl>
      <p class="game"><span class="game-key">Game</span>
        <time datetime="${esc(p.starts_at)}">${esc(dayLabel(start))}, ${esc(F_TIME_TZ.format(start))}</time>${started ? '<span class="live">Started</span>' : ""}</p>
      ${writeup}
      <a class="tab js-discord" href="${esc(discordUrl())}" target="_blank" rel="noopener">Get free plays in the Discord</a>
    </article>
  </li>`;
}

function renderPlays(doc) {
  const list = $("cards");
  const plays = [...doc.free_card.plays].sort((a, b) => a.starts_at.localeCompare(b.starts_at));
  list.removeAttribute("aria-busy");
  if (!plays.length) {
    list.innerHTML = `<li class="card card-empty"><article>
      <div class="card-print"><span>Free play</span><span>No. —</span></div>
      <p class="punch punch-blank"><span class="punch-key">Dispatched</span><span class="punch-time">--:--</span></p>
      <h3 class="pick">No free play dispatched yet.</h3>
      <p class="empty-copy">Free plays go out before game time. Join the Discord to get the next one the moment desk review approves it.</p>
      <a class="tab js-discord" href="${esc(discordUrl())}" target="_blank" rel="noopener">Get free plays in the Discord</a>
    </article></li>`;
    $("plays-note").textContent = "Game times are in your time zone.";
    return;
  }
  const seen = lastVisit();
  const newest = plays.reduce((a, b) => (a.posted_at > b.posted_at ? a : b));
  list.innerHTML = plays.map((p) => card(p, seen
    ? Date.parse(p.posted_at) > seen : p === newest)).join("");
  $("plays-note").textContent = `${plays.length} dispatched. Game times are in your time zone.`;
}

// ------------------------------------------------------------------ the record
function totalCell(label, value, extra = "", cls = "") {
  return `<div class="total ${cls}"><dt>${label}</dt><dd>${value}${extra}</dd></div>`;
}

function renderTotals(doc) {
  const s = doc.record.overall;
  const box = $("totals");
  box.removeAttribute("aria-busy");
  if (!s.picks) {
    box.innerHTML = `<div class="totals-empty"><p class="pick">No results on the ledger yet.</p>
      <p>The first results go up after the first approved games are final.</p></div>`;
    return;
  }
  const since = doc.record.first_settled_at ? F_DATE.format(new Date(doc.record.first_settled_at)) : "";
  box.innerHTML = `<div class="card-print"><span>Totals</span><span>Since ${esc(since)}</span></div>
    <dl class="totals-lead">
      ${totalCell("Picks", s.picks)}
      ${totalCell("Net units", `<span class="${tone(s.net_units)}">${sign(s.net_units, 2, "u")}</span>`)}
      ${totalCell("Record", s.record, `<small>W-L-V</small>`)}
    </dl>
    <dl class="totals-second">
      ${totalCell("ROI", s.roi_percent == null ? "—" : sign(s.roi_percent, 1, "%"))}
      ${totalCell("Win rate", s.win_rate == null ? "—" : `${s.win_rate.toFixed(1)}%`)}
      ${totalCell("Units risked", s.risked_units.toFixed(2))}
    </dl>
    ${s.picks < EARLY_SAMPLE ? `<p class="early">Early sample: ${s.picks} settled pick${s.picks === 1 ? "" : "s"}. A record means more as it grows, so it's all here, from the first one.</p>` : ""}`;
}

function renderTiers(doc) {
  const tier = (name, cls, s) => `<div class="tier ${cls}">
      <p class="tier-name">${name}</p>
      <p class="tier-rec">${s.record}</p>
      <p class="tier-line"><span class="${tone(s.net_units)}">${sign(s.net_units, 2, "u")}</span> · ${s.picks} pick${s.picks === 1 ? "" : "s"}</p>
    </div>`;
  $("tiers").innerHTML = doc.record.overall.picks
    ? tier("Free plays", "tier-free", doc.record.free) + tier("Premium", "tier-premium", doc.record.premium)
    : "";
  $("premium-record").textContent = doc.record.premium.picks
    ? `${doc.record.premium.record} (${sign(doc.record.premium.net_units, 2, "u")}), on the ledger`
    : "On the ledger from its first result";
}

// opens-elsewhere indicator for a punch time that links to its Discord post
const LINK_ICON = '<svg viewBox="0 0 12 12" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" '
  + 'stroke-linecap="round" stroke-linejoin="round"><path d="M5 2.5H2.5v7h7V7M7 2.5h2.5V5M9.5 2.5 5.5 6.5"/></svg>';
const PROOF = /^https:\/\/(ptb\.|canary\.)?discord(app)?\.com\/channels\//;

// The pre-game timestamp cell. A backfill shows the pre-game time of its original Discord post
// (linked to that post when there's a link), or BACKFILLED when no pre-game time exists.
function punchCell(p) {
  if (!p.posted_at) {
    return '<span class="bf" title="Logged after the game started, with no pre-game time">Backfilled</span>';
  }
  const stamp = `<time datetime="${esc(p.posted_at)}">${esc(F_STAMP.format(new Date(p.posted_at)))}</time>`;
  const note = p.backfilled ? "Posted in Discord before the game; added to the record later" : "";
  const body = p.backfilled && p.proof_url && PROOF.test(p.proof_url)
    ? `<a class="proof" href="${esc(p.proof_url)}" target="_blank" rel="noopener noreferrer"
         title="${note}. Open the original Discord post.">${stamp}${LINK_ICON}</a>`
    : p.backfilled ? `<span title="${note}">${stamp}</span>` : stamp;
  return `<span class="lbl">Pre-game </span>${body}`;
}

function row(p) {
  const res = RESULT[p.result] || p.result;
  return `<tr class="r-${p.result.toLowerCase()} t-${p.tier}">
    <td class="c-res"><span class="stamp">${res}</span></td>
    <td class="c-pick"><span class="r-pick">${esc(p.pick)}</span><span class="r-event">${esc(p.league)} · ${esc(p.market)} · ${esc(p.book || "")}</span></td>
    <td class="c-tier"><span class="chip chip-${p.tier}">${p.tier === "premium" ? "Premium" : "Free"}</span></td>
    <td class="num c-odds">${odds(p.odds_american)}</td>
    <td class="num c-units">${units(p.units)}</td>
    <td class="num c-net ${tone(p.net_units)}">${sign(p.net_units, 2, "u")}</td>
    <td class="c-in">${punchCell(p)}</td>
    <td class="c-game"><span class="lbl">Game </span><time datetime="${esc(p.starts_at)}">${esc(F_STAMP.format(new Date(p.starts_at)))}</time></td>
  </tr>`;
}

function renderLedger(doc) {
  // by game start, newest first (the export already orders it; older exports did not)
  const all = doc.settled.filter((p) => state.filter === "all" || p.tier === state.filter)
    .sort((a, b) => b.starts_at.localeCompare(a.starts_at));
  const shown = state.showAll ? all : all.slice(0, PAGE);
  const body = $("ledger-body");
  body.innerHTML = shown.length ? shown.map(row).join("")
    : `<tr class="r-none"><td colspan="9">${doc.settled.length
      ? "No settled picks on this card yet." : "Nothing settled yet. Results go up as games finish."}</td></tr>`;
  const label = { all: "settled picks", free: "settled free plays", premium: "settled premium picks" }[state.filter];
  $("rack-count").textContent = all.length > shown.length
    ? `Showing the latest ${shown.length} of ${all.length} ${label}.`
    : `${all.length} ${label}.`;
  document.querySelector(".rack-tools").hidden = !doc.settled.length;
  const more = $("more");
  more.hidden = all.length <= shown.length;
  more.textContent = `Show all ${all.length}`;
}

// ------------------------------------------------------------------ load
function renderAll(doc) {
  renderPlays(doc);
  renderTotals(doc);
  renderTiers(doc);
  renderLedger(doc);
  $("updated").textContent = `Record updated ${F_STAMP.format(new Date(doc.generated_at))}.`;
  markVisit();
}

function renderError() {
  const retry = '<button type="button" class="btn-retry" id="retry">Try again</button>';
  $("cards").removeAttribute("aria-busy");
  $("cards").innerHTML = `<li class="card card-empty"><article>
    <h3 class="pick">The ledger didn't load.</h3>
    <p class="empty-copy">Rather than show old numbers, the page shows none. Check your connection and try again.</p>${retry}
  </article></li>`;
  $("totals").removeAttribute("aria-busy");
  $("totals").innerHTML = '<div class="totals-empty"><p>The record is unavailable right now.</p></div>';
  $("ledger-body").innerHTML = '<tr class="r-none"><td colspan="9">The record is unavailable right now.</td></tr>';
  $("rack-count").textContent = "";
  document.querySelector(".rack-tools").hidden = true;
  $("more").hidden = true;
  $("retry").addEventListener("click", load);
}

async function load() {
  try {
    const res = await fetch(dataUrl(), { cache: "no-store" });
    if (!res.ok) throw new Error(`${res.status}`);
    const doc = await res.json();
    if (![1, 2, 3, 4, 5].includes(doc.schema_version)) throw new Error("unknown schema");
    state.doc = doc;
    renderAll(doc);
  } catch {
    renderError();
  }
}

function wireFilter() {
  document.querySelectorAll(".filter button").forEach((b) => b.addEventListener("click", () => {
    state.filter = b.dataset.filter;
    state.showAll = false;
    document.querySelectorAll(".filter button").forEach((x) =>
      x.setAttribute("aria-pressed", String(x === b)));
    if (state.doc) renderLedger(state.doc);
  }));
  $("more").addEventListener("click", () => {
    state.showAll = true;
    if (state.doc) renderLedger(state.doc);
  });
}

wireConfig();
setupDial();
setupFootage();
setupWatch();
wireFilter();
load();
