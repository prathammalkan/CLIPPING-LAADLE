// Open a demo page and wait for window.READY (auto-supports playwright-core OR puppeteer-core fallback).
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';
import { createRequire } from 'module';
import { serve, pageURL } from './serve.mjs';
import { EXE, ARGS, REPO_MOTION_MODULES, warnIfSoftwareGL, WATCH_GL_LOST, GL_LOST_HELP, glLost } from './browser.mjs';

export { GL_LOST_HELP, glLost };
export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const req = createRequire(import.meta.url);
let srv = null;
export async function server() { if (!srv) srv = await serve(ROOT); return srv; }

async function loadDriver() {
  for (const modName of ['playwright-core', 'playwright']) {
    try {
      const resolved = req.resolve(modName, { paths: [ROOT, REPO_MOTION_MODULES] });
      const pw = await import(pathToFileURL(resolved).href);
      if (pw?.chromium) return { kind: 'playwright', lib: pw.chromium };
    } catch {}
  }
  try {
    const resolved = req.resolve('puppeteer-core', { paths: [ROOT, REPO_MOTION_MODULES] });
    const pup = await import(pathToFileURL(resolved).href);
    const p = pup.default || pup;
    if (p?.launch) return { kind: 'puppeteer', lib: p };
  } catch {}
  throw new Error('Neither playwright-core nor puppeteer-core could be resolved. Run setup.ps1 or npm install inside motion/.');
}

function wrapPuppeteerPage(page) {
  return {
    addInitScript: (script) => page.evaluateOnNewDocument(script),
    goto: (url) => page.goto(url, { waitUntil: 'domcontentloaded' }),
    waitForFunction: (fn, arg, opts) => page.waitForFunction(fn, opts, arg),
    evaluate: (fn, ...args) => page.evaluate(fn, ...args),
    screenshot: (opts) => page.screenshot(opts),
    on: (ev, cb) => {
      if (ev === 'console') {
        page.on('console', (m) => cb({ type: () => m.type(), text: () => m.text() }));
      } else if (ev === 'response') {
        page.on('response', (r) => cb({
          status: () => r.status(),
          url: () => r.url(),
          request: () => ({ resourceType: () => r.request().resourceType() }),
        }));
      } else if (ev === 'requestfailed') {
        page.on('requestfailed', (r) => cb({
          url: () => r.url(),
          failure: () => r.failure(),
        }));
      } else {
        page.on(ev, cb);
      }
    },
  };
}

export function requireDemo(dir) {
  if (!dir || dir.startsWith('--')) { console.error('usage: <demo> is the folder that holds index.html'); process.exit(2); }
  if (!fs.existsSync(path.join(dir, 'index.html'))) { console.error(`no index.html in "${dir}": missing index.html`); process.exit(2); }
}

export function takeSize(args) {
  const i = args.indexOf('--size'); if (i < 0) return { w: 1920, h: 1080 };
  const v = args.splice(i, 2)[1] || '', m = /^(\d+)x(\d+)$/.exec(v), w = m && +m[1], h = m && +m[2];
  if (!m || [w, h].some(n => n < 16 || n > 8192 || n % 2)) { console.error(`bad --size "${v}"`); process.exit(2); }
  return { w, h };
}

const warned = new Set();
const FATAL = new Set(['script', 'document']);
let quitting = false;
const browsers = new Set();
async function quit() {
  if (quitting) return new Promise(() => {}); quitting = true;
  process.on('unhandledRejection', () => {}); process.on('uncaughtException', () => {});
  await Promise.race([Promise.all([...browsers].map(b => b.close().catch(() => {}))), new Promise(r => setTimeout(r, 5000))]);
  closeServer(); process.exit(1);
}

export async function openDemo(dir, { w = 1920, h = 1080, q = '', warnings = false, gl = true } = {}) {
  requireDemo(dir);
  const { port } = await server();
  const driver = await loadDriver();
  let browser, page;

  if (driver.kind === 'playwright') {
    try {
      browser = await driver.lib.launch({ executablePath: EXE, args: ARGS });
      browsers.add(browser);
      page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
    } catch (e) {
      // Fallback to puppeteer-core + system Chrome/Edge if Playwright browser binary isn't downloaded yet
      const pupPath = (() => { try { return req.resolve('puppeteer-core', { paths: [ROOT, REPO_MOTION_MODULES] }); } catch { return null; } })();
      if (pupPath && EXE) {
        const pup = await import(pathToFileURL(pupPath).href);
        const pLib = pup.default || pup;
        browser = await pLib.launch({ executablePath: EXE, headless: true, args: ARGS });
        browsers.add(browser);
        const rawPage = await browser.newPage();
        await rawPage.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
        page = wrapPuppeteerPage(rawPage);
      } else {
        throw e;
      }
    }
  } else {
    if (!EXE) {
      throw new Error('No Chromium/Chrome/Edge executable found. Run setup.ps1 or install Chrome/Edge or set PLAYWRIGHT_CHROME.');
    }
    browser = await driver.lib.launch({ executablePath: EXE, headless: true, args: ARGS });
    browsers.add(browser);
    const rawPage = await browser.newPage();
    await rawPage.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
    page = wrapPuppeteerPage(rawPage);
  }

  await page.addInitScript(WATCH_GL_LOST);
  const log = [];
  const note = s => { log.push(s); if (log.length > 8) log.shift(); console.error(s); };
  page.on('console', m => {
    const t = m.text();
    if (m.type() === 'error' && /^Failed to load resource/.test(t)) return;
    if (m.type() === 'error' || (warnings && m.type() === 'warning') || /too many active webgl contexts/i.test(t)) note('[page] ' + t.slice(0, 300));
  });
  const fontsMissing = [];
  page.on('pageerror', e => {
    console.error('[pageerror]', e.message);
    if (fontsMissing.length && /network error/i.test(e.message)) console.error(`  missing font: ${fontsMissing.join(', ')}`);
    quit();
  });
  page.on('response', r => {
    if (r.status() < 400) return;
    const u = r.url(), p = new URL(u).pathname, type = r.request().resourceType();
    if (p === '/favicon.ico') return;
    if (FATAL.has(type)) {
      if (quitting) return;
      note(`[page] ${r.status()} ${u}`);
      quit(); return;
    }
    if (warned.has(u)) return; warned.add(u);
    if (type === 'font') fontsMissing.push(p);
    else note(`[page] optional file missing: ${u} (${r.status()})`);
  });
  page.on('requestfailed', r => { if (!/favicon/.test(r.url()) && r.failure()?.errorText !== 'net::ERR_ABORTED') note(`[page] request failed ${r.url()} (${r.failure()?.errorText})`); });
  try { await page.goto(pageURL(ROOT, port, dir) + (q ? '?' + q : '')); }
  catch (e) { if (quitting) await quit(); console.error(`the page didn't load: ${e.message.split('\n')[0]}`); await quit(); }
  const t0 = Date.now();
  try { await page.waitForFunction(() => window.READY === true, null, { timeout: 180000 }); }
  catch (e) { if (quitting) await quit(); console.error(`window.READY timeout after ${((Date.now() - t0) / 1000).toFixed(0)}s: ${e.message.split('\n')[0]}`); await quit(); }
  const lost = gl && await glLost(page);
  if (lost) {
    console.error(`the WebGL context (${lost}) was lost: ${GL_LOST_HELP}`);
    await quit();
  }
  await warnIfSoftwareGL(page);
  return { browser, page };
}
export function closeServer() { if (srv) srv.server.close(); }
