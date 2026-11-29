// Dual-Engine Motion Composition Builder: HyperFrames + GSAP (6 styles) AND Lemo-Core Procedural Canvas (8 styles) = 14 styles!
const { LEMO_STYLES, buildLemo } = require("./lemo_engine");

const { cardDocument } = require("./herk_cards");
const OV = 0.45; // scene overlap for HyperFrames transitions

const HF_STYLES = {
  kinetic:  { label: "Kinetic Pop",   engine: "hyperframes", bg: "radial-gradient(circle at 30% 20%, #1b1b2f, #0a0a12 70%)", fg: "#ffffff", accent: "#ffd23f", upper: true,  enter: "pop",   deco: "none",    card: false, weight: 900, desc: "Punchy word-by-word spring bounce" },
  neon:     { label: "Neon Grid",     engine: "hyperframes", bg: "linear-gradient(180deg,#05010f,#12053a)",                   fg: "#eaf6ff", accent: "#00f0ff", upper: false, enter: "slide", deco: "grid",    card: false, weight: 800, glow: true, desc: "Cyber glow grid & crisp slides" },
  glass:    { label: "Glass Cards",   engine: "hyperframes", bg: "linear-gradient(135deg,#6a11cb,#2575fc 55%,#00c6ff)",      fg: "#ffffff", accent: "#ffe66d", upper: false, enter: "rise",  deco: "orbs",    card: true,  weight: 800, desc: "Frosted floating cards over orbs" },
  poster:   { label: "Bold Poster",   engine: "hyperframes", bg: "#f4efe6",                                                   fg: "#111111", accent: "#ff4d2e", upper: true,  enter: "slide", deco: "stripes", card: false, weight: 900, desc: "High-contrast warm poster stripes" },
  clean:    { label: "Clean Minimal", engine: "hyperframes", bg: "#ffffff",                                                   fg: "#14161a", accent: "#2f6bff", upper: false, enter: "blur",  deco: "line",    card: false, weight: 700, desc: "Crisp white editorial blur reveal" },
  gradient: { label: "Gradient Wave", engine: "hyperframes", bg: "linear-gradient(160deg,#ff512f,#dd2476 50%,#7b2ff7)",      fg: "#ffffff", accent: "#fff3b0", upper: false, enter: "zoom",  deco: "orbs",    card: false, weight: 850, desc: "Vibrant sunset gradient & zoom" },
};

const STYLES = { ...HF_STYLES, ...LEMO_STYLES };
const TRANSITIONS = ["fade", "slide", "zoom", "wipe"];

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const safeJson = (obj) => JSON.stringify(obj).replace(/</g, "\\u003c");
const words = (t, accent, hl) => esc(t).split(/\s+/).filter(Boolean).map((w, i, a) =>
  `<span class="w${hl && i === a.length - 1 ? " hl" : ""}">${w}</span>`).join(" ");

function headlineTimings(scene) {
  const words = String(scene.headline || "").trim().split(/\s+/);
  const timings = scene._words || [];
  const normalize = text => String(text).normalize().toLowerCase().replace(/[^\p{L}\p{M}\p{N}]/gu, "");
  if (words.length !== timings.length || !words.every((w, i) =>
    normalize(w) === normalize(timings[i].w) && Number.isFinite(timings[i].s) && Number.isFinite(timings[i].e))) return [];
  return timings;
}

function captionWords(scene) {
  const txt = String(scene.caption || scene.say || "").trim();
  if (!txt) return [];
  const wordsArr = txt.split(/\s+/).filter(Boolean);
  const timings = (scene._caption_words && scene._caption_words.length) ? scene._caption_words : (scene._words || []);
  if (timings.length === wordsArr.length) {
    return wordsArr.map((w, i) => ({ w, s: +timings[i].s || 0, e: +timings[i].e || ((+timings[i].s || 0) + 0.25) }));
  }
  const sd = Math.max(1.2, +scene._speech_dur || +scene.dur || 3.5);
  return wordsArr.map((w, i) => ({
    w,
    s: +((i / wordsArr.length) * (sd * 0.92)).toFixed(3),
    e: +(((i + 1) / wordsArr.length) * (sd * 0.92)).toFixed(3),
  }));
}

