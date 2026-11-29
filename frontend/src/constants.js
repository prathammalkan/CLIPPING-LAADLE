// ClipForge Central Design & Preset Constants

export const CAPTION_STYLES = {
  timely:  ['#fff', '#fff000', 'TIMELY', 'Yellow reveal'],
  bounce:  ['#fff', '#fff000', 'BOUNCE', 'Yellow pop'],
  hormozi: ['#fff', '#ffe500', 'HORMOZI', 'Reveal'],
  neon:    ['#00ffff', '#ff007f', 'GTA NEON', 'Cyber glow'],
  mrbeast: ['#ffffff', '#00ff00', 'MRBEAST', 'Lime bold'],
  impact:  ['#ffffff', '#ffe600', 'IMPACT', 'Punchy stroke'],
  pill:    ['#111111', '#ffe500', 'PILL', 'Solid badge'],
  hype:    ['#ffffff', '#ff3c3c', 'HYPE!', 'Red + gold'],
  oneword: ['#ffffff', '#fff000', 'ONE', '1-word punch'],
  clean:   ['#ffffff', '#ffd76b', 'CLEAN', 'Warm gold'],
  cine:    ['#dddddd', '#ff5a1f', 'PRO CINE', 'Soft shadow'],
  fire:    ['#ffffff', '#ff6b00', 'FIRE🔥', 'Flame pop'],
  ice:     ['#e0f4ff', '#38bdf8', 'ICE❄', 'Cool blue'],
}

export const HOOK_STYLES = {
  pill: 'TikTok White Pill',
  yellow: 'Viral Yellow Box',
  red: 'Breaking Red Box',
  dark: 'Dark Translucent',
  outline: 'Bold White Stroke',
  classic: 'Yellow Stroke',
}

export const LAYOUTS = {
  auto: 'Auto (Gemini Vision + AI best per clip)',
  track: 'Face tracking + active speaker (30fps)',
  gameplay_reference: 'Facecam + gameplay (Face on top, game below)',
  split: 'Split (2 speakers stacked)',
  panel: 'Panel (3–4 speakers 2×2)',
  screencast: 'Screencast + presenter',
  gameplay: 'Gameplay + facecam PiP',
  general: 'Blurred fill (Keep wider frame)',
  crop: 'Fill screen (Center crop)',
}

export const FACECAM_POSITIONS = {
  'top-left': 'Top-Left Corner',
  'top-right': 'Top-Right Corner',
  'bottom-left': 'Bottom-Left Corner',
  'bottom-right': 'Bottom-Right Corner',
  'bottom-centre': 'Bottom-Centre',
  'none': 'No Facecam / Full Video',
}

export const CLIP_MODES = {
  fast: { label: 'Fast (~2 min)', desc: 'Fetches only high-energy audio & motion peaks. Quickest turnaround.' },
  deep: { label: 'Deep (~5 min)', desc: 'Full transcript analysis & AI scoring. Deeper moment understanding.' },
}

export const LOOKS = [
  ['none', 'Natural'],
  ['warm_cine', 'Warm Cine'],
  ['cool_teal', 'Cool Teal'],
  ['color_pop', 'Color Pop'],
  ['bw_moment', 'B&W'],
  ['vintage', 'Vintage'],
  ['vignette', 'Vignette'],
  ['sharpen', 'Crisp'],
]
