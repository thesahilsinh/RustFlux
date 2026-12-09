# poly2.0_cargo_scramble.py
# Full polymorphic Rust obfuscation engine with self-correction + robust cleaning
# Updated: defensive streaming + empty choices handling

import os
import subprocess
import re
from pathlib import Path
from openai import OpenAI

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------

# ── API key is loaded from the environment, never committed ──
def _require_key():
    raise SystemExit(
        "NIM_API_KEY is not set. Create a .env file (see .env.example) "
        "or:  export NIM_API_KEY=your-nvapi-key  /  "
        "set NIM_API_KEY=your-nvapi-key (Windows)"
    )

BASE_DIR = Path(__file__).parent.resolve()
INPUT_RS = BASE_DIR / "myproject" / "src" / "main.rs"
OBFUSCATED_DIR = BASE_DIR / "obfuscated"
OBFUSCATED_RS = OBFUSCATED_DIR / "src" / "main.rs"
OBFUSCATED_RAW = OBFUSCATED_DIR / "src" / "main_raw.rs"
TEMP_OBF_DIR = BASE_DIR / "temp_obf"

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
# ROBUST LLM OUTPUT CLEANING — ONLY CODE, NO TEXT
# ----------------------------------------------------------------------
def clean_llm_output(raw: str) -> str:
    text = raw.strip()

    # Remove ALL code fences
    text = re.sub(r"```[\w]*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^[\s\r\n]*```", "", text, flags=re.MULTILINE)
    text = re.sub(r"```$", "", text, flags=re.MULTILINE)

    lines = text.splitlines()
    start_idx = None

    # Find first line that looks like Rust code
    for i, line in enumerate(lines):
        s = line.strip()
        if (s.startswith(("use ", "#!", "fn ", "static ", "unsafe ", "struct ", "let ", 
                          "const ", "pub ", "impl ", "mod ", "extern ", "{")) or 
            "->" in s or "=>" in s):
            start_idx = i
            break

    if start_idx is None:
        return ""

    # Find approximate end
    end_idx = len(lines) - 1
    for i in range(len(lines) - 1, start_idx - 1, -1):
        s = lines[i].strip()
        if s and (s.endswith((";", "}", "]", ")")) or s.startswith(("fn ", "let ", "const "))):
            end_idx = i
            break

    code_lines = lines[start_idx:end_idx + 1]

    # Trim trailing non-code
    while code_lines and not code_lines[-1].strip().endswith((";", "}", "]", ")")):
        code_lines.pop()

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
            timeout=120,
        )
        output = result.stdout + "\n" + result.stderr
        if result.returncode == 0:
            return True, output
        else:
            lines = output.splitlines()
            error_block = [line for line in lines if line.strip().startswith(("error", "warning", "Compiling", "--"))]
            return False, "\n".join(error_block[:50]) or output
    except subprocess.TimeoutExpired:
        return False, "cargo build timed out after 120s"
    except Exception as e:
        return False, f"cargo error: {e}"

# ----------------------------------------------------------------------
# LLM Obfuscation with self-correction
# ----------------------------------------------------------------------
def obfuscate_rust_code(src: str, attempts: int = 3) -> tuple[str | None, str]:
    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=os.environ.get("NIM_API_KEY") or _require_key(),
    )

    current_code = src
    base_prompt = f"""
you are an expert in Rust programming and advanced code transformation. 
Your task is to heavily transform / minify / rename the provided Rust code while keeping it 100% functionally identical and compilable.

Strict rules:
- Return ONLY valid Rust code — no explanations, no markdown, no fences, no comments.
- Use short meaningless identifiers (x1, z9, q42, etc.)
- Replace literal strings with byte arrays + reconstruction when possible
- Preserve exact behavior and output
- Must compile cleanly with Rust 1.81+ and no external crates

Original code:

{src}

TRANSFORMED main.rs (code only):
"""

    raw_final = ""

    for attempt in range(1, attempts + 1):
        print(f"[*] Attempt {attempt}/{attempts}...")

        prompt = base_prompt if attempt == 1 else f"""
Previous attempt failed to compile. Here is the code you generated:

{current_code}

cargo build error:

{last_error}

Fix ONLY this code. Keep heavy renaming / string obfuscation. 
Return ONLY corrected Rust code — no fences, no text.
CORRECTED main.rs:
"""

        try:
            stream = client.chat.completions.create(
                model="nvidia/nemotron-3-nano-30b-a3b",   # verify this model is still available
                messages=[{"role": "user", "content": prompt}],
                temperature=0.9,
                top_p=0.95,
                max_tokens=16384,
                stream=True,
            )

            raw = ""
            had_any_content = False

            print("[*] Streaming response:")

            for chunk in stream:
                if not chunk.choices:
                    print("[!] Empty choices in chunk → likely filtered/refused by NVIDIA")
                    continue

                delta = chunk.choices[0].delta
                content = delta.content or ""
                
                if content:
                    print(content, end="", flush=True)  # live preview
                    raw += content
                    had_any_content = True

            print()  # newline after stream

            if not had_any_content:
                print("[!] NVIDIA returned NO content at all (possibly safety block)")
                raw = "// API returned empty response - likely content policy violation"

            # Save raw anyway
            write_rust_file(OBFUSCATED_RAW, raw, f"RAW attempt {attempt}")

            cleaned = clean_llm_output(raw)
            if not cleaned.strip():
                print("[!] Cleaning produced no valid code")
                continue

            write_rust_file(OBFUSCATED_RS, cleaned, f"CLEANED attempt {attempt}")

            # Compile
            success, cargo_output = cargo_build()
            if success:
                print(f"[+] SUCCESS — compiled on attempt {attempt}")
                return cleaned, raw

            print(f"[!] Compile failed:\n{cargo_output[:1500]}...")  # truncate long logs

            last_error = cargo_output
            current_code = cleaned

        except Exception as e:
            print(f"[!] API / streaming error: {e}")
            last_error = str(e)

    print("[!] All attempts failed.")
    return None, raw_final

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
        exe = OBFUSCATED_DIR / "target" / "release" / "myproject"   # usually no .exe on Linux/macOS
        if os.name == "nt":
            exe = exe.with_suffix(".exe")
        print(f"[+] Binary ready: {exe}")
        try:
            subprocess.run(["strip", str(exe)], cwd=OBFUSCATED_DIR, check=False)
            print("[+] Stripped binary (if strip is available)")
        except:
            pass
    else:
        print("[!] No compilable obfuscated version generated.")

if __name__ == "__main__":
    main()