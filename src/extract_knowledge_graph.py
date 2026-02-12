#!/usr/bin/env python3
"""
Full entity and relationship extraction from all downloaded bookmarks.
Creates new graph-data.js and graph-edges.js files.

Strategy:
1. spaCy NER + KeyBERT for node extraction (all bookmarks)
2. REBEL for semantic relationship labels (news articles)
3. Co-occurrence for fallback edges ("co-occurs x3")

Run overnight: python src/extract_knowledge_graph.py
"""

import os
import glob
import json
import re
import hashlib
from collections import defaultdict, Counter
import trafilatura

# --- CONFIGURATION ---
RAW_DATA_DIR = os.path.expanduser("~/Documents/rag_data/sources")
BOOKMARKS_FILE = "data/bookmarks.txt"
OUTPUT_NODES = "visualization/graph-data-new.js"
OUTPUT_EDGES = "visualization/graph-edges-new.js"

# Sites that work well with REBEL
NEWS_SITES = ['theguardian.com', 'aljazeera.com', 'reuters.com', 'bbc.com', 
              'nytimes.com', 'independent.co.uk', 'theatlantic.com']

MIN_ENTITY_OCCURRENCES = 2  # Entity must appear in 2+ bookmarks
MAX_NODES = 500  # Limit total nodes
MIN_COOCCURRENCE = 2  # Min co-occurrence count for edge

# --- LOAD MODELS ---
print("=" * 60)
print("KNOWLEDGE GRAPH EXTRACTION")
print("=" * 60)

print("\n[1/4] Loading spaCy...")
import spacy
nlp = spacy.load("en_core_web_sm")
print("    ✓ spaCy loaded")

print("\n[2/4] Loading KeyBERT...")
from keybert import KeyBERT
kw_model = KeyBERT()
print("    ✓ KeyBERT loaded")

print("\n[3/4] Loading REBEL with MPS...")
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
import torch

device = 'mps' if torch.backends.mps.is_available() else 'cpu'
print(f"    Using device: {device}")

tokenizer = AutoTokenizer.from_pretrained('Babelscape/rebel-large')
rebel_model = AutoModelForSeq2SeqLM.from_pretrained('Babelscape/rebel-large').to(device)
print("    ✓ REBEL loaded")

# --- HELPER FUNCTIONS ---

def normalize_entity(text):
    """Normalize entity text for consistency."""
    text = text.strip().lower()
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[^\w\s-]', '', text)
    return text

def extract_entities_spacy(text):
    """Extract named entities using spaCy."""
    doc = nlp(text[:5000])  # Limit text length
    entities = []
    for ent in doc.ents:
        if ent.label_ in ['PERSON', 'ORG', 'GPE', 'PRODUCT', 'EVENT', 'WORK_OF_ART', 'LAW', 'NORP']:
            normalized = normalize_entity(ent.text)
            if len(normalized) > 2 and len(normalized) < 50:
                entities.append((normalized, ent.label_))
    return entities

def extract_keywords(text):
    """Extract keywords using KeyBERT."""
    try:
        keywords = kw_model.extract_keywords(
            text[:3000], 
            top_n=10, 
            keyphrase_ngram_range=(1, 2),
            stop_words='english'
        )
        return [(normalize_entity(kw), score) for kw, score in keywords if len(kw) > 2]
    except:
        return []

def extract_rebel_triplets(text):
    """Extract relationship triplets using REBEL."""
    try:
        inputs = tokenizer(text[:800], return_tensors='pt', max_length=512, truncation=True).to(device)
        outputs = rebel_model.generate(**inputs, max_length=256, num_beams=3)
        decoded = tokenizer.decode(outputs[0], skip_special_tokens=False)
        
        triplets = []
        current = decoded.split('<s>')[1] if '<s>' in decoded else decoded
        
        for triplet in current.split('<triplet>'):
            triplet = triplet.strip()
            if not triplet or triplet == '</s>':
                continue
            parts = triplet.replace('<subj>', '|').replace('<obj>', '|').split('|')
            if len(parts) >= 3:
                subj = normalize_entity(parts[0])
                rel = parts[1].strip().replace('_', ' ')
                obj = normalize_entity(parts[2].replace('</s>', ''))
                if subj and rel and obj and len(subj) > 1 and len(obj) > 1:
                    triplets.append((subj, rel, obj))
        return triplets
    except Exception as e:
        return []

def is_news_site(url):
    """Check if URL is from a news site that works well with REBEL."""
    return any(site in url for site in NEWS_SITES)

# --- MAIN EXTRACTION ---

print("\n[4/4] Processing bookmarks...")

