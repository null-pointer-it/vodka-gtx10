"""Build the GRAPPA variant from the Tauri launcher without changing VODKA."""
from pathlib import Path
import json, os, shutil, subprocess, re, sys
sys.dont_write_bytecode = True
root=Path(__file__).resolve().parents[1]
src=root/'launcher'
out=src/'.grappa'
rs=out/'src-tauri'
for folder in ('src','src-tauri/src','src-tauri/icons','src-tauri/capabilities','tests'):
    shutil.copytree(src/folder,out/folder,dirs_exist_ok=True)
for f in ('package.json','index.html','tsconfig.json','src-tauri/Cargo.toml','src-tauri/Cargo.lock','src-tauri/build.rs'):
    shutil.copyfile(src/f,out/f)
def edit(file,old,new):
    p=out/file
    s=p.read_text('utf8')
    if old not in s:raise RuntimeError((file,old))
    p.write_text(s.replace(old,new),encoding='utf8')
edit('src-tauri/Cargo.toml','[workspace]','[[bin]]\nname = "grappa-launcher"\npath = "src/main.rs"\n\n[workspace]')
def rust(name,old,new):
    edit('src-tauri/src/'+name+'.rs',old,new)
for f in list(rs.rglob('*.rs')):
    s=f.read_text('utf8')
    for path in ('crates','shaders','linux'):
        s=s.replace('../../'+path+'/', '../../../'+path+'/')
    f.write_text(s,encoding='utf8')
cfg=json.loads((src/'src-tauri/tauri.conf.json').read_text('utf8'))
cfg.update(productName='GRAPPA',identifier='it.grappa.pascal',version='1.0.0')
for manifest in ('Cargo.toml', 'Cargo.lock'):
    edit('src-tauri/'+manifest, 'name = "larp-launcher"\nversion = "0.7.7"',
         'name = "larp-launcher"\nversion = "1.0.0"')
# The upstream installer expects a different executable and archive layout.
rust('platform/mod','update_mode: "automatic"', 'update_mode: "manual"')
rust('platform/mod','archive: "vodka-win64.zip"', 'archive: "GRAPPA-v1.0.0-Windows-x64.zip"')
rust('main','https://github.com/skuza-oss/vodka/releases','https://github.com/null-pointer-it/GRAPPA/releases')
rust('updater','null-pointer-it/vodka-gtx10','null-pointer-it/GRAPPA')
paths = rs/'src/platform/windows/paths.rs'
body = paths.read_text('utf8')
start = body.index('    let data_dir = from_env(')
end = body.index('    Config {', start)
paths.write_text(body[:start]+'''    let state = beside.unwrap_or(base).join("state");
    let data_dir = state.join("data");
    let cache_dir = state.join("cache-077");
'''+body[end:], encoding='utf8')
cfg['app']['windows'][0]['title']='GRAPPA'
(rs/'tauri.conf.json').write_text(json.dumps(cfg),encoding='utf8')
edit('index.html','<title>VODKA</title>','<title>GRAPPA</title>')
edit('src/shell.ts','>VODKA</span>','>GRAPPA</span>')
edit('src/shell.ts','aria-label="VODKA ','aria-label="GRAPPA ')
edit('src/shell.ts',"profiles.hidden = state.tab !== 'Settings'",'profiles.hidden = true')
edit('src/pages/play.ts',"import { renderProfileSelect } from '../profiles'",'')
play=out/'src/pages/play.ts'
s=play.read_text('utf8')
a=s.index('      <section class="quick-card" aria-label="'+chr(36)+"{tx('Settings profile')}")
b=s.index('      '+chr(36)+'{!setup ?',a)
play.write_text(s[:a]+s[b:],encoding='utf8')
edit('src/controls.ts','  frame_generator: [\n',"  frame_generator: [\n    { value: 'mvfg', label: 'MVFG 2.3' },\n")
edit('src/controls.ts','  frame_generation: [\n',"""  foliage: [
    { value: 'default', label: 'Off', matches: ['default', 'off'] },
    { value: 'low', label: 'Low' },
    { value: 'medium', label: 'Medium' },
    { value: 'high', label: 'High' },
    { value: 'ultra', label: 'Ultra' },
  ],
  frame_generation: [
""")
edit('src/controls.ts','GTX 10: tree leaves, plants and ground cover. Costs about 3 FPS on a GTX 1080 Ti. Applies at the next game start.',
     'Adjusts leaf detail and visibility distance. Ultra uses the original shaders. Restart the game to apply.')
