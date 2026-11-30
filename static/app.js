const $ = (id) => document.getElementById(id);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const two = (n) => String(n).padStart(2, "0");
const total = (o) => Object.values(o).reduce((a, b) => a + b, 0);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const idle = window.requestIdleCallback || ((f) => setTimeout(f, 400));

function h(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k.startsWith("on")) e[k] = v;
    else if (k === "class") e.className = v;
    else if (v != null && v !== false) e.setAttribute(k, v);
  }
  e.append(...kids.flat(Infinity).filter((k) => k != null && k !== false && k !== ""));
  return e;
}
function s(tag, props = {}, text) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(props)) e.setAttribute(k, v);
  if (text != null) e.textContent = text;
  return e;
}
function show(id) {
  for (const v of document.querySelectorAll(".view")) v.hidden = v.id !== id;
  document.body.dataset.view = id;
  scrollTo(0, 0);
}
let toastTimer;
function toast(msg) {
  $("toast").textContent = msg;
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($("toast").hidden = true), 6500);
}
async function api(path, body, method) {
  const opts = body === undefined ? { method } : body instanceof FormData ? { method: "POST", body }
    : { method: method || "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  let res;
  try { res = await fetch(path, opts); } catch { throw new Error("Take One has stopped running. Start it again, then reload this page."); }
  const out = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(out.detail || `Request failed (${res.status}).`);
  return out;
}
/* Anything destructive asks once, in place. */
function twice(label, act, cls = "link") {
  let sure = false, timer;
  const b = h("button", { type: "button", class: cls, onclick: () => {
    if (sure) return act();
    sure = true;
    b.textContent = "Sure?";
    b.classList.add("sure");
    timer = setTimeout(() => { sure = false; b.textContent = label; b.classList.remove("sure"); }, 2600);
  } }, label);
  return b;
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-drawer]");
  if (b) b.setAttribute("aria-expanded", String($(b.dataset.drawer).classList.toggle("open")));
});

/* ---------- desk ---------- */
const form = $("form");
let state = { questions: [], attempts: [], competencies: [], kinds: {} }, sortBy = "new";
const STARTERS = ["Why do you want to work here?", "Why should we choose you?", "Tell me about a time you worked in a team and disagreed.",
  "What would you do if you were going to miss a deadline?", "Imagine a system suddenly stops working. How would you find and fix the problem?",
  "What is the biggest challenge facing our industry?"];
const short = (k) => (state.kinds[k] || "").replace(/ \(.*/, "");
const key = (c) => (c || "").trim().toLowerCase();

async function refresh() {
  state = await api("/api/state");
  const { kind, competency } = form.elements;
  if (kind.length === 1) kind.append(...Object.entries(state.kinds).map(([k, v]) => h("option", { value: k }, v)));
  if (competency.length === 1) competency.append(...state.competencies.map((c) => h("option", { value: c }, c)));
  drawEmotion(state.emotion);
  drawIndex();
}
function row(n, title, meta, end, act) {
  return h("div", { class: "row" }, h("span", { class: "mono n" }, two(n)),
    h("button", { type: "button", class: "open", onclick: act }, h("span", {}, title), h("span", { class: "mono" }, meta)),
    h("span", { class: "end" }, end));
}
function drawIndex() {
  const names = new Map();
  for (const c of [...state.questions, ...state.attempts.map((a) => a.question)].map((x) => x.company)) if (c && !names.has(key(c))) names.set(key(c), c);
  const all = [...names].sort((a, b) => a[1].localeCompare(b[1])), chosen = names.has($("filter").value) ? $("filter").value : "";
  $("companies").replaceChildren(...all.map(([, c]) => h("option", { value: c })));
  $("filter").replaceChildren(h("option", { value: "" }, "all companies"), ...all.map(([k, c]) => h("option", { value: k }, c)));
  $("filter").value = chosen;
  $("filterbox").hidden = !all.length;
  const match = (c) => !chosen || key(c) === chosen;
  const qs = state.questions.filter((q) => match(q.company)), at = state.attempts.filter((a) => match(a.question.company));
  const fresh = !state.questions.length;
  $("qtitle").textContent = fresh ? "Start with one of these" : "Saved questions";
  $("questions").replaceChildren(...(fresh ? STARTERS.map((t, i) => row(i + 1, t, "", h("span", { class: "go-arrow" }, "↗"), () => fill({ text: t, kind: "", competency: "" })))
    : qs.map((q, i) => row(i + 1, q.text, [q.company, short(q.kind), `${q.limit}s`].filter(Boolean).join(" / "),
      [twice("Remove", () => drop(q), "drop"), h("span", { class: "go-arrow" }, "↗")], () => fill(q)))));
  if (sortBy === "top") at.sort((a, b) => b.overall - a.overall);
  $("sortbox").hidden = at.length < 2;
  for (const b of document.querySelectorAll("[data-sort]")) b.setAttribute("aria-pressed", String(b.dataset.sort === sortBy));
  $("attempts").replaceChildren(...(at.length ? at.map((a, i) => row(i + 1, a.question.text,
    [a.question.company, when(a.created), a.content == null ? "not reviewed" : "reviewed"].filter(Boolean).join(" / "),
    h("span", { class: "score" }, String(a.overall)), () => open(a.id))) : [h("p", { class: "empty" }, "Your first take will appear here.")]));
}
const when = (iso) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short" }) + " " + iso.slice(11, 16);
$("filter").onchange = drawIndex;
for (const b of document.querySelectorAll("[data-sort]")) b.onclick = () => { sortBy = b.dataset.sort; drawIndex(); };
async function drop(q) {
  try { await api("/api/questions", { text: q.text, company: q.company }, "DELETE"); await refresh(); } catch (e) { toast(e.message); }
}
let filled = false; // a saved question's type must not stick to a new question typed over it
function fill(q) {
  for (const k of Object.keys(q)) if (form.elements[k]) form.elements[k].value = q[k];
  filled = true;
  read();
  form.elements.text.focus();
  scrollTo({ top: 0, behavior: "smooth" });
}
/* "1. ...", "2) ...", "- ..." : a pasted list becomes one question per item. */
function splitList(text) {
  const items = text.split(/\r?\n/).reduce((a, l) => {
    const m = l.match(/^\s*(?:(?:Q\s*)?\d{1,2}\s*[.):]|[-*•])\s+(.*)/i);
    if (m) a.push(m[1].trim());
    else if (a.length && l.trim()) a[a.length - 1] += ` ${l.trim()}`;
    return a;
  }, []).filter(Boolean);
  return items.length > 1 ? items : [items[0] || text.trim()];
}
const readForm = () => Object.fromEntries(new FormData(form));
let readTimer, readSeq = 0;
/* As a question is typed, say what kind it is and what it tests. */
function read() {
  clearTimeout(readTimer);
  const list = splitList(form.elements.text.value), seq = ++readSeq;
  if (!list[0]) return $("reads").replaceChildren("Any company. Any question type.");
  if (list.length > 1) return $("reads").replaceChildren(h("b", {}, `${list.length} questions.`), " Save them all, then pick one.");
  readTimer = setTimeout(async () => {
    const o = await api("/api/outline", { ...readForm(), text: list[0] }).catch(() => null);
    if (!o || seq !== readSeq) return;
    $("reads").replaceChildren("Reads as ", h("b", {}, o.label.replace(/ \([^)]*\)/g, "")), ". Tests ", h("b", {}, o.competency), ".",
      o.parts.length > 1 ? ` Asks for ${o.parts.length} things.` : "");
  }, 220);
}
form.elements.text.oninput = () => {
  if (filled) form.elements.kind.value = form.elements.competency.value = "";
  filled = false;
  read();
};
form.elements.kind.onchange = form.elements.competency.onchange = read;
form.elements.text.onkeydown = (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) form.requestSubmit(); };
$("saveq").onclick = async () => {
  if (!form.reportValidity()) return;
  try {
    const list = splitList(form.elements.text.value), base = readForm();
    for (const text of list) await api("/api/questions", { ...base, text });
    await refresh();
    if (list.length > 1) { form.elements.text.value = ""; read(); }
    toast(list.length > 1 ? `${list.length} questions saved.` : "Saved.");
  } catch (e) { toast(e.message); }
};
form.onsubmit = (e) => {
  e.preventDefault();
  const list = splitList(form.elements.text.value);
  if (list.length > 1) return toast("That is a list. Save it for later, then pick one to answer.");
  enter({ ...readForm(), text: list[0] });
};
$("home").onclick = () => { leave(); goHome(); };
function goHome() { closeReview(); show("desk"); refresh().catch((e) => toast(e.message)); }

