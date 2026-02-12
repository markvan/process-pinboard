#!/usr/bin/env python3
"""
Test entity and relationship extraction on a few sample bookmarks.
Run this to verify the pipeline works before doing the full overnight run.
"""

import os
import glob
import json
import trafilatura

# Number of bookmarks to test
TEST_COUNT = 5

RAW_DATA_DIR = os.path.expanduser("~/Documents/rag_data/sources")

print("=" * 60)
print("ENTITY EXTRACTION TEST - Processing", TEST_COUNT, "bookmarks")
print("=" * 60)

# --- STEP 1: Load spaCy ---
print("\n[1/4] Loading spaCy...")
try:
    import spacy
    nlp = spacy.load("en_core_web_sm")
    print("    ✓ spaCy loaded")
except Exception as e:
    print(f"    ✗ spaCy failed: {e}")
    print("    Run: pip install spacy && python -m spacy download en_core_web_sm")
    exit(1)

# --- STEP 2: Load KeyBERT ---
print("\n[2/4] Loading KeyBERT...")
try:
    from keybert import KeyBERT
    kw_model = KeyBERT()
    print("    ✓ KeyBERT loaded")
except Exception as e:
    print(f"    ✗ KeyBERT failed: {e}")
    print("    Run: pip install keybert")
    exit(1)

# --- STEP 3: Load REBEL ---
print("\n[3/4] Loading REBEL model (this may take a minute on first run)...")
try:
    from transformers import pipeline
    import torch
    
    # Check for MPS
    if torch.backends.mps.is_available():
        device = "mps"
        print("    ✓ Using Apple Silicon GPU (MPS)")
    else:
        device = "cpu"
        print("    ⚠ MPS not available, using CPU (slower)")
    
    triplet_extractor = pipeline(
        'text2text-generation',
        model='Babelscape/rebel-large',
        device=device
    )
    print("    ✓ REBEL loaded")
except Exception as e:
    print(f"    ✗ REBEL failed: {e}")
    print("    Run: pip install transformers torch")
    exit(1)

# --- STEP 4: Process sample bookmarks ---
print("\n[4/4] Processing sample bookmarks...")

files = glob.glob(os.path.join(RAW_DATA_DIR, "**", "*.html"), recursive=True)[:TEST_COUNT]

for i, file_path in enumerate(files):
    print(f"\n{'='*60}")
    print(f"BOOKMARK {i+1}/{TEST_COUNT}: {os.path.basename(file_path)[:40]}...")
    print("="*60)
    
    # Extract text
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        html = f.read()
    
    extracted = trafilatura.extract(html, output_format='json', with_metadata=True)
    if not extracted:
        print("    (Could not extract text)")
        continue
    
    data = json.loads(extracted)
    text = data.get('text', '')[:2000]  # Limit text for speed
    title = data.get('title', 'Untitled')
    
    print(f"\nTITLE: {title}")
    print(f"TEXT PREVIEW: {text[:200]}...")
    
    # --- spaCy NER ---
    print("\n📌 ENTITIES (spaCy):")
    doc = nlp(text[:1000])  # Limit for speed
    entities = set()
    for ent in doc.ents:
        if ent.label_ in ['PERSON', 'ORG', 'GPE', 'PRODUCT', 'EVENT', 'WORK_OF_ART']:
            entities.add(f"{ent.text} ({ent.label_})")
    
    for ent in list(entities)[:10]:
        print(f"    • {ent}")
    if not entities:
        print("    (none found)")
    
    # --- KeyBERT keywords ---
    print("\n🔑 KEYWORDS (KeyBERT):")
    try:
        keywords = kw_model.extract_keywords(text[:1000], top_n=5, keyphrase_ngram_range=(1,2))
        for kw, score in keywords:
            print(f"    • {kw} (score: {score:.2f})")
    except:
        print("    (extraction failed)")
    
    # --- REBEL relationships ---
    print("\n🔗 RELATIONSHIPS (REBEL):")
    try:
        # REBEL expects specific format
        result = triplet_extractor(text[:500], max_length=256, num_return_sequences=1)
        output = result[0]['generated_text']
        
        # Parse REBEL output (format: <triplet> subject <subj> relation <obj> object)
        triplets = []
        for part in output.split('<triplet>')[1:]:
            try:
                subj = part.split('<subj>')[0].strip()
                rel = part.split('<subj>')[1].split('<obj>')[0].strip()
                obj = part.split('<obj>')[1].split('<triplet>')[0].strip()
                if subj and rel and obj:
                    triplets.append((subj, rel, obj))
            except:
                pass
        
        for subj, rel, obj in triplets[:5]:
            print(f"    • {subj} --[{rel}]--> {obj}")
        if not triplets:
            print("    (none extracted)")
    except Exception as e:
        print(f"    (extraction failed: {e})")

print("\n" + "="*60)
print("TEST COMPLETE!")
print("="*60)
print("""
WHAT TO CHECK:
1. Do the ENTITIES look like meaningful concepts? (not random words)
2. Do the KEYWORDS capture the topic of each bookmark?
3. Do the RELATIONSHIPS make sense? (subject-relation-object)

If this looks good, you can run the full extraction overnight!
""")
