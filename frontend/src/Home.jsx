import { useState, useEffect } from 'react'
import { api } from './api.js'
import { Spinner, useToast } from './ui.jsx'

const QUICK_STARTS = [
  {
    id: 'clipper',
    icon: '🎮',
    title: 'Gameplay & Viral Clipper',
    desc: 'Turn YouTube, Twitch, Kick, or local videos into 9:16 shorts with YouTube heatmap mining, Groq Whisper STT, face tracking, 12 caption styles, and YouTube Shorts upload.',
    cta: 'Open Clipper →',
    tab: 'clipper',
    sub: 'new',
  },
  {
    id: 'motion',
    icon: '🎬',
    title: 'Motion Canvas Studio',
    desc: 'Turn any topic brief or script into 1080×1920 animated reels with 24 visual engines (HyperFrames + Lemo-Core Canvas2D), 406 Motion Cards, Edge-TTS/Kokoro voices & SFX.',
    cta: 'Open Motion Studio →',
    tab: 'motion',
    sub: 'reels',
  },
  {
    id: 'scriptwriter',
    icon: '✍️',
    title: 'AI Motion Script Writer',
    desc: 'Generate structured scene-by-scene visual breakdowns with camera cues, SFX triggers, and narration using multi-key Gemini + Groq failover.',
    cta: 'Write Motion Script →',
    tab: 'motion',
    sub: 'scriptwriter',
  },
]

const SAMPLE_PROMPTS = [
  'Turn a GTA gameplay video into 9:16 Hinglish Shorts',
  'Make a 45-second whiteboard explainer reel on AI productivity',
  'Extract viral podcast highlights with face tracking',
  'Render a Vox paper-collage explainer about climate change',
  'Create a dark tech keynote product launch reel',
  'Generate a 60-second mythological story reel in Hindi',
]