let emoTimer;
function drawEmotion(e) {
  clearTimeout(emoTimer);
  const b = $("emotion");
  $("emotionnote").hidden = e.installed;
  b.disabled = e.installed || e.running;
  b.textContent = e.installed ? "Installed" : e.running ? `Downloading ${e.pct}%` : e.error ? "Try again" : "Add";
  if (e.error && !e.running) toast(`The add-on could not be installed: ${e.error}`);
  if (e.running) emoTimer = setTimeout(async () => drawEmotion(await api("/api/emotion").catch(() => e)), 2000);
}
$("emotion").onclick = async () => { try { drawEmotion(await api("/api/emotion", {})); } catch (e) { toast(e.message); } };

/* ---------- face tracking ---------- */
let landmarker, loading, calib = null;
function loadLandmarker() {
  return (loading ||= (async () => {
    const { FaceLandmarker, FilesetResolver } = await import("./vendor/vision_bundle.mjs");
    const files = await FilesetResolver.forVisionTasks("./vendor/wasm");
    const make = (delegate) => FaceLandmarker.createFromOptions(files, {
      baseOptions: { modelAssetPath: "./vendor/face_landmarker.task", delegate },
      runningMode: "VIDEO", numFaces: 1, outputFaceBlendshapes: true, outputFacialTransformationMatrixes: true,
    });
    return (landmarker = await make("GPU").catch(() => make("CPU")));
  })().catch((e) => { loading = null; throw e; }));
}
const DEG = 180 / Math.PI, EYE = 30; // a fully turned eye is roughly 30 degrees
function readFace(video) {
  const res = landmarker.detectForVideo(video, performance.now());
  const shapes = res.faceBlendshapes?.[0], mat = res.facialTransformationMatrixes?.[0]?.data;
  if (!shapes || !mat) return { ok: 0 };
  const b = {};
  for (const c of shapes.categories) b[c.categoryName] = c.score;
  const yaw = Math.atan2(mat[8], mat[10]) * DEG, pitch = Math.atan2(mat[9], Math.hypot(mat[8], mat[10])) * DEG;
  const eh = (b.eyeLookOutLeft + b.eyeLookInRight - b.eyeLookInLeft - b.eyeLookOutRight) / 2;
  const ev = (b.eyeLookUpLeft + b.eyeLookUpRight - b.eyeLookDownLeft - b.eyeLookDownRight) / 2;
  const n = (v) => Math.round(v * 1000) / 1000;
  return {
    ok: 1, x: n(yaw + EYE * eh), y: n(pitch + EYE * ev), yaw: n(yaw), pitch: n(pitch), eh: n(eh), ev: n(ev),
    blink: n((b.eyeBlinkLeft + b.eyeBlinkRight) / 2), smile: n((b.mouthSmileLeft + b.mouthSmileRight) / 2),
    brow: n(b.browInnerUp), frown: n((b.browDownLeft + b.browDownRight) / 2),
  };
}
const median = (a) => { const q = [...a].sort((x, y) => x - y); return q.length ? q[q.length >> 1] : 0; };

