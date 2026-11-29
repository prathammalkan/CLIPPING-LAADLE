import { useState, useEffect } from 'react'
import { api } from './api.js'
import { useToast, Spinner, Field } from './ui.jsx'

export function YouTubePublishModal({ videoPath, defaultTitle = '', onClose }) {
  const toast = useToast()
  const [st, setSt] = useState(null)
  const [busy, setBusy] = useState('')
  const [cfg, setCfg] = useState({ client_id: '', client_secret: '' })
  const [authUrl, setAuthUrl] = useState('')
  const [authCode, setAuthCode] = useState('')

  // Publish Form
  const [title, setTitle] = useState(defaultTitle ? `${defaultTitle} #Shorts` : 'My Viral Short #Shorts')
  const [desc, setDesc] = useState('#Shorts #ClipForge #Viral')
  const [privacy, setPrivacy] = useState('public')
  const [published, setPublished] = useState(null)

  const loadStatus = async () => {
    try {
      const res = await api.youtube.status()
      setSt(res)
    } catch (e) {
      setSt({ connected: false, error: e.message })
    }
  }

  useEffect(() => {
    loadStatus()
  }, [])

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape' && onClose) onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const handleSaveCredentials = async () => {
    if (!cfg.client_id || !cfg.client_secret) {
      toast('Client ID and Client Secret are required', 'error')
      return
    }
    setBusy('cfg')
    try {
      await api.youtube.configure(cfg.client_id, cfg.client_secret)
      toast('Saved credentials! Now click Get Authorization URL', 'ok')
      const urlRes = await api.youtube.authUrl()
      setAuthUrl(urlRes.auth_url)
    } catch (e) {
      toast(e.message, 'error')
    }
    setBusy('')
  }

  const handleGetAuthUrl = async () => {
    setBusy('auth')
    try {
      const res = await api.youtube.authUrl()
      setAuthUrl(res.auth_url)
      window.open(res.auth_url, '_blank')
    } catch (e) {
      toast(e.message, 'error')
    }
    setBusy('')
  }

  const handleExchangeCode = async () => {
    if (!authCode.trim()) return
    setBusy('code')
    try {
      await api.youtube.exchangeCode(authCode.trim())
      toast('YouTube connected successfully!', 'ok')
      await loadStatus()
      setAuthUrl('')
    } catch (e) {
      toast(e.message, 'error')
    }
    setBusy('')
  }

  const handleDisconnect = async () => {
    if (!confirm('Disconnect YouTube account?')) return
    try {
      await api.youtube.disconnect()
      toast('YouTube disconnected', 'ok')
      await loadStatus()
    } catch (e) {
      toast(e.message, 'error')
    }
  }

  const handleUpload = async () => {
    if (!videoPath) {
      toast('No video specified for upload', 'error')
      return
    }
    if (!title.trim()) {
      toast('Please enter a Shorts title before uploading', 'error')
      return
    }
    setBusy('upload')
    try {
      const res = await api.youtube.upload({
        video_path: videoPath,
        title: title.trim(),
        description: desc,
        privacy_status: privacy,
        is_short: true,
      })
      setPublished(res)
      toast('Published directly to YouTube Shorts!', 'ok')
    } catch (e) {
      toast(e.message, 'error')
    }
    setBusy('')
  }

  return (
    <div className="modal" role="dialog" aria-modal="true" aria-label="Publish YouTube Short">
      <div className="card" style={{ maxWidth: 580, maxHeight: '90vh', overflow: 'auto' }}>
        <div className="head">
          <div className="row tight" style={{ alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 20 }}>▶</span>
            <h2 style={{ margin: 0 }}>Direct YouTube Shorts Publishing</h2>
          </div>
          <button className="btn ghost sm" onClick={onClose}>Close (Esc)</button>
        </div>
        <p className="sub" style={{ margin: '4px 0 14px' }}>
          Publish 100% free via Google Cloud YouTube Data API v3 (10,000 units/day free quota, zero-bill).
        </p>

        {!st ? (
          <Spinner />
        ) : published ? (
          <div style={{ textAlign: 'center', padding: '20px 10px' }}>
            <div style={{ fontSize: 42 }}>🎉</div>
            <h3 style={{ marginTop: 10 }}>Published to YouTube Shorts!</h3>
            <p className="sub">{published.title}</p>
            <div className="row tight" style={{ justifyContent: 'center', marginTop: 16 }}>
              <a
                className="btn ok"
                href={published.shorts_url}
                target="_blank"
                rel="noreferrer"
              >
                Watch on YouTube Shorts ↗
              </a>
              <button className="btn ghost" onClick={onClose}>Done</button>
            </div>
          </div>
        ) : st.connected ? (
          <div>
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 12,
                padding: '10px 14px',
                borderRadius: 10,
                background: 'rgba(34, 197, 94, 0.12)',
                border: '1px solid var(--ok)',
                marginBottom: 16,
              }}
            >
              {st.channel_thumb && (
                <img
                  src={st.channel_thumb}
                  alt=""
                  style={{ width: 36, height: 36, borderRadius: '50%' }}
                />
              )}
              <div style={{ flex: 1 }}>
                <b style={{ color: 'var(--ok)' }}>Connected: {st.channel_title}</b>
                <div style={{ fontSize: 11, color: 'var(--dim)' }}>
                  10,000 API units/day free quota active
                </div>
              </div>
              <button className="btn ghost sm" onClick={handleDisconnect}>Disconnect</button>
            </div>

            <Field label="Shorts Title">
              <input
                value={title}
                onChange={e => setTitle(e.target.value)}
                placeholder="Hook title #Shorts"
              />
            </Field>

            <Field label="Description &amp; Tags">
              <textarea
                rows="4"
                value={desc}
                onChange={e => setDesc(e.target.value)}
                placeholder="Description with #Shorts #Viral #YouTubeShorts..."
              />
            </Field>

            <div className="row">
              <Field label="Visibility / Privacy">
                <select value={privacy} onChange={e => setPrivacy(e.target.value)}>
                  <option value="public">Public (Everyone can watch)</option>
                  <option value="unlisted">Unlisted (Only with link)</option>
                  <option value="private">Private (Only you)</option>
                </select>
              </Field>
            </div>

            <div className="row tight" style={{ marginTop: 16 }}>
              <button
                className="btn ok"
                style={{ flex: 1 }}
                disabled={busy === 'upload' || !title.trim()}
                onClick={handleUpload}
              >
                {busy === 'upload' ? <><Spinner /> Uploading to YouTube Shorts…</> : 'Publish to YouTube Shorts Now'}
              </button>
            </div>
          </div>
        ) : (
          <div>
            <div
              style={{
                padding: 12,
                borderRadius: 10,
                background: 'var(--panel2)',
                border: '1px solid var(--line)',
                marginBottom: 14,
              }}
            >
              <b>Connect Your Free Google Cloud YouTube API</b>
              <p style={{ fontSize: 12, color: 'var(--dim)', margin: '4px 0 8px' }}>
                1. Go to Google Cloud Console (console.cloud.google.com) &rarr; Enable YouTube Data API v3.<br />
                2. Create an OAuth 2.0 Client ID (Desktop App or Web App with <code>http://localhost:8000/api/publish/youtube/callback</code>).<br />
                3. Paste the Client ID and Client Secret below:
              </p>
              <Field label="Client ID">
                <input
                  value={cfg.client_id}
                  onChange={e => setCfg({ ...cfg, client_id: e.target.value })}
                  placeholder="e.g. 123456789-xxx.apps.googleusercontent.com"
                />
              </Field>
              <Field label="Client Secret">
                <input
                  type="password"
                  value={cfg.client_secret}
                  onChange={e => setCfg({ ...cfg, client_secret: e.target.value })}
                  placeholder="e.g. GOCSPX-xxxxxx"
                />
              </Field>
              <button
                className="btn sm"
                disabled={busy === 'cfg' || !cfg.client_id || !cfg.client_secret}
                onClick={handleSaveCredentials}
              >
                {busy === 'cfg' ? <Spinner /> : 'Save & Generate Auth Link'}
              </button>
            </div>

            {authUrl ? (
              <div style={{ marginTop: 12 }}>
                <p style={{ fontSize: 13 }}>
                  Authorize your Google account — if it redirects back locally it connects automatically, otherwise paste the code or full redirect URL below:
                </p>
                <div style={{ margin: '8px 0' }}>
                  <a
                    className="btn sm"
                    href={authUrl}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Open Google Authorization Page ↗
                  </a>
                </div>
                <Field label="Authorization Code or Redirect URL">
                  <input
                    value={authCode}
                    onChange={e => setAuthCode(e.target.value)}
                    placeholder="Paste code or http://localhost:8000/...?code=..."
                  />
                </Field>
                <button
                  className="btn sm ok"
                  disabled={busy === 'code' || !authCode.trim()}
                  onClick={handleExchangeCode}
                >
                  {busy === 'code' ? <Spinner /> : 'Complete YouTube Connection'}
                </button>
              </div>
            ) : (
              st.has_client_secrets && (
                <button className="btn" disabled={busy === 'auth'} onClick={handleGetAuthUrl}>
                  {busy === 'auth' ? <Spinner /> : 'Connect with Saved Credentials'}
                </button>
              )
            )}
          </div>
        )}
      </div>
    </div>
  )
}
