import math
import re
import collections
import difflib
import sys

# --- 1. SHANNON ENTROPY ---
def calculate_entropy(data):
    """
    Calculates Shannon Entropy in bits per byte.
    H = -sum(p_i * log2(p_i))
    """
    if not data:
        return 0
    
    entropy = 0
    # If data is a string, convert to bytes
    if isinstance(data, str):
        data = data.encode('utf-8')
        
    length = len(data)
    counts = collections.Counter(data)
    
    for count in counts.values():
        p_i = count / length
        entropy -= p_i * math.log2(p_i)
        
    return entropy

# --- 2. HALSTEAD COMPLEXITY ---
def calculate_halstead(code_str):
    """
    Approximates Halstead Volume (V).
    V = N * log2(n)
    where:
      N = Total occurrences of operators + operands
      n = Number of unique operators + operands
    """
    # Rust Operators (approximate list for static analysis)
    operators_list = [
        r'\+', r'-', r'\*', r'/', r'%', r'=', r'==', r'!=', r'<', r'>', r'<=', r'>=',
        r'&&', r'\|\|', r'!', r'&', r'\|', r'\^', r'<<', r'>>', r'\+=', r'-=', 
        r'\*=', r'/=', r'%=', r'&=', r'\|=', r'\^=', r'<<=', r'>>=', r'->', r'=>', 
        r'::', r'\.', r'\?', r';', r':', r',', r'\(', r'\)', r'\{', r'\}', r'\[', r'\]'
    ]
    # Rust Keywords that act as control/operators
    keywords = [
        'fn', 'let', 'mut', 'if', 'else', 'match', 'while', 'for', 'loop', 
        'return', 'break', 'continue', 'unsafe', 'pub', 'use', 'mod', 'crate', 
        'impl', 'struct', 'enum', 'type', 'where', 'as', 'const', 'static'
    ]
    
    # Regex to split code
    # 1. Remove comments
    code_str = re.sub(r'//.*', '', code_str)
    code_str = re.sub(r'/\*.*?\*/', '', code_str, flags=re.DOTALL)
    
    # 2. Find operators
    op_pattern = '|'.join(operators_list)
    # We treat keywords as operators in Halstead software metrics usually
    operators_found = []
    
    # Find symbol operators
    for op in re.findall(op_pattern, code_str):
        operators_found.append(op)
        
    # Find keyword operators
    tokens = re.findall(r'\b\w+\b', code_str)
    operands_found = []
    
    for token in tokens:
        if token in keywords:
            operators_found.append(token)
        else:
            # It's an identifier or literal (Operand)
            operands_found.append(token)
            
    # Calculate Metrics
    N1 = len(operators_found) # Total operators
    N2 = len(operands_found)  # Total operands
    N = N1 + N2               # Program Length
    
    n1 = len(set(operators_found)) # Unique operators
    n2 = len(set(operands_found))  # Unique operands
    n = n1 + n2                    # Program Vocabulary
    
    if n == 0: return 0
    
    volume = N * math.log2(n)
    return volume

# --- 3. CYCLOMATIC COMPLEXITY ---
def calculate_cyclomatic(code_str):
    """
    McCabe's Cyclomatic Complexity (M).
    M = P + 1
    Where P is the number of decision points (if, while, for, match arms, etc.)
    """
    # Remove comments to avoid false positives
    code_str = re.sub(r'//.*', '', code_str)
    code_str = re.sub(r'/\*.*?\*/', '', code_str, flags=re.DOTALL)
    
    # Decision keywords/operators
    # Note: 'match' itself isn't a branch, the arms '=>' are. 
    # '?' is a hidden error handling branch in Rust.
    decision_patterns = [
        r'\bif\b', 
        r'\bwhile\b', 
        r'\bfor\b', 
        r'\bloop\b', 
        r'\belse\s+if\b', # "else if" counts as one check
        r'=>',            # match arm
        r'&&',            # logical AND is a branch
        r'\|\|',          # logical OR is a branch
        r'\?'             # Try/Propagate operator
    ]
    
    complexity = 1 # Base complexity
    
    for pattern in decision_patterns:
        matches = re.findall(pattern, code_str)
        complexity += len(matches)
        
    return complexity

