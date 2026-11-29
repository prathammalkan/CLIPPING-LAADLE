// Dual-Engine Motion Render Service (Windows & Linux native):
// Engine A: HyperFrames + GSAP CLI | Engine B: Lemo-Core Playwright Canvas2D + Real Dual-Engine Storyboard + 99-Style Catalog
const http = require("http"), fs = require("fs"), os = require("os"), path = require("path"), { spawn } = require("child_process");

function loadRootEnv() {
  const rootDir = path.resolve(__dirname, "..");
  for (const name of [".env", "env.local", ".env.local"]) {
    const p = path.join(rootDir, name);
    if (!fs.existsSync(p)) continue;
    try {
      for (const rawLine of fs.readFileSync(p, "utf8").split(/\r?\n/)) {
        const line = rawLine.trim();
        if (!line || line.startsWith("#") || !line.includes("=")) continue;
        const idx = line.indexOf("=");
        const k = line.slice(0, idx).trim();
        let v = line.slice(idx + 1).trim();
        if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) v = v.slice(1, -1);
        if (k && v && !(process.env[k] || "").trim()) process.env[k] = v;
      }
    } catch {}
  }
}
loadRootEnv();

const { build, STYLES, LEMO_STYLES, TRANSITIONS } = require("./builder");
const safe = require("./safe");

const DATA = path.resolve(process.env.DATA_DIR || path.join(__dirname, "..", "data"));
const PORT = +process.env.PORT || 3000;
const LEMO_HOME = process.env.LEMO_OPUSCAR_HOME || path.join(os.homedir(), "lemo-opuscar");
const EXTRACTED_LEMO = path.resolve(__dirname, "..", "extracted", "lemo-core");
const FONTS_DIR = path.join(__dirname, "fonts");
const GSAP = require.resolve("gsap/dist/gsap.min.js");
const IS_WIN = process.platform === "win32";
const NPX = IS_WIN ? "npx.cmd" : "npx";
const SAFE_ID_RE = /^[a-zA-Z0-9_-]{1,48}$/;

// Detect NVIDIA NVENC via real probe once at startup (auto-fallback to libx264 when driver/GPU missing)
let HAS_NVENC = false;
if (process.env.USE_NVENC !== "0") {
  try {
    const { execFileSync } = require("child_process");
    execFileSync("ffmpeg", [
      "-hide_banner", "-loglevel", "error",
      "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.1",
      "-c:v", "h264_nvenc", "-f", "null", "-"
    ], { encoding: "utf8", timeout: 6000 });
    HAS_NVENC = true;
  } catch {}
}

// Resolve local hyperframes CLI entry script directly to avoid Windows npx.cmd + shell:true space-path bugs
function findHyperframesCli() {
  const candidates = [
    path.join(__dirname, "node_modules", "hyperframes", "dist", "cli.js"),
    path.join(__dirname, "node_modules", "hyperframes", "bin", "cli.js"),
    path.join(__dirname, "node_modules", "hyperframes", "bin", "hyperframes.js"),
  ];
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  try {
    const pkgPath = require.resolve("hyperframes/package.json", { paths: [__dirname] });
    const pkg = JSON.parse(fs.readFileSync(pkgPath, "utf8"));
    const bin = typeof pkg.bin === "string" ? pkg.bin : (pkg.bin && (pkg.bin.hyperframes || Object.values(pkg.bin)[0]));
    if (bin) {
      const resolved = path.resolve(path.dirname(pkgPath), bin);
      if (fs.existsSync(resolved)) return resolved;
    }
  } catch {}
  return null;
}
const HF_CLI = findHyperframesCli();

function findLemoScript(rel) {
  const p1 = path.join(LEMO_HOME, "core", rel);
  if (fs.existsSync(p1)) return { script: p1, cwd: LEMO_HOME };
  const p2 = path.join(EXTRACTED_LEMO, rel);
  if (fs.existsSync(p2)) return { script: p2, cwd: EXTRACTED_LEMO };
  return null;
}

