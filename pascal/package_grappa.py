"""Package a tested GRAPPA runtime. Never copy a complete user installation."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

root = Path(__file__).resolve().parents[1]
runtime = Path(sys.argv[1]).resolve(strict=True)
out = root / "target/release-grappa"
out.mkdir(exist_ok=True)
archive = out / "GRAPPA-v1.0.0-Windows-x64.zip"
files = {}


def add(name, source=None, digest=None):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or ":" in name or "\\" in name:
        raise ValueError(name)
    source = source or runtime / name
    if not source.resolve().is_relative_to(runtime if source.is_relative_to(runtime) else root):
        raise ValueError(source)
    if digest and hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected hash for {name}")
    files[name] = source


add("GRAPPA.exe", root / "target/GRAPPA.exe")
add("grappa-core.exe", digest="fcc9d559a0cf85e9d1c767e11ed14339727e5d0207320f34e948d8f23e8bead7")
for name in ("LICENSE", "README.md", "docs/GRAPPA-v1.0.0.md", "docs/VODKA-README.md"):
    add(name, root / name)
for name in ("d3d12.dll", "SDL3.dll", "sdl3-license.txt", "D3D12/D3D12Core.dll",
             "D3D12/LICENSE.txt", "licenses/D3D12MA-LICENSE.txt", "licenses/D3D12MA-NOTICES.txt",
             "licenses/VI-Ultrawide-CREDITS.txt", "meshemu/LICENSE", "meshemu/THIRD_PARTY_NOTICES.md",
             "meshemu/tools/dxcompiler.dll", "xess/LICENSE.txt", "xess/libxell.dll",
             "xess/libxess.dll", "xess/libxess_fg.dll",
             "meshemu/tools/meshemu-conv-licenses.txt"):
    add(name)
conv = root / "third-party/meshemu/conv"
add("meshemu/tools/meshemu-conv.exe", conv / "target/release/meshemu-conv.exe")
add("bindings.ini", digest="785cb753bcea09c071e2bd0907dbe6608cb15bc6f9fc789605cd2b7e254790a8")
# Only the reviewed graphics settings, never the rest of the profile.
add("state/data/7952987A/settings.ini",
    digest="1315c4e602a74485b9e8187c4d6d1e0608e35a402fb00fa0b8d622ca1810d661")
variants = (conv / "src/grappa-variants.txt").read_text("ascii").splitlines()
for line in variants:
    folder, shader, output, sha = line.split()
    if folder not in {"geometry", "geometry2", "geometry3", "grappa", "compute2"}:
        raise ValueError(folder)
    name = f"meshemu/{folder}/{shader}.dxil"
    add(name, digest=sha)
    if files[name].read_bytes()[:20] != b"DXBC" + bytes.fromhex(output):
        raise ValueError(name)
if len([n for n in files if n.endswith(".dxil")]) != 118:
    raise ValueError("Incomplete MeshEmu variant set")
for suffix in ("LLVM", "MIT", "MS"):
    add(f"meshemu/tools/dxc-licenses/LICENSE-{suffix}.txt")
for path in (root / "pascal/meshemu").glob("*.txt"):
    add("meshemu/" + path.name, path)
for path in (root / "pascal/meshemu").glob("*.txt.off"):
    add("meshemu/" + path.name, path)
add("state/tools/meshemu-corner-maj.ps1", root / "pascal/meshemu-corner-maj.ps1")
for name in ("ambient-live.txt", "ambient-live-default.txt"):
    add(name, root / "pascal/ambient-live-default.txt")
add("fsr/LICENSE.md", root / "pascal/FidelityFX-LICENSE.md")
pins = (root / "launcher/src-tauri/src/runtimes.rs").read_text("utf8")
for part in ("loader", "upscaler", "framegeneration"):
    name = f"amd_fidelityfx_{part}_dx12.dll"
    sha = re.search(re.escape(name) + r'[^0-9a-f]+([0-9a-f]{64})', pins)[1]
    add("fsr/" + name, digest=sha)
for folder in ("", "nvidia-od", "leaves/low", "leaves/medium", "leaves/high"):
    for path in (runtime / "shader-replace" / folder).iterdir():
        if re.fullmatch(r"[a-f0-9]{16}\.(compute|pixel|vertex|mesh)\.(dxil|views|interface|cbvs|srvs|tsrvs|tuavs)", path.name):
            add(path.relative_to(runtime).as_posix())
add("VIrage/manifest.json")
manifest = json.loads(files["VIrage/manifest.json"].read_bytes())
if manifest["version"] != "0.7.2" or manifest["modified"]:
    raise ValueError("Expected VIrage 0.7.2")
for name, sha in manifest["files"].items():
    if name.split("/")[0] not in ("_internal", "tools", "tracks", "licenses", "README.txt", "sample-load.ps1", "virage.exe"):
        raise ValueError(name)
    add("VIrage/" + name, digest=sha)
for name in ("VIrage/tools/virage.dll", "VIrage/virage.exe", "VIrage/tracks/virage-reference.toml",
             "VIrage/licenses/VIrage.txt", "shader-replace/leaves/high/64ea0f3428db6a24.pixel.dxil"):
    if name not in files:
        raise ValueError(name)
pending = archive.with_suffix(".partial")
with zipfile.ZipFile(pending, "w", zipfile.ZIP_DEFLATED) as z:
    for name in sorted(files):
        z.write(files[name], name)
with zipfile.ZipFile(pending) as z:
    if z.testzip() or len(z.namelist()) != len(files):
        raise ValueError("Archive verification failed")
    for name, path in files.items():
        if z.read(name) != path.read_bytes():
            raise ValueError(name)
pending.replace(archive)
sha = hashlib.sha256(archive.read_bytes()).hexdigest()
(out / "SHA256SUMS.txt").write_text(f"{sha}  {archive.name}\n", encoding="ascii")
print(len(files), archive, sha)