/* ---------- studio ---------- */
let se = null; // the current session
const alive = (x) => se === x;
const SEGS = 28;
$("vu").append(...Array.from({ length: SEGS }, () => h("i")));
function phase(name, text) { $("studio").dataset.phase = name; $("phase").textContent = text; }
function shutter(stateName, label, hint) {
  $("shutter").dataset.state = stateName;
  $("shutter").setAttribute("aria-label", label);
  $("shutter").disabled = stateName === "wait";
  $("hint").textContent = hint;
}
function cleanup(x) {
  clearInterval(x.faceTimer);
  clearInterval(x.clockTimer);
  clearInterval(x.lookTimer);
  cancelAnimationFrame(x.vuFrame);
  x.ac?.close().catch(() => {});
  x.stream?.getTracks().forEach((t) => t.stop());
  $("live").srcObject = null;
  $("dot").hidden = true;
  $("plan").hidden = true;
}
function leave() {
  const x = se;
  se = null;
  if (!x) return;
  if (x.rec && x.rec.state !== "inactive") { x.rec.onstop = null; x.rec.stop(); }
  x.next?.();
  cleanup(x);
}
$("cancel").onclick = () => { leave(); goHome(); };
$("hide").onclick = () => { $("hide").textContent = document.querySelector(".frame").classList.toggle("off") ? "Show my video" : "Hide my video"; };
$("recal").onclick = () => { calib = null; toast("The eye line will be set again before your next take."); };
$("shutter").onclick = () => se?.next?.();

/* Sound meter, and plain-words notes on whether you can be heard and seen. */
function meters(x) {
  x.ac = new AudioContext();
  const an = x.ac.createAnalyser(), buf = new Float32Array(2048), segs = [...$("vu").children];
  an.fftSize = 2048;
  x.ac.createMediaStreamSource(x.stream).connect(an);
  let hold = -90;
  x.heard = { peak: -90, floor: 0, clip: 0 };
  const tick = () => {
    an.getFloatTimeDomainData(buf);
    let sq = 0, pk = 0;
    for (const v of buf) { sq += v * v; pk = Math.max(pk, Math.abs(v)); }
    const db = 10 * Math.log10(sq / buf.length + 1e-9);
    hold = Math.max(db, hold - 1.1);
    const lit = Math.round(clamp((hold + 58) / 50, 0, 1) * SEGS);
    segs.forEach((e, i) => { const c = i < lit ? (i > SEGS * 0.93 ? "on clip" : i > SEGS * 0.74 ? "on hot" : "on") : ""; if (e.className !== c) e.className = c; });
    x.heard.peak = Math.max(x.heard.peak - 0.16, db);
    x.heard.floor = Math.min(x.heard.floor + 0.12, db);
    x.heard.clip = pk > 0.985 ? 60 : Math.max(0, x.heard.clip - 1);
    x.vuFrame = requestAnimationFrame(tick);
  };
  tick();
}
function look(x, cam) {
  const cv = h("canvas", { width: 32, height: 18 }), cx = cv.getContext("2d", { willReadFrequently: true });
  const mic = h("p", {}, "Say something."), light = h("p", {}, "Checking the light."), eyes = h("p", {}, "Looking for you.");
  $("notes").replaceChildren(...(cam ? [mic, light, eyes] : [mic]));
  const set = (el, ok, text) => { const c = ok == null ? "" : ok ? "ok" : "warn"; if (el.className !== c) el.className = c; if (el.textContent !== text) el.textContent = text; };
  x.lookTimer = setInterval(() => {
    const { peak, floor, clip } = x.heard;
    if (clip) set(mic, false, "Too loud. Ease back a little.");
    else if (peak < -56) set(mic, null, "Say something. I can't hear you yet.");
    else if (peak < -42) set(mic, false, "A little quiet. Move closer to the mic.");
    else if (floor > -38) set(mic, false, "You're clear, but the room is noisy.");
    else set(mic, true, "Mic sounds crisp.");
    if (!cam || $("live").readyState < 2) return;
    cx.drawImage($("live"), 0, 0, 32, 18);
    const px = cx.getImageData(0, 0, 32, 18).data;
    let mid = 0, edge = 0, nm = 0, ne = 0;
    for (let y = 0; y < 18; y++) for (let i = 0; i < 32; i++) {
      const o = (y * 32 + i) * 4, l = 0.3 * px[o] + 0.59 * px[o + 1] + 0.11 * px[o + 2];
      if (i > 9 && i < 22 && y > 3) { mid += l; nm++; } else { edge += l; ne++; }
    }
    mid /= nm; edge /= ne;
    if (mid < 55) set(light, false, "You're a bit dark. Face a window or lamp.");
    else if (edge > mid + 70) set(light, false, "The light is behind you. Turn around.");
    else if (mid > 215) set(light, false, "The light is too strong on you.");
    else set(light, true, "Good light.");
    if (!landmarker) return set(eyes, null, "Getting ready to follow your eyes.");
    let f = { ok: 0 };
    try { f = readFace($("live")); } catch { /* frame not ready */ }
    if (!f.ok) set(eyes, false, "Step into the frame.");
    else if (Math.abs(f.yaw) > 18) set(eyes, false, "Turn to face the camera.");
    else set(eyes, true, "I can see your eyes.");
  }, 350);
}
function press(x) { return new Promise((r) => { x.next = () => { x.next = null; r(); }; }); }

async function calibrate(x) {
  clearInterval(x.lookTimer);
  shutter("wait", "Setting your eye line", "Four seconds.");
  const grab = async (text) => {
    $("phase").textContent = text;
    await sleep(900);
    const pts = [], end = performance.now() + 1300;
    while (performance.now() < end && alive(x)) {
      const f = readFace($("live"));
      if (f.ok && f.blink < 0.5) pts.push(f);
      await sleep(50);
    }
    return pts.length > 6 ? [median(pts.map((p) => p.x)), median(pts.map((p) => p.y))] : null;
  };
  const lens = await grab("Look into the lens");
  if (!alive(x)) return;
  $("dot").hidden = false;
  const screen = await grab("Now the ring on screen");
  $("dot").hidden = true;
  calib = lens ? { lens, screen } : null;
  if (!lens && alive(x)) toast("I couldn't find your face, so eye contact will be estimated.");
}
function tape(limit, t) {
  const W = $("tape").clientWidth || 400, el = $("tape");
  if (el.dataset.key !== `${limit}/${W}`) {
    el.dataset.key = `${limit}/${W}`;
    el.replaceChildren();
    for (let i = 0; i <= limit; i += 5) {
      const big = i % 15 === 0, x = (i / limit) * W;
      el.append(s("line", { x1: x, x2: x, y1: 0, y2: big ? 10 : 5 }));
      if (big && limit <= 240 && (i + 8 < limit || i === 0)) el.append(s("text", { x: i ? x : 0, y: 23, "text-anchor": i ? "middle" : "start" }, mmss(i)));
    }
    el.append(s("line", { class: "done", x1: 0, x2: 0, y1: 0, y2: 0 }));
  }
  el.lastChild.setAttribute("x2", clamp(t / limit, 0, 1) * W);
}

