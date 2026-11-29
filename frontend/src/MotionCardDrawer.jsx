import { useState, useEffect } from 'react'
import { api } from './api.js'
import { Spinner, useToast } from './ui.jsx'

export function MotionCardDrawer({ onInsertCard, onClose }) {
  const toast = useToast()
  const [q, setQ] = useState('')
  const [style, setStyle] = useState('all')
  const [purpose, setPurpose] = useState('all')
  const [data, setData] = useState(null)
  const [previewCard, setPreviewCard] = useState(null)

  const loadCards = async () => {
    try {
      const res = await api.m.library(q, style, purpose, 60)
      setData(res)
    } catch {
      // Fallback to skills endpoint if motion endpoint error
      try {
        const fallback = await api.skills.herkCards(q, style, purpose, 60)
        setData(fallback)
      } catch (err) {
        toast(err.message, 'error')
      }
    }
  }

  useEffect(() => {
    const t = setTimeout(() => { loadCards() }, q ? 160 : 0)
    return () => clearTimeout(t)
  }, [q, style, purpose])

  useEffect(() => {
    const onKey = (e) => {
      if (e.key !== 'Escape') return
      if (previewCard) setPreviewCard(null)
      else if (onClose) onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [previewCard, onClose])

  const handleInsert = (c) => {
    if (onInsertCard) {
      onInsertCard(c)
      toast(`Inserted Motion Card: ${c.id}`, 'ok')
      if (onClose) onClose()
    }
  }

  return (
    <div className="modal" role="dialog" aria-modal="true" aria-label="406 Motion Cards Library">
      <div className="card" style={{ maxWidth: 1040, maxHeight: '92vh', display: 'flex', flexDirection: 'column' }}>
        <div className="head" style={{ marginBottom: 12 }}>
          <div>
            <div className="row tight" style={{ alignItems: 'center', gap: 8 }}>
              <span style={{ fontSize: 22 }}>⚡</span>
              <h2 style={{ margin: 0 }}>406 Motion Cards Library</h2>
            </div>
            <p className="sub" style={{ margin: '4px 0 0' }}>
              106 Vox Explainer + 300 Kallaway GSAP/HyperFrames animated graphics cards.
            </p>
          </div>
          {onClose && <button className="btn ghost sm" onClick={onClose}>Close (Esc)</button>}
        </div>

        {/* Filter Controls */}
        <div className="row" style={{ gap: 10, alignItems: 'center', marginBottom: 12 }}>
          <input
            style={{ flex: 1 }}
            value={q}
            onChange={e => setQ(e.target.value)}
            placeholder="Search 406 cards (stat, timeline, quote, split, graph, counter, hook)..."
          />
          <select value={style} onChange={e => setStyle(e.target.value)} style={{ width: 220 }}>
            <option value="all">All Styles (406 Cards)</option>
            {(data?.styles || []).map(s => (
              <option key={s.id} value={s.id}>{s.name} ({s.count})</option>
            ))}
          </select>
          {data?.purposes?.length > 0 && (
            <select value={purpose} onChange={e => setPurpose(e.target.value)} style={{ width: 180 }}>
              <option value="all">All Purposes</option>
              {data.purposes.map(p => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          )}
        </div>

        {/* Cards Grid */}
        <div style={{ flex: 1, overflow: 'auto' }}>
          {!data ? (
            <Spinner />
          ) : (
            <>
              <div style={{ fontSize: 12, color: 'var(--dim)', marginBottom: 8 }}>
                Showing <b>{data.cards?.length || 0}</b> of {data.total || 406} motion cards
              </div>
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))',
                  gap: 12,
                }}
              >
                {data.cards?.map(c => (
                  <div
                    key={c.id}
                    className="card"
                    style={{
                      margin: 0,
                      padding: 12,
                      display: 'flex',
                      flexDirection: 'column',
                      borderRadius: 10,
                      background: 'var(--panel2)',
                      border: '1px solid var(--line)',
                    }}
                  >
                    <div className="row tight" style={{ justifyContent: 'space-between', alignItems: 'center' }}>
                      <b style={{ fontSize: 13 }} className="trunc">{c.id}</b>
                      <span className="pill ok" style={{ fontSize: 10 }}>{c.tier}</span>
                    </div>

                    <div style={{ fontSize: 11, color: 'var(--dim)', marginTop: 4 }}>
                      Style: <b>{c.style_name || c.style}</b>
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--accent)', marginTop: 2 }}>
                      Purpose: <b>{c.purpose}</b>
                    </div>

                    {c.slots?.length > 0 && (
                      <div style={{ fontSize: 10, color: 'var(--dim)', marginTop: 4 }} className="trunc">
                        Slots: {c.slots.join(', ')}
                      </div>
                    )}

                    <div className="row tight" style={{ marginTop: 'auto', paddingTop: 10 }}>
                      <button
                        className="btn sm ghost"
                        style={{ flex: 1 }}
                        onClick={() => setPreviewCard(c)}
                      >
                        Preview
                      </button>
                      {onInsertCard && (
                        <button
                          className="btn sm ok"
                          style={{ flex: 1 }}
                          onClick={() => handleInsert(c)}
                        >
                          + Insert
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>

        {/* Live Interactive Preview Modal */}
        {previewCard && (
          <div className="modal">
            <div className="card" style={{ maxWidth: 880, background: '#0a0a0c' }}>
              <div className="head" style={{ marginBottom: 10 }}>
                <div>
                  <h3 style={{ margin: 0 }}>Live Card: {previewCard.id}</h3>
                  <p className="sub" style={{ margin: '2px 0 0' }}>
                    {previewCard.style_name || previewCard.style} · Purpose: {previewCard.purpose}
                  </p>
                </div>
                <div className="row tight">
                  {onInsertCard && (
                    <button className="btn sm ok" onClick={() => { handleInsert(previewCard); setPreviewCard(null) }}>
                      Insert into Reel
                    </button>
                  )}
                  <button className="btn ghost sm" onClick={() => setPreviewCard(null)}>Close</button>
                </div>
              </div>
              <iframe
                title={previewCard.id}
                src={api.skills.herkCardUrl(previewCard.id)}
                style={{
                  width: '100%',
                  height: 480,
                  border: '1px solid var(--line)',
                  borderRadius: 8,
                  background: '#000',
                }}
              />
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
