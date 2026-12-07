document.documentElement.classList.add("js");
const $ = (id) => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";
const C = 240, FACE = 206;

const form = $("log"), nightsEl = $("nights"), help = $("nights-help"), buildBtn = $("build");
const dial = $("dial"), svg = $("dial-svg"), caption = $("dial-caption"), results = $("results");
const HELP_TEXT = help.textContent;

function clock(h) {
  if (h == null) return "–";
  const mins = Math.round((((h % 24) + 24) % 24) * 60) % 1440;
  const hh = Math.floor(mins / 60), mm = mins % 60;
  const h12 = hh % 12 === 0 ? 12 : hh % 12;
  return `${h12}:${String(mm).padStart(2, "0")} ${hh < 12 ? "am" : "pm"}`;
}
const hours = (h) => `${Number(h).toFixed(1)}<span class="u">h</span>`;

function el(name, attrs = {}, text) {
  const n = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (text != null) n.textContent = text;
  return n;
}
const pt = (h, r) => {
  const a = (h / 24) * 2 * Math.PI - Math.PI / 2;
  return [C + r * Math.cos(a), C + r * Math.sin(a)];
};
function arc(from, to, r) {
  const span = ((to - from) % 24 + 24) % 24;
  const [x1, y1] = pt(from, r), [x2, y2] = pt(from + span, r);
  return `M${x1.toFixed(1)} ${y1.toFixed(1)} A${r} ${r} 0 ${span > 12 ? 1 : 0} 1 ${x2.toFixed(1)} ${y2.toFixed(1)}`;
}

function drawFace() {
  svg.querySelectorAll(":scope > :not(title)").forEach((n) => n.remove());
  svg.append(el("circle", { class: "face", cx: C, cy: C, r: FACE }));
  for (let h = 0; h < 24; h++) {
    const long = h % 6 === 0;
    const [x1, y1] = pt(h, FACE), [x2, y2] = pt(h, FACE - (long ? 10 : 5));
    svg.append(el("line", { class: "hour", x1, y1, x2, y2 }));
  }
  const labels = { 0: "midnight", 6: "6 am", 12: "noon", 18: "6 pm" };
  for (const [h, t] of Object.entries(labels)) {
    const [x, y] = pt(+h, FACE + 20);
    svg.append(el("text", { class: "hour-label", x, y: y + 4, "text-anchor": "middle" }, t));
  }
  drawNow();
}

function drawEmpty() {
  drawFace();
  scrubWrap.hidden = true;
  dial.dataset.state = "empty";
  caption.textContent = "Log three or more nights to draw your clock.";
}

function drawLoading() {
  drawFace();
  scrubWrap.hidden = true;
  for (let i = 0; i < 5; i++) svg.append(el("circle", { class: "skeleton", cx: C, cy: C, r: 110 + i * 16 }));
  dial.dataset.state = "loading";
  caption.textContent = "Replaying your week through the model…";
}

function drawFull(r) {
  drawFace();
  const n = r.nights.length, inner = 104, outer = 172;
  const step = n > 1 ? (outer - inner) / (n - 1) : 0;
  r.nights.forEach((night, i) => {
    const free = night.day === "fri" || night.day === "sat";
    const p = el("path", { class: `night${free ? " night--free" : ""}`, d: arc(night.bed, night.wake, inner + i * step), pathLength: 1, style: `--i:${i}` });
    p.append(el("title", {}, `${night.day ?? "night"}: ${clock(night.bed)} to ${clock(night.wake)}`));
    svg.append(p);
  });
  if (r.best) svg.append(el("path", { class: "tonight-arc", id: "tonight-arc", d: arc(r.best.asleep, r.alarm, 190), pathLength: 1 }));

  for (const [h, label] of [[r.melatonin_onset, "melatonin starts"], [r.temp_low, "body’s low point"]]) {
    if (h == null) continue;
    const [x1, y1] = pt(h, 96), [x2, y2] = pt(h, FACE + 8);
    const g = el("g", { class: "marker-group" });
    g.append(el("line", { class: "marker", x1, y1, x2, y2 }));
    g.append(el("circle", { class: "marker-dot", cx: x2, cy: y2, r: 3 }));
    const [lx, ly] = pt(h, FACE + 18);
    g.append(el("text", { class: "marker-label", x: lx, y: ly + 5, "text-anchor": lx >= C ? "start" : "end" }, label));
    svg.append(g);
  }
  if (r.best) {
    svg.append(el("text", { class: "center-fig", id: "center-fig", x: C, y: C + 10, "text-anchor": "middle" }));
    svg.append(el("text", { class: "center-label", id: "center-label", x: C, y: C + 40, "text-anchor": "middle" }));
  }
  dial.dataset.state = "full";
  caption.textContent = "Rings are your logged nights, weekends fainter. Lime is tonight’s sleep before your alarm.";
  setupScrub(r);
}

const scrub = $("scrub"), scrubWrap = $("scrub-wrap"), scrubOut = $("scrub-out");
let current = null;

function setupScrub(r) {
  current = r;
  if (!r.best) { scrubWrap.hidden = true; return; }
  scrub.max = r.tonight.length - 1;
  scrub.value = r.tonight.findIndex((t) => t.bed === r.best.bed);
  scrubWrap.hidden = false;
  showBedtime(+scrub.value);
}

function showBedtime(i) {
  const r = current, t = r && r.tonight[i];
  if (!t) return;
  $("tonight-arc")?.setAttribute("d", arc(t.asleep, r.alarm, 190));
  $("center-fig").textContent = clock(t.bed).replace(/\s(am|pm)/, "");
  $("center-label").textContent = `${clock(t.bed).slice(-2)}, ${t.bed === r.best.bed ? "best bedtime" : "in bed"}`;
  scrub.setAttribute("aria-valuetext", clock(t.bed));
  scrubOut.textContent = t.before_window
    ? `That’s before your body’s sleep window opens, around ${clock(r.window_opens)}, so sleep may not come on time.`
    : `Asleep by about ${clock(t.asleep)}. ${t.slept_h.toFixed(1)} hours before your alarm.`;
}
scrub.addEventListener("input", () => showBedtime(+scrub.value));

const DAY_NAMES = { mon: "Mon", tue: "Tue", wed: "Wed", thu: "Thu", fri: "Fri", sat: "Sat", sun: "Sun" };
const unit = (h) => h == null ? "–" : clock(h).replace(/\s(am|pm)/, '<span class="u">$1</span>');

