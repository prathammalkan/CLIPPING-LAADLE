export function getApiBase() {
  return (localStorage.getItem('cf_api_base') || import.meta.env.VITE_API_BASE || '').replace(/\/$/, '')
}
export function setApiBase(url) {
  let clean = (url || '').trim().replace(/\/+$/, '')
  if (clean.endsWith('/api')) clean = clean.slice(0, -4)
  if (!clean) {
    localStorage.removeItem('cf_api_base')
    return ''
  }
  if (!/^https?:\/\//i.test(clean)) {
    throw new Error('Backend URL must start with http:// or https://')
  }
  localStorage.setItem('cf_api_base', clean)
  return clean
}
export const mediaUrl = (p) => {
  if (!p) return ''
  if (/^(https?:|blob:|data:)/i.test(p)) return p
  return getApiBase() + (p.startsWith('/') ? p : '/' + p)
}
export const downloadUrl = (p, name = '') => {
  if (!p) return ''
  const clean = p.split('?')[0]
  return getApiBase() + `/api/download?path=${encodeURIComponent(clean)}&name=${encodeURIComponent(name || '')}`
}

const u = (p) => getApiBase() + p
const fmtErr = (detail) => {
  if (Array.isArray(detail)) {
    return detail.map(d => {
      if (typeof d === 'string') return d
      const loc = Array.isArray(d.loc) ? d.loc.slice(-1)[0] : ''
      return (loc ? `${loc}: ` : '') + (d.msg || JSON.stringify(d))
    }).join('; ')
  }
  if (detail && typeof detail === 'object') return detail.message || JSON.stringify(detail)
  return String(detail || '')
}

const j = async (r) => {
  const ct = (r.headers.get('content-type') || '').toLowerCase()
  if (!r.ok) {
    let m = await r.text()
    try {
      const parsed = JSON.parse(m)
      m = fmtErr(parsed.detail ?? parsed.error ?? m)
    } catch {}
    if (/^\s*<!doctype|^\s*<html/i.test(m)) {
      throw new Error(`Backend unreachable (HTTP ${r.status}). Set Backend API URL in Settings or start ./start.ps1.`)
    }
    throw new Error(String(m || `HTTP ${r.status}`).slice(0, 320))
  }
  if (ct.includes('text/html')) {
    throw new Error('Backend returned HTML instead of JSON. Set your local PC Backend API URL in Settings.')
  }
  return r.json()
}

const send = (p, b, method = 'POST', signal = undefined) =>
  fetch(u(p), { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b ?? {}), signal }).then(j)
const get = (p, signal = undefined) => fetch(u(p), { signal }).then(j)