function normHex(hex, fallback) {
  const s = String(hex || "").trim();
  if (/^#[0-9a-fA-F]{6}$/.test(s)) return s;
  if (/^#[0-9a-fA-F]{3}$/.test(s)) return "#" + s[1] + s[1] + s[2] + s[2] + s[3] + s[3];
  return fallback;
}

function build({ title, scenes }, opts = {}) {
  const styleKey = opts.style || "kinetic";
  if (LEMO_STYLES[styleKey] && !scenes?.some(scene => scene.motion_card_id)) {
    return buildLemo({ title, scenes }, opts);
  }
  const st = HF_STYLES[styleKey] || HF_STYLES.kinetic;
  const accent = normHex(opts.accent, st.accent);
  const trans = TRANSITIONS.includes(opts.transition) ? opts.transition : "fade";
  const S = opts.scale || 1, W = Math.round(1080 * S), H = Math.round(1920 * S);
  const gsapSrc = opts.gsapSrc || "gsap.min.js", id = "reel";
  const fontBase = opts.fontBase || "fonts";
  const safeScenes = (scenes && scenes.length) ? scenes : [{ headline: title || "ClipForge", dur: 3 }];
  let cum = 0; const sc = safeScenes.map((s, i) => { const d = Math.max(1.5, +s.dur || 4); const o = { ...s, i, start: cum, dur: d }; cum += d; return o; });
  const total = Math.max(1.5, cum);
  const deco = {
    none: "", line: `<div class="deco-line"></div>`,
    grid: `<div class="deco-grid"></div>`,
    orbs: `<div class="orb o1"></div><div class="orb o2"></div>`,
    stripes: `<div class="stripe s1"></div><div class="stripe s2"></div>`,
  }[st.deco];

  const cardCss = st.card
    ? `.card .inner{background:rgba(255,255,255,.16);backdrop-filter:blur(18px);border:2px solid rgba(255,255,255,.35);border-radius:56px;padding:70px 64px;left:70px;right:70px;top:380px;bottom:560px}`
    : "";

  const scaleCss = S !== 1 ? `transform:scale(${S});transform-origin:0 0;` : "";

  const css = `
  @font-face{font-family:"Inter";src:url("${fontBase}/Inter-Variable.ttf") format("truetype");font-weight:100 900;font-display:block}
  @font-face{font-family:"Noto Sans Devanagari";src:url("${fontBase}/NotoSansDevanagari-Bold.ttf") format("truetype");font-weight:700;font-display:block}
  html,body{margin:0;padding:0;background:#000}
  #root{position:relative;width:${W}px;height:${H}px;overflow:hidden;font-family:"Inter","Noto Sans Devanagari","DejaVu Sans",sans-serif}
  #stage{position:absolute;left:0;top:0;width:1080px;height:1920px;${scaleCss}overflow:hidden}
  .scene{position:absolute;left:0;top:0;width:1080px;height:1920px;color:${st.fg};overflow:hidden}
  .scene:not(#s0){opacity:0}
  .scene-art{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:.28;filter:saturate(1.1);z-index:0;pointer-events:none}
  #bg{position:absolute;left:0;top:0;width:1080px;height:1920px;background:${st.bg};overflow:hidden}
  .inner{position:absolute;left:90px;right:90px;top:250px;bottom:420px;display:flex;flex-direction:column;justify-content:center;gap:34px}
  .kicker{align-self:flex-start;font-size:40px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;padding:12px 26px;border-radius:999px;background:${accent};color:${st.fg === "#ffffff" || st.fg === "#eaf6ff" ? "#0b0b12" : "#fff"}}
  .headline{font-size:90px;line-height:1.1;font-weight:${st.weight};${st.upper ? "text-transform:uppercase;" : ""}letter-spacing:-.01em;${st.glow ? `text-shadow:0 0 28px ${accent}99;` : ""}overflow-wrap:anywhere;word-break:break-word;max-width:100%}
  .headline.long{font-size:70px}
  .w{display:inline-block}.hl{color:${accent}}
  .body{font-size:50px;line-height:1.35;font-weight:500;opacity:.92}
  .stat{font-size:210px;font-weight:900;color:${accent};line-height:1;${st.glow ? `text-shadow:0 0 40px ${accent}88;` : ""}}
  ${cardCss}
  .count{position:absolute;right:70px;top:150px;font-size:34px;font-weight:700;opacity:.7;color:${st.fg}}
  .bar{position:absolute;left:0;top:0;height:14px;width:1080px;background:${accent};transform-origin:0 50%}
  .deco-grid{position:absolute;inset:0;background-image:linear-gradient(${accent}22 2px,transparent 2px),linear-gradient(90deg,${accent}22 2px,transparent 2px);background-size:90px 90px}
  .orb{position:absolute;border-radius:50%;filter:blur(60px);opacity:.55}
  .o1{width:700px;height:700px;left:-200px;top:200px;background:${accent}}
  .o2{width:800px;height:800px;right:-300px;bottom:100px;background:#ffffff55}
  .stripe{position:absolute;left:-200px;width:1500px;height:90px;background:${accent};transform:rotate(-12deg)}
  .s1{top:120px}.s2{bottom:240px;background:#111}
  .deco-line{position:absolute;left:90px;top:200px;width:200px;height:10px;background:${accent};border-radius:6px}
  .stamp-tag{align-self:flex-start;font-size:32px;font-weight:800;padding:8px 20px;border-radius:12px;border:2px solid ${accent};color:${accent};background:rgba(0,0,0,.35)}
  .vs-grid{display:grid;grid-template-columns:1fr auto 1fr;gap:18px;align-items:stretch;margin-top:8px}
  .vs-box{background:rgba(255,255,255,.08);border:2px solid rgba(255,255,255,.18);border-radius:24px;padding:28px 22px;display:flex;flex-direction:column;gap:12px}
  .vs-box.vs-r{border-color:${accent};background:rgba(255,255,255,.12)}
  .vs-box b{font-size:26px;letter-spacing:.1em;color:${accent}}
  .vs-box span{font-size:38px;font-weight:700;line-height:1.25}
  .vs-badge{align-self:center;width:64px;height:64px;border-radius:50%;background:${accent};color:#0b0b12;font-size:26px;font-weight:900;display:grid;place-items:center}
  .flow-row{display:flex;align-items:center;gap:14px;flex-wrap:nowrap;margin-top:8px}
  .flow-chip{flex:1;background:rgba(255,255,255,.08);border:2px solid ${accent}88;border-radius:22px;padding:24px 16px;display:flex;flex-direction:column;gap:8px;text-align:center}
  .flow-chip b{font-size:24px;color:${accent}}
  .flow-chip span{font-size:32px;font-weight:700;line-height:1.2}
  .flow-arr{font-size:40px;font-weight:900;color:${accent}}
  .cap-bar{position:absolute;left:64px;right:64px;bottom:340px;background:rgba(6,10,18,.86);border:2px solid ${accent}88;border-radius:26px;padding:22px 28px;font-size:38px;line-height:1.35;font-weight:800;text-align:center;color:rgba(255,255,255,.76);z-index:5}
  .cap-bar .cw{display:inline-block;transition:none}`;

  const sceneHtml = sc.map((s) => {
    const long = (s.headline || "").length > 26 ? " long" : "";
    const dur = (s.i < sc.length - 1 ? s.dur + OV : s.dur).toFixed(2);
    if (s.motion_card_id) {
      const doc = cardDocument(s, gsapSrc);
      return `<div id="s${s.i}" class="scene clip" data-start="${s.start}" data-duration="${dur}" data-track-index="${1 + s.i % 2}">
        <iframe title="Motion card" srcdoc="${esc(doc)}" style="position:absolute;top:50%;left:0;width:1920px;height:1080px;border:0;transform:translateY(-50%) scale(.5625);transform-origin:left center"></iframe></div>`;
    }
    const bgImg = s.image_url ? `<img class="scene-art" src="${esc(s.image_url)}" alt="" />` : "";
    const stype = String(s.shot_type || "").toLowerCase();
    let visualModule = "";
    if (stype === "comparison" && s.body) {
      const pts = String(s.body).split(/\s+vs\s+|\||->|⇄/i).map(x => x.trim()).filter(Boolean);
      visualModule = `<div class="vs-grid"><div class="vs-box vs-l"><b>BEFORE</b><span>${esc(pts[0] || s.kicker || "OLD")}</span></div><div class="vs-badge">VS</div><div class="vs-box vs-r"><b>AFTER</b><span>${esc(pts[1] || s.stat || "NEW")}</span></div></div>`;
    } else if (stype === "diagram_flow" && s.body) {
      const nodes = String(s.body).split(/->|⇄|,/).map(x => x.trim()).filter(Boolean).slice(0, 3);
      visualModule = `<div class="flow-row">${nodes.map((n, ni) => `<div class="flow-chip"><b>0${ni + 1}</b><span>${esc(n)}</span></div>`).join('<div class="flow-arr">&rarr;</div>')}</div>`;
    } else if (s.body) {
      visualModule = `<div class="body">${esc(s.body)}</div>`;
    }
    const capTxt = String(s.caption || "").trim();
    const capHtml = (capTxt && capTxt.toLowerCase() !== String(s.headline || "").trim().toLowerCase())
      ? `<div class="cap-bar">${esc(capTxt).split(/\s+/).filter(Boolean).map(w => `<span class="cw">${w}</span>`).join(" ")}</div>`
      : "";
    return `<div id="s${s.i}" class="scene clip${st.card ? " card" : ""}" data-start="${s.start.toFixed(2)}" data-duration="${dur}" data-track-index="${1 + (s.i % 2)}">
      ${bgImg}
      <div class="inner" style="position:relative;z-index:2">
        ${s.kicker ? `<div class="kicker">${esc(s.kicker)}</div>` : ""}
        ${s.stamp ? `<div class="stamp-tag">${esc(s.stamp)}</div>` : ""}
        ${s.stat ? `<div class="stat">${esc(s.stat)}</div>` : ""}
        <div class="headline${long}">${words(s.headline, accent, true)}</div>
        ${visualModule}
      </div>
      ${capHtml}
      <div class="count">${s.i + 1} / ${sc.length}</div></div>`;
  }).join("\n");

  const audio = opts.audio ? `<audio data-start="0" data-duration="${total.toFixed(2)}" data-track-index="20" data-volume="1" src="${esc(opts.audio)}"></audio>` : "";
  const enterFrom = { pop: { scale: .55, opacity: 0, y: 30 }, rise: { y: 90, opacity: 0 }, slide: { x: -120, opacity: 0 }, blur: { filter: "blur(22px)", opacity: 0, y: 20 }, zoom: { scale: 1.35, opacity: 0 } }[st.enter];
  const ease = { pop: "back.out(1.9)", rise: "power3.out", slide: "power4.out", blur: "power2.out", zoom: "power3.out" }[st.enter];
  const sceneIn = { fade: { opacity: 0 }, slide: { x: 1080, opacity: 1 }, zoom: { scale: 1.25, opacity: 0 }, wipe: { clipPath: "inset(0 100% 0 0)", opacity: 1 } }[trans];
  const sceneOut = { fade: { opacity: 0 }, slide: { x: -1080, opacity: 0 }, zoom: { scale: .85, opacity: 0 }, wipe: { clipPath: "inset(0 0 0 100%)", opacity: 0 } }[trans];

  const js = `
  const tl = gsap.timeline({ paused: true });
  const SC = ${safeJson(sc.map((s) => ({
    i: s.i, start: +s.start.toFixed(2), dur: +s.dur.toFixed(2), card: !!s.motion_card_id,
    timings: headlineTimings(s), capWords: captionWords(s),
    hasKicker: !!s.kicker, hasStat: !!s.stat, hasBody: !!s.body && !["comparison", "diagram_flow"].includes(String(s.shot_type || "").toLowerCase()),
    hasVs: String(s.shot_type || "").toLowerCase() === "comparison" && !!s.body,
    hasFlow: String(s.shot_type || "").toLowerCase() === "diagram_flow" && !!s.body,
    hasArt: !!s.image_url,
  })))};
  const TOTAL = ${total.toFixed(2)}, OV = ${OV}, LAST = SC.length - 1;
  tl.fromTo("#bar", { scaleX: 0 }, { scaleX: 1, duration: TOTAL, ease: "none" }, 0);
  ${st.deco === "orbs" ? `tl.to(".o1", { x: 160, y: 120, duration: TOTAL, ease: "sine.inOut" }, 0); tl.to(".o2", { x: -140, y: -100, duration: TOTAL, ease: "sine.inOut" }, 0);` : ""}
  ${st.deco === "grid" ? `tl.fromTo(".deco-grid", { y: 0 }, { y: 90, duration: TOTAL, ease: "none" }, 0);` : ""}
  ${st.deco === "stripes" ? `tl.fromTo(".s1", { x: -300 }, { x: 0, duration: 1.2, ease: "power4.out" }, 0); tl.fromTo(".s2", { x: 300 }, { x: 0, duration: 1.2, ease: "power4.out" }, 0);` : ""}
  SC.forEach((s) => {
    const el = "#s" + s.i, t = s.start;
    if (s.i > 0) {
      gsap.set(el, { opacity: 0 });
      tl.fromTo(el, ${safeJson(sceneIn)}, { x: 0, scale: 1, opacity: 1, clipPath: "inset(0 0 0 0)", duration: OV, ease: "power3.out", immediateRender: false }, t);
    } else {
      gsap.set(el, { opacity: 1, x: 0, scale: 1, clipPath: "inset(0 0 0 0)" });
    }
    if (s.hasArt) {
      tl.fromTo(el + " .scene-art", { scale: 1.0 }, { scale: 1.12, duration: s.dur, ease: "none" }, t);
    }
    if (s.card) {
      const clock = { progress: 0 };
      const seek = () => {
        const frame = document.querySelector(el + " iframe");
        const timelines = frame?.contentWindow?.__timelines || {};
        Object.values(timelines).forEach(animation => animation.progress(clock.progress).pause());
      };
      document.querySelector(el + " iframe").addEventListener("load", seek);
      tl.to(clock, { progress: 1, duration: s.dur, ease: "none", onUpdate: seek }, t);
    }
    if (s.hasKicker) {
      if (s.i > 0) tl.from(el + " .kicker", { y: -40, opacity: 0, duration: .5, ease: "power3.out" }, t + .1);
    }
    if (s.hasStat) tl.from(el + " .stat", { scale: s.i === 0 ? .85 : .4, opacity: s.i === 0 ? 1 : 0, duration: .6, ease: "back.out(2)" }, s.i === 0 ? 0 : t + .2);
    if (s.timings.length) {
      s.timings.forEach((word, i) => {
        tl.from(el + " .headline .w:nth-child(" + (i + 1) + ")", {
          ...${safeJson(enterFrom)}, duration: Math.max(.04, Math.min(.22, word.e - word.s)), ease: "${ease}"
        }, t + word.s);
      });
    } else if (s.i > 0) {
      tl.from(el + " .headline", { ...${safeJson(enterFrom)}, duration: .4, ease: "${ease}" }, t + .12);
    } else {
      tl.from(el + " .headline", { y: 18, duration: .35, ease: "power2.out" }, 0);
    }
    if (s.hasBody) tl.from(el + " .body", { y: 40, opacity: 0, duration: .5, ease: "power2.out" }, t + Math.min(0.45, s.dur * 0.22));
    if (s.hasVs) tl.from(el + " .vs-box", { y: 36, opacity: 0, stagger: 0.16, duration: .45, ease: "power3.out" }, t + 0.18);
    if (s.hasFlow) tl.from(el + " .flow-chip", { scale: 0.85, opacity: 0, stagger: 0.16, duration: .42, ease: "back.out(1.6)" }, t + 0.18);
    if (s.capWords && s.capWords.length) {
      s.capWords.forEach((cw, ci) => {
        tl.to(el + " .cap-bar .cw:nth-child(" + (ci + 1) + ")", { color: "${accent}", duration: 0.08 }, t + cw.s);
        tl.to(el + " .cap-bar .cw:nth-child(" + (ci + 1) + ")", { color: "#ffffff", duration: 0.08 }, t + cw.e);
      });
    }
    if (s.i < LAST) tl.to(el, { ...${safeJson(sceneOut)}, duration: OV, ease: "power2.in" }, t + s.dur);
    else tl.to(el, { opacity: 0, duration: .35, ease: "power1.in" }, TOTAL - .35);
  });
  window.__timelines = window.__timelines || {};
  window.__timelines["${id}"] = tl;
  window.DUR = TOTAL;
  window.render = function(t) { tl.pause(Math.max(0, Math.min(TOTAL, t))); };
  window.film = { frame: window.render, duration: TOTAL, protocol: "0.1" };
  const onReady = () => {
    window.READY = true;
    if (!window.PREVIEW_CONTROLLED && ${opts.autoplay ? "true" : 'new URLSearchParams(location.search).has("play")'}) {
      tl.play(0);
      tl.eventCallback("onComplete", () => tl.play(0));
    }
  };
  const frames = typeof document.querySelectorAll === "function"
    ? Array.from(document.querySelectorAll(".scene iframe"))
    : [];
  if (!frames.length) {
    document.fonts.ready.then(onReady);
  } else {
    const waitFrames = Promise.all(
      frames.map((fr) => new Promise((resolve) => {
        if (fr.contentDocument && fr.contentDocument.readyState === "complete") return resolve();
        fr.addEventListener("load", resolve, { once: true });
        setTimeout(resolve, 1500);
      }))
    );
    Promise.all([document.fonts.ready, waitFrames]).then(onReady);
  }`;

  const html = `<!doctype html><html><head><meta charset="utf-8"><title>${esc(title || "Reel")}</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>${css}</style></head>
<body>
<div id="root" data-composition-id="${id}" data-start="0" data-duration="${total.toFixed(2)}" data-width="${W}" data-height="${H}" data-fps="${opts.fps || 30}">
  <div id="stage">
    <div id="bg" class="clip" data-start="0" data-duration="${total.toFixed(2)}" data-track-index="9">${deco}</div>
    ${sceneHtml}
    <div id="bar" class="bar clip" data-start="0" data-duration="${total.toFixed(2)}" data-track-index="10"></div>
  </div>
  ${audio}
  <script src="${gsapSrc}"></script>
  <script>${js}</script>
</div></body></html>`;
  return { html, total };
}

module.exports = { build, STYLES, HF_STYLES, LEMO_STYLES, TRANSITIONS };