function renderPlan(r) {
  const p = r.plan, n = p.nights;
  $("reset-lead").textContent = `Wake at ${clock(r.alarm)} on school days, get outside in the first hour, dim the lights two hours before bed, and move bedtime from ${clock(r.best ? r.best.bed : n[0].bed)} to ${clock(p.final_bed)}. ` +
    (p.reaches_target ? "Bedtime moves 15 minutes at most a night, and never before your body’s sleep window."
      : `Your ${r.need_h} hours needs bed by ${clock(p.target_bed)}. Moving 15 minutes a night, and never before your body’s sleep window, the week gets to ${clock(p.final_bed)}. Keep stepping after it.`);
  $("c-usual").innerHTML = unit(p.usual.melatonin_onset);
  $("c-plan").innerHTML = unit(p.plan.melatonin_onset);
  $("c-usual-note").textContent = `About ${p.usual.slept_h} hours in bed on school nights, from your log.`;
  $("c-plan-note").textContent = `${hoursEarlier(p.usual.melatonin_onset, p.plan.melatonin_onset)} About ${p.plan.slept_h} hours asleep on school nights, as modelled.`;
  $("reset-evidence").textContent = "The model assumes you follow every step, every day. In real trials with teens, earlier bedtimes plus morning light moved the body clock 0.6 hours earlier in two weeks (Crowley 2022), and a weekend of bright morning light up to 1 hour (Misiunaite 2020). Expect that, and keep going.";
  $("plan-rows").replaceChildren(...n.map((x, k) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${x.day ? DAY_NAMES[x.day] : `Night ${k + 1}`}</td><td>${clock(x.bed)}</td><td>${clock(x.asleep)}</td>` +
      `<td>${clock(x.wake)}</td><td>${clock(x.light_until)}</td>`;
    return tr;
  }));
}

function hoursEarlier(a, b) {
  if (a == null || b == null) return "";
  const d = ((a - b + 12) % 24 + 24) % 24 - 12;
  if (Math.abs(d) < 0.25) return "About the same as now.";
  const h = Math.abs(d).toFixed(1).replace(/\.0$/, "");
  return `${h} hour${h === "1" ? "" : "s"} ${d > 0 ? "earlier" : "later"}.`;
}

function nextDate(day) {
  const d = new Date(); d.setHours(0, 0, 0, 0);
  if (!day) return d;
  const want = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"].indexOf(day);
  while (d.getDay() !== want) d.setDate(d.getDate() + 1);
  return d;
}

function icsFile(p) {
  const pad = (x) => String(x).padStart(2, "0");
  const stamp = (date, h, addDay) => {
    const d = new Date(date); d.setDate(d.getDate() + addDay);
    const m = Math.round(h * 60);
    return `${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}T${pad(Math.floor(m / 60) % 24)}${pad(m % 60)}00`;
  };
  const now = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+Z$/, "");
  const start = nextDate(p.nights[0].day), lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Twin//reset//EN"];
  const ev = (uid, at, mins, title, desc) => lines.push("BEGIN:VEVENT", `UID:${uid}-${now}@twin`, `DTSTAMP:${now}Z`,
    `DTSTART:${at}`, `DURATION:PT${mins}M`, `SUMMARY:${title}`, `DESCRIPTION:${desc}`, "END:VEVENT");
  p.nights.forEach((n, k) => {
    const date = new Date(start); date.setDate(start.getDate() + k);
    ev(`dim${k}`, stamp(date, n.dim, n.dim < 12 ? 1 : 0), 15, "Lights down", "Dim screens and lamps. Twin reset.");
    ev(`bed${k}`, stamp(date, n.bed, n.bed < 12 ? 1 : 0), 15, "In bed", "Twin reset: lights out.");
    ev(`sun${k}`, stamp(date, n.wake, 1), 30, "Get outside light", "Ten minutes outside in the first hour moves your clock earlier.");
  });
  lines.push("END:VCALENDAR");
  return lines.join("\r\n");
}

$("ics").addEventListener("click", () => {
  if (!current) return;
  const a = Object.assign(document.createElement("a"), {
    href: URL.createObjectURL(new Blob([icsFile(current.plan)], { type: "text/calendar" })), download: "twin-reset.ics",
  });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});

const STORE = "twin.log";
function saveLog() {
  try { localStorage.setItem(STORE, JSON.stringify({ text: nightsEl.value, alarm: $("alarm").value, need: $("need").value })); } catch {}
}
function loadLog() {
  try {
    const s = JSON.parse(localStorage.getItem(STORE));
    if (s?.text) { nightsEl.value = s.text; $("alarm").value = s.alarm; $("need").value = s.need; }
  } catch {}
}

function coachText(r) {
  const out = [];
  if (r.best) {
    out.push(r.window_opens == null ? `Bed at <strong>${clock(r.best.bed)}</strong> tonight.`
      : `Your body’s sleep window opens around <strong>${clock(r.window_opens)}</strong>, about 2 hours after melatonin onset. ` +
        (r.best.slept_h < r.need_h - 0.01
          ? `Much earlier than ${clock(r.best.bed)} probably won’t buy sleep tonight. The reset below moves the window.`
          : `${clock(r.best.bed)} gets your ${r.need_h} hours inside it.`));
  }
  if (r.temp_low != null) {
    const gap = ((r.alarm - r.temp_low) % 24 + 24) % 24;
    if (gap < 3) out.push(`Your alarm rings <strong>${gap < 1 ? "under an hour" : `about ${gap.toFixed(1)} hours`}</strong> after your body’s low point, around ${clock(r.temp_low)}. Waking that close to it feels rough, even after a full night.`);
  }
  if (r.social_jetlag_h != null && r.social_jetlag_h >= 1) {
    out.push(`On weekends you sleep <strong>${r.social_jetlag_h} hours later</strong> than on school nights, like flying across ${Math.round(r.social_jetlag_h)} time zones every Friday and back every Monday.`);
  }
  out.push(`The cheapest fix: wake within an hour of your school time on weekends, and get outside light in the first hour after waking. Morning light moves your clock earlier.`);
  return out.map((t) => `<p>${t}</p>`).join("");
}

function renderResults(r) {
  $("s-debt").innerHTML = hours(r.debt_h);
  $("s-debt-note").textContent = `Short of ${r.need_h} hours a night, over your last ${Math.min(7, r.nights.length)} nights.`;
  $("s-jetlag").innerHTML = r.social_jetlag_h == null ? "–" : hours(r.social_jetlag_h);
  $("s-dlmo").innerHTML = clock(r.melatonin_onset).replace(/ (am|pm)/, '<span class="u">$1</span>');

  const rows = $("rows");
  const bestIdx = r.tonight.findIndex((t) => r.best && t.bed === r.best.bed);
  const shown = r.tonight.filter((t, i) => (i === 0 || i >= bestIdx) && (i === bestIdx || (t.bed * 2) % 1 === 0));
  rows.replaceChildren(...shown.map((t) => {
    const tr = document.createElement("tr");
    const best = r.best && t.bed === r.best.bed;
    if (best) tr.dataset.best = "";
    tr.innerHTML = `<td>${clock(t.bed)}${best ? '<span class="best-tag">best</span>' : ""}</td>` +
      `<td>${clock(t.asleep)}</td><td>${hours(t.slept_h)}</td>`;
    return tr;
  }));
  renderAnswer(r);
  renderBodyTime(r);
  $("exam-out").hidden = true;
  $("coach").innerHTML = coachText(r);
  setConfidence(r, false);
  if (r.plan) renderPlan(r);
  results.hidden = false;
  results.dataset.reveal = "";
  revealOnScroll();
  sweepClocks();
  renderTomorrow(r.tomorrow);  // charts measure their width, so draw them once visible
  if (r.plan) renderTimeline(r.plan);
}

/* Motion: sections rise as they scroll in, numbers count up, clock hands sweep. All skipped for reduced motion. */
const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
let seen = null;
function revealOnScroll() {
  const kids = [...results.children];
  if (calm() || !("IntersectionObserver" in window)) { kids.forEach((k) => k.dataset.seen = ""); return; }
  seen?.disconnect();
  kids.forEach((k) => delete k.dataset.seen);
  seen = new IntersectionObserver((es) => es.forEach((e) => {
    if (e.isIntersecting) { e.target.dataset.seen = ""; seen.unobserve(e.target); }
  }), { rootMargin: "0px 0px -12% 0px" });
  kids.forEach((k) => seen.observe(k));
}
function countUp(node, to, fmt, ms = 900, from = 0) {
  if (calm()) { node.innerHTML = fmt(to); return; }
  const t0 = performance.now();
  const step = (t) => {
    const k = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - k, 3);
    node.innerHTML = fmt(k < 1 ? from + (to - from) * e : to);
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
function sweepClocks() {
  const box = document.querySelector(".clocks");
  if (!box || calm()) return;
  delete box.dataset.sweep; void box.offsetWidth; box.dataset.sweep = "";
  setTimeout(() => delete box.dataset.sweep, 1600);
}

function setConfidence(r, ai) {
  $("confidence").textContent = `Confidence: ${r.confidence}. Based on ${r.nights.length} nights, with light estimated.` +
    (ai ? " Written by an open AI model from your twin’s numbers." : " Log more nights to sharpen it.");
}

let coachRun = 0;
/* AI coach notes are saved per result, so rebuilding the same week, or the sample, costs no free-model quota */
const COACH_KEY = "twin.coach";
function coachKey(r) {
  const s = JSON.stringify([r.best, r.plan, r.debt_h, r.alarm, r.need_h, r.melatonin_onset, r.window_opens, r.exam]);
  let h = 0;
  for (let i = 0; i < s.length; i++) h = (Math.imul(31, h) + s.charCodeAt(i)) | 0;
  return (h >>> 0).toString(36);
}
function savedCoach() { try { return JSON.parse(localStorage.getItem(COACH_KEY)) || {}; } catch { return {}; } }
let sampleCoach = null;
async function knownCoach(key) {
  const mine = savedCoach()[key];
  if (mine) return mine;
  try { sampleCoach ??= await (await fetch("/sample-coach.json")).json(); } catch { sampleCoach = {}; }
  return sampleCoach[key] || null;
}
function keepCoach(key, paragraphs) {
  const all = savedCoach();
  all[key] = paragraphs;
  const keys = Object.keys(all);
  for (const k of keys.slice(0, Math.max(0, keys.length - 20))) delete all[k];  // keep the last 20
  try { localStorage.setItem(COACH_KEY, JSON.stringify(all)); } catch {}
}

async function askCoach(r) {
  const run = ++coachRun, box = $("coach"), key = coachKey(r);
  box.setAttribute("aria-busy", "true");
  try {
    let paragraphs = await knownCoach(key);
    const fresh = !paragraphs;
    for (let tries = 0; tries < 2 && !paragraphs && run === coachRun; tries++) {  // free models are busy now and then
      if (tries) await new Promise((ok) => setTimeout(ok, 2500));
      const res = await fetch("/api/coach", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(r) });
      ({ paragraphs } = res.ok ? await res.json() : {});
    }
    if (run !== coachRun || !paragraphs) return;
    if (fresh) keepCoach(key, paragraphs);
    box.replaceChildren(...paragraphs.map((t) => Object.assign(document.createElement("p"), { textContent: t })));
    setConfidence(r, true);
  } catch { /* keep the rule-based coach */ }
  finally { if (run === coachRun) box.removeAttribute("aria-busy"); }
}

function setError(msg) {
  help.textContent = msg;
  help.dataset.error = "";
  nightsEl.setAttribute("aria-invalid", "true");
  nightsEl.focus();
  drawEmpty();
  caption.textContent = "Fix the highlighted line and build again.";
}
function clearError() {
  help.textContent = HELP_TEXT;
  delete help.dataset.error;
  nightsEl.removeAttribute("aria-invalid");
}

/* History: every night you log, by date, on this device only */
const HIST = "twin.history", DOW = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"];
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const fromIso = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
const yesterday = () => { const d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() - 1); return d; };
const sleptH = (n) => ((n.wake - n.bed) % 24 + 24) % 24;
let history = {};
function loadHistory() { try { history = JSON.parse(localStorage.getItem(HIST)) || {}; } catch { history = {}; } }
function saveHistory() { try { localStorage.setItem(HIST, JSON.stringify(history)); } catch {} }
const historyDates = () => Object.keys(history).sort();

function assignDates(nights) {
  const end = yesterday(), last = nights[nights.length - 1];
  if (last.day) while (DOW[end.getDay()] !== last.day) end.setDate(end.getDate() - 1);
  return nights.map((n, k) => {
    const d = new Date(end); d.setDate(end.getDate() - (nights.length - 1 - k));
    return { date: iso(d), bed: n.bed, wake: n.wake, alarm: !!n.alarm };
  });
}

function needHours() {
  const v = Number($("need").value);
  return Number.isFinite(v) && v >= 5 && v <= 11 ? Math.round(v * 4) / 4 : 8.5;
}
let needTimer = null;
$("need").addEventListener("input", () => {
  const v = Number($("need").value), ok = $("need").value !== "" && v >= 5 && v <= 11;
  ok ? $("need").removeAttribute("aria-invalid") : $("need").setAttribute("aria-invalid", "true");
  $("need-help").textContent = ok ? "Teens need 8 to 10, adults 7 or more." : "Pick between 5 and 11 hours.";
  $("need-help").toggleAttribute("data-error", !ok);
  if (!ok || !lastBody || results.hidden) return;
  clearTimeout(needTimer);
  needTimer = setTimeout(async () => {
    saveLog();
    try {
      const [res, data] = await post("/api/twin", { ...lastBody, need: needHours(), exam_day: undefined, exam_at: undefined });
      if (res.ok) show(data, lastBody.text != null);
    } catch {}
  }, 500);
});
function alarmHours() { const [hh, mm] = $("alarm").value.split(":").map(Number); return hh + (mm || 0) / 60; }
const toHours = (v) => { if (!v) return null; const [h, m] = v.split(":").map(Number); return h + m / 60; };

let lastBody = null;
async function post(url, body) {
  if (url === "/api/twin") lastBody = body;
  const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return [res, await res.json()];
}

function busy(on) {
  buildBtn.disabled = on;
  buildBtn.textContent = on ? "Building…" : "Build my twin";
  on ? buildBtn.setAttribute("aria-busy", "true") : buildBtn.removeAttribute("aria-busy");
}

function show(data, demo) {
  drawFull(data);
  renderResults(data);
  renderCompare(data);
  if (!demo) renderHistory(data);
  if (data.ai) askCoach(data);
}

async function analyzeHistory() {
  const nights = historyDates().slice(-21).map((d) => {
    const n = history[d], m24 = (h) => ((h % 24) + 24) % 24;
    return { ...n, bed: m24(n.bed), wake: m24(n.wake), ...(n.asleep != null && { asleep: m24(n.asleep) }), date: d, day: DOW[fromIso(d).getDay()] };
  });
  if (nights.length < 3) return false;
  drawLoading();
  const [res, data] = await post("/api/twin", { nights, alarm: alarmHours(), need: needHours() });
  if (!res.ok) throw new Error("model");
  show(data, false);
  return true;
}

let sampleText = null;
async function getSample() {
  if (sampleText == null) sampleText = (await (await fetch("/api/sample")).json()).text;
  return sampleText;
}

async function build() {
  clearError();
  const text = nightsEl.value.trim();
  if (!text) return setError("Add at least three nights, one a line.");
  if (!ageOk() && text !== (await getSample()).trim()) { return askAge(); }
  busy(true);
  drawLoading();
  try {
    if (text === (await getSample()).trim()) {
      const [res, data] = await post("/api/twin", { text, alarm: alarmHours(), need: needHours() });
      if (!res.ok) throw new Error("model");
      return show(data, true);
    }
    const [res, data] = await post("/api/parse", { text });
    if (!res.ok) {
      const d = data.detail || {};
      return setError(d.why ? `${d.why}: “${d.line}”.` : "Twin could not read that log. Check one night a line.");
    }
    if (data.nights.length < 3) return setError("Add at least three nights, one a line.");
    const dated = assignDates(data.nights);
    for (const n of dated) history[n.date] = { ...history[n.date], bed: n.bed, wake: n.wake, alarm: n.alarm };
    saveHistory();
    const label = (s) => { const d = fromIso(s); return `${DAY_NAMES[DOW[d.getDay()]]} ${d.getDate()} ${MONTHS[d.getMonth()].slice(0, 3)}`; };
    const read = data.ai ? `Twin’s AI read your log as: ${data.nights.map((n) => `${n.day ? DAY_NAMES[n.day] + " " : ""}bed ${clock(n.bed)}, up ${clock(n.wake)}`).join("; ")}. Wrong? Fix that line and build again. ` : "";
    help.textContent = read + `Saved as the nights of ${label(dated[0].date)} to ${label(dated[dated.length - 1].date)}. Wrong dates? Remove them in the calendar below.`;
    saveLog();
    await analyzeHistory();
  } catch {
    setError("Twin could not reach the model. Check your connection and try again.");
  } finally {
    busy(false);
  }
}

$("checkin").addEventListener("submit", async (e) => {
  e.preventDefault();
  const date = $("ci-date").value, bed = toHours($("ci-bed").value), wake = toHours($("ci-wake").value);
  if (!date || bed == null || wake == null) return;
  if (!ageOk()) { return askAge(); }
  const night = { bed, wake, alarm: $("ci-alarm").value === "1" };
  const asleep = toHours($("ci-asleep").value);
  if (asleep != null) night.asleep = asleep;
  if ($("ci-out").checked) night.outside = true;
  history[date] = night;
  saveHistory();
  $("checkin-box").open = false;
  $("ci-out").checked = false;
  $("ci-asleep").value = "";
  try {
    if (!(await analyzeHistory())) {
      caption.textContent = `Saved. ${3 - historyDates().length} more night${historyDates().length === 2 ? "" : "s"} to draw your clock.`;
    }
  } catch { caption.textContent = "Saved. Twin could not reach the model just now."; }
});

/* The now hand */
function drawNow() {
  svg.querySelector(".now")?.remove();
  const d = new Date(), h = d.getHours() + d.getMinutes() / 60;
  const g = el("g", { class: "now" });
  const [x, y] = pt(h, FACE - 14);
  g.append(el("line", { class: "now__hand", x1: C, y1: C, x2: x, y2: y }));
  g.append(el("circle", { class: "now__dot", cx: x, cy: y, r: 4 }));
  g.append(el("title", {}, `Now, ${clock(h)}`));
  svg.querySelector(".face")?.after(g);
}
setInterval(drawNow, 60000);

/* Where your body lives */
const CITIES = [[-10, "Honolulu"], [-9, "Anchorage"], [-8, "Los Angeles"], [-7, "Denver"], [-6, "Chicago"], [-5, "New York"],
  [-4, "Halifax"], [-3, "São Paulo"], [-1, "the Azores"], [0, "London"], [1, "Paris"], [2, "Cairo"], [3, "Moscow"], [4, "Dubai"],
  [5, "Karachi"], [6, "Dhaka"], [7, "Bangkok"], [8, "Singapore"], [9, "Tokyo"], [10, "Sydney"], [12, "Auckland"]];
function renderBodyTime(r) {
  const box = $("bodytime-box"), off = r.body_offset_h;
  if (off == null) { box.hidden = true; bodyOffset = null; return; }
  box.hidden = false;
  bodyOffset = off;
  tickClocks();
  const d = new Date(), here = d.getHours() + d.getMinutes() / 60;
  if (Math.abs(off) < 0.5) {
    $("bodytime").textContent = "Your body runs on local time.";
    bodyCity = null;
  } else {
    const want = -d.getTimezoneOffset() / 60 - off;
    const city = CITIES.reduce((a, b) => Math.abs(b[0] - want) < Math.abs(a[0] - want) ? b : a)[1];
    const n = Math.abs(off), hrs = `${n % 1 ? n.toFixed(1) : n} hour${n === 1 ? "" : "s"}`;
    $("bodytime").textContent = `Your body runs ${hrs} ${off > 0 ? "behind" : "ahead of"} your watch. It lives in ${city}.`;
    bodyCity = city;
  }
  $("bodytime-sub").textContent = (Math.abs(off) < 0.5 ? "" : `It’s ${clock(here)} here. Your body thinks it’s ${clock(here - off)}. `) +
    "Compared with a regular 11 pm to 7 am sleeper, as modelled.";
}

/* Calendar of past nights */
let calMonth = null, lastResult = null;
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
function renderHistory(r) {
  lastResult = r;
  const dates = historyDates();
  $("history").hidden = dates.length === 0;
  if (!dates.length) return;
  if (!calMonth) { const d = fromIso(dates[dates.length - 1]); calMonth = new Date(d.getFullYear(), d.getMonth(), 1); }
  renderCal();
  renderActo(dates.slice(-14));
  renderKnows(r);
}

function nightDetail(date) {
  const n = history[date], d = fromIso(date);
  let t = `${DAY_NAMES[DOW[d.getDay()]]} ${d.getDate()} ${MONTHS[d.getMonth()].slice(0, 3)}: in bed ${clock(n.bed)}, up ${clock(n.wake)}${n.alarm ? " with an alarm" : ""}. ${sleptH(n).toFixed(1)} hours.`;
  const c = lastResult?.checks?.find((x) => x.date === date);
  if (c) t += ` Twin guessed asleep by ${clock(c.predicted)}. You said ${clock(c.actual)}.`;
  else if (n.asleep != null) t += ` You fell asleep around ${clock(n.asleep)}.`;
  if (n.outside) t += " Outside light in the morning.";
  return t;
}

function renderCal() {
  const need = needHours(), y = calMonth.getFullYear(), m = calMonth.getMonth();
  $("cal-name").textContent = `${MONTHS[m]} ${y}`;
  const cells = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((t) => Object.assign(document.createElement("span"), { className: "cal__dow", textContent: t }));
  const lead = (new Date(y, m, 1).getDay() + 6) % 7;
  for (let i = 0; i < lead; i++) cells.push(document.createElement("span"));
  const days = new Date(y, m + 1, 0).getDate(), today = iso(new Date());
  for (let day = 1; day <= days; day++) {
    const date = iso(new Date(y, m, day)), n = history[date];
    if (!n) {
      cells.push(Object.assign(document.createElement("span"), { className: "cal__day cal__day--empty", textContent: day }));
      continue;
    }
    const h = sleptH(n), b = document.createElement("button");
    b.type = "button";
    b.className = "cal__day";
    if (date === today) b.dataset.today = "";
    b.dataset.date = date;
    b.setAttribute("aria-label", nightDetail(date));
    b.innerHTML = `<span class="cal__num">${day}</span><span class="cal__h">${h.toFixed(1)}</span>` +
      `<span class="cal__bar${h >= need ? " cal__bar--ok" : ""}" style="--f:${Math.min(1, h / 10).toFixed(2)}"></span>`;
    cells.push(b);
  }
  $("cal").replaceChildren(...cells);
}
$("cal").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-date]");
  if (!b) return;
  $("cal").querySelectorAll("[aria-pressed]").forEach((x) => x.removeAttribute("aria-pressed"));
  b.setAttribute("aria-pressed", "true");
  picked = b.dataset.date;
  $("cal-detail").textContent = nightDetail(picked);
  $("cal-remove").hidden = false;
});
let picked = null;
$("cal-remove").addEventListener("click", async () => {
  if (!picked || !history[picked]) return;
  const d = fromIso(picked);
  delete history[picked];
  saveHistory();
  $("cal-remove").hidden = true;
  $("cal-detail").textContent = `Removed ${DAY_NAMES[DOW[d.getDay()]]} ${d.getDate()} ${MONTHS[d.getMonth()].slice(0, 3)}.`;
  picked = null;
  try { if (!(await analyzeHistory())) { renderHistory(lastResult || {}); drawEmpty(); results.hidden = true; } }
  catch { caption.textContent = "Removed. Twin could not reach the model just now."; }
});

$("backup").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify({ twin: 1, nights: history }, null, 1)], { type: "application/json" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: `twin-backup-${iso(new Date())}.json` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});
$("restore").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  try {
    const got = JSON.parse(await file.text()).nights, ok = {};
    for (const [d, n] of Object.entries(got || {})) {
      if (/^\d{4}-\d{2}-\d{2}$/.test(d) && Number.isFinite(n?.bed) && Number.isFinite(n?.wake)) {
        ok[d] = { bed: n.bed, wake: n.wake, alarm: !!n.alarm, ...(Number.isFinite(n.asleep) && { asleep: n.asleep }), ...(n.outside && { outside: true }) };
      }
    }
    const k = Object.keys(ok).length;
    if (!k) throw new Error("empty");
    Object.assign(history, ok);
    saveHistory();
    $("backup-help").textContent = `Restored ${k} night${k === 1 ? "" : "s"}.`;
    await analyzeHistory();
  } catch { $("backup-help").textContent = "That file isn’t a Twin backup."; }
});
for (const [id, step] of [["cal-prev", -1], ["cal-next", 1]]) {
  $(id).addEventListener("click", () => { calMonth = new Date(calMonth.getFullYear(), calMonth.getMonth() + step, 1); renderCal(); });
}

/* Pattern chart: one bar per night, 6 pm to 2 pm */
function renderActo(dates) {
  const s = $("acto"), W = Math.round(Math.min(640, Math.max(320, $("acto").clientWidth || 640))), L = 64, row = 22, top = 8, span = 20, H = top + dates.length * row + 28;
  s.setAttribute("viewBox", `0 0 ${W} ${H}`);
  s.querySelectorAll(":scope > :not(title)").forEach((n) => n.remove());
  const x = (h) => L + ((h - 18) / span) * (W - L - 8);
  const ticks = W < 480 ? [[24, "midnight"], [30, "6 am"], [36, "noon"]] : [[21, "9 pm"], [24, "midnight"], [27, "3 am"], [30, "6 am"], [33, "9 am"], [36, "noon"]];
  const late = (h) => (h < 18 ? h + 24 : h);
  for (const [h, t] of ticks) {
    s.append(el("line", { class: "acto__grid", x1: x(h), y1: top, x2: x(h), y2: H - 24 }));
    s.append(el("text", { class: "acto__label", x: x(h), y: H - 6, "text-anchor": "middle" }, t));
  }
  dates.forEach((date, i) => {
    const n = history[date], d = fromIso(date), y = top + i * row + row / 2, wk = d.getDay() === 5 || d.getDay() === 6;
    const b = late(n.bed), w = b + sleptH(n);
    s.append(el("text", { class: "acto__label", x: 0, y: y + 5 }, `${DAY_NAMES[DOW[d.getDay()]]} ${d.getDate()}`));
    const bar = el("line", { class: `acto__bar${wk ? " acto__bar--free" : ""}`, x1: x(b), y1: y, x2: x(Math.min(w, 38)), y2: y, style: `--i:${i}` });
    bar.append(el("title", {}, nightDetail(date)));
    s.append(bar);
    if (n.asleep != null) {
      const a = late(n.asleep);
      s.append(el("line", { class: "acto__asleep", x1: x(a), y1: y - 8, x2: x(a), y2: y + 8 }));
    }
  });
}

function renderKnows(r) {
  const k = r.checks || [], told = historyDates().filter((d) => history[d].asleep != null).length;
  if (r.latency_learned) {
    const miss = k.length ? Math.round(k.reduce((a, c) => a + Math.abs(c.gap_min), 0) / k.length) : null;
    $("knows").textContent = `You usually take about ${r.usual_latency_min} minutes to fall asleep, so Twin uses that.` +
      (miss == null ? "" : ` Over your last ${k.length} check-ins, its guess was off by about ${miss} minutes.`);
  } else {
    $("knows").textContent = `Lime ticks are when you said you fell asleep. Until you’ve told Twin 3 times, it assumes ${r.usual_latency_min ?? 15} minutes, typical for healthy teens. ${told} so far.`;
  }
}

/* The answer, first */
const ampm = (h) => clock(h).replace(/\s(am|pm)/, '<span class="u">$1</span>');
function renderAnswer(r) {
  const b = r.best;
  $("answer-title").innerHTML = b ? `Bed at <span class="num" id="answer-time">${ampm(b.bed)}</span>` : "No bedtime gets you real sleep tonight";
  if (b) { const end = engineEvening(b.bed); countUp($("answer-time"), end, (v) => ampm((Math.round(v * 12) / 12) % 24), 1100, end - 1.5); }
  $("answer-sub").textContent = !b ? "Your alarm is too close to when your body is ready to sleep. Look at the reset below."
    : r.window_opens != null && b.slept_h < r.need_h - 0.01 ? `Your body’s sleep window opens around ${clock(r.window_opens)}. Asleep by about ${clock(b.asleep)}, ${b.slept_h.toFixed(1)} hours before your ${clock(r.alarm)} alarm.`
    : `Asleep by about ${clock(b.asleep)}, ${b.slept_h.toFixed(1)} hours before your ${clock(r.alarm)} alarm.`;
}

/* Two clocks: your watch and your body */
function drawClock(id, h, body) {
  const s = $(id), c = 60;
  s.replaceChildren();
  s.append(el("circle", { class: "clock__face", cx: c, cy: c, r: 54 }));
  for (let k = 0; k < 12; k++) {
    const a = (k / 12) * 2 * Math.PI, r1 = k % 3 ? 49 : 45;
    s.append(el("line", { class: "clock__tick", x1: c + 52 * Math.sin(a), y1: c - 52 * Math.cos(a), x2: c + r1 * Math.sin(a), y2: c - r1 * Math.cos(a) }));
  }
  const hand = (frac, len, cls) => {
    const g = el("g", { class: "clock__arm", style: `--a:${(frac * 360).toFixed(2)}deg` });
    g.append(el("line", { class: cls, x1: c, y1: c, x2: c, y2: c - len }));
    s.append(g);
  };
  const hh = ((h % 24) + 24) % 24;
  hand((hh % 12) / 12, 30, `clock__hand clock__hand--h${body ? " clock__hand--body" : ""}`);
  hand((hh % 1), 44, `clock__hand clock__hand--m${body ? " clock__hand--body" : ""}`);
  s.append(el("circle", { class: "clock__pin", cx: c, cy: c, r: 3 }));
}
let bodyOffset = null, bodyCity = null;
function tickClocks() {
  if (bodyOffset == null) return;
  const d = new Date(), here = d.getHours() + d.getMinutes() / 60;
  drawClock("clock-watch", here, false);
  drawClock("clock-body", here - bodyOffset, true);
  $("watch-time").textContent = clock(here);
  $("body-time").textContent = clock(here - bodyOffset);
}
setInterval(tickClocks, 60000);

/* Tomorrow's alertness */
function renderTomorrow(t) {
  const box = $("tomorrow-title").closest("section");
  box.hidden = !t;
  if (!t) return;
  const words = (n) => n >= 85 ? "sharp" : n >= 60 ? "fairly alert" : n >= 35 ? "foggy" : "barely awake";
  $("tomorrow-lead").textContent = `At ${clock(t.curve[0].h)} you’re ${words(t.waking_score)}` +
    (t.clear_by != null && t.waking_score < 50 ? ` and clear by about ${clock(t.clear_by)}.` : ".") +
    ` Sharpest ${clock(t.peak.from)} to ${clock(t.peak.to)}.` +
    (t.dip && t.dip.score < t.peak.score - 5 ? ` A dip around ${clock(t.dip.h)}: a good time for easy work, not a test.` : "");
  const s = $("alert-svg"), W = Math.round(Math.min(1200, Math.max(320, s.clientWidth || 720))), H = 220, L = 32, T = 12, B = 28;
  s.setAttribute("viewBox", `0 0 ${W} ${H}`);
  s.querySelectorAll(":scope > :not(title)").forEach((n) => n.remove());
  const n = t.curve.length - 1, x = (i) => L + (i / n) * (W - L - 8), y = (v) => T + (1 - v / 100) * (H - T - B);
  for (const v of [0, 50, 100]) {
    s.append(el("line", { class: "acto__grid", x1: L, y1: y(v), x2: W - 8, y2: y(v) }));
    s.append(el("text", { class: "acto__label", x: 0, y: y(v) + 5 }, String(v)));
  }
  const pi = t.curve.findIndex((p) => p.h === t.peak.from);
  if (pi >= 0) {
    s.append(el("rect", { class: "alert__peak", x: x(pi), y: T, width: x(pi + 4) - x(pi), height: H - T - B }));
    s.append(el("text", { class: "acto__label alert__tag", x: x(pi + 2), y: T + 16, "text-anchor": "middle" }, "Sharpest"));
  }
  const line = t.curve.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(p.score).toFixed(1)}`).join(" ");
  s.append(el("path", { class: "alert__area", d: `${line} L${x(n)} ${y(0)} L${x(0)} ${y(0)} Z` }));
  s.append(el("path", { class: "alert__line", d: line, pathLength: 1 }));
  t.curve.forEach((p, i) => { if (i % 6 === 0) s.append(el("text", { class: "acto__label", x: x(i), y: H - 6, "text-anchor": i ? "middle" : "start" }, clock(p.h).replace(":00", ""))); });
  if (t.dip && t.dip.score < t.peak.score - 5) {
    const di = t.curve.findIndex((p) => p.h === t.dip.h);
    s.append(el("circle", { class: "alert__dip", cx: x(di), cy: y(t.dip.score), r: 4 }));
    s.append(el("text", { class: "acto__label", x: x(di), y: y(t.dip.score) + 22, "text-anchor": "middle" }, "Dip"));
  }
}

/* The reset as a timeline: light, dim evening, sleep */
function renderTimeline(p) {
  const s = $("timeline"), W = Math.round(Math.min(720, Math.max(320, s.clientWidth || 720))), L = 48, row = 26, top = 8, span = 20;
  const H = top + p.nights.length * row + 28;
  s.setAttribute("viewBox", `0 0 ${W} ${H}`);
  s.querySelectorAll(":scope > :not(title)").forEach((n) => n.remove());
  const x = (h) => L + ((h - 18) / span) * (W - L - 8), late = (h) => (h < 18 ? h + 24 : h);
  const ticks = W < 480 ? [[24, "midnight"], [30, "6 am"], [36, "noon"]] : [[21, "9 pm"], [24, "midnight"], [27, "3 am"], [30, "6 am"], [33, "9 am"], [36, "noon"]];
  for (const [h, t] of ticks) {
    s.append(el("line", { class: "acto__grid", x1: x(h), y1: top, x2: x(h), y2: H - 24 }));
    s.append(el("text", { class: "acto__label", x: x(h), y: H - 6, "text-anchor": "middle" }, t));
  }
  p.nights.forEach((nt, i) => {
    const yy = top + i * row + row / 2, bed = late(nt.bed), asleep = Math.max(bed, late(nt.asleep)), wake = nt.wake + 24;
    s.append(el("text", { class: "acto__label", x: 0, y: yy + 5 }, nt.day ? DAY_NAMES[nt.day] : `Night ${i + 1}`));
    s.append(el("line", { class: "tl__dim", x1: x(Math.max(18, bed - 2)), y1: yy, x2: x(bed), y2: yy }));
    s.append(el("line", { class: "acto__bar", x1: x(asleep), y1: yy, x2: x(wake), y2: yy, style: `--i:${i}` }));
    s.append(el("line", { class: "tl__light", x1: x(wake), y1: yy, x2: x(Math.min(38, wake + 1)), y2: yy }));
  });
}

/* Exam mode */
const FULL_DAYS = { mon: "Monday", tue: "Tuesday", wed: "Wednesday", thu: "Thursday", fri: "Friday", sat: "Saturday", sun: "Sunday" };
const sharp = (n) => n >= 85 ? "Sharp." : n >= 60 ? "Fairly alert." : n >= 35 ? "Foggy." : n > 0 ? "Barely awake." : "Your body would still be asleep.";
$("exam-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!lastBody) return;
  const at = toHours($("exam-at").value), go = $("exam-go");
  if (at == null) return;
  go.disabled = true; go.setAttribute("aria-busy", "true"); go.textContent = "Planning…";
  try {
    const [res, data] = await post("/api/twin", { ...lastBody, exam_day: $("exam-day").value, exam_at: at });
    const x = res.ok && data.exam;
    const out = $("exam-out");
    out.hidden = false;
    if (!x) { $("exam-nights").replaceChildren(Object.assign(document.createElement("li"), { textContent: "Twin needs weekdays in your log to count the nights to your exam." })); return; }
    const when = `${FULL_DAYS[x.day]} at ${clock(x.at)}`;
    const pts = (v) => `${Math.round(v)}<span class="u">/100</span>`;
    countUp($("exam-usual"), x.usual_score, pts, 900);
    countUp($("exam-plan"), x.plan_score, pts, 1300);
    $("exam-usual-note").textContent = `How alert your body is ${when} if you keep your usual bedtimes. ${sharp(x.usual_score)}`;
    $("exam-plan-note").textContent = `Same hour, after the nights below. ${sharp(x.plan_score)}`;
    $("exam-nights").replaceChildren(...x.nights.map((n, k) => {
      const li = document.createElement("li");
      const last = k === x.nights.length - 1;
      li.innerHTML = `<strong>${n.day ? FULL_DAYS[n.day] : `Night ${k + 1}`}</strong> In bed ${clock(n.bed)}, up ${clock(n.wake)}${last ? ", 90 minutes before the exam" : ""}. Outside light in the first hour.`;
      return li;
    }));
  } catch { $("exam-out").hidden = true; }
  finally { go.disabled = false; go.removeAttribute("aria-busy"); go.textContent = "Plan for it"; }
});

