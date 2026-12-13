use serde::Serialize;

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Hardware {
    pub gpu: Option<String>,
    pub vendor_id: Option<u32>,
    /// A card without mesh shaders (GTX 10, GTX 9, their TITANs, Quadro P/M, TITAN V): `vodka.exe`
    /// applies the GTX 10 profile there (`apps/larp/src/gtx10_profile.rs`), and the launcher asks
    /// for nothing such a card cannot do (no hardware ray tracing, DLSS or Streamline).
    pub no_mesh_shaders: bool,
    vram_bytes: Option<usize>,
    logical_cores: usize,
    os: String,
}

#[cfg(windows)]
pub fn detect() -> Hardware {
    use windows::{
        Wdk::System::SystemServices::RtlGetVersion,
        Win32::{
            Graphics::Dxgi::{
                CreateDXGIFactory1, DXGI_ADAPTER_FLAG_SOFTWARE,
                DXGI_GPU_PREFERENCE_HIGH_PERFORMANCE, IDXGIAdapter1, IDXGIFactory1, IDXGIFactory6,
            },
            System::SystemInformation::OSVERSIONINFOW,
        },
        core::Interface,
    };

    let mut version = OSVERSIONINFOW {
        dwOSVersionInfoSize: std::mem::size_of::<OSVERSIONINFOW>() as u32,
        ..Default::default()
    };
    // DXGI fills the adapter descriptor and ntdll fills the sized version structure.
    let adapter = unsafe {
        CreateDXGIFactory1::<IDXGIFactory1>()
            .ok()
            .and_then(|factory| {
                let preferred = factory.cast::<IDXGIFactory6>().ok();
                (0..)
                    .map_while(|index| {
                        preferred
                            .as_ref()
                            .map_or_else(
                                || factory.EnumAdapters1(index),
                                |factory| {
                                    factory.EnumAdapterByGpuPreference::<IDXGIAdapter1>(
                                        index,
                                        DXGI_GPU_PREFERENCE_HIGH_PERFORMANCE,
                                    )
                                },
                            )
                            .ok()
                    })
                    .filter_map(|adapter| adapter.GetDesc1().ok())
                    .find(|desc| desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE.0 as u32 == 0
                        && (desc.DedicatedVideoMemory > 0 || matches!(desc.VendorId, 0x10de | 0x1002 | 0x8086)))
            })
    };
    let os = if unsafe { RtlGetVersion(&mut version) }.is_ok() {
        let name = if version.dwBuildNumber >= 22000 {
            "Windows 11"
        } else {
            "Windows"
        };
        format!(
            "{name} · {}.{}.{}",
            version.dwMajorVersion, version.dwMinorVersion, version.dwBuildNumber
        )
    } else {
        "Windows".into()
    };
    let gpu = adapter.as_ref().map(|desc| {
        String::from_utf16_lossy(&desc.Description)
            .trim_end_matches('\0')
            .to_owned()
    });
    Hardware {
        no_mesh_shaders: gpu.as_deref().is_some_and(lacks_mesh_shaders),
        gpu,
        vendor_id: adapter.as_ref().map(|desc| desc.VendorId),
        vram_bytes: adapter.map(|desc| desc.DedicatedVideoMemory),
        logical_cores: std::thread::available_parallelism().map_or(1, usize::from),
        os,
    }
}

#[cfg(not(windows))]
pub fn detect() -> Hardware {
    Hardware {
        gpu: None,
        vendor_id: None,
        no_mesh_shaders: false,
        vram_bytes: None,
        logical_cores: std::thread::available_parallelism().map_or(1, usize::from),
        os: std::env::consts::OS.to_owned(),
    }
}

/// Card names without mesh shaders, as `vodka.exe`'s GTX 10 profile reads them. Turing (GTX 16,
/// RTX 20) and later have them.
pub fn lacks_mesh_shaders(name: &str) -> bool {
    let n = name.to_lowercase();
    ["gtx 10", "gt 10", "gtx 9", "titan x", "titan v", "quadro p", "quadro m"]
        .iter()
        .any(|k| n.contains(k))
}

#[cfg(test)]
mod tests {
    use super::lacks_mesh_shaders;

    #[test]
    fn cards_without_mesh_shaders() {
        assert!(lacks_mesh_shaders("NVIDIA GeForce GTX 1080 Ti"));
        assert!(lacks_mesh_shaders("NVIDIA TITAN Xp"));
        assert!(!lacks_mesh_shaders("NVIDIA GeForce GTX 1660 SUPER"));
        assert!(!lacks_mesh_shaders("NVIDIA GeForce RTX 3070"));
        assert!(!lacks_mesh_shaders("AMD Radeon RX 6800 XT"));
    }
}
