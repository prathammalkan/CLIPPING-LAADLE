// Sanity test for all 14 styles (6 HyperFrames + 8 Lemo-Core) across transitions
const { build, HF_STYLES, LEMO_STYLES, TRANSITIONS } = require("./builder");
const scenes = [
  { kicker: "Hook", headline: "Yeh 3 galtiyan tumhara reel mar rahi hain", body: "Fix karo aaj hi", dur: 4 },
  { headline: "90% log fail hote hain", stat: "90%", dur: 5 },
  { kicker: "CTA", headline: "Follow for more", dur: 3 },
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
  new Function(html.split("<script>")[1].split("</script>")[0]);
  if (Math.abs(total - 12) > 0.01 || !html.includes("window.render")) throw new Error(`bad Lemo ${style}`);
  n++;
}
console.log("ok", n, "combinations (24 HyperFrames + 8 Lemo-Core)");