async function enter(q) {
  if (se) return;
  const x = (se = { q }), cam = $("usecam").checked, limit = Number(q.limit) || 90, think = Number(q.think);
  closeReview();
  show("studio");
  document.querySelector(".frame").className = `frame${cam ? "" : " sound"}`;
  $("hide").textContent = "Hide my video";
  $("hide").hidden = $("recal").hidden = !cam;
  $("reticle").classList.toggle("off", !cam || !$("reticleon").checked);
  $("stageq").textContent = q.text;
  $("clock").textContent = mmss(limit);
  $("notes").replaceChildren();
  $("notes").hidden = false;
  tape(limit, 0);
  phase("room", "Green room");
  shutter("wait", "Getting ready", "One moment.");
  try {
    x.stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
      video: cam && { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 } },
    });
  } catch (e) {
    leave();
    show("desk");
    const why = { NotAllowedError: "Allow the camera and microphone for this page, then try again.",
      NotFoundError: "No camera or microphone found. Open Options and untick the camera to record sound only.",
      NotReadableError: "Another app is using the camera or microphone." }[e.name];
    return toast(why || `The camera or microphone could not start: ${e.message}`);
  }
  if (!alive(x)) return cleanup(x);
  $("live").srcObject = x.stream;
  await $("live").play().catch(() => {});
  meters(x);
  look(x, cam);
  if (cam) loadLandmarker().catch((e) => { console.error(e); toast("Eye tracking could not load. This take will be judged on words and voice."); });
  shutter("idle", think > 0 ? "Start thinking time" : "Start recording", "Press when you're ready.");
  await press(x);
  if (!alive(x)) return;
  if (cam && loading) {
    $("phase").textContent = "Getting ready";
    shutter("wait", "Getting ready", "One moment.");
    await loadLandmarker().catch(() => {});
    if (alive(x) && landmarker && !calib) await calibrate(x).catch((e) => console.error(e));
    if (!alive(x)) return;
  }
  clearInterval(x.lookTimer);
  if (think > 0) {
    $("notes").hidden = true;
    if ($("showplan").checked) showPlan(x, q);
    phase("think", "Thinking time");
    shutter("armed", "Start recording now", "Press to start early.");
    let left = think;
    $("clock").textContent = mmss(left);
    const pressed = press(x);
    x.clockTimer = setInterval(() => { $("clock").textContent = mmss(--left); if (left <= 0) x.next?.(); }, 1000);
    await pressed;
    clearInterval(x.clockTimer);
    if (!alive(x)) return;
  }
  $("plan").hidden = true;
  record(x, cam, limit);
}
async function showPlan(x, q) {
  const o = await api("/api/outline", q).catch(() => null);
  if (!o || !alive(x) || $("studio").dataset.phase === "rec") return;
  const item = (a, b) => h("li", {}, h("div", {}, h("b", {}, a), b && h("span", {}, b)));
  $("plan").replaceChildren(h("h2", {}, o.label.replace(/ \([^)]*\)/g, "")), h("span", { class: "mono" }, `Tests ${o.competency}`),
    h("ol", {}, ...(o.parts.length > 1 ? o.parts.map((p) => item(p, "")) : []), ...o.elements.map((e) => item(e.name[0].toUpperCase() + e.name.slice(1), e.prompt))));
  $("plan").hidden = false;
}
function record(x, cam, limit) {
  const kinds = cam ? ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm", "video/mp4"] : ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"];
  const mime = kinds.find((m) => MediaRecorder.isTypeSupported(m));
  const chunks = [], samples = [];
  const rec = (x.rec = new MediaRecorder(x.stream, { mimeType: mime, videoBitsPerSecond: 1_200_000, audioBitsPerSecond: 96_000 }));
  let started = false;
  const stop = () => rec.state !== "inactive" && rec.stop();
  rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  rec.onerror = (e) => toast(`Recording problem: ${e.error?.message || "unknown"}`);
  rec.onstart = () => {
    started = true;
    const t0 = performance.now();
    phase("rec", "Recording");
    shutter("rec", "Finish", "Press to finish.");
    x.next = () => { x.next = null; stop(); };
    const tick = () => {
      const t = (performance.now() - t0) / 1000;
      $("clock").textContent = mmss(Math.max(0, Math.ceil(limit - t)));
      tape(limit, t);
      if (t >= limit) stop();
    };
    tick();
    x.clockTimer = setInterval(tick, 100);
    if (cam && landmarker) x.faceTimer = setInterval(() => {
      try { samples.push({ t: Math.round(performance.now() - t0) / 1000, ...readFace($("live")) }); } catch (e) { console.error(e); }
    }, 66);
  };
  rec.onstop = async () => {
    cleanup(x);
    show("work");
    try {
      const blob = new Blob(chunks, { type: mime }), fd = new FormData();
      fd.append("video", blob, "take");
      fd.append("audio", await toWav(blob), "take.wav");
      fd.append("meta", JSON.stringify({ question: x.q, face: samples.length ? { calib, samples } : null }));
      const { id } = await api("/api/analyze", fd);
      se = null;
      await refresh();
      await open(id);
    } catch (e) {
      se = null;
      goHome();
      toast(e.message);
    }
  };
  rec.start(1000);
  shutter("wait", "Starting", "");
  setTimeout(() => {
    if (!alive(x) || started) return;
    leave();
    goHome();
    toast("The microphone is sending no sound. Check it is plugged in, unmuted and chosen in the browser.");
  }, 4000);
}
/* The browser decodes its own recording, so the app needs no media codecs. */
async function toWav(blob) {
  const ac = new OfflineAudioContext(1, 16000, 16000);
  let buf;
  try { buf = await ac.decodeAudioData(await blob.arrayBuffer()); } catch { throw new Error("The recording had no readable sound. Please try again."); }
  const ch = Array.from({ length: buf.numberOfChannels }, (_, i) => buf.getChannelData(i)), n = buf.length;
  const out = new DataView(new ArrayBuffer(44 + n * 2)), str = (o, t) => [...t].forEach((c, i) => out.setUint8(o + i, c.charCodeAt(0)));
  str(0, "RIFF"); out.setUint32(4, 36 + n * 2, true); str(8, "WAVEfmt "); out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true);
  out.setUint32(24, 16000, true); out.setUint32(28, 32000, true); out.setUint16(32, 2, true); out.setUint16(34, 16, true); str(36, "data"); out.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) { let v = 0; for (const c of ch) v += c[i]; out.setInt16(44 + i * 2, clamp(v / ch.length, -1, 1) * 32767, true); }
  return new Blob([out], { type: "audio/wav" });
}

