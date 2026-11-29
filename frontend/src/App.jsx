import { useState, useEffect, useRef } from 'react'
import { api, getApiBase, setApiBase } from './api.js'
import { ToastHost, ErrorBoundary, Field, Spinner, useToast } from './ui.jsx'
import Home from './Home.jsx'
import GameplayClipper from './GameplayClipper.jsx'
import Motion from './Motion.jsx'
import ScriptWriter from './ScriptWriter.jsx'
import Offline from './Offline.jsx'
import { YouTubePublishModal } from './YouTubePublishModal.jsx'

function SelfCheck({ health }) {
  const [r, setR] = useState(null), [busy, setBusy] = useState(false), [url, setUrl] = useState('')
  const ctrlRef = useRef(null)
  useEffect(() => () => ctrlRef.current?.abort(), [])

  const runCheck = async () => {
    ctrlRef.current?.abort()
    ctrlRef.current = new AbortController()
    setBusy(true)
    try { setR(await api.selfcheck(url)) }
    catch (e) { setR([{ name: 'Backend', ok: false, detail: e.message, fix: 'Start ClipForge with ./start.ps1 or ./start.sh' }]) }
    setBusy(false)
  }

  return <div className="card">
    <div className="head">
      <div>
        <h2>System Health &amp; Diagnostics</h2>
        <p className="sub" style={{ margin: '2px 0 0' }}>
          Verify FFmpeg, GPU NVENC acceleration, yt-dlp, Deno EJS, live Gemini Vision, Groq STT, and Motion Service.
        </p>
      </div>
      {health && (
        <span className={'pill ' + (health.ok ? 'done' : 'error')}>
          Core: {health.nvenc ? 'NVENC + ' : ''}{health.stt === 'cloud' ? 'Groq STT' : 'Local Whisper'}
        </span>
      )}
    </div>
    <div className="row tight" style={{ alignItems: 'flex-end', marginTop: 10 }}>
      <Field label="Test video link (optional)"><input style={{ minWidth: 260 }} value={url} onChange={e => setUrl(e.target.value)} placeholder="https://youtu.be/…" /></Field>
      <button className="btn" disabled={busy} onClick={runCheck}>{busy ? <><Spinner /> Checking…</> : 'Full System Check'}</button>
    </div>
    {r && <div style={{ marginTop: 14 }}>{r.map(c => (
      <div key={c.name} style={{ padding: '8px 0', borderTop: '1px solid var(--line)' }}>
        <b style={{ color: c.ok ? 'var(--ok)' : 'var(--red)' }}>{c.ok ? '✓' : '✗'}</b>{' '}
        <b>{c.name}</b> <span style={{ color: 'var(--dim)', fontSize: 13 }}>{c.detail}</span>
        {!c.ok && c.fix && <div style={{ color: 'var(--amber)', fontSize: 12.5 }}>→ {c.fix}</div>}
      </div>
    ))}</div>}
  </div>
}