/* Share card: drawn on a canvas from the page's own tokens */
function cardBlob(r) {
  const css = getComputedStyle(document.documentElement), tok = (n) => css.getPropertyValue(n).trim();
  const W = 1080, H = 1350, cv = Object.assign(document.createElement("canvas"), { width: W, height: H }), g = cv.getContext("2d");
  const display = tok("--font-display"), body = tok("--font-body");
  g.fillStyle = tok("--color-paper"); g.fillRect(0, 0, W, H);
  g.fillStyle = tok("--color-ink"); g.font = `400 48px ${display}`; g.fillText("Twin", 80, 120);
  const cx = W / 2, cy = 470, ang = (h) => (h / 24) * 2 * Math.PI - Math.PI / 2;
  g.strokeStyle = tok("--color-rule-2"); g.lineWidth = 2; g.beginPath(); g.arc(cx, cy, 300, 0, 2 * Math.PI); g.stroke();
  g.lineCap = "round"; g.lineWidth = 12;
  const n = r.nights.length;
  r.nights.forEach((nt, i) => {
    const rad = 150 + (n > 1 ? (i * 110) / (n - 1) : 0), free = nt.day === "fri" || nt.day === "sat";
    g.strokeStyle = tok(free ? "--point-lo" : "--point-mid");
    g.beginPath(); g.arc(cx, cy, rad, ang(nt.bed), ang(nt.bed + (((nt.wake - nt.bed) % 24) + 24) % 24)); g.stroke();
  });
  if (r.best) {
    g.strokeStyle = tok("--color-accent"); g.lineWidth = 14;
    g.beginPath(); g.arc(cx, cy, 282, ang(r.best.asleep), ang(r.best.asleep + (((r.alarm - r.best.asleep) % 24) + 24) % 24)); g.stroke();
  }
  g.textAlign = "center";
  g.fillStyle = tok("--color-ink"); g.font = `300 68px ${display}`;
  g.fillText(bodyCity ? `My body lives in ${bodyCity}.` : "My body runs on local time.", cx, 900);
  g.fillStyle = tok("--color-ink-2"); g.font = `300 40px ${body}`;
  const off = r.body_offset_h;
  if (off != null && Math.abs(off) >= 0.5) g.fillText(`It runs ${Math.abs(off)} hour${Math.abs(off) === 1 ? "" : "s"} ${off > 0 ? "behind" : "ahead of"} my watch.`, cx, 970);
  if (r.best) {
    g.fillStyle = tok("--color-accent"); g.font = `200 120px ${display}`;
    g.fillText(clock(r.best.bed), cx, 1140);
    g.fillStyle = tok("--color-muted"); g.font = `300 36px ${body}`;
    g.fillText("my bedtime tonight", cx, 1195);
  }
  g.fillStyle = tok("--color-muted"); g.font = `300 32px ${body}`;
  g.fillText(location.host || "Twin", cx, H - 60);
  return new Promise((res) => cv.toBlob(res, "image/png"));
}
$("share-card").addEventListener("click", async () => {
  if (!current) return;
  const blob = await cardBlob(current), file = new File([blob], "twin-card.png", { type: "image/png" });
  try {
    if (navigator.canShare?.({ files: [file] })) { await navigator.share({ files: [file], title: "My Twin" }); return; }
  } catch (e) { if (e.name === "AbortError") return; }
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "twin-card.png" });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  $("share-help").textContent = "Card saved as an image.";
});