/* ---------- review ---------- */
let poll, player, seen;
function closeReview() { history.replaceState(null, "", location.pathname); clearInterval(poll); player = current = null; $("review").replaceChildren(); $("tip").hidden = true; }
async function open(id) {
  let d;
  try { d = await api(`/api/attempts/${id}`); } catch (e) { return toast(e.message); }
  closeReview();
  render(d);
  show("review");
  history.replaceState(null, "", `#${id}`);
  seen = JSON.stringify(d.review);
  poll = setInterval(async () => {
    const was = pasted, n = await api(`/api/attempts/${id}`).catch(() => null);
    if (!n || was !== pasted || current?.id !== id || JSON.stringify(n.review) === seen) return;
    seen = JSON.stringify(n.review);
    const y = scrollY;
    $("review").replaceChildren();
    render(n);
    scrollTo(0, y);
    toast("The review has arrived.");
  }, 4000);
}
const tone = (v) => (v >= 70 ? "var(--good)" : v >= 45 ? "var(--mid)" : "var(--bad)");
function seg(v, n = 20) {
  const e = h("div", { class: "seg", role: "img", "aria-label": `${v} of 100`, style: `--c:${tone(v)}` });
  for (let i = 0; i < n; i++) e.append(h("i", { class: v > 0 && i < Math.max(1, Math.round((v / 100) * n)) ? "on" : "" }));
  return e;
}
function fold(n, title, ...body) {
  const d = h("div", { class: "drawer" }, h("div", {}, ...body));
  return h("section", { class: "fold" }, h("button", { type: "button", "aria-expanded": "false", onclick: (e) => e.currentTarget.setAttribute("aria-expanded", String(d.classList.toggle("open"))) },
    h("span", { class: "mono" }, two(n)), h("span", {}, title), h("i", {}, "+")), d);
}
const AREA = { content: "Content", words: "Words", delivery: "Delivery" };

