const fs = require("fs");
const path = require("path");
const root = path.resolve(__dirname, "../extracted/herk-edit-kit/style-library");
const registry = require(path.join(root, "registry.json"));
const cards = new Map(registry.styles.flatMap(style => style.cards.map(card => [card.id, card])));

function cardDocument(scene, gsapSrc) {
  const card = cards.get(scene.motion_card_id);
  if (!card) throw new Error("Unknown motion card: " + scene.motion_card_id);
  const file = path.join(root, card.file);
  const tokensPath = fs.existsSync(path.join(root, "tokens.css"))
    ? path.join(root, "tokens.css")
    : path.resolve(path.dirname(file), "../../tokens.css");
  const css = fs.readFileSync(tokensPath, "utf8");
  const values = JSON.stringify(scene.card_slots || {}).replace(/</g, "\\u003c");
  const fill = "<script>const values=" + values + ";document.querySelectorAll('[data-slot]').forEach(el=>{const v=values[el.dataset.slot];if(typeof v==='string' && v.length){el.textContent=v;}});</script>";
  const raw = fs.readFileSync(file, "utf8")
    .replace(/<link[^>]+href=["'][^"']*tokens\.css["'][^>]*>/gi, () => "<style>" + css + "</style>")
    .replace(/https:\/\/cdn\.jsdelivr\.net\/npm\/gsap@[^/"']+\/dist\/gsap\.min\.js/g, gsapSrc);
  return /<\/body>/i.test(raw)
    ? raw.replace(/<\/body>/i, () => fill + "\n</body>")
    : raw + fill;
}
module.exports = { cardDocument };