function QuotaMonitor() {
  const toast = useToast()
  const [q, setQ] = useState(() => {
    try {
      const cached = localStorage.getItem('cf_quota_cache')
      return cached ? JSON.parse(cached) : null
    } catch { return null }
  })
  const [busy, setBusy] = useState(false)

  const load = () =>
    api.quota()
      .then(data => {
        setQ(data)
        try { localStorage.setItem('cf_quota_cache', JSON.stringify(data)) } catch {}
      })
      .catch(() => {})

  useEffect(() => {
    load()
    const timer = setInterval(load, 5000)
    return () => clearInterval(timer)
  }, [])

  return (
    <div className="card">
      <div className="head">
        <div>
          <h2>Free-Tier Quota &amp; Rate-Limit Monitor</h2>
          <p className="sub" style={{ margin: 0 }}>
            Multi-key load balancing with 85% auto-swap and 95% $0-bill guard.
            {q?.key_counts && (
              <> · Active: <b style={{ color: 'var(--ok)' }}>{q.key_counts.gemini} Gemini</b> · <b style={{ color: 'var(--ok)' }}>{q.key_counts.groq} Groq</b></>
            )}
          </p>
        </div>
        <div className="row tight">
          <button className="btn ghost sm" onClick={load}>Refresh</button>
          <button
            className="btn ghost sm"
            disabled={busy}
            onClick={async () => {
              setBusy(true)
              try {
                const res = await api.resetQuota()
                setQ(res)
                try { localStorage.setItem('cf_quota_cache', JSON.stringify(res)) } catch {}
                toast('Quota counters reset', 'ok')
              } catch (e) { toast(e.message, 'error') }
              setBusy(false)
            }}
          >
            Reset Counters
          </button>
        </div>
      </div>

      {!q ? <Spinner /> : (
        <div style={{ marginTop: 10, display: 'grid', gap: 8 }}>
          {(q.models || []).map(m => {
            const isStt = m.ash_limit > 0
            const primaryVal = isStt ? m.ash : m.rpd
            const primaryLim = isStt ? m.ash_limit : m.rpd_limit
            const pct = primaryLim > 0 ? Math.min(100, Math.round((primaryVal / primaryLim) * 100)) : 0
            const isCooling = m.cooldown_sec > 0
            const barCol = isCooling || pct >= 95 ? 'var(--red)' : pct >= 85 ? 'var(--amber)' : 'var(--ok)'
            const isGroq = m.provider === 'groq'

            return (
              <div
                key={m.slot || m.id}
                style={{
                  padding: '9px 12px', borderRadius: 9, background: 'var(--panel2)',
                  border: isCooling ? '1px solid var(--red)' : '1px solid var(--line)',
                }}
              >
                <div className="row tight" style={{ justifyContent: 'space-between', alignItems: 'center', fontSize: 13 }}>
                  <div className="row tight" style={{ alignItems: 'center', gap: 8 }}>
                    {m.key_label && (
                      <span className="pill" style={{ background: isGroq ? '#f55036' : '#1a73e8', color: '#fff', fontWeight: 700, fontSize: 11, padding: '2px 7px', borderRadius: 4 }}>
                        {m.key_label}
                      </span>
                    )}
                    <b>{m.name}</b>
                    <span style={{ color: 'var(--dim)', fontSize: 11.5 }}>({m.id})</span>
                  </div>
                  <div className="row tight" style={{ gap: 6, alignItems: 'center' }}>
                    {isStt ? (
                      <>
                        <span className="pill">Hr: {Math.round(m.ash)}s / {m.ash_limit}s</span>
                        <span className="pill">Day: {Math.round(m.asd)}s / {m.asd_limit}s</span>
                      </>
                    ) : (
                      <>
                        <span className="pill">RPM: {m.rpm}/{m.rpm_limit}</span>
                        <span className="pill">RPD: {m.rpd}/{m.rpd_limit}</span>
                      </>
                    )}
                    {isCooling && <span className="pill error">Cooldown {m.cooldown_sec}s</span>}
                  </div>
                </div>
                <div className="bar" style={{ marginTop: 6 }}>
                  <i style={{ width: pct + '%', margin: 0, animation: 'none', background: barCol }} />
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

function Settings({ health, refreshHealth }) {
  const toast = useToast()
  const [v, setV] = useState({}), [base, setBase] = useState(getApiBase())
  const [busy, setBusy] = useState(false)
  const [omni, setOmni] = useState(null)
  const [omniBusy, setOmniBusy] = useState(false)
  const [vs, setVs] = useState(null)
  const [ytSt, setYtSt] = useState(null)
  const [audSt, setAudSt] = useState(null)
  const [docSt, setDocSt] = useState(null)
  const [skillsCount, setSkillsCount] = useState(null)
  const [showYtModal, setShowYtModal] = useState(false)

  const checkGateways = () => {
    api.omnirouteStatus().then(setOmni).catch(() => setOmni({ enabled: false, reachable: false }))
    api.voice.status().then(setVs).catch(() => setVs({ ok: false }))
    api.youtube.status().then(setYtSt).catch(() => setYtSt({ connected: false }))
    api.audio.status().then(setAudSt).catch(() => setAudSt(null))
    api.skills.installed().then(r => setSkillsCount(Array.isArray(r?.skills) ? r.skills.length : null)).catch(() => {})
  }
  useEffect(() => { checkGateways() }, [])

  const CORE_F = [
    ['GEMINI_API_KEY', 'Gemini API Key (Primary AI & Vision)', 'Free key from aistudio.google.com'],
    ['GROQ_API_KEY', 'Groq API Key (216× Whisper STT & Fallback LLM)', 'Free key from console.groq.com'],
    ['VOICESTUDIO_URL', 'VoiceStudio Local URL (optional)', 'Default: http://127.0.0.1:3900'],
  ]
  const ADV_F = [
    ['GEMINI_API_KEYS', 'Extra Gemini Keys (comma-separated)', 'Automatic sequential failover'],
    ['GROQ_API_KEYS', 'Extra Groq Keys (comma-separated)', 'Automatic sequential failover'],
    ['LLM_MODEL', 'Primary Gemini Model', 'Default: gemini-3.5-flash'],
    ['LLM_FAST_MODEL', 'Fast Gemini Model', 'Default: gemini-3.5-flash-lite'],
    ['LLM_BASE_URL', 'Custom OpenAI-Compatible Base URL (optional)', 'e.g. Ollama / LM Studio / local proxy'],
    ['LLM_API_KEY', 'Custom LLM API Key (optional)', 'Used when LLM_BASE_URL is set'],
    ['YTDLP_COOKIES', 'yt-dlp Cookie Source (optional)', 'chrome / edge / firefox or cookies file path'],
    ['WHISPER_MODEL', 'Local Whisper Fallback Model', 'Default: small'],
    ['AUTO_PURGE_CACHE', 'Auto-Purge Temp Cache (1 = ON, 0 = OFF)', 'Default: 1'],
    ['PEXELS_API_KEY', 'Pexels Video API Key (Free 200 req/hr)', 'pexels.com/api'],
    ['PIXABAY_API_KEY', 'Pixabay Video & SFX API Key (Free 5,000 req/hr)', 'pixabay.com/api'],
    ['CEREBRAS_API_KEY', 'Cerebras Free Key (optional overflow)', 'cloud.cerebras.ai'],
    ['MISTRAL_API_KEY', 'Mistral Free Key (optional overflow)', 'console.mistral.ai'],
    ['OPENROUTER_API_KEY', 'OpenRouter Free Key (optional overflow)', 'openrouter.ai'],
  ]

  const aiReady = Boolean(health?.keys?.GEMINI_API_KEY || health?.keys?.GROQ_API_KEY || health?.keys?.LLM_BASE_URL)

  const clearKey = async (k) => {
    try { await api.settings({}, [k]); refreshHealth(); toast(`Cleared ${k}`, 'ok') }
    catch (e) { toast(e.message, 'error') }
  }

  const renderField = ([k, l, h]) => (
    <Field key={k} label={l} hint={h}>
      <div className="row tight" style={{ alignItems: 'center' }}>
        <input
          style={{ flex: 1 }}
          type={k.includes('KEY') ? 'password' : 'text'}
          placeholder={health?.keys?.[k] ? '•••• saved (leave blank to keep)' : ''}
          value={v[k] || ''}
          onChange={e => setV({ ...v, [k]: e.target.value })}
        />
        {health?.keys?.[k] && <button type="button" className="btn ghost sm" onClick={() => clearKey(k)}>Clear</button>}
      </div>
    </Field>
  )

  const toggleOmniRoute = async (enable) => {
    setOmniBusy(true)
    try {
      await api.settings({
        OMNIROUTE_ENABLED: enable ? '1' : '0',
        ...(v.OMNIROUTE_URL ? { OMNIROUTE_URL: v.OMNIROUTE_URL } : {}),
        ...(v.OMNIROUTE_API_KEY ? { OMNIROUTE_API_KEY: v.OMNIROUTE_API_KEY } : {}),
        ...(v.OMNIROUTE_MODEL ? { OMNIROUTE_MODEL: v.OMNIROUTE_MODEL } : {}),
      })
      await refreshHealth()
      const st = await api.omnirouteStatus()
      setOmni(st)
      toast(enable ? 'OmniRoute Gateway enabled' : 'OmniRoute Gateway disabled', 'ok')
    } catch (e) { toast(e.message, 'error') }
    setOmniBusy(false)
  }

  return <>
    <h1>Settings</h1>

    {/* Cross-Device PWA & Portable Env Status */}
    <div className="card">
      <div className="head">
        <div>
          <h2>Cross-Device PWA &amp; Portable Environment</h2>
          <p className="sub" style={{ margin: '2px 0 0' }}>
            Drop <code>.env.local</code> in your project root on any PC and run <code>.\start.ps1</code> (or <code>./start.sh</code>).
            {health?.env_files?.length > 0 && <> · Loaded: <b style={{ color: 'var(--ok)' }}>{health.env_files.join(', ')}</b></>}
          </p>
        </div>
        <button className="btn ghost sm" disabled={busy} onClick={async () => {
          setBusy(true)
          try { await api.reloadEnv(); await refreshHealth(); checkGateways(); toast('Reloaded .env / .env.local', 'ok') }
          catch (e) { toast(e.message, 'error') }
          setBusy(false)
        }}>Reload .env / .env.local</button>
      </div>
      <div style={{ display: 'grid', gap: 8, marginTop: 10, fontSize: 13, color: 'var(--dim)' }}>
        <div>• <b>Another PC (Full Local):</b> <code>git clone …</code> + drop <code>.env.local</code> + run <code>.\start.ps1</code> (auto-installs all tools &amp; deps).</div>
        <div>• <b>Phone / Tablet / Remote Browser (Single HTTPS PWA):</b> Run <code>.\start.ps1 -Share</code> on your host PC and open the printed <code>https://*.trycloudflare.com</code> link!</div>
        <Field label="Remote Backend API URL (leave blank when running on same host / -Share tunnel)">
          <div className="row tight" style={{ alignItems: 'center' }}>
            <input style={{ flex: 1 }} value={base} onChange={e => setBase(e.target.value)} placeholder="Blank for local / tunnel · or https://your-backend.trycloudflare.com" />
            <button type="button" className="btn ghost sm" onClick={() => {
              try {
                const saved = setApiBase(base)
                setBase(saved)
                refreshHealth(true)
                checkGateways()
                toast(saved ? 'Backend URL saved' : 'Using same-origin backend URL', 'ok')
              } catch (err) { toast(err.message, 'error') }
            }}>Apply URL</button>
          </div>
        </Field>
      </div>
    </div>

    {/* Quick Setup Checklist */}
    <div className="card">
      <h2>Quick Setup Checklist</h2>
      <div style={{ display: 'grid', gap: 8, marginTop: 10 }}>
        {[
          { label: 'Gemini API Key connected (AI intelligence)', done: Boolean(health?.keys?.GEMINI_API_KEY), link: 'https://aistudio.google.com/apikey', linkLabel: 'Get free key →' },
          { label: 'Groq STT key connected (216× faster speech-to-text)', done: Boolean(health?.keys?.GROQ_API_KEY), link: 'https://console.groq.com/keys', linkLabel: 'Get free key →' },
          { label: 'NVIDIA NVENC hardware acceleration active', done: Boolean(health?.nvenc), link: null },
          { label: 'Direct YouTube Shorts publishing configured', done: Boolean(ytSt?.connected), link: null },
        ].map(({ label, done, link, linkLabel }) => (
          <div key={label} style={{ display: 'flex', gap: 10, alignItems: 'center', padding: '8px 10px', borderRadius: 8, background: 'var(--panel2)', border: `1px solid ${done ? 'var(--ok)' : 'var(--line)'}` }}>
            <span style={{ color: done ? 'var(--ok)' : 'var(--muted)', fontSize: 16, flex: 'none' }}>{done ? '✓' : '○'}</span>
            <span style={{ flex: 1, fontSize: 13.5 }}>{label}</span>
            {!done && link && <a href={link} target="_blank" rel="noreferrer" className="pill" style={{ color: 'var(--amber)', borderColor: 'var(--amber)' }}>{linkLabel}</a>}
          </div>
        ))}
      </div>
    </div>

    {/* AI Keys */}
    <div className="card">
      <div className="head">
        <h2>AI Keys &amp; Local Voice</h2>
        <div className="row tight" style={{ gap: 6 }}>
          <span className={'pill ' + (health ? (aiReady ? 'done' : 'error') : 'error')}>
            {!health ? 'Backend Offline' : aiReady ? 'AI Ready' : 'Key Needed'}
          </span>
          {health && <span className={'pill ' + (health.nvenc ? 'done' : 'run')}>Encode: {health.nvenc ? 'NVENC GPU' : 'CPU'}</span>}
          <span className={'pill ' + (vs?.ok ? 'done' : '')}>Voice: {vs?.ok ? `VoiceStudio (${vs.voice_count})` : 'Edge-TTS / Kokoro'}</span>
        </div>
      </div>

      {CORE_F.map(renderField)}

      <details className="adv">
        <summary>▸ Advanced Keys &amp; Overflow Providers</summary>
        {ADV_F.map(renderField)}
      </details>

      <div className="row tight" style={{ marginTop: 10 }}>
        <button className="btn" disabled={busy} onClick={async () => {
          setBusy(true)
          try { await api.settings(v); setV({}); await refreshHealth(); checkGateways(); toast('Settings saved', 'ok') }
          catch (e) { toast(e.message, 'error') }
          setBusy(false)
        }}>Save Settings</button>
      </div>
    </div>

    {/* Optional External OmniRoute Gateway */}
    <div className="card">
      <div className="head">
        <div>
          <h2>Optional External OmniRoute Gateway (:20128)</h2>
          <p className="sub" style={{ margin: 0 }}>
            Optional multi-provider proxy pool with automatic fallback to your native keys if offline.
          </p>
        </div>
        <div className="row tight" style={{ gap: 8, alignItems: 'center' }}>
          <span className={'pill ' + (omni?.reachable ? 'done' : omni?.enabled ? 'run' : '')}>
            {omni?.reachable ? `Online (${omni.model_count || 0} models)` : omni?.enabled ? 'Enabled (Fallback active)' : 'Disabled (OFF)'}
          </span>
          <button className={'btn sm ' + (omni?.enabled ? 'ghost' : '')} disabled={omniBusy} onClick={() => toggleOmniRoute(!omni?.enabled)}>
            {omniBusy ? <Spinner /> : omni?.enabled ? 'Disable' : 'Enable OmniRoute'}
          </button>
        </div>
      </div>

      <details className="adv">
        <summary>▸ Configure OmniRoute Endpoint &amp; Model</summary>
        <div className="row">
          <Field label="OmniRoute Base URL" hint="Default: http://127.0.0.1:20128/v1">
            <input value={v.OMNIROUTE_URL ?? ''} onChange={e => setV({ ...v, OMNIROUTE_URL: e.target.value })} placeholder={omni?.url || 'http://127.0.0.1:20128/v1'} />
          </Field>
          <Field label="Model Name">
            <input value={v.OMNIROUTE_MODEL ?? ''} onChange={e => setV({ ...v, OMNIROUTE_MODEL: e.target.value })} placeholder={omni?.model || 'auto'} />
          </Field>
          <Field label="OmniRoute API Key (optional)">
            <input type="password" value={v.OMNIROUTE_API_KEY ?? ''} onChange={e => setV({ ...v, OMNIROUTE_API_KEY: e.target.value })} />
          </Field>
        </div>
        <button className="btn ghost sm" disabled={omniBusy} onClick={async () => {
          setOmniBusy(true)
          try {
            const patch = {}
            if (v.OMNIROUTE_URL) patch.OMNIROUTE_URL = v.OMNIROUTE_URL
            if (v.OMNIROUTE_API_KEY) patch.OMNIROUTE_API_KEY = v.OMNIROUTE_API_KEY
            if (v.OMNIROUTE_MODEL) patch.OMNIROUTE_MODEL = v.OMNIROUTE_MODEL
            if (Object.keys(patch).length) {
              await api.settings(patch)
              setV(p => { const n = { ...p }; delete n.OMNIROUTE_URL; delete n.OMNIROUTE_API_KEY; delete n.OMNIROUTE_MODEL; return n })
            }
            const st = await api.omnirouteStatus()
            setOmni(st)
            toast(st.reachable ? `Connected! ${st.model_count || 0} models active` : 'OmniRoute unreachable on configured port', st.reachable ? 'ok' : 'info')
          } catch (e) { toast(e.message, 'error') }
          setOmniBusy(false)
        }}>Save &amp; Test Connection (:20128)</button>
      </details>
    </div>

    {/* Audio Studio & Dual-Engine Motion Toolkit */}
    <div className="card">
      <div className="head">
        <div>
          <h2>Audio Post-Production &amp; Motion Engines</h2>
          <p className="sub" style={{ margin: 0 }}>
            Inspect FFmpeg + Demucs vocal isolation status, bundled agent skills, and Chromium/HyperFrames rendering pipeline.
          </p>
        </div>
        <div className="row tight" style={{ gap: 6 }}>
          {skillsCount !== null && <span className="pill ok">{skillsCount} Skills Bundled</span>}
          <span className={'pill ' + (audSt?.ffmpeg ? 'done' : '')}>
            Audio: {audSt?.demucs_installed ? 'Demucs v4 + -14 LUFS' : 'Spectral EQ + -14 LUFS'}
          </span>
          <button className="btn sm ghost" onClick={async () => {
            try { setDocSt(await api.m.doctor()); toast('Motion Engine diagnostics updated', 'ok') }
            catch (e) { toast(e.message, 'error') }
          }}>Check Motion Engine</button>
        </div>
      </div>
      {docSt && (
        <div style={{ marginTop: 10, fontSize: 12.5, padding: 10, borderRadius: 8, background: 'var(--panel2)', border: '1px solid var(--line)', color: 'var(--dim)' }}>
          Chrome: <b style={{ color: docSt.chrome ? 'var(--ok)' : 'var(--amber)' }}>{docSt.chrome ? 'Ready' : 'Fallback'}</b> ·
          HyperFrames: <b style={{ color: docSt.hf ? 'var(--ok)' : 'var(--amber)' }}>{docSt.hf ? 'Ready' : 'Fallback'}</b> ·
          Lemo-Core: <b style={{ color: docSt.lemo ? 'var(--ok)' : 'var(--amber)' }}>{docSt.lemo ? 'Ready' : 'Fallback'}</b>
        </div>
      )}
    </div>

    {/* Direct YouTube Shorts Publishing */}
    <div className="card">
      <div className="head">
        <div>
          <h2>Direct YouTube Shorts Publishing (Free Google API)</h2>
          <p className="sub" style={{ margin: 0 }}>
            Connect Google Cloud OAuth2 (or set YOUTUBE_CLIENT_ID / SECRET in .env.local) to publish directly.
          </p>
        </div>
        <div className="row tight" style={{ gap: 8, alignItems: 'center' }}>
          <span className={'pill ' + (ytSt?.connected ? 'done' : '')}>
            {ytSt?.connected ? `Connected: ${ytSt.channel_title}` : 'Not Connected'}
          </span>
          <button className="btn sm ghost" onClick={() => setShowYtModal(true)}>
            {ytSt?.connected ? 'Manage Channel' : 'Connect YouTube Account'}
          </button>
        </div>
      </div>
    </div>

    {showYtModal && <YouTubePublishModal onClose={() => { setShowYtModal(false); checkGateways() }} />}

    <QuotaMonitor />
    <SelfCheck health={health} />
  </>
}

const NAV = [
  ['clipper', 'Gameplay Clipper', '🎮'],
  ['motion', 'Motion Studio & Scriptwriter', '🎬'],
]
const VALID_TABS = new Set(['home', 'settings', ...NAV.map(([k]) => k)])

function mapLegacyHash(raw) {
  const h = (raw || '').replace(/^#/, '')
  if (VALID_TABS.has(h)) return { tab: h, sub: null }
  if (h === 'clip' || h === 'neon') return { tab: 'clipper', sub: null }
  if (h === 'studio' || h === 'reels') return { tab: 'motion', sub: 'reels' }
  if (h === 'script' || h === 'scriptwriter') return { tab: 'motion', sub: 'scriptwriter' }
  return { tab: 'home', sub: null }
}

function extractSharedUrl() {
  try {
    const p = new URLSearchParams(window.location.search)
    const cand = p.get('url') || p.get('text') || ''
    const m = cand.match(/https?:\/\/\S+/)
    return m ? m[0].replace(/[),.;!?'"]+$/, '') : ''
  } catch { return '' }
}

function initialRoute(shared) {
  if (shared) return { tab: 'clipper', sub: 'new' }
  try {
    const qTab = new URLSearchParams(window.location.search).get('tab')
    if (qTab) return mapLegacyHash(qTab)
  } catch {}
  return mapLegacyHash(location.hash)
}

function Shell() {
  const [sharedUrl, setSharedUrl] = useState(() => extractSharedUrl())
  const init = initialRoute(sharedUrl)
  const [tab, setTab] = useState(init.tab)
  const [motionSub, setMotionSub] = useState(init.tab === 'motion' && init.sub ? init.sub : 'reels')
  const [clipperSub, setClipperSub] = useState(init.tab === 'clipper' && init.sub ? init.sub : 'new')
  const [openClipJob, setOpenClipJob] = useState(null)
  const [motionId, setMotionId] = useState(null)
  const [routeSeed, setRouteSeed] = useState({ prompt: '', style: '' })

  useEffect(() => {
    if (sharedUrl && window.location.search) {
      history.replaceState({}, '', `${window.location.pathname}#clipper`)
    }
  }, [sharedUrl])

  const [swUpdateReady, setSwUpdateReady] = useState(false)
  useEffect(() => {
    const onUpdate = () => setSwUpdateReady(true)
    window.addEventListener('sw-update-available', onUpdate)
    return () => window.removeEventListener('sw-update-available', onUpdate)
  }, [])
  const [installPrompt, setInstallPrompt] = useState(null)
  const [showInstall, setShowInstall] = useState(false)

  const [jobs, setJobs] = useState([])
  const [health, setHealth] = useState(null)
  const [offline, setOffline] = useState(false)
  const [offlineFor, setOfflineFor] = useState(0)
  const timer = useRef()

  const refresh = () => api.jobs().then(j => { setJobs(Array.isArray(j) ? j : []); setOffline(false) }).catch(() => setOffline(true))
  const refreshHealth = (clearFirst = false) => {
    if (clearFirst) setHealth(null)
    return api.health().then(h => { setHealth(h); setOffline(false) }).catch(() => { setHealth(null); setOffline(true) })
  }

  useEffect(() => {
    let t
    if (offline) t = setInterval(() => setOfflineFor(p => p + 1), 1000)
    else setOfflineFor(0)
    return () => clearInterval(t)
  }, [offline])

  // Global Keyboard Shortcuts: Ctrl+1 Home, Ctrl+2 Clipper, Ctrl+3 Motion, Ctrl+4 or Ctrl+, Settings
  useEffect(() => {
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey) {
        if (e.key === '1') { e.preventDefault(); navigate('home') }
        else if (e.key === '2') { e.preventDefault(); navigate('clipper') }
        else if (e.key === '3') { e.preventDefault(); navigate('motion') }
        else if (e.key === '4' || e.key === ',') { e.preventDefault(); navigate('settings') }
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  useEffect(() => {
    const onBefore = (e) => { e.preventDefault(); setInstallPrompt(e); setShowInstall(true) }
    const onInstalled = () => setShowInstall(false)
    window.addEventListener('beforeinstallprompt', onBefore)
    window.addEventListener('appinstalled', onInstalled)
    return () => { window.removeEventListener('beforeinstallprompt', onBefore); window.removeEventListener('appinstalled', onInstalled) }
  }, [])

  useEffect(() => { refresh(); refreshHealth() }, [])
  useEffect(() => {
    const onHash = () => {
      const m = mapLegacyHash(location.hash)
      setTab(m.tab)
      setOpenClipJob(null)
      if (m.tab === 'motion' && m.sub) setMotionSub(m.sub)
      if (m.tab === 'clipper' && m.sub) setClipperSub(m.sub)
    }
    addEventListener('hashchange', onHash)
    return () => removeEventListener('hashchange', onHash)
  }, [])
  useEffect(() => {
    const active = jobs.some(j => ['queued', 'running'].includes(j.status))
    clearInterval(timer.current)
    timer.current = setInterval(() => { if (!document.hidden && !openClipJob) refresh() }, active ? 4000 : 25000)
    return () => clearInterval(timer.current)
  }, [jobs.map(j => j.status).join(), openClipJob])

  const navigate = (t, sub = null, targetId = null, extra = null) => {
    const mapped = VALID_TABS.has(t) ? { tab: t, sub } : mapLegacyHash(t)
    setTab(mapped.tab)
    setOpenClipJob(null)
    if (mapped.tab === 'clipper' && mapped.sub) setClipperSub(mapped.sub)
    if (mapped.tab === 'motion' && mapped.sub) setMotionSub(mapped.sub)
    if (mapped.tab === 'motion' && targetId) setMotionId(targetId)
    if (extra && (extra.prompt || extra.style)) {
      setRouteSeed({ prompt: extra.prompt || '', style: extra.style || '' })
    }
    if (location.hash !== '#' + mapped.tab) history.replaceState({}, '', '#' + mapped.tab)
  }

  const openInMotion = (pid) => {
    setMotionId(pid)
    setTab('motion')
    setMotionSub('reels')
    history.replaceState({}, '', '#motion')
  }

  const aiReady = Boolean(health?.keys?.GEMINI_API_KEY || health?.keys?.GROQ_API_KEY || health?.keys?.LLM_BASE_URL)

  if (offline && !health && offlineFor > 15 && tab !== 'settings') {
    return <Offline onRetry={() => { refresh(); refreshHealth() }} onOpenSettings={() => setTab('settings')} />
  }

  return <div className="shell">
    {swUpdateReady && (
      <div
        role="button"
        tabIndex={0}
        style={{
          position: 'fixed', top: showInstall ? 44 : 0, left: 0, right: 0, zIndex: 9999,
          background: '#92400e', color: '#fef3c7', fontSize: 13, fontWeight: 600,
          padding: '8px 16px', display: 'flex', alignItems: 'center',
          justifyContent: 'center', gap: 12, cursor: 'pointer',
        }}
        onClick={() => {
          setSwUpdateReady(false)
          if (window.__cfSwReg?.waiting) {
            window.__cfSwReg.waiting.postMessage({ type: 'SKIP_WAITING' })
          } else {
            navigator.serviceWorker?.getRegistration().then(r => r?.waiting?.postMessage({ type: 'SKIP_WAITING' })).catch(() => {})
          }
        }}
      >
        ⬆ Update available — click to apply &amp; reload
      </div>
    )}
    {showInstall && (
      <div className="pwa-install-bar">
        <span>📱 Install ClipForge as an app on this device</span>
        <div className="row tight">
          <button onClick={() => { installPrompt?.prompt(); setShowInstall(false) }}>Install App</button>
          <button className="dismiss" onClick={() => setShowInstall(false)}>×</button>
        </div>
      </div>
    )}
    <nav className="side" aria-label="Main">
      <div className="logo"><i />ClipForge</div>
      <button className={tab === 'home' ? 'on' : ''} onClick={() => navigate('home')}>
        <span className="nav-ico" aria-hidden>🏠</span>Home
      </button>
      {NAV.map(([k, l, ico]) => (
        <button key={k} className={tab === k ? 'on' : ''} onClick={() => navigate(k)}>
          <span className="nav-ico" aria-hidden>{ico}</span>
          {l}
        </button>
      ))}
      <button className={tab === 'settings' ? 'on' : ''} onClick={() => navigate('settings')}>
        <span className="nav-ico" aria-hidden>⚙️</span>Settings
      </button>
      <div className="pill-row">
        {offline || !health ? (
          <span className="status-dot" style={{ color: 'var(--red)' }}><b style={{ background: 'var(--red)' }} />Backend offline</span>
        ) : <>
          <span className="status-dot"><b style={{ background: aiReady ? 'var(--ok)' : 'var(--amber)' }} />AI {aiReady ? 'Ready' : 'Needs Key'}</span>
          <span className="status-dot"><b style={{ background: health.nvenc ? 'var(--ok)' : 'var(--dim)' }} />{health.nvenc ? 'NVENC GPU' : 'CPU Encode'}</span>
          {health.omniroute_enabled && <span className="status-dot"><b style={{ background: 'var(--accent)' }} />OmniRoute ON</span>}
        </>}
      </div>
    </nav>

    <main className="main">
      {tab === 'home' && (
        <Home
          jobs={jobs}
          onNavigate={navigate}
          onOpenClipJob={jid => { setTab('clipper'); setClipperSub('clips'); setOpenClipJob(jid) }}
        />
      )}

      {tab === 'clipper' && (
        <GameplayClipper
          initialSub={clipperSub}
          initialJobId={openClipJob}
          initialUrl={sharedUrl}
          clearInitial={() => { setOpenClipJob(null); setSharedUrl('') }}
        />
      )}

      {tab === 'motion' && <>
        <div className="subnav" role="tablist">
          <button className={motionSub === 'scriptwriter' ? 'on' : ''} onClick={() => setMotionSub('scriptwriter')}>✍️ AI Script Writer</button>
          <button className={motionSub === 'reels' ? 'on' : ''} onClick={() => setMotionSub('reels')}>🎨 Motion Canvas Studio</button>
        </div>
        {motionSub === 'scriptwriter' && <ScriptWriter initialPrompt={routeSeed.prompt} onOpenInMotion={openInMotion} />}
        {motionSub === 'reels' && (
          <Motion
            initialProjectId={motionId}
            initialPrompt={routeSeed.prompt}
            initialStyle={routeSeed.style}
            clearInitial={() => { setMotionId(null); setRouteSeed({ prompt: '', style: '' }) }}
          />
        )}
      </>}

      {tab === 'settings' && <Settings health={health} refreshHealth={refreshHealth} />}
    </main>
  </div>
}

export default function App() {
  return <ErrorBoundary><ToastHost><Shell /></ToastHost></ErrorBoundary>
}