function render(d) {
  const { report: rep, review: rv, summary: sum, id } = d, { speech: sp, prose: pr, face: fc, emotion: em, question: q } = rep;
  const dur = Math.max(sp.duration, 1);
  current = d;
  const same = state.attempts.filter((a) => a.question.text === q.text && a.question.company === q.company).sort((a, b) => a.id.localeCompare(b.id));
  const nth = Math.max(0, same.findIndex((a) => a.id === id)), prev = same[nth - 1];

  /* player */
  const video = h("video", { src: `/media/${id}`, playsinline: "", preload: "auto" });
  const label = h("span", { class: "mono" }, `Play  ${mmss(dur)}`);
  const box = h("div", { class: `player${fc ? "" : " audio"}`, role: "button", tabindex: "0", "aria-label": "Play or pause" }, video, label);
  const toggle = () => (video.paused ? video.play().catch(() => {}) : video.pause());
  const seek = (t, play = true) => { video.currentTime = clamp(t, 0, dur - 0.05); if (play) video.play().catch(() => {}); };
  box.onclick = toggle;
  player = { toggle, seek, video };
  const ts = (t) => t == null ? h("span") : h("button", { type: "button", class: "ts", onclick: () => seek(t - 0.6) }, `${mmss(t)} ↗`);

  /* transcript */
  const marks = [], tr = h("div", { class: "transcript" });
  const ev = [
    ...sp.words.map((w) => ({ t: w.s, e: w.e, text: w.w, cls: w.f ? "fill" : w.sf ? "soft" : "" })),
    ...sp.fillers.filter((f) => f.how === "sound").map((f) => ({ t: f.t, e: f.e, text: f.text, cls: "fill" })),
    ...sp.pauses.filter((p) => p.d >= 0.8).map((p) => ({ t: p.t + 0.01, e: p.t + p.d, text: `${p.d.toFixed(1)}s`, cls: p.kind === "natural" ? "pause" : "pause bad" })),
  ].sort((a, b) => a.t - b.t);
  for (const x of ev) {
    const el = h("span", { class: x.cls, onclick: () => seek(x.t - 0.3) }, x.text);
    marks.push([x, el]);
    tr.append(el, " ");
  }
  const track = scrub(sp, fc, dur, seek);
  const sync = () => {
    const t = video.currentTime;
    track.move(t);
    label.textContent = `${video.paused ? "Play" : "Pause"}  ${mmss(t)} / ${mmss(dur)}`;
    for (const [x, el] of marks) { const on = !video.paused && t >= x.t && t < x.e; if (on !== el.classList.contains("now")) el.classList.toggle("now", on); }
    if (!video.paused && document.contains(video)) requestAnimationFrame(sync);
  };
  video.onplay = video.onpause = video.onseeked = sync;

  /* fixes */
  const fix = (f, i) => {
    const cut = f.text.search(/[.:](?= )/), first = cut > 0 && cut < 90 ? f.text.slice(0, cut + 1) : f.text, rest = first === f.text ? "" : f.text.slice(cut + 1).trim().replace(/^./, (c) => c.toUpperCase());
    return h("div", { class: "fix" }, h("span", { class: "mono" }, two(i + 1)),
      h("div", {}, h("strong", {}, first.replace(/:$/, ".")), rest && h("span", { class: "more" }, rest), h("span", { class: "mono tag" }, AREA[f.area] || f.area)), ts(f.t));
  };
  const top = sum.fixes.slice(0, 3), more = sum.fixes.slice(3);
  const moreBox = h("div", { class: "drawer" }, h("div", {}, more.map((f, i) => fix(f, i + 3))));
  const moreBtn = more.length ? h("button", { type: "button", class: "link", "aria-expanded": "false", style: "margin-top:14px", onclick: () =>
    moreBtn.setAttribute("aria-expanded", String(moreBox.classList.toggle("open"))) }, `${more.length} more `, h("i", {}, "↘")) : null;

  let fn = 0;
  const bands = sum.ranked.map((g) => h("section", { class: "band" },
    h("div", {}, h("h2", {}, g.name), h("span", { class: "mono" }, g.why)),
    h("div", {}, g.rows.map((r) => h("div", { class: "rank" }, h("span", { class: "mono" }, two(++fn)), h("span", {}, r.name),
      r.value == null ? h("span", { class: "seg" }) : seg(r.value), h("span", { class: "v" }, r.value == null ? "–" : String(r.value)), h("span", { class: "mono why" }, r.note))))));

  $("review").replaceChildren(
    h("div", { class: "slate mono" }, h("div", {}, h("span", {}, `Take ${two(nth + 1)}`), q.company && h("span", {}, q.company), h("span", {}, short(q.kind)), h("span", {}, when(rep.created))),
      h("div", {}, h("button", { type: "button", class: "link mono", onclick: () => { fill(q); enter(q); } }, "Take it again ↗"),
        twice("Delete", async () => { try { await api(`/api/attempts/${id}`, undefined, "DELETE"); goHome(); } catch (e) { toast(e.message); } }, "link mono"))),
    h("div", { class: "top" }, h("div", {}, h("h1", {}, sum.headline), h("p", { class: "quiet", style: "margin:18px 0 0;max-width:62ch" }, q.text)),
      h("div", { class: "total" }, h("span", { class: "score" }, String(sum.overall)),
        h("span", { class: "mono" }, sum.provisional ? ["Provisional, content not marked. ", h("button", { type: "button", class: "link", onclick: () => $("marking").scrollIntoView({ behavior: "smooth", block: "center" }) }, "Mark it ", h("i", {}, "↓"))] : "Content, words and delivery"),
        prev && h("span", { class: "mono", style: "margin-top:2px" }, sum.overall === prev.overall ? "Same as last take" : `${sum.overall > prev.overall ? "Up" : "Down"} ${Math.abs(sum.overall - prev.overall)} on last take`))),
    h("div", { class: "cols" },
      h("div", {}, h("h2", {}, top.length ? "Fix these first" : "Nothing to fix"), top.length ? top.map(fix) : h("p", { class: "quiet", style: "margin-top:12px" }, "A clean take."), moreBtn, moreBox),
      h("div", {}, box, track.el, h("div", { class: "keys mono" }, h("span", { style: "--c:var(--bad)" }, "filler"), h("span", { style: "--c:var(--ink)" }, "hard pause"), fc?.glances && h("span", { style: "--c:var(--mid)" }, "eyes away")))),
    ...bands,
    notes(d),
    pr.elements && fold(1, `Answer shape: ${pr.elements.filter((e) => e.heard).length} of ${pr.elements.length} heard`,
      h("div", { class: "shape" }, pr.elements.map((e) => h("div", {}, h("span", { class: `mono ${e.heard ? "yes" : "no"}` }, e.heard ? "heard" : "missing"), h("b", {}, e.name[0].toUpperCase() + e.name.slice(1)), h("span", { class: "quiet" }, e.prompt)))),
      h("p", { class: "quiet" }, "Based on the words used. Marking judges whether each was done well.")),
    fold(2, "Transcript", tr),
    fold(3, "Pitch and pace", pitch(sp, dur, seek)),
    fold(4, "All measurements", facts(rep),
      h("p", { class: "quiet", style: "max-width:70ch" }, `These are practice scores, not any employer's. HireVue says its AI scores only the transcript; delivery counts when a person watches. ${fc?.calib_warning || ""}`)));
}

