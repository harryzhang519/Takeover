/* Evra desk: vanilla JS over the local API (web_server.py). */
"use strict";

const $ = (id) => document.getElementById(id);
const state = { status: null, slate: null, tracker: null, busy: false, focus: 0, polling: null,
  lastAction: null, editing: null, draft: "", cards: [], open: new Set() };
const SOURCE_LABEL = { ollama: "Written by Ollama", template: "Desk template", edited: "Edited by you" };
const TIER = {
  FREE: { name: "Free play", card: "free card", cls: "tier-free", other: "PREMIUM" },
  PREMIUM: { name: "Premium", card: "premium card", cls: "tier-premium", other: "FREE" },
};
const RESULTS = [["win", "Win"], ["loss", "Loss"], ["push", "Push"], ["void", "Void"]];
const tierChip = (t) => (TIER[t] ? `<span class="tier ${TIER[t].cls}">${TIER[t].name}</span>` : "");

// ------------------------------------------------------------------ helpers
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => (
  { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const odds = (v) => (v == null ? "n/a" : (v > 0 ? `+${v}` : `${v}`));
const pct = (p, d = 1) => (p == null ? "n/a" : `${(p * 100).toFixed(d)}%`);
const units = (u) => `${Number(u || 0).toFixed(2)}u`;
const signed = (n, d = 2, suffix = "") => (n == null ? "--"
  : `${n > 0 ? "+" : n < 0 ? "-" : ""}${Math.abs(n).toFixed(d)}${suffix}`);
const tone = (n) => (n == null || n === 0 ? "" : n > 0 ? "pos" : "neg");
const edge = (v) => (v.ev_percent == null ? null : Number(v.ev_percent));
// fair (game lines) or model (props) win probability, as a quiet pill under the edge
function fairPill(v) {
  const prob = v.kind === "prop" ? v.model_prob : v.fair_prob;
  return prob == null ? "" : `<span class="pill pill-fair">${v.kind === "prop" ? "Model" : "Fair"} ${pct(prob)}</span>`;
}

function tip(iso) {
  if (!iso) return "Time TBD";
  const d = new Date(iso);
  const mins = Math.round((d - Date.now()) / 60000);
  const clock = d.toLocaleString([], { weekday: "short", hour: "numeric", minute: "2-digit" });
  if (mins <= 0) return `${clock}, started`;
  if (mins < 90) return `${clock}, in ${mins} min`;
  return clock;
}

async function api(path, opts = {}) {
  const init = { method: opts.method || "GET", headers: {} };
  if (init.method !== "GET") {
    init.headers["X-Breeze-Desk"] = "1";
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(opts.body || {});
  }
  const res = await fetch(path, init);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `${res.status} ${res.statusText}`);
  return data;
}

let toastTimer = null;
function toast(msg, bad = false, undoable = false) {
  const t = $("toast");
  $("toast-msg").textContent = msg;
  $("toast-undo").hidden = !undoable;
  t.classList.toggle("bad", bad);
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { t.hidden = true; }, undoable ? 8000 : bad ? 7000 : 3500);
}

// ------------------------------------------------------------------ scoreboard
function renderBoard() {
  const s = state.tracker?.summary;
  const net = $("k-net");
  net.textContent = s ? signed(s.net_units, 2, "u") : "--";
  net.className = s ? tone(s.net_units) : "";
  const roi = $("k-roi");
  roi.textContent = s && s.roi_percent != null ? signed(s.roi_percent, 1, "%") : "--";
  roi.className = s ? tone(s.roi_percent) : "";
  $("k-record").textContent = s ? s.record : "--";
  $("k-winrate").textContent = s && s.win_rate != null ? `${s.win_rate.toFixed(1)}%` : "--";
  $("k-winrate-n").textContent = s ? `${s.picks} settled pick${s.picks === 1 ? "" : "s"}` : "";
  $("k-open").textContent = s ? `${s.open_count} / ${units(s.open_units)}` : "--";
  const mode = state.status?.mode;
  document.querySelectorAll(".mode-btn").forEach((b) =>
    b.setAttribute("aria-pressed", String(b.dataset.mode === mode)));
}

function tickClock() {
  const st = state.status;
  if (!st) return;
  const left = Math.max(0, Math.round((new Date(st.next_run) - Date.now()) / 1000));
  const h = String(Math.floor(left / 3600)).padStart(2, "0");
  const m = String(Math.floor((left % 3600) / 60)).padStart(2, "0");
  const s = String(left % 60).padStart(2, "0");
  $("k-next").textContent = `${h}:${m}:${s}`;
}

function renderTicker() {
  const el = $("ticker");
  const jobs = state.status?.jobs || {};
  const verb = { scan: "9:00 scan", settle: "settlement", daily: "daily 9:00 run" };
  el.className = "ticker";
  if (jobs.current) {
    el.classList.add("run");
    el.textContent = `Running ${verb[jobs.current.kind]} (${jobs.current.mode}) since `
      + `${new Date(jobs.current.started_at).toLocaleTimeString()}. Picks refresh when it finishes.`;
  } else if (jobs.last) {
    const j = jobs.last;
    const tail = (j.steps.at(-1)?.tail || "").split("\n").filter(Boolean).at(-1) || "";
    if (j.status !== "ok") el.classList.add("fail");
    el.textContent = `Last ${verb[j.kind]} (${j.mode}, ${j.trigger}) ${j.status === "ok" ? "finished" : "failed"} `
      + `${new Date(j.finished_at).toLocaleTimeString()}. ${tail}`;
  } else {
    const sched = state.status?.scheduler ? "The 9:00 AM run is scheduled." : "Scheduler is off.";
    el.textContent = `No pipeline runs yet this session. ${sched}`;
  }
  const running = Boolean(jobs.current);
  ["act-scan", "act-settle"].forEach((id) => { $(id).disabled = running || state.busy; });
}