/* Compare with a friend: the week travels inside the link, nothing is uploaded */
const DAY_I = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const LINK_DAYS = 7;  // a friend link stops working a week after it is made
const today = () => Math.floor(Date.now() / 86400000);
function encodeWeek(nights) {
  const packed = nights.slice(-7).map((n) => [n.day ? DAY_I.indexOf(n.day) : -1, Math.round(n.bed * 4), Math.round(n.wake * 4)]);
  return btoa(JSON.stringify({ e: today() + LINK_DAYS, n: packed })).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function decodeWeek(code) {
  try {
    const box = JSON.parse(atob(code.replace(/-/g, "+").replace(/_/g, "/")));
    if (!box || !Array.isArray(box.n) || !(box.e >= today())) return null;  // links without a date, or past it, expire
    const nights = box.n.filter((x) => Array.isArray(x) && x.length === 3).slice(-7).map(([d, b, w]) => ({
      day: DAY_I[d] ?? null, bed: ((b / 4) % 24 + 24) % 24, wake: ((w / 4) % 24 + 24) % 24, alarm: false,
    }));
    return nights.length >= 3 && nights.every((n) => Number.isFinite(n.bed) && Number.isFinite(n.wake)) ? nights : null;
  } catch { return null; }
}
$("friend-link").addEventListener("click", async () => {
  if (!current) return;
  const url = `${location.origin}${location.pathname}#f=${encodeWeek(current.nights)}`;
  try { await navigator.clipboard.writeText(url); $("share-help").textContent = "Link copied. It works for 7 days. Send it to a friend: their clock opens next to yours."; }
  catch { $("share-help").textContent = `Copy this link (it works for 7 days): ${url}`; }
});

const friendCode = (location.hash.match(/f=([\w-]+)/) || [])[1] || "";
const friendWeek = decodeWeek(friendCode);
if (friendCode && !friendWeek) $("share-help").textContent = "That friend link has expired. Links work for 7 days; ask for a new one.";
let friend = null;
async function loadFriend() {
  if (!friendWeek || friend) return friend;
  const res = await fetch("/api/twin", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nights: friendWeek, alarm: alarmHours(), need: needHours() }) });
  friend = res.ok ? await res.json() : null;
  return friend;
}
function overlayFriend(f) {
  if (!f) return;
  const avg = (k) => { const v = f.nights.map((n) => engineEvening(n[k], k === "wake")); return (v.reduce((a, b) => a + b, 0) / v.length) % 24; };
  const p = el("path", { class: "friend-arc", d: arc(avg("bed"), avg("wake"), 198) });
  p.append(el("title", {}, `Your friend’s usual sleep: ${clock(avg("bed"))} to ${clock(avg("wake"))}`));
  svg.append(p);
}
const engineEvening = (h, wake) => wake ? h + 24 : (h < 12 ? h + 24 : h);
async function renderCompare(r) {
  const f = await loadFriend().catch(() => null), box = $("compare");
  if (!f || !r) { box.hidden = true; return; }
  overlayFriend(f);
  caption.textContent += " Dashed: your friend’s usual sleep.";
  const d = ((f.melatonin_onset - r.melatonin_onset + 12) % 24 + 24) % 24 - 12;
  const gap = Math.abs(d) < 0.25 ? "Your body clocks are in step." : `Their body runs ${Math.abs(d).toFixed(1).replace(/\.0$/, "")} hours ${d > 0 ? "behind" : "ahead of"} yours.`;
  $("compare-text").textContent = `${gap} Your body’s evening starts at ${clock(r.melatonin_onset)}, theirs at ${clock(f.melatonin_onset)}. ` +
    (r.best && f.best ? `Best bedtime tonight: you ${clock(r.best.bed)}, them ${clock(f.best.bed)}.` : "");
  box.hidden = false;
}

