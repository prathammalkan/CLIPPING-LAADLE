import { useState, useEffect, useRef, useCallback } from 'react'
import { api, mediaUrl, downloadUrl, getApiBase } from './api.js'
import { CAPTION_STYLES, HOOK_STYLES, FACECAM_POSITIONS, CLIP_MODES } from './constants.js'
import { Field, Spinner, useToast } from './ui.jsx'
import { SafeZoneOverlay, SafeZoneToggle } from './SafeZoneOverlay.jsx'
import { YouTubePublishModal } from './YouTubePublishModal.jsx'

const LAYOUTS = {
  timely: { label: 'Timely Creation Layout', desc: 'Top facecam + blurred wings + 3:4 gameplay + yellow karaoke', icon: '🔥' },
  split:  { label: 'Facecam + Gameplay',     desc: 'Top facecam strip + 3:4 gameplay stacked cleanly', icon: '🎮' },
  blur:   { label: 'Blur Background',        desc: 'Full-screen blurred backdrop + centered video', icon: '🌫' },
  face:   { label: 'AI Face Tracking',       desc: 'Active-speaker 30fps smoothed camera follow', icon: '👤' },
  crop:   { label: 'Full Center Crop',       desc: 'Edge-to-edge 9:16 fill crop', icon: '📐' },
}

const LANGS = { hinglish: 'Pure Hinglish', en: 'Pure English', hi: 'Hindi (Devanagari)', auto: 'Auto-detect' }
const ACCURACY = {
  fast:       { label: 'Fast (Groq / Whisper small)', desc: 'Ultra-fast cloud Groq STT or local small fallback' },
  accurate:   { label: 'Accurate (large-v3-turbo)',   desc: 'High accuracy for Hindi/Hinglish & noisy audio' },
  best_hindi: { label: 'Best Hindi (large-v3)',       desc: 'Maximum Hindi accuracy locally when Groq is offline' },
}

// ─── Clip Card ───────────────────────────────────────────────────────────────