const jobs = {};
const jobOrder = [];
let demoChain = Promise.resolve();
let finalChain = Promise.resolve();
let seq = 0;

const EXTRA_ORIGINS = (process.env.CORS_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);

function corsHeaders(req) {
  const origin = req.headers.origin || "";
  const allowed =
    /^http:\/\/(127\.0\.0\.1|localhost):(5173|4173|8000|3000)$/.test(origin) ||
    /^http:\/\/(192\.168|10\.|172\.(1[6-9]|2\d|3[01]))\.[0-9.]+(:\d+)?$/.test(origin) ||
    /^https:\/\/[a-zA-Z0-9-]+\.(vercel\.app|trycloudflare\.com|ts\.net)$/.test(origin) ||
    EXTRA_ORIGINS.includes(origin);
  return {
    "Access-Control-Allow-Origin": allowed ? origin : "http://127.0.0.1:5173",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
  };
}

const send = (req, res, code, obj, type = "application/json") => {
  res.writeHead(code, { "Content-Type": type, ...corsHeaders(req) });
  res.end(type === "application/json" ? JSON.stringify(obj) : obj);
};

// Safe JSON body reader (never crashes Node with uncaughtException on malformed JSON!)
const readBody = (req) =>
  new Promise((resolve, reject) => {
    let b = "";
    req.on("data", (c) => {
      b += c;
      if (b.length > 10 * 1024 * 1024) reject(new Error("Payload too large"));
    });
    req.on("end", () => {
      if (!b) return resolve({});
      try { resolve(JSON.parse(b)); }
      catch (e) { reject(new Error("Invalid JSON body: " + e.message)); }
    });
    req.on("error", reject);
  });

const run = (cmd, args, opts = {}, onLog = null, timeoutMs = 300000) =>
  new Promise((resolve) => {
    const useShell = IS_WIN && cmd.endsWith(".cmd");
    const p = spawn(cmd, args, { ...opts, shell: useShell, env: { ...process.env, ...(opts.env || {}) } });
    let out = "", done = false;
    const timer = setTimeout(() => {
      if (!done) {
        done = true;
        try { p.kill("SIGKILL"); } catch {}
        resolve({ code: -2, out: out + "\n[Timed out]" });
      }
    }, timeoutMs);
    const add = (d) => { out += d; if (out.length > 8000) out = out.slice(-8000); onLog && onLog(out); };
    p.stdout.on("data", add);
    p.stderr.on("data", add);
    p.on("error", (e) => { if (!done) { done = true; clearTimeout(timer); resolve({ code: -1, out: String(e) }); } });
    p.on("close", (code) => { if (!done) { done = true; clearTimeout(timer); resolve({ code, out }); } });
  });

function safePid(pid) {
  const s = String(pid || "").trim();
  if (!SAFE_ID_RE.test(s)) throw new Error("Invalid project id");
  return s;
}

function trimForDemo(project, maxSec) {
  let cum = 0; const scenes = [];
  for (const s of (project.scenes || [])) {
    if (cum >= maxSec && scenes.length) break;
    const d = Math.min(Math.max(+s.dur || 4, 1.5), scenes.length ? maxSec - cum : maxSec);
    scenes.push({ ...s, dur: Math.max(1.5, d) });
    cum += d;
  }
  return { ...project, scenes };
}

function copyFontsInto(dir) {
  const dest = path.join(dir, "fonts");
  fs.mkdirSync(dest, { recursive: true });
  if (fs.existsSync(FONTS_DIR)) {
    for (const f of fs.readdirSync(FONTS_DIR)) {
      if (f.endsWith(".ttf")) fs.copyFileSync(path.join(FONTS_DIR, f), path.join(dest, f));
    }
  }
}