/* Landing: your saved twin, or a sample week ghosted on the dial */
async function start() {
  loadLog();
  loadHistory();
  $("ci-date").value = iso(yesterday());
  $("ci-date").max = iso(new Date());
  try {
    if (await analyzeHistory()) return;
    renderHistory({});
    const f = await loadFriend().catch(() => null);
    const data = f || (await post("/api/twin", { text: await getSample(), alarm: alarmHours(), need: needHours() }).then(([res, d]) => res.ok ? d : null));
    if (!data) return drawEmpty();
    drawFull(data);
    scrubWrap.hidden = true;
    dial.dataset.state = "demo";
    caption.textContent = f ? "A friend’s week. Log yours to see how your body clocks compare."
      : friendCode ? "That friend link has expired, so this is a sample week. Links work for 7 days." : "A sample week. Log yours to draw your own.";
  } catch { drawEmpty(); }
}

/* Age: 13+, and a parent or guardian knows if under 18. Remembered on this device. */
const ageBox = $("age");
const ageOk = () => ageBox.checked;
function askAge() {
  help.textContent = "Tick the age box first. Twin is for ages 13 and up.";
  help.dataset.error = "";
  const card = ageBox.closest(".consent");
  delete card.dataset.need; void card.offsetWidth; card.dataset.need = "";
  card.scrollIntoView({ behavior: calm() ? "auto" : "smooth", block: "center" });
  ageBox.focus({ preventScroll: true });
}
try { ageBox.checked = localStorage.getItem("twin.age") === "1"; } catch {}
ageBox.addEventListener("change", () => { delete ageBox.closest(".consent").dataset.need; try { localStorage.setItem("twin.age", ageBox.checked ? "1" : "0"); } catch {} clearError(); });

