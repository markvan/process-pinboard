#!/usr/bin/env python3
import os
import json
import hashlib
import trafilatura
from dotenv import load_dotenv
from google import genai
from datetime import datetime

# Import prompt from main script (or redefine here if needed)
from extract_gemini_chunked import EXTRACTION_PROMPT, client

import glob

TARGET_URLS = [
    "https://www.theguardian.com/commentisfree/2024/apr/23/leaders-war-gaza-jeremy-corbyn",
    "http://www.jewishvoiceforlabour.org.uk/jvl/a-jvl-statement-on-the-current-attacks-on-jeremy-corbyn/",
    "http://www.independent.co.uk/voices/jeremy-corbyn-europe-lexit-brexit-a7890421.html",
    "https://www.opendemocracy.net/can-europe-make-it/jonas-fossli-gjers/jeremy-corbyn-mainstream-scandinavian-social-democrat",
    "http://freespeechonisrael.org.uk/labour-jews-chuka-umunna-stop-using-antisemitism-smears-corbyn/",
    "http://www.newstatesman.com/politics/elections/2015/12/ten-years-david-cameron-makes-case-jeremy-corbyn-better-anyone",
    "http://www.commondreams.org/views/2015/09/11/dont-believe-corbyn-bashers-economic-case-against-public-ownership-mostly-fantasy",
    "http://www.independent.co.uk/voices/comment/my-message-to-jeremy-corbyn-i-can-help-you-build-a-progressive-majority-10469934.html?icn=puff-7",
    "http://www.theguardian.com/commentisfree/2015/jun/17/corbyn-austerity-defeated-tories-no-mandate-opposition-beyond-parliament"
]

RAW_DATA_DIR = os.path.expanduser("~/Documents/rag_data/sources")
OUTPUT_FILE = "extraction_output/chunk_corbyn_refined.json"

def extract_text(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            html = f.read()
        extracted = trafilatura.extract(html, output_format='json', with_metadata=True)
        if extracted:
            data = json.loads(extracted)
            return data.get('text', ''), data.get('title', 'Untitled')
    except:
        pass
    return None, None

def main():
    # Pre-map available files
    all_files = glob.glob(os.path.join(RAW_DATA_DIR, "**", "*.html"), recursive=True)
    file_map = {os.path.basename(f).replace('.html', ''): f for f in all_files}
    
    results = []
    for url in TARGET_URLS:
        url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
        file_path = file_map.get(url_hash)
        
        if not file_path:
            # Try without trailing slash if found
            url_alt = url.strip('/')
            url_hash_alt = hashlib.md5(url_alt.encode('utf-8')).hexdigest()
            file_path = file_map.get(url_hash_alt)
            
        if not file_path:
            print(f"File not found for {url} ({url_hash})")
            continue
            
        print(f"Processing {url}...")
        text, title = extract_text(file_path)
        if not text:
            print("  No text found.")
            continue
            
        truncated = ' '.join(text.split()[:2500])
        prompt = EXTRACTION_PROMPT.format(title=title, text=truncated)
        
        try:
            response = client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt
            )
            
            results.append({
                'url': url,
                'title': title,
                'extraction': response.text,
                'timestamp': datetime.now().isoformat()
            })
            print("  ✓ Done")
        except Exception as e:
            print(f"  ❌ Error: {e}")

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(results)} results to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
