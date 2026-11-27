// Launch arguments & cross-platform browser discovery for headless Chromium (playwright-core or puppeteer-core fallback).
import fs from 'fs';
import os from 'os';
import path from 'path';
import { fileURLToPath } from 'url';

const __dir = path.dirname(fileURLToPath(import.meta.url));

function findSystemChrome() {
  const candidates = [];
  if (process.platform === 'win32') {
    const pf = process.env['PROGRAMFILES'] || 'C:\\Program Files';
    const pf86 = process.env['PROGRAMFILES(X86)'] || 'C:\\Program Files (x86)';
    const local = process.env.LOCALAPPDATA || '';
    candidates.push(
      path.join(pf, 'Google', 'Chrome', 'Application', 'chrome.exe'),
      path.join(pf86, 'Google', 'Chrome', 'Application', 'chrome.exe'),
      path.join(local, 'Google', 'Chrome', 'Application', 'chrome.exe'),
      path.join(pf, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
      path.join(pf86, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
    );
  } else if (process.platform === 'darwin') {
    candidates.push(
      '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
      '/Applications/Chromium.app/Contents/MacOS/Chromium',
      '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    );
  } else {
    candidates.push(
      '/usr/bin/chromium',
      '/usr/bin/chromium-browser',
      '/usr/bin/google-chrome',
      '/snap/bin/chromium',
    );
  }
  // Check puppeteer / playwright cache locations too
  const hfCache = path.join(os.homedir(), '.cache', 'puppeteer');
  if (fs.existsSync(hfCache)) {
    try {
      const stack = [hfCache];
      while (stack.length) {
        const cur = stack.pop();
        for (const ent of fs.readdirSync(cur, { withFileTypes: true })) {
          const full = path.join(cur, ent.name);
          if (ent.isDirectory()) stack.push(full);
          else if (/^(chrome|chrome-headless-shell|chromium)(\.exe)?$/i.test(ent.name)) candidates.unshift(full);
        }
      }
    } catch {}
  }
  for (const p of candidates) {
    if (p && fs.existsSync(p)) return p;
  }
  return undefined;
}

export const EXE = process.env.PLAYWRIGHT_CHROME || process.env.CHROME_PATH || process.env.PUPPETEER_EXECUTABLE_PATH || findSystemChrome();
const angle = process.env.LEMO_ANGLE || (process.platform === 'darwin' ? 'metal' : 'default');
export const ARGS = [
  ...(angle === 'default' ? [] : [`--use-angle=${angle}`]),
  '--no-sandbox',
  '--disable-setuid-sandbox',
  '--enable-gpu',
  '--ignore-gpu-blocklist',
  '--font-render-hinting=none',
  '--force-color-profile=srgb',
];
export const REPO_MOTION_MODULES = path.resolve(__dir, '../../../motion/node_modules');

export const GL_LOST_HELP = 'every frame from then on would come out blank. Either the page has more WebGL canvases than Chrome keeps (16, it drops the oldest),\n' +
  '  or the GPU dropped it: on a virtualised GPU (most cloud VMs and CI runners) Chrome starts WebGL on it and then drops it; run with\n' +
  '  LEMO_ANGLE=swiftshader (software rendering, slower; see core/README.md).';
export const WATCH_GL_LOST = `(() => {
  const own = new WeakSet(), wrapped = new WeakSet(), lost = new Set(), name = c => c && c.id ? 'canvas#' + c.id : 'canvas';
  for (const C of [self.WebGLRenderingContext, self.WebGL2RenderingContext]) if (C) {
    const get = C.prototype.getExtension;
    C.prototype.getExtension = function (n) {
      const x = get.apply(this, arguments), cv = this.canvas;
      if (x && /^webgl_lose_context$/i.test(n) && !wrapped.has(x)) {
        wrapped.add(x); const lose = x.loseContext;
        x.loseContext = function () { own.add(cv); return lose.apply(this, arguments); };
      }
      return x;
    };
  }
  addEventListener('webglcontextlost', e => { if (own.has(e.target)) return; lost.add(e.target); window.__glLost = name(e.target); }, true);
  addEventListener('webglcontextrestored', e => { own.delete(e.target); lost.delete(e.target); window.__glLost = lost.size ? name([...lost][0]) : null; }, true);
})();`;
export const glLost = page => page.evaluate(() => window.__glLost || null);

let warned = false;
export async function warnIfSoftwareGL(page) {
  if (warned) return; warned = true;
  try {
    const r = await page.evaluate(() => {
      const c = document.createElement('canvas'), g = c.getContext('webgl2') || c.getContext('webgl'); if (!g) return null;
      const e = g.getExtension('WEBGL_debug_renderer_info'), name = e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : '';
      g.getExtension('WEBGL_lose_context')?.loseContext(); return String(name);
    });
    if (r && /swiftshader|llvmpipe|software/i.test(r)) console.error(`[note] WebGL runs on software rendering (${r.slice(0, 80)}): 3D/CRT demos will be slow. macOS: LEMO_ANGLE=metal; Linux: needs GPU drivers.`);
  } catch {}
}