function NeonClipCard({ clip, jid, jobOpts, onUpdated, onPublish }) {
  const toast = useToast()
  const [playing, setPlaying] = useState(false)
  const [showSafe, setShowSafe] = useState(() => {
    try { return localStorage.getItem('cf_safezone_on') === '1' } catch { return false }
  })
  const [safePlat, setSafePlat] = useState(() => {
    try { return localStorage.getItem('cf_safezone_plat') || 'all' } catch { return 'all' }
  })
  const [editOpen, setEditOpen] = useState(false)
  const [reBusy, setReBusy] = useState(false)
  const [reStyle, setReStyle] = useState(clip.caption_style || jobOpts?.caption_style || 'timely')
  const [reLayout, setReLayout] = useState(clip.layout || jobOpts?.layout || 'timely')
  const [reLang, setReLang] = useState(clip.caption_lang || jobOpts?.caption_lang || 'hinglish')
  const [reFacecam, setReFacecam] = useState(clip.facecam_pos || jobOpts?.facecam_pos || 'top-right')
  const [reHook, setReHook] = useState(clip.hook || '')
  const [copied, setCopied] = useState(false)
  const [enhBusy, setEnhBusy] = useState('')
  const [cleanPath, setCleanPath] = useState('')
  const vidRef = useRef(null)
  const copyTimer = useRef(null)

  useEffect(() => () => clearTimeout(copyTimer.current), [])
  useEffect(() => {
    if (!editOpen) {
      setReStyle(clip.caption_style || jobOpts?.caption_style || 'timely')
      setReLayout(clip.layout || jobOpts?.layout || 'timely')
      setReLang(clip.caption_lang || jobOpts?.caption_lang || 'hinglish')
      setReFacecam(clip.facecam_pos || jobOpts?.facecam_pos || 'top-right')
      setReHook(clip.hook || '')
    }
  }, [clip.caption_style, clip.layout, clip.caption_lang, clip.facecam_pos, clip.hook, jobOpts?.caption_style, jobOpts?.layout, jobOpts?.caption_lang, jobOpts?.facecam_pos, editOpen])

  const togglePlay = () => {
    if (!vidRef.current) return
    if (playing) { vidRef.current.pause(); setPlaying(false) }
    else { vidRef.current.play().catch(() => {}); setPlaying(true) }
  }

  const toggleApprove = async () => {
    try {
      const r = await api.neon.approve(jid, clip.id)
      onUpdated && onUpdated()
      toast(r.approved ? 'Clip approved' : 'Approval removed', 'ok')
    } catch (e) { toast(e.message, 'error') }
  }

  const copyLink = async () => {
    const abs = new URL(mediaUrl(clip.file), window.location.origin).href
    try {
      await navigator.clipboard.writeText(abs)
      setCopied(true)
      clearTimeout(copyTimer.current)
      copyTimer.current = setTimeout(() => setCopied(false), 1500)
      toast('Clip URL copied', 'ok')
    } catch { toast(abs, 'info') }
  }

  const triggerRerender = async () => {
    setReBusy(true)
    try {
      const fd = new FormData()
      fd.append('caption_style', reStyle)
      fd.append('layout', reLayout)
      fd.append('caption_lang', reLang)
      fd.append('facecam_pos', reFacecam)
      fd.append('hook', reHook.trim())
      fd.append('hook_on', reHook.trim() ? 'true' : 'false')
      await api.neon.rerender(jid, clip.id, fd)
      toast('Re-rendering clip…', 'ok')
      setEditOpen(false)
      onUpdated && onUpdated(true)
    } catch (e) { toast(e.message, 'error') }
    setReBusy(false)
  }

  const runAudioPolish = async (mode) => {
    setEnhBusy(mode)
    try {
      const r = mode === 'enhance'
        ? await api.audio.enhance(clip.file, true)
        : await api.audio.isolateVocals(clip.file, true)
      const outUrl = r.video_url || r.audio_url || ''
      setCleanPath(outUrl)
      toast(mode === 'enhance' ? 'Studio audio enhanced (-14 LUFS) ready!' : 'Vocals isolated & remuxed!', 'ok')
    } catch (e) { toast(e.message, 'error') }
    setEnhBusy('')
  }

  const scorePct = clip.score ? Math.round(clip.score > 1 ? clip.score : clip.score * 100) : 0

  return (
    <div style={{
      background: 'var(--panel2)',
      border: `1.5px solid ${clip.approved ? 'var(--ok)' : 'var(--line)'}`,
      borderRadius: 14,
      overflow: 'hidden',
      display: 'flex',
      flexDirection: 'column',
      width: 248,
      flex: 'none',
    }}>
      {/* 9:16 Video Preview */}
      <div
        style={{ position: 'relative', width: 248, height: 440, background: '#000', cursor: 'pointer' }}
        onClick={togglePlay}
      >
        <video
          ref={vidRef}
          src={mediaUrl(cleanPath || clip.file)}
          poster={clip.poster ? mediaUrl(clip.poster) : undefined}
          style={{ width: '100%', height: '100%', objectFit: 'cover' }}
          onEnded={() => setPlaying(false)}
          onPause={() => setPlaying(false)}
          onPlay={() => setPlaying(true)}
          controls={playing}
          playsInline
          preload="metadata"
        />
        <SafeZoneOverlay platform={safePlat} show={showSafe} />
        {!playing && (
          <div style={{ position: 'absolute', inset: 0, display: 'grid', placeItems: 'center', background: 'rgba(0,0,0,0.32)' }}>
            <div style={{ width: 50, height: 50, borderRadius: '50%', background: 'rgba(255,255,255,0.16)', backdropFilter: 'blur(8px)', display: 'grid', placeItems: 'center', fontSize: 20 }}>▶</div>
          </div>
        )}
        {scorePct > 0 && (
          <div style={{ position: 'absolute', top: 8, left: 8, background: 'rgba(0,0,0,0.78)', color: 'var(--ok)', fontSize: 11, fontWeight: 700, padding: '2px 8px', borderRadius: 99, border: '1px solid var(--ok)' }}>
            {scorePct}% viral
          </div>
        )}
        {clip.status === 'running' && (
          <div style={{ position: 'absolute', top: 8, right: 8, background: 'rgba(0,0,0,0.8)', color: 'var(--amber)', fontSize: 11, fontWeight: 700, padding: '2px 8px', borderRadius: 99 }}>
            <Spinner /> updating
          </div>
        )}
        <div style={{ position: 'absolute', bottom: 8, right: 8, background: 'rgba(0,0,0,0.78)', color: '#fff', fontSize: 11, fontWeight: 700, padding: '2px 7px', borderRadius: 5 }}>
          {Math.round(clip.duration)}s
        </div>
      </div>

      {/* Info + Actions */}
      <div style={{ padding: '10px 11px 12px', display: 'flex', flexDirection: 'column', gap: 8, flex: 1 }}>
        <div style={{ fontSize: 12.5, fontWeight: 650, color: 'var(--ink)', lineHeight: 1.3 }}>
          {(clip.title || `Clip at ${Math.round(clip.start)}s`).slice(0, 62)}
        </div>
        {clip.why && (
          <div style={{ fontSize: 11, color: 'var(--dim)', lineHeight: 1.35 }}>
            {clip.why.slice(0, 88)}
          </div>
        )}

        <div className="row tight" style={{ gap: 5, flexWrap: 'wrap' }}>
          <button className={'btn sm ' + (clip.approved ? 'ok' : 'ghost')} style={{ flex: 1, fontSize: 11.5 }} onClick={toggleApprove}>
            {clip.approved ? '✓ Approved' : '✓ Approve'}
          </button>
          <button
            className={'btn sm ' + (showSafe ? 'ok' : 'ghost')}
            style={{ fontSize: 11.5 }}
            aria-label="Toggle TikTok Reels Shorts safe zone guides"
            onClick={() => setShowSafe(s => { const n = !s; try { localStorage.setItem('cf_safezone_on', n ? '1' : '0') } catch {}; return n })}
            title="Toggle TikTok/Reels/Shorts safe-zone guide"
          >
            🛡
          </button>
          <button
            className={'btn sm ghost ' + (copied ? 'copied' : '')}
            style={{ fontSize: 11.5 }}
            aria-label="Copy clip video URL"
            onClick={copyLink}
            title="Copy direct MP4 URL"
          >
            🔗
          </button>
        </div>

        {showSafe && (
          <SafeZoneToggle platform={safePlat} setPlatform={setSafePlat} show={showSafe} setShow={setShowSafe} />
        )}

        <div className="row tight" style={{ gap: 5 }}>
          <a className="btn ghost sm" style={{ flex: 1, fontSize: 11.5 }} href={downloadUrl(cleanPath || clip.file, `clip_${clip.id}.mp4`)}>
            ⬇ MP4
          </a>
          <button className="btn ghost sm" style={{ fontSize: 11.5 }} onClick={() => setEditOpen(o => !o)}>
            🎨 Style
          </button>
          <button className="btn ok sm" style={{ flex: 1, fontSize: 11.5 }} onClick={() => onPublish({ ...clip, file: cleanPath || clip.file })}>
            ▶ Shorts
          </button>
        </div>

        {editOpen && (
          <div style={{ marginTop: 4, padding: 8, background: 'var(--panel3)', borderRadius: 8, border: '1px solid var(--line)', display: 'grid', gap: 6 }}>
            <select value={reStyle} onChange={e => setReStyle(e.target.value)} style={{ fontSize: 11.5, padding: '5px 7px' }}>
              {Object.entries(CAPTION_STYLES).map(([k, v]) => <option key={k} value={k}>{v[2]} — {v[3]}</option>)}
            </select>
            <select value={reLayout} onChange={e => setReLayout(e.target.value)} style={{ fontSize: 11.5, padding: '5px 7px' }}>
              {Object.entries(LAYOUTS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
            </select>
            <select value={reLang} onChange={e => setReLang(e.target.value)} style={{ fontSize: 11.5, padding: '5px 7px' }}>
              {Object.entries(LANGS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <select value={reFacecam} onChange={e => setReFacecam(e.target.value)} style={{ fontSize: 11.5, padding: '5px 7px' }}>
              {Object.entries(FACECAM_POSITIONS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <input value={reHook} onChange={e => setReHook(e.target.value)} placeholder="Hook banner text (blank removes)" style={{ fontSize: 11.5, padding: '5px 7px' }} />
            <button className="btn sm" disabled={reBusy} onClick={triggerRerender}>
              {reBusy ? <><Spinner /> Queuing…</> : 'Apply & Re-render'}
            </button>
            <div className="row tight" style={{ gap: 4 }}>
              <button className="btn ghost sm" style={{ flex: 1, fontSize: 11 }} disabled={!!enhBusy} onClick={() => runAudioPolish('enhance')}>
                {enhBusy === 'enhance' ? <Spinner /> : '🎙 Denoise'}
              </button>
              <button className="btn ghost sm" style={{ flex: 1, fontSize: 11 }} disabled={!!enhBusy} onClick={() => runAudioPolish('isolate')}>
                {enhBusy === 'isolate' ? <Spinner /> : '🎵 Isolate'}
              </button>
              {cleanPath && (
                <button className="btn ghost sm" style={{ fontSize: 11 }} onClick={() => setCleanPath('')}>Orig</button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

// ─── Job Row ──────────────────────────────────────────────────────────────────

function NeonJobRow({ job, onOpen, onDelete }) {
  const toast = useToast()
  const [delBusy, setDelBusy] = useState(false)

  const handleDelete = async (e) => {
    e.stopPropagation()
    if (!confirm('Delete this clip job and all its rendered clips?')) return
    setDelBusy(true)
    try {
      await api.neon.del(job.id)
      onDelete(job.id)
    } catch (err) {
      toast(err.message, 'error')
    }
    setDelBusy(false)
  }

  return (
    <div
      className="card job"
      role="button"
      tabIndex={0}
      onClick={() => onOpen(job.id)}
      onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onOpen(job.id) } }}
      style={{ cursor: 'pointer', display: 'flex', gap: 12, alignItems: 'center', padding: '12px 14px' }}
    >
      <div style={{
        width: 44, height: 78, borderRadius: 8, flex: 'none', overflow: 'hidden',
        background: 'var(--panel3)', display: 'grid', placeItems: 'center',
      }}>
        {job.poster
          ? <img src={mediaUrl(job.poster)} alt="" style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
          : <span style={{ fontSize: 20 }}>⚡</span>
        }
      </div>

      <div style={{ flex: 1, minWidth: 0 }}>
        <div className="trunc" style={{ fontWeight: 600, fontSize: 13.5 }}>
          {job.title || (job.url ? decodeURIComponent(job.url).slice(0, 60) : 'Uploaded video')}
        </div>
        <div style={{ display: 'flex', gap: 6, alignItems: 'center', marginTop: 4, flexWrap: 'wrap' }}>
          <span className={'pill ' + (job.status === 'done' ? 'done' : job.status === 'error' ? 'error' : 'run')}>
            {job.status}
          </span>
          {job.clips?.length > 0 && <span className="pill">{job.clips.length} clips</span>}
          {job.status === 'running' && (
            <div className="bar" style={{ width: 80, flex: 'none' }}>
              <i style={{ width: job.progress + '%', margin: 0, animation: 'none', background: 'var(--accent)', transition: 'width 0.5s' }} />
            </div>
          )}
          {job.log_tail && <span className="trunc" style={{ fontSize: 11.5, color: 'var(--dim)', maxWidth: 360 }}>{job.log_tail}</span>}
        </div>
      </div>

      <button
        className="btn ghost sm"
        style={{ flex: 'none', color: 'var(--red)' }}
        aria-label="Delete clip job"
        disabled={delBusy}
        onClick={handleDelete}
      >
        {delBusy ? <Spinner /> : '✕'}
      </button>
    </div>
  )
}

// ─── Job Detail + YouTube SEO & Thumbnail Kit ─────────────────────────────────

function NeonJobDetail({ jobId, onBack }) {
  const toast = useToast()
  const [job, setJob] = useState(null)
  const [logs, setLogs] = useState([])
  const [sseKey, setSseKey] = useState(0)
  const [publishClip, setPublishClip] = useState(null)
  const [seo, setSeo] = useState(null)
  const [seoBusy, setSeoBusy] = useState(false)
  const [thumb, setThumb] = useState({ clip: '', t: 2, text: '', url: '' })
  const [thumbBusy, setThumbBusy] = useState(false)
  const logRef = useRef(null)

  const load = useCallback(async (restartSse = false) => {
    try {
      const j = await api.neon.job(jobId)
      setJob(j)
      if (j.clips?.[0]?.id) {
        setThumb(p => p.clip ? p : { ...p, clip: j.clips[0].id })
      }
      if (restartSse) setSseKey(k => k + 1)
    } catch (err) {
      toast(err.message, 'error')
    }
  }, [jobId])

  const hasActive = !job || !['done', 'error'].includes(job.status) || Boolean(job.clips?.some(c => c.status === 'running'))

  useEffect(() => {
    load()
  }, [jobId, load])

  useEffect(() => {
    if (!hasActive) return
    const base = getApiBase()
    const es = new EventSource(`${base}/api/neon/jobs/${jobId}/events`)
    es.onmessage = (e) => {
      if (!e.data) return
      try {
        const msg = JSON.parse(e.data)
        if (msg.type === 'log' && msg.msg) setLogs(l => (l[l.length - 1] === msg.msg ? l : [...l.slice(-250), msg.msg]))
        else if (msg.type === 'progress') load()
        else if (msg.type === 'done') { es.close(); load() }
      } catch {
        if (e.data.trim()) setLogs(l => [...l.slice(-250), e.data])
      }
    }
    es.addEventListener('end', () => { es.close(); load() })
    es.onerror = () => { es.close(); load() }

    const timer = setInterval(load, 4000)
    return () => { clearInterval(timer); es.close() }
  }, [jobId, hasActive, sseKey, load])

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight
  }, [logs])

  const handleRetry = async () => {
    try {
      setLogs([])
      await api.neon.retry(jobId)
      toast('Retrying job…', 'ok')
      load(true)
    } catch (e) { toast(e.message, 'error') }
  }

  if (!job) return <div style={{ padding: 32, textAlign: 'center' }}><Spinner /> Loading…</div>

  return (
    <>
      <div className="head" style={{ marginBottom: 16 }}>
        <div>
          <button className="btn ghost sm" onClick={onBack}>← Back to All Clips</button>
          <h2 style={{ marginTop: 8 }}>
            {job.title || (job.url ? decodeURIComponent(job.url).slice(0, 75) : 'Uploaded file')}
          </h2>
          <div style={{ display: 'flex', gap: 8, marginTop: 6, alignItems: 'center', flexWrap: 'wrap' }}>
            <span className={'pill ' + (job.status === 'done' ? 'done' : job.status === 'error' ? 'error' : 'run')}>
              {job.status}
            </span>
            {job.clips?.length > 0 && <span className="pill">{job.clips.length} clips</span>}
            {job.duration && <span className="pill">{Math.round(job.duration)}s source</span>}
            {job.status === 'running' && (
              <div className="bar" style={{ width: 120, flex: 'none' }}>
                <i style={{ width: job.progress + '%', margin: 0, animation: 'none', background: 'var(--accent)', transition: 'width 0.5s' }} />
              </div>
            )}
          </div>
        </div>
        {job.status === 'error' && (
          <button className="btn" onClick={handleRetry}>↻ Retry Job</button>
        )}
      </div>

      {job.error && (
        <div className="card" style={{ borderColor: 'var(--red)', background: 'var(--red-soft)', marginBottom: 16 }}>
          <b style={{ color: 'var(--red)' }}>✗ Error</b>
          <p style={{ margin: '4px 0 0', fontSize: 13, color: 'var(--ink)' }}>{job.error}</p>
        </div>
      )}

      {job.clips?.length > 0 && (
        <div className="card">
          <div className="head" style={{ marginBottom: 12 }}>
            <h2>🎬 {job.clips.length} Clip{job.clips.length !== 1 ? 's' : ''} Ready</h2>
            <a className="btn" href={api.neon.downloadUrl(jobId)} download>
              ⬇ Download All (ZIP)
            </a>
          </div>
          <div style={{ display: 'flex', gap: 14, overflowX: 'auto', paddingBottom: 8 }}>
            {job.clips.map(clip => (
              <NeonClipCard
                key={clip.id}
                clip={clip}
                jid={jobId}
                jobOpts={job}
                onUpdated={load}
                onPublish={setPublishClip}
              />
            ))}
          </div>
        </div>
      )}

      {job.status === 'done' && job.clips?.length > 0 && (
        <details className="adv">
          <summary>▸ YouTube SEO Kit &amp; 1280×720 Thumbnail Generator</summary>
          <div style={{ display: 'grid', gap: 14, marginTop: 10 }}>
            <div>
              <button className="btn sm" disabled={seoBusy} onClick={async () => {
                setSeoBusy(true)
                try { setSeo(await api.neon.studio(jobId)) } catch (e) { toast(e.message, 'error') }
                setSeoBusy(false)
              }}>
                {seoBusy ? <><Spinner /> Generating SEO Kit…</> : '✨ Generate Viral Titles, Hooks & Chapters'}
              </button>
              {seo && (
                <div style={{ marginTop: 12, display: 'grid', gap: 10 }}>
                  {seo.titles?.length > 0 && (
                    <div>
                      <b>Title Ideas:</b>
                      <ul style={{ margin: '6px 0', paddingLeft: 20, fontSize: 13 }}>{seo.titles.map((t, i) => <li key={i}>{t}</li>)}</ul>
                    </div>
                  )}
                  {seo.thumbnail_texts?.length > 0 && (
                    <div className="row tight" style={{ flexWrap: 'wrap' }}>
                      {seo.thumbnail_texts.map((x, i) => (
                        <button key={i} className="btn ghost sm" onClick={() => setThumb(p => ({ ...p, text: x }))}>{x}</button>
                      ))}
                    </div>
                  )}
                  <textarea rows={5} readOnly value={
                    (seo.description || '') + '\n\n' +
                    (seo.chapters || []).map(c => `${c.time} ${c.title}`).join('\n') + '\n\n' +
                    (seo.tags || []).map(t => '#' + String(t).replace(/^#+/, '').replace(/\s+/g, '')).join(' ')
                  } />
                </div>
              )}
            </div>

            <div style={{ borderTop: '1px solid var(--line)', paddingTop: 12 }}>
              <h3 style={{ marginBottom: 8 }}>Thumbnail Maker (1280×720)</h3>
              <div className="row">
                <Field label="Clip">
                  <select value={thumb.clip} onChange={e => setThumb(p => ({ ...p, clip: e.target.value }))}>
                    {job.clips.map(c => <option key={c.id} value={c.id}>{c.title || c.id}</option>)}
                  </select>
                </Field>
                <Field label="Second in clip">
                  <input type="number" step="0.5" min="0" value={thumb.t} onChange={e => setThumb(p => ({ ...p, t: +e.target.value }))} />
                </Field>
                <Field label="Hook text overlay">
                  <input value={thumb.text} onChange={e => setThumb(p => ({ ...p, text: e.target.value }))} placeholder="3-WORD HOOK…" />
                </Field>
              </div>
              <button className="btn ghost sm" disabled={thumbBusy || !thumb.clip} onClick={async () => {
                setThumbBusy(true)
                try {
                  const res = await api.neon.thumbnail(jobId, thumb.clip, thumb.t, thumb.text)
                  setThumb(p => ({ ...p, url: res.url }))
                  toast('Thumbnail rendered', 'ok')
                } catch (e) { toast(e.message, 'error') }
                setThumbBusy(false)
              }}>
                {thumbBusy ? <><Spinner /> Rendering…</> : 'Make 1280×720 Thumbnail'}
              </button>
              {thumb.url && (
                <div style={{ marginTop: 10 }}>
                  <img src={mediaUrl(thumb.url)} alt="Generated thumbnail" style={{ width: '100%', maxWidth: 420, borderRadius: 10, display: 'block' }} />
                  <p style={{ marginTop: 6 }}><a className="pill" href={downloadUrl(thumb.url, `thumb_${thumb.clip}.jpg`)}>Download JPG</a></p>
                </div>
              )}
            </div>
          </div>
        </details>
      )}

      {(job.status === 'running' || job.status === 'queued' || logs.length > 0) && (
        <div className="card">
          <h3>Processing Log</h3>
          <div
            ref={logRef}
            style={{
              marginTop: 8, background: 'var(--panel3)', borderRadius: 8,
              padding: '10px 14px', fontSize: 12, fontFamily: 'monospace',
              maxHeight: 220, overflowY: 'auto', color: 'var(--dim)', lineHeight: 1.7,
            }}
          >
            {logs.length === 0 && job.status === 'queued' && <div><Spinner /> Queued — waiting for slot…</div>}
            {logs.map((l, i) => (
              <div key={i} style={{ color: l.includes('✅') || l.includes('🎉') ? 'var(--ok)' : l.includes('⚠️') ? 'var(--amber)' : l.includes('❌') ? 'var(--red)' : 'var(--dim)' }}>
                {l}
              </div>
            ))}
            {job.status === 'running' && <div><Spinner /> Processing…</div>}
          </div>
        </div>
      )}

      {publishClip && (
        <YouTubePublishModal
          videoPath={publishClip.file}
          defaultTitle={publishClip.title || publishClip.hook || 'Viral Short'}
          onClose={() => setPublishClip(null)}
        />
      )}
    </>
  )
}

// ─── New Clip Job Form ────────────────────────────────────────────────────────

function NeonNewJob({ onCreated, initialUrl = '', clearInitial = null }) {
  const toast = useToast()
  const fileRef = useRef(null)
  const [url, setUrl] = useState(initialUrl)
  const [file, setFile] = useState(null)
  const [dragging, setDragging] = useState(false)
  const [busy, setBusy] = useState(false)
  const [opts, setOpts] = useState({
    count: 3,
    min_s: 30,
    max_s: 60,
    layout: 'timely',
    caption_style: 'timely',
    lang: 'hinglish',
    accuracy: 'fast',
    mode: 'fast',
    facecam_pos: 'top-right',
    hook_on: false,
    hook_style: 'pill',
    sfx_on: true,
  })

  useEffect(() => {
    if (initialUrl) {
      setUrl(initialUrl)
      clearInitial && clearInitial()
    }
  }, [initialUrl, clearInitial])

  const set = (k, v) => setOpts(p => {
    const next = { ...p, [k]: v }
    if (k === 'min_s' && next.max_s < v) next.max_s = Math.min(90, v)
    if (k === 'max_s' && next.min_s > v) next.min_s = Math.max(10, v)
    return next
  })

  const handleDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    const f = e.dataTransfer.files[0]
    const isVid = f && (f.type.startsWith('video/') || /\.(mp4|mov|mkv|webm|avi|m4v)$/i.test(f.name || ''))
    if (isVid) { setFile(f); setUrl('') }
    else if (f) toast('Please drop a valid video file (.mp4, .mov, .mkv, .webm)', 'error')
  }

  const go = async () => {
    if (!url.trim() && !file) { toast('Enter a URL or upload a video file', 'error'); return }
    setBusy(true)
    try {
      const fd = new FormData()
      if (file) fd.append('file', file)
      else fd.append('url', url.trim())
      Object.entries(opts).forEach(([k, v]) => fd.append(k, String(v)))
      const job = await api.neon.create(fd)
      toast('Clip job started!', 'ok')
      onCreated(job.id)
    } catch (err) {
      toast(err.message, 'error')
    }
    setBusy(false)
  }

  const previewStyle = CAPTION_STYLES[opts.caption_style] || CAPTION_STYLES.timely

  return (
    <>
      <div className="head" style={{ marginBottom: 4 }}>
        <div>
          <h1>⚡ Gameplay &amp; Viral Clipper</h1>
          <p className="sub" style={{ margin: '4px 0 0' }}>
            YouTube Heatmap + Groq Whisper STT + AI Viral Hooks + 9:16 Reframe &amp; Karaoke Captions.
          </p>
        </div>
      </div>

      {/* Quick Presets */}
      <div className="card">
        <div className="head" style={{ marginBottom: 8 }}>
          <h2>Quick Presets</h2>
          <span className="pill">1-Click Templates</span>
        </div>
        <div className="row tight" style={{ flexWrap: 'wrap' }}>
          <button className="btn ok sm" onClick={() => setOpts(p => ({ ...p, layout: 'timely', caption_style: 'timely', count: 3, facecam_pos: 'top-right', lang: 'hinglish', accuracy: 'fast', mode: 'fast' }))}>
            🔥 Timely Creation (Hinglish)
          </button>
          <button className="btn ghost sm" onClick={() => setOpts(p => ({ ...p, layout: 'timely', caption_style: 'timely', count: 3, facecam_pos: 'top-right', lang: 'en', accuracy: 'fast', mode: 'fast' }))}>
            🎮 Gaming (English)
          </button>
          <button className="btn ghost sm" onClick={() => setOpts(p => ({ ...p, layout: 'face', caption_style: 'hormozi', count: 5, accuracy: 'accurate', lang: 'auto', mode: 'deep', hook_on: true }))}>
            🎙 Podcast / Talking Head (AI Hooks + Face Track)
          </button>
          <button className="btn ghost sm" onClick={() => setOpts(p => ({ ...p, layout: 'blur', caption_style: 'clean', count: 4, accuracy: 'fast', lang: 'en', mode: 'deep' }))}>
            📚 Tutorial Clean
          </button>
        </div>
      </div>

      {/* Video Input */}
      <div className="card">
        <Field label="Video link (YouTube, Twitch, Kick)">
          <input
            value={url}
            onChange={e => { setUrl(e.target.value); setFile(null) }}
            placeholder="https://youtu.be/… or https://www.youtube.com/watch?v=…"
            style={{ fontSize: 14, padding: '10px 12px' }}
          />
        </Field>

        <div style={{ textAlign: 'center', margin: '8px 0', color: 'var(--muted)', fontSize: 13 }}>— or —</div>

        <div
          onDragOver={e => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          onClick={() => fileRef.current?.click()}
          style={{
            border: `2px dashed ${dragging ? 'var(--accent)' : file ? 'var(--ok)' : 'var(--line2)'}`,
            borderRadius: 10, padding: '20px 16px', textAlign: 'center', cursor: 'pointer',
            background: dragging ? 'var(--accent-soft)' : file ? 'var(--ok-soft)' : 'transparent',
            transition: 'all 0.2s',
          }}
        >
          <input ref={fileRef} type="file" accept="video/*" style={{ display: 'none' }}
            onChange={e => { const f = e.target.files[0]; if (f) { setFile(f); setUrl('') } }} />
          <div style={{ fontSize: 24, marginBottom: 6 }}>{file ? '✓' : '📂'}</div>
          <div style={{ fontWeight: 600, fontSize: 13.5 }}>
            {file ? file.name : 'Drop MP4 / MOV / MKV here or click to upload'}
          </div>
          <div style={{ fontSize: 12, color: 'var(--dim)', marginTop: 4 }}>
            {file ? `${(file.size / 1024 / 1024).toFixed(1)} MB` : 'Processed 100% locally with hardware NVENC'}
          </div>
        </div>
        {file && (
          <button className="btn ghost sm" style={{ marginTop: 8 }}
            onClick={() => { setFile(null); if (fileRef.current) fileRef.current.value = '' }}>
            ✕ Remove file
          </button>
        )}
      </div>

      {/* Caption Language */}
      <div className="card" style={{ border: '1.5px solid var(--accent)', background: 'var(--panel2)' }}>
        <div className="head" style={{ marginBottom: 8 }}>
          <div>
            <h2 style={{ margin: 0 }}>Caption Language Mode</h2>
            <p className="sub" style={{ margin: '3px 0 0' }}>Choose target language for burned-in word-pop subtitles</p>
          </div>
          <span className="pill ok" style={{ fontWeight: 700 }}>
            {LANGS[opts.lang] || opts.lang}
          </span>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 10, marginTop: 10 }}>
          {[
            ['hinglish', '🇮🇳 Pure Hinglish', 'Roman Hindi (gaadi, chalo, bhai)'],
            ['en', '🇬🇧 Pure English', 'Crisp English karaoke captions'],
            ['hi', '🇮🇳 Pure Hindi', 'Devanagari script captions'],
            ['auto', '🌐 Auto-detect', 'Match source speech automatically'],
          ].map(([k, lbl, sub]) => (
            <button
              key={k}
              type="button"
              className={'btn ' + (opts.lang === k ? 'ok' : 'ghost')}
              style={{
                padding: '12px 14px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4,
                border: opts.lang === k ? '2px solid var(--ok)' : '1px solid var(--line)',
              }}
              onClick={() => set('lang', k)}
            >
              <span style={{ fontSize: 14, fontWeight: 800 }}>{lbl}</span>
              <span style={{ fontSize: 11, opacity: 0.85 }}>{sub}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Layout */}
      <div className="card">
        <h2 style={{ marginBottom: 10 }}>9:16 Video Layout</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(175px, 1fr))', gap: 10 }}>
          {Object.entries(LAYOUTS).map(([k, v]) => (
            <button
              key={k}
              className={'btn ghost' + (opts.layout === k ? ' on' : '')}
              style={{
                padding: '12px 10px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6,
                border: `1.5px solid ${opts.layout === k ? 'var(--accent)' : 'var(--line)'}`,
                background: opts.layout === k ? 'var(--accent-soft)' : 'transparent',
                borderRadius: 10,
              }}
              onClick={() => set('layout', k)}
            >
              <span style={{ fontSize: 24 }}>{v.icon}</span>
              <span style={{ fontWeight: 700, fontSize: 13 }}>{v.label}</span>
              <span style={{ fontSize: 11, color: 'var(--dim)', textAlign: 'center' }}>{v.desc}</span>
            </button>
          ))}
        </div>

        {(opts.layout === 'timely' || opts.layout === 'split' || opts.layout === 'blur') && (
          <div style={{ marginTop: 14 }}>
            <Field label="Source Stream Facecam Position" hint="Where is the streamer webcam located in the 16:9 stream?">
              <div className="row tight" style={{ flexWrap: 'wrap' }}>
                {Object.entries(FACECAM_POSITIONS).map(([k, v]) => (
                  <button
                    key={k}
                    className={'btn ghost sm' + (opts.facecam_pos === k ? ' on' : '')}
                    style={{ border: opts.facecam_pos === k ? '1.5px solid var(--accent)' : '' }}
                    onClick={() => set('facecam_pos', k)}
                  >
                    {v}
                  </button>
                ))}
              </div>
            </Field>
          </div>
        )}
      </div>

      {/* Caption Style + Live Preview */}
      <div className="card">
        <div className="head" style={{ marginBottom: 10 }}>
          <h2>Caption Style (12 Presets)</h2>
          <span className="pill">{previewStyle[2]}</span>
        </div>
        <div className="caption-preview" style={{ marginBottom: 12 }}>
          <span style={{ color: previewStyle[0] }}>WAIT FOR&nbsp;</span>
          <span style={{ color: previewStyle[1], textShadow: `0 0 12px ${previewStyle[1]}66` }}>THE CLUTCH!</span>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {Object.entries(CAPTION_STYLES).map(([k, v]) => (
            <button
              key={k}
              onClick={() => set('caption_style', k)}
              style={{
                border: `2px solid ${opts.caption_style === k ? v[1] : 'var(--line)'}`,
                borderRadius: 10, padding: '9px 13px', background: 'var(--panel2)', cursor: 'pointer',
                display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 3, minWidth: 88,
              }}
            >
              <span style={{ fontWeight: 900, fontSize: 13.5, color: v[1] }}>{v[2]}</span>
              <span style={{ fontSize: 10.5, color: 'var(--dim)' }}>{v[3]}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Clipping Settings & Hooks */}
      <div className="card">
        <h2 style={{ marginBottom: 14 }}>Clip Settings, Viral Hooks &amp; Audio</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: 14 }}>
          <Field label={`Clips to generate: ${opts.count}`}>
            <input type="range" min={1} max={10} value={opts.count} onChange={e => set('count', +e.target.value)} />
          </Field>
          <Field label={`Min clip length: ${opts.min_s}s`}>
            <input type="range" min={10} max={60} step={5} value={opts.min_s} onChange={e => set('min_s', +e.target.value)} />
          </Field>
          <Field label={`Max clip length: ${opts.max_s}s`}>
            <input type="range" min={20} max={90} step={5} value={opts.max_s} onChange={e => set('max_s', +e.target.value)} />
          </Field>
        </div>

        <div className="row" style={{ marginTop: 10, alignItems: 'flex-end' }}>
          <Field label="Moment Detection Mode">
            <div className="row tight">
              {Object.entries(CLIP_MODES).map(([k, v]) => (
                <button
                  key={k}
                  className={'btn ghost sm' + (opts.mode === k ? ' on' : '')}
                  style={{ border: opts.mode === k ? '1.5px solid var(--accent)' : '' }}
                  title={v.desc}
                  onClick={() => set('mode', k)}
                >
                  {k === 'fast' ? '⚡ ' : '🧠 '}{v.label}
                </button>
              ))}
            </div>
          </Field>

          <Field label="Transcription Accuracy">
            <select value={opts.accuracy} onChange={e => set('accuracy', e.target.value)}>
              {Object.entries(ACCURACY).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
            </select>
          </Field>
        </div>

        <div className="row" style={{ marginTop: 12, alignItems: 'center' }}>
          <label style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
            <input type="checkbox" checked={opts.hook_on} onChange={e => set('hook_on', e.target.checked)} /> Show Hook Banner (first 3.2s)
          </label>
          {opts.hook_on && (
            <Field label="Hook Banner Style">
              <select value={opts.hook_style} onChange={e => set('hook_style', e.target.value)}>
                {Object.entries(HOOK_STYLES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </Field>
          )}
          <label style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
            <input type="checkbox" checked={opts.sfx_on} onChange={e => set('sfx_on', e.target.checked)} /> Add Procedural Hook SFX &amp; -14 LUFS Master
          </label>
        </div>
      </div>

      {/* Submit */}
      <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '16px 20px', flexWrap: 'wrap' }}>
        <button
          className="btn"
          style={{ fontSize: 15, padding: '12px 28px', flex: '1 1 220px', maxWidth: 320 }}
          disabled={busy || (!url.trim() && !file)}
          onClick={go}
        >
          {busy ? <><Spinner /> Starting Clipper…</> : '⚡ Make Clips'}
        </button>
        <div style={{ fontSize: 12.5, color: 'var(--dim)' }}>
          <b style={{ color: 'var(--ink)' }}>{opts.count} clips</b> · {opts.min_s}–{opts.max_s}s · {LAYOUTS[opts.layout]?.label} · {previewStyle[2]}
        </div>
      </div>
    </>
  )
}

// ─── Main Clipper Container ───────────────────────────────────────────────────

export default function GameplayClipper({ initialSub = 'new', initialJobId = null, initialUrl = '', clearInitial = null }) {
  const [sub, setSub] = useState(initialJobId ? 'clips' : initialSub)
  const [openJob, setOpenJob] = useState(initialJobId)
  const [jobs, setJobs] = useState([])

  const loadJobs = useCallback(async () => {
    try { setJobs(await api.neon.jobs()) } catch {}
  }, [])

  useEffect(() => {
    loadJobs()
    const timer = setInterval(loadJobs, 6000)
    return () => clearInterval(timer)
  }, [loadJobs])

  useEffect(() => {
    if (initialJobId) {
      setSub('clips')
      setOpenJob(initialJobId)
      clearInitial && clearInitial()
    } else if (initialSub === 'clips' || initialSub === 'new') {
      setSub(initialSub)
    }
  }, [initialJobId, initialSub])

  const handleCreated = (jid) => {
    loadJobs()
    setOpenJob(jid)
    setSub('clips')
  }

  const handleDelete = (jid) => {
    setJobs(j => j.filter(x => x.id !== jid))
    if (openJob === jid) setOpenJob(null)
  }

  const runningCount = jobs.filter(j => ['queued', 'running'].includes(j.status)).length

  return (
    <div>
      <div className="subnav" role="tablist" style={{ marginBottom: 20 }}>
        <button className={sub === 'new' ? 'on' : ''} onClick={() => { setSub('new'); setOpenJob(null) }}>
          ⚡ Make Clips
        </button>
        <button className={sub === 'clips' ? 'on' : ''} onClick={() => { setSub('clips'); setOpenJob(null) }}>
          My Clips ({jobs.length}){runningCount > 0 && ` · ${runningCount} running`}
        </button>
      </div>

      {sub === 'new' && <NeonNewJob onCreated={handleCreated} initialUrl={initialUrl} clearInitial={clearInitial} />}

      {sub === 'clips' && !openJob && (
        <>
          <div className="head" style={{ marginBottom: 16 }}>
            <h1>My Clip Jobs</h1>
            <button className="btn ghost sm" onClick={loadJobs}>Refresh</button>
          </div>
          {jobs.length === 0 ? (
            <div className="card" style={{ textAlign: 'center', padding: '40px 24px', color: 'var(--dim)' }}>
              <div style={{ fontSize: 48, marginBottom: 12 }}>⚡</div>
              <div style={{ fontWeight: 600, fontSize: 15, marginBottom: 6 }}>No clips yet</div>
              <div style={{ fontSize: 13 }}>Paste a YouTube link or drop an MP4 in "Make Clips" to get started.</div>
              <button className="btn" style={{ marginTop: 16 }} onClick={() => setSub('new')}>
                Make My First Clip →
              </button>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {jobs.map(j => (
                <NeonJobRow
                  key={j.id}
                  job={j}
                  onOpen={jid => { setOpenJob(jid); setSub('clips') }}
                  onDelete={handleDelete}
                />
              ))}
            </div>
          )}
        </>
      )}

      {sub === 'clips' && openJob && (
        <NeonJobDetail jobId={openJob} onBack={() => setOpenJob(null)} />
      )}
    </div>
  )
}
