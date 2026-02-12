import os
import json
import glob
import re
import sys
from datetime import datetime
from collections import Counter, defaultdict

# --- CONFIGURATION ---
INPUT_DIR = "extraction_full_refined"
OUTPUT_DIR = "visualization"
TOP_N_NODES = 2000  # Increased for better resolution with 3k+ bookmarks
MAX_BOOKMARKS_PER_NODE = 10

# --- BLACKLIST ---
# Generic entities that clutter the graph without adding specific semantic value
BLACKLIST = {
    "login", "sign up", "privacy policy", "cookies", "terms of service",
    "head tag", "article", "author",
    "official website", "google tag manager",
    "nav", "header", "footer", "sidebar", "menu", "search", "newsletter", "copyright",
    "subscription", "my account", "payment details", "update payment details"
}

# --- NORMALIZATION HELPERS ---
def normalize_entity(name):
    """Normalize entity names (lower case, remove punctuation, simple merge)."""
    if not name:
        return "", ""
    # Remove markdown bolding if present (* or **)
    name = re.sub(r'^\*+|\*+$', '', name.strip())
    # Strip leading/trailing punctuation commonly found in extraction
    name = name.strip(':. \t\n\r')
    
    clean_name = name.lower()
    
    # Mapping
    MAP = {
        "britain": "uk",
        "united kingdom": "uk",
        "unitedkingdom": "uk"
    }
    if clean_name in MAP:
        clean_name = MAP[clean_name]
    
    # Check blacklist
    if clean_name in BLACKLIST:
        return "", ""
        
    # Remove "the " prefix
    if clean_name.startswith("the "):
        clean_name = clean_name[4:]
    # Remove common punctuation/chars
    clean_name = re.sub(r'[^\w\s]', '', clean_name)
    return clean_name.strip(), name.strip() # Return norm and original

def clean_quote(quote):
    """Clean up quotes from markdown and artifacts."""
    if not quote: return ""
    # Remove markdown bold/italic
    quote = re.sub(r'\*\*|\*', '', quote)
    # Remove escaped quotes
    quote = quote.replace('\\"', '"').replace("\\'", "'")
    return quote.strip()

def get_display_label(variants):
    """Choose the best display label from variants (e.g. most frequent capitalized)."""
    if not variants: return "Unknown"
    return max(variants, key=len)

