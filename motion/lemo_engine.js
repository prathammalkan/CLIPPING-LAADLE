// 16 Cinema-Grade 9:16 Procedural Canvas2D Motion Engines:
// 8 Core Lemo Styles + 8 Viral Reference Styles (extracted frame-by-frame from REFERENCE/), with Scene Art Layer & Ken Burns!
const LEMO_STYLES = {
  // --- 8 Flagship Viral Reference Styles (Extracted from REFERENCE/) ---
  folk_katha:      { label: "Folk Katha Mythology",   engine: "lemo", group: "reference", bg: "#dfcca4", fg: "#ffffff", accent: "#f2cf66", desc: "Ornate manuscript borders, medallion cover, diyas & gold Hinglish serif (Ref: Video-2693)" },
  kalamkari_epic:  { label: "Kalamkari Gold Epic",    engine: "lemo", group: "reference", bg: "#100f07", fg: "#f7eed6", accent: "#c8a44d", desc: "Obsidian temple arch, god-rays, Dharma wheel & small-caps serif (Ref: Video-29761)" },
  myth_dossier:    { label: "Myth Dossier + DM CTA",  engine: "lemo", group: "reference", bg: "#0b0811", fg: "#f5efe6", accent: "#e5b84b", desc: "Cosmic astrolabe, lightning split, palm-leaf & 5-step DM staircase (Ref: Video-74429)" },
  code_tutorial:   { label: "3-Step Tech Tutorial",   engine: "lemo", group: "reference", bg: "#08091e", fg: "#f6f2df", accent: "#f0b93b", desc: "Navy constellation grid, terminal/waveform UI cards & COPY PASTE CTA (Ref: Video-9592)" },
  framed_gallery:  { label: "Framed 16:9 Art Card",   engine: "lemo", group: "reference", bg: "#faf5e1", fg: "#2d2118", accent: "#d92b22", desc: "Parchment mandala card, collab badges, 16:9 art window & delayed CTA (Ref: Video-26142)" },
  topdown_poetic:  { label: "Top-Down Poetic Vector", engine: "lemo", group: "reference", bg: "#0b191d", fg: "#f7f3e8", accent: "#ffe6a3", desc: "Bird's-eye teal river ripples, diyas, fairy lights & golden thread (Ref: Video-55898)" },
  whiteboard_comic:{ label: "Live Whiteboard ELI5",   engine: "lemo", group: "reference", bg: "#171a1c", fg: "#f4f6f8", accent: "#e67e4d", desc: "Live whiteboard marker drawing, red jargon strike & top dark pill (Ref: Video-59894)" },
  style_listicle:  { label: "Split-Screen Listicle",  engine: "lemo", group: "reference", bg: "#050704", fg: "#ffffff", accent: "#d97757", desc: "Black starfield, coral italic serif title, active checklist & 9:16 card (Ref: Video-71276)" },
  cyber_tech:      { label: "Cyber & IT Tech Reel",   engine: "lemo", group: "reference", bg: "#060b17", fg: "#ffffff", accent: "#00f2fe", desc: "Navy cyber grid, glowing pill badges, timer ring, interactive topology cards & karaoke subtitles (Ref: @techsupportwithanish)" },
  // --- 8 Core Lemo Editorial & Kinetic Engines ---
  swiss:         { label: "Swiss Motion Grid",   engine: "lemo", group: "core", bg: "#f5f2ea", fg: "#111111", accent: "#e53928", desc: "12-col modular grid, beat snaps, clip reveals" },
  whiteboard:    { label: "Whiteboard Sketch",   engine: "lemo", group: "core", bg: "#faf8f3", fg: "#1a1f2b", accent: "#ff5a1f", desc: "Marker underlines, animated callouts & stat rings" },
  keynote:       { label: "Dark Tech Keynote",   engine: "lemo", group: "core", bg: "#07090f", fg: "#f4f7ff", accent: "#38bdf8", desc: "Obsidian stage, spotlight bloom, KPI progress arc" },
  investigation: { label: "Visual Investigation",engine: "lemo", group: "core", bg: "#121110", fg: "#f2ece1", accent: "#ef4444", desc: "Newsroom dossier, red highlight bar, waveform & clock" },
  blueprint:     { label: "Tech Blueprint",      engine: "lemo", group: "core", bg: "#0a2540", fg: "#e6f4ff", accent: "#38e8ff", desc: "Architectural cyan grid, drafting brackets & specs" },
  risograph:     { label: "Risograph Print",     engine: "lemo", group: "core", bg: "#f4ead5", fg: "#1c244b", accent: "#ff4f64", desc: "Dual-ink halftone dots, misregistration offset & grain" },
  crt:           { label: "Retro CRT Terminal",  engine: "lemo", group: "core", bg: "#050d08", fg: "#b8ffcb", accent: "#22ff66", desc: "Phosphor glow, scanlines, RGB chromatic fringe & glitch" },
  editorial:     { label: "Editorial Magazine",  engine: "lemo", group: "core", bg: "#141210", fg: "#f5efe6", accent: "#d4af37", desc: "High-contrast serif typography, hairline rules & gold" },
  vox_paper:     { label: "Vox Paper Collage",   engine: "lemo", group: "core", bg: "#f7f2e7", fg: "#181716", accent: "#ff372b", desc: "Torn paper borders, halftone dots, scotch tape & punchy condensed type" },
};

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function normHex(hex, fallback) {
  const s = String(hex || "").trim();
  if (/^#[0-9a-fA-F]{6}$/.test(s)) return s;
  if (/^#[0-9a-fA-F]{3}$/.test(s)) return "#" + s[1] + s[1] + s[2] + s[2] + s[3] + s[3];
  return fallback;
}

function buildLemo({ title, scenes, cta_keyword, brand_handle, niche_name }, opts = {}) {
  const key = LEMO_STYLES[opts.style] ? opts.style : "swiss";
  const st = LEMO_STYLES[key];
  const accent = normHex(opts.accent, st.accent);
  const W = opts.width || 1080, H = opts.height || 1920;
  const rawScenes = (scenes && scenes.length) ? scenes : [{ headline: title || "ClipForge Motion", dur: 3 }];
  let cum = 0;
  const sc = rawScenes.map((s, i) => {
    const d = Math.max(1.5, +s.dur || 4);
    const o = {
      i, start: +cum.toFixed(3), dur: +d.toFixed(3),
      _words: Array.isArray(s._words) ? s._words : [],
      _caption_words: Array.isArray(s._caption_words) ? s._caption_words : [],
      _speech_dur: Number(s._speech_dur) || 0,
      shot_type: String(s.shot_type || ""),
      say: String(s.say || ""),
      caption: String(s.caption || ""),
      sfx: String(s.sfx || ""),
      kicker: String(s.kicker || ""), headline: String(s.headline || ""),
      body: String(s.body || ""), stat: String(s.stat || ""),
      stamp: String(s.stamp || ""),
      image_url: String(s.image_url || ""),
      camera_move: String(s.camera_move || (i % 2 === 0 ? "zoom_in" : "pan_right")),
      cta_keyword: String(s.cta_keyword || ""),
    };
    cum += d;
    return o;
  });
  const total = Math.max(1.5, +cum.toFixed(3));
  const fontBase = opts.fontBase || "/fonts";
  const cfgJson = JSON.stringify({
    key, title: String(title || ""), bg: st.bg, fg: st.fg, accent,
    cta_keyword: String(cta_keyword || ""), brand_handle: String(brand_handle || ""),
    niche_name: String(niche_name || ""),
    scenes: sc, total, W, H, autoplay: !!opts.autoplay,
  }).replace(/</g, "\\u003c");

  const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>${esc(title || "ClipForge Motion")}</title>
<style>
  @font-face{font-family:"CFDisplay";src:url("${fontBase}/Montserrat-ExtraBold.ttf") format("truetype");font-weight:800;font-display:block}
  @font-face{font-family:"CFBold";src:url("${fontBase}/Poppins-ExtraBold.ttf") format("truetype");font-weight:800;font-display:block}
  @font-face{font-family:"CFImpact";src:url("${fontBase}/Anton-Regular.ttf") format("truetype");font-weight:400;font-display:block}
  @font-face{font-family:"CFSerif";src:url("${fontBase}/NotoSerif-Bold.ttf") format("truetype");font-weight:700;font-display:block}
  @font-face{font-family:"CFBody";src:url("${fontBase}/Inter-Variable.ttf") format("truetype");font-weight:100 900;font-display:block}
  @font-face{font-family:"CFHindi";src:url("${fontBase}/NotoSansDevanagari-Bold.ttf") format("truetype");font-weight:700;font-display:block}
  html,body{margin:0;padding:0;width:100%;height:100%;overflow:hidden;background:#000}
  canvas{display:block;width:100%;height:100%}
</style>
</head>
<body>
<canvas id="c"></canvas>
<script>
const CFG = ${cfgJson};
const clamp = (x, a=0, b=1) => Math.max(a, Math.min(b, x));
const eo = x => { x = clamp(x); return 1 - Math.pow(1 - x, 3); };
const back = (x, s=1.7) => { x = clamp(x); const t = x - 1; return 1 + t*t*((s+1)*t + s); };
const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

const cv = document.getElementById("c");
const ctx = cv.getContext("2d");
const W = CFG.W, H = CFG.H;
cv.width = W; cv.height = H;
const S = W / 1080;

// Preload scene art images (AI images, Wikimedia/Met artwork, or layered SVGs)
const IMGS = {};
function preloadAllImages() {
  const urls = [...new Set(CFG.scenes.map(s => s.image_url).filter(Boolean))];
  if (!urls.length) return Promise.resolve();
  return Promise.all(urls.map(url => new Promise(resolve => {
    const im = new Image();
    im.crossOrigin = "anonymous";
    const done = () => resolve();
    im.onload = () => { IMGS[url] = im; done(); };
    im.onerror = done;
    setTimeout(done, 4500);
    im.src = url;
  })));
}

function drawCoverImage(im, x, y, w, h, sp, move) {
  if (!im || !im.naturalWidth || !im.naturalHeight) return;
  ctx.save();
  ctx.beginPath();
  ctx.rect(x, y, w, h);
  ctx.clip();
  const baseScale = Math.max(w / im.naturalWidth, h / im.naturalHeight);
  let z = 1.04, dx = 0, dy = 0;
  if (move === "zoom_in") { z = 1.02 + 0.10 * sp; }
  else if (move === "zoom_out") { z = 1.12 - 0.09 * sp; }
  else if (move === "pan_right") { z = 1.10; dx = (-0.04 + 0.08 * sp) * w; }
  else if (move === "pan_left") { z = 1.10; dx = (0.04 - 0.08 * sp) * w; }
  else { z = 1.05; dy = Math.sin(sp * Math.PI) * 14 * S; }
  const dw = im.naturalWidth * baseScale * z;
  const dh = im.naturalHeight * baseScale * z;
  ctx.drawImage(im, x + (w - dw) / 2 + dx, y + (h - dh) / 2 + dy, dw, dh);
  ctx.restore();
}

function wrapLines(text, maxW, font) {
  if (!text) return [];
  ctx.font = font;
  const rawWords = text.split(/\\s+/).filter(Boolean);
  const words = [];
  for (const w of rawWords) {
    if (ctx.measureText(w).width > maxW && w.includes("-") && w.length > 4) {
      const parts = w.split("-");
      parts.forEach((p, idx) => { if (p) words.push(idx < parts.length - 1 ? p + "-" : p); });
    } else words.push(w);
  }
  const lines = [];
  let cur = "";
  for (const w of words) {
    const test = cur ? cur + " " + w : w;
    if (ctx.measureText(test).width > maxW && cur) { lines.push(cur); cur = w; }
    else cur = test;
  }
  if (cur) lines.push(cur);
  return lines;
}

function maxLineW(lines, font) {
  ctx.font = font;
  let m = 0;
  for (const ln of lines) m = Math.max(m, ctx.measureText(ln).width);
  return m;
}

function drawDiya(x, y, rad, t, seed) {
  const flick = 0.85 + 0.25 * Math.sin(t * 11 + seed * 4.3);
  const grd = ctx.createRadialGradient(x, y - rad*0.7, 2*S, x, y - rad*0.7, rad * 3.4 * flick);
  grd.addColorStop(0, "rgba(255,220,110,0.75)");
  grd.addColorStop(0.5, "rgba(255,155,40,0.22)");
  grd.addColorStop(1, "rgba(255,140,20,0)");
  ctx.fillStyle = grd;
  ctx.beginPath(); ctx.arc(x, y - rad*0.7, rad * 3.4 * flick, 0, Math.PI*2); ctx.fill();
  // Clay bowl
  ctx.fillStyle = "#5a321e";
  ctx.beginPath(); ctx.ellipse(x, y, rad, rad*0.42, 0, 0, Math.PI); ctx.fill();
  // Flame
  ctx.fillStyle = "#ffe57f";
  ctx.beginPath();
  ctx.moveTo(x, y - rad*1.55*flick);
  ctx.quadraticCurveTo(x + rad*0.42, y - rad*0.5, x, y - rad*0.15);
  ctx.quadraticCurveTo(x - rad*0.42, y - rad*0.5, x, y - rad*1.55*flick);
  ctx.fill();
}

function drawGoldWordCaption(text, cx, cy, maxW, fontSize, fontFam, sp, activeColor, strokeColor, s, local) {
  if (!text) return 0;
  const words = text.split(/\\s+/).filter(Boolean);
  if (!words.length) return 0;
  const font = "800 " + fontSize + "px " + fontFam;
  const lines = wrapLines(text, maxW, font);
  // Prefer voice-projected Hinglish _caption_words, then exact _words, before proportional timing
  const normalizeWord = w => String(w).toLocaleLowerCase().replace(/[^\\p{L}\\p{N}]/gu, "");
  const capWords = Array.isArray(s._caption_words) && s._caption_words.length ? s._caption_words : [];
  const rawSpeechWords = capWords.length ? capWords : (s._words || []);
  const speechWords = rawSpeechWords.length === words.length ? rawSpeechWords : [];
  const exactMatch = speechWords.length === words.length && words.every((w, i) => normalizeWord(w) === normalizeWord(speechWords[i].w));
  const useTimed = exactMatch || (capWords.length === words.length);
  const activeIdx = useTimed
    ? speechWords.findIndex(w => local >= w.s && local < w.e)
    : Math.floor(clamp(local / Math.max(0.5, s._speech_dur || s.dur || 3)) * words.length);
  const lineH = fontSize * 1.32;

  ctx.save();
  ctx.font = font;
  ctx.textBaseline = "middle";
  let wordCounter = 0;
  lines.forEach((ln, li) => {
    const lWords = ln.split(/\\s+/).filter(Boolean);
    const totalW = ctx.measureText(ln).width;
    let x = cx - totalW / 2;
    const y = cy + li * lineH;
    lWords.forEach((w, wi) => {
      const isActive = wordCounter === activeIdx;
      const isPast = activeIdx >= 0 && wordCounter < activeIdx;
      const isFuture = activeIdx >= 0 && wordCounter > activeIdx;
      const wStr = wi < lWords.length - 1 ? w + " " : w;
      const cleanW = w.toLowerCase().replace(/[^a-z0-9]/g, "");
      const isKeyword = CFG.key === "cyber_tech" && ["burp", "suite", "proxy", "intercept", "repeater", "sqli", "http", "200", "payload", "hacker", "hack", "cisco", "switch", "ping", "ip", "vulnerability", "api", "token", "ssh"].includes(cleanW);

      ctx.lineJoin = "round";
      ctx.lineWidth = Math.max(4 * S, fontSize * 0.14);
      ctx.strokeStyle = strokeColor || "rgba(4, 8, 16, 0.95)";
      ctx.strokeText(w, x, y);

      if (isActive) {
        ctx.save();
        ctx.shadowColor = "rgba(255, 199, 0, 0.85)";
        ctx.shadowBlur = 18 * S;
        const g = ctx.createLinearGradient(x, y - fontSize*0.5, x, y + fontSize*0.5);
        g.addColorStop(0, "#ffffff");
        g.addColorStop(0.35, "#fff275");
        g.addColorStop(1, activeColor || "#ffc700");
        ctx.fillStyle = g;
        ctx.fillText(w, x, y);
        ctx.restore();
      } else if (isKeyword) {
        ctx.fillStyle = isFuture ? "rgba(0, 242, 254, 0.65)" : "#00f2fe";
        ctx.fillText(w, x, y);
      } else if (isPast) {
        ctx.fillStyle = "#ffffff";
        ctx.fillText(w, x, y);
      } else {
        ctx.fillStyle = "rgba(255, 255, 255, 0.72)";
        ctx.fillText(w, x, y);
      }
      x += ctx.measureText(wStr).width;
      wordCounter++;
    });
  });
  ctx.restore();
  return lines.length * lineH;
}

function drawKaraokePill(s, sp, local, ac, centerY, lightBg) {
  const txt = String(s.caption || s.say || "").trim();
  if (!txt) return 0;
  const isHindiTxt = /[\\u0900-\\u097f]/.test(txt);
  const fSize = Math.round((txt.length > 68 ? 30 : 34) * S);
  const fFam = (isHindiTxt ? "CFHindi" : "CFBody") + ", sans-serif";
  const font = "800 " + fSize + "px " + fFam;
  const maxW = W - 180 * S;
  const lines = wrapLines(txt, maxW, font).slice(0, 3);
  const lineH = fSize * 1.32;
  const boxH = Math.max(88 * S, lines.length * lineH + 34 * S);
  const boxY = Math.min(H - 220 * S - boxH, Math.max(centerY - boxH / 2, H * 0.56));
  const boxX = 64 * S, boxW = W - 128 * S;

  ctx.save();
  ctx.fillStyle = lightBg ? "rgba(17, 20, 26, 0.90)" : "rgba(8, 12, 22, 0.88)";
  ctx.strokeStyle = ac + "88";
  ctx.lineWidth = 2.5 * S;
  ctx.beginPath(); ctx.roundRect(boxX, boxY, boxW, boxH, 22 * S); ctx.fill(); ctx.stroke();
  const topLineY = boxY + (boxH - (lines.length - 1) * lineH) / 2;
  drawGoldWordCaption(lines.join(" "), W / 2, topLineY, maxW, fSize, fFam, sp, ac || "#ffc700", "rgba(0,0,0,0.92)", s, local);
  ctx.restore();
  return boxH;
}

function drawShotVisual(s, idx, t, local, sp, bx, by, bw, bh, ac, fg, inkColor, cardBg) {
  const stype = String(s.shot_type || "").toLowerCase();
  const body = String(s.body || "").trim();
  const darkInk = inkColor || "#f4f6f8";

  ctx.save();
  if (stype === "comparison") {
    const parts = body.split(/\\s+vs\\s+|\\||->|⇄/i).map(x => x.trim()).filter(Boolean);
    const leftTxt = parts[0] || "OLD APPROACH";
    const rightTxt = parts[1] || (s.stat || "NEW TRUTH");
    const colW = (bw - 44 * S) / 2;
    const p1 = eo(clamp((local - 0.1) / 0.35));
    const p2 = eo(clamp((local - 0.28) / 0.35));
    // Left card (myth / before)
    ctx.save(); ctx.globalAlpha *= p1;
    ctx.fillStyle = "rgba(201,56,56,0.16)"; ctx.strokeStyle = "#c93838"; ctx.lineWidth = 3 * S;
    ctx.beginPath(); ctx.roundRect(bx, by + 16 * S, colW, bh - 32 * S, 18 * S); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#c93838"; ctx.font = "800 " + Math.round(24 * S) + "px CFBody, sans-serif";
    ctx.textAlign = "center"; ctx.fillText("BEFORE / MYTH", bx + colW / 2, by + 64 * S);
    ctx.fillStyle = darkInk; ctx.font = "700 " + Math.round(30 * S) + "px CFBody, sans-serif";
    wrapLines(leftTxt, colW - 36 * S, ctx.font).slice(0, 4).forEach((ln, li) => ctx.fillText(ln, bx + colW / 2, by + 145 * S + li * 42 * S));
    ctx.restore();
    // Right card (truth / after)
    ctx.save(); ctx.globalAlpha *= p2;
    const rx = bx + colW + 44 * S;
    ctx.fillStyle = "rgba(58,143,92,0.18)"; ctx.strokeStyle = "#3a8f5c"; ctx.lineWidth = 3.5 * S;
    ctx.beginPath(); ctx.roundRect(rx, by + 16 * S, colW, bh - 32 * S, 18 * S); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#3a8f5c"; ctx.font = "800 " + Math.round(24 * S) + "px CFBody, sans-serif";
    ctx.textAlign = "center"; ctx.fillText("AFTER / TRUTH", rx + colW / 2, by + 64 * S);
    ctx.fillStyle = darkInk; ctx.font = "700 " + Math.round(30 * S) + "px CFBody, sans-serif";
    wrapLines(rightTxt, colW - 36 * S, ctx.font).slice(0, 4).forEach((ln, li) => ctx.fillText(ln, rx + colW / 2, by + 145 * S + li * 42 * S));
    ctx.restore();
    // VS Pill
    ctx.fillStyle = ac; ctx.beginPath(); ctx.arc(bx + bw / 2, by + bh / 2, 34 * S, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#090a0f"; ctx.font = "900 " + Math.round(26 * S) + "px CFDisplay, sans-serif";
    ctx.textAlign = "center"; ctx.fillText("VS", bx + bw / 2, by + bh / 2 + 9 * S);
  } else if (stype === "diagram_flow") {
    const nodes = body.split(/->|⇄|,/).map(x => x.trim()).filter(Boolean).slice(0, 3);
    while (nodes.length < 3) nodes.push([s.kicker || "STEP 1", s.stat || "CORE", "IMPACT"][nodes.length]);
    const gap = 34 * S, nw = (bw - gap * 2) / 3, nh = Math.min(240 * S, bh * 0.58), ny = by + (bh - nh) / 2;
    nodes.forEach((lbl, ni) => {
      const np = eo(clamp((local - 0.12 - ni * 0.18) / 0.32));
      const nx = bx + ni * (nw + gap);
      const isActive = Math.floor(sp * 3) === ni;
      ctx.save(); ctx.globalAlpha *= np;
      ctx.fillStyle = cardBg || "rgba(255,255,255,0.06)";
      ctx.strokeStyle = isActive ? ac : darkInk + "55";
      ctx.lineWidth = (isActive ? 5 : 2.5) * S;
      ctx.beginPath(); ctx.roundRect(nx, ny, nw, nh, 18 * S); ctx.fill(); ctx.stroke();
      ctx.fillStyle = isActive ? ac : darkInk;
      ctx.font = "800 " + Math.round(24 * S) + "px CFBody, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("0" + (ni + 1), nx + nw / 2, ny + 44 * S);
      ctx.fillStyle = darkInk;
      ctx.font = "700 " + Math.round(25 * S) + "px CFBody, sans-serif";
      wrapLines(lbl.toUpperCase(), nw - 24 * S, ctx.font).slice(0, 3).forEach((ln, li) => ctx.fillText(ln, nx + nw / 2, ny + 102 * S + li * 34 * S));
      if (ni < 2) {
        ctx.strokeStyle = ac; ctx.lineWidth = 4 * S;
        const ax1 = nx + nw + 4 * S, ax2 = nx + nw + gap - 4 * S, ay = ny + nh / 2;
        ctx.beginPath(); ctx.moveTo(ax1, ay); ctx.lineTo(ax2, ay); ctx.stroke();
      }
      ctx.restore();
    });
  } else if (stype === "stat_counter") {
    const cy = by + bh / 2, cx = bx + bw / 2, rad = Math.min(bw, bh) * 0.34;
    const sweep = eo(clamp((local - 0.1) / 0.55));
    ctx.beginPath(); ctx.arc(cx, cy, rad, 0, Math.PI * 2);
    ctx.strokeStyle = darkInk + "22"; ctx.lineWidth = 14 * S; ctx.stroke();
    ctx.beginPath(); ctx.arc(cx, cy, rad, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * 0.78 * sweep);
    ctx.strokeStyle = ac; ctx.lineWidth = 14 * S; ctx.lineCap = "round"; ctx.stroke();
    ctx.fillStyle = darkInk; ctx.font = "900 " + Math.round(78 * S) + "px CFImpact, CFDisplay, sans-serif";
    ctx.textAlign = "center"; ctx.fillText(String(s.stat || s.kicker || (idx + 1) + "X").slice(0, 12), cx, cy + 16 * S);
    if (body) {
      ctx.fillStyle = darkInk + "cc"; ctx.font = "600 " + Math.round(28 * S) + "px CFBody, sans-serif";
      ctx.fillText(body.slice(0, 44), cx, cy + 72 * S);
    }
  } else if (stype === "timeline") {
    const steps = Math.min(5, CFG.scenes.length);
    const padY = 48 * S, rowH = (bh - padY * 2) / Math.max(1, steps - 1);
    ctx.strokeStyle = darkInk + "33"; ctx.lineWidth = 4 * S;
    ctx.beginPath(); ctx.moveTo(bx + 70 * S, by + padY); ctx.lineTo(bx + 70 * S, by + bh - padY); ctx.stroke();
    for (let si = 0; si < steps; si++) {
      const sy = by + padY + si * rowH;
      const active = si === idx;
      ctx.fillStyle = active ? ac : (si < idx ? "#3a8f5c" : darkInk + "55");
      ctx.beginPath(); ctx.arc(bx + 70 * S, sy, (active ? 18 : 11) * S, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = active ? darkInk : darkInk + "88";
      ctx.font = (active ? "800 " : "600 ") + Math.round(28 * S) + "px CFBody, sans-serif";
      ctx.textAlign = "left";
      const lbl = (CFG.scenes[si] && (CFG.scenes[si].kicker || CFG.scenes[si].headline)) || ("Step " + (si + 1));
      ctx.fillText((si + 1) + ". " + lbl.slice(0, 28), bx + 114 * S, sy + 9 * S);
    }
  } else if (stype === "code_terminal") {
    ctx.fillStyle = "#0a0e1a"; ctx.strokeStyle = ac + "99"; ctx.lineWidth = 3 * S;
    ctx.beginPath(); ctx.roundRect(bx + 12 * S, by + 18 * S, bw - 24 * S, bh - 36 * S, 16 * S); ctx.fill(); ctx.stroke();
    ["#ef4444", "#f59e0b", "#22c55e"].forEach((dc, di) => {
      ctx.fillStyle = dc; ctx.beginPath(); ctx.arc(bx + 46 * S + di * 28 * S, by + 50 * S, 8 * S, 0, Math.PI * 2); ctx.fill();
    });
    const cmd = body || s.headline || "run clipforge pipeline";
    const visC = cmd.slice(0, Math.max(1, Math.ceil(cmd.length * clamp(sp * 1.5))));
    ctx.fillStyle = "#38bdf8"; ctx.font = "700 " + Math.round(26 * S) + "px CFBody, monospace";
    ctx.textAlign = "left";
    ctx.fillText("$ " + visC.slice(0, 34) + (Math.floor(t * 4) % 2 ? "_" : ""), bx + 40 * S, by + 125 * S);
    if (s.stat) {
      ctx.fillStyle = "#4ade80";
      ctx.fillText("=> RESULT: " + s.stat, bx + 40 * S, by + 195 * S);
    }
  } else {
    // Dynamic callout / statement visual badge
    const cy = by + bh * 0.48;
    ctx.fillStyle = ac + "22";
    ctx.beginPath(); ctx.arc(bx + bw / 2, cy, (110 + 10 * Math.sin(t * 2.5)) * S, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = darkInk; ctx.font = "700 " + Math.round(34 * S) + "px CFBody, sans-serif";
    ctx.textAlign = "center";
    wrapLines(body || s.headline, bw - 80 * S, ctx.font).slice(0, 4).forEach((ln, li) => ctx.fillText(ln, bx + bw / 2, cy - 34 * S + li * 48 * S));
  }
  ctx.restore();
}

// =========================================================================
// REFERENCE FLAGSHIP RENDERERS (8 Viral Styles Extracted from REFERENCE/)
// =========================================================================

function renderReferenceStyle(t, idx, s, local, sp, enter, exit, alpha) {
  const k = CFG.key, ac = CFG.accent;
  const im = s.image_url ? IMGS[s.image_url] : null;
  const isFirst = idx === 0, isLast = idx === CFG.scenes.length - 1;
  const isHindi = /[\\u0900-\\u097f]/.test(s.headline + s.body + s.kicker + s.stamp);
  const ctaKw = s.cta_keyword || (isLast ? CFG.cta_keyword : "");

  // ---------- 1. FOLK KATHA MYTHOLOGY (Video-2693) ----------
  if (k === "folk_katha") {
    const sky = ctx.createLinearGradient(0, 0, 0, H);
    if (idx % 3 === 1) { sky.addColorStop(0, "#241f31"); sky.addColorStop(0.65, "#46313d"); sky.addColorStop(1, "#18141c"); }
    else { sky.addColorStop(0, "#b68461"); sky.addColorStop(0.55, "#dfcca4"); sky.addColorStop(1, "#cbb389"); }
    ctx.fillStyle = sky; ctx.fillRect(0, 0, W, H);

    if (im) {
      drawCoverImage(im, 0, 0, W, H, sp, s.camera_move);
      const vg = ctx.createLinearGradient(0, 0, 0, H);
      vg.addColorStop(0, "rgba(25,14,10,0.45)");
      vg.addColorStop(0.32, "rgba(0,0,0,0)");
      vg.addColorStop(0.75, "rgba(0,0,0,0)");
      vg.addColorStop(1, "rgba(20,12,8,0.55)");
      ctx.fillStyle = vg; ctx.fillRect(0, 0, W, H);
    } else {
      // Procedural Folk Clouds + Kashi Temple Silhouette + Blue River with Floating Diyas
      ctx.save();
      ctx.fillStyle = idx % 3 === 1 ? "rgba(255,235,205,0.12)" : "rgba(248,242,226,0.75)";
      const drift = Math.sin(t * 0.45) * 35 * S;
      for (let i = -1; i < 8; i++) {
        ctx.beginPath(); ctx.arc(i*180*S + drift, H*0.64, 96*S, Math.PI, 0); ctx.fill();
      }
      // Temple Shikhars
      ctx.fillStyle = idx % 3 === 1 ? "#33262e" : "#c6aa81";
      ctx.strokeStyle = "#3c2319"; ctx.lineWidth = 3*S;
      [0.14, 0.34, 0.52, 0.72, 0.89].forEach((px, ti) => {
        const tw = (ti === 2 ? 170 : 120)*S, th = (ti === 2 ? 320 : 210)*S, bx = W*px, by = H*0.76;
        ctx.beginPath();
        ctx.moveTo(bx - tw/2, by);
        ctx.quadraticCurveTo(bx - tw*0.42, by - th*0.75, bx, by - th);
        ctx.quadraticCurveTo(bx + tw*0.42, by - th*0.75, bx + tw/2, by);
        ctx.closePath(); ctx.fill(); ctx.stroke();
        // Saffron temple flag
        ctx.strokeStyle = "#5a321e"; ctx.beginPath(); ctx.moveTo(bx, by-th); ctx.lineTo(bx, by-th-55*S); ctx.stroke();
        ctx.fillStyle = "#e69128"; ctx.beginPath();
        ctx.moveTo(bx, by-th-55*S); ctx.lineTo(bx+42*S, by-th-40*S); ctx.lineTo(bx, by-th-24*S); ctx.fill();
        ctx.fillStyle = idx % 3 === 1 ? "#33262e" : "#c6aa81";
      });
      // River ghats + teal water + floating diyas
      ctx.fillStyle = "#a88b63"; ctx.fillRect(0, H*0.76, W, H*0.09);
      ctx.fillStyle = "#356473"; ctx.fillRect(0, H*0.85, W, H*0.15);
      ctx.strokeStyle = "rgba(255,255,255,0.22)"; ctx.lineWidth = 2*S;
      for (let r = 0; r < 10; r++) {
        const rx = ((r*190 + t*22*(r%2?1:-1)) % W + W) % W, ry = H*0.87 + (r%4)*34*S;
        ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx + 85*S, ry); ctx.stroke();
      }
      for (let d = 0; d < 6; d++) {
        const dx = ((d*210 + t*16) % (W + 100*S)) - 50*S;
        const dy = H*0.88 + (d%3)*36*S + Math.sin(t*2 + d)*4*S;
        drawDiya(dx, dy, 16*S, t, d);
      }
      ctx.restore();
    }

    // Ornate Manuscript Border & Medallion on First / Last scenes (Signature of Video-2693!)
    if (isFirst || isLast) {
      const bW = 42 * S;
      ctx.fillStyle = "#6a1b20";
      ctx.fillRect(0, 0, bW, H); ctx.fillRect(W - bW, 0, bW, H);
      ctx.fillRect(0, 0, W, bW); ctx.fillRect(0, H - bW, W, bW);
      ctx.strokeStyle = ac; ctx.lineWidth = 4 * S;
      ctx.strokeRect(bW, bW, W - bW*2, H - bW*2);
      for (let y = bW; y < H - bW; y += 54*S) {
        ctx.fillStyle = ac;
        ctx.beginPath(); ctx.arc(bW/2, y, 8*S, 0, Math.PI*2); ctx.fill();
        ctx.beginPath(); ctx.arc(W - bW/2, y, 8*S, 0, Math.PI*2); ctx.fill();
      }
      if (!im) {
        // Circular ornate medallion frame
        ctx.save();
        ctx.translate(W/2, H*0.37);
        ctx.strokeStyle = "#6a1b20"; ctx.lineWidth = 56*S;
        ctx.beginPath(); ctx.arc(0, 0, 290*S, 0, Math.PI*2); ctx.stroke();
        ctx.strokeStyle = ac; ctx.lineWidth = 8*S;
        ctx.beginPath(); ctx.arc(0, 0, 322*S, 0, Math.PI*2); ctx.stroke();
        ctx.beginPath(); ctx.arc(0, 0, 260*S, 0, Math.PI*2); ctx.stroke();
        for (let a = 0; a < 16; a++) {
          const ang = (a / 16) * Math.PI * 2 + t * 0.12;
          ctx.fillStyle = a % 2 === 0 ? ac : "#d94f3d";
          ctx.beginPath(); ctx.ellipse(Math.cos(ang)*290*S, Math.sin(ang)*290*S, 18*S, 8*S, ang, 0, Math.PI*2); ctx.fill();
        }
        ctx.restore();
      }
    }

    // Typography: Top-Safe Bold Gold-Gradient Serif Hinglish + Devanagari Callout Stamp
    ctx.save();
    ctx.globalAlpha = alpha;
    const headTxt = isHindi ? s.headline : s.headline.toUpperCase();
    const hSize = Math.round((headTxt.length > 30 ? 64 : 78) * S);
    const capY = isFirst && !im ? H * 0.64 : H * 0.16;
    const usedH = drawGoldWordCaption(headTxt, W/2, capY, W - 160*S, hSize, isHindi ? "CFHindi, serif" : "CFSerif, serif", sp, ac, "#2e1209", s, local);

    if (s.stamp) {
      const stP = back(clamp((local - 0.25) / 0.45), 1.5);
      ctx.save();
      ctx.translate(W/2, capY + usedH * 0.72 + 74*S);
      ctx.scale(0.75 + 0.25 * stP, 0.75 + 0.25 * stP);
      ctx.font = "800 " + Math.round(62*S) + "px CFHindi, CFSerif, serif";
      ctx.textAlign = "center";
      ctx.lineWidth = 7*S; ctx.strokeStyle = "#3a120a";
      ctx.strokeText(s.stamp, 0, 0);
      ctx.fillStyle = "#ffae38";
      ctx.fillText(s.stamp, 0, 0);
      ctx.restore();
    }
    if (s.body) {
      ctx.font = "600 " + Math.round(36*S) + "px " + (isHindi ? "CFHindi" : "CFBody") + ", sans-serif";
      const bLines = wrapLines(s.body, W - 200*S, ctx.font);
      ctx.textAlign = "center";
      ctx.fillStyle = "rgba(255,248,232,0.92)";
      ctx.strokeStyle = "rgba(24,12,8,0.8)"; ctx.lineWidth = 5*S;
      const by0 = H * 0.80;
      bLines.forEach((ln, bi) => { ctx.strokeText(ln, W/2, by0 + bi*48*S); ctx.fillText(ln, W/2, by0 + bi*48*S); });
    }
    ctx.restore();
    return;
  }

  // ---------- 2. KALAMKARI GOLD-LEAF EPIC (Video-29761) ----------
  if (k === "kalamkari_epic") {
    const bgG = ctx.createRadialGradient(W/2, H*0.42, 40*S, W/2, H*0.46, H*0.72);
    bgG.addColorStop(0, "#4e3e1b");
    bgG.addColorStop(0.45, "#1f180c");
    bgG.addColorStop(1, "#090804");
    ctx.fillStyle = bgG; ctx.fillRect(0, 0, W, H);

    if (im) {
      drawCoverImage(im, 0, 0, W, H, sp, s.camera_move);
      const vg = ctx.createRadialGradient(W/2, H*0.46, W*0.25, W/2, H*0.46, H*0.72);
      vg.addColorStop(0, "rgba(0,0,0,0.08)");
      vg.addColorStop(1, "rgba(8,6,3,0.78)");
      ctx.fillStyle = vg; ctx.fillRect(0, 0, W, H);
    } else {
      // Volumetric god-rays + ornate crimson temple arch + rotating Dharma chakra
      ctx.save();
      const rayG = ctx.createLinearGradient(W/2, 0, W/2, H*0.85);
      rayG.addColorStop(0, "rgba(255,215,120,0.28)");
      rayG.addColorStop(1, "rgba(255,215,120,0)");
      ctx.fillStyle = rayG;
      ctx.beginPath();
      ctx.moveTo(W*0.38, 0); ctx.lineTo(W*0.62, 0);
      ctx.lineTo(W*0.85, H*0.88); ctx.lineTo(W*0.15, H*0.88); ctx.closePath(); ctx.fill();

      // Sacred Dharma Wheel rotating gently
      ctx.save();
      ctx.translate(W/2, H*0.44);
      ctx.rotate(t * 0.25);
      ctx.strokeStyle = ac + "88"; ctx.lineWidth = 8*S;
      ctx.beginPath(); ctx.arc(0, 0, 210*S, 0, Math.PI*2); ctx.stroke();
      ctx.beginPath(); ctx.arc(0, 0, 175*S, 0, Math.PI*2); ctx.stroke();
      for (let spk = 0; spk < 12; spk++) {
        const ang = (spk/12)*Math.PI*2;
        ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(ang)*208*S, Math.sin(ang)*208*S); ctx.stroke();
      }
      ctx.restore();

      // Temple Arch Silhouette + Diyas
      ctx.strokeStyle = "#8a281c"; ctx.lineWidth = 22*S;
      ctx.beginPath();
      ctx.moveTo(140*S, H*0.88); ctx.lineTo(140*S, H*0.36);
      ctx.arc(W/2, H*0.36, W/2 - 140*S, Math.PI, 0);
      ctx.lineTo(W - 140*S, H*0.88); ctx.stroke();
      ctx.strokeStyle = ac; ctx.lineWidth = 5*S; ctx.stroke();
      drawDiya(210*S, H*0.86, 26*S, t, 1);
      drawDiya(W - 210*S, H*0.86, 26*S, t, 2);
      ctx.restore();
    }

    // Floating gold dust motes
    ctx.save();
    for (let p = 0; p < 34; p++) {
      const px = hash(p*7.1) * W;
      const py = ((hash(p*13.7) * H - t * (18 + hash(p)*28) * S) % H + H) % H;
      ctx.fillStyle = "rgba(255,224,130," + (0.25 + 0.5*Math.sin(t*3 + p)) + ")";
      ctx.beginPath(); ctx.arc(px, py, (2 + hash(p*3)*3.5)*S, 0, Math.PI*2); ctx.fill();
    }
    ctx.restore();

    // Small-Caps Literary Serif Captions (Video-29761 signature!)
    ctx.save();
    ctx.globalAlpha = alpha;
    const headTxt = isHindi ? s.headline : s.headline.toUpperCase();
    const hSize = Math.round((headTxt.length > 34 ? 44 : 54) * S);
    const capY = idx % 2 === 0 ? H * 0.16 : H * 0.72;
    drawGoldWordCaption(headTxt, W/2, capY, W - 160*S, hSize, isHindi ? "CFHindi, serif" : "CFSerif, serif", sp, "#7be3c3", "#090704", s, local);
    if (s.body) {
      ctx.font = "500 " + Math.round(34*S) + "px CFSerif, serif";
      ctx.textAlign = "center"; ctx.fillStyle = "#e8d9b5cc";
      const bl = wrapLines(s.body, W - 200*S, ctx.font);
      bl.forEach((ln, bi) => ctx.fillText(ln, W/2, capY + 120*S + bi*46*S));
    }
    ctx.restore();
    return;
  }

  // ---------- 3. MYTHOLOGY DOSSIER + DM FUNNEL (Video-74429) ----------
  if (k === "myth_dossier") {
    const bgG = ctx.createLinearGradient(0, 0, 0, H);
    bgG.addColorStop(0, "#120919"); bgG.addColorStop(0.5, "#1f0c14"); bgG.addColorStop(1, "#09060d");
    ctx.fillStyle = bgG; ctx.fillRect(0, 0, W, H);

    // Subtle Astrolabe Cosmic Rings
    ctx.save();
    ctx.strokeStyle = "rgba(229,184,75,0.12)"; ctx.lineWidth = 2*S;
    for (let r = 160; r <= 520; r += 90) {
      ctx.beginPath(); ctx.arc(W/2, H*0.44, r*S, 0, Math.PI*2); ctx.stroke();
    }
    for (let a = 0; a < 12; a++) {
      const ang = (a/12)*Math.PI*2 + t*0.04;
      ctx.beginPath(); ctx.moveTo(W/2, H*0.44); ctx.lineTo(W/2 + Math.cos(ang)*620*S, H*0.44 + Math.sin(ang)*620*S); ctx.stroke();
    }
    ctx.restore();

    if (im && !isLast) {
      drawCoverImage(im, 0, 0, W, H, sp, s.camera_move);
      const vg = ctx.createLinearGradient(0, 0, 0, H);
      vg.addColorStop(0, "rgba(11,8,17,0.65)"); vg.addColorStop(0.35, "rgba(11,8,17,0.12)");
      vg.addColorStop(0.7, "rgba(11,8,17,0.22)"); vg.addColorStop(1, "rgba(11,8,17,0.85)");
      ctx.fillStyle = vg; ctx.fillRect(0, 0, W, H);
    }

    // Final scene: 5-Step Ascending Glowing Staircase + Comment-DM CTA (Video-74429 signature!)
    if (isLast && ctaKw) {
      ctx.save();
      ctx.globalAlpha = alpha;
      const icons = ["SCRIPT", "VOICE", "ART", "MOTION", "MIX"];
      for (let stp = 0; stp < 5; stp++) {
        const bx = 90*S + stp * 182*S;
        const bh = (220 + stp * 115) * S * eo(clamp((local - stp*0.09)/0.45));
        const by = H*0.84 - bh;
        const barG = ctx.createLinearGradient(bx, by, bx, H*0.84);
        barG.addColorStop(0, "rgba(229,184,75,0.34)"); barG.addColorStop(1, "rgba(52,13,19,0.08)");
        ctx.fillStyle = barG; ctx.fillRect(bx, by, 150*S, bh);
        ctx.fillStyle = ac; ctx.fillRect(bx, by, 150*S, 10*S);
        // Rounded white tile above step
        ctx.fillStyle = "#faf3e3";
        ctx.beginPath(); ctx.roundRect(bx + 18*S, by - 96*S, 114*S, 76*S, 18*S); ctx.fill();
        ctx.fillStyle = "#340d13"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "center"; ctx.fillText(icons[stp], bx + 75*S, by - 50*S);
      }
      // Animated Comment Input Pill typing CTA keyword
      const typedLen = Math.ceil(ctaKw.length * clamp((local - 0.35) / 0.9));
      const typed = ctaKw.slice(0, typedLen);
      ctx.fillStyle = "#ffffff";
      ctx.beginPath(); ctx.roundRect(140*S, H*0.18, W - 280*S, 92*S, 46*S); ctx.fill();
      ctx.fillStyle = "#120919"; ctx.font = "800 " + Math.round(42*S) + "px CFDisplay, sans-serif";
      ctx.textAlign = "left"; ctx.fillText("💬  " + typed + (Math.floor(t*3)%2 ? "|" : ""), 190*S, H*0.18 + 60*S);
      // Gold Follow pill (auto-sized to text width so it never overflows!)
      const followTxt = "COMMENT '" + ctaKw + "' + FOLLOW";
      ctx.font = "800 " + Math.round(30*S) + "px CFDisplay, sans-serif";
      const fPillW = Math.min(W - 140*S, Math.max(440*S, ctx.measureText(followTxt).width + 88*S));
      ctx.fillStyle = ac;
      ctx.beginPath(); ctx.roundRect(W/2 - fPillW/2, H*0.26, fPillW, 68*S, 34*S); ctx.fill();
      ctx.fillStyle = "#1b0d14";
      ctx.textAlign = "center"; ctx.fillText(followTxt, W/2, H*0.26 + 44*S);
      ctx.restore();
    }

    // Main Dossier Typography + Flickering Diya
    ctx.save();
    ctx.globalAlpha = alpha;
    if (!isLast) {
      if (s.kicker) {
        ctx.fillStyle = ac; ctx.font = "800 " + Math.round(34*S) + "px CFBody, sans-serif";
        ctx.textAlign = "center"; ctx.fillText("◆  " + s.kicker.toUpperCase() + "  ◆", W/2, H*0.12);
      }
      drawGoldWordCaption(isHindi ? s.headline : s.headline.toUpperCase(), W/2, H*0.20, W - 150*S, Math.round(68*S), isHindi ? "CFHindi, serif" : "CFSerif, serif", sp, ac, "#1a070a", s, local);
      if (s.body) {
        ctx.font = "600 " + Math.round(38*S) + "px " + (isHindi ? "CFHindi" : "CFBody") + ", sans-serif";
        ctx.textAlign = "center"; ctx.fillStyle = "#f5efe6e6";
        const bl = wrapLines(s.body, W - 180*S, ctx.font);
        bl.forEach((ln, bi) => ctx.fillText(ln, W/2, H*0.77 + bi*52*S));
      }
      drawDiya(W - 140*S, H*0.89, 24*S, t, 3);
    } else {
      drawGoldWordCaption(s.headline, W/2, H*0.90, W - 160*S, Math.round(48*S), isHindi ? "CFHindi, sans-serif" : "CFDisplay, sans-serif", sp, ac, "#0b0811", s, local);
    }
    ctx.restore();
    return;
  }

  // ---------- 4. 3-STEP DARK TECH TUTORIAL (Video-9592) ----------
  if (k === "code_tutorial") {
    const bgG = ctx.createRadialGradient(W/2, H*0.35, 80*S, W/2, H*0.5, H*0.75);
    bgG.addColorStop(0, "#141845"); bgG.addColorStop(1, "#050716");
    ctx.fillStyle = bgG; ctx.fillRect(0, 0, W, H);

    // Subtle geometric constellation lines & stars
    ctx.save();
    ctx.strokeStyle = "rgba(120,145,255,0.10)"; ctx.lineWidth = 2*S;
    for (let g = -2; g < 6; g++) {
      ctx.beginPath(); ctx.moveTo(0, g*340*S); ctx.lineTo(W, g*340*S + 520*S); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(W, g*340*S); ctx.lineTo(0, g*340*S + 520*S); ctx.stroke();
    }
    for (let stIdx = 0; stIdx < 45; stIdx++) {
      const sx = hash(stIdx*11.3)*W, sy = hash(stIdx*23.1)*H;
      ctx.fillStyle = "rgba(255,255,255," + (0.2 + 0.45*Math.sin(t*2.5 + stIdx)) + ")";
      ctx.beginPath(); ctx.arc(sx, sy, (1.5 + hash(stIdx)*2.5)*S, 0, Math.PI*2); ctx.fill();
    }
    ctx.restore();

    ctx.save();
    ctx.globalAlpha = alpha;

    // Top 3-Segment Step Progress Bar (Video-9592 signature!)
    const segs = Math.min(4, Math.max(3, CFG.scenes.length));
    const activeSeg = Math.min(segs - 1, Math.floor((idx / Math.max(1, CFG.scenes.length)) * segs));
    const sw = 96*S, gap = 22*S, startX = W/2 - (segs*sw + (segs-1)*gap)/2;
    for (let sg = 0; sg < segs; sg++) {
      ctx.fillStyle = sg <= activeSeg ? ac : "rgba(255,255,255,0.22)";
      ctx.beginPath(); ctx.roundRect(startX + sg*(sw+gap), 120*S, sw, 10*S, 5*S); ctx.fill();
    }

    // Condensed Display Header (e.g. STEP 1 / ANIMATION)
    const stepTag = (s.kicker || ("STEP " + (idx + 1))).toUpperCase();
    ctx.fillStyle = ac; ctx.font = "800 " + Math.round(32*S) + "px CFBody, sans-serif";
    ctx.textAlign = "center"; ctx.fillText("—  " + stepTag + "  —", W/2, 200*S);

    const bigTitle = (s.stat || s.headline.split(/\\s+/).slice(0, 3).join(" ")).toUpperCase();
    ctx.fillStyle = "#f6f2df"; ctx.font = "900 " + Math.round(112*S) + "px CFImpact, CFDisplay, sans-serif";
    ctx.fillText(bigTitle.slice(0, 18), W/2, 326*S);

    // Center Interactive Dark UI Mockup Card (or Art Preview inside Gold-Bordered Frame)
    const cx = 86*S, cy = 420*S, cw = W - 172*S, ch = 820*S;
    ctx.fillStyle = "rgba(13,17,46,0.92)";
    ctx.strokeStyle = ac + "88"; ctx.lineWidth = 3*S;
    ctx.beginPath(); ctx.roundRect(cx, cy, cw, ch, 34*S); ctx.fill(); ctx.stroke();

    if (im) {
      ctx.save();
      ctx.beginPath(); ctx.roundRect(cx + 12*S, cy + 12*S, cw - 24*S, ch - 24*S, 24*S); ctx.clip();
      drawCoverImage(im, cx + 12*S, cy + 12*S, cw - 24*S, ch - 24*S, sp, s.camera_move);
      ctx.restore();
    } else if (isLast) {
      // Search bar + COPY PASTE DONE! stamps
      ctx.strokeStyle = ac; ctx.lineWidth = 4*S;
      ctx.beginPath(); ctx.roundRect(cx + 50*S, cy + 190*S, cw - 100*S, 108*S, 54*S); ctx.stroke();
      const qTxt = (CFG.brand_handle || ctaKw || "clipforge.studio").slice(0, 22);
      const visQ = qTxt.slice(0, Math.ceil(qTxt.length * clamp(sp * 1.6)));
      ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(46*S) + "px CFBody, monospace";
      ctx.textAlign = "left"; ctx.fillText("🔍  " + visQ + "|", cx + 92*S, cy + 260*S);
      ["COPY", "PASTE", "DONE!"].forEach((bTxt, bi) => {
        const bp = back(clamp((local - 0.35 - bi*0.18)/0.35), 1.8);
        ctx.save();
        ctx.translate(cx + 170*S + bi*260*S, cy + 480*S);
        ctx.rotate((bi - 1) * 0.06);
        ctx.scale(bp, bp);
        ctx.fillStyle = bi === 2 ? ac : "#141845";
        ctx.strokeStyle = ac; ctx.lineWidth = 4*S;
        ctx.beginPath(); ctx.roundRect(-105*S, -46*S, 210*S, 92*S, 16*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = bi === 2 ? "#08091e" : "#ffffff";
        ctx.font = "900 " + Math.round(42*S) + "px CFImpact, sans-serif";
        ctx.textAlign = "center"; ctx.fillText(bTxt, 0, 15*S);
        ctx.restore();
      });
    } else if (idx % 3 === 1) {
      // Voiceover Waveform Card (Step 2 VoiceStudio!)
      ctx.fillStyle = "rgba(255,255,255,0.12)";
      ctx.beginPath(); ctx.roundRect(cx + 46*S, cy + 70*S, 180*S, 54*S, 27*S); ctx.fill();
      ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(28*S) + "px CFBody, sans-serif";
      ctx.textAlign = "center"; ctx.fillText("VOICESTUDIO", cx + 136*S, cy + 106*S);
      const bars = 32;
      for (let b = 0; b < bars; b++) {
        const bh = (28 + 180 * Math.abs(Math.sin(t*7.2 + b*0.55) * Math.cos(t*2.9 + b*0.28))) * S;
        ctx.fillStyle = ac;
        ctx.fillRect(cx + 68*S + b*((cw - 136*S)/bars), cy + 440*S - bh/2, 12*S, bh);
      }
      ctx.fillStyle = "#c9d4ff"; ctx.font = "600 " + Math.round(34*S) + "px monospace";
      ctx.textAlign = "left";
      const quote = wrapLines('"' + (s.body || s.headline) + '"', cw - 110*S, ctx.font);
      quote.slice(0, 3).forEach((ln, qi) => ctx.fillText(ln, cx + 55*S, cy + 210*S + qi*48*S));
    } else {
      // CLI Prompt Terminal Card + Progress Bar
      ctx.fillStyle = "#ff5f56"; ctx.beginPath(); ctx.arc(cx + 46*S, cy + 44*S, 10*S, 0, Math.PI*2); ctx.fill();
      ctx.fillStyle = "#ffbd2e"; ctx.beginPath(); ctx.arc(cx + 78*S, cy + 44*S, 10*S, 0, Math.PI*2); ctx.fill();
      ctx.fillStyle = "#27c93f"; ctx.beginPath(); ctx.arc(cx + 110*S, cy + 44*S, 10*S, 0, Math.PI*2); ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.10)"; ctx.beginPath(); ctx.moveTo(cx, cy+84*S); ctx.lineTo(cx+cw, cy+84*S); ctx.stroke();
      const cmdTxt = "> " + (s.body || s.headline);
      const vis = cmdTxt.slice(0, Math.ceil(cmdTxt.length * clamp(sp * 1.45)));
      ctx.fillStyle = "#9ef0ff"; ctx.font = "600 " + Math.round(34*S) + "px monospace"; ctx.textAlign = "left";
      wrapLines(vis, cw - 96*S, ctx.font).slice(0, 5).forEach((ln, li) => ctx.fillText(ln, cx + 48*S, cy + 165*S + li*52*S));
      // Render progress bar at bottom of card
      ctx.fillStyle = "rgba(255,255,255,0.14)";
      ctx.beginPath(); ctx.roundRect(cx + 48*S, cy + ch - 130*S, cw - 96*S, 22*S, 11*S); ctx.fill();
      ctx.fillStyle = ac;
      ctx.beginPath(); ctx.roundRect(cx + 48*S, cy + ch - 130*S, (cw - 96*S) * eo(sp), 22*S, 11*S); ctx.fill();
      ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(28*S) + "px monospace";
      ctx.fillText("RENDERING " + Math.round(eo(sp)*100) + "%", cx + 48*S, cy + ch - 154*S);
    }

    // Bottom Heavy Bold Hinglish/English Captions with Active Gold Word
    drawGoldWordCaption(s.headline.toUpperCase(), W/2, H*0.80, W - 140*S, Math.round(58*S), isHindi ? "CFHindi, sans-serif" : "CFDisplay, sans-serif", sp, ac, "#050716", s, local);
    ctx.restore();
    return;
  }

  // ---------- 5. FRAMED 16:9 ART / MUGHAL SHOWCASE CARD (Video-26142 & 56350) ----------
  if (k === "framed_gallery") {
    ctx.fillStyle = "#faf5e1"; ctx.fillRect(0, 0, W, H);
    // Faint rotating mandala watermark circles
    ctx.save();
    ctx.strokeStyle = "rgba(180,155,110,0.16)"; ctx.lineWidth = 4*S;
    [[140*S, 180*S, 240*S], [W - 120*S, 520*S, 280*S], [W/2, H*0.78, 320*S]].forEach(([mx, my, mr], mi) => {
      ctx.save(); ctx.translate(mx, my); ctx.rotate(t*0.08*(mi%2?1:-1));
      ctx.beginPath(); ctx.arc(0, 0, mr, 0, Math.PI*2); ctx.stroke();
      for (let p = 0; p < 12; p++) {
        const ang = (p/12)*Math.PI*2;
        ctx.beginPath(); ctx.arc(Math.cos(ang)*mr*0.72, Math.sin(ang)*mr*0.72, mr*0.26, 0, Math.PI*2); ctx.stroke();
      }
      ctx.restore();
    });
    ctx.restore();

    // Top Collab Badges: [Left Niche/Studio Icon] x [Right AI Starburst Icon]
    ctx.save();
    const bY = 230*S, bSz = 200*S;
    ctx.fillStyle = "#2b1e4a";
    ctx.beginPath(); ctx.roundRect(W/2 - bSz - 64*S, bY, bSz, bSz, 36*S); ctx.fill();
    ctx.fillStyle = "#f2cf66"; ctx.font = "800 " + Math.round(36*S) + "px CFDisplay, sans-serif";
    ctx.textAlign = "center"; ctx.fillText((CFG.niche_name || "STUDIO").slice(0, 8).toUpperCase(), W/2 - bSz/2 - 64*S, bY + bSz*0.56);

    ctx.fillStyle = "#1c1613"; ctx.font = "900 " + Math.round(64*S) + "px CFDisplay, sans-serif";
    ctx.fillText("×", W/2, bY + bSz*0.58);

    ctx.fillStyle = "#d97757";
    ctx.beginPath(); ctx.roundRect(W/2 + 64*S, bY, bSz, bSz, 36*S); ctx.fill();
    // 10-ray AI starburst
    ctx.save(); ctx.translate(W/2 + 64*S + bSz/2, bY + bSz/2); ctx.rotate(t*0.3);
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 14*S; ctx.lineCap = "round";
    for (let r = 0; r < 10; r++) {
      const a = (r/10)*Math.PI*2;
      ctx.beginPath(); ctx.moveTo(Math.cos(a)*20*S, Math.sin(a)*20*S); ctx.lineTo(Math.cos(a)*68*S, Math.sin(a)*68*S); ctx.stroke();
    }
    ctx.restore();
    ctx.restore();

    // Center Rounded 16:9 Cinema Frame
    const fx = 52*S, fy = 540*S, fw = W - 104*S, fh = Math.round(fw * 9 / 16);
    ctx.save();
    ctx.shadowColor = "rgba(40,25,10,0.28)"; ctx.shadowBlur = 42*S; ctx.shadowOffsetY = 18*S;
    ctx.fillStyle = "#1b1410";
    ctx.beginPath(); ctx.roundRect(fx, fy, fw, fh, 30*S); ctx.fill();
    ctx.restore();

    ctx.save();
    ctx.beginPath(); ctx.roundRect(fx, fy, fw, fh, 30*S); ctx.clip();
    if (im) {
      drawCoverImage(im, fx, fy, fw, fh, sp, s.camera_move);
    } else {
      const g = ctx.createLinearGradient(fx, fy, fx, fy + fh);
      g.addColorStop(0, "#1c1938"); g.addColorStop(0.55, "#b35b32"); g.addColorStop(1, "#f2b84b");
      ctx.fillStyle = g; ctx.fillRect(fx, fy, fw, fh);
      ctx.fillStyle = "#fff6d1";
      ctx.beginPath(); ctx.arc(fx + fw/2, fy + fh*0.58 - sp*45*S, 115*S, 0, Math.PI*2); ctx.fill();
    }
    // Bottom caption scrim inside 16:9 viewport
    const scG = ctx.createLinearGradient(0, fy + fh*0.55, 0, fy + fh);
    scG.addColorStop(0, "rgba(0,0,0,0)"); scG.addColorStop(1, "rgba(18,10,6,0.78)");
    ctx.fillStyle = scG; ctx.fillRect(fx, fy + fh*0.55, fw, fh*0.45);
    ctx.globalAlpha = alpha;
    drawGoldWordCaption(s.headline, W/2, fy + fh - 74*S, fw - 80*S, Math.round(44*S), isHindi ? "CFHindi, serif" : "CFSerif, serif", sp, "#f7d438", "#1a0c06", s, local);
    ctx.restore();

    // Red Tool-Stack Pill + Handle + Delayed Yellow CTA Pill (appears after 55% total time!)
    ctx.save();
    ctx.fillStyle = ac;
    ctx.beginPath(); ctx.roundRect(120*S, fy + fh + 66*S, W - 240*S, 84*S, 18*S); ctx.fill();
    ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(38*S) + "px CFDisplay, sans-serif";
    ctx.textAlign = "center"; ctx.fillText((s.kicker || CFG.title || "Made with ClipForge Studio").slice(0, 32), W/2, fy + fh + 120*S);

    if (s.body) {
      ctx.fillStyle = "#6e5c4a"; ctx.font = "600 " + Math.round(32*S) + "px CFBody, sans-serif";
      ctx.fillText(s.body.slice(0, 48), W/2, fy + fh + 206*S);
    }
    if (t >= CFG.total * 0.55 || isLast) {
      const cp = back(clamp((t - CFG.total * 0.55) / 0.45), 1.6);
      const yTxt = ctaKw ? ('Comment "' + ctaKw + '" for Prompts') : "Follow for more AI Films";
      ctx.font = "800 " + Math.round(34*S) + "px CFDisplay, sans-serif";
      const yPillW = Math.min(W - 110*S, Math.max(580*S, ctx.measureText(yTxt).width + 96*S));
      ctx.save();
      ctx.translate(W/2, fy + fh + 310*S);
      ctx.scale(cp, cp);
      ctx.fillStyle = "#f7d438";
      ctx.beginPath(); ctx.roundRect(-yPillW/2, -42*S, yPillW, 84*S, 18*S); ctx.fill();
      ctx.fillStyle = "#1b1410";
      ctx.fillText(yTxt, 0, 12*S);
      ctx.restore();
    }
    if (CFG.brand_handle) {
      ctx.fillStyle = "#8a7865"; ctx.font = "700 " + Math.round(32*S) + "px CFBody, sans-serif";
      ctx.fillText(CFG.brand_handle, W/2, H - 180*S);
    }
    ctx.restore();
    return;
  }

  // ---------- 6. TOP-DOWN POETIC VECTOR (Video-55898) ----------
  if (k === "topdown_poetic") {
    ctx.fillStyle = "#102329"; ctx.fillRect(0, 0, W, H);
    if (im) {
      drawCoverImage(im, 0, 0, W, H, sp, s.camera_move);
      ctx.fillStyle = "rgba(8,22,26,0.38)"; ctx.fillRect(0, 0, W, H);
    } else {
      // Stepped ghat stones + dark teal river + shimmering ripples + golden thread + fairy lights
      ctx.fillStyle = "#25313b"; ctx.fillRect(0, 0, W, H*0.28);
      for (let stp = 0; stp < 5; stp++) {
        ctx.fillStyle = stp%2 ? "#2c3944" : "#222d36";
        ctx.fillRect(0, stp*105*S, W, 102*S);
      }
      ctx.fillStyle = "#112c30"; ctx.fillRect(0, H*0.28, W, H*0.44);
      ctx.fillStyle = "#172b24"; ctx.fillRect(0, H*0.72, W, H*0.28);
      // Center water shimmer bars
      ctx.strokeStyle = "rgba(255,255,255,0.28)"; ctx.lineWidth = 4*S;
      for (let w = 0; w < 9; w++) {
        const ww = (140 - Math.abs(w - 4)*24 + Math.sin(t*3 + w)*14)*S;
        ctx.beginPath(); ctx.moveTo(W/2 - ww/2, H*0.36 + w*36*S); ctx.lineTo(W/2 + ww/2, H*0.36 + w*36*S); ctx.stroke();
      }
      // Twinkling warm fairy lights along both vertical edges
      for (let f = 0; f < 18; f++) {
        const fy = 120*S + f * 96*S;
        const glow = 0.55 + 0.45 * Math.sin(t*4 + f*0.9);
        [64*S + Math.sin(f)*18*S, W - 64*S - Math.sin(f)*18*S].forEach(fx => {
          const g = ctx.createRadialGradient(fx, fy, 1, fx, fy, 26*S);
          g.addColorStop(0, "rgba(255,235,165," + glow + ")"); g.addColorStop(1, "rgba(255,200,90,0)");
          ctx.fillStyle = g; ctx.beginPath(); ctx.arc(fx, fy, 26*S, 0, Math.PI*2); ctx.fill();
        });
      }
      // Glowing golden connecting thread
      ctx.save();
      ctx.strokeStyle = ac; ctx.lineWidth = 6*S; ctx.shadowColor = ac; ctx.shadowBlur = 22*S;
      ctx.beginPath();
      const steps = Math.floor(80 * eo(sp));
      for (let p = 0; p <= steps; p++) {
        const u = p / 80;
        const tx = W/2 + Math.sin(u * Math.PI * 3 + t) * 140*S;
        const ty = H*0.26 + u * H*0.50;
        if (p === 0) ctx.moveTo(tx, ty); else ctx.lineTo(tx, ty);
      }
      ctx.stroke(); ctx.restore();
      drawDiya(W*0.26, H*0.44, 18*S, t, 1);
      drawDiya(W*0.76, H*0.55, 18*S, t, 2);
    }

    // Translucent top music/title pill
    ctx.save();
    ctx.fillStyle = "rgba(8,18,22,0.72)";
    ctx.strokeStyle = "rgba(255,255,255,0.16)"; ctx.lineWidth = 2*S;
    ctx.beginPath(); ctx.roundRect(190*S, 96*S, W - 380*S, 108*S, 26*S); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(32*S) + "px CFDisplay, sans-serif";
    ctx.textAlign = "left"; ctx.fillText((CFG.title || "Poetic Story").slice(0, 24), 240*S, 145*S);
    ctx.fillStyle = "#a8c7cc"; ctx.font = "500 " + Math.round(24*S) + "px CFBody, sans-serif";
    ctx.fillText((CFG.niche_name || "ClipForge") + " × Visual Audio", 240*S, 182*S);
    ctx.restore();

    ctx.save(); ctx.globalAlpha = alpha;
    drawGoldWordCaption(s.headline, W/2, H*0.76, W - 180*S, Math.round(54*S), isHindi ? "CFHindi, serif" : "CFSerif, serif", sp, ac, "#071418", s, local);
    ctx.restore();
    return;
  }

  // ---------- 7. LIVE WHITEBOARD ELI5 COMEDY (Video-59894) ----------
  if (k === "whiteboard_comic") {
    const bgG = ctx.createLinearGradient(0, 0, 0, H);
    bgG.addColorStop(0, "#243b55"); bgG.addColorStop(0.55, "#171a1c"); bgG.addColorStop(1, "#2d241c");
    ctx.fillStyle = bgG; ctx.fillRect(0, 0, W, H);

    // Translucent Dark Rounded Pill Subtitle Box at Top (Video-59894 signature!)
    ctx.save(); ctx.globalAlpha = alpha;
    const capFont = "700 " + Math.round(44*S) + "px " + (isHindi ? "CFHindi" : "CFBody") + ", sans-serif";
    const capLines = wrapLines(s.headline, W - 220*S, capFont);
    const pillH = Math.max(96*S, capLines.length * 56*S + 44*S);
    ctx.fillStyle = "rgba(28,42,54,0.92)";
    ctx.beginPath(); ctx.roundRect(110*S, 150*S, W - 220*S, pillH, 28*S); ctx.fill();
    ctx.font = capFont; ctx.fillStyle = "#ffffff"; ctx.textAlign = "center";
    capLines.forEach((ln, li) => ctx.fillText(ln, W/2, 206*S + li*56*S));
    ctx.restore();

    // Mounted Classroom Whiteboard in Center
    const wx = 72*S, wy = 470*S, ww = W - 144*S, wh = 760*S;
    ctx.fillStyle = "#9aa2a8"; ctx.beginPath(); ctx.roundRect(wx - 16*S, wy - 16*S, ww + 32*S, wh + 32*S, 14*S); ctx.fill();
    ctx.fillStyle = "#e6e4d8"; ctx.fillRect(wx, wy, ww, wh);
    // Marker tray
    ctx.fillStyle = "#2d5ca8"; ctx.fillRect(W/2 - 90*S, wy + wh - 6*S, 54*S, 14*S);
    ctx.fillStyle = "#c93838"; ctx.fillRect(W/2 - 24*S, wy + wh - 6*S, 54*S, 14*S);
    ctx.fillStyle = "#3a8f5c"; ctx.fillRect(W/2 + 42*S, wy + wh - 6*S, 54*S, 14*S);

    ctx.save(); ctx.globalAlpha = alpha;
    if (im) {
      drawCoverImage(im, wx + 18*S, wy + 18*S, ww - 36*S, wh - 36*S, sp, s.camera_move);
    } else {
      // Whiteboard Title + Underline (adaptive shrink/wrap — never slice mid-word!)
      const wbTitle = String(CFG.title || "Explained Simply").trim();
      const wbSize = wbTitle.length > 26 ? Math.round(40*S) : Math.round(50*S);
      const wbFont = "800 " + wbSize + "px " + (isHindi ? "CFHindi" : "CFBody") + ", sans-serif";
      const wbLines = wrapLines(wbTitle, ww - 100*S, wbFont).slice(0, 2);
      ctx.fillStyle = "#1b1d1f"; ctx.font = wbFont; ctx.textAlign = "center";
      wbLines.forEach((ln, li) => ctx.fillText(ln, W/2, wy + (wbLines.length > 1 ? 68 : 92)*S + li*Math.round(wbSize*1.12)));
      const ulY = wy + (wbLines.length > 1 ? 132 : 118)*S;
      ctx.fillRect(wx + 120*S, ulY, ww - 240*S, 6*S);

      // Jargon Strikethrough Line (if kicker exists)
      if (s.kicker) {
        ctx.fillStyle = "#364152"; ctx.font = "700 " + Math.round(36*S) + "px CFBody, sans-serif";
        ctx.fillText(s.kicker, W/2, ulY + 62*S);
        const stW = Math.min(ww - 180*S, ctx.measureText(s.kicker).width + 60*S) * eo(clamp((local - 0.35)/0.45));
        ctx.strokeStyle = "#c93838"; ctx.lineWidth = 9*S;
        ctx.beginPath(); ctx.moveTo(W/2 - stW/2, ulY + 52*S); ctx.lineTo(W/2 + stW/2, ulY + 52*S); ctx.stroke();
      }
      const diagY = ulY + (s.kicker ? 96 : 36)*S;
      const diagH = (wy + wh - 24*S) - diagY;
      drawShotVisual(s, idx, t, local, sp, wx + 28*S, diagY, ww - 56*S, diagH, ac, "#1b1d1f", "#1b1d1f", "rgba(27,29,31,0.06)");
    }

    // Fill lower safe-stage cleanly with accent badge + Hinglish voice-locked Karaoke Pill
    if (s.stamp) {
      const stP = back(clamp((local - 0.2) / 0.38), 1.5);
      ctx.save();
      ctx.translate(W/2, wy + wh + 68*S);
      ctx.scale(0.8 + 0.2*stP, 0.8 + 0.2*stP);
      ctx.font = "800 " + Math.round(30*S) + "px CFHindi, CFBody, sans-serif";
      const sw = Math.min(W - 180*S, ctx.measureText(s.stamp).width + 52*S);
      ctx.fillStyle = ac; ctx.beginPath(); ctx.roundRect(-sw/2, -26*S, sw, 52*S, 26*S); ctx.fill();
      ctx.fillStyle = "#171a1c"; ctx.textAlign = "center"; ctx.fillText(s.stamp, 0, 10*S);
      ctx.restore();
    }
    if (s.caption && s.caption.toLowerCase() !== String(s.headline || "").toLowerCase()) {
      drawKaraokePill(s, sp, local, ac, wy + wh + 250*S, false);
    } else if (s.say && !isHindi) {
      drawKaraokePill(s, sp, local, ac, wy + wh + 250*S, false);
    }
    ctx.restore();
    return;
  }

  // ---------- 8. 10-STYLE SPLIT-SCREEN LISTICLE (Video-71276) ----------
  if (k === "style_listicle") {
    ctx.fillStyle = "#050704"; ctx.fillRect(0, 0, W, H);
    // Drifting starfield bokeh
    for (let stIdx = 0; stIdx < 48; stIdx++) {
      const sx = hash(stIdx*9.7)*W, sy = ((hash(stIdx*17.3)*H + t*14*S) % H);
      ctx.fillStyle = "rgba(255,255,255," + (0.18 + 0.45*Math.sin(t*2 + stIdx)) + ")";
      ctx.beginPath(); ctx.arc(sx, sy, (2 + hash(stIdx*5)*4)*S, 0, Math.PI*2); ctx.fill();
    }

    // Mixed Sans + Coral Italic Serif Top Header
    ctx.save();
    ctx.textAlign = "center";
    ctx.fillStyle = "#ffffff"; ctx.font = "900 " + Math.round(68*S) + "px CFDisplay, sans-serif";
    ctx.fillText(CFG.scenes.length + " Viral", W*0.34, 210*S);
    ctx.fillStyle = ac; ctx.font = "italic 700 " + Math.round(72*S) + "px CFSerif, serif";
    ctx.fillText((CFG.niche_name || "Creator").slice(0, 10), W*0.66, 210*S);
    ctx.fillStyle = "#ffffff"; ctx.font = "900 " + Math.round(70*S) + "px CFDisplay, sans-serif";
    ctx.fillText((CFG.title || "Animation Styles").slice(0, 22), W/2, 294*S);
    ctx.fillStyle = "#b5b8b6"; ctx.font = "500 " + Math.round(34*S) + "px CFBody, sans-serif";
    ctx.fillText("(To Go Viral)", W/2, 356*S);
    ctx.restore();

    // Left Numbered Checklist (1..N) lighting up active row
    ctx.save();
    const listY0 = 510*S, rowGap = Math.min(108*S, (H - 720*S) / Math.max(1, CFG.scenes.length));
    CFG.scenes.forEach((item, ii) => {
      const ry = listY0 + ii * rowGap;
      const active = ii === idx, past = ii < idx;
      ctx.fillStyle = active ? ac : "#9ca3af";
      ctx.font = (active ? "900 " : "600 ") + Math.round(34*S) + "px CFBody, sans-serif";
      ctx.textAlign = "left";
      ctx.fillText((ii + 1) + ")", 62*S, ry);
      if (active || past) {
        ctx.fillStyle = active ? "#ffffff" : "#808481";
        ctx.fillText((item.kicker || item.headline).slice(0, 18), 126*S, ry);
      }
    });
    ctx.restore();

    // Right Vertical 9:16 Rounded Preview Card
    const cx = 480*S, cy = 470*S, cw = 530*S, ch = 960*S;
    ctx.save();
    ctx.fillStyle = "#12151a"; ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 8*S;
    ctx.beginPath(); ctx.roundRect(cx, cy, cw, ch, 28*S); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.roundRect(cx + 4*S, cy + 4*S, cw - 8*S, ch - 8*S, 24*S); ctx.clip();
    if (im) {
      drawCoverImage(im, cx, cy, cw, ch, sp, s.camera_move);
    } else {
      const cardPalette = ["#1a0b2e", "#1f4f38", "#0a0a0a", "#2b241d", "#264653", "#141b38", "#08141a", "#2a1b3d"];
      ctx.fillStyle = cardPalette[idx % cardPalette.length];
      ctx.fillRect(cx, cy, cw, ch);
      ctx.fillStyle = ac + "33";
      ctx.beginPath(); ctx.arc(cx + cw/2, cy + ch*0.42, (160 + 20*Math.sin(t*3))*S, 0, Math.PI*2); ctx.fill();
    }
    const scG = ctx.createLinearGradient(0, cy + ch*0.55, 0, cy + ch);
    scG.addColorStop(0, "rgba(0,0,0,0)"); scG.addColorStop(1, "rgba(5,7,4,0.88)");
    ctx.fillStyle = scG; ctx.fillRect(cx, cy + ch*0.55, cw, ch*0.45);
    ctx.globalAlpha = alpha;
    ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(40*S) + "px " + (isHindi ? "CFHindi" : "CFDisplay") + ", sans-serif";
    ctx.textAlign = "center";
    wrapLines(s.headline, cw - 60*S, ctx.font).slice(0, 3).forEach((ln, li) => ctx.fillText(ln, cx + cw/2, cy + ch - 180*S + li*48*S));
    ctx.restore();

    if (isLast && ctaKw) {
      ctx.save(); ctx.textAlign = "center";
      ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(44*S) + "px CFDisplay, sans-serif";
      ctx.fillText('Comment "' + ctaKw + '" for the Prompts', W/2, H - 150*S);
      ctx.restore();
    }
    return;
  }

  // ---------- 9. CYBER & IT TECH REEL (Inspired by @techsupportwithanish) ----------
  if (k === "cyber_tech") {
    // 1. Cyber Dark Navy Radial Backdrop
    const bgG = ctx.createRadialGradient(W/2, H*0.35, 120*S, W/2, H*0.5, H*0.8);
    bgG.addColorStop(0, "#0b152d");
    bgG.addColorStop(0.65, "#060b17");
    bgG.addColorStop(1, "#03060d");
    ctx.fillStyle = bgG;
    ctx.fillRect(0, 0, W, H);

    // Subtle Cyan Digital Grid Lines & Moving Data Packets
    ctx.save();
    ctx.strokeStyle = "rgba(0, 242, 254, 0.06)";
    ctx.lineWidth = 1.5 * S;
    for (let x = 60*S; x < W; x += 90*S) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 60*S; y < H; y += 90*S) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    
    // Floating packet dots along vertical grid
    for (let pIdx = 0; pIdx < 16; pIdx++) {
      const px = 60*S + (pIdx % 10) * 90*S;
      const py = ((t * (120 + (pIdx % 5)*40) * S + pIdx * 190*S) % H);
      ctx.fillStyle = "rgba(0, 242, 254, 0.35)";
      ctx.beginPath(); ctx.arc(px, py, 3*S, 0, Math.PI*2); ctx.fill();
    }
    ctx.restore();

    ctx.save();
    ctx.globalAlpha = alpha;

    // 2. Top-Left Glowing Brand / Genre Pill
    const rawHandle = CFG.brand_handle ? "@" + String(CFG.brand_handle).replace(/^@/, "") : "";
    const wmText = rawHandle || (s.stamp ? String(s.stamp).slice(0, 18) : "VISUAL BRIEF");
    ctx.save();
    ctx.fillStyle = "rgba(10, 24, 46, 0.85)";
    ctx.strokeStyle = "rgba(0, 242, 254, 0.55)";
    ctx.lineWidth = 1.5 * S;
    ctx.beginPath(); ctx.roundRect(54*S, 68*S, 270*S, 48*S, 24*S); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#00f2fe";
    ctx.font = "700 " + Math.round(22*S) + "px CFBody, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(wmText, 189*S, 100*S);
    ctx.restore();

    // 3. Top-Right Circular Radial Timer Ring
    ctx.save();
    const rx = W - 110*S, ry = 92*S, rRadius = 26*S;
    const timeRemaining = Math.max(0, CFG.total - t);
    const remSec = Math.floor(timeRemaining);
    const timeStr = "⏱ " + (remSec >= 60 ? "1:" + String(remSec % 60).padStart(2, "0") : "0:" + String(remSec).padStart(2, "0"));
    ctx.beginPath(); ctx.arc(rx, ry, rRadius, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(255,255,255,0.14)"; ctx.lineWidth = 4 * S; ctx.stroke();
    ctx.beginPath();
    ctx.arc(rx, ry, rRadius, -Math.PI/2, -Math.PI/2 + (1 - t/CFG.total) * Math.PI * 2);
    ctx.strokeStyle = "#00f2fe"; ctx.lineWidth = 4 * S; ctx.stroke();
    ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(20*S) + "px CFBody, sans-serif";
    ctx.textAlign = "right"; ctx.fillText(timeStr, rx - 38*S, ry + 7*S);
    ctx.restore();

    // 4. Top-Center Category / Step Pill Badge
    const kickerStr = String(s.kicker || "").toLowerCase();
    const badgeColor = idx === 0 ? "#ffc107" : (kickerStr.includes("ping") || kickerStr.includes("alert")) ? "#ff3b56" : isLast ? "#00ff9d" : "#00e5ff";
    const badgeText = (s.kicker || (idx === 0 ? "KEY INSIGHT" : isLast ? "TAKEAWAY" : "BEAT " + (idx + 1))).toUpperCase();
    ctx.save();
    ctx.font = "800 " + Math.round(24*S) + "px CFBody, sans-serif";
    const bTw = ctx.measureText(badgeText).width + 48*S;
    const bBx = (W - bTw) / 2;
    ctx.fillStyle = "rgba(8, 18, 38, 0.9)";
    ctx.strokeStyle = badgeColor; ctx.lineWidth = 2 * S;
    ctx.beginPath(); ctx.roundRect(bBx, 150*S, bTw, 52*S, 26*S); ctx.fill(); ctx.stroke();
    ctx.fillStyle = badgeColor; ctx.textAlign = "center";
    ctx.fillText(badgeText, W/2, 185*S);
    ctx.restore();

    // 5. Main Headline Hook (Bold Geometric White)
    ctx.save();
    ctx.textAlign = "center";
    ctx.fillStyle = "#ffffff";
    const isLongH = (s.headline || "").length > 28;
    ctx.font = "900 " + Math.round((isLongH ? 56 : 68)*S) + "px CFDisplay, sans-serif";
    wrapLines(s.headline, W - 140*S, ctx.font).slice(0, 2).forEach((ln, li) => {
      ctx.fillText(ln, W/2, 265*S + li * (isLongH ? 66 : 78)*S);
    });
    ctx.restore();

    // 6. Center Hero Card (Dynamic Scene-Specific Visual Assets & Diagrams)
    const cardX = 72*S, cardY = 410*S, cardW = W - 144*S, cardH = 880*S;
    ctx.save();
    ctx.fillStyle = "rgba(10, 19, 38, 0.94)";
    ctx.strokeStyle = "rgba(0, 242, 254, 0.35)";
    ctx.lineWidth = 2.5 * S;
    ctx.beginPath(); ctx.roundRect(cardX, cardY, cardW, cardH, 28*S); ctx.fill(); ctx.stroke();

    const hLower = (s.headline || "").toLowerCase();
    const bLower = (s.body || "").toLowerCase();
    const kLower = (s.kicker || "").toLowerCase();
    const sayLower = (s.say || "").toLowerCase();
    const fullText = ((CFG.title || "") + " " + hLower + " " + bLower + " " + kLower + " " + sayLower).toLowerCase();
    const isBurp = fullText.includes("burp suite") || fullText.includes("burp proxy");
    const isCisco = fullText.includes("cisco") || fullText.includes("packet tracer") || fullText.includes("packet-tracer");

    if (im) {
      ctx.save();
      ctx.beginPath(); ctx.roundRect(cardX + 8*S, cardY + 8*S, cardW - 16*S, cardH - 16*S, 22*S); ctx.clip();
      drawCoverImage(im, cardX + 8*S, cardY + 8*S, cardW - 16*S, cardH - 16*S, sp, s.camera_move);
      ctx.restore();
    } else if (isBurp) {
      // =========================================================================
      // DYNAMIC BURP SUITE ASSETS (10 Distinct Cards for Each Step & Topic)
      // =========================================================================
      if (idx === 0 || fullText.includes("architecture") || fullText.includes("mitm") || fullText.includes("seekho 45")) {
        // SCENE 0: Man-in-the-Middle Architecture Flow
        ctx.fillStyle = "rgba(255, 102, 0, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#ff6600"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("🟠 MITM PROXY ARCHITECTURE — TRAFFIC FLOW", cardX + 28*S, cardY + 41*S);

        const cyNode = cardY + 320*S;
        const bX = cardX + 130*S, pX = cardX + cardW/2, sX = cardX + cardW - 130*S;

        // Connecting Data Path
        ctx.strokeStyle = "rgba(0, 242, 254, 0.4)"; ctx.lineWidth = 4*S;
        ctx.beginPath(); ctx.moveTo(bX, cyNode); ctx.lineTo(pX, cyNode); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(pX, cyNode); ctx.lineTo(sX, cyNode); ctx.stroke();

        // Moving animated packet pausing in Burp
        const flowT = (t * 1.3) % 2.6;
        let pktX = bX, pktColor = "#00f2fe";
        if (flowT < 1.0) {
          pktX = bX + (pX - bX) * flowT;
        } else if (flowT < 1.8) {
          pktX = pX;
          pktColor = "#ffc700";
        } else {
          const p2 = (flowT - 1.8) / 0.8;
          pktX = pX + (sX - pX) * p2;
        }
        ctx.fillStyle = pktColor; ctx.beginPath(); ctx.arc(pktX, cyNode, 12*S, 0, Math.PI*2); ctx.fill();
        ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 3*S; ctx.stroke();

        // Node 1: Browser (Client)
        ctx.fillStyle = "#0a192f"; ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2.5*S;
        ctx.beginPath(); ctx.roundRect(bX - 100*S, cyNode - 110*S, 200*S, 220*S, 18*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#38bdf8"; ctx.font = "800 " + Math.round(36*S) + "px CFBody, sans-serif";
        ctx.textAlign = "center"; ctx.fillText("🌐", bX, cyNode - 45*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("Browser", bX, cyNode - 10*S);
        ctx.fillStyle = "#94a3b8"; ctx.font = "600 " + Math.round(16*S) + "px CFBody, monospace";
        ctx.fillText("Port 54321", bX, cyNode + 20*S);
        ctx.fillStyle = "#00ff9d"; ctx.font = "700 " + Math.round(15*S) + "px CFBody, sans-serif";
        ctx.fillText("Tunnel Active", bX, cyNode + 65*S);

        // Node 2: Burp Suite Proxy (Center)
        ctx.fillStyle = "#1e1305"; ctx.strokeStyle = "#ff6600"; ctx.lineWidth = 3.5*S;
        ctx.beginPath(); ctx.roundRect(pX - 115*S, cyNode - 130*S, 230*S, 260*S, 20*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ff6600"; ctx.font = "800 " + Math.round(40*S) + "px CFBody, sans-serif";
        ctx.fillText("🛡️", pX, cyNode - 60*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("Burp Proxy", pX, cyNode - 20*S);
        ctx.fillStyle = "#ffc700"; ctx.font = "700 " + Math.round(18*S) + "px CFBody, monospace";
        ctx.fillText(":8080", pX, cyNode + 12*S);
        ctx.fillStyle = "#ff6600"; ctx.font = "700 " + Math.round(15*S) + "px CFBody, sans-serif";
        ctx.fillText("TRAPS PACKET", pX, cyNode + 55*S);
        ctx.fillStyle = "rgba(255,102,0,0.3)"; ctx.beginPath(); ctx.arc(pX, cyNode, 35*S + Math.sin(t*4)*5*S, 0, Math.PI*2); ctx.stroke();

        // Node 3: Target Server (Right)
        ctx.fillStyle = "#0a192f"; ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2.5*S;
        ctx.beginPath(); ctx.roundRect(sX - 100*S, cyNode - 110*S, 200*S, 220*S, 18*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#38bdf8"; ctx.font = "800 " + Math.round(36*S) + "px CFBody, sans-serif";
        ctx.fillText("☁️", sX, cyNode - 45*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("Web Server", sX, cyNode - 10*S);
        ctx.fillStyle = "#94a3b8"; ctx.font = "600 " + Math.round(16*S) + "px CFBody, monospace";
        ctx.fillText("Port 443 SSL", sX, cyNode + 20*S);
        ctx.fillStyle = "#38bdf8"; ctx.font = "700 " + Math.round(15*S) + "px CFBody, sans-serif";
        ctx.fillText("Target Host", sX, cyNode + 65*S);

        // Lower Dossier Box
        ctx.fillStyle = "rgba(0, 242, 254, 0.12)"; ctx.strokeStyle = "#00f2fe"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cardY + 520*S, cardW - 56*S, 300*S, 16*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#00f2fe"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("⚡ TRAFFIC INTERCEPTION POINT: 127.0.0.1:8080", cardX + 54*S, cardY + 575*S);
        ctx.fillStyle = "#e2e8f0"; ctx.font = "500 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("• All browser HTTP & HTTPS requests route into Burp Proxy", cardX + 54*S, cardY + 625*S);
        ctx.fillText("• Packets pause before reaching the server for inspection", cardX + 54*S, cardY + 675*S);
        ctx.fillStyle = "#00ff9d"; ctx.font = "700 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("✓ Full plaintext decrypt & tampering capability enabled", cardX + 54*S, cardY + 740*S);
      } else if (idx === 1 || fullText.includes("proxy tab") || fullText.includes("step 1")) {
        // SCENE 1: Burp Suite Proxy Settings & Listeners Card
        ctx.fillStyle = "rgba(255, 102, 0, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#ff6600"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("⚙️ BURP SUITE — PROXY LISTENERS & SETTINGS", cardX + 28*S, cardY + 41*S);

        // Top Tab Bar
        ctx.fillStyle = "#070e1c"; ctx.fillRect(cardX + 16*S, cardY + 74*S, cardW - 32*S, 52*S);
        ["Dashboard", "Target", "Proxy [Active]", "Intruder", "Repeater"].forEach((tab, ti) => {
          const tx = cardX + 28*S + ti * 170*S;
          ctx.fillStyle = ti === 2 ? "#ff6600" : "rgba(255,255,255,0.4)";
          ctx.font = (ti === 2 ? "800 " : "500 ") + Math.round(18*S) + "px CFBody, sans-serif";
          ctx.fillText(tab, tx, cardY + 106*S);
        });

        // Subtabs
        ctx.fillStyle = "rgba(0, 242, 254, 0.08)"; ctx.fillRect(cardX + 16*S, cardY + 130*S, cardW - 32*S, 44*S);
        ["Intercept", "HTTP history", "WebSockets history", "Proxy settings [●]"].forEach((sub, si) => {
          const sx = cardX + 28*S + si * 210*S;
          ctx.fillStyle = si === 3 ? "#00f2fe" : "rgba(255,255,255,0.5)";
          ctx.font = (si === 3 ? "700 " : "500 ") + Math.round(16*S) + "px CFBody, sans-serif";
          ctx.fillText(sub, sx, cardY + 158*S);
        });

        // Proxy Listeners Table Box
        ctx.fillStyle = "#050a14"; ctx.strokeStyle = "rgba(0, 242, 254, 0.3)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 16*S, cardY + 185*S, cardW - 32*S, 400*S, 14*S); ctx.fill(); ctx.stroke();

        ctx.fillStyle = "rgba(255,255,255,0.06)"; ctx.fillRect(cardX + 16*S, cardY + 185*S, cardW - 32*S, 50*S);
        ctx.fillStyle = "#94a3b8"; ctx.font = "700 " + Math.round(17*S) + "px CFBody, sans-serif";
        ctx.fillText("RUNNING", cardX + 40*S, cardY + 216*S);
        ctx.fillText("INTERFACE", cardX + 180*S, cardY + 216*S);
        ctx.fillText("PROTOCOL", cardX + 420*S, cardY + 216*S);
        ctx.fillText("CERTIFICATE", cardX + 640*S, cardY + 216*S);

        // Row 1: Active Listener
        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("✔ YES", cardX + 40*S, cardY + 275*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(20*S) + "px CFBody, monospace";
        ctx.fillText("127.0.0.1:8080", cardX + 180*S, cardY + 275*S);
        ctx.fillStyle = "#38bdf8"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("HTTP / HTTPS", cardX + 420*S, cardY + 275*S);
        ctx.fillStyle = "#ffc700"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("PortSwigger CA", cardX + 640*S, cardY + 275*S);

        ctx.strokeStyle = "rgba(255,255,255,0.1)"; ctx.lineWidth = 1*S;
        ctx.beginPath(); ctx.moveTo(cardX + 30*S, cardY + 315*S); ctx.lineTo(cardX + cardW - 30*S, cardY + 315*S); ctx.stroke();

        ctx.fillStyle = "#94a3b8"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("Browser Extension: FoxyProxy Standard", cardX + 40*S, cardY + 365*S);
        ctx.fillStyle = "#00ff9d"; ctx.font = "700 " + Math.round(19*S) + "px CFBody, sans-serif";
        ctx.fillText("● Connected to Burp Proxy (127.0.0.1:8080)", cardX + 40*S, cardY + 405*S);

        ctx.fillStyle = "#94a3b8"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("PortSwigger Root Certificate Authority:", cardX + 40*S, cardY + 460*S);
        ctx.fillStyle = "#00f2fe"; ctx.font = "700 " + Math.round(19*S) + "px CFBody, sans-serif";
        ctx.fillText("✓ Installed in Windows Certificate Store (Trusted Root)", cardX + 40*S, cardY + 500*S);

        // Bottom Status Banner
        ctx.fillStyle = "rgba(0, 255, 157, 0.12)"; ctx.strokeStyle = "#00ff9d"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cardY + 610*S, cardW - 56*S, 210*S, 16*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("🟢 PROXY LISTENER READY & RUNNING", cardX + 54*S, cardY + 665*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("All web traffic from your browser will flow through port 8080.", cardX + 54*S, cardY + 715*S);
        ctx.fillText("Next step: Turn Intercept ON to catch the first HTTP packet!", cardX + 54*S, cardY + 760*S);
      } else if (idx === 2 || fullText.includes("intercept on")) {
        // SCENE 2: Intercept ON Glowing Mechanical Toggle & Traffic Gate
        ctx.fillStyle = "rgba(255, 102, 0, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#ff6600"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("⚡ BURP PROXY — INTERCEPT CONTROLLER", cardX + 28*S, cardY + 41*S);

        const togX = cardX + 40*S, togY = cardY + 95*S, togW = cardW - 80*S, togH = 140*S;
        ctx.fillStyle = "#041d11"; ctx.strokeStyle = "#00ff9d"; ctx.lineWidth = 3.5*S;
        ctx.beginPath(); ctx.roundRect(togX, togY, togW, togH, 24*S); ctx.fill(); ctx.stroke();

        ctx.strokeStyle = "rgba(0, 255, 157, " + (0.35 + Math.sin(t*5)*0.2) + ")"; ctx.lineWidth = 6*S;
        ctx.beginPath(); ctx.roundRect(togX - 4*S, togY - 4*S, togW + 8*S, togH + 8*S, 28*S); ctx.stroke();

        ctx.fillStyle = "#00ff9d"; ctx.beginPath(); ctx.arc(togX + 60*S, togY + togH/2, 22*S, 0, Math.PI*2); ctx.fill();
        ctx.fillStyle = "#ffffff"; ctx.beginPath(); ctx.arc(togX + 60*S, togY + togH/2, 10*S, 0, Math.PI*2); ctx.fill();

        ctx.fillStyle = "#00ff9d"; ctx.font = "900 " + Math.round(44*S) + "px CFDisplay, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("INTERCEPT IS ON", togX + 110*S, togY + togH/2 + 15*S);

        const btnY = cardY + 265*S;
        ctx.fillStyle = "rgba(255,255,255,0.08)"; ctx.strokeStyle = "rgba(255,255,255,0.25)"; ctx.lineWidth = 2*S;
        ctx.beginPath(); ctx.roundRect(cardX + 40*S, btnY, 260*S, 64*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "center"; ctx.fillText("Forward ➔", cardX + 170*S, btnY + 41*S);

        ctx.beginPath(); ctx.roundRect(cardX + 330*S, btnY, 220*S, 64*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ef4444"; ctx.fillText("Drop ✖", cardX + 440*S, btnY + 41*S);

        ctx.beginPath(); ctx.roundRect(cardX + 580*S, btnY, 280*S, 64*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#38bdf8"; ctx.fillText("Action Menu ▼", cardX + 720*S, btnY + 41*S);

        // Traffic Gate
        const gateY = cardY + 370*S;
        ctx.fillStyle = "#050c18"; ctx.strokeStyle = "rgba(0, 242, 254, 0.3)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 40*S, gateY, cardW - 80*S, 230*S, 16*S); ctx.fill(); ctx.stroke();

        ctx.fillStyle = "#38bdf8"; ctx.font = "700 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("TRAFFIC GATE STATUS: ARMED & INTERCEPTING", cardX + 64*S, gateY + 45*S);

        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, monospace";
        ctx.fillText("Browser Request  [═══════▶]  ⏸ [INTERCEPT GATE: FREEZE]", cardX + 64*S, gateY + 110*S);
        ctx.fillText("Target Server    [─────────]  (Waiting for user forward)", cardX + 64*S, gateY + 160*S);

        const scanX = cardX + 64*S + ((t * 220*S) % (cardW - 200*S));
        ctx.fillStyle = "#00ff9d"; ctx.fillRect(scanX, gateY + 80*S, 4*S, 100*S);

        // Alert
        ctx.fillStyle = "rgba(0, 242, 254, 0.12)"; ctx.strokeStyle = "#00f2fe"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 40*S, cardY + 630*S, cardW - 80*S, 190*S, 16*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#00f2fe"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("⚡ NEXT PACKET WILL FREEZE IMMEDIATELY", cardX + 64*S, cardY + 685*S);
        ctx.fillStyle = "#e2e8f0"; ctx.font = "500 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("The moment you click any link in the browser, the request will be", cardX + 64*S, cardY + 730*S);
        ctx.fillText("held here in Burp for inspection and modification.", cardX + 64*S, cardY + 765*S);
      } else if (idx === 3 || fullText.includes("request capture") || fullText.includes("captured")) {
        // SCENE 3: Intercepted Raw HTTP Request Inspector
        ctx.fillStyle = "rgba(255, 102, 0, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#ff6600"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("🟠 BURP PROXY — INTERCEPTED REQUEST #105", cardX + 28*S, cardY + 41*S);

        ctx.fillStyle = "rgba(255,255,255,0.08)"; ctx.strokeStyle = "rgba(255,255,255,0.2)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cardY + 80*S, 160*S, 48*S, 10*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.textAlign = "center"; ctx.fillText("Forward", cardX + 108*S, cardY + 110*S);

        ctx.beginPath(); ctx.roundRect(cardX + 205*S, cardY + 80*S, 140*S, 48*S, 10*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ef4444"; ctx.fillText("Drop", cardX + 275*S, cardY + 110*S);

        ctx.beginPath(); ctx.roundRect(cardX + 360*S, cardY + 80*S, 180*S, 48*S, 10*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#38bdf8"; ctx.fillText("Action ▼", cardX + 450*S, cardY + 110*S);

        // Monospace Raw HTTP Request Inspection Box
        ctx.fillStyle = "#050a14"; ctx.strokeStyle = "rgba(0, 242, 254, 0.3)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 16*S, cardY + 144*S, cardW - 32*S, 500*S, 14*S); ctx.fill(); ctx.stroke();

        ctx.textAlign = "left";
        ctx.fillStyle = "#38bdf8"; ctx.font = "700 " + Math.round(22*S) + "px CFBody, monospace";
        ctx.fillText("GET /api/user/profile?id=105 HTTP/1.1", cardX + 36*S, cardY + 195*S);

        // Highlight target parameter box
        ctx.strokeStyle = "#ffc700"; ctx.lineWidth = 2*S;
        ctx.strokeRect(cardX + 265*S, cardY + 172*S, 100*S, 32*S);

        ctx.fillStyle = "#94a3b8"; ctx.font = "500 " + Math.round(18*S) + "px CFBody, monospace";
        ctx.fillText("Host: secure-banking-portal.com", cardX + 36*S, cardY + 240*S);
        ctx.fillText("User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)", cardX + 36*S, cardY + 280*S);
        ctx.fillText("Accept: application/json, text/plain, */*", cardX + 36*S, cardY + 320*S);
        ctx.fillText("Accept-Language: en-US,en;q=0.9", cardX + 36*S, cardY + 360*S);
        ctx.fillStyle = "#ffc700";
        ctx.fillText("Authorization: Bearer eyJhbGciOiJIUzI1NiIsIn...", cardX + 36*S, cardY + 410*S);
        ctx.fillStyle = "#94a3b8";
        ctx.fillText("Cookie: session_id=98fbc401ea90884d; tracking=on", cardX + 36*S, cardY + 450*S);
        ctx.fillText("Connection: keep-alive", cardX + 36*S, cardY + 490*S);
        ctx.fillText("Sec-Fetch-Mode: cors", cardX + 36*S, cardY + 530*S);

        // Lower Callout Box: Request Paused
        ctx.fillStyle = "rgba(0, 242, 254, 0.12)"; ctx.strokeStyle = "#00f2fe"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cardY + 670*S, cardW - 56*S, 150*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#00f2fe"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("⚡ TARGET PARAMETER DETECTED: id=105", cardX + 54*S, cardY + 720*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(19*S) + "px CFBody, sans-serif";
        ctx.fillText("Request is paused in transit. Next: Send to Repeater for tampering!", cardX + 54*S, cardY + 765*S);
      } else if (idx === 4 || fullText.includes("repeater tab mein") || fullText.includes("ctrl+r")) {
        // SCENE 4: Burp Suite Context Action Menu "Send to Repeater"
        ctx.fillStyle = "rgba(255, 102, 0, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#ff6600"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("📋 BURP SUITE — CONTEXT ACTION MENU", cardX + 28*S, cardY + 41*S);

        ctx.fillStyle = "#050c18"; ctx.fillRect(cardX + 16*S, cardY + 76*S, cardW - 32*S, 380*S);
        ctx.fillStyle = "rgba(56, 189, 248, 0.35)"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, monospace";
        ctx.fillText("GET /api/user/profile?id=105 HTTP/1.1", cardX + 36*S, cardY + 115*S);
        ctx.fillText("Host: secure-banking-portal.com", cardX + 36*S, cardY + 145*S);
        ctx.fillText("Authorization: Bearer eyJhbGciOiJIUzI1Ni...", cardX + 36*S, cardY + 175*S);

        const mX = cardX + 80*S, mY = cardY + 180*S, mW = cardW - 160*S, mH = 430*S;
        ctx.fillStyle = "#0c1527"; ctx.strokeStyle = "rgba(0, 242, 254, 0.5)"; ctx.lineWidth = 2.5*S;
        ctx.beginPath(); ctx.roundRect(mX, mY, mW, mH, 16*S); ctx.fill(); ctx.stroke();

        const menuItems = [
          { label: "Send to Repeater", shortcut: "Ctrl+R", active: true },
          { label: "Send to Intruder", shortcut: "Ctrl+I", active: false },
          { label: "Send to Comparer", shortcut: "Ctrl+C", active: false },
          { label: "Send to Decoder", shortcut: "Ctrl+D", active: false },
          { label: "Show response in browser", shortcut: "", active: false },
          { label: "Copy as curl command", shortcut: "", active: false }
        ];

        menuItems.forEach((item, mi) => {
          const iy = mY + 20*S + mi * 66*S;
          if (item.active) {
            ctx.fillStyle = "rgba(255, 102, 0, 0.25)"; ctx.strokeStyle = "#ff6600"; ctx.lineWidth = 2*S;
            ctx.beginPath(); ctx.roundRect(mX + 10*S, iy - 6*S, mW - 20*S, 56*S, 10*S); ctx.fill(); ctx.stroke();
            ctx.fillStyle = "#ff6600"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
            ctx.fillText("👉 " + item.label, mX + 25*S, iy + 30*S);
            ctx.fillStyle = "#ffc700"; ctx.font = "800 " + Math.round(20*S) + "px CFBody, monospace";
            ctx.textAlign = "right"; ctx.fillText(item.shortcut, mX + mW - 25*S, iy + 30*S);
            ctx.textAlign = "left";
          } else {
            ctx.fillStyle = "rgba(255,255,255,0.7)"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
            ctx.fillText("   " + item.label, mX + 25*S, iy + 30*S);
            if (item.shortcut) {
              ctx.fillStyle = "rgba(255,255,255,0.4)"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, monospace";
              ctx.textAlign = "right"; ctx.fillText(item.shortcut, mX + mW - 25*S, iy + 30*S);
              ctx.textAlign = "left";
            }
          }
        });

        // Bottom Banner
        ctx.fillStyle = "rgba(255, 102, 0, 0.14)"; ctx.strokeStyle = "#ff6600"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cardY + 640*S, cardW - 56*S, 180*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ff6600"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("⚡ DISPATCHING TO REPEATER ENGINE (CTRL+R)", cardX + 54*S, cardY + 695*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("Repeater allows you to replay the request endlessly without", cardX + 54*S, cardY + 740*S);
        ctx.fillText("triggering browser redirects or reloads.", cardX + 54*S, cardY + 780*S);
      } else if (idx === 5 || fullText.includes("payload badlo") || fullText.includes("tamper")) {
        // SCENE 5: Burp Suite Repeater Parameter Tampering Card
        ctx.fillStyle = "rgba(255, 102, 0, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#ff6600"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("⚡ BURP REPEATER — PARAMETER TAMPERING", cardX + 28*S, cardY + 41*S);

        ctx.fillStyle = "#070e1c"; ctx.fillRect(cardX + 16*S, cardY + 74*S, cardW - 32*S, 58*S);
        ctx.fillStyle = "#ff6600"; ctx.font = "700 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("Repeater [Request #1 ●]", cardX + 36*S, cardY + 110*S);

        ctx.fillStyle = "#ff6600"; ctx.beginPath(); ctx.roundRect(cardX + cardW - 190*S, cardY + 80*S, 160*S, 46*S, 10*S); ctx.fill();
        ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(19*S) + "px CFBody, sans-serif";
        ctx.textAlign = "center"; ctx.fillText("🚀 Send ➔", cardX + cardW - 110*S, cardY + 110*S);
        ctx.textAlign = "left";

        const cmpY = cardY + 145*S;
        ctx.fillStyle = "rgba(255,255,255,0.04)"; ctx.strokeStyle = "rgba(255,255,255,0.15)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cmpY, cardW - 56*S, 140*S, 12*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#94a3b8"; ctx.font = "700 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("ORIGINAL REQUEST (Standard User ID):", cardX + 48*S, cmpY + 36*S);
        ctx.fillStyle = "#38bdf8"; ctx.font = "600 " + Math.round(21*S) + "px CFBody, monospace";
        ctx.fillText("GET /api/user/profile?id=105 HTTP/1.1", cardX + 48*S, cmpY + 80*S);
        ctx.fillStyle = "#64748b"; ctx.font = "500 " + Math.round(16*S) + "px CFBody, monospace";
        ctx.fillText("Host: secure-banking-portal.com", cardX + 48*S, cmpY + 115*S);

        const modY = cmpY + 160*S;
        ctx.fillStyle = "rgba(255, 102, 0, 0.08)"; ctx.strokeStyle = "#ff6600"; ctx.lineWidth = 2.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, modY, cardW - 56*S, 230*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ff6600"; ctx.font = "800 " + Math.round(19*S) + "px CFBody, sans-serif";
        ctx.fillText("MODIFIED PAYLOAD (SQL Injection / Auth Bypass):", cardX + 48*S, modY + 38*S);

        ctx.fillStyle = "#f8fafc"; ctx.font = "700 " + Math.round(21*S) + "px CFBody, monospace";
        ctx.fillText("GET /api/user/profile?id=", cardX + 48*S, modY + 86*S);
        const preW = ctx.measureText("GET /api/user/profile?id=").width;

        ctx.fillStyle = "#ffc700";
        const payloadStr = "105' OR '1'='1'--";
        ctx.fillText(payloadStr, cardX + 48*S + preW, modY + 86*S);
        const payW = ctx.measureText(payloadStr).width;

        if (Math.floor(t * 3) % 2 === 0) {
          ctx.fillStyle = "#00ff9d";
          ctx.fillRect(cardX + 50*S + preW + payW, modY + 64*S, 3*S, 26*S);
        }

        ctx.fillStyle = "#94a3b8"; ctx.font = "500 " + Math.round(17*S) + "px CFBody, monospace";
        ctx.fillText("HTTP/1.1", cardX + 48*S, modY + 125*S);
        ctx.fillText("Authorization: Bearer eyJhbGciOiJIUzI1Ni...", cardX + 48*S, modY + 160*S);
        ctx.fillText("X-Fuzz-Vector: SQLi_Auth_Bypass", cardX + 48*S, modY + 195*S);

        ctx.fillStyle = "rgba(255, 59, 86, 0.14)"; ctx.strokeStyle = "#ff3b56"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cardY + 590*S, cardW - 56*S, 230*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ff3b56"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("⚠️ INJECTING SQL AUTHENTICATION BYPASS", cardX + 54*S, cardY + 645*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("Payload ' OR '1'='1'-- forces SQL condition to always true,", cardX + 54*S, cardY + 695*S);
        ctx.fillText("bypassing user authentication and accessing all accounts.", cardX + 54*S, cardY + 735*S);
      } else if (idx === 6 || fullText.includes("200 ok") || fullText.includes("response pakdo")) {
        // SCENE 6: Server Response 200 OK & Leaked JSON Data
        ctx.fillStyle = "rgba(0, 255, 157, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("🌐 BURP REPEATER — SERVER RESPONSE [HTTP 200 OK]", cardX + 28*S, cardY + 41*S);

        ctx.fillStyle = "#050d18"; ctx.strokeStyle = "rgba(0, 255, 157, 0.35)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 16*S, cardY + 80*S, cardW - 32*S, 500*S, 14*S); ctx.fill(); ctx.stroke();

        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(24*S) + "px CFBody, monospace";
        ctx.fillText("HTTP/1.1 200 OK", cardX + 36*S, cardY + 130*S);

        ctx.fillStyle = "#94a3b8"; ctx.font = "500 " + Math.round(18*S) + "px CFBody, monospace";
        ctx.fillText("Server: NGINX / 1.25.1", cardX + 36*S, cardY + 168*S);
        ctx.fillText("Content-Type: application/json; charset=utf-8", cardX + 36*S, cardY + 202*S);
        ctx.fillText("Content-Length: 412", cardX + 36*S, cardY + 236*S);

        ctx.strokeStyle = "rgba(255,255,255,0.12)"; ctx.lineWidth = 1*S;
        ctx.beginPath(); ctx.moveTo(cardX + 30*S, cardY + 265*S); ctx.lineTo(cardX + cardW - 30*S, cardY + 265*S); ctx.stroke();

        ctx.fillStyle = "#f8fafc"; ctx.font = "600 " + Math.round(19*S) + "px CFBody, monospace";
        ctx.fillText("{", cardX + 36*S, cardY + 305*S);
        ctx.fillText("  status: 200 OK,", cardX + 36*S, cardY + 340*S);
        ctx.fillText("  authenticated: true,", cardX + 36*S, cardY + 375*S);
        ctx.fillStyle = "#ffc700";
        ctx.fillText("  username: administrator,", cardX + 36*S, cardY + 410*S);
        ctx.fillText("  role: SUPERUSER_ROOT,", cardX + 36*S, cardY + 445*S);
        ctx.fillText("  account_balance: $1,450,000.00,", cardX + 36*S, cardY + 480*S);
        ctx.fillStyle = "#f8fafc";
        ctx.fillText("  session: admin_bearer_token_9921", cardX + 36*S, cardY + 515*S);
        ctx.fillText("}", cardX + 36*S, cardY + 550*S);

        ctx.fillStyle = "rgba(0, 255, 157, 0.12)"; ctx.strokeStyle = "#00ff9d"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cardY + 610*S, cardW - 56*S, 210*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("🔥 SUCCESS: SERVER RESPONSE 200 OK VERIFIED", cardX + 54*S, cardY + 665*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("The target server executed our tampered payload and returned", cardX + 54*S, cardY + 715*S);
        ctx.fillText("full administrative superuser data without a password!", cardX + 54*S, cardY + 755*S);
      } else if (idx === 7 || fullText.includes("vulnerability confirm")) {
        // SCENE 7: Critical Security Finding Report & Bug Bounty
        ctx.fillStyle = "rgba(255, 59, 86, 0.16)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#ff3b56"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("🚨 SECURITY FINDING DOSSIER — VULNERABILITY CONFIRMED", cardX + 28*S, cardY + 41*S);

        const cvssY = cardY + 85*S;
        ctx.fillStyle = "#2a0810"; ctx.strokeStyle = "#ff3b56"; ctx.lineWidth = 3*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cvssY, cardW - 56*S, 120*S, 16*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ff3b56"; ctx.font = "900 " + Math.round(38*S) + "px CFDisplay, sans-serif";
        ctx.fillText("CRITICAL • CVSS 9.8 / 10.0", cardX + 54*S, cvssY + 65*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("Authentication Bypass & Broken Object Level Authorization", cardX + 54*S, cvssY + 100*S);

        const dosY = cvssY + 145*S;
        ctx.fillStyle = "#050b16"; ctx.strokeStyle = "rgba(255, 59, 86, 0.3)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, dosY, cardW - 56*S, 330*S, 14*S); ctx.fill(); ctx.stroke();

        ctx.fillStyle = "#94a3b8"; ctx.font = "700 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("VULNERABILITY TYPE:", cardX + 50*S, dosY + 45*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("CWE-89: SQL Injection / CWE-639: IDOR", cardX + 50*S, dosY + 80*S);

        ctx.fillStyle = "#94a3b8"; ctx.font = "700 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("AFFECTED ENDPOINT:", cardX + 50*S, dosY + 130*S);
        ctx.fillStyle = "#38bdf8"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, monospace";
        ctx.fillText("GET /api/user/profile?id=...", cardX + 50*S, dosY + 165*S);

        ctx.fillStyle = "#94a3b8"; ctx.font = "700 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("IMPACT:", cardX + 50*S, dosY + 215*S);
        ctx.fillStyle = "#ff3b56"; ctx.font = "700 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("Complete Administrative Takeover & Database Exfiltration", cardX + 50*S, dosY + 250*S);

        ctx.fillStyle = "#00ff9d"; ctx.font = "700 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("STATUS: VERIFIED & 100% REPRODUCIBLE", cardX + 50*S, dosY + 295*S);

        ctx.fillStyle = "rgba(255, 199, 0, 0.14)"; ctx.strokeStyle = "#ffc700"; ctx.lineWidth = 2*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cardY + 590*S, cardW - 56*S, 230*S, 16*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ffc700"; ctx.font = "800 " + Math.round(24*S) + "px CFBody, sans-serif";
        ctx.fillText("🏆 BUG BOUNTY STATUS: $2,500 AWARDED", cardX + 54*S, cardY + 645*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("Finding verified by security triage team.", cardX + 54*S, cardY + 695*S);
        ctx.fillText("Classified as Priority 1 (P1) High-Impact Vulnerability.", cardX + 54*S, cardY + 735*S);
      } else if (idx === 8 || fullText.includes("master") || fullText.includes("learn more")) {
        // SCENE 8: Defensive Remediation — Vulnerable vs Secure Code
        ctx.fillStyle = "rgba(0, 242, 254, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#00f2fe"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("🛡️ DEFENSIVE REMEDIATION — HOW TO FIX", cardX + 28*S, cardY + 41*S);

        const b1Y = cardY + 90*S;
        ctx.fillStyle = "rgba(255, 59, 86, 0.08)"; ctx.strokeStyle = "#ff3b56"; ctx.lineWidth = 2*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, b1Y, cardW - 56*S, 190*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ff3b56"; ctx.font = "800 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("❌ VULNERABLE CODE (Dynamic SQL Concatenation):", cardX + 48*S, b1Y + 40*S);
        ctx.fillStyle = "#f8fafc"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, monospace";
        ctx.fillText("query = SELECT * FROM users WHERE id = 105", cardX + 48*S, b1Y + 90*S);
        ctx.fillStyle = "#ef4444"; ctx.font = "500 " + Math.round(16*S) + "px CFBody, sans-serif";
        ctx.fillText("Danger: Raw user input executes directly as SQL commands!", cardX + 48*S, b1Y + 140*S);

        const b2Y = b1Y + 220*S;
        ctx.fillStyle = "rgba(0, 255, 157, 0.08)"; ctx.strokeStyle = "#00ff9d"; ctx.lineWidth = 2*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, b2Y, cardW - 56*S, 200*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("✅ SECURE CODE (Parameterized Prepared Statement):", cardX + 48*S, b2Y + 40*S);
        ctx.fillStyle = "#f8fafc"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, monospace";
        ctx.fillText("stmt = db.prepare(SELECT * FROM users WHERE id = ?)", cardX + 48*S, b2Y + 86*S);
        ctx.fillText("stmt.execute([user_id])", cardX + 48*S, b2Y + 125*S);
        ctx.fillStyle = "#00ff9d"; ctx.font = "500 " + Math.round(16*S) + "px CFBody, sans-serif";
        ctx.fillText("Protection: Input is strictly treated as data, never code!", cardX + 48*S, b2Y + 168*S);

        ctx.fillStyle = "rgba(0, 242, 254, 0.12)"; ctx.strokeStyle = "#00f2fe"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cardY + 550*S, cardW - 56*S, 270*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#00f2fe"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("🔒 2 GOLDEN SECURITY RULES TO REMEMBER:", cardX + 54*S, cardY + 605*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("1. Always use Prepared Statements or an ORM for queries", cardX + 54*S, cardY + 660*S);
        ctx.fillText("2. Verify session ownership before returning private data", cardX + 54*S, cardY + 715*S);
        ctx.fillStyle = "#ffc700"; ctx.font = "700 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("✓ Defense in depth protects web applications from takeover", cardX + 54*S, cardY + 770*S);
      } else {
        // SCENE 9 / OUTRO: Burp Suite Lab Complete Checklist & Follow CTA
        ctx.fillStyle = "rgba(0, 255, 157, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("✅ LAB COMPLETED — 4 STEPS MASTERED", cardX + 28*S, cardY + 41*S);

        const chkY = cardY + 85*S;
        ctx.fillStyle = "#050d1a"; ctx.strokeStyle = "rgba(0, 242, 254, 0.35)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, chkY, cardW - 56*S, 390*S, 16*S); ctx.fill(); ctx.stroke();

        const checks = [
          "1. Proxy Tab: Configured Listener on 127.0.0.1:8080",
          "2. Intercept ON: Caught live browser HTTP request",
          "3. Repeater Tab: Tampered ID parameter with SQL payload",
          "4. Server Response: Received 200 OK & confirmed exploit"
        ];

        checks.forEach((chk, ci) => {
          const cy = chkY + 35*S + ci * 85*S;
          ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(26*S) + "px CFBody, sans-serif";
          ctx.fillText("✔", cardX + 50*S, cy + 22*S);
          ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(21*S) + "px CFBody, sans-serif";
          ctx.fillText(chk, cardX + 90*S, cy + 22*S);
        });

        const ctaY = cardY + 510*S;
        ctx.fillStyle = "rgba(255, 102, 0, 0.16)"; ctx.strokeStyle = "#ff6600"; ctx.lineWidth = 2.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, ctaY, cardW - 56*S, 310*S, 18*S); ctx.fill(); ctx.stroke();

        const ctaKw = String(s.cta_keyword || CFG.cta_keyword || "").trim();
        const ctaHeading = ctaKw
          ? ("COMMENT '" + ctaKw.toUpperCase() + "' FOR FULL GUIDE!")
          : (s.headline ? String(s.headline).slice(0, 42) : "FOLLOW FOR MORE!");
        const ctaSub = s.body
          ? String(s.body).slice(0, 56)
          : "Save this breakdown for later.";
        const ctaBrand = String(CFG.brand_handle || s.kicker || CFG.niche_name || "ClipForge Studio").slice(0, 42);
        ctx.fillStyle = PAL.accent; ctx.font = "900 " + Math.round(26*S) + "px CFDisplay, sans-serif";
        ctx.fillText(ctaHeading, cardX + 54*S, ctaY + 60*S);

        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(21*S) + "px CFBody, sans-serif";
        ctx.fillText(ctaSub, cardX + 54*S, ctaY + 120*S);

        ctx.fillStyle = "#00f2fe"; ctx.font = "800 " + Math.round(24*S) + "px CFBody, sans-serif";
        ctx.fillText(ctaBrand, cardX + 54*S, ctaY + 190*S);

        ctx.fillStyle = "#94a3b8"; ctx.font = "500 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("Save this reel so you don't lose it when practicing!", cardX + 54*S, ctaY + 245*S);
      }
    } else if (isCisco) {
      // =========================================================================
      // DYNAMIC CISCO PACKET TRACER ASSETS (Distinct Scene Cards)
      // =========================================================================
      if (idx === 0 || fullText.includes("topology") || fullText.includes("switch")) {
        // SCENE 0: Interactive 3-Node Topology Diagram
        const cyNode = cardY + 440*S;
        const pc0X = cardX + 160*S, swX = cardX + cardW/2, pc1X = cardX + cardW - 160*S;

        ctx.strokeStyle = "rgba(0, 242, 254, 0.4)"; ctx.lineWidth = 4 * S;
        ctx.beginPath(); ctx.moveTo(pc0X, cyNode); ctx.lineTo(swX, cyNode - 130*S); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(swX, cyNode - 130*S); ctx.lineTo(pc1X, cyNode); ctx.stroke();

        ctx.fillStyle = "#00ff9d";
        ctx.beginPath(); ctx.arc(pc0X + 50*S, cyNode - 25*S, 6*S, 0, Math.PI*2); ctx.fill();
        ctx.beginPath(); ctx.arc(swX - 45*S, cyNode - 105*S, 6*S, 0, Math.PI*2); ctx.fill();
        ctx.beginPath(); ctx.arc(swX + 45*S, cyNode - 105*S, 6*S, 0, Math.PI*2); ctx.fill();
        ctx.beginPath(); ctx.arc(pc1X - 50*S, cyNode - 25*S, 6*S, 0, Math.PI*2); ctx.fill();

        const pProgress = (t * 1.4) % 2;
        let pktX, pktY;
        if (pProgress < 1) {
          pktX = pc0X + (swX - pc0X) * pProgress;
          pktY = cyNode + (cyNode - 130*S - cyNode) * pProgress;
        } else {
          const p2 = pProgress - 1;
          pktX = swX + (pc1X - swX) * p2;
          pktY = (cyNode - 130*S) + (cyNode - (cyNode - 130*S)) * p2;
        }
        ctx.fillStyle = "#ffc700";
        ctx.beginPath(); ctx.arc(pktX, pktY, 10*S, 0, Math.PI*2); ctx.fill();
        ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 2.5*S; ctx.stroke();

        // Switch Node
        ctx.fillStyle = "#0e2447"; ctx.strokeStyle = "#00e5ff"; ctx.lineWidth = 3*S;
        ctx.beginPath(); ctx.roundRect(swX - 110*S, cyNode - 210*S, 220*S, 95*S, 16*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(24*S) + "px CFBody, sans-serif";
        ctx.textAlign = "center"; ctx.fillText("CISCO 2960", swX, cyNode - 165*S);
        ctx.fillStyle = "#00f2fe"; ctx.font = "600 " + Math.round(18*S) + "px CFBody, monospace";
        ctx.fillText("24-Port FastEthernet", swX, cyNode - 135*S);

        // PC-0 Node
        ctx.fillStyle = "#08152b"; ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2.5*S;
        ctx.beginPath(); ctx.roundRect(pc0X - 120*S, cyNode - 60*S, 240*S, 140*S, 18*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(26*S) + "px CFBody, sans-serif";
        ctx.fillText("PC-0 (Client)", pc0X, cyNode);
        ctx.fillStyle = "#00ff9d"; ctx.font = "700 " + Math.round(20*S) + "px CFBody, monospace";
        ctx.fillText("192.168.1.10", pc0X, cyNode + 34*S);
        ctx.fillStyle = "#94a3b8"; ctx.font = "500 " + Math.round(16*S) + "px CFBody, monospace";
        ctx.fillText("Fa0/1 • Up", pc0X, cyNode + 60*S);

        // PC-1 Node
        ctx.fillStyle = "#08152b"; ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2.5*S;
        ctx.beginPath(); ctx.roundRect(pc1X - 120*S, cyNode - 60*S, 240*S, 140*S, 18*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(26*S) + "px CFBody, sans-serif";
        ctx.fillText("PC-1 (Server)", pc1X, cyNode);
        ctx.fillStyle = "#00ff9d"; ctx.font = "700 " + Math.round(20*S) + "px CFBody, monospace";
        ctx.fillText("192.168.1.20", pc1X, cyNode + 34*S);
        ctx.fillStyle = "#94a3b8"; ctx.font = "500 " + Math.round(16*S) + "px CFBody, monospace";
        ctx.fillText("Fa0/2 • Up", pc1X, cyNode + 60*S);

        ctx.fillStyle = "rgba(0, 242, 254, 0.12)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#00f2fe"; ctx.font = "700 " + Math.round(22*S) + "px CFBody, monospace";
        ctx.textAlign = "left"; ctx.fillText("⚡ CISCO PACKET TRACER SIMULATION CANVAS", cardX + 32*S, cardY + 41*S);
      } else if (idx === 1 || fullText.includes("cable") || fullText.includes("connect")) {
        // SCENE 1: Cable Selection & FastEthernet Port Connections
        ctx.fillStyle = "rgba(0, 242, 254, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#00f2fe"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("⚡ CONNECTIONS — COPPER STRAIGHT-THROUGH", cardX + 28*S, cardY + 41*S);

        const cabY = cardY + 100*S;
        ctx.fillStyle = "#050e1c"; ctx.strokeStyle = "rgba(0, 242, 254, 0.3)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cabY, cardW - 56*S, 440*S, 16*S); ctx.fill(); ctx.stroke();

        ctx.fillStyle = "#94a3b8"; ctx.font = "700 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("SELECTED CABLE TYPE:", cardX + 54*S, cabY + 50*S);
        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(24*S) + "px CFBody, sans-serif";
        ctx.fillText("⚡ Copper Straight-Through Cable (Solid Black Line)", cardX + 54*S, cabY + 95*S);

        ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(20*S) + "px CFBody, monospace";
        ctx.fillText("PC-0: FastEthernet0  -------->  Switch: FastEthernet0/1", cardX + 54*S, cabY + 175*S);
        ctx.fillText("PC-1: FastEthernet0  -------->  Switch: FastEthernet0/2", cardX + 54*S, cabY + 235*S);

        ctx.fillStyle = "#00ff9d"; ctx.font = "700 " + Math.round(18*S) + "px CFBody, sans-serif";
        ctx.fillText("● Link Status: Green Triangle (Link UP & Active)", cardX + 54*S, cabY + 315*S);
        ctx.fillText("● Duplex: Full Duplex | Speed: 100 Mbps FastEthernet", cardX + 54*S, cabY + 365*S);

        ctx.fillStyle = "rgba(0, 255, 157, 0.12)"; ctx.strokeStyle = "#00ff9d"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 28*S, cardY + 580*S, cardW - 56*S, 240*S, 16*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("✓ PHYSICAL LAYER CONNECTIVITY VERIFIED", cardX + 54*S, cardY + 635*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("Both devices are now plugged into Cisco 2960 switch ports.", cardX + 54*S, cardY + 690*S);
        ctx.fillText("Next: Configure IP addresses on both computers.", cardX + 54*S, cardY + 735*S);
      } else if (idx === 2 || fullText.includes("ip") || fullText.includes("config")) {
        // SCENE 2: High-Tech Desktop IP Configuration Card
        ctx.fillStyle = "rgba(0, 229, 255, 0.14)"; ctx.fillRect(cardX, cardY, cardW, 70*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(24*S) + "px CFBody, sans-serif";
        ctx.textAlign = "left"; ctx.fillText("PC-0 > Desktop > IP Configuration", cardX + 32*S, cardY + 44*S);

        ctx.fillStyle = "#00f2fe"; ctx.beginPath(); ctx.arc(cardX + 60*S, cardY + 130*S, 12*S, 0, Math.PI*2); ctx.fill();
        ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(24*S) + "px CFBody, sans-serif";
        ctx.fillText("Static IP Configuration", cardX + 90*S, cardY + 138*S);

        const f1Y = cardY + 200*S;
        ctx.fillStyle = "#94a3b8"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("IPv4 Address", cardX + 50*S, f1Y);
        ctx.fillStyle = "#060d1a"; ctx.strokeStyle = "#00f2fe"; ctx.lineWidth = 2*S;
        ctx.beginPath(); ctx.roundRect(cardX + 50*S, f1Y + 14*S, cardW - 100*S, 72*S, 12*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(30*S) + "px CFBody, monospace";
        ctx.fillText("192.168.1.10", cardX + 75*S, f1Y + 60*S);

        const f2Y = cardY + 340*S;
        ctx.fillStyle = "#94a3b8"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("Subnet Mask (Class C)", cardX + 50*S, f2Y);
        ctx.fillStyle = "#060d1a"; ctx.strokeStyle = "rgba(255,255,255,0.2)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 50*S, f2Y + 14*S, cardW - 100*S, 72*S, 12*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#f8fafc"; ctx.font = "700 " + Math.round(28*S) + "px CFBody, monospace";
        ctx.fillText("255.255.255.0", cardX + 75*S, f2Y + 60*S);

        const f3Y = cardY + 480*S;
        ctx.fillStyle = "#94a3b8"; ctx.font = "600 " + Math.round(20*S) + "px CFBody, sans-serif";
        ctx.fillText("Default Gateway", cardX + 50*S, f3Y);
        ctx.fillStyle = "#060d1a"; ctx.strokeStyle = "rgba(255,255,255,0.2)"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 50*S, f3Y + 14*S, cardW - 100*S, 72*S, 12*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#f8fafc"; ctx.font = "700 " + Math.round(28*S) + "px CFBody, monospace";
        ctx.fillText("192.168.1.1", cardX + 75*S, f3Y + 60*S);

        ctx.fillStyle = "#00ff9d"; ctx.font = "700 " + Math.round(22*S) + "px CFBody, sans-serif";
        ctx.fillText("✓ FastEthernet0 Interface Active & Listening", cardX + 50*S, cardY + 630*S);
      } else {
        // Command Prompt Terminal: Ping Output & Success
        ctx.fillStyle = "rgba(255, 59, 86, 0.16)"; ctx.fillRect(cardX, cardY, cardW, 64*S);
        ctx.fillStyle = "#ffffff"; ctx.font = "800 " + Math.round(22*S) + "px CFBody, monospace";
        ctx.textAlign = "left"; ctx.fillText("Command Prompt — ping 192.168.1.20", cardX + 32*S, cardY + 41*S);

        ctx.fillStyle = "#060c18";
        ctx.fillRect(cardX + 16*S, cardY + 80*S, cardW - 32*S, cardH - 110*S);

        ctx.fillStyle = "#94a3b8"; ctx.font = "500 " + Math.round(21*S) + "px CFBody, monospace";
        ctx.fillText("C:\\Users\\Student> ping 192.168.1.20", cardX + 40*S, cardY + 140*S);
        ctx.fillText("Pinging 192.168.1.20 with 32 bytes of data:", cardX + 40*S, cardY + 190*S);

        ctx.fillStyle = "#00ff9d";
        ctx.fillText("Reply from 192.168.1.20: bytes=32 time<1ms TTL=128", cardX + 40*S, cardY + 250*S);
        ctx.fillText("Reply from 192.168.1.20: bytes=32 time<1ms TTL=128", cardX + 40*S, cardY + 300*S);
        ctx.fillText("Reply from 192.168.1.20: bytes=32 time<1ms TTL=128", cardX + 40*S, cardY + 350*S);
        ctx.fillText("Reply from 192.168.1.20: bytes=32 time<1ms TTL=128", cardX + 40*S, cardY + 400*S);

        ctx.fillStyle = "rgba(0, 242, 254, 0.12)"; ctx.strokeStyle = "#00f2fe"; ctx.lineWidth = 1.5*S;
        ctx.beginPath(); ctx.roundRect(cardX + 40*S, cardY + 440*S, cardW - 80*S, 130*S, 14*S); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#ffffff"; ctx.font = "700 " + Math.round(22*S) + "px CFBody, monospace";
        ctx.fillText("Packets: Sent = 4, Received = 4, Lost = 0 (0% loss)", cardX + 64*S, cardY + 490*S);
        ctx.fillStyle = "#00ff9d"; ctx.font = "800 " + Math.round(24*S) + "px CFBody, sans-serif";
        ctx.fillText("✓ PING VERIFIED • ZERO PACKET LOSS", cardX + 64*S, cardY + 535*S);
      }
    } else {
      // Dynamic choreographed visual (flowcharts, comparison cards, stat counters, terminals, timelines)
      drawShotVisual(s, idx, t, local, sp, cardX + 20*S, cardY + 22*S, cardW - 40*S, cardH - 44*S, "#00f2fe", "#ffffff", "#f8fafc", "rgba(12, 24, 48, 0.92)");
    }

    // 7. Lower-Third Subtitle Bar (Frosted Glass Pill + Word-for-Word Audio Captions)
    const sayText = s.caption || s.say || s.body || s.headline || "";
    const capFont = "800 " + Math.round(34*S) + "px CFBody, sans-serif";
    const capLines = wrapLines(sayText, W - 200*S, capFont);
    const capBoxH = Math.max(105*S, capLines.length * 48*S + 42*S);
    const capY = H - 240*S - capBoxH;

    ctx.save();
    ctx.fillStyle = "rgba(6, 12, 24, 0.92)";
    ctx.strokeStyle = "rgba(0, 242, 254, 0.45)";
    ctx.lineWidth = 2 * S;
    ctx.beginPath(); ctx.roundRect(54*S, capY, W - 108*S, capBoxH, 24*S); ctx.fill(); ctx.stroke();

    // Word-by-Word Exact Audio Karaoke Subtitle
    const cyText = capY + capBoxH / 2 - ((capLines.length - 1) * 24*S);
    drawGoldWordCaption(sayText, W/2, cyText, W - 200*S, Math.round(34*S), "CFBody, sans-serif", sp, "#ffc700", "rgba(4, 8, 16, 0.95)", s, local);
    ctx.restore();

    ctx.restore();
    return;
  }
}

// =========================================================================
// CORE 8 LEMO BACKDROPS (with optional Scene Background Image Layer!)
// =========================================================================

function drawBackdrop(t, scIdx, p, sDur, s) {
  const k = CFG.key, ac = CFG.accent;
  const sp = clamp(p / Math.max(0.5, sDur || 3));
  ctx.fillStyle = CFG.bg;
  ctx.fillRect(0, 0, W, H);

  // If user generated/attached scene artwork on any core Lemo style, blend it cinematically underneath!
  const im = s && s.image_url ? IMGS[s.image_url] : null;
  if (im) {
    drawCoverImage(im, 0, 0, W, H, sp, s.camera_move);
    const isLight = k === "swiss" || k === "whiteboard" || k === "risograph" || k === "vox_paper";
    ctx.fillStyle = isLight ? "rgba(244,238,224,0.84)" : "rgba(6,8,14,0.62)";
    ctx.fillRect(0, 0, W, H);
  }

  if (k === "swiss") {
    const drift = (t * 22 * S) % (90 * S);
    ctx.strokeStyle = "rgba(17,17,17,0.08)";
    ctx.lineWidth = 2 * S;
    for (let x = -90*S + drift; x < W + 90*S; x += 90*S) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 120*S; y < H; y += 120*S) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    const bw = (220 + 60 * Math.sin(t * 2.1)) * S * eo(p / 0.35);
    ctx.fillStyle = ac; ctx.fillRect(90*S, 140*S, bw, 22*S);
    ctx.fillStyle = "#111"; ctx.fillRect(90*S, H - 180*S, (W - 180*S) * clamp(t / CFG.total), 10*S);
  } else if (k === "whiteboard") {
    const ox = Math.sin(t * 0.7) * 14 * S, oy = Math.cos(t * 0.6) * 14 * S;
    ctx.fillStyle = "rgba(26,31,43,0.08)";
    for (let y = 40*S; y < H; y += 64*S) for (let x = 40*S; x < W; x += 64*S) ctx.fillRect(x + ox, y + oy, 3.5*S, 3.5*S);
    ctx.strokeStyle = "rgba(26,31,43,0.16)"; ctx.lineWidth = 4 * S;
    ctx.strokeRect(46*S, 90*S, W - 92*S, H - 180*S);
    ctx.fillStyle = ac + "33"; ctx.fillRect(46*S, H - 98*S, (W - 92*S) * sp, 8*S);
  } else if (k === "keynote") {
    if (!im) {
      const cx = W*(0.5 + 0.08*Math.sin(t*0.9)), cy = H*(0.35 + 0.05*Math.cos(t*0.7));
      const grd = ctx.createRadialGradient(cx, cy, 40*S, W*0.5, H*0.45, W*0.95);
      grd.addColorStop(0, ac + "3d"); grd.addColorStop(0.55, "#0d1324"); grd.addColorStop(1, "#05070c");
      ctx.fillStyle = grd; ctx.fillRect(0, 0, W, H);
    }
    ctx.save(); ctx.strokeStyle = ac + "48"; ctx.lineWidth = 3 * S;
    ctx.beginPath(); ctx.arc(W*0.5, H*0.48, (450 + 14*Math.sin(t*1.8))*S, -Math.PI/2 + t*0.35, -Math.PI/2 + t*0.35 + Math.PI*1.35);
    ctx.stroke(); ctx.restore();
  } else if (k === "investigation") {
    ctx.strokeStyle = "rgba(242,236,225,0.06)"; ctx.lineWidth = 1.5 * S;
    const scanY = (t * 140 * S) % H;
    for (let y = 100*S; y < H; y += 90*S) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    ctx.fillStyle = ac + "14"; ctx.fillRect(0, scanY, W, 6*S);
    ctx.fillStyle = ac; ctx.fillRect(72*S, 120*S, 14*S, 54*S);
    ctx.fillStyle = "#f2ece1cc"; ctx.font = "700 " + Math.round(30*S) + "px CFBody, monospace";
    const mm = String(Math.floor(t/60)).padStart(2,"0"), ss = (t%60).toFixed(2).padStart(5,"0");
    ctx.fillText("CASE FILE // " + mm + ":" + ss, 106*S, 158*S);
    ctx.fillStyle = ac + "cc";
    const bars = 42, bw = (W - 160*S) / bars;
    for (let i = 0; i < bars; i++) {
      const h = (12 + 78 * Math.abs(Math.sin(t*7.5 + i*0.55) * hash(i + Math.floor(t*6)))) * S;
      ctx.fillRect(80*S + i*bw, H - 170*S - h/2, bw*0.58, h);
    }
  } else if (k === "blueprint") {
    if (!im) {
      const grd = ctx.createLinearGradient(0, 0, 0, H);
      grd.addColorStop(0, "#0b2e52"); grd.addColorStop(1, "#061a30");
      ctx.fillStyle = grd; ctx.fillRect(0, 0, W, H);
    }
    const dx = (t * 18 * S) % (60 * S), dy = (t * 12 * S) % (60 * S);
    ctx.strokeStyle = "rgba(56,232,255,0.13)"; ctx.lineWidth = 1.5 * S;
    for (let x = -60*S + dx; x < W + 60*S; x += 60*S) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = -60*S + dy; y < H + 60*S; y += 60*S) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    ctx.strokeStyle = ac; ctx.lineWidth = 5 * S;
    const m = 64*S, L = 60*S;
    [[m,m,1,1],[W-m,m,-1,1],[m,H-m,1,-1],[W-m,H-m,-1,-1]].forEach(([x,y,ux,uy]) => {
      ctx.beginPath(); ctx.moveTo(x+ux*L, y); ctx.lineTo(x, y); ctx.lineTo(x, y+uy*L); ctx.stroke();
    });
  } else if (k === "risograph") {
    ctx.fillStyle = ac + "28";
    const step = 28 * S, driftX = (t * 14 * S) % step;
    for (let row = 0, y = 0; y < 580*S; row++, y += step) {
      const xOff = (row % 2 === 0 ? 0 : step * 0.5) + driftX;
      for (let x = -step; x < W + step; x += step) {
        const wave = 1 + 0.16 * Math.sin(t * 2.4 + x * 0.008 + row * 0.4);
        const rad = Math.max(1, (1 - y / (580*S)) * 8.5 * wave) * S;
        ctx.beginPath(); ctx.arc(x + xOff, y, rad, 0, Math.PI*2); ctx.fill();
      }
    }
    ctx.fillStyle = "#1c244b22"; ctx.fillRect(72*S, H - 220*S, W - 144*S, 6*S);
    ctx.fillStyle = ac; ctx.fillRect(72*S, H - 220*S, (W - 144*S) * sp, 6*S);
  } else if (k === "crt") {
    if (!im) {
      const grd = ctx.createRadialGradient(W/2, H/2, 100*S, W/2, H/2, H*0.65);
      grd.addColorStop(0, "#0b2213"); grd.addColorStop(1, "#020603");
      ctx.fillStyle = grd; ctx.fillRect(0, 0, W, H);
    }
    const scOff = (t * 36 * S) % (8 * S);
    ctx.fillStyle = "rgba(0,0,0,0.28)";
    for (let y = -8*S + scOff; y < H; y += 8*S) ctx.fillRect(0, y, W, 3*S);
    ctx.strokeStyle = ac + "55"; ctx.lineWidth = 3*S;
    ctx.strokeRect(54*S, 110*S, W - 108*S, H - 220*S);
  } else if (k === "editorial") {
    const glint = (W - 180*S) * sp;
    ctx.strokeStyle = ac + "66"; ctx.lineWidth = 2*S;
    ctx.beginPath(); ctx.moveTo(90*S, 180*S); ctx.lineTo(W - 90*S, 180*S); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(90*S, H - 220*S); ctx.lineTo(W - 90*S, H - 220*S); ctx.stroke();
    ctx.fillStyle = ac; ctx.fillRect(90*S, H - 223*S, glint, 6*S);
  } else if (k === "vox_paper") {
    ctx.fillStyle = "rgba(24,23,22,0.06)";
    const hStep = 24 * S;
    for (let y = 30*S; y < H; y += hStep) {
      for (let x = 30*S; x < W; x += hStep) {
        ctx.beginPath(); ctx.arc(x, y, 1.8 * S, 0, Math.PI * 2); ctx.fill();
      }
    }
    ctx.strokeStyle = "rgba(24,23,22,0.18)";
    ctx.lineWidth = 3 * S;
    ctx.strokeRect(50*S, 80*S, W - 100*S, H - 160*S);
    ctx.fillStyle = "rgba(255,230,100,0.78)";
    ctx.save();
    ctx.translate(72*S, 98*S); ctx.rotate(-0.14);
    ctx.fillRect(-45*S, -14*S, 90*S, 28*S);
    ctx.restore();
    ctx.save();
    ctx.translate(W - 72*S, 98*S); ctx.rotate(0.12);
    ctx.fillRect(-45*S, -14*S, 90*S, 28*S);
    ctx.restore();
    ctx.fillStyle = ac;
    ctx.fillRect(140*S, 94*S, 240*S * eo(sp / 0.35), 10*S);
  }

  ctx.fillStyle = ac;
  ctx.fillRect(0, 0, W * clamp(t / CFG.total), 12 * S);
  if (k !== "investigation") {
    const nBars = 24, bSpan = 260 * S, bx0 = 92 * S, by0 = H - 145 * S;
    ctx.fillStyle = ac + "88";
    for (let i = 0; i < nBars; i++) {
      const bh = (6 + 26 * Math.abs(Math.sin(t * 6.2 + i * 0.65) * Math.cos(t * 2.7 + i * 0.3))) * S;
      ctx.fillRect(bx0 + i * (bSpan / nBars), by0 - bh / 2, (bSpan / nBars) * 0.56, bh);
    }
  }
}

window.DUR = CFG.total;
window.film = { frame: (t) => window.render(t), duration: CFG.total, protocol: "0.1" };
window.EV = CFG.scenes.map(s => ({ t: s.start, kind: s.stat ? "stat" : "cut" }));
window.TEXTS = t => {
  if (!CFG.scenes.length) return [];
  const s = CFG.scenes.find(x => t >= x.start && t < x.start + x.dur) || CFG.scenes[CFG.scenes.length - 1];
  if (!s) return [];
  const isV = H > W;
  const x0 = Math.round(W * 0.08), x1 = Math.round(W * 0.92);
  const topY = isV ? Math.round(H * 0.14) : Math.round(H * 0.16);
  const stepY = Math.round(H * 0.12);
  const entries = [
    ["kicker", s.kicker],
    ["stat", s.stat],
    ["headline", s.headline],
    ["body", s.body],
    ["stamp", s.stamp],
  ].filter(([, v]) => Boolean(String(v || "").trim()));
  return entries.map(([id, text], idx) => ({
    id,
    text: String(text),
    x0,
    y0: topY + idx * stepY,
    x1,
    y1: Math.min(H - 20, topY + (idx + 1) * stepY - 8),
  }));
};

const REF_KEYS = new Set(["folk_katha","kalamkari_epic","myth_dossier","code_tutorial","framed_gallery","topdown_poetic","whiteboard_comic","style_listicle","cyber_tech"]);

window.render = function(t) {
  if (!CFG.scenes.length) return;
  t = clamp(t, 0, CFG.total);
  let idx = CFG.scenes.findIndex(s => t >= s.start && t < s.start + s.dur);
  if (idx < 0) idx = CFG.scenes.length - 1;
  const s = CFG.scenes[idx];
  const local = t - s.start;
  const sp = clamp(local / Math.max(0.5, s.dur || 3));
  const enter = eo(clamp(local / 0.42));
  const exit = local > s.dur - 0.30 ? 1 - eo((local - (s.dur - 0.30)) / 0.30) : 1;
  const alpha = clamp(enter * exit);

  if (REF_KEYS.has(CFG.key)) {
    renderReferenceStyle(t, idx, s, local, sp, enter, exit, alpha);
    // Subtle top progress bar
    ctx.fillStyle = CFG.accent;
    ctx.fillRect(0, 0, W * clamp(t / CFG.total), 8 * S);
    return;
  }

  drawBackdrop(t, idx, local, s.dur, s);

  ctx.save();
  ctx.globalAlpha = alpha;
  const k = CFG.key, ac = CFG.accent, fg = CFG.fg;
  const padX = 92 * S, maxW = W - padX * 2;
  const stype = String(s.shot_type || "").toLowerCase();
  const hasCapPill = Boolean(s.caption && s.caption.toLowerCase() !== String(s.headline || "").toLowerCase());
  const isVisualShot = ["comparison", "diagram_flow", "stat_counter", "timeline", "code_terminal"].includes(stype);
  const safeTop = (isVisualShot ? 190 : 240) * S;
  const safeBot = H - (hasCapPill ? 390 : 250) * S;
  const maxH = safeBot - safeTop;
  const im = s.image_url ? IMGS[s.image_url] : null;

  const isHindi = /[\\u0900-\\u097f]/.test(s.headline + s.body + s.kicker);
  const headFontFam = isHindi ? "CFHindi, sans-serif" : (k === "editorial" ? "CFSerif, serif" : k === "crt" ? "monospace" : k === "vox_paper" ? "CFImpact, CFDisplay, sans-serif" : "CFDisplay, CFBold, sans-serif");
  const bodyFontFam = isHindi ? "CFHindi, sans-serif" : "CFBody, sans-serif";
  const headText = (k === "swiss" || k === "crt" || k === "blueprint" || k === "vox_paper") && !isHindi ? s.headline.toUpperCase() : s.headline;

  let statSize = Math.round((isVisualShot ? 130 : 200) * S);
  if (s.stat && stype !== "stat_counter") {
    while (statSize > 64 * S) {
      ctx.font = "900 " + statSize + "px CFImpact, CFDisplay, sans-serif";
      if (ctx.measureText(s.stat).width <= maxW) break;
      statSize -= Math.round(10 * S);
    }
  }

  let headSize = Math.round((isVisualShot ? 74 : (headText.length > 42 ? 80 : 96)) * S);
  let bodySize = Math.round(44 * S);
  let headFont, headLines, bodyFont, bodyLines, totalBlockH;
  const visStageH = isVisualShot ? Math.round(460 * S) : 0;
  for (let tries = 0; tries < 14; tries++) {
    headFont = "800 " + headSize + "px " + headFontFam;
    headLines = wrapLines(headText, maxW, headFont);
    bodyFont = "500 " + bodySize + "px " + bodyFontFam;
    bodyLines = (isVisualShot || !s.body) ? [] : wrapLines(s.body, maxW, bodyFont);
    totalBlockH =
      (s.kicker ? 82 * S : 0) +
      (s.stat && stype !== "stat_counter" ? statSize * 1.12 : 0) +
      headLines.length * headSize * 1.15 + 30 * S +
      bodyLines.length * bodySize * 1.38 +
      visStageH;
    const hTooWide = maxLineW(headLines, headFont) > maxW;
    const bTooWide = bodyLines.length ? maxLineW(bodyLines, bodyFont) > maxW : false;
    if (!hTooWide && !bTooWide && totalBlockH <= maxH) break;
    if (headSize <= 42 * S && !hTooWide && !bTooWide) break;
    if (hTooWide || totalBlockH > maxH) headSize = Math.max(Math.round(36 * S), Math.round(headSize * 0.88));
    if (bTooWide || totalBlockH > maxH) bodySize = Math.max(Math.round(26 * S), Math.round(bodySize * 0.90));
  }

  const floatY = Math.sin(local * 1.9) * 4 * S;
  let y = Math.max(safeTop, safeTop + Math.max(0, (maxH - totalBlockH) * (isVisualShot ? 0.25 : 0.40))) + floatY;

  if (s.kicker) {
    const kp = eo(clamp((local - 0.05) / 0.35));
    ctx.save(); ctx.translate(0, (1 - kp) * -32 * S);
    const kTxt = (k === "crt" ? "> " : "") + s.kicker.toUpperCase();
    let kSize = Math.round(34 * S);
    ctx.font = "800 " + kSize + "px " + (isHindi ? "CFHindi" : "CFBody") + ", sans-serif";
    while (kSize > 20 * S && ctx.measureText(kTxt).width + 44 * S > maxW) {
      kSize -= Math.round(3 * S);
      ctx.font = "800 " + kSize + "px " + (isHindi ? "CFHindi" : "CFBody") + ", sans-serif";
    }
    const kw = Math.min(maxW, ctx.measureText(kTxt).width + 44 * S);
    if (k === "swiss" || k === "keynote" || k === "investigation" || k === "risograph" || k === "vox_paper") {
      ctx.fillStyle = ac; ctx.beginPath(); ctx.roundRect(padX, y, kw, 58 * S, 10 * S); ctx.fill();
      ctx.fillStyle = k === "vox_paper" ? "#111111" : "#ffffff"; ctx.fillText(kTxt, padX + 22 * S, y + 40 * S);
    } else {
      ctx.fillStyle = ac; ctx.fillText(kTxt, padX, y + 40 * S);
    }
    ctx.restore(); y += 80 * S;
  }

  if (s.stat && stype !== "stat_counter") {
    const sp2 = back(clamp((local - 0.12) / 0.48), 1.6);
    ctx.save(); ctx.font = "900 " + statSize + "px CFImpact, CFDisplay, sans-serif";
    ctx.translate(padX, y + statSize * 0.88);
    ctx.scale(0.65 + 0.35 * sp2, 0.65 + 0.35 * sp2);
    if (k === "risograph") { ctx.fillStyle = "#1c244b55"; ctx.fillText(s.stat, 10*S, 10*S); }
    if (k === "keynote" || k === "crt") { ctx.shadowColor = ac; ctx.shadowBlur = 36 * S; }
    ctx.fillStyle = ac; ctx.fillText(s.stat, 0, 0);
    ctx.restore(); y += statSize * 1.12;
  }

  const lineH = headSize * 1.15;
  y += headSize * 0.9;
  headLines.forEach((ln, li) => {
    const lp = eo(clamp((local - 0.16 - li * 0.08) / 0.38));
    ctx.save(); ctx.font = headFont;
    const ly = y + li * lineH;
    if (k === "swiss" || k === "editorial") {
      ctx.beginPath(); ctx.rect(padX - 10*S, ly - headSize, maxW + 20*S, lineH + 16*S); ctx.clip();
      ctx.translate(0, (1 - lp) * lineH);
    } else {
      ctx.globalAlpha = alpha * lp; ctx.translate(0, (1 - lp) * 40 * S);
    }
    if (k === "investigation" && li === headLines.length - 1) {
      const mw = ctx.measureText(ln).width;
      ctx.fillStyle = ac + "dd";
      ctx.fillRect(padX - 8*S, ly - headSize * 0.86, mw * eo(clamp((local - 0.45)/0.35)) + 16*S, headSize * 1.04);
    }
    if (k === "crt") {
      ctx.fillStyle = "rgba(255,40,80,0.45)"; ctx.fillText(ln, padX - 4*S, ly);
      ctx.fillStyle = "rgba(0,220,255,0.45)"; ctx.fillText(ln, padX + 4*S, ly);
    }
    ctx.fillStyle = fg; ctx.fillText(ln, padX, ly);
    ctx.restore();
  });
  y += headLines.length * lineH + 22 * S;

  if (isVisualShot) {
    const stageCardBg = k === "vox_paper" ? "#ffffff" : k === "blueprint" ? "rgba(6,26,48,0.8)" : "rgba(255,255,255,0.06)";
    drawShotVisual(s, idx, t, local, sp, padX, y, maxW, visStageH - 20*S, ac, fg, fg, stageCardBg);
  } else if (bodyLines.length) {
    const bp = eo(clamp((local - 0.42) / 0.42));
    ctx.save(); ctx.globalAlpha = alpha * bp * 0.9; ctx.translate(0, (1 - bp) * 28 * S);
    ctx.font = bodyFont; ctx.fillStyle = fg;
    bodyLines.forEach((ln, bi) => ctx.fillText(ln, padX, y + bi * (bodySize * 1.38)));
    ctx.restore();
  }

  if (s.stamp) {
    const stP = back(clamp((local - 0.25) / 0.35), 1.5);
    ctx.save();
    ctx.translate(padX + 12*S, 148 * S);
    ctx.scale(0.85 + 0.15 * stP, 0.85 + 0.15 * stP);
    ctx.font = "800 " + Math.round(28 * S) + "px CFHindi, CFBody, sans-serif";
    const sw = Math.min(maxW * 0.6, ctx.measureText(s.stamp).width + 40 * S);
    ctx.fillStyle = ac + "28"; ctx.strokeStyle = ac; ctx.lineWidth = 2.5 * S;
    ctx.beginPath(); ctx.roundRect(0, -24*S, sw, 48*S, 12*S); ctx.fill(); ctx.stroke();
    ctx.fillStyle = ac; ctx.fillText(s.stamp, 20*S, 10*S);
    ctx.restore();
  }

  if (hasCapPill) {
    drawKaraokePill(s, sp, local, ac, H * 0.79, !["keynote", "investigation", "blueprint", "crt", "editorial"].includes(k));
  }

  ctx.globalAlpha = 0.65;
  ctx.font = "700 " + Math.round(32 * S) + "px CFBody, monospace";
  ctx.fillStyle = fg;
  const ctr = String(idx + 1).padStart(2, "0") + " / " + String(CFG.scenes.length).padStart(2, "0");
  ctx.fillText(ctr, W - padX - ctx.measureText(ctr).width, 152 * S);
  ctx.restore();
};

Promise.all([document.fonts.ready, preloadAllImages()]).then(() => {
  window.READY = true;
  window.render(0);
  if (!window.PREVIEW_CONTROLLED && (CFG.autoplay || new URLSearchParams(location.search).has("play"))) {
    let t0 = performance.now();
    const tick = (now) => {
      const elapsed = ((now - t0) / 1000) % CFG.total;
      window.render(elapsed);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
});
</script>
</body>
</html>`;
  return { html, total };
}

module.exports = { LEMO_STYLES, buildLemo };