// ------------------------------------------------------------------ slate rows
const maxUnits = (v) => (v.source === "manual" ? state.slate?.manual?.max_units || 10 : 2);

function unitsCell(v) {
  if (v.units_locked) return `<span class="r-units-fixed">${units(v.units)}</span>`;
  return `<label class="sr-only" for="u-${esc(v.pick_id)}">Units for ${esc(v.label)}</label>
    <input class="r-units" id="u-${esc(v.pick_id)}" type="number" inputmode="decimal" min="0.01"
      max="${maxUnits(v)}" step="any"
      value="${Number(v.units).toFixed(2)}" data-units="${Number(v.units).toFixed(2)}">`;
}

function actCell(v) {
  if (v.signed) {
    return `<span class="r-signed">Approved</span>${tierChip(v.tier)}`;
  }
  if (v.started) {
    return `<span class="closed">Approval closed</span>
      <button type="button" class="btn btn-mini btn-decline" data-act="decline">Decline</button>`;
  }
  return `<button type="button" class="btn btn-mini btn-approve" data-act="approve" data-tier="FREE"
      aria-label="Approve ${esc(v.label)} as a free play">Approve</button>
    <button type="button" class="btn btn-mini btn-premium" data-act="approve" data-tier="PREMIUM"
      aria-label="Approve ${esc(v.label)} for premium">Premium</button>
    <button type="button" class="btn btn-mini btn-decline" data-act="decline"
      aria-label="Decline ${esc(v.label)}">Decline</button>`;
}

