/* The phone's engine, in a worker so the page stays smooth.
   The analysis is the desktop's own Python (service.py and friends) running in Pyodide. Whisper base.en runs in
   ONNX Runtime Web. Takes are kept in this app's private storage: reports in IndexedDB through Pyodide's IDBFS,
   videos as blobs in a second IndexedDB store. Nothing here touches the network. */
const BASE = new URL("./", import.meta.url).href;
const ENGINE = `${BASE}vendor/engine/`;
const PY = ["paths", "voice", "frameworks", "results", "store", "reviews", "analyze", "service"];
const HOME = "/takeone";

let py, service, whisper, chain = Promise.resolve();
const once = (f) => { let p; return () => (p ||= f().catch((e) => { p = null; throw e; })); };

const python = once(async () => {
  const { loadPyodide } = await import(`${ENGINE}pyodide/pyodide.mjs`);
  const p = await loadPyodide({ indexURL: `${ENGINE}pyodide/`, env: { TAKEONE_HOME: HOME } });
  await p.loadPackage("numpy", { messageCallback: () => {} });
  p.FS.mkdirTree("/app");
  await Promise.all(PY.map(async (n) => p.FS.writeFile(`/app/${n}.py`, await (await fetch(`${BASE}py/${n}.py`)).text())));
  p.FS.mkdirTree(HOME);
  p.FS.mount(p.FS.filesystems.IDBFS, {}, HOME);
  await sync(p, true);
  p.runPython("import sys; sys.path.insert(0, '/app')");
  service = p.pyimport("service");
  py = p;
});
const sync = (p, load) => new Promise((ok, no) => p.FS.syncfs(load, (e) => (e ? no(e) : ok())));

/* ---------- Whisper ---------- */
const VERBATIM = "So, um, I was working on the, uh, the project and, you know, erm, I- I think it went well."; // as analyze.py
const speech = once(async () => {
  const T = await import(`${ENGINE}transformers.min.js`);
  T.env.allowRemoteModels = false;
  T.env.allowLocalModels = true;
  T.env.localModelPath = `${new URL(ENGINE).pathname}models/`; // a path: a full URL counts as remote
  T.env.useBrowserCache = false;
  T.env.backends.onnx.wasm.wasmPaths = { mjs: `${ENGINE}ort/ort-wasm-simd-threaded.mjs`, wasm: `${ENGINE}ort/ort-wasm-simd-threaded.wasm` };
  const id = "whisper-base.en";
  const [processor, tokenizer, model] = await Promise.all([
    T.AutoProcessor.from_pretrained(id), T.AutoTokenizer.from_pretrained(id),
    T.WhisperForConditionalGeneration.from_pretrained(id, { dtype: { encoder_model: "q8", decoder_model_merged: "q8" }, device: "wasm" }),
  ]);
  const tok = (t) => tokenizer.convert_tokens_to_ids([t])[0];
  const prompt = [tok("<|startofprev|>"), ...tokenizer.encode(" " + VERBATIM, { add_special_tokens: false }),
    tok("<|startoftranscript|>"), tok("<|notimestamps|>")];
  /* Records how sure Whisper was of each token it chose, as faster-whisper reports. */
  class Sure extends T.LogitsProcessor {
    constructor() { super(); this.p = []; this.last = null; }
    _call(ids, logits) {
      const row = ids[0];
      if (this.last) this.p.push(this.last[Number(row.at(-1))]);
      const x = logits.data, n = x.length;
      let max = -Infinity, sum = 0;
      for (let i = 0; i < n; i++) if (x[i] > max) max = x[i];
      const e = new Float32Array(n);
      for (let i = 0; i < n; i++) sum += (e[i] = Math.exp(x[i] - max));
      for (let i = 0; i < n; i++) e[i] /= sum;
      this.last = e;
      return logits;
    }
  }
  return { T, processor, tokenizer, model, prompt, Sure };
});