form.addEventListener("submit", (e) => { e.preventDefault(); build(); });
$("sample").addEventListener("click", async () => {
  nightsEl.value = await getSample();
  build();
});
drawEmpty();
start();

/* Trip mode: a 3D globe (d3-geo orthographic on a canvas) with a city search. Offsets come from each city's
   IANA time zone at today's date, so daylight saving time is included. */
const TRIP_CITIES = [
  ["Honolulu", 21.31, -157.86, "Pacific/Honolulu"], ["Anchorage", 61.22, -149.9, "America/Anchorage"],
  ["Los Angeles", 34.05, -118.24, "America/Los_Angeles"], ["San Francisco", 37.77, -122.42, "America/Los_Angeles"],
  ["Seattle", 47.61, -122.33, "America/Los_Angeles"], ["Vancouver", 49.28, -123.12, "America/Vancouver"],
  ["Denver", 39.74, -104.99, "America/Denver"], ["Phoenix", 33.45, -112.07, "America/Phoenix"],
  ["Chicago", 41.88, -87.63, "America/Chicago"], ["Austin", 30.27, -97.74, "America/Chicago"],
  ["Nashville", 36.16, -86.78, "America/Chicago"], ["Mexico City", 19.43, -99.13, "America/Mexico_City"],
  ["New York", 40.71, -74.01, "America/New_York"], ["Boston", 42.36, -71.06, "America/New_York"],
  ["Philadelphia", 39.95, -75.17, "America/New_York"], ["Atlanta", 33.75, -84.39, "America/New_York"],
  ["Miami", 25.76, -80.19, "America/New_York"], ["Toronto", 43.65, -79.38, "America/Toronto"],
  ["Montreal", 45.5, -73.57, "America/Toronto"], ["Bogotá", 4.71, -74.07, "America/Bogota"],
  ["Lima", -12.05, -77.04, "America/Lima"], ["São Paulo", -23.55, -46.63, "America/Sao_Paulo"],
  ["Buenos Aires", -34.6, -58.38, "America/Argentina/Buenos_Aires"], ["Azores", 37.74, -25.67, "Atlantic/Azores"],
  ["Reykjavík", 64.15, -21.94, "Atlantic/Reykjavik"], ["London", 51.51, -0.13, "Europe/London"],
  ["Dublin", 53.35, -6.26, "Europe/Dublin"], ["Lisbon", 38.72, -9.14, "Europe/Lisbon"],
  ["Paris", 48.86, 2.35, "Europe/Paris"], ["Amsterdam", 52.37, 4.9, "Europe/Amsterdam"],
  ["Berlin", 52.52, 13.4, "Europe/Berlin"], ["Madrid", 40.42, -3.7, "Europe/Madrid"],
  ["Rome", 41.9, 12.5, "Europe/Rome"], ["Zurich", 47.38, 8.54, "Europe/Zurich"],
  ["Stockholm", 59.33, 18.07, "Europe/Stockholm"], ["Warsaw", 52.23, 21.01, "Europe/Warsaw"],
  ["Athens", 37.98, 23.73, "Europe/Athens"], ["Istanbul", 41.01, 28.98, "Europe/Istanbul"],
  ["Cairo", 30.04, 31.24, "Africa/Cairo"], ["Lagos", 6.52, 3.38, "Africa/Lagos"],
  ["Nairobi", -1.29, 36.82, "Africa/Nairobi"], ["Cape Town", -33.92, 18.42, "Africa/Johannesburg"],
  ["Tel Aviv", 32.09, 34.78, "Asia/Jerusalem"], ["Riyadh", 24.71, 46.68, "Asia/Riyadh"],
  ["Dubai", 25.2, 55.27, "Asia/Dubai"], ["Karachi", 24.86, 67.0, "Asia/Karachi"],
  ["Mumbai", 19.08, 72.88, "Asia/Kolkata"], ["Delhi", 28.61, 77.21, "Asia/Kolkata"],
  ["Bengaluru", 12.97, 77.59, "Asia/Kolkata"], ["Chennai", 13.08, 80.27, "Asia/Kolkata"],
  ["Dhaka", 23.81, 90.41, "Asia/Dhaka"], ["Bangkok", 13.76, 100.5, "Asia/Bangkok"],
  ["Ho Chi Minh City", 10.82, 106.63, "Asia/Ho_Chi_Minh"], ["Jakarta", -6.21, 106.85, "Asia/Jakarta"],
  ["Kuala Lumpur", 3.14, 101.69, "Asia/Kuala_Lumpur"], ["Singapore", 1.35, 103.82, "Asia/Singapore"],
  ["Hong Kong", 22.32, 114.17, "Asia/Hong_Kong"], ["Shenzhen", 22.54, 114.06, "Asia/Shanghai"],
  ["Shanghai", 31.23, 121.47, "Asia/Shanghai"], ["Beijing", 39.9, 116.41, "Asia/Shanghai"],
  ["Taipei", 25.03, 121.57, "Asia/Taipei"], ["Manila", 14.6, 120.98, "Asia/Manila"],
  ["Seoul", 37.57, 126.98, "Asia/Seoul"], ["Tokyo", 35.68, 139.69, "Asia/Tokyo"],
  ["Perth", -31.95, 115.86, "Australia/Perth"], ["Sydney", -33.87, 151.21, "Australia/Sydney"],
  ["Melbourne", -37.81, 144.96, "Australia/Melbourne"], ["Auckland", -36.85, 174.76, "Pacific/Auckland"],
].map(([name, lat, lon, tz]) => ({ name, lat, lon, tz }));

