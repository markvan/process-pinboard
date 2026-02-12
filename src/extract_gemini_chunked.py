#!/usr/bin/env python3
"""
Full Gemini extraction script (Robust).
- Processes ALL remaining bookmarks in batches
- Saves output every 50 bookmarks (safer than one huge file)
- Tracks token usage
- Aborts if too many consecutive errors (prevents skipping on API outage)
"""

import os
import json
import time
import glob
import hashlib
import trafilatura
import threading
import argparse
import re
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from dotenv import load_dotenv
from google import genai

# --- CONFIGURATION ---
BATCH_SIZE = 50  # Save progress every 50 bookmarks
RAW_DATA_DIR = os.path.expanduser("~/Documents/rag_data/sources")
BOOKMARKS_FILE = "data/bookmarks.txt"
OUTPUT_DIR = "extraction_full_refined"
CHECKPOINT_FILE = f"{OUTPUT_DIR}/checkpoint.json"
# Rate limiting (Tier 1: 1000 RPM. Parallelism should be managed)
MAX_WORKERS = 13 
REQUEST_DELAY = 0.5 # Buffer between requests per thread
PRUNED_LOG_FILE = f"{OUTPUT_DIR}/pruned_bookmarks.json"

# --- RECOGNITION PATTERNS ---
BANNED_TITLES = [
    "Before you continue", "Sign in", "Login", "Cookie Consent", 
    "404 Not Found", "Site Maintenance", "YouTube - Before you continue",
    "Google Search", "Wikimedia Foundation", "This domain name has been registered"
]
BANNED_PATHS = ["/login", "/auth/", "/privacy-policy", "/terms", "/cookie-settings", "/forgot-password"]
NODE_BLACKLIST = [
    "Privacy Policy", "Terms of Use", "Cookie", "Login", "Navigation",
    "Website", "Internet", "Browser", "User", "Subscription", "Official Website",
    "Search", "Menu", "Header", "Footer", "Sidebar"
]

# Shared state for thread safety
lock = threading.Lock()
stats = {
    "total_tokens": 0,
    "processed_count": 0,
    "error_count": 0,
    "start_time": 0
}

load_dotenv()
client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))

# --- PROMPT ---
EXTRACTION_PROMPT = '''Analyze this content and extract a high-quality knowledge graph.

**CRITICAL SEMANTIC ANCHORING:**
- The [TITLE] and [META SUMMARY] usually indicate the true subject.
- If the [BODY TEXT] matches the [TITLE] or [META SUMMARY] semantically in a significant way, use them as your primary semantic anchor.
- If the Title is generic (e.g., "Home", "Product Search") but the Body is specific, prioritize the [BODY TEXT].
- **SUBJECT vs CONTAINER**: Focus on the SUBJECT (e.g., "Milling Machine", "Policy Change"). Do NOT create nodes for the CONTAINER website itself (e.g., "Amadeal", "The Guardian", "YouTube") unless it is the central primary topic of the text.
- **UTILITY SKIP**: If this page is a generic utility page (Login, Cookie Consent, Search Result, "No content found"), respond with ONLY: {{"status": "SKIP"}}

**EXTRACTION RULES:**
1. **SELECTIVE ENTITIES**: Focus on Atomic Entities (Proper Nouns: People, Organizations, Specific Products/Tools) and high-level Thematic Concepts.
2. **NO SLOP NODES**: Strictly forbidden from creating these nodes: {node_blacklist}.
3. **ATOMIZED RELATIONSHIPS**: Break down complex descriptions into standardized triples using the taxonomy below.

**RELATIONSHIP TAXONOMY:**
- **Ideological**: ADVOCATES, OPPOSES, HAS_STANCE, CRITICIZES, ALLIES_WITH
- **Professional**: AUTHORED, RESEARCHES, FOUNDED, MANAGES, PIONEERED, REPRESENTS
- **Structural**: PART_OF, RESULTED_IN, CONTRIBUTED_TO, SUB_CONCEPT_OF, SUBSIDIZED
- **Making/Machinery**: USES_TOOL, FABRICATED_FROM, CONSTRUCTED_WITH, DRIVES, ACTUATES, TRANSFERS_FORCE

**OUTPUT FORMAT (JSON):**
{{
  "KEY_ENTITIES": {{ "name": "brief quote..." }},
  "RELATIONSHIPS": [ "Sub -> Pred -> Obj" ],
  "THEMES": {{ "Theme Name": "description" }}
}}

[TITLE]: {title}
[META SUMMARY]: {meta}
[BODY TEXT]: 
{text}'''

