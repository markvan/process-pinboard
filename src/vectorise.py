import os
import glob
import time
import json
import hashlib
import lancedb
import trafilatura
import pandas as pd
from sentence_transformers import SentenceTransformer

# --- CONFIGURATION ---
RAW_DATA_DIR = os.path.expanduser("~/Documents/rag_data/sources")
DB_PATH = os.path.expanduser("~/Documents/rag_data/lancedb")
BOOKMARKS_FILE = "data/bookmarks.txt"
BATCH_SIZE = 64                  # Process 64 chunks at a time
MAX_TOKENS = 256                 # Tighter chunks for better search accuracy
OVERLAP = 30                     # Overlap to preserve context
TABLE_NAME = "knowledge_brain"
TEST_LIMIT = None                # Limit to 20 files for testing (Set to None for full run)

# 1. SETUP: Load Resources
print("--- INITIALIZING SYSTEM ---")
print(f"Loading Embedding Model (all-MiniLM-L6-v2)...")
model = SentenceTransformer('all-MiniLM-L6-v2')

print(f"Connecting to LanceDB at {DB_PATH}...")
os.makedirs(DB_PATH, exist_ok=True)
db = lancedb.connect(DB_PATH)

# 2. MAP HASHES TO TAGS
# We re-calculate the hash for every URL in bookmarks.txt so we can 
# match it to the filenames in raw_data/.
print("Building Tag Index from bookmarks file...")
hash_map = {} # Key: MD5_Hash, Value: {'tags': [], 'url': str}

if os.path.exists(BOOKMARKS_FILE):
    with open(BOOKMARKS_FILE, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split(" ")
            if len(parts) > 0:
                url = parts[0]
                tags = parts[1:] if len(parts) > 1 else []
                
                # Generate the ID exactly how the downloader did
                url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
                hash_map[url_hash] = {
                    "tags": tags,
                    "url": url
                }
    print(f"mapped {len(hash_map)} URLs to their hashes.")
else:
    print("WARNING: Bookmarks file not found. Tags will be empty.")

# 3. TOKEN-SAFE CHUNKER
def token_safe_chunker(text, model, max_tokens=MAX_TOKENS, overlap=OVERLAP):
    """
    Splits text using the model's actual tokenizer.
    Guarantees no chunk exceeds the limit (unlike word splitting).
    """
    tokens = model.tokenizer.encode(text, truncation=False, add_special_tokens=False)
    chunks = []
    start_idx = 0
    
    while start_idx < len(tokens):
        # Slice tokens safely
        end_idx = min(start_idx + max_tokens, len(tokens))
        chunk_tokens = tokens[start_idx:end_idx]
        
        # Decode back to text
        chunk_text = model.tokenizer.decode(chunk_tokens, skip_special_tokens=True)
        
        if len(chunk_text.strip()) > 50: # Skip tiny fragments
            chunks.append(chunk_text)
            
        start_idx += (max_tokens - overlap)
        
    return chunks

# 4. BATCH PROCESSOR
def process_batch(batch_data, first_run=False):
    if not batch_data: return
    
    # Vectorize (The heavy lifting)
    texts = [item['text'] for item in batch_data]
    vectors = model.encode(texts, show_progress_bar=False)
    
    # Create DataFrame
    df = pd.DataFrame(batch_data)
    df['vector'] = list(vectors)
    
    # Store
    mode = "overwrite" if first_run else "append"
    try:
        # If table exists, open it; else create it
        if mode == "append" and TABLE_NAME in db.list_tables():
            tbl = db.open_table(TABLE_NAME)
            tbl.add(df)
        else:
            db.create_table(TABLE_NAME, data=df, mode="overwrite")
    except Exception as e:
        print(f"Error saving batch: {e}")

# 5. MAIN LOOP
def main():
    # Find all .html files recursively
    files = glob.glob(os.path.join(RAW_DATA_DIR, "**", "*.html"), recursive=True)
    print(f"Found {len(files)} HTML files to process.")
    
    if TEST_LIMIT:
        print(f"--- TEST MODE: Limiting to top {TEST_LIMIT} files ---")
        files = files[:TEST_LIMIT]
    
    buffer = []
    total_vectors = 0
    files_processed = 0
    start_time = time.time()
    
    # Flag to reset DB on first batch
    is_first_batch = True 

    for file_path in files:
        try:
            # A. Identify File
            filename = os.path.basename(file_path).replace(".html", "")
            meta = hash_map.get(filename, {"tags": [], "url": "Unknown"})
            
            # B. Extract Text
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                html_content = f.read()
            
            # Extract main content, skip navigation/footers
            extract = trafilatura.extract(
                html_content, 
                include_comments=False,
                output_format='json',
                with_metadata=True
            )
            
            if not extract: continue
            
            data = json.loads(extract)
            text = data.get('text')
            title = data.get('title') or "Untitled"
            
            if not text: continue
            
            # C. Chunking
            chunks = token_safe_chunker(text, model)
            
            # D. Buffer
            for chunk in chunks:
                buffer.append({
                    "text": chunk,
                    "title": title,
                    "date": data.get('date'),
                    "source": meta['url'],
                    "tags": meta['tags'],  # <--- HERE ARE YOUR TAGS
                    "file_path": file_path # Good for debugging
                })
                total_vectors += 1
            
            files_processed += 1
            
            # E. Flush Batch
            if len(buffer) >= BATCH_SIZE:
                print(f"Indexing... (Files: {files_processed} | Vectors: {total_vectors})")
                process_batch(buffer, first_run=is_first_batch)
                buffer = []
                is_first_batch = False # Only overwrite once

        except Exception as e:
            print(f"Skipping {file_path}: {e}")

    # Final Flush
    if buffer:
        process_batch(buffer, first_run=is_first_batch)
        
    duration = round(time.time() - start_time)
    print(f"\n--- SUCCESS ---")
    print(f"Indexed {files_processed} files.")
    print(f"Created {total_vectors} queryable vectors.")
    print(f"Time taken: {duration} seconds.")
    print(f"Database ready at: {DB_PATH}")

if __name__ == "__main__":
    main()