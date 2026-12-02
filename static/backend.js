/* Where the analysis runs. The page only ever calls api() with the routes server.py serves.
   On a computer, server.py answers them. In the Android app (and the phone preview, android/serve.py) there is no
   server: engine.js answers them inside the page, running the same Python. */
export const phone = location.hostname === "appassets.androidplatform.net" || location.hostname.endsWith(".localhost");
const native = window.TakeOneAndroid; // set by the Android app (MainActivity.java)

export async function api(path, body, method) {
  return phone ? local(path, body, method) : remote(path, body, method);
}

// The Mac app's server stops once no page has called for a while. This keeps it running while the page is open.
if (!phone) setInterval(() => fetch("/api/alive", { cache: "no-store" }).catch(() => {}), 60_000);

async function remote(path, body, method) {
  const opts = body === undefined ? { method } : body instanceof FormData ? { method: "POST", body }
    : { method: method || "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  let res;
  try { res = await fetch(path, opts); } catch { throw new Error("Take One has stopped running. Start it again, then reload this page."); }
  const out = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(out.detail || `Request failed (${res.status}).`);
  return out;
}

/* ---------- the phone ---------- */
let worker, seq = 0;
const waiting = new Map(), media = new Map();
function engine() {
  if (!worker) {
    worker = new Worker(new URL("./engine.js", import.meta.url), { type: "module" });
    worker.onmessage = ({ data }) => {
      const w = waiting.get(data.id);
      if (!w) return;
      if ("progress" in data) return w.progress?.(data.progress);
      waiting.delete(data.id);
      w.done(data);
    };
    worker.onerror = (e) => { for (const w of waiting.values()) w.done({ status: 500, body: { detail: `The phone engine stopped: ${e.message}` } }); waiting.clear(); };
  }
  return worker;
}
function ask(msg, progress) {
  return new Promise((done) => {
    const id = ++seq;
    waiting.set(id, { done, progress });
    engine().postMessage({ ...msg, id });
  });
}
const quiet = () => document.querySelector("#work .quiet");
async function local(path, body, method) {
  let r;
  if (body instanceof FormData) {
    const note = quiet(), was = note?.textContent;
    r = await ask({ take: { meta: body.get("meta"), wav: await body.get("audio").arrayBuffer(), video: body.get("video") } },
      (f) => note && (note.textContent = `Listening for words: ${Math.round(100 * f)}%. Then pauses and tone.`));
    if (note) note.textContent = was;
  } else {
    r = await ask({ path, method: body === undefined ? method : method || "POST", body: body === undefined ? undefined : JSON.stringify(body) });
  }
  if (r.status !== 200) throw new Error(r.body?.detail || `Request failed (${r.status}).`);
  const id = path.split("/")[3];
  if (r.body?.video) {
    if (!media.has(r.body.id)) media.set(r.body.id, URL.createObjectURL(r.body.video));
    r.body.media = media.get(r.body.id);
    delete r.body.video;
  }
  if (method === "DELETE" && media.has(id)) { URL.revokeObjectURL(media.get(id)); media.delete(id); }
  return r.body;
}

/** The address of a take's video: served by server.py on a computer, kept in the page on the phone. */
export const videoUrl = (d) => d.media || `/media/${d.id}`;

if (phone) {
  document.documentElement.classList.add("phone");
  engine().postMessage({ warm: true, speech: true }); // Python and Whisper load while you choose a question
  try { navigator.storage?.persist?.(); } catch {}
}

/* The Android WebView has no clipboard prompt, no downloads and no second windows, so the app lends its own. */
if (native) {
  const clip = navigator.clipboard || (navigator.clipboard = {});
  Object.defineProperty(clip, "readText", { value: async () => native.readClipboard() });
  Object.defineProperty(clip, "writeText", { value: async (t) => native.writeClipboard(String(t)) });
  window.open = (url) => { native.openUrl(String(url)); return null; };
  const click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (!this.download || !this.href.startsWith("blob:")) return click.call(this);
    fetch(this.href).then((r) => r.text()).then((t) => native.saveText(this.download, t));
  };
  const gum = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
  navigator.mediaDevices.getUserMedia = (c = {}) => gum(c.video ? { ...c, video: { facingMode: "user", ...(c.video === true ? {} : c.video) } } : c);
  const dark = () => native.studio(/^(studio|work)$/.test(document.body.dataset.view));
  new MutationObserver(dark).observe(document.body, { attributes: true, attributeFilter: ["data-view"] });
}