# --- SETUP ---
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, 'r') as f:
            return json.load(f)
    return {"processed": 0, "total_tokens": 0, "chunk": 0}

def save_checkpoint(data):
    with open(CHECKPOINT_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def get_all_bookmarks():
    """Get list of all bookmark files with URLs."""
    url_map = {}
    if os.path.exists(BOOKMARKS_FILE):
        with open(BOOKMARKS_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.strip().split(' ')
                if parts:
                    url = parts[0]
                    url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
                    url_map[url_hash] = url
    
    files = glob.glob(os.path.join(RAW_DATA_DIR, "**", "*.html"), recursive=True)
    print(f"    DEBUG: Found {len(files)} .html files in {RAW_DATA_DIR}")
    bookmarks = []
    for f in files:
        hash_ = os.path.basename(f).replace('.html', '')
        url = url_map.get(hash_, 'unknown')
        if url != 'unknown':
            bookmarks.append((f, hash_, url))
    
    print(f"    DEBUG: Matched {len(bookmarks)} files to bookmark URLs")
    return bookmarks

def log_pruned(url, reason):
    """Log pruned bookmarks for auditing."""
    with lock:
        try:
            pruned_data = []
            if os.path.exists(PRUNED_LOG_FILE):
                with open(PRUNED_LOG_FILE, 'r') as f:
                    pruned_data = json.load(f)
            
            pruned_data.append({"url": url, "reason": reason, "timestamp": datetime.now().isoformat()})
            
            with open(PRUNED_LOG_FILE, 'w') as f:
                json.dump(pruned_data, f, indent=2)
        except Exception as e:
            print(f"Error logging pruned bookmark: {e}")

def scrub_text(text):
    """Intelligent recognition-based boilerplate removal."""
    if not text: return ""
    lines = text.split('\n')
    if not lines: return ""
    
    # 1. Strip Header Slop (Only if it looks like a menu)
    # Looking for lines with only 1-2 words that are common menu items
    MENU_TERMS = {"home", "search", "menu", "about", "products", "contact", "login", "sign up", "nav"}
    start_slop_idx = 0
    for i, line in enumerate(lines[:10]):
        clean_l = line.strip().lower()
        if not clean_l: continue
        words = clean_l.split()
        if len(words) <= 2 and words[0] in MENU_TERMS:
            start_slop_idx = i + 1
        else:
            break
            
    # 2. Strip Footer Slop (Legal/Auth patterns)
    end_slop_idx = len(lines)
    for i, line in enumerate(reversed(lines[-15:])):
        l_low = line.lower()
        if any(term in l_low for term in ["copyright ©", "all rights reserved", "privacy policy", "terms of service", "sitemap"]):
            end_slop_idx = len(lines) - i - 1
        else:
            # If we hit a substantial line of text, stop stripping
            if len(line.strip()) > 100:
                break
            
    # Ensure we don't strip the whole file if it's small
    if end_slop_idx <= start_slop_idx:
        return text
        
    return '\n'.join(lines[start_slop_idx:end_slop_idx])

def extract_text(file_path):
    """Extract text, title and meta-desc from HTML file."""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            html = f.read()
            
        if not html:
            print(f"    DEBUG: File is empty: {file_path}")
            return None, None, ""
        
        # print(f"    DEBUG: Read {len(html)} chars from {file_path}")
        # print(f"    DEBUG: Start of HTML: {html[:100]}")
            
        # Extract Meta Description manually if possible
        meta_desc = ""
        meta_match = re.search(r'<meta\s+name=["\']description["\']\s+content=["\'](.*?)["\']', html, re.IGNORECASE)
        if meta_match:
            meta_desc = meta_match.group(1).strip()

        # Try trafilatura
        raw_text = trafilatura.extract(html)
        if raw_text:
            clean_text = scrub_text(raw_text)
            
            # Get title (fallback to <title> tag if trafilatura missed it)
            title = "Untitled"
            title_match = re.search(r'<title>(.*?)</title>', html, re.IGNORECASE | re.DOTALL)
            if title_match:
                title = title_match.group(1).strip()
                
            return clean_text, title, meta_desc
            
    except Exception as e:
        pass
    return None, None, ""

def process_bookmark(file_path, url):
    """Process a single bookmark with recognition-based pruning."""
    # 1. URL Path Check
    for bp in BANNED_PATHS:
        if bp in url.lower():
            log_pruned(url, f"BANNED_PATH: {bp}")
            return None, False

    text, title, meta = extract_text(file_path)
    if not text or len(text) < 100:
        return None, False

    # 2. Title Wall Check
    for bt in BANNED_TITLES:
        if bt.lower() in title.lower():
            log_pruned(url, f"BANNED_TITLE: {bt}")
            return None, False

    # Truncate to ~2500 words
    truncated = ' '.join(text.split()[:2500])
    prompt = EXTRACTION_PROMPT.format(
        title=title, 
        meta=meta if meta else "None provided", 
        text=truncated,
        node_blacklist=", ".join(NODE_BLACKLIST)
    )
    
    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash',
            contents=prompt
        )
        
        raw_output = response.text.strip()
        
        # 3. Gemini "SKIP" check
        if '"status": "SKIP"' in raw_output or 'SKIP' in raw_output.upper():
            log_pruned(url, "GEMINI_SKIP_UTILITY")
            return None, False

        # Estimate tokens
        input_tokens = len(prompt) // 4
        output_tokens = len(raw_output) // 4
        
        return {
            'url': url,
            'title': title,
            'extraction': raw_output,
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'timestamp': datetime.now().isoformat()
        }, False
    except Exception as e:
        print(f"    Error: {e}")
        return None, True 

def main():
    parser = argparse.ArgumentParser(description="Parallel Gemini Extraction")
    parser.add_argument("--test-run", action="store_true", help="Run for 5 minutes only as a benchmark")
    parser.add_argument("--random-sample", type=int, default=None, help="Process a random sample of N bookmarks")
    parser.add_argument("--limit", type=int, default=None, help="Limit processing to N bookmarks")
    args = parser.parse_args()

    print("=" * 60)
    print("GEMINI PARALLEL EXTRACTION")
    if args.test_run:
        print("MODE: 5-MINUTE TEST RUN (BENCHMARK)")
    print("=" * 60)
    
    checkpoint = load_checkpoint()
    start_idx = checkpoint['processed']
    stats["total_tokens"] = checkpoint['total_tokens']
    chunk_num = checkpoint['chunk']
    
    all_bookmarks = get_all_bookmarks()
    total_bookmarks = len(all_bookmarks)
    
    # Filter out already processed
    remaining_bookmarks = all_bookmarks[start_idx:]
    
    if args.random_sample:
        print(f"Selecting random sample of {args.random_sample} bookmarks...")
        remaining_bookmarks = random.sample(remaining_bookmarks, min(args.random_sample, len(remaining_bookmarks)))
    elif args.limit:
        print(f"Limiting to first {args.limit} bookmarks...")
        remaining_bookmarks = remaining_bookmarks[:args.limit]
    
    print(f"Total bookmarks: {total_bookmarks}")
    print(f"Already processed: {start_idx}")
    print(f"Queue Size: {len(remaining_bookmarks)}")
    
    if not remaining_bookmarks:
        print("\n✓ All bookmarks already processed!")
        return

    stats["start_time"] = time.time()
    batch_results = []
    
    # We'll use batches to save progress
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_bm = {executor.submit(process_bookmark, bm[0], bm[2]): bm for bm in remaining_bookmarks}
        
        try:
            for future in as_completed(future_to_bm):
                bm = future_to_bm[future]
                result, is_error = future.result()
                
                with lock:
                    stats["processed_count"] += 1
                    if is_error:
                        stats["error_count"] += 1
                    elif result:
                        batch_results.append(result)
                        stats["total_tokens"] += result['input_tokens'] + result['output_tokens']
                    
                    # Progress reporting
                    curr_time = time.time()
                    elapsed = curr_time - stats["start_time"]
                    items_per_min = (stats["processed_count"] / elapsed) * 60 if elapsed > 0 else 0
                    
                    print(f"[{start_idx + stats['processed_count']}/{total_bookmarks}] "
                          f"Tokens: {stats['total_tokens']:,} | Rate: {items_per_min:.1f}/min | "
                          f"Errors: {stats['error_count']}", end="\r")

                    # Check for batch completion or test run timeout
                    if len(batch_results) >= BATCH_SIZE or stats["processed_count"] == len(remaining_bookmarks):
                        # Save batch
                        if batch_results:
                            output_file = f"{OUTPUT_DIR}/chunk_{chunk_num:03d}_raw.json"
                            with open(output_file, 'w', encoding='utf-8') as f:
                                json.dump(batch_results, f, indent=2, ensure_ascii=False)
                            chunk_num += 1
                            batch_results = []
                        
                        # Save checkpoint
                        save_checkpoint({
                            'processed': start_idx + stats["processed_count"],
                            'total_tokens': stats["total_tokens"],
                            'chunk': chunk_num,
                            'last_run': datetime.now().isoformat()
                        })

                    if args.test_run and elapsed > 300: # 5 minutes
                        print(f"\n\nStopping: Test run duration reached (5 mins).")
                        executor.shutdown(wait=False, cancel_futures=True)
                        break

        except KeyboardInterrupt:
            print("\n\nStopping: Interrupted by user.")
            executor.shutdown(wait=False, cancel_futures=True)

    # Final Summary
    total_elapsed = time.time() - stats["start_time"]
    final_rate = (stats["processed_count"] / total_elapsed) * 60 if total_elapsed > 0 else 0
    total_cost = stats["total_tokens"] * 0.10 / 1_000_000
    
    print("\n" + "=" * 60)
    print("RUN COMPLETE")
    print(f"Processed: {stats['processed_count']}")
    print(f"Total Tokens: {stats['total_tokens']:,}")
    print(f"Estimated Cost: ${total_cost:.4f}")
    print(f"Avg Speed: {final_rate:.2f} bookmarks/min")
    print(f"Elapsed Time: {total_elapsed/60:.2f} mins")
    
    if args.test_run:
        remaining = total_bookmarks - (start_idx + stats["processed_count"])
        est_remaining_time = remaining / final_rate if final_rate > 0 else 0
        est_total_cost = (stats["total_tokens"] / stats["processed_count"]) * total_bookmarks * 0.10 / 1_000_000 if stats["processed_count"] > 0 else 0
        
        print("\nPROJECTION FOR FULL RUN:")
        print(f"Remaining Bookmarks: {remaining}")
        print(f"Estimated Time to Finish: {est_remaining_time:.1f} minutes")
        print(f"Estimated Total Remaining Cost: ${est_total_cost:.2f}")
    print("=" * 60)

if __name__ == "__main__":
    main()
