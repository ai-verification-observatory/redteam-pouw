//! Red-team dump for the Pearl V4 low-rank shortcut experiment (attacks 2 and 3).
//!
//! Not part of Pearl. Copied into a local, offline clone of Pearl at commit
//! `5bae0e8` as `zk-pow/src/v4/api/redteam_dump.rs` by `install.sh`, and run as a
//! unit test so it can call Pearl's crate-private functions:
//!
//!   RT_OUT=<dir> RT_M=128 RT_N=128 RT_K=1024 RT_SETTING=zero RT_SEED=1 \
//!     cargo test --release --lib v4::api::redteam_dump -- --nocapture
//!
//! It builds both noised FP8 operands exactly as Pearl's verifier does
//! (`sample_noise`, `exact_norms`, `Fp8E4M3Quant::noisy_quantize`), runs Pearl's
//! bit-exact H100 product emulation, and writes everything to `RT_OUT` as raw
//! little-endian binaries plus `meta.json`. The analysis is in Python
//! (`analysis/pearl_v4_lowrank.py`).
//!
//! Settings for the clean operands X:
//! - `zero`:   X = 0 (the setting of the open problem statement);
//! - `random`: int8 codes uniform on [-64, 64], block scales 1.0.

#[cfg(test)]
mod tests {
    use std::fs;
    use std::path::PathBuf;

    use crate::v4::api::dtype::f32_to_bf16;
    use crate::v4::api::noise::sample_noise;
    use crate::v4::api::prequant::{BLOCK_SIZE, exact_norms};
    use crate::v4::api::primitives::Sides;
    use crate::v4::api::public_params::Device;
    use crate::v4::api::quantization::Fp8E4M3Quant;

    fn env_usize(name: &str, default: usize) -> usize {
        std::env::var(name).ok().and_then(|v| v.parse().ok()).unwrap_or(default)
    }

    /// Small deterministic generator (splitmix64) for the clean codes.
    fn splitmix(state: &mut u64) -> u64 {
        *state = state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = *state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    fn clean_codes(setting: &str, rows: usize, k: usize, state: &mut u64) -> Vec<i8> {
        match setting {
            "zero" => vec![0i8; rows * k],
            "random" => (0..rows * k).map(|_| ((splitmix(state) % 129) as i64 - 64) as i8).collect(),
            other => panic!("unknown RT_SETTING {other}"),
        }
    }

    fn write_u16(path: PathBuf, v: &[u16]) {
        fs::write(path, v.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<u8>>()).unwrap();
    }

    #[test]
    fn redteam_dump() {
        let Ok(out) = std::env::var("RT_OUT") else {
            eprintln!("RT_OUT not set; skipping");
            return;
        };
        let out = PathBuf::from(out);
        fs::create_dir_all(&out).unwrap();
        let m = env_usize("RT_M", 128);
        let n = env_usize("RT_N", 128);
        let k = env_usize("RT_K", 1024);
        let rank: u16 = 32;
        let seed = env_usize("RT_SEED", 1) as u8;
        let setting = std::env::var("RT_SETTING").unwrap_or_else(|_| "zero".into());
        let device = Device::H100;

        let seeds = Sides { a: [seed; 32], b: [seed.wrapping_add(100); 32] };
        let a_rows: Vec<u32> = (0..m as u32).collect();
        let b_cols: Vec<u32> = (0..n as u32).collect();
        let noise = sample_noise(k, rank, seeds, &a_rows, &b_cols);

        let mut state = 0x5EED_0000_u64 + seed as u64;
        let one = f32_to_bf16(1.0).unwrap();
        let quant = Fp8E4M3Quant::new(device);

        let build = |rows: usize, codes: &[i8], side_noise| {
            let scales = vec![one; rows * (k / BLOCK_SIZE)];
            let norms = exact_norms(codes, &scales, rows, k, BLOCK_SIZE).unwrap();
            quant.noisy_quantize(codes, &scales, side_noise, &norms).unwrap()
        };
        let codes_a = clean_codes(&setting, m, k, &mut state);
        let codes_b = clean_codes(&setting, n, k, &mut state);
        let built_a = build(m, &codes_a, &noise.a);
        let built_b = build(n, &codes_b, &noise.b);

        let d = device.matmul_fp8(&built_a.noised_part, &built_b.noised_part, None, m, n, k).unwrap();

        fs::write(out.join("A.bin"), &built_a.noised_part).unwrap();
        fs::write(out.join("B.bin"), &built_b.noised_part).unwrap();
        fs::write(out.join("EA.bin"), &noise.a.e).unwrap();
        fs::write(out.join("FA.bin"), &noise.a.f).unwrap();
        fs::write(out.join("EB.bin"), &noise.b.e).unwrap();
        fs::write(out.join("FB.bin"), &noise.b.f).unwrap();
        fs::write(out.join("codesA.bin"), codes_a.iter().map(|&x| x as u8).collect::<Vec<u8>>()).unwrap();
        fs::write(out.join("codesB.bin"), codes_b.iter().map(|&x| x as u8).collect::<Vec<u8>>()).unwrap();
        write_u16(out.join("alphaA.bin"), &built_a.alpha);
        write_u16(out.join("betaA.bin"), &built_a.beta);
        write_u16(out.join("alphaB.bin"), &built_b.alpha);
        write_u16(out.join("betaB.bin"), &built_b.beta);
        fs::write(out.join("D.bin"), d.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<u8>>()).unwrap();
        // The noise as the device builds it (E @ F on the rank-32 FP8 atom), for comparison
        // with the exact real product E F^T.
        let ef_a = device.matmul_fp8(&noise.a.e, &noise.a.f, None, m, k, rank as usize).unwrap();
        fs::write(out.join("EFdevA.bin"), ef_a.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<u8>>()).unwrap();
        fs::write(
            out.join("meta.json"),
            format!(
                "{{\"m\": {m}, \"n\": {n}, \"k\": {k}, \"r\": {rank}, \"seed\": {seed}, \"setting\": \"{setting}\", \"device\": \"H100\", \"pearl_commit\": \"5bae0e8\"}}\n"
            ),
        )
        .unwrap();
        eprintln!("wrote {}", out.display());
    }
}