/* ---------- marking: copy to any AI chat, paste the reply back ---------- */
const CHATS = { ChatGPT: "https://chatgpt.com/", Gemini: "https://gemini.google.com/app", Claude: "https://claude.ai/new" };
const AGAIN = "Your reply could not be read. Reply again with only the complete JSON in one code block, in the shape I gave, with straight quotes and every field filled in.";
const PASTE = /Mac/.test(navigator.platform) ? "Cmd V" : "Ctrl V";
let sent = null, current = null, pasted = 0;
async function copy(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch { toast("The browser blocked copying. Use “Save as .md” and attach the file instead."); return false; }
}
async function handOff(d, chat) {
  if (!(await copy(d.request))) return;
  sent = { id: d.id, by: chat };
  if (CHATS[chat]) window.open(CHATS[chat], "_blank", "noopener");
  toast(`Copied. Paste it into ${chat || "your AI chat"} and send, then copy the reply.`);
}
function saveMd(d) {
  const a = h("a", { href: URL.createObjectURL(new Blob([d.request], { type: "text/markdown" })), download: `take-one-${d.id}.md` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  sent = { id: d.id, by: null };
}
async function readReply(text) {
  const d = current;
  if (!d) return;
  pasted++;
  try {
    await api(`/api/attempts/${d.id}/review`, { text, by: sent?.id === d.id ? sent.by : null });
    sent = null;
    const n = await api(`/api/attempts/${d.id}`);
    if (current?.id !== d.id) return;
    seen = JSON.stringify(n.review);
    pasted++;
    await refresh();
    render(n);
    scrollTo({ top: 0, behavior: "smooth" });
    toast(`Marked: ${n.review.content_score} of 100 for content.`);
  } catch (e) {
    const out = $("replymsg");
    if (current?.id !== d.id || !out) return;
    $("marking").classList.add("open");
    out.replaceChildren(h("span", {}, e.message), ...(/cut off|has no/.test(e.message) ? [h("button", { type: "button", class: "link", onclick: async () => {
      if (await copy(AGAIN)) toast("Copied. Send it in the same chat, then copy the new reply.");
    } }, "Copy a message asking it to try again")] : []));
    out.hidden = false;
    out.scrollIntoView({ block: "nearest" });
  }
}
document.addEventListener("paste", (e) => {
  if (document.body.dataset.view !== "review" || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
  e.preventDefault();
  readReply(e.clipboardData.getData("text/plain"));
});
function marking(d, opened) {
  const button = (label, act) => h("button", { type: "button", class: "link", onclick: act }, label);
  const step = (n, title, ...more) => h("li", {}, h("span", { class: "mono" }, two(n)), h("div", {}, h("b", {}, title), more.length > 0 && h("div", { class: "acts" }, more)));
  return h("div", { id: "marking", class: `drawer${opened ? " open" : ""}` }, h("div", {}, h("ol", { class: "steps" },
    step(1, "Copy this take and open a chat", ...Object.keys(CHATS).map((c) => button(`${c} ↗`, () => handOff(d, c))), button("Just copy", () => handOff(d, null)), button("Save as .md", () => saveMd(d))),
    step(2, "Paste it there and send"),
    step(3, `Copy the whole reply, then press ${PASTE} here`, button("Paste reply", async () => {
      let t;
      try { t = await navigator.clipboard.readText(); } catch { return toast(`The browser blocked reading the clipboard. Press ${PASTE} instead.`); }
      readReply(t);
    }))), h("div", { id: "replymsg", class: "replymsg", role: "alert", hidden: "" }),
    h("p", { class: "quiet small" }, "Sends the question, your words and any saved company notes. Your video and delivery scores stay here. The chat's own privacy rules apply to what you paste.")));
}
function notes(d) {
  const v = d.review;
  const body = h("div", { class: "note" });
  const ul = (t, a) => a?.length ? [h("h3", {}, t), h("ul", {}, a.map((x) => h("li", {}, x)))] : [];
  if (!v) body.append(h("p", { class: "lead-text" }, "Is the answer any good, and are its facts right?"), marking(d, true));
  else {
    body.append(h("p", { class: "lead-text" }, v.verdict));
    if (v.parts?.length) body.append(h("h3", {}, "Did you answer it?"), h("ul", {}, v.parts.map((p) => h("li", {}, h("b", { class: p.answered }, `${p.answered[0].toUpperCase()}${p.answered.slice(1)}. `), p.part, p.note && h("div", { class: "quiet" }, p.note)))));
    body.append(...ul("Keep", v.strengths), ...ul("Change", v.fixes));
    if (v.fact_checks?.length) body.append(h("h3", {}, "Claims checked"), h("ul", {}, v.fact_checks.map((f) => h("li", {}, h("b", { class: f.verdict }, `${f.verdict[0].toUpperCase()}${f.verdict.slice(1)}. `), f.claim,
      f.note && h("div", { class: "quiet" }, f.note), /^https:\/\//.test(f.source || "") && h("a", { class: "mono", href: f.source, target: "_blank", rel: "noreferrer noopener" }, `${host(f.source)} ↗`)))),
      h("p", { class: "quiet small" }, "AI chats can cite pages that do not say what they claim. Open a source before relying on it."));
    for (const c of v.competencies || []) body.append(h("h3", {}, `${c.name}, level ${c.level} of 5`), h("ul", {}, h("li", {}, c.evidence), c.next && h("li", { class: "quiet" }, `To go up: ${c.next}`)));
    if (v.research_to_add) body.append(...ul("Worth adding", [v.research_to_add]));
    if (v.follow_up_question) body.append(...ul("Likely follow-up", [v.follow_up_question]));
    const again = marking(d, false);
    body.append(h("button", { type: "button", class: "link", "aria-expanded": "false", style: "margin:10px 0 18px", onclick: (e) => e.currentTarget.setAttribute("aria-expanded", String(again.classList.toggle("open"))) }, "Mark it again ", h("i", {}, "↘")), again);
  }
  return h("section", { class: "band" }, h("div", {}, h("h2", {}, "Content review"), h("span", { class: "mono" }, v ? `${v.content_score} of 100, marked by ${v.by || "Claude"}` : "Not marked yet")), body);
}
const host = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return "source"; } };

function facts(rep) {
  const { speech: sp, prose: pr, face: fc, emotion: em, question: q } = rep, f = (v, l) => h("div", {}, h("b", {}, String(v)), l);
  return h("div", { class: "facts" },
    f(`${Math.round(sp.speaking_span)}s / ${q.limit}s`, "speaking time"), f(sp.word_count, "words"), f(sp.wpm, "words a minute"),
    f(sp.fillers.length, "filler sounds"), f(sp.soft.length, "padding phrases"), f(sp.stumbles.length, "restarts"),
    f(sp.pauses.filter((p) => p.kind !== "natural").length, "hard pauses"), f(`${sp.start_delay}s`, "before first word"),
    sp.clarity_pct != null && f(`${sp.clarity_pct}%`, "transcription confidence"), f(sp.pitch_sd ?? "–", "pitch movement, semitones"),
    em && [f(em.avg.energy, "vocal energy, 0 to 1"), f(em.avg.confidence, "vocal confidence"), f(em.avg.positivity, "vocal positivity")],
    fc && !fc.unreliable && [f(`${fc.lens_pct}%`, fc.calibrated ? "eyes on lens" : "eyes on lens, estimated"), f(`${fc.longest_away}s`, "longest look away"), f(fc.reading.length, "possible reading moments"),
      f(`${fc.smile_pct}%`, "smiling"), f(fc.blinks_per_min, "blinks a minute")],
    f(`${pr.i} / ${pr.we}`, "I / we"), f(pr.numbers.length, "numbers used"), f(pr.avg_sentence, "words a sentence"), f(total(pr.hedges), "hedges"),
    f(pr.repeated.map(([w, c]) => `${w} ${c}`).join(", ") || "none", "overused words"));
}
function hover(el, at, label) {
  el.addEventListener("pointermove", (e) => {
    const t = at(e);
    $("tip").textContent = e.target.dataset?.tip || label(t);
    $("tip").hidden = false;
    $("tip").style.left = `${Math.min(e.clientX + 12, innerWidth - 190)}px`;
    $("tip").style.top = `${e.clientY + 16}px`;
  });
  el.addEventListener("pointerleave", () => ($("tip").hidden = true));
}
/* Tape under the player: a tick every five seconds, with marks for what went wrong. */
function scrub(sp, fc, dur, seek) {
  const W = 1000, X = (t) => (clamp(t, 0, dur) / dur) * W;
  const el = s("svg", { class: "track", viewBox: `0 0 ${W} 66`, preserveAspectRatio: "none", role: "slider", "aria-label": "Position in the recording", tabindex: 0 });
  const nons = { "vector-effect": "non-scaling-stroke" };
  for (let t = 0; t <= dur; t += 5) el.append(s("line", { x1: X(t), x2: X(t), y1: 0, y2: t % 15 ? 7 : 14, stroke: "var(--mute)", ...nons }));
  const lane = (y, items, c) => { for (const [a, b, tip] of items) el.append(s("rect", { x: X(a), y, width: Math.max(5, X(b) - X(a)), height: 9, fill: c, "data-tip": tip })); };
  lane(24, sp.fillers.map((f) => [f.t, Math.max(f.e, f.t + 0.3), `${f.text} at ${mmss(f.t)}`]), "var(--bad)");
  lane(38, sp.pauses.filter((p) => p.kind !== "natural").map((p) => [p.t, p.t + p.d, `${p.d.toFixed(1)}s pause`]), "var(--ink)");
  lane(52, (fc?.glances || []).map((g) => [g.t, g.t + g.d, `Looking ${g.dir}, ${g.d.toFixed(1)}s`]), "var(--mid)");
  const head = s("line", { x1: 0, x2: 0, y1: 0, y2: 66, stroke: "var(--accent)", "stroke-width": 2, ...nons });
  el.append(head);
  const at = (e) => { const r = el.getBoundingClientRect(); return clamp((e.clientX - r.left) / r.width, 0, 1) * dur; };
  el.onpointerdown = (e) => { el.setPointerCapture(e.pointerId); seek(at(e), false); };
  el.addEventListener("pointermove", (e) => { if (e.buttons) seek(at(e), false); });
  hover(el, at, mmss);
  return { el, move: (t) => { head.setAttribute("x1", X(t)); head.setAttribute("x2", X(t)); } };
}
function pitch(sp, dur, seek) {
  const W = 1000, H = 190, X = (t) => (Math.min(t, dur) / dur) * W, Y = (v) => 70 - (clamp(v, -9, 9) / 9) * 62;
  const el = s("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", role: "img", "aria-label": "Pitch and pace over time", style: "cursor:pointer" });
  const text = (x, y, t, anchor = "start") => el.append(s("text", { x, y, "text-anchor": anchor, style: "font:11.5px var(--mono);fill:var(--mute)" }, t));
  for (const [a, b] of sp.flat) el.append(s("rect", { x: X(a), y: 0, width: X(b) - X(a), height: 140, fill: "var(--off)", "data-tip": "Flat stretch" }));
  el.append(s("line", { x1: 0, x2: W, y1: Y(0), y2: Y(0), stroke: "var(--line)" }));
  let path = "", pen = false;
  for (const [t, v] of sp.contour) { if (v == null) { pen = false; continue; } path += `${pen ? "L" : "M"}${X(t + 0.125).toFixed(1)} ${Y(v).toFixed(1)}`; pen = true; }
  el.append(s("path", { d: path, fill: "none", stroke: "var(--ink)", "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round", "pointer-events": "none" }));
  for (const p of sp.pace) text(X(p.t), 162, String(p.wpm), "middle");
  text(0, 12, "Pitch"); text(0, 162, sp.pace[0]?.t > 8 ? "Pace" : "");
  for (let t = 0; t <= dur; t += dur > 60 ? 15 : 5) text(X(t), 186, mmss(t), t ? (X(t) > W - 20 ? "end" : "middle") : "start");
  const at = (e) => { const r = el.getBoundingClientRect(); return clamp((e.clientX - r.left) / r.width, 0, 1) * dur; };
  el.onclick = (e) => seek(at(e));
  hover(el, at, (t) => { const p = sp.pace.reduce((a, b) => (Math.abs(b.t - t) < Math.abs(a.t - t) ? b : a), sp.pace[0]); return `${mmss(t)}, ${p?.wpm ?? 0} words a minute`; });
  return el;
}

/* ---------- keys ---------- */
document.addEventListener("keydown", (e) => {
  if (/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
  const view = document.body.dataset.view, onButton = e.target.tagName === "BUTTON";
  if (view === "studio" && e.key === "Escape") return $("cancel").click();
  if (view === "studio" && e.key === " " && !onButton) { e.preventDefault(); $("shutter").click(); }
  if (view === "review" && player) {
    if (e.key === " " && !onButton) { e.preventDefault(); player.toggle(); }
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") player.seek(player.video.currentTime + (e.key === "ArrowLeft" ? -5 : 5), false);
  }
});

const asked = location.hash.slice(1);
refresh().then(() => { if (asked) open(asked); idle(() => $("usecam").checked && loadLandmarker().catch(() => {})); }).catch((e) => toast(e.message));