async function hear(audio, regions, progress) {
  const { T, processor, tokenizer, model, prompt, Sure } = await speech();
  const words = [], eot = tokenizer.convert_tokens_to_ids(["<|endoftext|>"])[0];
  let done = 0;
  const total = regions.reduce((a, [s, e]) => a + e - s, 0) || 1;
  for (const [s, e] of regions) {
    const clip = audio.subarray(Math.floor(s * 16000), Math.ceil(e * 16000));
    const inputs = await processor(clip);
    const sure = new Sure(), list = new T.LogitsProcessorList();
    list.push(sure);
    const out = await model.generate({ ...inputs, decoder_input_ids: prompt, return_token_timestamps: true,
      num_frames: Math.floor(clip.length / 160), max_new_tokens: 220, logits_processor: list });
    const seq = out.sequences.tolist()[0].map(Number).slice(prompt.length);
    // Each recorded time is where its token ends, so token i runs from the time before it to its own.
    const times = out.token_timestamps.tolist()[0].slice(prompt.length - 1);
    const keep = seq.findIndex((t) => t === eot || t >= eot);
    const n = keep < 0 ? seq.length : keep;
    const tokens = seq.slice(0, n), probs = sure.p.slice(0, n);
    const stamps = tokens.map((_, i) => [times[i] ?? times.at(-1), times[i + 1] ?? times.at(-1)]);
    for (let i = stamps.length - 2; i >= 0; i--) { // a token with no time of its own (often the first) shares the next one's
      const [a] = stamps[i], [, b] = stamps[i + 1];
      if (stamps[i][1] - a < 0.02 && b > a) stamps[i][1] = stamps[i + 1][0] = a + (b - a) * 0.6;
    }
    const [texts, , idx] = tokenizer.combineTokensIntoWords(tokens, "english");
    texts.forEach((w, i) => {
      const ix = idx[i], p = ix.reduce((a, j) => a + (probs[j] ?? 0), 0) / ix.length;
      words.push([w, s + stamps[ix[0]][0], s + stamps[ix.at(-1)][1], p]);
    });
    done += e - s;
    progress(done / total);
  }
  return words;
}

/* ---------- videos ---------- */
const vdb = once(() => new Promise((ok, no) => {
  const r = indexedDB.open("takeone-videos", 1);
  r.onupgradeneeded = () => r.result.createObjectStore("v");
  r.onsuccess = () => ok(r.result);
  r.onerror = () => no(r.error);
}));
async function videos(mode, act) {
  const db = await vdb();
  return new Promise((ok, no) => {
    const tx = db.transaction("v", mode), r = act(tx.objectStore("v"));
    tx.oncomplete = () => ok(r?.result);
    tx.onerror = () => no(tx.error);
  });
}

/* ---------- requests ---------- */
const json = (status, text) => ({ status, body: JSON.parse(text) });
const call = (f, ...a) => { const r = f(...a), v = r.toJs(); r.destroy(); return v; }; // Python tuples, copied out
async function handle({ path, method, body, take }, progress) {
  await python();
  if (take) {
    py.FS.writeFile("/tmp/take.wav", new Uint8Array(take.wav));
    const [raw, regions] = call(service.phone_prepare, "/tmp/take.wav");
    const audio = new Float32Array(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength));
    const words = await hear(audio, JSON.parse(regions), progress);
    const r = json(...call(service.phone_take, take.meta, "/tmp/take.wav", JSON.stringify(words)));
    py.FS.unlink("/tmp/take.wav");
    if (r.status === 200) {
      await videos("readwrite", (s) => s.put(take.video, r.body.id));
      await sync(py, false);
    }
    return r;
  }
  const r = json(...call(service.route, method || "GET", path, body ?? ""));
  if (method === "DELETE" && r.status === 200 && path.startsWith("/api/attempts/")) await videos("readwrite", (s) => s.delete(path.split("/")[3]));
  if (method && method !== "GET") await sync(py, false);
  if (r.status === 200 && !method && path.startsWith("/api/attempts/")) r.body.video = await videos("readonly", (s) => s.get(r.body.id));
  return r;
}

self.onmessage = ({ data }) => {
  if (data.warm) { python().then(() => data.speech && speech()).catch(() => {}); return; }
  const progress = (f) => self.postMessage({ id: data.id, progress: f });
  chain = chain.then(() => handle(data, progress)).then(
    (r) => self.postMessage({ id: data.id, ...r }),
    (e) => { console.error(e); self.postMessage({ id: data.id, status: 500, body: { detail: `The phone engine failed: ${e.message || e}` } }); });
};
