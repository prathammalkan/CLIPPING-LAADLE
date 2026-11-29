// "Safe mode" renderer: pure FFmpeg + ASS animated text (no Chrome). Devanagari-safe, 3-digit-hex-safe, no -shortest cut!
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");

const PAL = {
  kinetic: ["0a0a12", "1b1b2f", "FFFFFF", "FFD23F"], neon: ["05010f", "12053a", "EAF6FF", "00F0FF"],
  glass: ["6a11cb", "00c6ff", "FFFFFF", "FFE66D"], poster: ["f4efe6", "f4efe6", "111111", "FF4D2E"],
  clean: ["ffffff", "ffffff", "14161A", "2F6BFF"], gradient: ["ff512f", "7b2ff7", "FFFFFF", "FFF3B0"],
  swiss: ["f5f2ea", "f5f2ea", "111111", "E53928"], whiteboard: ["faf8f3", "faf8f3", "1A1F2B", "FF5A1F"],
  keynote: ["07090f", "0d1324", "F4F7FF", "38BDF8"], investigation: ["121110", "1d1917", "F2ECE1", "EF4444"],
  blueprint: ["0a2540", "061a30", "E6F4FF", "38E8FF"], risograph: ["f4ead5", "f4ead5", "1C244B", "FF4F64"],
  crt: ["050d08", "0b2213", "B8FFCB", "22FF66"], editorial: ["141210", "141210", "F5EFE6", "D4AF37"],
  folk_katha: ["140b06", "28150b", "FFF5E1", "FF9E2C"],
  kalamkari_epic: ["0c1614", "1a2a24", "F9EFE1", "D99A4E"],
  myth_dossier: ["111216", "1b1d24", "F0EDE6", "E0B15A"],
  code_tutorial: ["0c0f17", "141b29", "EAF2FF", "38BDF8"],
  framed_gallery: ["121110", "1d1b18", "FAF6EE", "C99752"],
  topdown_poetic: ["0f1210", "1b221e", "F3EFE6", "8CC084"],
  whiteboard_comic: ["171a1c", "23282c", "F4F6F8", "E67E4D"],
  style_listicle: ["0d0f18", "181d30", "FFFFFF", "60A5FA"],
  cyber_tech: ["060913", "0e1729", "E2F1FF", "00F2FE"],
  vox_paper: ["191714", "26231e", "FFFDF5", "FFCC00"],
};

function normHex6(hex, fallback) {
  const s = String(hex || "").replace("#", "").trim().toUpperCase();
  if (/^[0-9A-F]{6}$/.test(s)) return s;
  if (/^[0-9A-F]{3}$/.test(s)) return s[0] + s[0] + s[1] + s[1] + s[2] + s[2];
  return fallback;
}
const bgr = (hex) => { const h = normHex6(hex, "FFFFFF"); return h.slice(4, 6) + h.slice(2, 4) + h.slice(0, 2); };
const t = (s) => `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}:${(s % 60).toFixed(2).padStart(5, "0")}`;
const clean = (x) => String(x || "").replace(/[{}\\]/g, "").replace(/\n/g, " ");