function tzOffset(tz, when = new Date()) {
  try {
    const s = new Intl.DateTimeFormat("en-US", { timeZone: tz, timeZoneName: "shortOffset" }).formatToParts(when)
      .find((p) => p.type === "timeZoneName").value;  // "GMT", "GMT+9", "GMT-5:30"
    const m = s.match(/GMT([+-])(\d+)(?::(\d+))?/);
    return m ? (m[1] === "-" ? -1 : 1) * (+m[2] + (+(m[3] || 0)) / 60) : 0;
  } catch { return null; }
}

const myTz = Intl.DateTimeFormat().resolvedOptions().timeZone;
const myOffset = -new Date().getTimezoneOffset() / 60;
const tripHome = TRIP_CITIES.find((c) => c.tz === myTz)
  || TRIP_CITIES.reduce((a, b) => Math.abs(tzOffset(b.tz) - myOffset) < Math.abs(tzOffset(a.tz) - myOffset) ? b : a);
let tripDest = null;
$("trip-cities").replaceChildren(...TRIP_CITIES.map((c) => Object.assign(document.createElement("option"), { value: c.name })));
$("trip-from").textContent = `From your time zone (${myTz.replace(/_/g, " ")}). Drag the globe to turn it.`;

const globe = { rot: [-tripHome.lon, -tripHome.lat * 0.6], land: null, ready: false };
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
function drawGlobe() {
  const canvas = $("globe");
  if (!globe.ready || !canvas) return;
  const css = getComputedStyle(document.documentElement), v = (n) => css.getPropertyValue(n).trim();
  const ctx = canvas.getContext("2d"), dpr = window.devicePixelRatio || 1, size = canvas.clientWidth || 520;
  if (canvas.width !== Math.round(size * dpr)) { canvas.width = canvas.height = Math.round(size * dpr); }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, size, size);
  const proj = d3.geoOrthographic().scale(size / 2 - 8).translate([size / 2, size / 2]).rotate(globe.rot).clipAngle(90);
  const path = d3.geoPath(proj, ctx);
  ctx.beginPath(); path({ type: "Sphere" }); ctx.fillStyle = v("--color-paper-2"); ctx.fill();
  ctx.beginPath(); path(d3.geoGraticule10()); ctx.strokeStyle = v("--color-rule"); ctx.lineWidth = 0.6; ctx.stroke();
  ctx.beginPath(); path(globe.land); ctx.fillStyle = v("--color-paper-3"); ctx.fill(); ctx.strokeStyle = v("--point-lo"); ctx.lineWidth = 0.7; ctx.stroke();
  ctx.beginPath(); path({ type: "Sphere" }); ctx.strokeStyle = v("--color-rule-2"); ctx.lineWidth = 1; ctx.stroke();
  const center = [-globe.rot[0], -globe.rot[1]];
  const dot = (c, r, color) => {
    if (d3.geoDistance([c.lon, c.lat], center) > Math.PI / 2) return;
    const [x, y] = proj([c.lon, c.lat]);
    ctx.beginPath(); ctx.arc(x, y, r, 0, 2 * Math.PI); ctx.fillStyle = color; ctx.fill();
  };
  TRIP_CITIES.forEach((c) => dot(c, 2, v("--color-muted")));
  if (tripDest) {
    ctx.beginPath(); path({ type: "LineString", coordinates: [[tripHome.lon, tripHome.lat], [tripDest.lon, tripDest.lat]] });
    ctx.strokeStyle = v("--color-accent"); ctx.lineWidth = 2; ctx.stroke();
    dot(tripDest, 5, v("--color-accent"));
  }
  dot(tripHome, 5, v("--color-ink"));
  ctx.font = `13px ${v("--font-body")}`;
  for (const [c, color] of [[tripHome, v("--color-ink")], [tripDest, v("--color-accent")]]) {
    if (!c || d3.geoDistance([c.lon, c.lat], center) > Math.PI / 2) continue;
    const [x, y] = proj([c.lon, c.lat]);
    const label = c === tripHome ? `${c.name} (you)` : c.name, right = x + 8 + ctx.measureText(label).width > size - 4;
    ctx.textAlign = right ? "right" : "left"; ctx.fillStyle = color; ctx.fillText(label, right ? x - 8 : x + 8, y - 8);
  }
  globe.proj = proj;
}

