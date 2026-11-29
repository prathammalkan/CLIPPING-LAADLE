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
  const ctxStub = new Proxy({}, { get: () => () => {} });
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
console.log("ok", n, "combinations + herk_cards + safe + Lemo TEXTS");
