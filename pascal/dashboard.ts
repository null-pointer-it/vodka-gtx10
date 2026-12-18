import { invoke } from '@tauri-apps/api/core'
import { state } from './state'
import { esc, renderSwitch } from './ui'
import { currentFit } from './vram-fit'
import { outputSize, renderDimensions } from './controls'
import { settingValue, displayChoice, isNvidiaGpu, tx } from './render'

const paths: Record<string,string> = {
  Play:'M3 10 12 3l9 7v11h-6v-7H9v7H3Z',
  Settings:'M3 6h4m4 0h10M3 18h10m4 0h4M9 3v6m6 6v6M3 12h12m4 0h2m-4-3v6',
  Saves:'M4 3h13l4 4v14H3V3ZM8 3v6h8V3M8 21v-7h8v7',
  Mods:'m12 2 10 5-10 5L2 7Zm-10 10 10 5 10-5M2 17l10 5 10-5',
  System:'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3m0 14v3m-6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
  Logs:'M3 4h18v16H3zM7 9l3 3-3 3m6 0h4',
  monitor:'M2 4h20v13H2ZM8 21h8m-4-4v4',
  motion:'M2 13h5l4-9 4 16 3-7h4',
  clock:'M12 7v5l4 2m5-2a9 9 0 1 1-18 0 9 9 0 0 1 18 0',
  launch:'M6 3L21 12L6 21Z',
}
export function glyph(key:string) {
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[key]}"/></svg>`
}
export function dashboardInfo() {
  const {console: profile, resolution, perfOverlay} = state.config.launch
  const up = settingValue('upscaler')
  const render = renderDimensions(profile,resolution,displayChoice('upscaler_mode'),up,isNvidiaGpu())
  const output = outputSize(profile,resolution).replace('x','×')
  const fit = currentFit()
  const ratio = fit.budget_gb ? Math.min(100,100*fit.estimated_gb/fit.budget_gb) : 0
  return `<div class="pipeline-strip">
    <div><small>${tx('Render size')} → ${tx('Output')}</small><strong>${esc(render || 'TAAU')} → ${esc(output)}</strong></div>
    <div><small>${tx('Estimated VRAM')}</small><strong>${fit.budget_gb ? fit.estimated_gb.toFixed(1)+' / '+fit.budget_gb.toFixed(1)+' GB' : '—'}</strong>
    <div class="mem-meter"><i style="width:${ratio}%;background:var(--${fit.verdict==='over'?'warn':'accent'})"></i></div></div>
  </div>
  <div class="tools-strip"><button type="button" class="btn sm" data-action="run-virage" id="run-virage" disabled title="VIrage reference · six automated zones · about 11 minutes · separate save data">${glyph('motion')} Benchmark</button>
    <button class="link-btn" type="button" data-action="virage-results">${tx('Results')}</button>
    <label>${renderSwitch('option','perfOverlay','Performance Overlay',perfOverlay,false)}${tx('Performance Overlay')}</label></div>`
}
type Session = {start:number;frames:number;us:number;trend:number[]}
let cached: Session|null|undefined
let loading = false
let running = false
function lastSession(data: Session | null) {
  const head = `<div class="last-head">${glyph('clock')}<b>${tx('Last session')}</b></div>`
  if (!data) return head + `<p>${tx('Session metrics will appear after your first run.')}</p>`
  const { start,frames,us,trend } = data
  const stamp = new Date(start).toLocaleString(undefined,{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'})
  const seconds = Math.round(us / 1e6)
  const duration = Math.floor(seconds/60)+'m '+seconds%60+'s'
  const max = Math.max(...trend,1)
  const points = trend.map((v,i) => (i*300/Math.max(1,trend.length-1)).toFixed(2)+','+(39-36*v/max).toFixed(2)).join(' ')
  return head + `<div class="last-date">${esc(stamp)} · ${duration}</div>
    <div class="session-stats"><div><strong>${(frames*1e6/us).toFixed(1)}</strong> FPS<small>${tx('Real average')}</small></div>
    <div><strong>${(us/1000/frames).toFixed(2)}</strong> ms<small>${tx('Frame time')}</small></div></div>
    ${trend.length>1?`<svg class="session-plot" viewBox="0 0 300 40" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,40 ${points} 300,40" fill="currentColor" opacity=".1"/><polyline points="${points}" fill="none" stroke="currentColor" stroke-width="2"/></svg>`:''}`
}
export function syncDashboard() {
  const active = !!state.process?.active && state.process.kind === 'play'
  if (running && !active) cached = undefined
  running = active
  const home = state.tab === 'Play' && !!document.querySelector('#quick-graphics-body')
  const bar = document.querySelector<HTMLElement>('.actionbar')
  if (bar) {
    bar.hidden = state.tab !== 'Play'
    if (bar.hidden) document.getElementById('launch-menu')?.hidePopover()
  }
  const host = document.querySelector<HTMLElement>(home ? '#launch-dock' : '#app-frame')
  if (bar && host && bar.parentElement !== host) host.append(bar)
  const area = document.getElementById('session-summary')
  if (!area || !home) return
  if (cached !== undefined) {
    const key = String(cached?.start ?? 0)
    if (area.dataset.session !== key) {
      area.innerHTML = lastSession(cached)
      area.dataset.session = key
    }
  } else if (!loading && !active && !state.starting) {
    loading = true
    invoke<Session|null>('grappa_last_session').then(s => { cached = s })
      .catch(() => { cached = null }).finally(() => {loading = false; syncDashboard()})
  }
}