function spinTo(target) {
  const from = globe.rot.slice(), d = ((target[0] - from[0] + 540) % 360) - 180;
  if (reduceMotion) { globe.rot = [from[0] + d, target[1]]; drawGlobe(); return; }
  const t0 = performance.now(), dur = 1100;
  const step = (now) => {
    const k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
    globe.rot = [from[0] + d * e, from[1] + (target[1] - from[1]) * e];
    drawGlobe();
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

function initGlobe() {
  if (!window.d3 || !window.topojson) return;
  fetch("/vendor/land-110m.json").then((r) => r.json()).then((world) => {
    globe.land = topojson.feature(world, world.objects.land);
    globe.ready = true;
    drawGlobe();
  }).catch(() => {});
  const canvas = $("globe");
  let drag = null;
  canvas.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, rot: globe.rot.slice(), moved: false }; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 3) drag.moved = true;
    globe.rot = [drag.rot[0] + dx * 0.35, Math.max(-80, Math.min(80, drag.rot[1] - dy * 0.35))];
    drawGlobe();
  });
  canvas.addEventListener("pointerup", (e) => {
    const was = drag; drag = null;
    if (!was || was.moved || !globe.proj) return;
    const box = canvas.getBoundingClientRect(), x = e.clientX - box.left, y = e.clientY - box.top;
    const center = [-globe.rot[0], -globe.rot[1]];
    const hit = TRIP_CITIES.filter((c) => d3.geoDistance([c.lon, c.lat], center) <= Math.PI / 2)
      .map((c) => { const [cx, cy] = globe.proj([c.lon, c.lat]); return { c, d: Math.hypot(cx - x, cy - y) }; })
      .sort((a, b) => a.d - b.d)[0];
    if (hit && hit.d < 14) { $("trip-city").value = hit.c.name; $("trip-form").requestSubmit(); }
  });
  addEventListener("resize", drawGlobe);
}
if (document.readyState === "complete") initGlobe(); else addEventListener("load", initGlobe);

const dayWord = (n) => `${n} day${n === 1 ? "" : "s"}`;
$("trip-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const q = $("trip-city").value.trim().toLowerCase();
  const dest = TRIP_CITIES.find((c) => c.name.toLowerCase() === q) || TRIP_CITIES.find((c) => c.name.toLowerCase().startsWith(q));
  const out = $("trip-out"), go = $("trip-go");
  if (!dest) { out.hidden = false; $("trip-help").textContent = "Pick a city from the list."; return; }
  $("trip-city").value = dest.name;
  tripDest = dest;
  const mid = d3.geoInterpolate([tripHome.lon, tripHome.lat], [dest.lon, dest.lat])(0.5);
  if (globe.ready) spinTo([-mid[0], -mid[1] * 0.6]);
  if (!lastBody) { out.hidden = false; $("trip-help").textContent = "Build your twin first, so Twin knows your sleep."; return; }
  const raw = tzOffset(dest.tz) - myOffset, shift = Math.round((((raw + 12) % 24 + 24) % 24 - 12) * 2) / 2;
  go.disabled = true; go.setAttribute("aria-busy", "true"); go.textContent = "Planning…";
  try {
    const [res, data] = await post("/api/twin", { ...lastBody, exam_day: undefined, exam_at: undefined, trip_shift: shift });
    const x = res.ok && data.trip;
    out.hidden = false;
    if (!x) {
      $("trip-straight").textContent = "0"; $("trip-prep").textContent = "0";
      $("trip-straight-note").textContent = ""; $("trip-prep-note").textContent = "";
      $("trip-help").textContent = `${dest.name} is within an hour of your time zone today. No jet lag to plan for.`; return;
    }
    const show = (v) => v == null ? `${x.max_days}+` : String(v);
    $("trip-straight").innerHTML = `${show(x.days_straight)}<span class="u"> days</span>`;
    $("trip-prep").innerHTML = `${show(x.days_prepped)}<span class="u"> days</span>`;
    const h = Math.abs(x.shift_h);
    $("trip-straight-note").textContent = `${dest.name} is ${h} hour${h === 1 ? "" : "s"} ${x.direction} of you today. Days until your body clock is within an hour of local time, with ordinary light.`;
    const before = x.direction === "east"
      ? `For ${dayWord(x.prep_days)} before you fly, go to bed and get up an hour earlier each day, with outside light right after waking.`
      : `For ${dayWord(x.prep_days)} before you fly, go to bed and get up an hour later each day, with bright light in the evening.`;
    const seek = x.light_seek_from, avoid = x.light_avoid_from;
    const there = seek == null ? "" : ` When you land, get outside light from ${clock(seek)} to ${clock((seek + 3) % 24)} local time and keep it dim from ${clock(avoid)} to ${clock((avoid + 3) % 24)}. The best hours move about an hour a day as you adjust.`;
    $("trip-prep-note").textContent = before + there;
    const stuck = x.days_prepped == null ? ` The model can't settle a trip this far east within ${x.max_days} days, so go by the rule of thumb.` : "";
    $("trip-help").textContent = `Model estimate, not tested on real travellers. A common rule of thumb is about ${dayWord(x.rule_of_thumb_days)} for this trip.${stuck}`;
  } catch { out.hidden = true; }
  finally { go.disabled = false; go.removeAttribute("aria-busy"); go.textContent = "Plan the trip"; }
});