function ass(scenes, style, accentOverride, W, H) {
  const [, , fg, acDef] = PAL[style] || PAL.kinetic;
  const ac = normHex6(accentOverride, acDef);
  const k = W / 1080;
  const allTxt = (scenes || []).map((s) => `${s.kicker || ""} ${s.headline || ""} ${s.body || ""}`).join(" ");
  const hasDeva = /[\u0900-\u097f]/.test(allTxt);
  const hFont = hasDeva ? "Noto Sans Devanagari" : "Poppins ExtraBold";
  const bFont = hasDeva ? "Noto Sans Devanagari" : "Inter";
  const head = `[Script Info]\nScriptType: v4.00+\nPlayResX: ${W}\nPlayResY: ${H}\nWrapStyle: 0\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n` +
    `Style: H,${hFont},${Math.round(96 * k)},&H00${bgr(fg)},&H00${bgr(fg)},&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,${style === "clean" || style === "poster" || style === "swiss" ? 0 : 4},0,5,${Math.round(90 * k)},${Math.round(90 * k)},0,1\n` +
    `Style: K,${hFont},${Math.round(44 * k)},&H00${bgr(ac)},&H00${bgr(ac)},&H00000000,&H00000000,-1,0,0,0,100,100,6,0,1,0,0,5,${Math.round(90 * k)},${Math.round(90 * k)},0,1\n` +
    `Style: B,${bFont},${Math.round(48 * k)},&H00${bgr(fg)},&H00${bgr(fg)},&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,${Math.round(100 * k)},${Math.round(100 * k)},0,1\n` +
    `Style: S,Anton,${Math.round(210 * k)},&H00${bgr(ac)},&H00${bgr(ac)},&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,${Math.round(90 * k)},${Math.round(90 * k)},0,1\n\n` +
    `[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n`;
  let cur = 0, ev = [];
  (scenes || []).forEach((s) => {
    const a = cur, b = cur + Math.max(1.5, +s.dur || 4); cur = b; const cx = W / 2;
    if (s.kicker) ev.push(`Dialogue: 1,${t(a)},${t(b)},K,,0,0,0,,{\\pos(${cx},${Math.round(H * .27)})\\fad(250,250)}${clean(s.kicker).toUpperCase()}`);
    if (s.stat) ev.push(`Dialogue: 1,${t(a)},${t(b)},S,,0,0,0,,{\\pos(${cx},${Math.round(H * .40)})\\fscx40\\fscy40\\t(0,500,\\fscx100\\fscy100)\\fad(250,250)}${clean(s.stat)}`);
    ev.push(`Dialogue: 1,${t(a)},${t(b)},H,,0,0,0,,{\\pos(${cx},${Math.round(H * (s.stat ? .56 : .48))})\\fscx70\\fscy70\\t(0,350,\\fscx100\\fscy100)\\fad(250,250)}${clean(s.headline)}`);
    if (s.body) ev.push(`Dialogue: 1,${t(a)},${t(b)},B,,0,0,0,,{\\pos(${cx},${Math.round(H * .74)})\\fad(400,250)}${clean(s.body)}`);
  });
  return { text: head + ev.join("\n") + "\n", total: Math.max(1.5, cur) };
}

function render({ project, style, out, fps, W, H, audio, workdir }) {
  const st = style.style || "kinetic", pal = PAL[st] || PAL.kinetic;
  const { text, total } = ass(project.scenes, st, style.accent, W, H);
  fs.writeFileSync(path.join(workdir, "safe.ass"), text, "utf8");
  const c0 = pal[0], c1 = pal[1];
  const src = c0 === c1
    ? `color=c=0x${c0}:s=${W}x${H}:r=${fps}:d=${total}`
    : `gradients=s=${W}x${H}:c0=0x${c0}:c1=0x${c1}:x0=0:y0=0:x1=${W * .3}:y1=${H}:speed=0.015:rate=${fps}:d=${total}`;
  const fontsFlag = fs.existsSync(path.join(workdir, "fonts")) ? ":fontsdir=fonts" : "";
  const args = [
    "-y", "-f", "lavfi", "-i", src,
    ...(audio ? ["-i", audio] : []),
    "-vf", `ass=safe.ass${fontsFlag},format=yuv420p`,
    "-t", String(total), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
    ...(audio ? ["-c:a", "aac", "-b:a", "160k", "-ar", "48000"] : []),
    "-movflags", "+faststart", path.resolve(out),
  ];
  return new Promise((resolve) => {
    const p = spawn("ffmpeg", args, { cwd: workdir });
    let o = "";
    p.stderr.on("data", (d) => (o = (o + d).slice(-3000)));
    p.on("close", (code) => resolve({ code, out: o }));
    p.on("error", (e) => resolve({ code: -1, out: String(e) }));
  });
}

module.exports = { render, ass };