def main():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    print("="*60)
    print(f"CONSOLIDATING GEMINI OUTPUT ({timestamp})")
    print("="*60)
    
    # 1. Load chunks
    pattern = sys.argv[1] if len(sys.argv) > 1 else "chunk_*_raw.json"
    all_data = []
    chunk_files = glob.glob(os.path.join(INPUT_DIR, pattern))
    print(f"Loading {len(chunk_files)} chunk files matching '{pattern}'...")
    if not chunk_files:
        print("No chunk files found in extraction_output/")
        return
        
    for cf in chunk_files:
        with open(cf, 'r', encoding='utf-8') as f:
            all_data.extend(json.load(f))
            
    print(f"Total documents processed: {len(all_data)}")
    
    # 2. Extract and count entities
    raw_entity_count = 0
    raw_triplet_count = 0
    
    entity_counts = Counter()
    entity_variants = defaultdict(set)
    entity_bookmarks = defaultdict(list)
    node_categories = {}
    node_to_all_categories = defaultdict(set)
    category_counts = Counter()
    relationships = []
    
    # Category tracking
    node_categories = {} # norm_name -> category
    category_counts = Counter()
    
    print("Parsing extractions...")
    for doc in all_data:
        raw_extract = doc.get('extraction', '').strip()
        url = doc.get('url')
        title = doc.get('title')
        
        # --- JSON PARSING (NEW) ---
        if "```json" in raw_extract:
            # Strip markdown fences
            json_str = re.search(r'```json\s*(.*?)\s*```', raw_extract, re.DOTALL)
            if json_str:
                try:
                    data = json.loads(json_str.group(1))
                    
                    # Themes
                    themes_raw = data.get('THEMES', {})
                    doc_themes = []
                    if isinstance(themes_raw, dict):
                        doc_themes.extend([k.strip() for k in themes_raw.keys() if k.strip()])
                    elif isinstance(themes_raw, list):
                        for t in themes_raw:
                            if isinstance(t, dict): 
                                doc_themes.extend([k.strip() for k in t.keys() if k.strip()])
                            elif str(t).strip(): 
                                doc_themes.append(str(t).strip())
                    
                    if not doc_themes: doc_themes = ["General"]
                    
                    # Track ALL themes globally
                    for t in doc_themes:
                        category_counts[t] += 1

                    # Entities
                    entities = data.get('KEY ENTITIES', data.get('KEY_ENTITIES', {}))
                    if isinstance(entities, dict):
                        for name, quote in entities.items():
                            raw_entity_count += 1
                            norm_name, original_name = normalize_entity(name)
                            if norm_name:
                                entity_counts[norm_name] += 1
                                entity_variants[norm_name].add(original_name)
                                
                                # Assign to Doc Themes
                                if norm_name not in node_categories:
                                    node_categories[norm_name] = doc_themes[0]
                                    category_counts[doc_themes[0]] += 1
                                
                                for t in doc_themes:
                                    node_to_all_categories[norm_name].add(t)

                                if quote:
                                    entity_bookmarks[norm_name].append({
                                        'url': url,
                                        'title': title,
                                        'quote': clean_quote(quote)
                                    })
                                    
                    # Relationships
                    rels = data.get('RELATIONSHIPS', [])
                    if isinstance(rels, list):
                        for r_str in rels:
                            if isinstance(r_str, str) and '->' in r_str:
                                raw_triplet_count += 1
                                parts = [p.strip() for p in r_str.split('->')]
                                if len(parts) == 3:
                                    sub, rel, obj = parts
                                    sub_n, _ = normalize_entity(sub)
                                    obj_n, _ = normalize_entity(obj)
                                    if sub_n and obj_n:
                                        relationships.append((sub_n, rel, obj_n))
                    elif isinstance(rels, dict):
                        for sub, target_or_rel in rels.items():
                            # Handle "Sub" -> "Obj" or "Sub" -> "Rel" -> "Obj" strings as keys or values
                            if "->" in sub:
                                parts = [p.strip() for p in sub.split('->')]
                                if len(parts) == 3:
                                    raw_triplet_count += 1
                                    s, r, o = parts
                                    sn, _ = normalize_entity(s)
                                    on, _ = normalize_entity(o)
                                    if sn and on: relationships.append((sn, r, on))
                
                    continue # Skip regex parsing for this doc
                except:
                    pass

        # 1. Parse JSON if possible (Structured)
        # 2. Else Parse Markdown (Unstructured)
        text = raw_extract

        # Pre-extract sections for the whole document to link them
        e_section_raw = ""
        t_section_raw = ""
        
        e_match = re.search(r'1\.\s*\*\*?KEY ENTITIES\*\*?(.*?)(?:2\.\s*\*\*?RELATIONSHIPS|3\.\s*\*\*?THEMES|$)', text, re.DOTALL | re.IGNORECASE)
        if e_match: e_section_raw = e_match.group(1)
        
        t_match = re.search(r'3\.\s*\*\*?THEMES\*\*?(.*)', text, re.DOTALL | re.IGNORECASE)
        if t_match: t_section_raw = t_match.group(1)

        # Extract Themes for this document
        doc_themes = []
        if t_section_raw:
            for line in t_section_raw.strip().split('\n'):
                line = line.strip()
                if not line: continue
                # Themes are usually * Theme Name: Description or * **Theme Name**: Description
                theme_match = re.search(r'^\*?\s*(\*\*?([^\*:]+)\*\*?):?', line)
                if theme_match:
                    theme_name = theme_match.group(2).strip()
                    if theme_name:
                        doc_themes.append(theme_name)
        
        if not doc_themes: doc_themes = ["General"]
        
        # Track ALL themes globally
        for t in doc_themes:
            category_counts[t] += 1

        if e_section_raw:
            lines = e_section_raw.strip().split('\n')
            current_category = doc_themes[0] # Use the first theme as default
            
            for line in lines:
                line = line.strip()
                if not line: continue
                
                # Check for category header
                cat_match = re.match(r'^\*\s+\*\*([^\:]+)\*\*$', line)
                if cat_match:
                    current_category = cat_match.group(1).strip()
                    continue
                
                # Check for Entity: Quote
                clean_line = re.sub(r'^[\*\-\d\.]+\s+', '', line)
                parts = clean_line.split(':', 1)
                if len(parts) >= 2:
                    raw_entity_count += 1
                    raw_name = parts[0].strip()
                    raw_name = re.sub(r'\*\*', '', raw_name)
                    
                    quote = parts[1].strip().strip('"\'')
                    norm_name, original_name = normalize_entity(raw_name)
                    
                    if len(norm_name) > 2:
                        entity_counts[norm_name] += 1
                        entity_variants[norm_name].add(original_name)
                        
                        if norm_name not in node_categories:
                            node_categories[norm_name] = current_category
                            # (category_counts already incremented for all themes above)
                        
                        for t in doc_themes:
                            node_to_all_categories[norm_name].add(t)

                        if quote:
                            entity_bookmarks[norm_name].append({
                                'url': url,
                                'title': title,
                                'quote': clean_quote(quote)
                            })

        # --- PARSE RELATIONSHIPS ---
        r_section_match = re.search(r'2\.\s*\*\*?RELATIONSHIPS\*\*?(.*?)(?:3\.\s*\*\*?THEMES|$)', text, re.DOTALL | re.IGNORECASE)
        if r_section_match:
            r_text = r_section_match.group(1)
            lines = r_text.strip().split('\n')
            for line in lines:
                if '->' in line:
                    raw_triplet_count += 1
                    parts = [p.strip() for p in line.split('->')]
                    if len(parts) == 3:
                        sub, rel, obj = parts
                        sub_n, _ = normalize_entity(sub)
                        obj_n, _ = normalize_entity(obj)
                        if len(sub_n) > 2 and len(obj_n) > 2:
                            relationships.append((sub_n, rel, obj_n))

    # 3. Filter Top Nodes
    print(f"\n[METRICS]")
    print(f" - Raw entities found: {raw_entity_count}")
    print(f" - Unique entities after normalization: {len(entity_counts)}")
    
    top_entities = entity_counts.most_common(TOP_N_NODES)
    valid_nodes = set(name for name, count in top_entities)
    print(f" - Kept top {len(valid_nodes)} nodes (Filter: TOP_N={TOP_N_NODES})")
    
    # Map ALL discovered categories to Group IDs (not just for Top 500)
    sorted_cats = [c for c, _ in category_counts.most_common()]
    cat_to_group = {cat: i+1 for i, cat in enumerate(sorted_cats)}

    nodes = []
    for norm_name, count in top_entities:
        label = get_display_label(entity_variants[norm_name])
        
        # Pick most common category for this node
        all_node_cats = [c for c in node_to_all_categories.get(norm_name, []) if c and c.strip()]
        if all_node_cats:
            cat = Counter(all_node_cats).most_common(1)[0][0]
        else:
            cat = node_categories.get(norm_name, "General")
            
        if not cat or not cat.strip():
            cat = "General"
            
        group_id = cat_to_group.get(cat, 1)
        
        nodes.append({
            "id": norm_name,
            "label": label,
            "val": count, 
            "group": group_id,
            "category": cat
        })

    # 5. Build Edges (Aggregated)
    edge_counts = Counter()
    rel_type_counts = Counter()
    
    for sub, rel, obj in relationships:
        if sub in valid_nodes and obj in valid_nodes and sub != obj:
            edge_key = (sub, rel, obj)
            edge_counts[edge_key] += 1
            rel_type_counts[rel.upper().strip()] += 1
    
    edges = []
    for (source, rel, target), count in edge_counts.items():
        edges.append({
            "source": source,
            "target": target,
            "label": rel if count < 1 else f"{rel} (x{count})",
            "weight": count
        })
            
    print(f" - Raw triplets found: {raw_triplet_count}")
    print(f" - Filtered/Consolidated triplets: {len(edges)}")
    print(f" - Distinct relationship types: {len(rel_type_counts)}")
    print("\n[TOP RELATIONSHIP TYPES]")
    for rel, count in rel_type_counts.most_common(10):
        print(f" - {rel}: {count}")

    # 6. Build Bookmarks Mapping
    bookmark_data = {}
    for norm_name in valid_nodes:
        related = entity_bookmarks.get(norm_name, [])
        unique_related = {}
        for b in related:
            unique_related[b['url']] = b
            
        bookmark_data[norm_name] = {
            "bookmarks": list(unique_related.values())[:MAX_BOOKMARKS_PER_NODE]
        }

    # 7. Write Output Files
    print("\n[WRITING FILES]")
    
    # Filenames
    nodes_fn = f"graph-data-gemini-consolidated-{timestamp}.js"
    edges_fn = f"graph-edges-gemini-consolidated-{timestamp}.js"
    bm_fn = f"graph-bookmarks-gemini-consolidated-{timestamp}.js"
    
    # Nodes
    js_nodes = f"const graphData = {json.dumps({'nodes': nodes}, indent=2)};\n"
    # Filter groupNames to only those present in the Top 500 nodes
    active_groups = {n["group"] for n in nodes}
    group_names = {v: k for k, v in cat_to_group.items() if v in active_groups}
    if not group_names: group_names = {1: "General"}
    js_nodes += f"const groupNames = {json.dumps(group_names, indent=2)};"
    
    with open(os.path.join(OUTPUT_DIR, nodes_fn), 'w') as f:
        f.write(js_nodes)
        
    # Edges
    js_edges = f"graphData.edges = {json.dumps(edges, indent=2)};"
    with open(os.path.join(OUTPUT_DIR, edges_fn), 'w') as f:
        f.write(js_edges)
        
    # Bookmarks
    js_bookmarks = f"const bookmarkData = {json.dumps(bookmark_data, indent=2)};"
    with open(os.path.join(OUTPUT_DIR, bm_fn), 'w') as f:
        f.write(js_bookmarks)

    # DEBUG: Write all entities with categories
    all_entities_analysis = []
    for norm_name, count in entity_counts.items():
        all_entities_analysis.append({
            "id": norm_name,
            "count": count,
            "categories": list(node_to_all_categories.get(norm_name, ["General"]))
        })
    with open("full_entity_analysis.json", "w") as f:
        json.dump(all_entities_analysis, f, indent=2)
        
    print(f" ✓ {nodes_fn}")
    print(f" ✓ {edges_fn}")
    print(f" ✓ {bm_fn}")
    print("\nDONE.")

if __name__ == "__main__":
    main()
