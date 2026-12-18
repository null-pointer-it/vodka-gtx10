"""Pascal-only frontend overlay for the generated GRAPPA Tauri project."""
from pathlib import Path
import re

def redesign(out, edit, rust):
    def patch(name, before, after):
        edit('src/' + name + '.ts', before, after)

    def span(name, start, end, new):
        s = (out/'src'/(name + '.ts')).read_text('utf8')
        a = s.index(start)
        patch(name, s[a:s.index(end, a)], new)

    # Scope this edition to Pascal even while adapter detection is pending.
    span('render','function isPascal()', 'function isNvidiaGpu()', """function isPascal(): boolean { return true }
import { hideRtx } from './pascal'
""")
    (out/'src/pascal.ts').write_text("""
const excluded = new Set(['dlssPreset','dlssInt8','ray_reconstruction','neural_rendering',
  'neural_rendering_scale','mfgUnlocker','useMfgUnlocker','frame_warp','frame_warp_reach',
  'upscaler_sharpener','bvh_quality'])
export const hideRtx = (key: string) => key.startsWith('rt_') || excluded.has(key)
""", encoding='utf8')
    patch('main','state.definitions = new Map(state.boot.definitions.map',"""Object.assign(state.config.launch, {useMfgUnlocker:false, mfgUnlocker:'', dlssInt8:'off', dlssPreset:'default'})
  state.boot.definitions = state.boot.definitions.filter(d => !hideRtx(d.key))
  for (const def of state.boot.definitions) {
    def.choices = def.choices.filter(c => c !== 'dlss')
    if (/DLSS|DLAA|RTX/i.test(def.description)) def.description = friendlyDescriptions[def.key] || ''
  }
  state.definitions = new Map(state.boot.definitions.map""")
    patch('main',"import './shell.css'", """import './shell.css'
import './grappa.css'
import { hideRtx } from './pascal'
import { friendlyDescriptions as pascalDescriptions } from './controls'""")
    patch('main','def.description = friendlyDescriptions[def.key]', 'def.description = pascalDescriptions[def.key]')
    patch('pages/settings/sections','keys: sections[tab.id]', 'keys: sections[tab.id].filter(k => !hideRtx(k))')
    patch('pages/settings/sections','export type Section', "import { hideRtx } from '../../pascal'\nexport type Section")
    patch('pages/settings/rows','DLSS and performance','Performance')
    patch('pages/settings/presets','const nvidia = isNvidiaGpu()', 'const nvidia = false')
    patch('pages/settings/presets',"nvidia ? tx('Apply RTX preset') : excluded ? tx('Apply FSR preset') : tx('Apply FSR 2× Setup')","tx('Apply FSR + MVFG')")
    span('pages/settings/presets','function renderDlssRuntimeCallouts()', 'export { applyBestPreset', "function renderDlssRuntimeCallouts() { return '' }\n")
    patch('pages/system','state.setupChecks = checks', "state.setupChecks = checks.filter(c => c.id !== 'hags')")
    rust('platform/windows/checks','update for DLSS 4 / Frame Generation and fewer driver resets.', 'update for improved driver stability.')
    patch('controls','Shadows & Ray Tracing','Shadows')
    patch('controls',"    { value: 'dlss', label: 'DLSS' },\n",'')
    patch('controls','DLSS needs an RTX card. FSR works on most GPUs.', 'MVFG supports up to 4×. FSR and XeSS support 2× on Pascal.')
    patch('controls',"(nvidia ? 'dlss' : 'fsr')", "'fsr'")
    patch('controls',"upscaler === 'fsr' || (nvidia && (upscaler === 'dlss' || upscaler === 'default'))", "upscaler === 'fsr' || upscaler === 'default'")
    patch('render','Choose DLSS, FSR or XeSS to adjust this.', 'Choose FSR or XeSS to adjust this.')
    patch('render','DLSS needs an RTX card. FSR works on most GPUs.', 'Reflex requires an NVIDIA GPU.')
    patch('render','Turn on Frame Generation above to choose DLSS, FSR, or XeSS.', 'Enable frame generation to select MVFG, FSR or XeSS.')
    patch('render','  return pins?.[key as keyof typeof pins]',"""  if (hideRtx(key)) return 'off'
  const value = pins?.[key as keyof typeof pins]""")
    patch('render',"state.values[key] ?? 'default'\n}", """state.values[key] ?? 'default'
  if (value === 'dlss') return key === 'frame_generator' ? 'mvfg' : 'fsr'
  return value
}""")
    patch('render',"if (settingValue('frame_generator') !== 'dlss'", "if (isPascal() || settingValue('frame_generator') !== 'dlss'")
    span('runtimePlan','  const target =','  const recommended =',"""  packages = packages.filter(p => ['agility','sdl','fsr','xess'].includes(p.id))
  const wanted = new Set(agility ? ['agility', 'sdl'] : ['sdl'])
  if (selected.upscaler !== 'off') wanted.add(selected.upscaler === 'xess' ? 'xess' : 'fsr')
  if (!['off','default'].includes(selected.generation) && selected.generator !== 'mvfg')
    wanted.add(selected.generator === 'xess' ? 'xess' : 'fsr')
""")
    rust('config','use_mfg_unlocker: true,','use_mfg_unlocker: false,')
    rust('settings','    if def.key == "foliage"', '''    if value.eq_ignore_ascii_case("dlss") || value == "1" {
        if def.key == "upscaler" { return Some("fsr"); }
        if def.key == "frame_generator" { return Some("mvfg"); }
    }
    if def.key == "foliage"''')
    span('controls',"  reflex: [\n", "  texture_detail: [", """  reflex: [
    { value: 'off', label: 'Off' },
    { value: 'on', label: 'Standard', matches: ['default', 'on'] },
    { value: 'boost', label: 'Boost' },
  ],
""")
    patch('controls','Reduces the delay between input and what you see.', 'Standard reduces input latency. Boost also keeps GPU clocks high and may increase power use.')
    patch('pages/play',"renderResolutionSelectHtml('quick-resolution'))}","""renderResolutionSelectHtml('quick-resolution'))}
    ${row('NVIDIA Reflex', '', renderSegmentedHtml('setting', 'reflex', settingValue('reflex'), segmentedTitleControls.reflex, !isNvidiaGpu()))}""")
    patch('pages/play','Qualità grafica','Graphics preset')
    patch('pages/play','Native non disponibile con queste impostazioni. Modalità effettiva Quality.', 'Native is unavailable at this resolution. Using Quality.')
    patch('render','Per Native su Series S seleziona FSR e una risoluzione supportata fino a 2560×1440.', 'Native requires FSR and a supported resolution up to 2560×1440 on Series S.')
    patch('shell','aria-orientation="vertical" aria-label="${tx(\'Primary views\')}', 'aria-orientation="horizontal" aria-label="${tx(\'Primary views\')}')
    patch('shell','<span class="wordmark-name"', '<svg class="grappa-mark" viewBox="0 0 42 42" aria-hidden="true"><path fill="currentColor" d="M12 3h29l-4 8H16l-6 20h15l2-6h-9l2-8h19l-7 22H0z"/></svg><span class="wordmark-name"')
    patch('shell','Geometry 5 &middot; MVFG 2.3','PASCAL <b>GTX 10</b>')
    for file in ('src/palette.ts','src/theme.css'):
        for old,new in zip('0c0b0a 141210 1c1917 26221f 2a2522 433b35 f5f2ee a89f96 736a62 f97316 140900'.split(),
                           '0b1019 111a28 1a2636 233449 243244 405473 eff6ff a5b6cd 879bb5 62e9c2 071b19'.split()):
            edit(file, '#'+old, '#'+new)
    patch('palette',"name: 'Ember'", "name: 'Alpine'")
    patch('palette','Dark volcanic charcoal & orange','Midnight blue and glacier mint')
    for asset in ('grappa.css','alpine.svg'):
        (out/'src'/asset).write_bytes(Path(__file__).with_name(asset).read_bytes())
    from grappa_icon import build_icon
    assets = Path(__file__).parent
    build_icon(out/'src-tauri/icons')
    (out/'src/dashboard.ts').write_bytes((assets/'dashboard.ts').read_bytes())
    (out/'src/dashboard.css').write_bytes((assets/'dashboard.css').read_bytes())
    (out/'src-tauri/src/grappa_session.rs').write_bytes((assets/'grappa_session.rs').read_bytes())
    rust('main','mod grappa;', 'mod grappa;\nmod grappa_session;')
    rust('main','            bootstrap,','            grappa_session::grappa_last_session,\n            bootstrap,')
    patch('main',"import './grappa.css'", "import './grappa.css'\nimport './dashboard.css'")
    patch('shell','const pages: Record', "import { glyph, syncDashboard } from './dashboard'\nconst pages: Record")
    patch('shell',"Play: { label: 'Play'", "Play: { label: 'Home'")
    patch('shell','${item.icon}', '${glyph(id)}')
    patch('shell','  updateActionbar()', '  syncDashboard()\n  updateActionbar()')
    patch('shell','<header class="page-head">','''<div class="launch-column">
              <header class="page-head">
                <div class="device-tag">PASCAL <span> / </span> GEOMETRY 5</div>''')
    patch('shell','              </header>','''                <div id="launch-dock"></div>
              </header>
              <div id="session-summary" title="Real frames across logged intervals, including menus. Generated frames excluded."></div>
              </div>''')
    patch('actionbar',"import { icons, pathsReady }", "import { glyph } from './dashboard'\nimport { icons, pathsReady }")
    patch('actionbar',"t('Starting…') : t('Play')", "t('Starting…') : t('Launch game')")
    patch('actionbar','active ? icons.stop : icons.play', "active ? icons.stop : glyph('launch')")
    patch('pages/play',"import { renderFitHint }", "import { dashboardInfo, glyph } from '../dashboard'\nimport { renderFitHint }")
    patch('pages/play',"return [shadersReady() ? t('Ready to play') : t('Play'), vram ? t('{0} · {1} video memory', gpu, formatBytes(vram)) : gpu]",
          "return [gpu || 'GRAPPA', vram ? formatBytes(vram) + ' VRAM' : '']")
    span('pages/play', '    gtx10 ? ', "    fact('game'", '')
    patch('pages/play',"""<h2 class="section-title">${tx('Graphics')}</h2>""", """<h2 class="section-title">${glyph('monitor')}${tx('Graphics')}</h2>""")
    patch('pages/play',"""  return `${renderFitHint()}<div class="quick-grid">""", """  return `${renderFitHint()}${dashboardInfo()}<div class="quick-grid">""")
    patch('pages/play',"t('Series S uses less video memory. Series X shows more detail.')","''")
    # Keep the same setting IDs, persistence, keyboard controls and focus restoration.
    p = out/'src/pages/play.ts'
    s = p.read_text('utf8')
    a = s.index("    ${row('NVIDIA Reflex'")
    b = s.index("    ${row(t('Upscaler')",a)
    c = s.index("    ${row(t('Frame generation')",b)
    s = s[:a] + s[b:c] + """    <h2 class="motion-title">${glyph('motion')}${tx('Motion & latency')}</h2>
""" + s[a:b] + s[c:]
    p.write_text(s,'utf8')
    patch('pages/play',"renderSegmentedHtml('setting', 'upscaler', up, segmentedTitleControls.upscaler) +",
        """renderSegmentedHtml('setting', 'upscaler', up, segmentedTitleControls.upscaler.map(o => o.value === 'off' ? {...o, label:'TAAU'} : o)))}
    ${row(t('Upscaler mode'), '',""")
    patch('pages/play','      </section>` : \'\'}','''        <button type="button" class="shader-shortcut" data-process="shaders">${icons.shaders}${tx('Prepare shaders only')}</button>
      </section>` : ''}''')
    # Home owns the only launch group. Prevent access from secondary views.
    patch('shell','async function launchProcess(kind: ProcessKind, playAfter = false): Promise<void> {',
          """async function launchProcess(kind: ProcessKind, playAfter = false): Promise<void> {
  if ((kind === 'play' || playAfter) && state.tab !== 'Play') return""")
    patch('shell','<div class="rail-links"><small>PASCAL <b>GTX 10</b></small></div>',
          """<button type="button" class="support-grappa" data-action="open-link" data-link="kofi-gtx10"
          title="https://ko-fi.com/nullpointerit" aria-label="Support nullpointerit on Ko-fi">${icons.kofi}<span>Ko-fi</span></button>""")
    patch('mods','  const visePanel = vise ?', """  const conflicts = list.mods.filter(m => m.conflict || m.shadowed).length
  const enabled = disabled ? 0 : list.mods.filter(m => m.enabled && !m.conflict && !m.shadowed).length
  const visePanel = vise ?""")
    patch('mods','<div class="mods-page">','''<div class="mods-page">
    <div class="mod-stats">
      <div>${icons.mods}<span>${esc(t('Native mods'))}</span><b>${list.mods.length}</b></div>
      <div><i class="dot ok"></i><span>${esc(t('Enabled'))}</span><b>${enabled}</b></div>
      <div><i class="dot ${conflicts ? 'warn' : 'hollow'}"></i><span>${esc(t('Conflicts'))}</span><b>${conflicts}</b></div>
    </div>''')
    patch('mods',"""<p class="setting-desc">${esc(t('No native mods found.'))}</p>""",
        """<div class="mods-empty">${icons.folder}<strong>${esc(t('No native mods found.'))}</strong><span>${esc(t('Open the folder, add your files, then select Refresh.'))}</span></div>""")
    (out/'src/saved-log.ts').write_bytes((assets/'saved-log.ts').read_bytes())
    rust('main','            grappa_session::grappa_last_session,','            grappa_session::grappa_last_session,\n            grappa_session::grappa_saved_log,')
    patch('pages/logs','let logBuffer = new LogBuffer()',"""import { mountSource } from '../saved-log'
const liveLogs = new LogBuffer()
let logBuffer = liveLogs""")
    patch('pages/logs','  logBuffer.append(batch, timestamp)',"""  liveLogs.append(batch, timestamp)
  if (logBuffer !== liveLogs) return""")
    patch('pages/logs','<div class="console-toolbar">','''<div class="source-row">
        <select id="log-source" class="select-native" aria-label="${tx('Log source')}"><option value="live">${tx('Live output')}</option></select>
        <span id="log-source-note"></span>
      </div>
      <div class="console-toolbar">''')
    patch('pages/logs','function mountLogs(): void {\n  refreshLogs()',"""function mountLogs(): void {
  mountSource(liveLogs, next => {
    logBuffer = next
    refreshLogs()
  }, !!state.process?.active)""")
    patch('pages/logs','if (clear) clear.disabled = !lines.length','if (clear) { clear.hidden = logBuffer !== liveLogs; clear.disabled = !lines.length }')
    patch('pages/logs','      logBuffer = new LogBuffer()',"""      if (logBuffer !== liveLogs) return
      liveLogs.lines.length = 0
      Object.assign(liveLogs.counts,new LogBuffer().counts)""")
    # A benchmark is one isolated launch. Never persist it as the Play default.
    patch('shell','launchProcess(kind: ProcessKind, playAfter = false)', 'launchProcess(kind: ProcessKind, playAfter = false, virage = false)')
    patch('shell',"""await invoke<void>('start_process', { config: state.config, kind, changes: {} })""", """const config = virage ? { ...state.config, launch: {...state.config.launch, runVirage:true} } : state.config
    await invoke<void>('start_process', { config, kind, changes: {} })""")
    patch('shell',"    case 'open-logs':", """    case 'run-virage':
      await launchProcess('play', false, true)
      break
    case 'virage-results':
      await invoke<void>('open_virage_results')
      break
    case 'open-logs':""")
    patch('actionbar',"  main.title = !active", """  const bench = el<HTMLButtonElement>('run-virage')
  if (bench) bench.disabled = active || main.disabled || !pathsReady('play',state.pathStates)
  main.title = !active""")
