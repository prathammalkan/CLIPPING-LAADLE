import React, { useState, useCallback, createContext, useContext } from 'react'

const T = createContext(() => {})
export const useToast = () => useContext(T)

export function ToastHost({ children }) {
  const [list, set] = useState([])
  const push = useCallback((msg, kind = 'info') => {
    const id = Math.random()
    set(l => [...l, { id, msg, kind }])
    setTimeout(() => set(l => l.filter(x => x.id !== id)), kind === 'error' ? 8000 : 3200)
  }, [])
  return (
    <T.Provider value={push}>
      {children}
      <div className="toasts" role="status">
        {list.map(t => <div key={t.id} className={'toast ' + t.kind}>{t.msg}</div>)}
      </div>
    </T.Provider>
  )
}

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { error: null }
  }
  static getDerivedStateFromError(error) {
    return { error }
  }
  render() {
    if (this.state.error) {
      return (
        <div className="card" style={{ margin: 24, borderColor: 'var(--red)' }}>
          <h2>Something went wrong</h2>
          <p className="sub">{String(this.state.error?.message || this.state.error)}</p>
          <button className="btn" onClick={() => { this.setState({ error: null }); location.reload() }}>Reload ClipForge</button>
        </div>
      )
    }
    return this.props.children
  }
}

export const Seg = ({ value, onChange, options, label }) => (
  <div className="seg" role="radiogroup" aria-label={label}>
    {options.map(([v, l, sub]) => (
      <button key={v} type="button" role="radio" aria-checked={value === v} className={value === v ? 'on' : ''} onClick={() => onChange(v)}>
        <b>{l}</b>{sub && <small>{sub}</small>}
      </button>
    ))}
  </div>
)

// Use <div className="field"> (NOT <label>) so clicking label text never triggers nested buttons (e.g. -.5)!
export const Field = ({ label, children, hint }) => (
  <div className="field">
    <span className="flabel">{label}</span>
    {children}
    {hint && <em>{hint}</em>}
  </div>
)

export function Ring({ v = 0 }) {
  const c = v >= 80 ? 'var(--ok)' : v >= 60 ? 'var(--amber)' : 'var(--dim)', r = 16, L = 2 * Math.PI * r
  return (
    <svg width="42" height="42" viewBox="0 0 42 42" aria-label={`score ${v}`}>
      <circle cx="21" cy="21" r={r} fill="none" stroke="var(--line)" strokeWidth="4" />
      <circle cx="21" cy="21" r={r} fill="none" stroke={c} strokeWidth="4" strokeLinecap="round" strokeDasharray={`${L * v / 100} ${L}`} transform="rotate(-90 21 21)" />
      <text x="21" y="25" textAnchor="middle" fontSize="12" fontWeight="700" fill="var(--ink)">{Math.round(v)}</text>
    </svg>
  )
}

export const Spinner = () => <span className="spin" aria-hidden />
export const Empty = ({ title, children }) => <div className="empty"><h3>{title}</h3><p>{children}</p></div>

export function useCopyToClipboard(timeout = 1500) {
  const [copied, setCopied] = useState(false)
  const copy = async (text) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), timeout)
    } catch {}
  }
  return [copied, copy]
}

export function SkeletonCard({ lines = 3 }) {
  return (
    <div className="skeleton-card">
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className={`skeleton skeleton-line ${['w80','w60','w40'][i % 3]}`} />
      ))}
    </div>
  )
}