function stageSceneArt(project, dir) {
  // Copy any local /media/... scene images into build dir so headless Playwright renders them cleanly offline!
  const cloned = JSON.parse(JSON.stringify(project || {}));
  const artDest = path.join(dir, "art");
  let idx = 0;
  for (const s of (cloned.scenes || [])) {
    const u = String(s.image_url || "").trim();
    if (u.startsWith("/media/")) {
      const rel = u.slice("/media/".length).replace(/^\/+/, "");
      const src = path.resolve(DATA, rel);
      if ((src === DATA || src.startsWith(DATA + path.sep)) && fs.existsSync(src)) {
        fs.mkdirSync(artDest, { recursive: true });
        const name = `s${idx}_${path.basename(src)}`;
        fs.copyFileSync(src, path.join(artDest, name));
        s.image_url = `art/${name}`;
      }
    }
    idx++;
  }
  return cloned;
}

function pruneJobs() {
  while (jobOrder.length > 80) {
    const oldId = jobOrder.shift();
    if (jobs[oldId] && ["done", "error"].includes(jobs[oldId].status)) delete jobs[oldId];
  }
}

async function renderLemo(job, p, dir, project, demo, out, audio) {
  const q = p.quality || "standard";
  const W = demo ? 540 : (q === "draft" ? 720 : 1080);
  const H = demo ? 960 : (q === "draft" ? 1280 : 1920);
  const fps = demo ? 24 : (p.fps || 30);
  copyFontsInto(dir);
  const staged = stageSceneArt(project, dir);
  const { html, total } = build(staged, { ...p.style, width: W, height: H, fps, fontBase: "fonts" });
  fs.writeFileSync(path.join(dir, "index.html"), html, "utf8");
  job.status = "rendering"; job.total = total;

  const found = findLemoScript(path.join("render", "video.mjs"));
  if (!found) return { ok: false, out: "video.mjs not found" };

  const rawVideo = path.join(dir, "video_raw.mp4");
  const workers = demo ? "2" : "3";
  const r = await run(
    process.execPath,
    [found.script, dir, "--size", `${W}x${H}`, "--fps", String(fps), "--workers", workers, "--out", rawVideo],
    { cwd: found.cwd },
    (o) => (job.log = o.slice(-1500)),
    420000
  );
  if (r.code !== 0 || !fs.existsSync(rawVideo)) return { ok: false, out: r.out };

  // Keep BT.709 TV range (already converted cleanly in video.mjs) without double range compression
  const vfNorm = ["-vf", "format=yuv420p"];
  const vNormNvenc = [
    ...vfNorm, "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", q === "high" ? "18" : "21", "-b:v", "0",
    "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
  ];
  const vNormCpu = [
    ...vfNorm, "-c:v", "libx264", "-preset", "veryfast", "-crf", q === "high" ? "16" : "19",
    "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
  ];
  const buildMuxArgs = (vArgs) => audio
    ? [
        "-y", "-v", "error", "-i", rawVideo, "-i", path.join(dir, audio),
        "-map", "0:v:0", "-map", "1:a:0",
        ...vArgs, "-c:a", "aac", "-b:a", q === "high" ? "192k" : "160k", "-ar", "48000",
        "-t", String(total), "-movflags", "+faststart", out,
      ]
    : [
        "-y", "-v", "error", "-i", rawVideo,
        ...vArgs, "-an", "-t", String(total), "-movflags", "+faststart", out,
      ];

  let m = await run("ffmpeg", buildMuxArgs(HAS_NVENC ? vNormNvenc : vNormCpu), { cwd: dir }, null, 180000);
  if (m.code !== 0 && HAS_NVENC) {
    m = await run("ffmpeg", buildMuxArgs(vNormCpu), { cwd: dir }, null, 180000);
  }
  if (m.code !== 0) return { ok: false, out: m.out };
  return { ok: fs.existsSync(out), out: r.out };
}

