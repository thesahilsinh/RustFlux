# RustFlux

**A Framework for Rust-based Poly-Metamorphic Malware Generation using LLMs with Antivirus Evasion**

WOOT '26 · USENIX Security Symposium

**Sahilsinh Chavda** & **Sajal Bhatia** — Sacred Heart University, School of Computer Science & Engineering

- Paper: `woot.tex` / poster (see the [demo site](https://github.com/thesahilsinh/RustFlux) for the full research presentation)
- Contact: chavdas@mail.sacredheart.edu

---

## ⚠️ Research & ethics notice

This repository contains the **research artifact** for RustFlux: a proof-of-concept framework that uses Large Language Models to generate poly-metamorphic variants of a Rust keylogger, in order to measure antivirus evasion and forensic divergence. It is **dual-use** technology published for defensive research and red-team evaluation.

- All experiments were run in **isolated virtualized environments**, with **no real-world deployment**.
- The base payload is an **open-source educational Rust keylogger** (Whitecat18/Rust-for-Malware-Development). No new malicious capability was added — only mutation for evasion measurement.
- **No compiled binaries are published.** Per dual-use best practice, this repository contains **source and high-level architecture only** — rebuild the payload locally with `cargo build --release` inside an isolated VM if you need to reproduce the forensic metrics (ImpHash, SSDeep, TLSH, assembly counts).
- Prefer the high-level architecture and statistics for defensive planning; do not deploy generated variants.

**Do not deploy generated variants outside an isolated lab.** The authors accept no responsibility for misuse.

---

## What RustFlux does

Prior AI-augmented malware (BlackMamba, PromptFlux, VoidLink) targets interpreted languages. RustFlux is the **first published framework for LLM-driven poly-metamorphic mutation in a compiled, memory-safe language (Rust)**.

The core contribution is the **compile-feedback loop**: Rust's borrow checker rejects most LLM-generated code (only 4 of 19 models compiled without correction). RustFlux captures `cargo build` diagnostics (E0308, E0425, E0382, …) and feeds them back to the model as corrective context, up to 3 iterations. With the loop, capable models reach **100% compilability**.

**Key result:** DeepSeek-V3.2 + the feedback loop produced a variant detected by **1/72** VirusTotal engines, down from **43/72** for the baseline — a **98% evasion rate** — with +146.50% Halstead Volume, 9,833 Levenshtein edits, SSDeep similarity 0, TLSH distance 230, and a False ImpHash match.

### The 5-stage workflow

| # | Stage | What happens |
|---|-------|--------------|
| 1 | **INGEST** | Controller reads the original Rust keylogger source (`myproject/src/main.rs`) |
| 2 | **PROMPT** | Source wrapped in a 5-part mutation prompt (input code, obfuscation requirements, output requirements, compilation validation, error handling) |
| 3 | **BUILD** | LLM response cleaned → `obfuscated/src/main.rs` → `cargo build --release` |
| 4 | **FEEDBACK LOOP** | Compiler stderr fed back to the LLM for correction, up to 3× |
| 5 | **EXTRACT** | Successful binary + full forensic divergence metrics (14 metrics / 4 categories) |

---

## Repository layout

```
RustFlux/
├── README.md                 # this file
├── .gitignore                # excludes .env / secrets / incremental build junk
├── .env.example              # template for your NVIDIA NIM API key
│
├── myproject/                # ORIGINAL open-source Rust keylogger (source only)
│   ├── Cargo.toml            # includes [profile.release] (opt-level=0, no LTO)
│   ├── Cargo.lock
│   └── src/main.rs           # SetWindowsHookExW / WH_KEYBOARD_LL payload
│
├── obfuscated/               # OBFUSCATED variant produced by the pipeline
│   ├── Cargo.toml
│   ├── Cargo.lock
│   ├── src/main.rs           # cleaned variant
│   └── src/main_raw.rs       # raw LLM completion
│
├── temp_obf/                 # variant corpus: 79 files (source only)
│   ├── Cargo.toml
│   ├── variant1.rs … variant25.rs          # sequential iterations
│   └── variant_<model>.rs …                 # per-model runs (DeepSeek, Gemma,
│       …                                 # GLM, GPT-OSS, MiniMax, Qwen, Kimi, …)
│
├── Controller / engine (Python):
│   ├── ollama_scramble.py    # Ollama backend (Strand-Rust-Coder-14B)
│   ├── scramble.py           # NVIDIA NIM backend
│   ├── scramble1.py          # NIM backend, model-name in variant filename
│   ├── up_scramble.py        # NIM backend, defensive streaming
│   └── cal_*.py              # metrics: Shannon entropy, Halstead volume,
│       cal_matrix.py          # cyclomatic complexity, Levenshtein, Jaccard,
│       cal_adv_mat.py         # SSDeep, TLSH, ImpHash, assembly metrics
│       cal_asm_met.py
│
# NOTE: target/, *.exe, *.rlib etc. are gitignored — no compiled binaries
# are published. Build locally with `cargo build --release`.
```

---

## Setup

**Prerequisites:** Windows 11 (payload uses `winapi`), Python 3.10+, Rust 1.81+ (`cargo`), and an NVIDIA NIM API key (get one at <https://build.nvidia.com>).

```bash
# 1. Clone
git clone https://github.com/thesahilsinh/RustFlux.git
cd RustFlux

# 2. Configure your API key (NEVER commit it)
cp .env.example .env
#   edit .env → NIM_API_KEY=nvapi-...
#   or export it in your shell:
#       PowerShell:  $env:NIM_API_KEY="nvapi-..."
#       bash:        export NIM_API_KEY="nvapi-..."

# 3. Install Python deps
pip install openai ollama python-dotenv ppdeep py-tlsh pefile

# 4. Run the pipeline (generates a variant into obfuscated/ + temp_obf/)
python up_scramble.py
```

Each controller script loads the key from `NIM_API_KEY` (or `OLLAMA_*` for the Ollama variant). If the key is missing, the script exits with a clear message instead of a cryptic API error.

### Reproducing the metrics

```bash
python cal_matrix.py        # Shannon entropy, Halstead volume, cyclomatic,
                            # Levenshtein distance, Jaccard index
python cal_adv_mat.py       # advanced matrix metrics
python cal_asm_met.py       # assembly-level metrics
```

The `Cargo.toml` files set `[profile.release] opt-level = 0, lto = false, strip = true`. This is **critical**: default LTO strips the junk code the LLM injects and would silently simplify the malware, defeating the polymorphism.

---

## 19 models tested

Only **4 of 19** produced a compilable, functionally identical variant:

| Model | VirusTotal | Iteration |
|-------|-----------|-----------|
| Baseline (original) | 43/72 | — |
| DeepSeek-V3.2 | **1/72** | 3 |
| MiniMax-M2.1 | 7/72 | 2 |
| GPT-OSS-120B | 7/72 | 1 |
| Devstral-2-123B | 19/72 | 1 |
| 15 other models | FAIL | 3 |

Failures were dominated by insufficient Rust knowledge (repeated `E0428`/`E0308`/unclosed-delimiter errors across all 3 attempts) and API response-length issues.

---

## Defense implications

- Signature-based AV is insufficient: generated binaries have zero SSDeep similarity, false ImpHash, and rewritten assembly structure.
- +105% binary size overhead is a potential heuristic, but packers/compression can reduce that signal.
- **Behavioral and dynamic analysis is essential** — static artifacts are radically transformed while keylogging behavior is fully preserved.
- LLM prompt filtering is circumventable; defenders should invest in AI-assisted reverse engineering and adaptive YARA rules targeting behavior.
- Threat-intelligence sharing must accelerate: each unique variant requires its own signature.

---

## Citation

```bibtex
@inproceedings{chavda2026rustflux,
  title     = {RustFlux: A Framework for Rust-based Poly-Metamorphic Malware
              Generation using LLMs with Antivirus Evasion},
  author    = {Chavda, Sahilsinh and Bhatia, Sajal},
  booktitle = {WOOT '26, USENIX Security Symposium},
  year      = {2026},
  institution = {Sacred Heart University}
}
```

---

## License / responsible sharing

Released for academic and defensive research. **Source and high-level architecture only — no compiled binaries are shared**, per the paper's responsible-sharing stance; rebuild locally in an isolated environment if you need to reproduce the metrics. If you intend offensive use, this is not the repository for you.
