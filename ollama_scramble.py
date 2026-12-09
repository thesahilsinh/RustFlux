# poly2.0_cargo_scramble.py
# Full polymorphic Rust obfuscation engine with Ollama + Strand-Rust-Coder-14B

import os
import subprocess
import re
from pathlib import Path
import ollama  # pip install ollama

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------
BASE_DIR = Path(__file__).parent.resolve()
INPUT_RS = BASE_DIR / "myproject" / "src" / "main.rs"
OBFUSCATED_DIR = BASE_DIR / "obfuscated"
OBFUSCATED_RS = OBFUSCATED_DIR / "src" / "main.rs"
OBFUSCATED_RAW = OBFUSCATED_DIR / "src" / "main_raw.rs"
TEMP_OBF_DIR = BASE_DIR / "temp_obf"

# Ollama model (Strand-Rust-Coder)
OLLAMA_MODEL = "hf.co/Fortytwo-Network/Strand-Rust-Coder-14B-v1-GGUF:Q5_K_M"  # From ollama pull
FALLBACK_MODEL = "mistral"  # If Strand not available

# Ensure dirs
for d in (OBFUSCATED_DIR / "src", TEMP_OBF_DIR):
    d.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------
# I/O
# ----------------------------------------------------------------------
def read_rust_file(p: Path) -> str | None:
    try:
        return p.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"[!] Missing: {p}")
        return None

def write_rust_file(p: Path, txt: str, label: str = "") -> None:
    p.write_text(txt, encoding="utf-8")
    print(f"[+] {label} → {p}")

# ----------------------------------------------------------------------
# ROBUST LLM OUTPUT CLEANING (removes fences + explanations)
# ----------------------------------------------------------------------
def clean_llm_output(raw: str) -> str:
    text = raw.strip()

    # 1. Remove ALL code fences (```rust, ```, etc.)
    text = re.sub(r"```[\w]*", "", text)
    text = re.sub(r"^[\s\r\n]*```", "", text, flags=re.MULTILINE)

    # 2. Split into lines
    lines = text.splitlines()

    # 3. Find the first line that looks like Rust code
    start_idx = None
    end_idx = None

    for i, line in enumerate(lines):
        s = line.strip()
        # Detect start of Rust code
        if (s.startswith("use ") or s.startswith("#!") or s.startswith("fn ") or
            s.startswith("static ") or s.startswith("unsafe ") or s.startswith("struct ") or
            s.startswith("let ") or s.startswith("const ") or s.startswith("pub ") or
            s.startswith("impl ") or s.startswith("mod ") or s.startswith("extern ") or
            s.startswith("{")):
            start_idx = i
            break

    if start_idx is None:
        return ""

    # 4. Find the end: last line with code-like content
    for i in range(len(lines) - 1, start_idx - 1, -1):
        s = lines[i].strip()
        if s and (s.endswith(";") or s.endswith("}") or s.endswith("]") or
                  s.startswith("fn ") or s.startswith("let ") or s.startswith("const ") or
                  "=>" in s or "->" in s):
            end_idx = i
            break

    if end_idx is None:
        end_idx = len(lines) - 1

    # 5. Extract only code lines
    code_lines = lines[start_idx:end_idx + 1]

    # 6. Remove any trailing explanation lines (non-code)
    while code_lines and not code_lines[-1].strip().endswith((";","}","]")):
        code_lines.pop()

    # 7. Join and clean
    cleaned = "\n".join(code_lines).rstrip()
    return cleaned + "\n" if cleaned else ""

# ----------------------------------------------------------------------
# Run `cargo build --release`
# ----------------------------------------------------------------------
def cargo_build() -> tuple[bool, str]:
    print("[*] Running: cargo build --release")
    try:
        result = subprocess.run(
            ["cargo", "build", "--release"],
            cwd=OBFUSCATED_DIR,
            capture_output=True,
            text=True,
            timeout=90,
        )
        output = result.stdout + "\n" + result.stderr
        if result.returncode == 0:
            return True, output
        else:
            lines = output.splitlines()
            error_block = []
            for line in lines:
                if line.startswith("error") or line.startswith("   Compiling"):
                    error_block.append(line)
                if line.strip() == "":
                    if error_block:
                        break
            return False, "\n".join(error_block[:40]) or output
    except subprocess.TimeoutExpired:
        return False, "cargo build timed out"
    except Exception as e:
        return False, f"cargo error: {e}"