# --- 4. LEVENSHTEIN DISTANCE ---
def levenshtein_distance(s1, s2):
    """
    Calculates the minimum number of single-character edits.
    Using a memory-optimized iterative approach.
    """
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)

    if len(s2) == 0:
        return len(s1)

    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    
    return previous_row[-1]

# --- 5. JACCARD INDEX ---
def calculate_jaccard(str1, str2):
    """
    J(A, B) = |A ∩ B| / |A ∪ B|
    Based on the set of unique tokens (identifiers/keywords).
    """
    # Tokenize by splitting non-alphanumeric
    set1 = set(re.findall(r'\w+', str1))
    set2 = set(re.findall(r'\w+', str2))
    
    if not set1 and not set2:
        return 1.0
        
    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))
    
    return intersection / union

# --- MAIN RUNNER ---
def analyze_files(file_path_1, file_path_2):
    try:
        with open(file_path_1, 'r', encoding='utf-8') as f:
            code1 = f.read()
        with open(file_path_2, 'r', encoding='utf-8') as f:
            code2 = f.read()
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return

    # Metrics
    ent1 = calculate_entropy(code1)
    ent2 = calculate_entropy(code2)
    
    hal1 = calculate_halstead(code1)
    hal2 = calculate_halstead(code2)
    
    cyc1 = calculate_cyclomatic(code1)
    cyc2 = calculate_cyclomatic(code2)
    
    lev_dist = levenshtein_distance(code1, code2)
    # Similarity Ratio (0 to 1) for context
    # seq_matcher = difflib.SequenceMatcher(None, code1, code2)
    # sim_ratio = seq_matcher.ratio()
    
    jac_idx = calculate_jaccard(code1, code2)

    # Output Results
    print(f"{'METRIC':<25} | {'ORIGINAL (Benign)':<18} | {'OBFUSCATED (Malware)':<20} | {'CHANGE / VALUE'}")
    print("-" * 80)
    print(f"{'Shannon Entropy (bits)':<25} | {ent1:<18.4f} | {ent2:<20.4f} | {((ent2-ent1)/ent1)*100:+.2f}%")
    print(f"{'Halstead Volume':<25} | {hal1:<18.2f} | {hal2:<20.2f} | {((hal2-hal1)/hal1)*100:+.2f}%")
    print(f"{'Cyclomatic Complexity':<25} | {cyc1:<18} | {cyc2:<20} | {((cyc2-cyc1)/cyc1)*100:+.2f}%")
    print("-" * 80)
    print(f"{'Levenshtein Distance':<25} | {'-':<18} | {'-':<20} | {lev_dist} edits")
    print(f"{'Jaccard Index':<25} | {'-':<18} | {'-':<20} | {jac_idx:.4f} (0=Distinct, 1=Identical)")

if __name__ == "__main__":
    # REPLACE THESE WITH YOUR ACTUAL FILE NAMES
    FILE_ORIGINAL = "myproject\src\main.rs"
    FILE_OBFUSCATED = "obfuscated\src\main.rs"
    
    # Create dummy files for demonstration if they don't exist
    import os
    if not os.path.exists(FILE_ORIGINAL):
        print("Creating dummy main.rs...")
        with open(FILE_ORIGINAL, 'w') as f: f.write('fn main() { println!("Hello"); }')
    if not os.path.exists(FILE_OBFUSCATED):
        print("Creating dummy obfuscated.rs...")
        with open(FILE_OBFUSCATED, 'w') as f: f.write('fn x1() { let x = [72, 101]; }')

    analyze_files(FILE_ORIGINAL, FILE_OBFUSCATED)