function details(v) {
  const prop = v.kind === "prop";
  const rows = [["Game", `${esc(v.event || "")} · ${esc(tip(v.commence_time))}`],
    ["Market", `${esc(v.league)} ${esc(v.market_label)}${v.source === "manual" ? " · your own play" : ""}`],
    ["Price", `${odds(v.offered_american)} (${Number(v.offered_decimal || 0).toFixed(2)}) at ${esc(v.bookmaker || "n/a")}`]];
  if (v.source !== "manual") {
    rows.push([prop ? "Model" : "Fair", pct(prop ? v.model_prob : v.fair_prob)]);
    if (!prop && v.model_prob != null) rows.push(["Model", pct(v.model_prob)]);
    if (v.kalshi_mid_prob != null) rows.push(["Kalshi mid", pct(v.kalshi_mid_prob)]);
    if (v.benchmark) rows.push(["Sharp anchor", esc(v.benchmark)]);
    rows.push(["EV", `${signed(edge(v), 2, "%")}`]);
    if (prop && v.projection != null) {
      rows.push(["Projection", `${Number(v.projection).toFixed(1)} (${signed(v.delta, 1)}${v.z != null ? `, z ${Number(v.z).toFixed(2)}` : ""})`]);
    }
  }
  rows.push(["Pick ID", `<code>${esc(v.pick_id)}</code>`]);
  const list = (title, items) => (items && items.length
    ? `<div class="d-block"><h4>${title}</h4><ul>${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : "");
  const rest = v.rest ? Object.entries(v.rest).map(([k, s]) => `${k}: ${s}`) : [];
  const move = v.tier && !v.tier_locked && TIER[v.tier]
    ? `<button type="button" class="btn btn-mini btn-undo" data-act="tier" data-tier="${TIER[v.tier].other}">Move to ${TIER[TIER[v.tier].other].card}</button>` : "";
  const undo = v.undoable ? '<button type="button" class="btn btn-mini btn-undo" data-act="undo">Undo approval</button>' : "";
  return `<div class="r-detail" id="d-${esc(v.pick_id)}">
    <dl class="d-stats">${rows.map(([k, val]) => `<div><dt>${k}</dt><dd>${val}</dd></div>`).join("")}</dl>
    ${list("Desk checks", v.checks)}
    ${v.thesis ? `<div class="d-block"><h4>Value thesis</h4><p>${esc(v.thesis)}</p></div>` : ""}
    ${list("Injuries", v.injuries)}${list("Rest", rest)}
    ${v.signed ? `<div class="d-actions">${tierChip(v.tier)}${move}${undo}
      ${v.tier_locked ? '<span class="closed">Game started: card and approval locked</span>' : ""}</div>` : ""}
    ${v.gradable ? gradeButtons(v) : ""}
    ${backfillControls(v)}
    ${v.post ? postBlock(v) : ""}
  </div>`;
}

// Backfilled manual plays only: the public-site switch and Delete (nothing else can be deleted).
function backfillControls(v) {
  if (!(v.source === "manual" && v.backfilled)) return "";
  const id = esc(v.pick_id);
  const punch = v.punched_at
    ? `Pre-game timestamp ${esc(new Date(v.punched_at).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }))}`
    : "No pre-game timestamp";
  return `<div class="backfill" role="group" aria-label="Backfill ${esc(v.label)}">
    <label class="bf-public"><input type="checkbox" data-public="${id}" ${v.publish_backfill ? "checked" : ""}>
      Include on public site (labeled as Backfilled)</label>
    <button type="button" class="btn btn-mini btn-decline" data-delete="${id}">Delete backfill</button>
    <details class="bf-punch">
      <summary>${punch}${v.proof_url ? " · Discord link" : ""}</summary>
      <form class="bf-punch-form" data-punch="${id}">
        <label>Pre-game timestamp (before ${esc(new Date(v.commence_time).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }))})
          <input type="datetime-local" name="punched_at" value="${esc(localInput(v.punched_at))}"></label>
        <label>Discord message URL
          <input type="url" name="proof_url" maxlength="300" value="${esc(v.proof_url || "")}" placeholder="https://discord.com/channels/…"></label>
        <button type="submit" class="btn btn-mini btn-save">Save</button>
      </form>
    </details>
  </div>`;
}

// Every ledger row: resize the stake. A graded pick keeps its result; its net is redone.
function unitsEditor(v) {
  if (v.units_locked) return "";
  const id = esc(v.pick_id);
  const graded = v.result !== "UNSETTLED";
  return `<details class="bf-punch u-edit">
    <summary>Edit units · ${units(v.units)}</summary>
    <form class="bf-punch-form" data-units-form="${id}" novalidate>
      <label>Units${graded ? " (net is recalculated from the odds)" : ""}
        <input type="number" name="units" inputmode="decimal" min="0.01" max="${maxUnits(v)}" step="any"
          required value="${Number(v.units).toFixed(2)}"></label>
      <button type="submit" class="btn btn-mini btn-save">Save</button>
    </form>
  </details>`;
}

async function saveUnitsForm(form) {
  const id = form.dataset.unitsForm;
  const raw = form.units.value.trim();
  const value = Number(raw);
  if (!raw || !Number.isFinite(value) || value <= 0) {
    toast("Units not changed: enter a number of units greater than 0.", true);
    form.units.focus();
    return;
  }
  try {
    const { pick } = await api(`/api/picks/${encodeURIComponent(id)}/units`, { method: "POST", body: { units: value } });
    toast(pick.result === "UNSETTLED"
      ? `${pick.label} is now ${units(pick.units)}${pick.signed ? ", re-approved on the new stake" : ""}.`
      : `${pick.label} is now ${units(pick.units)}; ${badgeText(pick.result)} nets ${signed(pick.net_units, 2, "u")}.`);
    await refreshAll();
  } catch (e) { toast(`Units not changed: ${e.message}`, true); }
}

// ISO -> the value a datetime-local input wants, in local time
function localInput(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

async function savePunch(form) {
  const id = form.dataset.punch;
  const v = findPick(id);
  const raw = form.punched_at.value;
  const body = { punched_at: raw ? new Date(raw).toISOString() : null, proof_url: form.proof_url.value.trim() || null };
  try {
    await api(`/api/picks/${encodeURIComponent(id)}/punch`, { method: "POST", body });
    toast(raw ? `${v?.label || "Backfill"} now shows its pre-game timestamp.` : `${v?.label || "Backfill"} has no pre-game timestamp; the site shows Backfilled.`);
    await refreshAll();
  } catch (e) { toast(`Not saved: ${e.message}`, true); }
}

async function setPublic(id, publish, box) {
  const v = findPick(id);
  try {
    await api(`/api/picks/${encodeURIComponent(id)}/public`, { method: "POST", body: { publish } });
    toast(`${v?.label || "Backfill"} is ${publish ? "on the public site, labeled Backfilled" : "desk only now"}.`);
    await refreshAll();
  } catch (e) {
    box.checked = !publish;
    toast(`Not changed: ${e.message}`, true);
  }
}

async function deleteBackfill(id) {
  const v = findPick(id);
  if (state.busy || !v) return;
  if (!confirm(`Delete the backfilled ${v.label}? It comes off the ledger, its stats`
    + `${v.publish_backfill ? " and the public site" : ""}. This can't be undone.`)) return;
  state.busy = true;
  try {
    await api(`/api/picks/${encodeURIComponent(id)}/delete`, { method: "POST", body: { confirm: true } });
    state.open.delete(id);
    toast(`Deleted the backfilled ${v.label}.`);
    await refreshAll();
  } catch (e) { toast(`Not deleted: ${e.message}`, true); } finally { state.busy = false; }
}

function gradeButtons(v) {
  return `<div class="grade" role="group" aria-label="Grade ${esc(v.label)}">
    <span class="grade-h">Grade</span>
    ${RESULTS.map(([key, name]) => `<button type="button" class="btn btn-mini g-${key}" data-grade="${key}"
        data-id="${esc(v.pick_id)}" ${key !== "void" && !v.started ? 'disabled title="Only Void before the game starts"' : ""}>${name}</button>`).join("")}
  </div>`;
}

