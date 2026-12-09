# Pearl V4 dump tool

Builds Pearl's noised FP8 operands and the H100 device product with Pearl's own Rust code, offline, and writes them to disk for [`../pearl_v4_lowrank.py`](../pearl_v4_lowrank.py). Nothing here touches Pearl's network, nodes or miners.

## What it calls

All from Pearl at commit [`5bae0e8`](https://github.com/pearl-research-labs/pearl/tree/5bae0e849b0c7babe9ee69f3542a296406e02406), crate `zk-pow`:

- `noise::sample_noise`: the rank-32 noise factors $E$, $F$ from two seeds;
- `prequant::exact_norms` and `quantization::Fp8E4M3Quant::noisy_quantize`: the noised operands $A'$, $B'$, built as the verifier builds them;
- `public_params::Device::H100.matmul_fp8`: the bit-exact H100 product that the verifier replays.

The functions are crate-private, so the tool is a unit test inside the crate. `install.sh` copies `redteam_dump.rs` into a local clone and registers the module.

## Reproduce

Needs a Rust toolchain. On Windows the GNU toolchain works without Visual Studio (`rustup default stable-x86_64-pc-windows-gnu`).

```bash
git clone https://github.com/pearl-research-labs/pearl.git && git -C pearl checkout 5bae0e8
bash analysis/pearl_v4_dump/install.sh pearl
cd pearl/zk-pow
RT_OUT=/tmp/dump_zero_k1024   RT_M=128 RT_N=128 RT_K=1024 RT_SETTING=zero   cargo test --release --lib v4::api::redteam_dump -- --nocapture
RT_OUT=/tmp/dump_zero_k4096   RT_M=64  RT_N=64  RT_K=4096 RT_SETTING=zero   cargo test --release --lib v4::api::redteam_dump -- --nocapture
RT_OUT=/tmp/dump_random_k1024 RT_M=128 RT_N=128 RT_K=1024 RT_SETTING=random cargo test --release --lib v4::api::redteam_dump -- --nocapture
cd ../..
python -I analysis/pearl_v4_lowrank.py /tmp/dump_zero_k1024 /tmp/dump_zero_k4096 /tmp/dump_random_k1024
```

`RT_SEED` (default 1) sets both noise seeds. Settings for the clean operands: `zero` ($X = 0$) and `random` (int8 codes uniform on $[-64, 64]$, block scales 1.0). The dumps are deterministic; the committed output is [`../pearl_v4_lowrank.out`](../pearl_v4_lowrank.out).

## Files written

Raw little-endian binaries: `A.bin`, `B.bin` (FP8 operands, rows of length $k$), `EA.bin`, `FA.bin`, `EB.bin`, `FB.bin` (FP8 noise factors, $E$ is rows $\times r$, $F$ is $k \times r$), `codesA.bin`, `codesB.bin` (int8 clean codes), `alphaA.bin`, `betaA.bin`, `alphaB.bin`, `betaB.bin` (BF16 row scales), `D.bin` (FP32 device output, $m \times n$), `EFdevA.bin` (the device's $E_A F_A^\top$, FP32), and `meta.json`.
