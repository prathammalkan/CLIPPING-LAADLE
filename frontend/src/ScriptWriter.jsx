import { useState, useEffect } from 'react'
import { api } from './api.js'
import { Field, Spinner, useToast } from './ui.jsx'

const DEFAULT_STYLES = [
  {
    id: 'story_mythology',
    name: 'Mythological & Historical Story',
    desc: 'Layered 2D/3D characters, ancient temples, dramatic skies & narrative voice (Reference Spec)',
    icon: '🕉️',
  },
  {
    id: 'explainer_3d',
    name: '3D Character & Whiteboard Explainer',
    desc: '3D characters at desk, whiteboard diagrams, modern tech concepts (Reference Spec)',
    icon: '💻',
  },
  {
    id: 'vector_motion',
    name: 'Vector Motion & Kinetic Typography',
    desc: 'Snappy vector icons, animated cards, punchy typography & sound effects',
    icon: '⚡',
  },
  {
    id: 'minimal_apple',
    name: 'Minimal Clean / Apple Keynote',
    desc: 'Dark canvas, floating glass cards, clean statistics & high-end pacing',
    icon: '🍏',
  },
]

export default function ScriptWriter({ onOpenInMotion, initialPrompt = '' }) {
  const toast = useToast()
  const [styles, setStyles] = useState(DEFAULT_STYLES)
  const [topic, setTopic] = useState(initialPrompt)
  const [duration, setDuration] = useState(45)
  const [language, setLanguage] = useState('hindi')
  const [tone, setTone] = useState('dramatic')
  const [styleId, setStyleId] = useState('story_mythology')
  const [charType, setCharType] = useState('2d_and_3d')
  const [busy, setBusy] = useState(false)
  const [sending, setSending] = useState(false)
  const [scriptResult, setScriptResult] = useState(null)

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
    try {
      const data = await api.scriptwriter.generate({
        topic: topic.trim(),
        duration: Number(duration),
        language,
        tone,
        style_id: styleId,
        character_type: charType,
      })
      if (!data.ok) throw new Error(data.detail || 'Script generation failed')
      setScriptResult(data.script)
      toast('Detailed motion script generated successfully!', 'ok')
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
        gender: 'male',
        sfx_on: true,
      })
      if (!data.ok) throw new Error(data.detail || 'Failed to send to Studio')
      toast('Script loaded into Motion Studio!', 'ok')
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
    <div style={{ maxWidth: 960, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Header Banner */}
      <div style={{
        background: 'linear-gradient(135deg, rgba(99,102,241,0.15), rgba(168,85,247,0.12))',
        border: '1px solid var(--line2)',
        borderRadius: 14,
        padding: '20px 24px',
      }}>
        <div className="head" style={{ marginBottom: 6 }}>
          <div>
            <h1 style={{ margin: 0, fontSize: 24, fontWeight: 800 }}>AI Motion Script Writer</h1>
            <p className="sub" style={{ margin: '4px 0 0', fontSize: 13.5 }}>
              Generates structured, scene-by-scene visual breakdowns designed specifically for Motion Reel Studio.
              Uses automatic multi-key rotation and Gemini/Groq failover.
            </p>
          </div>
          <span className="pill ok">Structured Scene Engine</span>
        </div>
      </div>

      {/* Input Parameters */}
      <div className="card">
        <h2 style={{ marginBottom: 12 }}>1. Reel Concept &amp; Topic</h2>
        <Field label="What is your reel about?" hint="Describe the story, history, concept, or tech topic">
          <textarea
            rows={3}
            value={topic}
            onChange={e => setTopic(e.target.value)}
            placeholder="e.g. Story of why Rama had to leave Ayodhya and how Yama came in disguise..."
            style={{ fontSize: 14, padding: '10px 12px' }}
          />
        </Field>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12, marginTop: 12 }}>
          <Field label="Video Length">
            <div className="row tight">
              {[30, 45, 60].map(d => (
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

          <Field label="Narration Language">
            <select value={language} onChange={e => setLanguage(e.target.value)}>
              <option value="hindi">Pure Hindi (Devanagari Narrator)</option>
              <option value="hinglish">Pure Hinglish (Roman Script)</option>
              <option value="english">Punchy English</option>
            </select>
          </Field>

          <Field label="Narrative Tone">
            <select value={tone} onChange={e => setTone(e.target.value)}>
              <option value="dramatic">Dramatic &amp; Epic</option>
              <option value="mythological">Mythological / Cultural</option>
              <option value="educational">Informative &amp; Clear</option>
              <option value="curiosity">High-Curiosity Hook</option>
            </select>
          </Field>

          <Field label="Character Assets">
            <select value={charType} onChange={e => setCharType(e.target.value)}>
              <option value="2d_and_3d">2D &amp; 3D Characters + Vectors</option>
              <option value="2d">2D Storybook / Silhouette</option>
              <option value="3d">3D Character Model</option>
              <option value="vector">Vector Icons &amp; Diagrams</option>
            </select>
          </Field>
        </div>
      </div>

      {/* Style Presets */}
      <div className="card">
        <h2 style={{ marginBottom: 12 }}>2. Visual Style (Reference Match)</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: 10 }}>
          {styles.map(s => (
            <button
              key={s.id}
              type="button"
              className={'btn ghost' + (styleId === s.id ? ' on' : '')}
              style={{
                padding: '14px 12px',
                textAlign: 'left',
                display: 'flex',
                flexDirection: 'column',
                gap: 6,
                border: `1.5px solid ${styleId === s.id ? 'var(--accent)' : 'var(--line)'}`,
                background: styleId === s.id ? 'var(--accent-soft)' : 'var(--panel2)',
                borderRadius: 10,
              }}
              onClick={() => setStyleId(s.id)}
            >
              <div style={{ fontSize: 24 }}>{s.icon || '✨'}</div>
              <div style={{ fontWeight: 700, fontSize: 13 }}>{s.name}</div>
              <div style={{ fontSize: 11, color: 'var(--dim)', lineHeight: 1.3 }}>{s.desc || s.style_hint || ''}</div>
            </button>
          ))}
        </div>

        <div style={{ marginTop: 16, textAlign: 'right' }}>
          <button className="btn" disabled={busy || !topic.trim()} onClick={handleGenerate} style={{ minWidth: 200 }}>
            {busy ? <><Spinner /> Directing Scenes…</> : '⚡ Generate Structured Motion Script'}
          </button>
        </div>
      </div>

      {/* Generated Script Result */}
      {scriptResult && (
        <div className="card" style={{ border: '1.5px solid var(--ok)', background: 'var(--panel2)' }}>
          <div className="head" style={{ marginBottom: 14 }}>
            <div>
              <span className="pill ok" style={{ marginBottom: 6 }}>Script Ready</span>
              <h2 style={{ margin: 0 }}>{scriptResult.title}</h2>
              <p className="sub" style={{ margin: '4px 0 0' }}>Hook: "{scriptResult.hook}"</p>
            </div>
            <button className="btn ok" disabled={sending} onClick={handleSendToStudio} style={{ minWidth: 180 }}>
              {sending ? <><Spinner /> Loading…</> : '🚀 Send to Motion Studio & Preview'}
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {(scriptResult.scenes || []).map((s, idx) => (
              <div
                key={idx}
                className="sw-scene-row"
              >
                <div>
                  <span className="pill" style={{ fontWeight: 700 }}>Scene {(s.id ?? idx) + 1}</span>
                  <div style={{ fontSize: 12, color: 'var(--dim)', marginTop: 4 }}>{s.dur}s</div>
                  {s.camera && <div style={{ fontSize: 11, color: 'var(--accent)', marginTop: 2 }}>📷 {s.camera}</div>}
                  {s.sfx && <div style={{ fontSize: 11, color: 'var(--amber)', marginTop: 2 }}>🔊 {s.sfx}</div>}
                </div>

                <div>
                  <div style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: 1, color: 'var(--accent)', fontWeight: 700 }}>
                    {s.kicker || 'SCENE'}
                  </div>
                  <div style={{ fontWeight: 700, fontSize: 14, marginTop: 2, color: '#fff' }}>
                    {s.headline}
                  </div>
                  <div style={{ fontSize: 13, color: 'var(--ok)', marginTop: 6, fontStyle: 'italic' }}>
                    🎙 "{s.say}"
                  </div>
                </div>

                <div style={{ fontSize: 12, color: 'var(--dim)', background: 'rgba(0,0,0,0.2)', padding: '8px 10px', borderRadius: 6 }}>
                  <b>Visual Layer:</b> {s.visual_direction || '2D/3D characters & dynamic background'}
                </div>
              </div>
            ))}
          </div>

          <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button className="btn ok" disabled={sending} onClick={handleSendToStudio}>
              {sending ? <><Spinner /> Loading…</> : '🚀 Send to Motion Studio & Preview'}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