function row(v) {
  const open = state.open.has(v.pick_id);
  const e = edge(v);
  const status = v.signed ? `approved, ${TIER[v.tier]?.card || ""}` : v.started ? "started, approval closed" : "awaiting desk review";
  return `<li class="row${v.signed ? " signed" : ""}${open ? " open" : ""}${v.source === "manual" ? " own-play" : ""}"
      tabindex="0" data-id="${esc(v.pick_id)}" title="${esc(v.pick_id)}" aria-expanded="${open}"
      aria-label="${esc(v.label)}, ${status}">
    <div class="r-main">
      <div class="r-pick">
        <span class="r-tag">${esc(v.league)} ${esc(v.market_label)}${v.backfilled ? ` · Backfilled${v.publish_backfill ? ", public" : ", desk only"}` : ""}</span>
        <span class="r-label">${esc(v.label)}</span>
        ${v.event ? `<span class="r-event">${esc(v.event)} · ${esc(tip(v.commence_time))}</span>` : ""}
        <span class="r-why">${esc(v.reason)}</span>
      </div>
      <div class="r-price"><span class="r-odds">${odds(v.offered_american)}</span><span class="r-book">${esc(v.bookmaker || "")}</span></div>
      <div class="r-edge">${e == null ? '<span class="pill">Own play</span>'
        : `<span class="pill pill-edge ${tone(e)}">${signed(e, 1, "%")} edge</span>`}${fairPill(v)}</div>
      <div class="r-size">${unitsCell(v)}</div>
      <div class="r-act">${actCell(v)}</div>
    </div>
    ${open ? details(v) : ""}
  </li>`;
}

function postBlock(v) {
  const editing = state.editing === v.pick_id;
  const header = v.post.split("\n\n")[0];
  const body = editing
    ? `<pre class="post-text">${esc(header)}</pre>
       <label class="sr-only" for="edit-${esc(v.pick_id)}">Write-up for ${esc(v.label)}</label>
       <textarea class="post-edit" id="edit-${esc(v.pick_id)}" rows="5" maxlength="2000">${esc(state.draft)}</textarea>`
    : `<pre class="post-text">${esc(v.post)}</pre>`;
  const regen = v.source === "manual" ? "" : '<button type="button" class="btn btn-mini" data-post="regen">Regenerate</button>';
  const buttons = editing
    ? `<button type="button" class="btn btn-mini btn-save" data-post="save">Save</button>
       <button type="button" class="btn btn-mini" data-post="cancel">Cancel</button>`
    : `<button type="button" class="btn btn-mini" data-post="edit">${v.writeup ? "Edit" : "Write"}</button>
       ${regen}
       <button type="button" class="btn btn-mini btn-copy" data-post="copy">Copy post</button>`;
  return `<div class="post">
    <div class="post-head"><span>Discord post</span><span class="post-src">${SOURCE_LABEL[v.writeup_source] || ""}</span></div>
    ${body}
    <div class="post-act">${buttons}</div>
  </div>`;
}

function allSlate() {
  return (state.slate?.sports || []).flatMap((sp) => [...sp.games, ...sp.props]);
}
const findPick = (id) => allSlate().find((v) => v.pick_id === id)
  || (state.tracker?.open || []).find((v) => v.pick_id === id)
  || (state.tracker?.settled || []).find((v) => v.pick_id === id) || null;

// Highest edge first; picks without a model edge (manual plays) after them, then by start time.
const byEdge = (a, b) => ((edge(b) ?? -Infinity) - (edge(a) ?? -Infinity))
  || String(a.commence_time).localeCompare(String(b.commence_time));

async function postAction(pickId, what, btn) {
  const v = findPick(pickId);
  if (!v) return;
  if (what === "copy") {
    const ok = await copyText(v.post);
    toast(ok ? `Copied the ${v.label} post.` : "Copy blocked by the browser. Select the post text instead.", !ok);
    return;
  }
  if (what === "edit") {
    state.editing = pickId; state.draft = v.writeup || "";
    renderSlate();
    document.getElementById(`edit-${pickId}`)?.focus();
    return;
  }
  if (what === "cancel") { state.editing = null; renderSlate(); return; }
  const body = what === "regen" ? { regenerate: true } : { text: state.draft };
  btn.disabled = true;
  if (what === "regen") btn.textContent = "Writing...";
  try {
    await api(`/api/picks/${encodeURIComponent(pickId)}/writeup`, { method: "POST", body });
    if (what === "save") state.editing = null;
    toast(what === "save" ? `Saved your write-up for ${v.label}.` : `New write-up for ${v.label}.`);
    await refreshAll();
  } catch (e) {
    toast(`Write-up not ${what === "save" ? "saved" : "regenerated"}: ${e.message}`, true);
    btn.disabled = false;
  }
}

function renderDeclined(list) {
  const box = $("declined");
  box.hidden = !list.length;
  $("declined-n").textContent = list.length;
  $("declined-list").innerHTML = list.map((v) => histItem(v, "DECLINED")).join("");
}