# Load URL mappings
url_map = {}
if os.path.exists(BOOKMARKS_FILE):
    with open(BOOKMARKS_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split(' ')
            if parts:
                url = parts[0]
                url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
                url_map[url_hash] = url

# Find all HTML files
files = glob.glob(os.path.join(RAW_DATA_DIR, "**", "*.html"), recursive=True)
print(f"    Found {len(files)} bookmark files")

# Data structures
entity_counts = Counter()  # entity -> count
entity_types = {}  # entity -> type
keyword_counts = Counter()
doc_entities = defaultdict(set)  # doc_id -> set of entities
all_triplets = []  # (subj, rel, obj, source_url)

# Process each file
checkpoint_file = "extraction_checkpoint.json"

for i, file_path in enumerate(files):
    if i % 100 == 0:
        progress = f"Progress: {i}/{len(files)} ({i*100//len(files)}%)"
        print(f"    {progress}")
        # Write progress to file for monitoring
        with open("extraction_progress.txt", "w") as pf:
            pf.write(f"{progress}\nEntities: {len(entity_counts)}\nTriplets: {len(all_triplets)}\n")
    
    # Save checkpoint every 500 files
    if i > 0 and i % 500 == 0:
        with open(checkpoint_file, "w") as cf:
            json.dump({
                "processed": i,
                "entity_counts": dict(entity_counts.most_common(1000)),
                "triplets_count": len(all_triplets)
            }, cf)
        print(f"    💾 Checkpoint saved at {i}")
    
    try:
        # Extract text
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            html = f.read()
        
        extracted = trafilatura.extract(html, output_format='json', with_metadata=True)
        if not extracted:
            continue
        
        data = json.loads(extracted)
        text = data.get('text', '')
        if len(text) < 100:
            continue
        
        # Get URL
        file_hash = os.path.basename(file_path).replace('.html', '')
        url = url_map.get(file_hash, 'unknown')
        
        doc_id = file_hash
        
        # Extract entities (spaCy)
        entities = extract_entities_spacy(text)
        for ent, ent_type in entities:
            entity_counts[ent] += 1
            entity_types[ent] = ent_type
            doc_entities[doc_id].add(ent)
        
        # Extract keywords (KeyBERT)
        keywords = extract_keywords(text)
        for kw, score in keywords:
            keyword_counts[kw] += 1
            doc_entities[doc_id].add(kw)
        
        # Extract relationships (REBEL) - only for news sites
        if is_news_site(url):
            triplets = extract_rebel_triplets(text)
            for subj, rel, obj in triplets:
                all_triplets.append((subj, rel, obj, url))
                entity_counts[subj] += 1
                entity_counts[obj] += 1
    
    except Exception as e:
        continue

print(f"\n    Extraction complete!")
print(f"    - Unique entities: {len(entity_counts)}")
print(f"    - REBEL triplets: {len(all_triplets)}")

# --- BUILD GRAPH ---

print("\n[5/5] Building graph...")

# Select top entities
top_entities = [ent for ent, count in entity_counts.most_common(MAX_NODES) 
                if count >= MIN_ENTITY_OCCURRENCES]
top_entity_set = set(top_entities)

print(f"    Selected {len(top_entities)} nodes")

# Create nodes with groups (cluster by type)
type_to_group = {}
group_counter = 1

nodes = []
for ent in top_entities:
    ent_type = entity_types.get(ent, 'KEYWORD')
    if ent_type not in type_to_group:
        type_to_group[ent_type] = group_counter
        group_counter += 1
    
    nodes.append({
        "id": ent.replace(' ', '_'),
        "label": ent.title(),
        "group": type_to_group[ent_type]
    })

# Create edges
edges = []
edge_counts = Counter()

# 1. REBEL edges (semantic labels)
rebel_edges = set()
for subj, rel, obj, url in all_triplets:
    if subj in top_entity_set and obj in top_entity_set:
        edge_key = (subj.replace(' ', '_'), obj.replace(' ', '_'))
        if edge_key not in rebel_edges:
            edges.append({
                "source": edge_key[0],
                "target": edge_key[1],
                "relation": rel,
                "weight": 1
            })
            rebel_edges.add(edge_key)

print(f"    - REBEL edges: {len(rebel_edges)}")

# 2. Co-occurrence edges (fallback)
for doc_id, doc_ents in doc_entities.items():
    doc_ents_filtered = [e for e in doc_ents if e in top_entity_set]
    for i, e1 in enumerate(doc_ents_filtered):
        for e2 in doc_ents_filtered[i+1:]:
            edge_key = tuple(sorted([e1.replace(' ', '_'), e2.replace(' ', '_')]))
            edge_counts[edge_key] += 1

cooccur_count = 0
for (e1, e2), count in edge_counts.items():
    if count >= MIN_COOCCURRENCE:
        # Skip if REBEL already has this edge
        if (e1, e2) not in rebel_edges and (e2, e1) not in rebel_edges:
            edges.append({
                "source": e1,
                "target": e2,
                "relation": f"co-occurs x{count}",
                "weight": min(count, 10)  # Cap weight at 10
            })
            cooccur_count += 1

print(f"    - Co-occurrence edges: {cooccur_count}")
print(f"    - Total edges: {len(edges)}")

# --- WRITE OUTPUT ---

print("\nWriting output files...")

# Group names
group_names = {v: k for k, v in type_to_group.items()}

# Write nodes
with open(OUTPUT_NODES, 'w', encoding='utf-8') as f:
    f.write("// Auto-generated by extract_knowledge_graph.py\n")
    f.write("const graphData = {\n")
    f.write('  "nodes": ')
    json.dump(nodes, f, indent=4)
    f.write('\n};\n\n')
    f.write("const groupNames = ")
    json.dump(group_names, f, indent=2)
    f.write(";\n")

# Write edges
with open(OUTPUT_EDGES, 'w', encoding='utf-8') as f:
    f.write("// Auto-generated by extract_knowledge_graph.py\n")
    f.write("graphData.edges = ")
    json.dump(edges, f, indent=2)
    f.write(";\n")

print(f"\n✓ Done!")
print(f"  Output: {OUTPUT_NODES}")
print(f"  Output: {OUTPUT_EDGES}")
print(f"\nTo use: rename *-new.js files to replace originals, then refresh browser")