rust('settings','    if def.is_default_value(value) {','''    if def.key == "foliage" && value.eq_ignore_ascii_case("on") { return Some("ultra"); }
    if def.is_default_value(value) {''')
edit('src-tauri/Cargo.toml','"Win32_System_Threading"', '"Win32_System_Threading", "Win32_System_JobObjects", "Win32_Security"')
rust('platform/windows/shortcut','VODKA.lnk','GRAPPA.lnk')
rust('platform/windows/shortcut','VODKA (quick play).lnk','GRAPPA (quick play).lnk')
rust('platform/windows/shortcut','Play VODKA','Play GRAPPA')
edit('src/updates.ts','VODKA v','GRAPPA v')
edit('src/i18n.ts','  const text = Object.hasOwn(messages, source) ? messages[source] : source',"""  const raw = Object.hasOwn(messages, source) ? messages[source] : source
  const text = /Ko-fi|Fluxer|skuza/.test(source) ? raw : raw.replaceAll('vodka.exe', 'grappa-core.exe').replaceAll('VODKA', 'GRAPPA')""")
edit('src/shell.ts',"""<span class="wordmark-by" data-tauri-drag-region>"""+chr(36)+"""{tx('by skuza')}</span>""",'<span class="wordmark-by" data-tauri-drag-region>by nullpointerit</span>')
with (out/'src/shell.css').open('a',encoding='utf8') as css:
    css.write('\n.wordmark .wordmark-by { text-transform: none; letter-spacing: .035em; font-size: 12px; }\n')
edit('src/controls.ts',"return nvidia && (upscaler === 'dlss' || upscaler === 'default')",
    "return (upscaler === 'fsr' || (nvidia && (upscaler === 'dlss' || upscaler === 'default')))")
edit('src/render.ts',"native: 'Native / DLAA'", "native: 'Native'")
edit('src/render.ts',"const label = mode === 'default' && size",
    "const label = mode === 'native' && backend === 'fsr' ? 'FSR Native (1.0)' : mode === 'default' && size")
edit('src/render.ts','Series S DLAA requires DLSS and a resolution up to 2560×1440.',
    'Per Native su Series S seleziona FSR e una risoluzione supportata fino a 2560×1440.')
edit('src/pages/play.ts','DLAA is unavailable with these settings. Using Quality.',
    'Native non disponibile con queste impostazioni. Modalità effettiva Quality.')
# Keep the adapter vendor intact for Reflex. Only gate RTX-specific controls.
edit('src/render.ts','function isNvidiaGpu(): boolean {',r"""function isPascal(): boolean {
  return /\b(?:GTX 10|GT 10|Quadro P|TITAN Xp|TITAN X \(Pascal\))/i.test(state.hardware?.gpu ?? '')
}
function hideRtx(key: string): boolean {
  return isPascal() && ['dlssPreset','dlssInt8','ray_reconstruction','neural_rendering','neural_rendering_scale','mfgUnlocker','useMfgUnlocker','frame_warp','frame_warp_reach'].includes(key)
}
function isNvidiaGpu(): boolean {""")
edit('src/render.ts','  isNvidiaGpu,','  isNvidiaGpu, isPascal,')
edit('src/render.ts',"if (!isNvidiaGpu() && (key === 'upscaler'", "if ((!isNvidiaGpu() || isPascal()) && (key === 'upscaler'")
edit('src/render.ts','function renderTitleSettingRow(def: Definition): string {',
    "function renderTitleSettingRow(def: Definition): string {\n  if (hideRtx(def.key)) return ''")
