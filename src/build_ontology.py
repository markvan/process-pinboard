#!/usr/bin/env python3
import os
import json
import re
import google.generativeai as genai
from datetime import datetime
from dotenv import load_dotenv
from collections import defaultdict

# --- CONFIGURATION ---
INPUT_DIR = "visualization"
OUTPUT_DIR = "visualization"

# File to read
import glob
def get_latest_nodes_file():
    files = glob.glob(os.path.join(INPUT_DIR, "graph-data-gemini-consolidated-*.js"))
    if not files:
        # Fallback to semantic if consolidated not found
        files = glob.glob(os.path.join(INPUT_DIR, "graph-data-semantic-*.js"))
    return sorted(files)[-1] if files else None

NODES_FILE = get_latest_nodes_file()

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

def extract_json_from_js(filepath, var_name):
    """Extract JSON object assigned to a specific variable from a .js file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Simple search for the assignment
    pattern = rf"{re.escape(var_name)}\s*=\s*(.*?);\s*(?:const|var|let|$)"
    match = re.search(pattern, content, re.DOTALL)
    
    if not match:
        # Fallback
        pattern = rf"{re.escape(var_name)}\s*=\s*(.*)"
        match = re.search(pattern, content, re.DOTALL)
        if match:
            json_str = match.group(1).split('const ')[0].split('var ')[0].split('let ')[0].strip()
            if json_str.endswith(';'): json_str = json_str[:-1]
            return json.loads(json_str)
            
    if match:
        json_str = match.group(1).strip()
        return json.loads(json_str)
    
    raise ValueError(f"Could not extract {var_name} from {filepath}")

def build_ontology_hierarchy(groups):
    """Ask Gemini to group the 329 communities into a hierarchy."""
    model = genai.GenerativeModel('gemini-2.0-flash')
    
    # Format the groups for the prompt
    groups_list = []
    for gid, name in groups.items():
        groups_list.append(f"{gid}: {name}")
    
    groups_text = "\n".join(groups_list)
    
    prompt = f"""
I have 329 semantic clusters from a personal knowledge graph. I need to organize them into a 3-level hierarchy (Ontology).

Level 1 (Top): ~10-15 Broad Disciplines (e.g., "Technology & Engineering", "Politics & Society", "Personal Interests")
Level 2 (Mid): ~50-80 Themes (e.g., "3D Printing", "British History", "Web Development")
Level 3 (Bot): The 329 clusters I will provide below.

Please return a JSON object where keys are Level 1 names, and values are objects where keys are Level 2 names, and values are lists of Level 3 IDs (the numbers).

Goal: Aggregate small/scattered communities into logical parents.

CLUSTERS:
{groups_text}

JSON FORMAT:
{{
  "Top Category": {{
    "Mid Category": [ID1, ID2, ID3]
  }}
}}
Return ONLY the JSON.
"""
    
    try:
        response = model.generate_content(prompt)
        # Extract JSON from markdown if needed
        json_match = re.search(r'\{.*\}', response.text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(0))
        return json.loads(response.text)
    except Exception as e:
        print(f"Error calling Gemini: {e}")
        return {}

def main():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    print("="*60)
    print(f"BUILDING ONTOLOGY DAG ({timestamp})")
    print("="*60)

    # 1. Load Group Names
    print(f"Loading semantic groups from {NODES_FILE}...")
    group_names = extract_json_from_js(NODES_FILE, "const groupNames")
    print(f"Loaded {len(group_names)} groups.")

    # 2. Call Gemini to cluster
    print("Clustering groups into hierarchy (Batch call)...")
    hierarchy = build_ontology_hierarchy(group_names)
    
    if not hierarchy:
        print("Empty hierarchy returned. Aborting.")
        return

    # 3. Write Output File
    print("\n[WRITING ONTOLOGY TREE]")
    output_fn = f"ontology-tree-{timestamp}.js"
    
    js_content = f"var ontologyTree = {json.dumps(hierarchy, indent=2)};"
    
    with open(os.path.join(OUTPUT_DIR, output_fn), 'w') as f:
        f.write(js_content)
        
    print(f" ✓ {output_fn}")
    print("\nDONE.")

if __name__ == "__main__":
    main()