function renderSlate() {
  const sl = state.slate;
  const box = $("sports");
  if (!sl) return;
  const tc = sl.tier_counts || {};
  const cards = sl.signed_count ? ` (free ${tc.FREE || 0}, premium ${tc.PREMIUM || 0})` : "";
  $("slate-note").textContent = sl.queue_count
    ? `Desk review: ${sl.queue_count} awaiting approval, ${sl.signed_count} approved${cards}`
    : `Desk review queue is clear${sl.signed_count ? `, ${sl.signed_count} approved${cards}` : ""}`;
  const stale = $("stale");
  stale.hidden = !sl.stale_open;
  stale.textContent = sl.stale_open
    ? `${sl.stale_open} open pick${sl.stale_open === 1 ? " is" : "s are"} from earlier slates and waiting on final scores. Settle final scores to grade them.`
    : "";
  renderDeclined(sl.declined || []);
  if (!sl.sports.length) {
    box.innerHTML = `<div class="empty"><h2>No actionable picks today</h2>
      <p>Nothing on the ${sl.origin === "MOCK" ? "mock" : "live"} slate cleared the model gate yet.
      Run the 9:00 scan now, let the desk run it at 9:00 AM, or add a manual pick.</p></div>`;
    return;
  }
  const head = `<div class="r-head" aria-hidden="true"><span>Pick</span><span>Price</span><span>Edge · fair</span><span>Units</span><span>Desk review</span></div>`;
  box.innerHTML = sl.sports.map((sp) => {
    const picks = [...sp.games, ...sp.props];
    const queue = picks.filter((v) => !v.signed).sort(byEdge);
    const done = picks.filter((v) => v.signed).sort(byEdge);
    return `<section class="sport" aria-label="${esc(sp.league)}">
      <div class="sport-head"><span class="sport-name">${esc(sp.league)}</span>
        <span class="sport-meta">${sp.queue} to review, ${sp.signed} approved (${units(sp.signed_units)})</span></div>
      ${head}
      ${queue.length ? `<ol class="rows">${queue.map(row).join("")}</ol>` : ""}
      ${done.length ? `<p class="rows-sub">Approved</p><ol class="rows">${done.map(row).join("")}</ol>` : ""}
    </section>`;
  }).join("");
  focusRow(Math.min(state.focus, rows().length - 1), false);
}

const rows = () => Array.from(document.querySelectorAll("#sports .row"));
function focusRow(i, move = true) {
  const all = rows();
  if (!all.length) return;
  state.focus = Math.max(0, Math.min(i, all.length - 1));
  all.forEach((t, k) => t.classList.toggle("focus", k === state.focus));
  if (move) all[state.focus].focus();
}

function toggleRow(id) {
  if (state.open.has(id)) state.open.delete(id); else state.open.add(id);
  const i = rows().findIndex((r) => r.dataset.id === id);
  renderSlate();
  focusRow(i);
}

// ------------------------------------------------------------------ tracker
function splitRow(name, a, cls = "") {
  return `<tr class="${cls}"><th scope="row">${name}</th><td>${a.record}</td>
    <td>${a.win_rate == null ? "--" : a.win_rate.toFixed(1)}</td><td>${a.risked_units.toFixed(2)}</td>
    <td class="${tone(a.net_units)}">${signed(a.net_units)}</td>
    <td class="${tone(a.roi_percent)}">${a.roi_percent == null ? "--" : signed(a.roi_percent, 1, "%")}</td></tr>`;
}
const groupRow = (label) => `<tr class="grp"><th scope="rowgroup" colspan="6">${label}</th></tr>`;

function renderCurve(points) {
  const el = $("curve");
  if (!points.length) {
    el.innerHTML = `<div class="empty-c">No settled official plays yet. The curve starts at the first graded pick.</div>`;
    return;
  }
  const ys = [0, ...points.map((p) => p.net)];
  const lo = Math.min(...ys), hi = Math.max(...ys);
  const span = hi - lo || 1;
  const w = 100, h = 40;
  const n = ys.length - 1 || 1;
  const xy = ys.map((y, i) => `${(i / n) * w},${h - ((y - lo) / span) * h}`).join(" ");
  const zeroY = h - ((0 - lo) / span) * h;
  el.innerHTML = `<svg viewBox="0 -2 ${w} ${h + 4}" preserveAspectRatio="none" role="img"
      aria-label="Cumulative units ${signed(ys.at(-1), 2, "u")} over ${points.length} settled plays">
    <line class="zero" x1="0" x2="${w}" y1="${zeroY}" y2="${zeroY}" vector-effect="non-scaling-stroke"/>
    <polyline class="line" points="${xy}"/></svg>`;
}

const badgeText = (r) => (r === "CANCELLED" ? "VOID" : r);
function badge(result) {
  const map = { WIN: ["WIN", "b-win"], LOSS: ["LOSS", "b-loss"], PUSH: ["PUSH", "b-void"],
    CANCELLED: ["VOID", "b-void"], UNSETTLED: ["OPEN", "b-open"], DECLINED: ["PASS", "b-declined"] };
  const [txt, cls] = map[result] || [result, "b-open"];
  return `<span class="badge ${cls}">${txt}</span>`;
}

function histItem(v, badgeKey = v.result) {
  const when = v.settled_at || v.commence_time;
  const undo = v.undoable
    ? `<button type="button" class="btn btn-undo" data-act="undo" data-id="${esc(v.pick_id)}"
         aria-label="Undo ${esc(v.label)}">Undo</button>` : "";
  const net = (v.result === "UNSETTLED" ? `<span>${units(v.units)}</span>`
    : `<span class="${tone(v.net_units)}">${signed(v.net_units, 2, "u")}</span>`) + undo;
  const own = (v.source === "manual" ? ` <span class="own">${v.bet_type === "parlay" ? "Parlay" : "Manual"}</span>` : "")
    + (v.backfilled ? ` <span class="own" title="${v.publish_backfill ? "On the public site, labeled Backfilled" : "Desk only"}">Backfilled${v.publish_backfill ? "" : " · private"}</span>` : "");
  return `<li title="${esc(v.pick_id)}">${badge(badgeKey)}
    <div><div class="h-label">${esc(v.label)}</div>
      <div class="h-meta">${tierChip(v.tier)}${own} ${v.league} ${odds(v.offered_american)} ${units(v.units)} ${when ? new Date(when).toLocaleDateString([], { month: "short", day: "numeric" }) : ""}</div>
      ${v.gradable && badgeKey === "UNSETTLED" ? gradeButtons(v) : ""}${unitsEditor(v)}${backfillControls(v)}</div>
    <div class="h-net">${net}</div></li>`;
}