async function doRender(job, p) {
  const pid = safePid(p.pid);
  const projDir = path.join(DATA, "motion", pid);
  const dir = path.join(projDir, "build_" + job.id);
  fs.mkdirSync(dir, { recursive: true });
  try {
    const demo = p.mode === "demo";
    const project = demo ? trimForDemo(p.project, p.maxSeconds || 6) : p.project;
    let audio = null;
    if (!demo && p.audio && fs.existsSync(p.audio)) {
      const ext = path.extname(p.audio) || ".wav";
      fs.copyFileSync(p.audio, path.join(dir, "audio" + ext));
      audio = "audio" + ext;
    }
    const out = path.join(projDir, demo ? `demo_${job.id}.mp4` : `final_${job.id}.mp4`);
    const styleKey = (p.style && p.style.style) || "kinetic";

    if (!project.scenes?.some(s => s.motion_card_id) && LEMO_STYLES[styleKey] && findLemoScript(path.join("render", "video.mjs"))) {
      const lr = await renderLemo(job, p, dir, project, demo, out, audio);
      job.log = lr.out.slice(-3000);
      if (lr.ok) {
        job.status = "done"; job.engine = "lemo-core";
        job.file = `/media/motion/${pid}/${path.basename(out)}`;
        return;
      }
      job.log = "Lemo-Core failed, trying safe fallback... " + lr.out.slice(-400);
    } else if (!LEMO_STYLES[styleKey] || project.scenes?.some(s => s.motion_card_id)) {
      copyFontsInto(dir);
      const stagedHf = stageSceneArt(project, dir);
      const { html, total } = build(stagedHf, { ...p.style, scale: demo ? 0.5 : 1, fps: demo ? 24 : p.fps || 30, gsapSrc: "gsap.min.js", fontBase: "fonts", audio });
      fs.writeFileSync(path.join(dir, "index.html"), html, "utf8");
      fs.copyFileSync(GSAP, path.join(dir, "gsap.min.js"));
      const hfArgs = ["render", dir, "--output", out, "--fps", String(demo ? 24 : p.fps || 30), "--quality", demo ? "draft" : p.quality || "standard", "--workers", "auto"];
      job.status = "rendering"; job.total = total;
      const r = HF_CLI
        ? await run(process.execPath, [HF_CLI, ...hfArgs], { cwd: dir }, (o) => (job.log = o.slice(-1500)), 420000)
        : await run(NPX, ["--no-install", "hyperframes", ...hfArgs], { cwd: dir }, (o) => (job.log = o.slice(-1500)), 420000);
      job.log = r.out.slice(-3000);
      if (r.code === 0 && fs.existsSync(out)) {
        job.status = "done"; job.engine = "hyperframes";
        job.file = `/media/motion/${pid}/${path.basename(out)}`;
        return;
      }
      if (process.env.MOTION_FALLBACK === "0") { job.status = "error"; job.error = "hyperframes render failed. " + r.out.slice(-400); return; }
      job.log = "HyperFrames failed, rendering in safe mode... " + r.out.slice(-300);
    }

    fs.rmSync(out, { force: true });
    copyFontsInto(dir);
    const W = demo ? 540 : 1080, H = demo ? 960 : 1920, fps = demo ? 24 : p.fps || 30;
    const s2 = await safe.render({ project, style: p.style || {}, out, fps, W, H, audio: audio ? path.join(dir, audio) : null, workdir: dir });
    if (s2.code === 0 && fs.existsSync(out)) {
      job.status = "done"; job.engine = "safe";
      job.file = `/media/motion/${pid}/${path.basename(out)}`;
      job.note = "Rendered in safe mode (simpler animations). Check Settings > Self-check.";
    } else {
      job.status = "error"; job.error = "Render failed: " + (job.log || "").slice(-250) + " | Safe: " + s2.out.slice(-250);
    }
  } finally {
    // Always remove temporary build_<id> dir (copied fonts + raw video); retry asynchronously if Windows briefly locks Chromium files
    try { fs.rmSync(dir, { recursive: true, force: true, maxRetries: 6, retryDelay: 150 }); } catch {
      setTimeout(() => { try { fs.rmSync(dir, { recursive: true, force: true, maxRetries: 6, retryDelay: 250 }); } catch {} }, 1500);
    }
  }
}