export const api = {
  health: () => get('/api/health'),
  omnirouteStatus: () => get('/api/omniroute/status'),
  quota: () => get('/api/quota'),
  resetQuota: () => send('/api/quota/reset', {}),
  selfcheck: (url = '') => get('/api/selfcheck?url=' + encodeURIComponent(url)),
  jobs: () => get('/api/jobs'),
  settings: (keys, clear = []) => send('/api/settings', { keys, clear }),
  reloadEnv: () => send('/api/settings/reload-env', {}),
  m: {
    styles: () => get('/api/motion/styles'),
    lemoCatalog: () => get('/api/motion/lemo-catalog'),
    lemoFilms: () => get('/api/motion/lemo-films'),
    importLemoFilm: (rel) => send('/api/motion/import-lemo-film', { rel }),
    list: () => get('/api/motion/projects'),
    get: (id) => get('/api/motion/projects/' + id),
    del: (id) => fetch(u('/api/motion/projects/' + id), { method: 'DELETE' }).then(j),
    create: (b) => send('/api/motion/projects', b),
    saveScript: (id, b) => send(`/api/motion/projects/${id}/script`, b, 'PUT'),
    updateVoice: (id, b) => send(`/api/motion/projects/${id}/voice`, b, 'PUT'),
    regen: (id, feedback) => send(`/api/motion/projects/${id}/regenerate`, { feedback }),
    approve: (id) => send(`/api/motion/projects/${id}/approve`),
    preview: (id, s, signal) => send(`/api/motion/projects/${id}/preview-html`, s, 'POST', signal),
    storyboard: (id, s) => send(`/api/motion/projects/${id}/storyboard`, s),
    demo: (id, s) => send(`/api/motion/projects/${id}/demo`, s),
    final: (id, s) => send(`/api/motion/projects/${id}/final`, s),
    job: (jid) => get('/api/motion/jobs/' + jid),
    finish: (id, file) => send(`/api/motion/projects/${id}/finish`, { file }),
    doctor: () => get('/api/motion/doctor'),
    library: (q = '', style = 'all', purpose = 'all', limit = 48) =>
      get(`/api/motion/library?q=${encodeURIComponent(q)}&style=${encodeURIComponent(style)}&purpose=${encodeURIComponent(purpose)}&limit=${limit}`),
  },
  scriptwriter: {
    templates: () => get('/api/scriptwriter/templates'),
    generate: (b) => send('/api/scriptwriter/generate', b),
    sendToStudio: (b) => send('/api/scriptwriter/send-to-studio', b),
  },
  voice: {
    status: () => get('/api/voice/voicestudio/status'),
  },
  art: {
    dna: () => get('/api/art/dna'),
    research: (b) => send('/api/art/research', b),
    searchArchives: (q, limit = 8) => get(`/api/art/search-archives?q=${encodeURIComponent(q)}&limit=${limit}`),
    generateScene: (b) => send('/api/art/generate-scene', b),
    generateAll: (pid, b) => send(`/api/art/generate-all/${pid}`, b),
    applyReference: (pid, idx, b) => send(`/api/art/apply-reference/${pid}/${idx}`, b),
  },
  skills: {
    route: (b) => send('/api/skills/route', b),
    installed: () => get('/api/skills/catalog/installed'),
    herkCards: (q = '', style = 'all', purpose = 'all', limit = 48) =>
      get(`/api/skills/herk/cards?q=${encodeURIComponent(q)}&style=${encodeURIComponent(style)}&purpose=${encodeURIComponent(purpose)}&limit=${limit}`),
    herkCardUrl: (id) => u(`/api/skills/herk/card-html/${encodeURIComponent(id)}`),
    detectMistakes: (b) => send('/api/skills/herk/detect-mistakes', b),
    voxArcs: () => get('/api/skills/vox/arcs'),
    voxScrapbook: (pid, b = {}) => send(`/api/skills/vox/scrapbook-render/${pid}`, b),
    proofread: (b) => send('/api/skills/captions/proofread', b),
    translateCaptions: (b) => send('/api/skills/captions/translate', b),
    safezoneReview: (b) => send('/api/skills/captions/safezone-review', b),
    brandIntake: (b) => send('/api/skills/brand/generate', b),
    exportMotionMd: (pid) => get(`/api/skills/motion-md/${pid}`),
  },
  audio: {
    status: () => get('/api/audio/status'),
    enhance: (media_path, remux_video = true) => send('/api/audio/enhance', { media_path, remux_video }),
    isolateVocals: (media_path, remux_video = true) => send('/api/audio/isolate-vocals', { media_path, remux_video }),
  },
  youtube: {
    status: () => get('/api/publish/youtube/status'),
    configure: (client_id, client_secret, redirect_uri = '') => {
      const payload = { client_id, client_secret }
      if (redirect_uri && redirect_uri.trim()) payload.redirect_uri = redirect_uri.trim()
      return send('/api/publish/youtube/configure-credentials', payload)
    },
    authUrl: () => get('/api/publish/youtube/auth-url'),
    exchangeCode: (code) => send('/api/publish/youtube/exchange-code', { code }),
    disconnect: () => send('/api/publish/youtube/disconnect', {}),
    upload: (b) => send('/api/publish/youtube/upload', b),
  },
  neon: {
    create: (fd) => fetch(u('/api/neon/jobs'), { method: 'POST', body: fd }).then(j),
    jobs: () => get('/api/neon/jobs'),
    job: (id) => get('/api/neon/jobs/' + id),
    del: (id) => fetch(u('/api/neon/jobs/' + id), { method: 'DELETE' }).then(j),
    retry: (id) => send('/api/neon/jobs/' + id + '/retry', {}),
    approve: (id, cid) => send(`/api/neon/jobs/${id}/clips/${cid}/approve`, {}),
    rerender: (id, cid, fd) => fetch(u(`/api/neon/jobs/${id}/clips/${cid}/rerender`), { method: 'POST', body: fd }).then(j),
    studio: (id) => send(`/api/neon/jobs/${id}/studio`, {}),
    thumbnail: (id, clip, t, text) => send(`/api/neon/jobs/${id}/thumbnail`, { clip, t, text }),
    downloadUrl: (id) => u('/api/neon/jobs/' + id + '/download'),
  },
}