edit('src/render.ts','function renderLaunchFieldRow(field: LaunchFieldMeta): string {',
    "function renderLaunchFieldRow(field: LaunchFieldMeta): string {\n  if (hideRtx(field.key)) return ''")
edit('src/pages/play.ts','  isNvidiaGpu,','  isNvidiaGpu, isPascal,')
edit('src/pages/play.ts',"option.value !== 'dlss' || isNvidiaGpu()", "option.value !== 'dlss' || (isNvidiaGpu() && !isPascal())")
edit('src/graphics-presets.ts','isNvidiaGpu, settingValue','isNvidiaGpu, isPascal, settingValue')
edit('src/graphics-presets.ts','const nvidia = isNvidiaGpu()', 'const nvidia = isNvidiaGpu() && !isPascal()')
edit('src/graphics-presets.ts',"frame_generator: provider, frame_generation: '2x'",
    "frame_generator: isPascal() ? 'mvfg' : provider, frame_generation: isPascal() && ['3x','4x'].includes(settingValue('frame_generation')) ? settingValue('frame_generation') : '2x'")
edit('src/graphics-presets.ts',": [t('{0} {1} + {0} FG 2×'",": isPascal() ? ['FSR ' + mode + ' + MVFG ' + settings.frame_generation] : [t('{0} {1} + {0} FG 2×'")
edit('src/graphics-presets.ts',"  return nvidia ? t('DLSS Quality", "  if (isPascal()) return 'FSR Quality + MVFG'\n  return nvidia ? t('DLSS Quality")
shell=out/'src/shell.ts'
s=shell.read_text('utf8')
a=s.index('            <div class="rail-links">')
b=s.index(chr(36)+'{updateMenu()}',a)
s=s[:a]+'            <div class="rail-links"><small>Geometry 5 &middot; MVFG 2.3</small></div>\n            '+s[b:]
s=s.replace('aria-label="GRAPPA '+chr(36)+"{tx('by skuza')}",'aria-label="GRAPPA by nullpointerit')
shell.write_text(s,encoding='utf8')
edit('src/pages/play.ts',"t('Preset')","t('Qualità grafica')")
edit('src/pages/play.ts',"t('Console profile')","t('Console')")
edit('src/pages/play.ts',"tx('Preset')","tx('Qualità grafica')") if "tx('Preset')" in play.read_text('utf8') else None
rust('config','    pub perf_overlay: bool,','    #[serde(skip_serializing, rename = "runVirage")]\n    pub benchmark: bool,\n    pub perf_overlay: bool,')
rust('config','            perf_overlay: false,','            benchmark: false,\n            perf_overlay: true,')
rust('config','let beside_vodka = dir.join("vodka.exe");','let beside_vodka = dir.join("grappa-core.exe");')
rust('platform/windows/paths','dir.join("vodka.exe"),','dir.join("grappa-core.exe"),')
rust('platform/mod','const UPDATES: bool = cfg!(windows);','const UPDATES: bool = false;')
rust('main','    let base = platform::base_dir(&shortcut::launcher_path(app)?, || Ok(app.path().app_config_dir()?))?;', '    let base = std::env::current_exe()?.parent().context("GRAPPA folder")?.to_owned();')
rust('main','fn main() {','mod grappa;\nfn main() {')
flags={}
for line in (root/'pascal/Play-GTX10.cmd').read_text().splitlines():
    m=re.match('set "(LARP_(?:SKIP_PIPELINES|FOLIAGE_PIPELINES))=(.*)"',line)
    if m:flags[m[1]]=m[2]