async function renderStoryboard(p) {
  const pid = safePid(p.pid);
  const projDir = path.join(DATA, "motion", pid);
  // Clean previous storyboards for this project to prevent disk accumulation
  if (fs.existsSync(projDir)) {
    for (const ent of fs.readdirSync(projDir)) {
      if (ent.startsWith("storyboard_")) fs.rmSync(path.join(projDir, ent), { recursive: true, force: true });
    }
  }
  const dir = path.join(projDir, "storyboard_" + Date.now().toString(36));
  fs.mkdirSync(dir, { recursive: true });
  copyFontsInto(dir);
  const styleKey = (p.style && p.style.style) || "swiss";
  // Real dual-engine storyboard: builder.js exposes window.render(t) for BOTH HyperFrames AND Lemo styles!
  if (!LEMO_STYLES[styleKey] || p.project.scenes?.some(s => s.motion_card_id)) {
    fs.copyFileSync(GSAP, path.join(dir, "gsap.min.js"));
  }
  const staged = stageSceneArt(p.project, dir);
  const { html } = build(staged, {
    ...p.style,
    style: styleKey,
    width: 360,
    height: 640,
    scale: 1 / 3,
    gsapSrc: "gsap.min.js",
    fontBase: "fonts",
  });
  fs.writeFileSync(path.join(dir, "index.html"), html, "utf8");

  let cum = 0;
  const times = (p.project.scenes || []).slice(0, 8).map((s) => {
    const d = Math.max(1.5, +s.dur || 4);
    const t = +(cum + Math.min(1.1, d * 0.45)).toFixed(2);
    cum += d;
    return String(t);
  });
  if (!times.length) return { frames: [], times: [] };
  const found = findLemoScript(path.join("render", "still.mjs"));
  if (!found) throw new Error("still.mjs not found");
  const r = await run(process.execPath, [found.script, dir, ...times, "--size", "360x640"], { cwd: found.cwd }, null, 90000);
  if (r.code !== 0) throw new Error(r.out.slice(-300));
  const stillsDir = path.join(dir, "stills");
  const numOf = (f) => { const m = f.match(/([0-9]+(?:\.[0-9]+)?)/); return m ? parseFloat(m[1]) : 0; };
  const imgs = fs.existsSync(stillsDir)
    ? fs.readdirSync(stillsDir)
        .filter((f) => f.endsWith(".jpg") || f.endsWith(".png"))
        .sort((a, b) => numOf(a) - numOf(b)) // Numeric sort so t_5.1 comes BEFORE t_10.1!
        .map((f) => `/media/motion/${pid}/${path.basename(dir)}/stills/${f}`)
    : [];
  return { frames: imgs, times };
}

function readLemoCatalog() {
  const stylesDir = path.join(LEMO_HOME, "styles");
  if (!fs.existsSync(stylesDir)) return [];
  const items = [];
  for (const slug of fs.readdirSync(stylesDir).sort()) {
    if (slug.startsWith("_")) continue;
    const jf = path.join(stylesDir, slug, "style.json");
    if (!fs.existsSync(jf)) continue;
    try {
      const j = JSON.parse(fs.readFileSync(jf, "utf8"));
      items.push({
        slug: j.slug || slug, name: j.en || slug, category: j.category_en || "Other",
        line: j.line || "", dur: j.dur || 45, uses: j.uses || [], needs: j.needs || [],
      });
    } catch {}
  }
  return items;
}

