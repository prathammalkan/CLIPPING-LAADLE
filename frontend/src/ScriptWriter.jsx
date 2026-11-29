import { useState, useEffect } from 'react'
import { api } from './api.js'
import { Field, Spinner, useToast } from './ui.jsx'

const DEFAULT_STYLES = [
  {
    id: 'auto',
    name: 'Chief AI Auto-Direct (Best Fit)',
    desc: 'Chief AI analyzes your topic, selects the ideal visual engine, voice gender, skill chain & motion rhythm automatically.',
    icon: '🧠',
    engine_style: 'auto',
  },
  {
    id: 'story_mythology',
    name: 'Mythological & Historical Epic',
    desc: 'Kalamkari / Folk Katha tapestry art, ancient temples, dramatic skies & narrative voice',
    icon: '🕉️',
    engine_style: 'kalamkari_epic',
  },
  {
    id: 'doc_vox',
    name: 'Vox Paper Collage Documentary',
    desc: 'Torn-paper collages, archival receipts, crimson/yellow highlights & documentary pacing',
    icon: '📰',
    engine_style: 'vox_paper',
  },
  {
    id: 'explainer_3d',
    name: 'Whiteboard & Diagram Explainer',
    desc: 'Clean visual metaphors, comparison cards, flowcharts, sketch accents & crisp modern breakdown',
    icon: '💻',
    engine_style: 'whiteboard_comic',
  },
  {
    id: 'cyber_tech',
    name: 'AI / Tech CRT Terminal',
    desc: 'High-contrast phosphor glow, code/benchmark cards, matrix stats & rapid kinetic cuts',
    icon: '🖥️',
    engine_style: 'crt',
  },
  {
    id: 'investigation',
    name: 'Dark Case-File Investigation',
    desc: 'Classified folders, timeline evidence, redacted stamps & suspenseful interrogation rhythm',
    icon: '🕵️',
    engine_style: 'investigation',
  },
  {
    id: 'minimal_apple',
    name: 'Apple Keynote & Swiss Typography',
    desc: 'Minimal dark stage, spring typography, bold stat callouts & glassmorphic motion cards',
    icon: '🍏',
    engine_style: 'keynote',
  },
  {
    id: 'vector_motion',
    name: 'Kallaway Kinetic & HyperFrames',
    desc: 'Snappy GSAP motion cards, stacked numbers, word-sweep callouts & aggressive retention hooks',
    icon: '⚡',
    engine_style: 'kinetic',
  },
  {
    id: 'blueprint',
    name: 'Engineering Blueprint Schematic',
    desc: 'Technical drafting grid, step-by-step architecture flows & crisp schematic annotations',
    icon: '📐',
    engine_style: 'blueprint',
  },
  {
    id: 'poetic_miniature',
    name: 'Mughal Miniature & Poetic Atelier',
    desc: 'Hand-crafted gouache framing, warm ivory & saffron accents, measured poetic cadence',
    icon: '🪷',
    engine_style: 'mughal_miniature',
  },
]