function renderTracker() {
  const tr = state.tracker;
  if (!tr) return;
  const leagues = Object.keys(tr.by_league);
  $("split-body").innerHTML = splitRow("All official", tr.summary, "all")
    + groupRow("Card") + splitRow("Free plays", tr.by_tier.FREE) + splitRow("Premium", tr.by_tier.PREMIUM)
    + groupRow("Source") + splitRow("AI desk", tr.by_source.pipeline) + splitRow("Manual", tr.by_source.manual)
    + groupRow("Bet type") + splitRow("Straight", tr.by_bet_type.straight) + splitRow("Parlay", tr.by_bet_type.parlay)
    + groupRow("Sport") + leagues.map((lg) => splitRow(esc(lg), tr.by_league[lg])).join("")
    + groupRow("Market") + splitRow("Game lines", tr.by_kind.game) + splitRow("Player props", tr.by_kind.prop);
  renderCurve(tr.curve);
  $("open-list").innerHTML = tr.open.length ? tr.open.map((v) => histItem(v)).join("")
    : `<li><span class="none">No open official plays. Approved picks land here.</span></li>`;
  $("settled-list").innerHTML = tr.settled.length ? tr.settled.slice(0, 60).map((v) => histItem(v)).join("")
    : `<li><span class="none">Nothing graded yet. Settle final scores after games end.</span></li>`;
}

async function loadDrop() {
  const d = await api("/api/discord-drop");
  state.cards = d.cards;
  $("cards").innerHTML = d.cards.map((c) => `<section class="card-box" aria-label="${esc(c.label)} card">
      <div class="card-head">${tierChip(c.tier)}
        <span class="card-path">${esc(c.path.split(/[\\/]/).slice(-2).join("/"))}</span>
        <button type="button" class="btn btn-mini btn-copy" data-card="${c.tier}">Copy</button></div>
      <pre class="drop">${esc(c.markdown)}</pre></section>`).join("");
  return d;
}

async function copyCard(tier) {
  try {
    const d = await loadDrop();
    const card = d.cards.find((c) => c.tier === tier);
    const ok = await copyText(card.markdown);
    toast(ok ? `${TIER[tier].name} card copied. Approved picks only.`
      : "Copy blocked by the browser. Select the card text in the ledger.", !ok);
  } catch (e) { toast(e.message, true); }
}

// ------------------------------------------------------------------ loading
async function refreshAll() {
  const [status, slate, tracker] = await Promise.all([
    api("/api/status"), api("/api/slate"), api("/api/tracker")]);
  Object.assign(state, { status, slate, tracker });
  renderBoard(); tickClock(); renderTicker(); renderSlate(); renderTracker();
  loadDrop().catch(() => {});
}

async function pollStatus() {
  const wasRunning = Boolean(state.status?.jobs?.current);
  state.status = await api("/api/status");
  renderTicker(); tickClock();
  const running = Boolean(state.status.jobs.current);
  if (wasRunning && !running) {
    const j = state.status.jobs.last;
    toast(j.status === "ok" ? `${j.kind === "settle" ? "Settlement" : "Scan"} finished. Desk refreshed.`
      : `${j.kind === "settle" ? "Settlement" : "Scan"} failed. See the ticker for the last line.`, j.status !== "ok");
    await refreshAll();
  }
  clearTimeout(state.polling);
  state.polling = setTimeout(() => pollStatus().catch(() => {}), running ? 2000 : 15000);
}

// ------------------------------------------------------------------ actions
async function act(pickId, action, tier) {
  if (state.busy) return;
  state.busy = true;
  try {
    const { pick } = await api(`/api/picks/${encodeURIComponent(pickId)}/${action}`,
      { method: "POST", body: tier ? { tier } : {} });
    if (action === "undo") {
      if (state.lastAction?.pickId === pickId) state.lastAction = null;
      toast(`Back in the queue: ${pick.label}`);
    } else if (action === "tier") {
      toast(`${pick.label} moved to the ${TIER[pick.tier].card}.`);
    } else if (action === "approve") {
      state.lastAction = { pickId, label: pick.label };
      toast(`Approved ${pick.label}, ${units(pick.units)}, ${TIER[pick.tier].card}`, false, true);
    } else {
      state.lastAction = { pickId, label: pick.label };
      toast(`Declined ${pick.label}`, false, true);
    }
    await refreshAll();
  } catch (e) {
    const verb = { approve: "approved", decline: "declined", undo: "undone", tier: "moved" }[action];
    toast(`Not ${verb}: ${e.message}`, true);
  } finally {
    state.busy = false;
  }
}

async function saveUnits(input) {
  const id = input.closest(".row").dataset.id;
  const before = input.dataset.units;
  const value = Number(input.value);
  if (!input.value || Number(before) === value) { input.value = before; return; }
  try {
    const { pick } = await api(`/api/picks/${encodeURIComponent(id)}/units`,
      { method: "POST", body: { units: value } });
    toast(`${pick.label} is now ${units(pick.units)}${pick.signed ? ", re-approved on the new stake" : ""}.`);
    await refreshAll();
  } catch (e) {
    input.value = before;
    toast(`Units not changed: ${e.message}`, true);
  }
}

