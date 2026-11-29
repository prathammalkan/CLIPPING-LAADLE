import { useState, useEffect, useRef } from 'react'
import { api, mediaUrl, downloadUrl, getApiBase } from './api.js'
import { Seg, Field, Spinner, Empty, useToast } from './ui.jsx'
import { SafeZoneOverlay } from './SafeZoneOverlay.jsx'
import { MotionCardDrawer } from './MotionCardDrawer.jsx'
import { YouTubePublishModal } from './YouTubePublishModal.jsx'

const STEPS = ['Script Input', 'Edit Scenes', 'Style & Storyboard', 'Final Render']
const TRANS = [['fade', 'Fade'], ['slide', 'Slide'], ['zoom', 'Zoom'], ['wipe', 'Wipe']]

const normHex6 = (h, fallback = '#ffb000') => {
  const s = String(h || '').trim()
  if (/^#[0-9a-fA-F]{6}$/.test(s)) return s
  if (/^#[0-9a-fA-F]{3}$/.test(s)) return '#' + s[1] + s[1] + s[2] + s[2] + s[3] + s[3]
  return fallback
}

function usePoll(jid, onDone) {
  const [st, setSt] = useState(null)
  const onDoneRef = useRef(onDone)
  onDoneRef.current = onDone

  useEffect(() => {
    setSt(null)
    if (!jid) return
    let on = true, t, errs = 0
    const tick = async () => {
      try {
        const s = await api.m.job(jid)
        if (!on) return
        errs = 0
        setSt(s)
        if (s.status === 'done' || s.status === 'error') { onDoneRef.current(s); return }
      } catch (e) {
        if (!on) return
        errs += 1
        if (errs >= 4) { setSt({ status: 'error', error: e.message }); onDoneRef.current({ status: 'error', error: e.message }); return }
      }
      t = setTimeout(tick, 2000)
    }
    tick()
    return () => { on = false; clearTimeout(t) }
  }, [jid])
  return st
}

function Frame({ html, scale }) {
  const frame = useRef(null)
  const [time, setTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [platform, setPlatform] = useState('off')
  useEffect(() => { setTime(0); setDuration(0); setPlaying(false) }, [html])
  useEffect(() => {
    let ticks = 0
    const timer = setInterval(() => {
      ticks += 1
      const player = frame.current?.contentWindow
      if (player?.READY) {
        setDuration(player.film?.duration || player.DUR || 0)
        player.render?.(0)
        clearInterval(timer)
      } else if (ticks >= 100) {
        clearInterval(timer)
      }
    }, 100)
    return () => clearInterval(timer)
  }, [html])
  useEffect(() => {
    if (!playing || !duration) return
    let raf, previous = performance.now(), position = time
    const tick = now => {
      position = Math.min(duration, position + (now - previous) / 1000)
      previous = now
      frame.current?.contentWindow?.render?.(position)
      setTime(position)
      if (position >= duration) setPlaying(false)
      else raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [playing, duration])
  const apiBase = getApiBase()
  const qualifyMedia = (raw) => {
    if (!apiBase) return raw
    return raw.replace(/(src=["']|url\(["']?)(\/(?:api|media)\/)/g, `$1${apiBase}$2`)
  }
  const srcDoc = qualifyMedia(html).replace('<head>', '<head><script>window.PREVIEW_CONTROLLED=true;</script>')
  return <div style={{ width: 1080 * scale, maxWidth: '100%' }}>
    <div className="fr" style={{ position: 'relative', width: 1080 * scale, height: 1920 * scale, maxWidth: '100%', overflow: 'hidden', borderRadius: 8, background: '#000' }}>
      <iframe ref={frame} title="Motion storyboard preview" srcDoc={srcDoc}
        sandbox="allow-scripts allow-same-origin"
        style={{ position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, border: 0, transform: `scale(${scale})`, transformOrigin: '0 0', pointerEvents: 'none' }} />
      <SafeZoneOverlay platform={platform} />
    </div>
    <label>Visual playhead: {time.toFixed(1)} / {duration.toFixed(1)}s
      <input aria-label="Scrub motion storyboard" type="range" min="0" max={duration || 1} step="0.01" value={time} disabled={!duration}
        onChange={e => { const t = +e.target.value; setPlaying(false); setTime(t); frame.current?.contentWindow?.render?.(t) }} />
    </label>
    <button className="btn ghost sm" disabled={!duration} onClick={() => {
      if (time >= duration) { setTime(0); frame.current?.contentWindow?.render?.(0) }
      setPlaying(p => !p)
    }}>{playing ? 'Pause' : 'Play visuals'}</button>
    <label>Platform guides<select value={platform} onChange={e => setPlatform(e.target.value)}>
      <option value="off">Off</option><option value="reels">Instagram Reels</option><option value="shorts">YouTube Shorts</option><option value="tiktok">TikTok</option>
    </select></label>
    <p className="sub">Visual preview only. Guides are approximate; verify the final export.</p>
  </div>
}

function Brief({ onCreated, vsStatus, initialPrompt = '' }) {
  const toast = useToast()
  const [b, setB] = useState({ brief: initialPrompt, duration: 30, lang: 'english', tone: 'energetic', mode: 'brief', voice: true, gender: 'male', sfx_on: true })
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    if (initialPrompt && !b.brief) setB(p => ({ ...p, brief: initialPrompt }))
  }, [initialPrompt])
  const set = (k, v) => setB(p => ({ ...p, [k]: v }))

  return <div className="card">
    <h2>Create Motion Graphic Reel</h2>
    <Field label="Input mode"><Seg label="Input mode" value={b.mode} onChange={v => set('mode', v)} options={[['brief', 'Topic Brief', 'AI writes the whole script'], ['script', 'Paste Your Script / Guide', 'Keeps your exact facts & structures scenes']]} /></Field>
    <Field label={b.mode === 'script' ? 'Paste your script, guide, or bullet points' : 'Topic / brief'} hint={b.mode === 'script' ? 'Paste your script or outline — scenes keep your exact points.' : "e.g. '5 productivity habits that save 10 hours a week'"}>
      <textarea rows={b.mode === 'script' ? 6 : 3} value={b.brief} onChange={e => set('brief', e.target.value)} />
    </Field>
    <Field label="Video length (seconds)"><div className="row tight">{[15, 30, 45, 60].map(d => <button key={d} type="button" className={'btn sm ' + (b.duration === d ? '' : 'ghost')} onClick={() => set('duration', d)}>{d}s</button>)}<input style={{ width: 100 }} type="number" min="8" max="180" value={b.duration} onChange={e => set('duration', e.target.value === '' ? '' : +e.target.value)} onBlur={e => set('duration', Math.max(8, Math.min(180, Math.round(+e.target.value) || 30)))} /></div></Field>
    <Field label="Video Output Language"><Seg label="Language" value={b.lang} onChange={v => set('lang', v)} options={[['hindi_hinglish', 'Hindi + Hinglish', 'Devanagari Hindi voice + Hinglish captions'], ['english', 'English', 'Default'], ['hinglish', 'Hinglish', 'Roman Hindi'], ['hindi', 'Hindi', 'Pure Devanagari']]} /></Field>
    <div className="row">
      <Field label="Tone"><select value={b.tone} onChange={e => set('tone', e.target.value)}>{['energetic', 'serious', 'funny', 'inspirational', 'educational', 'dramatic'].map(t => <option key={t}>{t}</option>)}</select></Field>
      <Field label="Voiceover Engine" hint={vsStatus?.ok ? `VoiceStudio live on :3900 (${vsStatus.voice_count} voice(s))` : 'VoiceStudio offline — Edge-TTS / Kokoro ready.'}>
        <select value={b.voice ? b.gender : 'none'} onChange={e => e.target.value === 'none' ? set('voice', false) : setB(p => ({ ...p, voice: true, gender: e.target.value }))}>
          <option value="none">No voiceover</option>
          {vsStatus?.ok && vsStatus.voices?.length
            ? vsStatus.voices.map(v => <option key={v.id} value={'voicestudio:' + v.id}>VoiceStudio: {v.name} ({v.engine})</option>)
            : <option value="voicestudio:alloy">VoiceStudio Local (:3900 · auto-fallback)</option>}
          <option value="male">Edge-TTS Male</option>
          <option value="female">Edge-TTS Female</option>
          <option value="kokoro_female">Kokoro Offline Studio Female (EN)</option>
          <option value="kokoro_male">Kokoro Offline Studio Male (EN)</option>
          <option value="kokoro_warm">Kokoro Offline Warm Bella (EN)</option>
          <option value="kokoro_british">Kokoro Offline British George (EN)</option>
        </select>
      </Field>
    </div>
    <label style={{ display: 'flex', gap: 8, alignItems: 'center', margin: '10px 0 14px' }}>
      <input type="checkbox" checked={b.sfx_on} onChange={e => set('sfx_on', e.target.checked)} /> Auto procedural SFX (whooshes, dings &amp; pops on scene beats)
    </label>
    <button className="btn" disabled={busy || b.brief.trim().length < 5} onClick={async () => { setBusy(true); try { onCreated(await api.m.create(b)) } catch (e) { toast(e.message, 'error') } setBusy(false) }}>{busy ? <><Spinner /> Structuring scenes…</> : 'Generate Scene Script'}</button>
  </div>
}

function Script({ pr, setPr, next, vsStatus }) {
  const toast = useToast()
  const [sc, setSc] = useState(pr.script), [fb, setFb] = useState(''), [busy, setBusy] = useState('')
  const [artEngine, setArtEngine] = useState('auto')
  const [archFor, setArchFor] = useState(null), [archQ, setArchQ] = useState(''), [archItems, setArchItems] = useState([])
  const [showCards, setShowCards] = useState(false)
  useEffect(() => setSc(pr.script), [pr.script])
  useEffect(() => {
    if (archFor === null) return
    const onKey = (e) => { if (e.key === 'Escape') setArchFor(null) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [archFor])
  const up = (i, k, v) => setSc(s => ({ ...s, scenes: s.scenes.map((x, j) => j === i ? { ...x, [k]: v } : x) }))
  const addScene = () => setSc(s => ({ ...s, scenes: [...s.scenes, { shot_type: 'kinetic_statement', kicker: '', headline: 'New Scene', body: '', stat: '', stamp: '', visual_prompt: '', camera_move: 'zoom_in', dur: 4, say: '', caption: '' }] }))
  const delScene = (i) => setSc(s => ({ ...s, scenes: s.scenes.filter((_, j) => j !== i) }))
  const insertMotionCard = (c) => {
    setSc(s => ({
      ...s,
      scenes: [
        ...s.scenes,
        {
          kicker: (c.tier || 'MOTION').toUpperCase(),
          headline: c.id.replace(/[-_]/g, ' ').toUpperCase(),
          body: c.slots?.length ? c.slots.join(' · ') : c.purpose,
          stat: c.purpose === 'counter' ? '100%' : '',
          stamp: c.style_name || c.style,
          visual_prompt: `Animated ${c.purpose} card from ${c.style_name || c.style}`,
          camera_move: 'zoom_in',
          dur: c.duration?.recommended || 4,
          say: `Here is the ${c.purpose} breakdown.`,
          motion_card_id: c.id,
          card_slots: Object.fromEntries((c.slots || []).map(slot => [slot, ''])),
        }
      ]
    }))
  }
  const tot = sc.scenes.reduce((a, s) => a + (+s.dur || 0), 0)
  const w = async (fn, label) => { setBusy(label); try { await fn() } catch (e) { toast(e.message, 'error') } setBusy('') }

  const genOneArt = (i) => w(async () => {
    await api.m.saveScript(pr.id, sc)
    const s = sc.scenes[i]
    const vp = (s.visual_prompt || `${s.headline} ${s.body || ''}`).trim()
    const styleId = pr.style?.style || 'folk_katha'
    const res = await api.art.generateScene({
      pid: pr.id, scene_idx: i, visual_prompt: vp, style_id: styleId,
      engine: artEngine, aspect: styleId === 'framed_gallery' ? '16:9' : '9:16',
      camera_move: s.camera_move || 'zoom_in',
    })
    setPr(res.project)
    toast(`Scene ${i + 1} art generated (${res.engine})`, 'ok')
  }, `art_${i}`)

  const genAllArt = () => w(async () => {
    await api.m.saveScript(pr.id, sc)
    const styleId = pr.style?.style || 'folk_katha'
    const res = await api.art.generateAll(pr.id, {
      style_id: styleId, engine: artEngine, aspect: styleId === 'framed_gallery' ? '16:9' : '9:16', overwrite: false,
    })
    setPr(res.project)
    if (res.errors?.length && !res.generated) {
      toast(`Art generation failed: ${res.errors[0]}`, 'error')
    } else if (res.errors?.length) {
      toast(`Generated ${res.generated} scene(s), ${res.errors.length} failed`, 'info')
    } else {
      toast(`Generated art for ${res.generated} scene(s)!`, 'ok')
    }
  }, 'art_all')

  const changeVoice = (val) => w(async () => {
    await api.m.saveScript(pr.id, sc)
    const updated = await api.m.updateVoice(pr.id, val === 'none' ? { voice: false, gender: pr.gender || 'male' } : { voice: true, gender: val })
    setPr(updated)
    toast('Voiceover updated', 'ok')
  }, 'voice')

  return <>
    <div className="card">
      <div className="head">
        <div>
          <h2>Scene Script & Automated Scene Art</h2>
          <p className="sub" style={{ margin: 0 }}>Edit headlines, stamps, narration, and generate AI images / Vector SVGs / Museum archive art per scene.</p>
        </div>
        <span className="pill">{tot.toFixed(1)}s / {pr.duration}s</span>
      </div>

      <div className="row" style={{ marginBottom: 12, alignItems: 'flex-end' }}>
        <Field label="Title"><input value={sc.title || ''} onChange={e => setSc({ ...sc, title: e.target.value })} /></Field>
        <Field label="Voiceover Engine">
          <select value={pr.voice ? (pr.gender || 'male') : 'none'} onChange={e => changeVoice(e.target.value)}>
            <option value="none">No voice-over</option>
            {vsStatus?.ok && vsStatus.voices?.length
              ? vsStatus.voices.map(v => <option key={v.id} value={'voicestudio:' + v.id}>VoiceStudio: {v.name}</option>)
              : <option value="voicestudio:alloy">VoiceStudio Local (:3900)</option>}
            <option value="male">Edge-TTS Male (Hindi / en-IN)</option>
            <option value="female">Edge-TTS Female (Hindi / en-IN)</option>
            <option value="kokoro_female">Kokoro Offline Female (EN)</option>
            <option value="kokoro_male">Kokoro Offline Male (EN)</option>
            <option value="kokoro_warm">Kokoro Offline Warm Bella (EN)</option>
            <option value="kokoro_british">Kokoro Offline British George (EN)</option>
          </select>
        </Field>
        <Field label="Art Generator Engine">
          <select value={artEngine} onChange={e => setArtEngine(e.target.value)}>
            <option value="auto">Automatic image provider</option>
            <option value="pollinations">Pollinations Free Flux Image</option>
          </select>
        </Field>
      </div>

      <div className="row tight" style={{ marginBottom: 14 }}>
        <button className="btn ghost sm" disabled={!!busy} onClick={genAllArt}>
          {busy === 'art_all' ? <><Spinner /> Generating all scenes…</> : '🎨 Auto-Generate Art for All Scenes'}
        </button>
      </div>

      {sc.scenes.map((s, i) => <div className="scene" key={i}><div className="n">{i + 1}</div>
        <div>
          <div className="row">
            <Field label="Shot Type">
              <select value={s.shot_type || 'hero_art'} onChange={e => up(i, 'shot_type', e.target.value)}>
                {['hero_art', 'comparison', 'diagram_flow', 'stat_counter', 'timeline', 'code_terminal', 'kinetic_statement', 'archive_search', 'motion_card', 'cta_funnel'].map(st => (
                  <option key={st} value={st}>{st}</option>
                ))}
              </select>
            </Field>
            <Field label="Kicker"><input value={s.kicker || ''} onChange={e => up(i, 'kicker', e.target.value)} /></Field>
            <Field label="Big Stat"><input value={s.stat || ''} onChange={e => up(i, 'stat', e.target.value)} /></Field>
            <Field label="Accent Stamp"><input value={s.stamp || ''} onChange={e => up(i, 'stamp', e.target.value)} placeholder="e.g. STEP 1 / FACT / API" /></Field>
          </div>
          {s.motion_card_id && <fieldset><legend>Motion card content</legend>
            {Object.entries(s.card_slots || {}).map(([slot, value]) =>
              <Field key={slot} label={slot}><input value={value} placeholder="Use template default"
                onChange={e => up(i, 'card_slots', { ...s.card_slots, [slot]: e.target.value })} /></Field>)}
          </fieldset>}
          <Field label="Headline"><input value={s.headline || ''} onChange={e => up(i, 'headline', e.target.value)} /></Field>
          <Field label="Body"><input value={s.body || ''} onChange={e => up(i, 'body', e.target.value)} /></Field>
          <div className="row">
            {pr.voice && <Field label="Spoken Audio (say / Hindi)"><input value={s.say || ''} onChange={e => up(i, 'say', e.target.value)} placeholder="Clean Devanagari / spoken line for TTS" /></Field>}
            <Field label="Karaoke Caption (Hinglish)"><input value={s.caption || ''} onChange={e => up(i, 'caption', e.target.value)} placeholder="Crisp Roman Hinglish display caption" /></Field>
          </div>
          <div className="row" style={{ alignItems: 'flex-end' }}>
            <Field label="Scene Visual Art Prompt"><input value={s.visual_prompt || ''} onChange={e => up(i, 'visual_prompt', e.target.value)} placeholder="Describe scene artwork (auto-filled from headline if blank)" /></Field>
            <Field label="Camera Move">
              <select value={s.camera_move || 'zoom_in'} onChange={e => up(i, 'camera_move', e.target.value)}>
                <option value="zoom_in">Ken Burns Zoom In</option>
                <option value="zoom_out">Ken Burns Zoom Out</option>
                <option value="pan_right">Slow Pan Right</option>
                <option value="pan_left">Slow Pan Left</option>
                <option value="float">Gentle Float</option>
              </select>
            </Field>
          </div>
          <div className="row tight" style={{ marginTop: 6, alignItems: 'center' }}>
            <button className="btn ghost sm" disabled={!!busy} onClick={() => genOneArt(i)}>
              {busy === `art_${i}` ? <Spinner /> : (s.image_url ? '↻ Regen Art' : '✨ Generate Art')}
            </button>
            <button className="btn ghost sm" disabled={!!busy} onClick={() => { setArchFor(i); setArchQ(s.headline || pr.brief || ''); setArchItems([]) }}>
              🏛️ Archive Art
            </button>
            {s.image_url && <>
              <img src={mediaUrl(s.image_url)} alt={`Scene ${i + 1} art`} style={{ width: 38, height: 64, objectFit: 'cover', borderRadius: 5, border: '1px solid var(--line)' }} />
              <span className="pill ok">{s.art_engine || 'art'}</span>
              <button className="btn bad sm" title="Remove scene art" onClick={() => up(i, 'image_url', '')}>Remove</button>
            </>}
          </div>
        </div>
        <div>
          <Field label="Sec"><input type="number" step=".5" min="1.5" value={s.dur} onChange={e => up(i, 'dur', +e.target.value)} /></Field>
          {sc.scenes.length > 1 && <button className="btn bad sm" onClick={() => delScene(i)}>✕</button>}
        </div>
      </div>)}
      <div className="row tight" style={{ marginTop: 10 }}>
        <button className="btn ghost sm" onClick={addScene}>+ Add scene</button>
        <button className="btn ghost sm" style={{ color: 'var(--amber)' }} onClick={() => setShowCards(true)}>⚡ + Motion Card (406 Library)</button>
        <button className="btn ghost sm" disabled={!!busy} onClick={() => w(async () => { setPr(await api.m.saveScript(pr.id, sc)); toast('Saved', 'ok') }, 'save')}>{busy === 'save' ? <Spinner /> : 'Save edits'}</button>
      </div>
    </div>

    {showCards && (
      <MotionCardDrawer
        onInsertCard={insertMotionCard}
        onClose={() => setShowCards(false)}
      />
    )}

    {archFor !== null && (
      <div className="modal" role="dialog" aria-modal="true" aria-label="Archive Art Search"><div className="card">
        <div className="head">
          <h3>🏛️ Open-Access Art Archives for Scene {archFor + 1} (Met Museum + Wikimedia)</h3>
          <button className="btn ghost sm" onClick={() => setArchFor(null)}>Close (Esc)</button>
        </div>
        <div className="row tight" style={{ marginBottom: 12 }}>
          <input value={archQ} onChange={e => setArchQ(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && archQ.trim()) { w(async () => { const r = await api.art.searchArchives(archQ, 8); setArchItems(r.items || []) }, 'arch_s') } }} placeholder="Search painting, temple, manuscript, portrait…" />
          <button className="btn sm" disabled={busy === 'arch_s'} onClick={() => w(async () => {
            const r = await api.art.searchArchives(archQ, 8)
            setArchItems(r.items || [])
          }, 'arch_s')}>{busy === 'arch_s' ? <Spinner /> : 'Search'}</button>
        </div>
        <div className="grid" style={{ maxHeight: '55vh', overflow: 'auto' }}>
          {archItems.map((it, idx) => (
            <div key={idx} className="card" role="button" tabIndex={0} style={{ margin: 0, padding: 8, cursor: 'pointer' }} onClick={() => w(async () => {
              await api.m.saveScript(pr.id, sc)
              const res = await api.art.applyReference(pr.id, archFor, { image_url: it.full_url || it.thumb_url, camera_move: 'zoom_in' })
              setPr(res.project)
              setArchFor(null)
              toast(`Applied "${it.title.slice(0, 32)}" to Scene ${archFor + 1}`, 'ok')
            }, 'arch_apply')}>
              <img src={it.thumb_url} alt={it.title} style={{ width: '100%', height: 140, objectFit: 'cover', borderRadius: 6 }} />
              <div style={{ fontSize: 12, fontWeight: 700, marginTop: 6 }}>{it.title?.slice(0, 44)}</div>
              <div style={{ fontSize: 11, color: 'var(--dim)' }}>{it.source} · Click to bind</div>
            </div>
          ))}
        </div>
      </div></div>
    )}

    <div className="card">
      <Field label="Ask AI to revise"><input value={fb} onChange={e => setFb(e.target.value)} placeholder="Make hook punchier, add stats, shorter lines…" /></Field>
      <button className="btn ghost" disabled={!fb.trim() || !!busy} onClick={() => w(async () => { await api.m.saveScript(pr.id, sc); setPr(await api.m.regen(pr.id, fb)); setFb('') }, 'regen')}>{busy === 'regen' ? <><Spinner /> Rewriting…</> : 'Rewrite script'}</button>
    </div>
    <button className="btn" disabled={!!busy} onClick={() => w(async () => { await api.m.saveScript(pr.id, sc); setPr(await api.m.approve(pr.id)); next() }, 'ok')}>{busy === 'ok' ? <Spinner /> : 'Approve script → Pick Visual Engine'}</button>
  </>
}

function Style({ pr, sty, back, next }) {
  const toast = useToast()
  const [styles, setStyles] = useState(null)
  const [sel, setSel] = useState(sty?.style || pr.style?.style || 'swiss')
  const [acc, setAcc] = useState(sty?.accent || pr.style?.accent || '')
  const [tr, setTr] = useState(sty?.transition || pr.style?.transition || 'fade')
  const [previewHtml, setPreviewHtml] = useState('')
  const [jid, setJid] = useState(null), [demo, setDemo] = useState(null)
  const [board, setBoard] = useState(null), [boardBusy, setBoardBusy] = useState(false)

  useEffect(() => { api.m.styles().then(setStyles).catch(e => toast(e.message, 'error')) }, [])
  useEffect(() => {
    setSel(sty?.style || pr.style?.style || 'swiss')
    setAcc(sty?.accent || pr.style?.accent || '')
    setTr(sty?.transition || pr.style?.transition || 'fade')
  }, [pr.id, sty?.style, sty?.accent, sty?.transition])

  // FIX F7: ONLY fetch ONE debounced live preview iframe for the currently selected style (with AbortController)!
  useEffect(() => {
    if (!styles || !sel) return
    const ctrl = new AbortController()
    const timer = setTimeout(() => {
      api.m.preview(pr.id, { style: sel, accent: acc || null, transition: tr }, ctrl.signal)
        .then(r => setPreviewHtml(r.html))
        .catch(() => {})
    }, 220)
    return () => { clearTimeout(timer); ctrl.abort() }
  }, [pr.id, styles, sel, acc, tr])

  const st = usePoll(jid, s => s.status === 'done' ? setDemo(s.file) : toast(s.error || 'Demo failed', 'error'))
  if (!styles) return <Spinner />
  const rendering = Boolean(jid && (!st || !['done', 'error'].includes(st.status)))
  const entries = Object.entries(styles.styles)
  const refEntries = entries.filter(([, v]) => v.group === 'reference')
  const lemoEntries = entries.filter(([, v]) => v.engine === 'lemo' && v.group !== 'reference')
  const hfEntries = entries.filter(([, v]) => v.engine !== 'lemo')
  const firstHeadline = (pr.script?.scenes?.[0]?.headline || 'MOTION PREVIEW').slice(0, 26)

  const pickStyle = (k) => {
    setSel(k); setAcc(''); setDemo(null); setBoard(null); setJid(null)
  }

  // Lightweight CSS style swatch cards (ZERO simultaneous autoplay iframes!)
  const renderGrid = (list) => <div className="styles">{list.map(([k, v]) => (
    <button key={k} type="button" className={'sty' + (sel === k ? ' on' : '')} onClick={() => pickStyle(k)}>
      <div style={{
        width: 120, height: 170, margin: '0 auto 8px', borderRadius: 8, padding: 10,
        background: v.bg, color: v.fg, display: 'flex', flexDirection: 'column', justifyContent: 'center',
        alignItems: 'flex-start', textAlign: 'left', position: 'relative', overflow: 'hidden',
        border: '1px solid rgba(255,255,255,0.12)',
      }}>
        <div style={{ width: '100%', height: 4, background: v.accent, position: 'absolute', top: 0, left: 0 }} />
        <span style={{ fontSize: 9, fontWeight: 800, background: v.accent, color: '#0a0a10', padding: '2px 6px', borderRadius: 99, marginBottom: 6 }}>
          {v.group === 'reference' ? 'REF DNA' : v.engine === 'lemo' ? 'LEMO' : 'HF'}
        </span>
        <div style={{ fontSize: 12, fontWeight: 800, lineHeight: 1.15 }}>{firstHeadline}</div>
      </div>
      <b>{v.label}</b>
      <div style={{ fontSize: 11, color: 'var(--dim)' }}>{v.desc}</div>
    </button>
  ))}</div>

  return <>
    {refEntries.length > 0 && <div className="card">
      <div className="head"><h2>Signature Visual Styles ({refEntries.length})</h2><button className="btn ghost sm" onClick={back}>← Back to Script</button></div>
      <p className="sub">Folk Storybook, Illuminated Gold Epic, Dossier Explainer, 3-Step Tech Tutorial, Framed 16:9 Gallery, Top-Down Poetic, Live Whiteboard ELI5 &amp; Split-Screen Listicle.</p>
      {renderGrid(refEntries)}
    </div>}
    <div className="card">
      <div className="head"><h2>Lemo-Core Procedural Canvas Engines ({lemoEntries.length})</h2>{refEntries.length === 0 && <button className="btn ghost sm" onClick={back}>← Back to Script</button>}</div>
      <p className="sub">Deterministic Canvas2D engines powered by Playwright Chromium & bundled OFL fonts (supports scene art backdrops).</p>
      {renderGrid(lemoEntries)}
    </div>
    <div className="card">
      <h2>HyperFrames + GSAP Engines ({hfEntries.length})</h2>
      <p className="sub">HTML + GSAP kinetic motion timelines rendered with HyperFrames CLI.</p>
      {renderGrid(hfEntries)}
    </div>
    <div className="card"><div className="row">
      <Field label="Accent color"><input type="color" value={normHex6(acc || styles.styles[sel]?.accent, '#ffb000')} onChange={e => { setAcc(e.target.value); setDemo(null); setJid(null) }} /></Field>
      <Field label="Transition (HyperFrames)"><Seg label="Transition" value={tr} onChange={v => { setTr(v); setDemo(null); setJid(null) }} options={TRANS} /></Field>
    </div></div>
    <div className="card">
      <h2>Live Preview, Storyboard Sheet & 6s Demo</h2>
      <div className="row" style={{ alignItems: 'flex-start' }}>
        <div style={{ flex: '0 0 auto' }}>
          {demo
            ? <video className="out" src={mediaUrl(demo)} controls autoPlay loop muted playsInline />
            : previewHtml
              ? <Frame html={previewHtml} scale={.28} />
              : <div style={{ width: 302, height: 538, display: 'grid', placeItems: 'center', background: '#111', borderRadius: 8 }}><Spinner /></div>}
        </div>
        <div style={{ flex: 1 }}>
          <div className="row tight" style={{ marginBottom: 12 }}>
            <button className="btn ghost" disabled={boardBusy} onClick={async () => {
              setBoardBusy(true)
              try { setBoard(await api.m.storyboard(pr.id, { style: sel, accent: acc || null, transition: tr })) } catch (e) { toast(e.message, 'error') }
              setBoardBusy(false)
            }}>{boardBusy ? <><Spinner /> Capturing stills…</> : 'Instant Storyboard Sheet'}</button>
            <button className="btn" disabled={rendering} onClick={async () => {
              setDemo(null)
              try { setJid((await api.m.demo(pr.id, { style: sel, accent: acc || null, transition: tr })).job) } catch (e) { toast(e.message, 'error') }
            }}>{rendering ? <><Spinner /> Rendering demo…</> : demo ? 'Re-render 6s demo' : 'Render 6s MP4 demo'}</button>
          </div>
          {board?.frames?.length > 0 && <div className="storyboard">{board.frames.map((f, i) => <img key={i} src={mediaUrl(f)} alt={`Scene ${i + 1}`} />)}</div>}
          {st?.status === 'error' && <p style={{ color: 'var(--red)', fontSize: 13 }}>{st.error}</p>}
          {st?.note && <p className="sub">{st.note}</p>}
          <p style={{ marginTop: 14 }}>
            <button className="btn ok" onClick={() => next({ style: sel, accent: acc || null, transition: tr })}>Proceed → Final 1080×1920 Render</button>
          </p>
        </div>
      </div>
    </div>
  </>
}

function Final({ pr, setPr, sty, back, onBusyChange }) {
  const toast = useToast()
  const [dur, setDur] = useState(pr.duration || 30), [q, setQ] = useState('standard'), [fps, setFps] = useState(30), [sfxOn, setSfxOn] = useState(pr.sfx_on !== false)
  const [jid, setJid] = useState(null), [out, setOut] = useState(pr.finals?.slice(-1)[0] || null), [note, setNote] = useState(''), [busy, setBusy] = useState(false)
  const [showPublish, setShowPublish] = useState(false)
  useEffect(() => { setOut(pr.finals?.slice(-1)[0] || null); setDur(pr.duration || 30) }, [pr.id])
  const st = usePoll(jid, s => {
    if (s.status === 'done') {
      setOut(s.file)
      setPr?.(prev => prev ? { ...prev, status: 'final', finals: [...(prev.finals || []), s.file] } : prev)
      api.m.finish(pr.id, s.file).catch(() => {})
    } else toast(s.error || 'Render failed', 'error')
  })
  const rendering = busy || Boolean(jid && (!st || !['done', 'error'].includes(st.status)))
  useEffect(() => {
    onBusyChange?.(rendering)
    return () => onBusyChange?.(false)
  }, [rendering])

  return <div className="card">
    <div className="head"><h2>Final 1080×1920 Export</h2><button className="btn ghost sm" onClick={back}>← Back to Style</button></div>
    <div className="row">
      <Field label="Final length (s)"><input type="number" min="8" max="180" value={dur} onChange={e => setDur(e.target.value === '' ? '' : +e.target.value)} onBlur={e => setDur(Math.max(8, Math.min(180, Math.round(+e.target.value) || pr.duration || 30)))} /></Field>
      <Field label="Quality"><Seg label="Quality" value={q} onChange={setQ} options={[['draft', 'Draft', '720p fast'], ['standard', 'Standard', '1080p'], ['high', 'High', '1080p studio']]} /></Field>
      <Field label="FPS"><Seg label="FPS" value={fps} onChange={setFps} options={[[24, '24'], [30, '30'], [60, '60']]} /></Field>
    </div>
    <label style={{ display: 'flex', gap: 8, alignItems: 'center', margin: '10px 0 14px' }}>
      <input type="checkbox" checked={sfxOn} onChange={e => setSfxOn(e.target.checked)} /> Mix procedural SFX track (whoosh + stat dings)
    </label>
    <button className="btn" disabled={rendering} onClick={async () => {
      const safeDur = Math.max(8, Math.min(180, Math.round(+dur) || pr.duration || 30))
      setDur(safeDur)
      setBusy(true); setOut(null); setJid(null)
      try {
        const r = await api.m.final(pr.id, { ...sty, duration: safeDur, fps, quality: q, sfx_on: sfxOn })
        setJid(r.job)
        setNote(r.note ? `${r.note} · ${r.length}s` : `${r.length}s`)
      } catch (e) { toast(e.message, 'error') }
      setBusy(false)
    }}>{rendering ? <><Spinner /> {st?.status === 'audio' ? 'Generating voice & SFX…' : 'Rendering frames…'}</> : out ? 'Render again' : 'Render Final MP4'}</button>
    {rendering && <p className="sub">{st?.note || note}</p>}
    {st?.status === 'error' && <p style={{ color: 'var(--red)' }}>{st.error}</p>}
    {st?.note && !rendering && <p className="sub">{st.note}</p>}
    {out && <div style={{ marginTop: 16 }}>
      <video className="out" src={mediaUrl(out)} controls playsInline />
      <div className="row tight" style={{ marginTop: 10 }}>
        <a className="btn sm" href={downloadUrl(out, (pr.script?.title || 'motion_reel') + '.mp4')}>⬇ Download MP4</a>
        <button className="btn sm ok" onClick={() => setShowPublish(true)}>▶ Publish to YouTube Shorts</button>
      </div>
    </div>}
    {showPublish && out && (
      <YouTubePublishModal
        videoPath={out}
        defaultTitle={pr.script?.title || pr.brief || 'Motion Reel'}
        onClose={() => setShowPublish(false)}
      />
    )}
  </div>
}

export default function Motion({ initialProjectId = null, initialPrompt = '', initialStyle = '', clearInitial = null }) {
  const toast = useToast()
  const [list, setList] = useState(null), [pr, setPr] = useState(null), [step, setStep] = useState(0), [sty, setSty] = useState(null)
  const [vsStatus, setVsStatus] = useState(null)
  const [browseCards, setBrowseCards] = useState(false)
  const [finalRendering, setFinalRendering] = useState(false)
  const load = () => api.m.list().then(setList).catch(() => setList([]))
  useEffect(() => {
    load()
    api.voice.status().then(setVsStatus).catch(() => setVsStatus({ ok: false, voices: [] }))
  }, [])
  const open = async id => { const p = await api.m.get(id); setPr(p); setSty(p.style || { style: initialStyle || 'whiteboard_comic', accent: null, transition: 'fade' }); setStep(p.status === 'final' && p.style ? 3 : p.status === 'script' ? 1 : 2) }
  useEffect(() => {
    if (initialProjectId) {
      open(initialProjectId).catch(e => toast(e.message, 'error'))
      clearInitial && clearInitial()
    } else if (initialPrompt) {
      setPr({})
      setStep(0)
      if (initialStyle) setSty({ style: initialStyle, accent: null, transition: 'fade' })
    }
  }, [initialProjectId, initialPrompt, initialStyle])
  const delProj = async (e, id) => {
    e.stopPropagation()
    if (!confirm('Delete this motion reel?')) return
    try { await api.m.del(id); toast('Deleted', 'ok'); load() } catch (err) { toast(err.message, 'error') }
  }

  if (!pr) return <>
    <div className="head">
      <h1>Motion Reels</h1>
      <div className="row tight">
        <button className="btn ghost" onClick={() => setBrowseCards(true)}>⚡ 406 Motion Cards</button>
        <button className="btn" onClick={() => { setPr({}); setStep(0) }}>+ New Motion Reel</button>
      </div>
    </div>
    <p className="sub">Turn any topic brief or script into a 1080×1920 animated reel with automated scene art, voiceover, and GPU-accelerated video rendering.</p>
    {list?.length ? <div className="jobs">{list.map(p => <div key={p.id} className="card job" role="button" tabIndex={0} onClick={() => open(p.id).catch(e => toast(e.message, 'error'))} onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(p.id).catch(err => toast(err.message, 'error')) } }}>
      <div style={{ flex: 1 }}><b>{p.brief}</b><p><span className="pill">{p.status}</span> <span className="pill">{p.duration}s</span> {p.niche_name && <span className="pill ok">{p.niche_name}</span>} {p.style && <span className="pill">{p.style}</span>}</p></div>
      <button className="btn bad sm" aria-label="Delete project" title="Delete project" onClick={e => delProj(e, p.id)}>✕</button>
    </div>)}</div> : <Empty title="No motion reels yet">Click “+ New Motion Reel” to turn a script or topic into an animated video.</Empty>}
    {browseCards && <MotionCardDrawer onClose={() => setBrowseCards(false)} />}
  </>

  const canJump = (i) => {
    if (i === 0) return !pr.id
    if (i === 1) return Boolean(pr.script)
    if (i === 2) return Boolean(pr.script)
    if (i === 3) return Boolean(pr.script && sty)
    return false
  }
  const jumpStep = (nextStep) => {
    if (step === 3 && nextStep !== 3 && finalRendering) {
      if (!confirm('A final MP4 render is still running. Leave this step?')) return
    }
    setStep(nextStep)
  }

  return <>
    <div className="head">
      <button className="btn ghost sm" onClick={() => {
        if (finalRendering && !confirm('A final MP4 render is still running. Leave this project?')) return
        setPr(null); load()
      }}>← All Motion Reels</button>
    </div>
    <div className="steps">
      {STEPS.map((s, i) => (
        <button
          key={s}
          type="button"
          className={i === step ? 'on' : i < step ? 'past' : ''}
          disabled={!canJump(i)}
          style={{ background: 'none', border: 0, cursor: canJump(i) ? 'pointer' : 'default', color: 'inherit', font: 'inherit' }}
          onClick={() => canJump(i) && jumpStep(i)}
        >
          {i + 1}. {s}
        </button>
      ))}
    </div>
    {step === 0 && <Brief initialPrompt={initialPrompt} vsStatus={vsStatus} onCreated={p => { setPr(p); setSty(p.style || { style: initialStyle || 'whiteboard_comic', accent: null, transition: 'fade' }); clearInitial && clearInitial(); setStep(1) }} />}
    {step === 1 && pr.script && <Script pr={pr} setPr={setPr} vsStatus={vsStatus} next={() => setStep(2)} />}
    {step === 2 && <Style pr={pr} sty={sty} back={() => setStep(1)} next={s => { setSty(s); setStep(3) }} />}
    {step === 3 && sty && <Final pr={pr} setPr={setPr} sty={sty} back={() => jumpStep(2)} onBusyChange={setFinalRendering} />}
  </>
}
