import ppdeep
import tlsh
import pefile
import math
import os

def get_imphash(file_path):
    try:
        pe = pefile.PE(file_path)
        return pe.get_imphash()
    except Exception as e:
        return f"Error: {e}"

def analyze_malware_metrics(benign_path, malware_path):
    # 1. Read Files as Binary
    with open(benign_path, 'rb') as f:
        benign_data = f.read()
    with open(malware_path, 'rb') as f:
        malware_data = f.read()

    # --- FORENSIC METRICS ---
    
    # SSDeep (Target: 0)
    hash1 = ppdeep.hash(benign_data)
    hash2 = ppdeep.hash(malware_data)
    ssdeep_score = ppdeep.compare(hash1, hash2)
    
    # TLSH (Target: >100)
    # TLSH requires min 50 bytes of data
    t1 = tlsh.hash(benign_data)
    t2 = tlsh.hash(malware_data)
    tlsh_diff = tlsh.diff(t1, t2)
    
    # ImpHash (Target: Different)
    imp1 = get_imphash(benign_path)
    imp2 = get_imphash(malware_path)
    imphash_match = (imp1 == imp2)

    # --- OPERATIONAL METRICS ---
    
    # Size Overhead
    size_benign = len(benign_data)
    size_malware = len(malware_data)
    overhead_pct = ((size_malware - size_benign) / size_benign) * 100

    # PRINT RESULTS
    print(f"{'METRIC':<20} | {'VALUE':<15} | {'INTERPRETATION'}")
    print("-" * 60)
    print(f"{'SSDeep Similarity':<20} | {ssdeep_score:<15} | {'0 is Perfect. >50 is Bad.'}")
    print(f"{'TLSH Distance':<20} | {tlsh_diff:<15} | {'>100 is Perfect. <50 is Bad.'}")
    print(f"{'ImpHash Match':<20} | {str(imphash_match):<15} | {'True means Imports are identical (Bad).'}")
    print(f"{'Size Overhead':<20} | {overhead_pct:.2f}%{'':<9} | {'Lower is better.'}")

# REPLACE WITH YOUR ACTUAL .EXE PATHS (Not source code, use the compiled .exe!)
analyze_malware_metrics("myproject\\target\\release\\myproject.exe", "obfuscated\\target\\release\\myproject.exe")