async function gradePick(id, result) {
  const v = findPick(id);
  if (state.busy || !v) return;
  if (!confirm(`Grade ${v.label} as ${result.toUpperCase()}? A graded pick is part of the record.`)) return;
  state.busy = true;
  try {
    const { pick } = await api(`/api/picks/${encodeURIComponent(id)}/grade`, { method: "POST", body: { result } });
    toast(`${pick.label} graded ${result.toUpperCase()}: ${signed(pick.net_units, 2, "u")}.`);
    state.open.delete(id);
    await refreshAll();
  } catch (e) { toast(`Not graded: ${e.message}`, true); } finally { state.busy = false; }
}

function undoLast() {
  const last = state.lastAction;
  if (!last) { toast("Nothing to undo yet."); return; }
  $("toast").hidden = true;
  act(last.pickId, "undo");
}

async function startJob(kind) {
  try {
    await api(`/api/${kind}`, { method: "POST" });
    toast(kind === "scan" ? "9:00 scan started. Picks refresh when it finishes." : "Settlement started.");
    await pollStatus();
  } catch (e) {
    toast(e.message, true);
  }
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    const ok = document.execCommand("copy");
    ta.remove();
    return ok;
  }
}

// ------------------------------------------------------------------ manual pick form
function openManual() {
  const dlg = $("manual");
  const m = state.slate?.manual || { sports: ["NBA", "NFL"], max_units: 10 };
  const sel = $("m-sport");
  if (!sel.options.length) sel.innerHTML = m.sports.map((s) => `<option>${esc(s)}</option>`).join("");
  $("m-units").max = m.max_units;
  $("m-error").hidden = true;
  syncBetType();
  syncBackfill();
  dlg.showModal();
  sel.focus();
}

function syncBetType() {
  const parlay = $("manual").querySelector("input[name=bet_type]:checked")?.value === "parlay";
  $("m-pick-l").textContent = parlay ? "Legs" : "Pick";
  $("m-pick").placeholder = parlay ? "Celtics ML + Knicks -3.5 + Over 221.5" : "Celtics -3.5";
  $("m-start-l").textContent = parlay ? "Earliest leg starts" : "Game starts";
}

// A start time already in the past makes it a backfill: grade it now, and choose whether it goes public.
function syncBackfill() {
  const v = $("m-start").value;
  const past = Boolean(v) && new Date(v) <= new Date();
  const box = $("m-back");
  if (!past && !box.hidden) {
    box.querySelector("input[name=result][value='']").checked = true;
    $("m-publish").checked = false;
    box.querySelectorAll(".m-punch input").forEach((i) => { i.value = ""; });
  }
  box.hidden = !past;
  $("m-submit").textContent = past ? "Log backfilled play" : "Log and approve";
}

async function submitManual(e) {
  e.preventDefault();
  const f = $("manual-form");
  const data = Object.fromEntries(new FormData(f).entries());
  const err = $("m-error");
  const start = data.starts_at ? new Date(data.starts_at) : null;
  if (!start || Number.isNaN(start.valueOf())) {
    err.textContent = "Pick the game's start time."; err.hidden = false; return;
  }
  data.starts_at = start.toISOString();
  data.publish = $("m-publish").checked && !$("m-back").hidden;
  if ($("m-back").hidden) { delete data.result; delete data.punched_at; delete data.proof_url; }
  else if (data.punched_at) data.punched_at = new Date(data.punched_at).toISOString();
  const btn = $("m-submit");
  btn.disabled = true;
  try {
    const { pick } = await api("/api/picks/manual", { method: "POST", body: data });
    $("manual").close();
    f.reset();
    syncBackfill();
    toast(pick.backfilled
      ? `Backfilled ${pick.label}, ${units(pick.units)}${pick.result !== "UNSETTLED" ? `, graded ${badgeText(pick.result)}` : ""}; ${pick.publish_backfill ? "on the public site as Backfilled" : "desk only"}.`
      : `Logged and approved ${pick.label}, ${units(pick.units)}, ${TIER[pick.tier].card}.`);
    await refreshAll();
  } catch (ex) {
    err.textContent = ex.message; err.hidden = false;
  } finally { btn.disabled = false; }
}

