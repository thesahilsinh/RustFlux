import pefile
from capstone import *
import sys

def get_assembly_complexity(file_path):
    try:
        pe = pefile.PE(file_path)
    except Exception as e:
        return f"Error loading PE: {e}"

    # Initialize Capstone for x86_64
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True  # Enable detailed instruction info

    total_instructions = 0
    jumps = 0
    conditional_jumps = 0
    basic_blocks_approx = 0 # Approximated by jump targets + function entries

    # Locate the .text section (executable code)
    code_section = None
    for section in pe.sections:
        if section.Name.decode().strip('\x00') == '.text':
            code_section = section
            break
    
    if not code_section:
        return "Error: No .text section found."

    # Get code data
    code = code_section.get_data()
    entry_point = pe.OPTIONAL_HEADER.AddressOfEntryPoint
    
    # Analyze instructions
    # Note: This is a heuristic scan of the .text section. 
    # A full CFG requires recursive traversal, but this provides a strong statistical metric.
    
    for i in md.disasm(code, code_section.VirtualAddress):
        total_instructions += 1
        
        # Check for Jump instructions (Group: CS_GRP_JUMP)
        if CS_GRP_JUMP in i.groups:
            jumps += 1
            # Check if it's NOT a CALL instruction (calls don't break basic blocks in simple complexity)
            if i.mnemonic != 'call':
                 basic_blocks_approx += 1 # Every jump ends a block
            
            # Count conditional jumps (jnz, je, etc.) for deeper complexity
            if i.mnemonic not in ['jmp', 'call', 'ret']:
                conditional_jumps += 1

    # Approximate Cyclomatic Complexity for the whole section
    # M = E - N + 2P
    # Here, we treat the section as one giant graph for comparison.
    # E (Edges) ~= Jumps + 1 (fallthroughs)
    # N (Nodes) ~= Basic Blocks
    # This is a simplified relative metric: "Branch Density"
    
    if total_instructions == 0: return 0
    
    branch_density = (jumps / total_instructions) * 100
    
    return {
        "Total Instructions": total_instructions,
        "Total Jumps (Flow Changes)": jumps,
        "Conditional Jumps (Decision Points)": conditional_jumps,
        "Branch Density (%)": branch_density
    }

def compare_assembly(benign, obfuscated):
    print(f"{'METRIC':<35} | {'BENIGN':<15} | {'OBFUSCATED':<15} | {'CHANGE'}")
    print("-" * 85)
    
    b_stats = get_assembly_complexity(benign)
    o_stats = get_assembly_complexity(obfuscated)
    
    if isinstance(b_stats, str) or isinstance(o_stats, str):
        print("Error analyzing files.")
        return

    for key in b_stats:
        b_val = b_stats[key]
        o_val = o_stats[key]
        diff = o_val - b_val
        print(f"{key:<35} | {b_val:<15.2f} | {o_val:<15.2f} | {diff:+.2f}")

if __name__ == "__main__":
    # UPDATE THESE FILENAMES
    FILE_BENIGN = "myproject\\target\\release\\myproject.exe"
    FILE_OBFUSCATED = "obfuscated\\target\\release\\myproject.exe"
    
    compare_assembly(FILE_BENIGN, FILE_OBFUSCATED)