export default function Home({ jobs = [], onNavigate, onOpenClipJob }) {
  const toast = useToast()
  const [goal, setGoal] = useState('')
  const [busy, setBusy] = useState(false)
  const [route, setRoute] = useState(null)
  const [recentMotion, setRecentMotion] = useState([])
  const [greeting, setGreeting] = useState('')

  useEffect(() => {
    const h = new Date().getHours()
    setGreeting(h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening')
    api.m.list().then(l => setRecentMotion(Array.isArray(l) ? l.slice(0, 4) : [])).catch(() => {})
  }, [])

  const runRoute = async (textOverride = null) => {
    const q = (textOverride ?? goal).trim()
    if (!q) return
    setBusy(true)
    try {
      const res = await api.skills.route({ prompt: q, has_video: false, video_type: 'none', commercial_mode: true })
      setRoute(res)
    } catch (e) {
      toast(e.message, 'error')
    }
    setBusy(false)
  }

  const launchRoute = () => {
    if (!route?.action) return
    onNavigate(
      route.action.tab || 'clipper',
      route.action.subtab || null,
      null,
      { style: route.action.style || '', prompt: goal.trim() }
    )
  }

  return <>
    <div className="head" style={{ marginBottom: 4 }}>
      <div>
        <h1>
          {greeting}, Creator!{' '}
          {jobs.filter(j => ['queued', 'running'].includes(j.status)).length > 0 && (
            <span className="pill run" style={{ fontSize: 13, verticalAlign: 'middle' }}>
              {jobs.filter(j => ['queued', 'running'].includes(j.status)).length} running
            </span>
          )}
        </h1>
        <p className="sub" style={{ margin: '4px 0 0' }}>
          Pick a studio workflow below or describe what you want to create and jump straight in.
        </p>
      </div>
    </div>

    {/* Smart Intent Bar */}
    <div className="card" style={{ padding: 18 }}>
      <div className="row tight" style={{ alignItems: 'center', gap: 10 }}>
        <input
          style={{ flex: 1, fontSize: 15, padding: '12px 14px' }}
          value={goal}
          onChange={e => setGoal(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && runRoute()}
          placeholder="Describe what you want to create today (e.g. 'Turn a GTA video into Hinglish 9:16 clips')…"
        />
        <button className="btn" disabled={busy || !goal.trim()} onClick={() => runRoute()}>
          {busy ? <Spinner /> : 'Find Best Workflow →'}
        </button>
      </div>
      <div className="row tight" style={{ marginTop: 10, gap: 6, flexWrap: 'wrap' }}>
        {SAMPLE_PROMPTS.map(ex => (
          <button
            key={ex}
            type="button"
            className="btn ghost sm"
            style={{ fontSize: 12, color: 'var(--dim)' }}
            onClick={() => { setGoal(ex); runRoute(ex) }}
          >
            {ex}
          </button>
        ))}
      </div>

      {route && (
        <div style={{ marginTop: 14, padding: 14, borderRadius: 11, background: 'var(--panel2)', border: '1px solid var(--amber)' }}>
          <div className="head" style={{ marginBottom: 6 }}>
            <div className="row tight" style={{ gap: 8, alignItems: 'center' }}>
              <span className="pill ok">Recommended: {route.primary_skill?.name}</span>
              <span className={'pill ' + (route.commercial_safe ? 'done' : 'error')}>{route.license_note}</span>
            </div>
            <button className="btn sm" onClick={launchRoute}>Open Workflow →</button>
          </div>
          <p style={{ fontSize: 13.5, margin: '4px 0 8px' }}>{route.why}</p>
          <div style={{ fontSize: 12, color: 'var(--dim)' }}>
            {(route.chained_skills || []).join('  →  ')}
          </div>
        </div>
      )}
    </div>

    {/* Stats Row */}
    <div className="stat-row">
      <div className="stat"><div className="sv">{jobs.length}</div><div className="sl">Clip Jobs</div></div>
      <div className="stat"><div className="sv">{jobs.filter(j => j.status === 'done').length}</div><div className="sl">Completed</div></div>
      <div className="stat"><div className="sv">{jobs.reduce((s, j) => s + (j.clips || 0), 0)}</div><div className="sl">Clips Made</div></div>
      <div className="stat"><div className="sv">{recentMotion.length}</div><div className="sl">Motion Reels</div></div>
    </div>

    {/* Quick Tip */}
    <div style={{ background: 'var(--panel)', border: '1px solid var(--line)', borderRadius: 12, padding: '14px 18px', marginBottom: 14, display: 'flex', gap: 12, alignItems: 'center' }}>
      <span style={{ fontSize: 22 }}>⚡</span>
      <div>
        <b style={{ fontSize: 14 }}>Portable PWA Ready — Run Anywhere With Your .env.local</b>
        <p style={{ margin: 0, color: 'var(--dim)', fontSize: 13 }}>
          Paste a YouTube/Twitch/Kick link or upload an MP4. ClipForge extracts heatmaps, transcribes via Groq Whisper, tracks faces, burns karaoke captions, and publishes directly to YouTube Shorts.
        </p>
      </div>
    </div>

    {/* Quick-Start Cards */}
    <div className="qgrid">
      {QUICK_STARTS.map(q => (
        <button key={q.id} type="button" className="qcard" onClick={() => onNavigate(q.tab, q.sub)}>
          <div className="qico" aria-hidden>{q.icon}</div>
          <b>{q.title}</b>
          <p>{q.desc}</p>
          <span className="qcta">{q.cta}</span>
        </button>
      ))}
    </div>

    {/* Recent Activity */}
    {(jobs.length > 0 || recentMotion.length > 0) && (
      <div className="card">
        <div className="head">
          <h2>Recent Activity</h2>
          <div className="row tight">
            <button className="btn ghost sm" onClick={() => onNavigate('clipper', 'clips')}>All Clips</button>
            <button className="btn ghost sm" onClick={() => onNavigate('motion', 'reels')}>Motion Reels</button>
          </div>
        </div>
        <div className="jobs" style={{ marginTop: 10 }}>
          {jobs.slice(0, 4).map(j => (
            <div
              key={j.id}
              className="card job"
              role="button"
              tabIndex={0}
              onClick={() => onOpenClipJob(j.id)}
              onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onOpenClipJob(j.id) } }}
            >
              <div className="th" style={{ display: 'grid', placeItems: 'center', fontSize: 22 }}>✂️</div>
              <div style={{ minWidth: 0, flex: 1 }}>
                <div className="trunc"><b>{j.title || j.url || 'Clipped Video'}</b></div>
                <p>
                  <span className={'pill ' + (j.status === 'done' ? 'done' : j.status === 'error' ? 'error' : 'run')}>{j.status}</span>{' '}
                  <span className="pill">{j.clips} clips</span>
                </p>
              </div>
            </div>
          ))}
          {recentMotion.map(m => (
            <div
              key={m.id}
              className="card job"
              role="button"
              tabIndex={0}
              onClick={() => onNavigate('motion', 'reels', m.id)}
              onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onNavigate('motion', 'reels', m.id) } }}
            >
              <div className="th" style={{ display: 'grid', placeItems: 'center', fontSize: 22 }}>✨</div>
              <div style={{ minWidth: 0, flex: 1 }}>
                <div className="trunc"><b>{m.brief}</b></div>
                <p>
                  <span className="pill">{m.status}</span>{' '}
                  <span className="pill">{m.duration}s</span>
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>
    )}
  </>
}