http.createServer(async (req, res) => {
  try {
    const u = new URL(req.url, "http://x"); const m = u.pathname;
    if (req.method === "OPTIONS") { res.writeHead(204, corsHeaders(req)); return res.end(); }
    if (m === "/health") return send(req, res, 200, { ok: true, lemo: !!findLemoScript(path.join("render", "video.mjs")), hf: !!HF_CLI, nvenc: HAS_NVENC, styles: Object.keys(STYLES).length });
    if (m === "/gsap.min.js") return send(req, res, 200, fs.readFileSync(GSAP), "application/javascript");
    if (m.startsWith("/fonts/")) {
      const fp = path.join(FONTS_DIR, path.basename(m));
      if (fs.existsSync(fp)) return send(req, res, 200, fs.readFileSync(fp), "font/ttf");
      return send(req, res, 404, { error: "font not found" });
    }
    if (m === "/styles") {
      return send(req, res, 200, {
        styles: Object.fromEntries(Object.entries(STYLES).map(([k, v]) => [k, { label: v.label, engine: v.engine, group: v.group || (v.engine === "lemo" ? "core" : "hyperframes"), accent: v.accent, bg: v.bg, fg: v.fg, desc: v.desc || "" }])),
        transitions: TRANSITIONS,
      });
    }
    if (m === "/lemo-catalog") return send(req, res, 200, { count: readLemoCatalog().length, styles: readLemoCatalog() });
    if (m === "/compose" && req.method === "POST") {
      const b = await readBody(req);
      // Route static assets through FastAPI /api/motion/assets/* so previews work BOTH locally AND on Vercel!
      const { html } = build(b.project, { ...b.style, scale: 1, gsapSrc: "/api/motion/assets/gsap.min.js", fontBase: "/api/motion/assets/fonts", autoplay: true });
      return send(req, res, 200, html, "text/html");
    }
    if (m === "/storyboard" && req.method === "POST") {
      const b = await readBody(req);
      return send(req, res, 200, await renderStoryboard(b));
    }
    if (m === "/render" && req.method === "POST") {
      const b = await readBody(req);
      safePid(b.pid);
      const job = { id: String(++seq) + "_" + Date.now().toString(36), status: "queued" };
      jobs[job.id] = job;
      jobOrder.push(job.id);
      pruneJobs();
      if (b.mode === "demo") {
        demoChain = demoChain.then(() => doRender(job, b)).catch((e) => { job.status = "error"; job.error = String(e); });
      } else {
        finalChain = finalChain.then(() => doRender(job, b)).catch((e) => { job.status = "error"; job.error = String(e); });
      }
      return send(req, res, 200, { id: job.id });
    }
    if (m.startsWith("/job/")) {
      const j = jobs[m.slice(5)];
      return j ? send(req, res, 200, j) : send(req, res, 404, { error: "unknown job" });
    }
    if (m === "/doctor") {
      const r = HF_CLI
        ? await run(process.execPath, [HF_CLI, "doctor"], { cwd: os.tmpdir() }, null, 60000)
        : await run(NPX, ["--no-install", "hyperframes", "doctor"], { cwd: os.tmpdir() }, null, 60000);
      const outTxt = String(r.out || "");
      const chromeOk = /✓\s*Chrome/i.test(outTxt) || Boolean(process.env.CHROME_PATH && fs.existsSync(process.env.CHROME_PATH));
      return send(req, res, 200, {
        code: r.code,
        out: outTxt,
        chrome: chromeOk,
        hf: Boolean(HF_CLI),
        lemo: Boolean(findLemoScript(path.join("render", "video.mjs"))),
        nvenc: HAS_NVENC,
      });
    }
    send(req, res, 404, { error: "not found" });
  } catch (e) {
    const code = /Invalid (JSON|project id)|Payload too large/.test(String(e)) ? 400 : 500;
    send(req, res, code, { error: String(e) });
  }
}).listen(PORT, process.env.HOST || "127.0.0.1", () => console.log(`ClipForge dual-engine motion service on http://127.0.0.1:${PORT} (DATA=${DATA}, LEMO=${LEMO_HOME})`));
