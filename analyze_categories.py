import json
import re
import os
import glob
from collections import Counter, defaultdict

INPUT_DIR = 'extraction_output_refined'
TOP_N = 500
BLACKLIST = {'login', 'sign up', 'privacy policy', 'cookies', 'terms of service', 'head tag', 'article', 'author', 'official website', 'google tag manager', 'nav', 'header', 'footer', 'sidebar', 'menu', 'search', 'newsletter', 'copyright', 'subscription', 'my account', 'payment details', 'update payment details'}

def normalize(name):
    if not name: return ""
    name = re.sub(r'^\*+|\*+$', '', name.strip())
    name = name.strip(':. \t\n\r').lower()
    if name in BLACKLIST: return ""
    if name.startswith('the '): name = name[4:]
    return re.sub(r'[^\w\s]', '', name).strip()

def analyze():
    all_data = []
    for cf in glob.glob(os.path.join(INPUT_DIR, 'chunk_*_raw.json')):
        with open(cf, 'r') as f:
            all_data.extend(json.load(f))

    entity_counts = Counter()
    node_to_categories = defaultdict(set)
    
    for doc in all_data:
        try:
            ext_raw = doc['extraction']
            # Remove possible code fences
            json_text = ext_raw.replace('```json', '').replace('```', '').strip()
            ext = json.loads(json_text)
            entities = ext.get('KEY ENTITIES', ext.get('KEY_ENTITIES', {}))
            
            # Categories are often headers like * **Category Name**
            current_cat = 'General'
            lines = ext_raw.splitlines()
            for line in lines:
                c_match = re.search(r'^\*\s+\*\*([^\:]+)\*\*$', line)
                if c_match:
                    current_cat = c_match.group(1).strip()
                
                # Check for Entity: Quote format
                clean_line = re.sub(r'^[\*\-\d\.]+\s+', '', line)
                if ':' in clean_line:
                    name_raw = clean_line.split(':', 1)[0]
                    name_raw = re.sub(r'\*\*', '', name_raw)
                    name = normalize(name_raw)
                    if len(name) > 2:
                        entity_counts[name] += 1
                        node_to_categories[name].add(current_cat)
        except:
            continue

    # Get In-Graph vs Out-of-Graph
    top_500_list = entity_counts.most_common(TOP_N)
    top_500_names = set(e for e, c in top_500_list)

    # Load UI data for group -> taxonomy mapping
    # We'll use the latest generated file as a reference for group name mapping
    latest_graph = sorted(glob.glob('visualization/graph-data-gemini-consolidated-*.js'))[-1]
    with open(latest_graph, 'r') as f:
        js = f.read()
        g_json = re.search(r'const groupNames = (\{.*\});', js, re.DOTALL).group(1)
        group_to_comm = json.loads(g_json)
        comm_to_group = {v.lower(): int(k) for k, v in group_to_comm.items()}

    latest_tree = sorted(glob.glob('visualization/ontology-tree-*.js'))[-1]
    with open(latest_tree, 'r') as f:
        js_tree = f.read()
        tree_json = re.search(r'var ontologyTree = (\{.*\});', js_tree, re.DOTALL).group(1)
        tree = json.loads(tree_json)

    group_to_hier = {}
    for disc, themes in tree.items():
        for theme, groups in themes.items():
            for g in groups:
                group_to_hier[g] = (disc, theme)

    # Calculate stats
    stats = defaultdict(lambda: {'in': 0, 'out': 0})
    multi_cat_nodes = []

    for name, cats in node_to_categories.items():
        if len(cats) > 1:
            multi_cat_nodes.append((name, list(cats)))
        
        # For simplicity, assign to the most frequent category found for this node (or just first)
        # In our current pipeline, nodes are single-membership in the graph.
        primary_cat = list(cats)[0].lower()
        group_id = comm_to_group.get(primary_cat)
        hier = group_to_hier.get(group_id)
        
        if hier:
            key = hier # (disc, theme)
            if name in top_500_names:
                stats[key]['in'] += 1
            else:
                stats[key]['out'] += 1

    # Output results
    print(f"Total Unique Nodes Analyzed: {len(entity_counts)}")
    print(f"Nodes in multiple categories: {len(multi_cat_nodes)}")
    print("\n| Discipline | Theme | In Graph | Out of Graph | Total |")
    print("| :--- | :--- | :---: | :---: | :---: |")
    
    # Sort by Discipline then Theme
    sorted_keys = sorted(stats.keys())
    for key in sorted_keys:
        disc, theme = key
        s = stats[key]
        print(f"| {disc} | {theme} | {s['in']} | {s['out']} | {s['in'] + s['out']} |")

    if multi_cat_nodes:
        print("\n### Examples of Nodes in Multiple Categories")
        for name, cats in multi_cat_nodes[:5]:
            print(f"*   **{name}**: {', '.join(cats)}")

if __name__ == "__main__":
    analyze()
