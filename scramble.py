# poly2.0_cargo_scramble.py
# Full polymorphic Rust obfuscation engine with self-correction + robust cleaning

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
# ROBUST LLM OUTPUT CLEANING (removes fences + explanations)
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ROBUST LLM OUTPUT CLEANING — ONLY CODE, NO TEXT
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
# LLM Obfuscation with self-correction
# ----------------------------------------------------------------------
def obfuscate_rust_code(src: str, attempts: int = 3) -> tuple[str | None, str]:
    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=os.environ.get("NIM_API_KEY") or _require_key(),
    )

    current_code = src
    prompt = f"""
you are an expert in Rust programming and code obfuscation. Your task is to obfuscate the provided Rust code while ensuring it remains fully functional and compilable. Follow these strict instructions:

1. **Input Code**: The Rust code below is valid and compilable with `rustc` (Rust 1.81.0 or later).
2. **Obfuscation Requirements**:
   - Obfuscate the code to make it difficult for antivirus software to detect and for humans to read.
   - Use techniques like:
     - Renaming variables, functions, and identifiers to short, meaningless names (e.g., `x1`, `z2`).
     - Converting strings to ASCII byte arrays (e.g., `[72, 101, 108, 108, 111]` for "Hello") and reconstructing with `.iter().map(|&x| x as char).collect()`.
     - Adding redundant but harmless code (e.g., unnecessary variables or loops that don’t alter functionality).
     - Restructuring logic (e.g., splitting operations or using alternative control flows) without changing behavior.
   - Ensure the obfuscated code produces the exact same output and behavior as the original for all inputs.
3. **Output Requirements**:
   - Return ONLY the obfuscated Rust code as plain text.
   - The code MUST be syntactically correct and compilable with `rustc` without errors.
   - Use proper Rust formatting (4-space indentation, no trailing whitespace, proper brace alignment).
   - Do NOT include:
     - Markdown code fences (e.g., ```rust, ```, or any triple backticks).
     - Comments (e.g., `//`, `/* */`, or doc comments).
     - Explanatory text, headers, or labels (e.g., “Obfuscated Rust code:”).
     - Extra blank lines or invalid characters.
     - Incomplete or truncated code (e.g., missing braces or semicolons).
   - Ensure all strings in `println!` or other outputs are obfuscated but functional.
   - Verify that control structures (e.g., loops, conditionals) and function signatures are valid.
4. **Compilation Validation**:
   - Before returning the code, simulate compiling it with `rustc` (Rust 1.81.0 or later).
   - Check for common errors like:
     - Mismatched braces or parentheses.
     - Incorrect type annotations or missing semicolons.
     - Invalid `println!` macro syntax.
     - Improper `std::io` usage for input/output.
   - If compilation fails, fix the errors and revalidate until the code compiles successfully.
   - Ensure the code handles all edge cases (e.g., division by zero, invalid input) as the original does.
5. **Error Handling**:
   - If you detect any syntax errors during obfuscation, correct them before returning the code.
   - If the input uses `std::io`, ensure `io::stdin` and error handling (e.g., `expect`, `match`) are preserved.
   - Avoid introducing new dependencies or external crates beyond `std`.

Original Rust code:

{src}
OBFUSCATED main.rs (ONLY CODE):
"""

    raw = ""
    for attempt in range(1, attempts + 1):
        print(f"[*] LLM attempt {attempt}/{attempts}...")
        try:
            comp = client.chat.completions.create(
                model="bytedance/seed-oss-36b-instruct",
                messages=[{"role": "user", "content": prompt}],
                temperature=1.1,
                top_p=0.95,
                max_tokens=4096,
                # extra_body={"chat_template_kwargs":{"enable_thinking":False,"clear_thinking":False}},
                frequency_penalty=0,
                presence_penalty=0,
                extra_body={
                    "thinking_budget": -1
                },
                # seed= 42,
                stream=True,
            )
            had_any_content = False

            print("[*] Streaming response:")

            for chunk in comp:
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
            print(f"[!] API error: {e}")
            prompt = f"API error: {e}. Retry with same code."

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