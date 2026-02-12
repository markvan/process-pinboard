#!/usr/bin/env python3
import os
import json
import re
import networkx as nx
import community as community_louvain
import google.generativeai as genai
from datetime import datetime
from dotenv import load_dotenv
from collections import defaultdict

# --- CONFIGURATION ---
INPUT_DIR = "visualization"
OUTPUT_DIR = "visualization"
CONSOLIDATED_TS = "20260122_202515" # Reference timestamp

# Files to read
NODES_FILE = f"graph-data-gemini-consolidated-{CONSOLIDATED_TS}.js"
EDGES_FILE = f"graph-edges-gemini-consolidated-{CONSOLIDATED_TS}.js"
BM_FILE = f"graph-bookmarks-gemini-consolidated-{CONSOLIDATED_TS}.js"

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

def extract_json_from_js(filepath, var_name):
    """Extract JSON object assigned to a specific variable from a .js file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find the assignment for the specific variable name
    # We look for 'var_name = ' and then everything up to the first ';' followed by a newline or EOF
    pattern = rf"{re.escape(var_name)}\s*=\s*(.*?);\s*(?:const|var|let|$)"
    match = re.search(pattern, content, re.DOTALL)
    
    if match:
        json_str = match.group(1).strip()
        return json.loads(json_str)
    
    # Fallback if the semicolon check is too strict
    pattern = rf"{re.escape(var_name)}\s*=\s*(.*)"
    match = re.search(pattern, content, re.DOTALL)
    if match:
        # Take the content and split by the next variable declaration
        json_str = match.group(1).split('const ')[0].split('var ')[0].split('let ')[0].strip()
        if json_str.endswith(';'): json_str = json_str[:-1]
        return json.loads(json_str)
    
    raise ValueError(f"Could not extract {var_name} from {filepath}")

def get_community_name(nodes):
    """Ask Gemini for a pithy name for a list of nodes."""
    model = genai.GenerativeModel('gemini-2.0-flash')
    
    node_labels = [n['label'] for n in nodes[:15]]
    prompt = (
        f"I have a group of related entities from a personal knowledge graph: {', '.join(node_labels)}.\n\n"
        "Give this group a pithy, descriptive 2-3 word name that captures their shared theme.\n"
        "Return ONLY the name, no preamble or explanation."
    )
    
    try:
        response = model.generate_content(prompt)
        return response.text.strip().replace('"', '').replace('*', '')
    except Exception as e:
        print(f"Error calling Gemini: {e}")
        return "Uncategorized Community"

def main():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    print("="*60)
    print(f"HYBRID SEMANTIC CATEGORIZATION ({timestamp})")
    print("="*60)

    # 1. Load Data
    print("Loading data...")
    nodes_raw = extract_json_from_js(os.path.join(INPUT_DIR, NODES_FILE), "const graphData")
    # graph-data-gemini-consolidated-20260122_202515.js contains {'nodes': [...]}
    nodes_list = nodes_raw.get('nodes', [])
    
    edges_list = extract_json_from_js(os.path.join(INPUT_DIR, EDGES_FILE), "graphData.edges")
    # graph-edges-gemini-consolidated-20260122_202515.js contains [...]
    
    bookmark_data = extract_json_from_js(os.path.join(INPUT_DIR, BM_FILE), "const bookmarkData")

    # 2. Build NetworkX Graph
    print("Building graph...")
    G = nx.Graph()
    for edge in edges_list:
        G.add_edge(edge['source'], edge['target'], weight=edge.get('weight', 1))

    # Add missing nodes that might have no edges but exist
    for node in nodes_list:
        if not G.has_node(node['id']):
            G.add_node(node['id'])

    # 3. Community Detection (Louvain)
    print("Running community detection...")
    partition = community_louvain.best_partition(G)
    
    # Group nodes by community
    communities = defaultdict(list)
    for node_id, community_id in partition.items():
        # Find node object
        node_obj = next((n for n in nodes_list if n['id'] == node_id), None)
        if node_obj:
            communities[community_id].append(node_obj)

    print(f"Detected {len(communities)} communities.")

    # 4. Label Communities via Gemini
    print("Labeling communities...")
    group_names = {}
    updated_nodes = []
    
    # Sort communities by size to process larger ones first
    sorted_comm_ids = sorted(communities.keys(), key=lambda i: len(communities[i]), reverse=True)
    
    for i, comm_id in enumerate(sorted_comm_ids):
        comm_nodes = communities[comm_id]
        # Sort nodes within community by val (importance)
        comm_nodes = sorted(comm_nodes, key=lambda n: n.get('val', 0), reverse=True)
        
        print(f" - Community {i+1} ({len(comm_nodes)} nodes): Labeling...", end=" ", flush=True)
        label = get_community_name(comm_nodes)
        print(f"DONE -> '{label}'")
        
        group_id = i + 1
        group_names[group_id] = label
        
        # Update nodes in this community
        for node in comm_nodes:
            node['group'] = group_id
            node['category'] = label
            updated_nodes.append(node)

    # 5. Write Output Files
    print("\n[WRITING UPDATED FILES]")
    nodes_fn = f"graph-data-semantic-{timestamp}.js"
    edges_fn = f"graph-edges-semantic-{timestamp}.js"
    bm_fn = f"graph-bookmarks-semantic-{timestamp}.js"

    # JS Nodes
    js_nodes = f"const graphData = {json.dumps({'nodes': updated_nodes}, indent=2)};\n"
    js_nodes += f"const groupNames = {json.dumps(group_names, indent=2)};"
    with open(os.path.join(OUTPUT_DIR, nodes_fn), 'w') as f:
        f.write(js_nodes)

    # JS Edges
    js_edges = f"graphData.edges = {json.dumps(edges_list, indent=2)};"
    with open(os.path.join(OUTPUT_DIR, edges_fn), 'w') as f:
        f.write(js_edges)

    # JS Bookmarks
    js_bookmarks = f"const bookmarkData = {json.dumps(bookmark_data, indent=2)};"
    with open(os.path.join(OUTPUT_DIR, bm_fn), 'w') as f:
        f.write(js_bookmarks)

    print(f" ✓ {nodes_fn}")
    print(f" ✓ {edges_fn}")
    print(f" ✓ {bm_fn}")
    print("\nDONE.")

if __name__ == "__main__":
    main()