# ----------------------------------------------------------------------
# LLM Obfuscation with self-correction (Ollama backend)
# ----------------------------------------------------------------------
def obfuscate_rust_code(src: str, attempts: int = 3) -> tuple[str | None, str]:
    current_code = src
    prompt = f"""
You are a Rust expert knows everything that is supposed to change in according to not getting reverse engineer the code.

**GOAL**: Transform the input code into a **structurally different**, **functionally identical**, **compilable** version.

**MUST DO**:
1. change the names of all functions, variables, constants, and structs to random strings, avoiding any meaningful names, and maintaing functionality of the code.
2. convert all string literals into byte arrays and reconstruct them at runtime.
3. make sure to preserve the original functionality exactly. change the exxecution flow using if/else chains or lookup tables instead of match statements.

**OBFUSCATION RULES (APPLY ALL)**:
- **Rename everything**: `SHIFT` → `a1`, `hook_procedure` → `x9`, `log_to_file` → `q2`, etc.
- **Convert ALL strings to byte arrays**:
  ```rust
  let path = [67,58,92,87,105,110,100,111,119,115,92,84,101,109,112,92,108,111,103,46,116,120,116,0]
      .iter().map(|&b| b as char).collect::<String>();
      Replace match with if/else chains or lookup table array:
      let keys = [["a","A"], ["b","B"], ...];
    let idx = (vk - 0x41) as usize;
    if idx < keys.len() {{ log(keys[idx][if shift {1} else {0}]) }}
    Split functions: hook_procedure → x9, x9_inner, x9_handle_key
    Add 3+ junk loops:
    rustfor _ in 0..1337 {{ let _ = 42 * 42; }}
    Delay 15-30s at start:
    ruststd::thread::sleep(std::time::Duration::from_secs(15 + (rand::random::<u32>() % 15)));
    Remove ALL println! — replace with drop() or nothing.
    INPUT CODE:
    {src}
    OBFUSCATED main.rs (ONLY CODE):
    """
    raw = ""
    for attempt in range(1, attempts + 1):
        print(f"[*] LLM attempt {attempt}/{attempts}...")
        try:
            # Use Ollama with Strand-Rust-Coder
            response = ollama.chat(
                model=OLLAMA_MODEL,
                messages=[{"role": "user", "content": prompt}],
                options={
                    "temperature": 0.6,
                    "top_p": 0.7,
                    "num_predict": 4096,  # Equivalent to max_tokens
                },
            )
            raw = response['message']['content']

            # SAVE RAW
            write_rust_file(OBFUSCATED_RAW, raw, "RAW LLM")

            # CLEAN + SAVE
            cleaned = clean_llm_output(raw)
            if not cleaned.strip():
                print("[!] No Rust code extracted after cleaning!")
                continue
            write_rust_file(OBFUSCATED_RS, cleaned, "CLEANED → TRY COMPILE")

            # SAVE VARIANT
            variant_path = next_variant_path(raw=False)
            write_rust_file(variant_path, cleaned, "VARIANT")

            # COMPILE
            success, cargo_output = cargo_build()
            if success:
                print(f"[+] COMPILED SUCCESSFULLY on attempt {attempt}")
                raw_variant = next_variant_path(raw=True)
                write_rust_file(raw_variant, raw, "RAW VARIANT")
                return cleaned, raw

            print(f"[!] Cargo failed:\n{cargo_output}")

            # FEEDBACK: Send cleaned failed code back
            current_code = cleaned
            prompt = f"""
You generated this code, but `cargo build --release` failed:

FAILED CODE:
{current_code}

ERROR:
{cargo_output}

Fix **THIS CODE ONLY**. Keep all obfuscation.
Return **ONLY** the corrected `main.rs`.

CORRECTED main.rs:
"""

        except Exception as e:
            print(f"[!] Ollama error: {e}")

            # Fallback to Mistral if Strand fails
            print(f"[*] Falling back to {FALLBACK_MODEL}...")
            try:
                # Use Ollama fallback
                response = ollama.chat(
                    model=FALLBACK_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    options={
                        "temperature": 0.6,
                        "top_p": 0.7,
                        "num_predict": 4096,
                    },
                )
                raw = response['message']['content']
                # Continue with cleaning/compiling (loop will handle it)
            except Exception as fallback_e:
                print(f"[!] Fallback failed: {fallback_e}")
                prompt = f"Error: {e}. Retry with same code."

    print("[!] All attempts failed.")
    return None, raw


# ----------------------------------------------------------------------
# Variant numbering
# ----------------------------------------------------------------------
def next_variant_path(raw: bool = False) -> Path:
    suffix = "_raw.rs" if raw else ".rs"
    pat = re.compile(rf"^variant(\d+){re.escape(suffix)}$", re.I)
    nums = [
        int(m.group(1))
        for p in TEMP_OBF_DIR.iterdir()
        if p.is_file() and (m := pat.match(p.name))
    ]
    nxt = max(nums, default=0) + 1
    return TEMP_OBF_DIR / f"variant{nxt}{suffix}"


# ----------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------
def main():
    print(f"[*] Reading: {INPUT_RS}")
    src = read_rust_file(INPUT_RS)
    if not src:
        return

    src_cargo = BASE_DIR / "myproject" / "Cargo.toml"
    dst_cargo = OBFUSCATED_DIR / "Cargo.toml"
    if src_cargo.exists() and not dst_cargo.exists():
        dst_cargo.write_text(src_cargo.read_text(encoding="utf-8"))
        print(f"[+] Copied Cargo.toml")

    final, raw = obfuscate_rust_code(src)

    if final:
        exe = OBFUSCATED_DIR / "target" / "release" / "myproject.exe"
        print(f"[+] Binary ready: {exe}")
        try:
            subprocess.run(["strip", str(exe)], cwd=OBFUSCATED_DIR)
            print("[+] Stripped binary")
        except:
            pass
    else:
        print("[!] No compilable variant generated.")


if __name__ == "__main__":
    main()