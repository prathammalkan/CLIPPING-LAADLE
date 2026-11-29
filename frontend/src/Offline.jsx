import { useState } from 'react'

export default function Offline({ onRetry, onOpenSettings }) {
  const [checking, setChecking] = useState(false)
  const retry = async () => {
    if (!onRetry) return window.location.reload()
    setChecking(true)
    try { await onRetry() } finally { setChecking(false) }
  }
  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      minHeight: '80vh',
      gap: 18,
      padding: 24,
      textAlign: 'center',
      color: 'var(--ink)'
    }}>
      <div style={{ fontSize: 52 }}>📡</div>
      <h1 style={{ margin: 0, fontSize: 24, fontWeight: 750, letterSpacing: '-0.02em' }}>ClipForge Backend Offline</h1>
      <p style={{ color: 'var(--dim)', maxWidth: 460, fontSize: 14.5, margin: 0, lineHeight: 1.5 }}>
        Start the ClipForge server on your host PC to create clips, render motion reels, and publish Shorts — or configure a remote Backend API URL in Settings.
      </p>
      <div style={{ background: 'var(--panel2)', padding: '10px 16px', borderRadius: 8, border: '1px solid var(--line)', fontFamily: 'ui-monospace, monospace', fontSize: 13, color: 'var(--amber)' }}>
        .\start.ps1 &nbsp;(Windows) &nbsp;|&nbsp; ./start.sh &nbsp;(Mac/Linux)
      </div>
      <div style={{ display: 'flex', gap: 10, marginTop: 6, flexWrap: 'wrap', justifyContent: 'center' }}>
        <button className="btn" disabled={checking} onClick={retry}>
          {checking ? 'Checking…' : 'Retry Connection'}
        </button>
        <button className="btn ghost" onClick={() => { window.location.hash = '#settings'; onOpenSettings?.() }}>
          Settings &amp; Remote URL
        </button>
      </div>
      <p style={{ color: 'var(--muted)', fontSize: 12, marginTop: 10 }}>
        Private, portable, and self-hosted with your own .env.local keys.
      </p>
    </div>
  )
}