export default function ScriptWriter({ onOpenInMotion, initialPrompt = '' }) {
  const toast = useToast()
  const [styles, setStyles] = useState(DEFAULT_STYLES)
  const [topic, setTopic] = useState(initialPrompt)
  const [duration, setDuration] = useState(45)
  const [language, setLanguage] = useState('hindi_hinglish')
  const [tone, setTone] = useState('dramatic')
  const [styleId, setStyleId] = useState('auto')
  const [charType, setCharType] = useState('2d_and_3d')
  const [ctaKeyword, setCtaKeyword] = useState('')
  const [brandHandle, setBrandHandle] = useState('')
  const [autoAssets, setAutoAssets] = useState(true)
  const [artEngine, setArtEngine] = useState('auto')
  const [busy, setBusy] = useState(false)
  const [sending, setSending] = useState(false)
  const [scriptResult, setScriptResult] = useState(null)
  const [directorPlan, setDirectorPlan] = useState(null)

  useEffect(() => {
    if (initialPrompt && !topic) setTopic(initialPrompt)
  }, [initialPrompt])

  useEffect(() => {
    api.scriptwriter.templates().then((r) => {
      if (r?.templates?.length) setStyles(r.templates)
    }).catch(() => {})
  }, [])

  const handleGenerate = async () => {
    if (!topic.trim()) {
      toast('Please enter a topic or concept brief', 'error')
      return
    }
    setBusy(true)
    setScriptResult(null)
    setDirectorPlan(null)
    try {
      const data = await api.scriptwriter.generate({
        topic: topic.trim(),
        duration: Number(duration),
        language,
        tone,
        style_id: styleId,
        character_type: charType,
        cta_keyword: ctaKeyword.trim(),
        brand_handle: brandHandle.trim(),
      })
      if (!data.ok) throw new Error(data.detail || 'Script generation failed')
      setScriptResult(data.script)
      setDirectorPlan(data.director_plan || data.script?.director_plan || null)
      toast('Chief AI Showrunner choreography ready!', 'ok')
    } catch (e) {
      toast(e.message, 'error')
    } finally {
      setBusy(false)
    }
  }

  const handleSendToStudio = async () => {
    if (!scriptResult) return
    setSending(true)
    try {
      const data = await api.scriptwriter.sendToStudio({
        script: scriptResult,
        style_id: styleId,
        gender: directorPlan?.voice_gender || 'male',
        sfx_on: true,
        auto_assets: autoAssets,
        art_engine: artEngine,
      })
      if (!data.ok) throw new Error(data.detail || 'Failed to send to Studio')
      const a = data.assets || {}
      const assetSummary = autoAssets
        ? ` (${a.generated || 0} art, ${a.archived || 0} archives, ${a.cards || 0} cards)`
        : ''
      toast(`Loaded into Motion Studio [${data.motion_style || 'auto'}]${assetSummary}`, 'ok')
      if (onOpenInMotion) {
        onOpenInMotion(data.project_id)
      }
    } catch (e) {
      toast(e.message, 'error')
    } finally {
      setSending(false)
    }
  }

  return (
    <div style={{ maxWidth: 980, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Header Banner */}
      <div style={{
        background: 'linear-gradient(135deg, rgba(99,102,241,0.16), rgba(168,85,247,0.12))',
        border: '1px solid var(--line2)',
        borderRadius: 14,
        padding: '20px 24px',
      }}>
        <div className="head" style={{ marginBottom: 6 }}>
          <div>
            <h1 style={{ margin: 0, fontSize: 24, fontWeight: 800 }}>Chief AI Motion Script Writer &amp; Director</h1>
            <p className="sub" style={{ margin: '4px 0 0', fontSize: 13.5 }}>
              Multi-stage Showrunner that selects the optimal genre engine, activates skill choreography, writes clean Hindi audio + synced Hinglish captions,
              and builds scene artwork &amp; motion cards automatically.
            </p>
          </div>
          <span className="pill ok">Chief Showrunner Engine</span>
        </div>
      </div>

      {/* Input Parameters */}
      <div className="card">
        <h2 style={{ marginBottom: 12 }}>1. Reel Concept &amp; Showrunner Brief</h2>
        <Field label="What is your reel about?" hint="Topic, thesis, comparison, story, or explainer concept">
          <textarea
            rows={3}
            value={topic}
            onChange={e => setTopic(e.target.value)}
            placeholder="e.g. Why India built UPI instead of relying on Visa/Mastercard, with real adoption numbers and drama..."
            style={{ fontSize: 14, padding: '10px 12px' }}
          />
        </Field>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12, marginTop: 12 }}>
          <Field label="Video Length">
            <div className="row tight">
              {[24, 30, 45, 60].map(d => (
                <button
                  key={d}
                  type="button"
                  className={'btn sm ' + (duration === d ? 'ok' : 'ghost')}
                  onClick={() => setDuration(d)}
                >
                  {d}s
                </button>
              ))}
            </div>
          </Field>

          <Field label="Audio &amp; Caption Mode">
            <select value={language} onChange={e => setLanguage(e.target.value)}>
              <option value="hindi_hinglish">Hindi Audio + Hinglish Captions (Recommended)</option>
              <option value="hinglish">Hinglish Audio + Hinglish Captions</option>
              <option value="hindi">Pure Hindi Audio + Devanagari Captions</option>
              <option value="english">Punchy English Audio + Captions</option>
            </select>
          </Field>

          <Field label="Narrative Tone">
            <select value={tone} onChange={e => setTone(e.target.value)}>
              <option value="dramatic">Dramatic &amp; Epic</option>
              <option value="mythological">Mythological / Cultural</option>
              <option value="educational">Informative &amp; Clear</option>
              <option value="curiosity">High-Curiosity Hook</option>
              <option value="investigative">Investigative Case File</option>
            </select>
          </Field>

          <Field label="Asset Direction">
            <select value={charType} onChange={e => setCharType(e.target.value)}>
              <option value="2d_and_3d">Hybrid AI Art + Archives + Motion Cards</option>
              <option value="2d">2D Storybook / Illustrated</option>
              <option value="3d">3D Character &amp; Scene Renders</option>
              <option value="vector">Vector Diagrams, Flowcharts &amp; HUD</option>
            </select>
          </Field>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 12, marginTop: 12 }}>
          <Field label="CTA Comment Keyword (Optional)" hint="Used if final scene is a CTA funnel">
            <input
              value={ctaKeyword}
              onChange={e => setCtaKeyword(e.target.value)}
              placeholder="e.g. PROMPT, GUIDE, BLUEPRINT"
            />
          </Field>
          <Field label="Brand Handle (Optional)" hint="Rendered subtly in opener / payoff">
            <input
              value={brandHandle}
              onChange={e => setBrandHandle(e.target.value)}
              placeholder="e.g. @clipforge"
            />
          </Field>
          <Field label="Art Generator Engine">
            <select value={artEngine} onChange={e => setArtEngine(e.target.value)}>
              <option value="auto">Auto (Gemini / Pollinations + CC0 Archives)</option>
              <option value="pollinations">Pollinations Free Flux Image</option>
            </select>
          </Field>
        </div>

        <label style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 12, fontSize: 13 }}>
          <input type="checkbox" checked={autoAssets} onChange={e => setAutoAssets(e.target.checked)} />
          Auto-Build Visual Bible, Scene Art, CC0 Archives &amp; Motion Cards on Send to Studio
        </label>
      </div>

      {/* Style Presets */}
      <div className="card">
        <h2 style={{ marginBottom: 12 }}>2. Director Preset &amp; Visual Universe</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: 10 }}>
          {styles.map(s => (
            <button
              key={s.id}
              type="button"
              className={'btn ghost' + (styleId === s.id ? ' on' : '')}
              style={{
                padding: '13px 12px',
                textAlign: 'left',
                display: 'flex',
                flexDirection: 'column',
                gap: 5,
                border: `1.5px solid ${styleId === s.id ? 'var(--accent)' : 'var(--line)'}`,
                background: styleId === s.id ? 'var(--accent-soft)' : 'var(--panel2)',
                borderRadius: 10,
              }}
              onClick={() => setStyleId(s.id)}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: 22 }}>{s.icon || '✨'}</span>
                {s.engine_style && <span className="pill" style={{ fontSize: 10 }}>{s.engine_style}</span>}
              </div>
              <div style={{ fontWeight: 700, fontSize: 13 }}>{s.name}</div>
              <div style={{ fontSize: 11, color: 'var(--dim)', lineHeight: 1.35 }}>{s.desc || s.style_hint || ''}</div>
            </button>
          ))}
        </div>

        <div style={{ marginTop: 16, textAlign: 'right' }}>
          <button className="btn" disabled={busy || !topic.trim()} onClick={handleGenerate} style={{ minWidth: 230 }}>
            {busy ? <><Spinner /> Choreographing Reel…</> : '⚡ Direct Full Motion Script'}
          </button>
        </div>
      </div>

      {/* Chief Director Plan & Generated Script */}
      {scriptResult && (
        <div className="card" style={{ border: '1.5px solid var(--ok)', background: 'var(--panel2)' }}>
          <div className="head" style={{ marginBottom: 14 }}>
            <div>
              <span className="pill ok" style={{ marginBottom: 6 }}>Showrunner Blueprint Ready</span>
              <h2 style={{ margin: 0 }}>{scriptResult.title}</h2>
              <p className="sub" style={{ margin: '4px 0 0' }}>Hook: "{scriptResult.hook}"</p>
            </div>
            <button className="btn ok" disabled={sending} onClick={handleSendToStudio} style={{ minWidth: 220 }}>
              {sending ? <><Spinner /> Building Assets &amp; Loading…</> : '🚀 Auto-Build Assets & Open Studio'}
            </button>
          </div>

          {directorPlan && (
            <div style={{
              background: 'rgba(15, 23, 42, 0.55)',
              border: '1px solid var(--line)',
              borderRadius: 10,
              padding: '12px 14px',
              marginBottom: 14,
              display: 'flex',
              flexDirection: 'column',
              gap: 8,
            }}>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, alignItems: 'center' }}>
                <span className="pill ok">Engine: {directorPlan.motion_style || 'auto'}</span>
                <span className="pill">Genre: {directorPlan.genre || 'general'}</span>
                <span className="pill">Voice: {directorPlan.voice_id || directorPlan.voice_gender} ({directorPlan.speech_rate || '+0%'})</span>
                <span className="pill">Transition: {directorPlan.transition || 'smooth'}</span>
                {directorPlan.caption_strategy && <span className="pill">Captions: {directorPlan.caption_strategy}</span>}
              </div>
              {directorPlan.persistent_world && (
                <div style={{ fontSize: 12.5, color: 'var(--fg)' }}>
                  <b>Persistent Visual World:</b> {directorPlan.persistent_world}
                </div>
              )}
              {directorPlan.visual_palette_note && (
                <div style={{ fontSize: 12, color: 'var(--dim)' }}>
                  <b>Art &amp; Palette:</b> {directorPlan.visual_palette_note}
                </div>
              )}
              {directorPlan.skill_chain?.length > 0 && (
                <div style={{ fontSize: 11.5, color: 'var(--accent)' }}>
                  <b>Activated Skills:</b> {directorPlan.skill_chain.join(' · ')}
                </div>
              )}
              {directorPlan.research_facts?.length > 0 && (
                <div style={{ fontSize: 11.5, color: 'var(--dim)' }}>
                  <b>Grounded Facts:</b> {directorPlan.research_facts.join(' | ')}
                </div>
              )}
            </div>
          )}

          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {(scriptResult.scenes || []).map((s, idx) => (
              <div key={idx} className="sw-scene-row">
                <div>
                  <span className="pill" style={{ fontWeight: 700 }}>Scene {(s.id ?? idx) + 1}</span>
                  <div style={{ fontSize: 12, color: 'var(--dim)', marginTop: 4 }}>{s.dur}s</div>
                  {s.shot_type && <div style={{ fontSize: 11, color: 'var(--ok)', marginTop: 3, fontWeight: 600 }}>🎬 {s.shot_type}</div>}
                  {s.camera && <div style={{ fontSize: 11, color: 'var(--accent)', marginTop: 2 }}>📷 {s.camera}</div>}
                  {s.sfx && <div style={{ fontSize: 11, color: 'var(--amber)', marginTop: 2 }}>🔊 {s.sfx}</div>}
                  {s.stamp && <div className="pill" style={{ fontSize: 10, marginTop: 4 }}>{s.stamp}</div>}
                </div>

                <div>
                  <div style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: 1, color: 'var(--accent)', fontWeight: 700 }}>
                    {s.kicker || 'SCENE'} {s.stat ? `· ${s.stat}` : ''}
                  </div>
                  <div style={{ fontWeight: 700, fontSize: 14, marginTop: 2, color: '#fff' }}>
                    {s.headline}
                  </div>
                  {s.body && (
                    <div style={{ fontSize: 12, color: 'var(--dim)', marginTop: 3 }}>
                      {s.body}
                    </div>
                  )}
                  <div style={{ fontSize: 13, color: 'var(--ok)', marginTop: 6 }}>
                    🎙 <b>Audio:</b> "{s.say}"
                  </div>
                  {s.caption && (
                    <div style={{ fontSize: 12.5, color: '#fbbf24', marginTop: 4 }}>
                      💬 <b>Caption:</b> {s.caption}
                    </div>
                  )}
                </div>

                <div style={{ fontSize: 12, color: 'var(--dim)', background: 'rgba(0,0,0,0.2)', padding: '8px 10px', borderRadius: 6 }}>
                  <b>Visual Direction:</b> {s.visual_direction || 'Dynamic art & motion graphic layer'}
                  {s.visual_prompt && (
                    <div style={{ marginTop: 5, fontSize: 11, opacity: 0.85 }}>
                      <b>Art Prompt:</b> {s.visual_prompt}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>

          <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button className="btn ok" disabled={sending} onClick={handleSendToStudio}>
              {sending ? <><Spinner /> Building Assets &amp; Loading…</> : '🚀 Auto-Build Assets & Open Studio'}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
