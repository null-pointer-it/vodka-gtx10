import { invoke } from '@tauri-apps/api/core'
import { LogBuffer, MAX_LOG_LINES } from './pages/log-buffer'
import { t } from './i18n'

export function parseSavedLog(text: string) {
  const saved = new LogBuffer()
  for (const raw of text.trimEnd().split(/\r?\n/).slice(-MAX_LOG_LINES)) {
    const stamp = raw.match(/^\d{4}-\d\d-\d\dT(\d\d:\d\d:\d\d)(?:\.\d+)?Z\s+/)
    const line = raw.slice(stamp?.[0].length ?? 0)
    const level = /^ERROR\b/.test(line) ? 'error' : /^WARN\b/.test(line) ? 'warn' : 'info'
    saved.append([{ text:line, source:level, category:'game', level }],stamp?.[1] ?? '')
  }
  return saved
}

export function mountSource(live: LogBuffer, onChange:(next:LogBuffer)=>void, active:boolean) {
  const picker = document.querySelector<HTMLSelectElement>('#log-source')!
  const note = document.querySelector<HTMLElement>('#log-source-note')!
  let archive: LogBuffer | undefined
  let date = ''
  const select = () => {
    const saved = picker.value === 'saved' && archive
    note.textContent = saved ? date+' · UTC · '+saved.lines.length+' '+t('lines') : t('Current launcher session')
    onChange(saved || live)
  }
  picker.onchange = select
  select()
  if (active) return
  invoke<[number,string]|null>('grappa_saved_log').then(result => {
    if (!result || !picker.isConnected) return
    const [stamp,text] = result
    date = new Date(stamp).toISOString().slice(0,16).replace('T',' ')
    archive = parseSavedLog(text)
    picker.add(new Option(t('Latest saved game log'), 'saved'))
    if (!live.lines.length) picker.value = 'saved'
    select()
  }).catch(() => { if (picker.isConnected) note.textContent = t('Saved log unavailable') })
}
