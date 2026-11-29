// Sanity test for all 14 styles (6 HyperFrames + 8 Lemo-Core) across transitions
const { build, HF_STYLES, LEMO_STYLES, TRANSITIONS } = require("./builder");
const { cardDocument } = require("./herk_cards");
const safe = require("./safe");
const scenes = [
  { kicker: "Hook", headline: "Yeh 3 galtiyan tumhara reel mar rahi hain", body: "Fix karo aaj hi", say: "Yeh teen galtiyan mat karo", dur: 4, _speech_dur: 3.5 },
  { headline: "90% log fail hote hain", stat: "90%", say: "Ninety percent people fail here", dur: 5 },
  { kicker: "CTA", headline: "Follow for more", say: "Comment now", dur: 3 },
];

let n = 0;
for (const style of Object.keys(HF_STYLES)) {
  for (const transition of TRANSITIONS) {
    const { html, total } = build({ title: "t", scenes }, { style, transition, scale: 0.5 });
    const js = html.split("<script>")[1].split("</script>")[0];
    const calls = [];
    const tl = new Proxy({}, { get: (_, k) => (...a) => { calls.push(k); return tl; } });
    const windowStub = {};
    const documentStub = { fonts: { ready: { then: callback => callback() } } };
    new Function("gsap", "window", "location", "URLSearchParams", "document", js)({ timeline: () => tl, set: (...args) => calls.push('set') }, windowStub, { search: "" }, URLSearchParams, documentStub);
    if (!windowStub.READY) throw new Error(`not ready ${style}/${transition}`);
    if (Math.abs(total - 12) > 0.01 || calls.length < 12) throw new Error(`bad HF ${style}/${transition}`);
    n++;
  }
}
for (const style of Object.keys(LEMO_STYLES)) {
  const { html, total } = build({ title: "t", scenes }, { style, width: 540, height: 960 });
  const js = html.split("<script>")[1].split("</script>")[0];
  new Function(js);
  if (Math.abs(total - 12) > 0.01 || !html.includes("window.render") || !html.includes("_speech_dur")) {
    throw new Error(`bad Lemo ${style}`);
  }
  const win = {};
  const gradStub = { addColorStop: () => {} };
  const ctxStub = new Proxy({}, {
    get: (_, prop) => {
      if (prop === "createLinearGradient" || prop === "createRadialGradient") return () => gradStub;
      if (prop === "measureText") return (s) => ({ width: String(s || "").length * 14 });
      if (prop === "createImageData") return (w, h) => ({ width: w || 1, height: h || 1, data: new Uint8ClampedArray((w || 1) * (h || 1) * 4) });
      return () => {};
    },
  });
  const canvasStub = { width: 0, height: 0, getContext: () => ctxStub };
  const docStub = {
    getElementById: () => canvasStub,
    fonts: { ready: { then: () => {} } },
  };
  new Function("window", "document", "Image", "URLSearchParams", "location", js)(win, docStub, class {}, URLSearchParams, { search: "" });
  const texts = win.TEXTS(0.5);
  if (!Array.isArray(texts) || !texts.length || typeof texts[0] !== "object" || !("x0" in texts[0])) {
    throw new Error(`bad Lemo window.TEXTS bbox schema for ${style}`);
  }
  n++;
}
const cardDoc = cardDocument({ motion_card_id: "vox-explainer.t1.section.circle", card_slots: { headline: "HELLO WORLD", title: "HELLO WORLD" } }, "gsap.min.js");
if (!cardDoc.includes("HELLO WORLD") || !cardDoc.includes("gsap.min.js")) {
  throw new Error("herk cardDocument injection failed");
}
const { ass } = require("./safe");
const safeRes = ass(scenes, "whiteboard_comic", "", 1080, 1920);
if (!safeRes.text.includes("Dialogue:") || Math.abs(safeRes.total - 12) > 0.01) {
  throw new Error("safe.ass failed for Lemo style");
}
if (LEMO_STYLES.whiteboard_comic.fg === "#1b1d1f") throw new Error("whiteboard_comic dark-on-dark swatch regression");

// Verify choreographed shot types + voice-locked _caption_words in HF & Lemo engines
const richScenes = [
  {
    shot_type: "comparison",
    kicker: "VS CHECK",
    headline: "Old Cards vs UPI",
    body: "2% fee vs 0% instant transfer",
    stamp: "REALITY",
    say: "पुराने कार्ड से बेहतर UPI निकला",
    caption: "Purane card se behtar UPI nikla",
    _caption_words: [
      { w: "Purane", s: 0.0, e: 0.4 },
      { w: "card", s: 0.42, e: 0.75 },
      { w: "se", s: 0.77, e: 0.95 },
      { w: "behtar", s: 0.98, e: 1.4 },
      { w: "UPI", s: 1.42, e: 1.8 },
      { w: "nikla", s: 1.82, e: 2.3 },
    ],
    _speech_dur: 2.5,
    dur: 3.5,
  },
  {
    shot_type: "diagram_flow",
    kicker: "PIPELINE",
    headline: "Scan to Bank in 1 Sec",
    body: "QR -> Switch -> Bank -> Done",
    stamp: "FLOW",
    say: "एक सेकंड में बैंक से बैंक",
    caption: "Ek second mein bank se bank",
    _speech_dur: 2.4,
    dur: 3.5,
  },
];
const hfRich = build({ title: "rich", scenes: richScenes }, { style: "kinetic", transition: "smooth", scale: 0.5 });
if (!hfRich.html.includes("Purane") || !hfRich.html.includes("vs-grid") || !hfRich.html.includes("flow-row")) {
  throw new Error("HF builder missing rich comparison/flow/caption support");
}
for (const ls of ["whiteboard_comic", "vox_paper"]) {
  const { html } = build({ title: "rich", scenes: richScenes }, { style: ls, width: 540, height: 960 });
  const js = html.split("<script>")[1].split("</script>")[0];
  const win = {};
  const gradStub = { addColorStop: () => {} };
  const ctxStub = new Proxy({}, {
    get: (_, prop) => {
      if (prop === "createLinearGradient" || prop === "createRadialGradient") return () => gradStub;
      if (prop === "measureText") return (s) => ({ width: String(s || "").length * 14 });
      if (prop === "createImageData") return (w, h) => ({ width: w || 1, height: h || 1, data: new Uint8ClampedArray((w || 1) * (h || 1) * 4) });
      return () => {};
    },
  });
  const canvasStub = { width: 0, height: 0, getContext: () => ctxStub };
  const docStub = { getElementById: () => canvasStub, fonts: { ready: { then: () => {} } } };
  new Function("window", "document", "Image", "URLSearchParams", "location", js)(win, docStub, class {}, URLSearchParams, { search: "" });
  win.render(0.8);
  win.render(4.2);
  const t0 = win.TEXTS(0.8);
  if (!Array.isArray(t0) || !t0.length) throw new Error(`rich render TEXTS failed for ${ls}`);
}
console.log("ok", n, "combinations + herk_cards + safe + Lemo TEXTS + rich shots");