function wire() {
  const sports = $("sports");
  sports.addEventListener("click", (e) => {
    const g = e.target.closest("button[data-grade]");
    if (g) { gradePick(g.dataset.id, g.dataset.grade); return; }
    const del = e.target.closest("button[data-delete]");
    if (del) { deleteBackfill(del.dataset.delete); return; }
    const pb = e.target.closest("button[data-post]");
    if (pb) { postAction(pb.closest(".row").dataset.id, pb.dataset.post, pb); return; }
    const btn = e.target.closest("button[data-act]");
    const r = e.target.closest(".row");
    if (!r) return;
    state.focus = rows().indexOf(r);
    if (btn) { act(r.dataset.id, btn.dataset.act, btn.dataset.tier); return; }
    // a click on the row itself (not a control or the open details) expands it
    if (e.target.closest("input, textarea, a, button, .r-detail")) return;
    toggleRow(r.dataset.id);
  });
  sports.addEventListener("change", (e) => {
    if (e.target.classList.contains("r-units")) saveUnits(e.target);
    if (e.target.dataset.public) setPublic(e.target.dataset.public, e.target.checked, e.target);
  });
  sports.addEventListener("input", (e) => {
    if (e.target.classList.contains("post-edit")) state.draft = e.target.value;
  });
  sports.addEventListener("keydown", (e) => {
    if (e.target.classList.contains("r-units")) {
      if (e.key === "Enter") { e.preventDefault(); e.target.blur(); }
      if (e.key === "Escape") { e.target.value = e.target.dataset.units; e.target.closest(".row").focus(); }
      return;
    }
    if (!e.target.classList.contains("post-edit")) return;
    const r = e.target.closest(".row");
    if (e.key === "Escape") { e.preventDefault(); postAction(r.dataset.id, "cancel"); }
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      e.preventDefault();
      postAction(r.dataset.id, "save", r.querySelector("[data-post=save]"));
    }
  });
  sports.addEventListener("focusin", (e) => {
    const r = e.target.closest(".row");
    if (r) focusRow(rows().indexOf(r), false);
  });
  for (const id of ["sports", "open-list", "declined-list", "settled-list"]) {
    $(id).addEventListener("submit", (e) => {
      if (e.target.dataset.punch) { e.preventDefault(); savePunch(e.target); }
      if (e.target.dataset.unitsForm) { e.preventDefault(); saveUnitsForm(e.target); }
    });
  }
  for (const id of ["open-list", "declined-list", "settled-list"]) {
    $(id).addEventListener("change", (e) => {
      if (e.target.dataset.public) setPublic(e.target.dataset.public, e.target.checked, e.target);
    });
    $(id).addEventListener("click", (e) => {
      const del = e.target.closest("button[data-delete]");
      if (del) { deleteBackfill(del.dataset.delete); return; }
      const g = e.target.closest("button[data-grade]");
      if (g) { gradePick(g.dataset.id, g.dataset.grade); return; }
      const btn = e.target.closest("button[data-act='undo']");
      if (btn) act(btn.dataset.id, "undo");
    });
  }
  $("toast-undo").addEventListener("click", undoLast);
  $("act-scan").addEventListener("click", () => startJob("scan"));
  $("act-settle").addEventListener("click", () => startJob("settle"));
  $("act-manual").addEventListener("click", openManual);
  $("manual-form").addEventListener("submit", submitManual);
  $("manual-form").addEventListener("change", (e) => { if (e.target.name === "bet_type") syncBetType(); });
  $("m-start").addEventListener("input", syncBackfill);
  $("m-close").addEventListener("click", () => $("manual").close());
  $("act-approve-all").addEventListener("click", async () => {
    if (state.busy) return;
    state.busy = true;
    try {
      const r = await api("/api/picks/approve-all", { method: "POST" });
      toast(`Approved ${r.approved.length} qualified pick${r.approved.length === 1 ? "" : "s"}`
        + (r.skipped.length ? `; ${r.skipped.length} held back (${r.skipped[0].reason})` : "."));
      await refreshAll();
    } catch (e) { toast(e.message, true); } finally { state.busy = false; }
  });
  $("act-copy-free").addEventListener("click", () => copyCard("FREE"));
  $("act-copy-premium").addEventListener("click", () => copyCard("PREMIUM"));
  $("cards").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-card]");
    if (btn) copyCard(btn.dataset.card);
  });
  document.querySelectorAll(".mode-btn").forEach((b) => b.addEventListener("click", async () => {
    try {
      state.status = await api("/api/settings", { method: "POST", body: { mode: b.dataset.mode } });
      toast(`Desk switched to ${b.dataset.mode} data.`);
      await refreshAll();
    } catch (e) { toast(e.message, true); }
  }));
  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
    if ($("manual").open) return;
    const k = e.key.toLowerCase();
    if (k === "z") { e.preventDefault(); undoLast(); return; }
    if (k === "m") { e.preventDefault(); openManual(); return; }
    const all = rows();
    if (!all.length) return;
    const r = all[state.focus];
    if (k === "j" || k === "arrowdown") { e.preventDefault(); focusRow(state.focus + 1); }
    else if (k === "k" || k === "arrowup") { e.preventDefault(); focusRow(state.focus - 1); }
    else if ((k === "enter" || k === " ") && e.target.classList.contains("row")) {
      e.preventDefault(); toggleRow(r.dataset.id);
    } else if (k === "u") {
      const input = r?.querySelector(".r-units");
      if (input) { e.preventDefault(); input.focus(); input.select(); }
      else if (r) toast("Units are locked: the game has started or the pick is closed.", true);
    } else if (k === "a" || k === "p" || k === "d") {
      if (!r || r.classList.contains("signed")) return;
      if (k === "d") { act(r.dataset.id, "decline"); return; }
      if (findPick(r.dataset.id)?.started) { toast("That game has started. Approval is closed.", true); return; }
      act(r.dataset.id, "approve", k === "p" ? "PREMIUM" : "FREE");
    } else if (k === "t") {
      const v = r && findPick(r.dataset.id);
      if (!v?.tier) return;
      if (v.tier_locked) { toast(`${v.label} has started; its card is locked.`, true); return; }
      act(v.pick_id, "tier", TIER[v.tier].other);
    }
  });
}

wire();
refreshAll().then(() => pollStatus()).catch((e) => {
  $("ticker").textContent = `Desk API unreachable: ${e.message}. Is web_server.py running?`;
  $("ticker").className = "ticker fail";
});
setInterval(tickClock, 1000);
