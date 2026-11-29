import { useState } from 'react'

export function SafeZoneOverlay({ platform = 'all', show = true }) {
  if (!show || platform === 'off') return null

  const dims = {
    all: { top: '12.5%', right: '19%', left: '4%', bottom: '22%', label: 'COMBINED SAFE ZONE', footer: '@creator · Caption & CTA Stack' },
    tiktok: { top: '12%', right: '19%', left: '4%', bottom: '22%', label: 'TIKTOK 9:16', footer: '@creator · Sound & For You UI' },
    reels: { top: '11%', right: '16%', left: '4%', bottom: '20%', label: 'INSTAGRAM REELS', footer: '@creator · Reels Audio & Captions' },
    shorts: { top: '10%', right: '17%', left: '4%', bottom: '18%', label: 'YOUTUBE SHORTS', footer: '@channel · Subscribe & Title Bar' },
  }[platform] || { top: '12.5%', right: '19%', left: '4%', bottom: '22%', label: String(platform).toUpperCase(), footer: '@creator · Reserved UI' }

  return (
    <div
      className="safe-zone-overlay"
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        pointerEvents: 'none',
        zIndex: 10,
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        overflow: 'hidden',
        boxSizing: 'border-box',
      }}
    >
      {/* Top Unsafe Header Zone */}
      <div
        style={{
          height: dims.top,
          background: 'rgba(239, 68, 68, 0.16)',
          borderBottom: '2px dashed rgba(239, 68, 68, 0.85)',
          padding: '6px 12px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          color: '#fff',
          fontSize: 10.5,
          fontWeight: 700,
          textShadow: '0 1px 3px rgba(0,0,0,0.8)',
        }}
      >
        <span>Top UI Zone (Notch / Search / Tabs)</span>
        <span className="pill" style={{ background: 'rgba(0,0,0,0.6)', color: '#fff', fontSize: 10 }}>
          {dims.label}
        </span>
      </div>

      {/* Middle Safe Zone Container */}
      <div style={{ flex: 1, position: 'relative', display: 'flex' }}>
        {/* Left Safe Guide */}
        <div
          style={{
            width: dims.left,
            borderRight: '1px dotted rgba(34, 197, 94, 0.4)',
          }}
        />

        {/* Center Safe Content Area */}
        <div
          style={{
            flex: 1,
            position: 'relative',
            border: '2px dashed rgba(34, 197, 94, 0.8)',
            margin: '4px',
            borderRadius: 8,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <div
            style={{
              position: 'absolute',
              top: 6,
              left: 8,
              fontSize: 10,
              fontWeight: 700,
              color: '#4ade80',
              background: 'rgba(0,0,0,0.7)',
              padding: '2px 6px',
              borderRadius: 4,
            }}
          >
            Safe Center ({dims.label})
          </div>
        </div>

        {/* Right Sidebar Unsafe UI Zone (Buttons) */}
        <div
          style={{
            width: dims.right,
            background: 'rgba(239, 68, 68, 0.16)',
            borderLeft: '2px dashed rgba(239, 68, 68, 0.85)',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'flex-end',
            alignItems: 'center',
            paddingBottom: 16,
            gap: 12,
            color: '#fff',
          }}
        >
          {/* Mock Platform Buttons */}
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 2 }}>
            <div style={{ width: 26, height: 26, borderRadius: '50%', background: 'rgba(255,255,255,0.4)', border: '1px solid #fff' }} />
            <span style={{ fontSize: 8.5 }}>Profile</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 2 }}>
            <div style={{ fontSize: 16 }}>♥</div>
            <span style={{ fontSize: 8.5 }}>Like</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 2 }}>
            <div style={{ fontSize: 16 }}>💬</div>
            <span style={{ fontSize: 8.5 }}>Comment</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 2 }}>
            <div style={{ fontSize: 15 }}>↗</div>
            <span style={{ fontSize: 8.5 }}>Share</span>
          </div>
          <div style={{ width: 22, height: 22, borderRadius: '50%', background: 'rgba(255,255,255,0.3)', border: '2px solid #fff', marginTop: 4 }} />
        </div>
      </div>

      {/* Bottom Unsafe Caption / Description Zone */}
      <div
        style={{
          height: dims.bottom,
          background: 'rgba(239, 68, 68, 0.18)',
          borderTop: '2px dashed rgba(239, 68, 68, 0.85)',
          padding: '8px 12px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'flex-end',
          color: '#fff',
          textShadow: '0 1px 3px rgba(0,0,0,0.8)',
        }}
      >
        <div style={{ fontSize: 11, fontWeight: 700 }}>{dims.footer}</div>
        <div style={{ fontSize: 9.5, opacity: 0.85, marginTop: 2 }}>
          Reserved bottom overlay ({dims.bottom}) — captions sit safely above this line
        </div>
        <div style={{ fontSize: 9.5, marginTop: 4, display: 'flex', alignItems: 'center', gap: 4 }}>
          <span>Original Sound - Trending Audio</span>
        </div>
      </div>
    </div>
  )
}

export function SafeZoneToggle({ platform, setPlatform, show, setShow }) {
  const toggle = () => {
    const next = !show
    setShow(next)
    try { localStorage.setItem('cf_safezone_on', next ? '1' : '0') } catch {}
  }
  const onPlat = (val) => {
    setPlatform(val)
    try { localStorage.setItem('cf_safezone_plat', val) } catch {}
  }
  return (
    <div className="row tight" style={{ alignItems: 'center', margin: '6px 0' }}>
      <button
        type="button"
        className={'btn sm ' + (show ? 'ok' : 'ghost')}
        onClick={toggle}
        title="Toggle TikTok / Reels / Shorts touch boundaries"
      >
        🛡 {show ? 'Safe Zones ON' : 'Show Safe Zones'}
      </button>
      {show && (
        <select
          value={platform}
          onChange={e => onPlat(e.target.value)}
          style={{ width: 'auto', padding: '4px 8px', fontSize: 12 }}
        >
          <option value="all">All Platforms (Combined Safe Zone)</option>
          <option value="tiktok">TikTok (9:16)</option>
          <option value="reels">Instagram Reels (9:16)</option>
          <option value="shorts">YouTube Shorts (9:16)</option>
        </select>
      )}
    </div>
  )
}
