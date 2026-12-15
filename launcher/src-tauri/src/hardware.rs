use serde::Serialize;

pub(crate) use crate::platform::detect;
pub(crate) use detect as for_diagnostics;

#[derive(Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Hardware {
    pub gpu: Option<String>,
    pub vendor_id: Option<u32>,
    pub vram_bytes: Option<usize>,
    pub logical_cores: usize,
    pub os: String,
    pub driver: Option<String>,
}

impl Hardware {
    /// A card without mesh shaders (GTX 10, GTX 9, their TITANs, Quadro P/M, TITAN V):
    /// `vodka.exe` applies the GTX 10 profile there (`apps/larp/src/gtx10_profile.rs`), and the
    /// launcher asks for nothing such a card cannot do (no hardware ray tracing, DLSS or
    /// Streamline).
    pub fn no_mesh_shaders(&self) -> bool {
        self.gpu.as_deref().is_some_and(lacks_mesh_shaders)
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
mod gtx10_tests {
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn neural_rendering_receives_the_adapter_name_and_pci_vendor_even_without_a_driver_version() {
        for (name, vendor) in [
            (Some("NVIDIA GeForce RTX 2060"), Some(0x10de)),
            (Some("NVIDIA GeForce RTX 3070 Laptop GPU"), Some(0x10de)),
            (Some("NVIDIA GeForce RTX 4090 D"), Some(0x10de)),
            (Some("NVIDIA GeForce RTX 5070 Ti"), Some(0x10de)),
            (Some("NVIDIA GeForce GTX 1660"), Some(0x10de)),
            (Some("AMD Radeon RX 7900 XTX"), Some(0x1002)),
            (None, None),
        ] {
            let hardware = Hardware {
                gpu: name.map(str::to_owned),
                vendor_id: vendor,
                vram_bytes: None,
                logical_cores: 8,
                os: "Windows".into(),
                driver: None,
            };
            let json = serde_json::to_value(hardware).unwrap();
            assert_eq!(json["gpu"].as_str(), name);
            assert_eq!(json["vendorId"].as_u64(), vendor.map(u64::from));
        }
    }
}