assert len(flags)==2
module=(root/'pascal/grappa_launcher.rs').read_text('utf8')
for k,v in flags.items():module=module.replace('@'+k+'@',v)
(rs/'src/grappa.rs').write_text(module,encoding='utf8')
rust('process/plan','        append_action_args(&mut child, config, kind, translate);','''        append_action_args(&mut child, config, kind, translate);
        crate::grappa::configure(&mut child, config, root, kind);
        if kind == Kind::Play && config.launch.benchmark {
            return crate::grappa::virage(child, config, root);
        }''')
rust('process/runner','        if apply_truekeys_compat(','''        // Keep the private settings copy alive until VIrage has exited.
        let benchmark_files = if kind == Kind::Play && config.launch.benchmark {
            let tmp = crate::grappa::stage_virage(&mut first, &config.paths.data_dir)?;
            crate::grappa::stage_plugin(&mut first, root, tmp.path())?;
            Some(tmp)
        } else { None };
        if apply_truekeys_compat(''')
rust('process/runner','                if nvidia {\n                    ensure_nvprofile','                if nvidia && !root.join("grappa-core.exe").is_file() {\n                    ensure_nvprofile')
rust('process/runner','        let mut running = crate::platform::RunningChild::spawn(command, &mut output.installation)?;', '''        let benchmark = std::path::Path::new(command.get_program()).file_name() == Some("virage.exe".as_ref());
        let mut session = if output.status.kind == Kind::Play && !benchmark {
            Some(crate::grappa::Session::new(&command)?)
        } else { None };
        let mut running = crate::platform::RunningChild::spawn(command, &mut output.installation)?;
        let _job = if benchmark {
            match crate::grappa::benchmark_job(&running.child) {
                Ok(job) => Some(job),
                Err(e) => { let _ = running.child.kill(); let _ = running.child.wait(); return Err(e); }
            }
        } else { None };''')
rust('process/runner','                output.lines(&lines);','''                if let Some(log) = &mut session {
                    for line in &lines {log.write(&line.text);}
                }
                output.lines(&lines);''')
rust('process/runner','                match result {\n                    Ok(report)', '''                match result {
                    Ok(report) if kind == Kind::Play && config.launch.benchmark => {
                        let (failed, message) = crate::grappa::benchmark_result(report.exit.code());
                        output.status.failed = failed;
                        message
                    }
                    Ok(report)''')
rust('process/runner', '''        if kind == Kind::Profile
            && report.exit.code() == Some(2)''', '''        // VIrage tries to remove its plugin while the game can still hold it.
        // Check the private folder again after the runner and its children exit.
        if let Some(tmp) = benchmark_files {
            let dir = tmp.path().to_owned();
            match tmp.close() {
                Ok(()) => output.note("VIrage temporary settings and plugin removed."),
                Err(e) => output.note(format!("VIrage temporary files may remain at {}: {e}",dir.display())),
            }
        }
        if kind == Kind::Profile
            && report.exit.code() == Some(2)''')
rust('main','fn open_logs(state: State', '''fn open_virage_results(state: State<'_, Launcher>) -> Reply<()> {
    let runs = state.base.join("VIrage/runs");
    reply(fs::create_dir_all(&runs).context("Creating the VIrage results folder"))?;
    reply(open_directory(&runs))
}

#[tauri::command]
fn open_logs(state: State''')
rust('main','            open_logs,','            open_logs,\n            open_virage_results,')
from grappa_ui import redesign
redesign(out, edit, rust)
subprocess.run(['node',str(src/'node_modules/typescript/bin/tsc'),'--noEmit'],cwd=out,check=True)
subprocess.run(['node',str(src/'node_modules/vite/bin/vite.js'),'build'],cwd=out,check=True)
subprocess.run(['cargo','build','--locked','--offline','--release','--target-dir',str(src/'src-tauri/target')],cwd=rs,check=True)
shutil.copyfile(src/'src-tauri/target/release/grappa-launcher.exe',root/'target/GRAPPA.exe')
