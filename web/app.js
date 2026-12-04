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
const awake = (min) => min >= 105 ? `over ${Math.floor(min / 60)} hours` : min >= 50 ? "about an hour" : `about ${Math.round(min / 10) * 10} minutes`;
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
}

function drawEmpty() {
  drawFace();
  dial.dataset.state = "empty";
  caption.textContent = "Log three or more nights to draw your clock.";
}

function drawLoading() {
  drawFace();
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
    const p = el("path", { class: `night${free ? " night--free" : ""}`, d: arc(night.bed, night.wake, inner + i * step) });
    p.append(el("title", {}, `${night.day ?? "night"}: ${clock(night.bed)} to ${clock(night.wake)}`));
    svg.append(p);
  });
  if (r.best) svg.append(el("path", { class: "tonight", d: arc(r.best.asleep, r.alarm, 190) }));

  for (const [h, label] of [[r.melatonin_onset, "melatonin starts"], [r.temp_low, "body’s low point"]]) {
    if (h == null) continue;
    const [x1, y1] = pt(h, 96), [x2, y2] = pt(h, FACE + 8);
    svg.append(el("line", { class: "marker", x1, y1, x2, y2 }));
    svg.append(el("circle", { class: "marker-dot", cx: x2, cy: y2, r: 3 }));
    const [lx, ly] = pt(h, FACE + 18);
    svg.append(el("text", { class: "marker-label", x: lx, y: ly + 5, "text-anchor": lx >= C ? "start" : "end" }, label));
  }
  if (r.best) {
    svg.append(el("text", { class: "center-fig", x: C, y: C + 10, "text-anchor": "middle" }, clock(r.best.bed).replace(/ (am|pm)/, "")));
    svg.append(el("text", { class: "center-label", x: C, y: C + 40, "text-anchor": "middle" },
      `${clock(r.best.bed).slice(-2)}, bed tonight`));
  }
  dial.dataset.state = "full";
  caption.textContent = "Rings are your logged nights, weekends fainter. Lime is tonight’s sleep before your alarm.";
}

function coachText(r) {
  const out = [];
  if (r.best) {
    const early = r.tonight[0];
    out.push(`Tonight, sleep is unlikely to come before <strong>${clock(r.best.asleep)}</strong>. ` +
      (early && early.latency_min > 45
        ? `Going to bed at ${clock(early.bed)} mostly means lying awake for ${awake(early.latency_min)}.`
        : `An earlier bedtime should work tonight.`));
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
  const shown = r.tonight.filter((t, i) => i === 0 || i >= bestIdx);
  rows.replaceChildren(...shown.map((t) => {
    const tr = document.createElement("tr");
    const best = r.best && t.bed === r.best.bed;
    if (best) tr.dataset.best = "";
    tr.innerHTML = `<td>${clock(t.bed)}${best ? '<span class="best-tag">best</span>' : ""}</td>` +
      `<td>${clock(t.asleep)}</td><td>${hours(t.slept_h)}</td>`;
    return tr;
  }));
  $("coach").innerHTML = coachText(r);
  setConfidence(r, false);
  [...results.children].forEach((c, i) => c.style.setProperty("--i", i));
  results.hidden = false;
  results.dataset.reveal = "";
}

function setConfidence(r, ai) {
  $("confidence").textContent = `Confidence: ${r.confidence}. Based on ${r.nights.length} nights, with light estimated.` +
    (ai ? " Written by Claude from your twin’s numbers." : " Log more nights to sharpen it.");
}

let coachRun = 0;
async function askClaude(r) {
  const run = ++coachRun, box = $("coach");
  box.setAttribute("aria-busy", "true");
  try {
    const res = await fetch("/api/coach", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(r) });
    const { paragraphs } = res.ok ? await res.json() : {};
    if (run !== coachRun || !paragraphs) return;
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

async function build() {
  clearError();
  const text = nightsEl.value.trim();
  if (!text) return setError("Add at least three nights, one a line.");
  const [hh, mm] = $("alarm").value.split(":").map(Number);
  buildBtn.setAttribute("aria-busy", "true");
  buildBtn.disabled = true;
  buildBtn.textContent = "Building…";
  drawLoading();
  try {
    const res = await fetch("/api/twin", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, alarm: hh + (mm || 0) / 60, need: Number($("need").value) }),
    });
    const data = await res.json();
    if (!res.ok) {
      const d = data.detail || {};
      return setError(d.why ? `${d.why}: “${d.line}”.` : "Twin could not read that log. Check one night a line.");
    }
    drawFull(data);
    renderResults(data);
    if (data.ai) askClaude(data);
  } catch {
    setError("Twin could not reach the model. Check your connection and try again.");
  } finally {
    buildBtn.removeAttribute("aria-busy");
    buildBtn.disabled = false;
    buildBtn.textContent = "Build my twin";
  }
}

form.addEventListener("submit", (e) => { e.preventDefault(); build(); });
$("sample").addEventListener("click", async () => {
  const res = await fetch("/api/sample");
  nightsEl.value = (await res.json()).text;
  build();
});
drawEmpty();
