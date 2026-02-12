
import os
import glob
import json
import trafilatura
from collections import Counter

RAW_DATA_DIR = os.path.expanduser("~/Documents/rag_data/sources")
MAX_FILES = 100

def scan_dates():
    files = glob.glob(os.path.join(RAW_DATA_DIR, "**", "*.html"), recursive=True)
    print(f"Found {len(files)} files. Scanning first {MAX_FILES}...")
    
    date_formats = []
    found_count = 0
    
    for i, file_path in enumerate(files[:MAX_FILES]):
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                html_content = f.read()
            
            # Extract metdata using trafilatura (fast mode)
            extract = trafilatura.extract(
                html_content,
                include_comments=False,
                output_format='json',
                with_metadata=True,
                only_with_metadata=False
            )
            
            if extract:
                data = json.loads(extract)
                date_str = data.get('date')
                if date_str:
                    date_formats.append(date_str)
                    found_count += 1
                    print(f"[FOUND] {date_str} in {os.path.basename(file_path)}")
                else:
                    # Try fallback to 'fingerprint' or other fields just in case
                    pass
                    
        except Exception as e:
            pass

    print(f"\nScan Complete.")
    print(f"Dates found: {found_count}/{MAX_FILES}")
    
    # Simple analysis
    print("\nSample Dates:")
    for d in date_formats[:10]:
        print(f" - {d}")

if __name__ == "__main__":
    scan_dates()
