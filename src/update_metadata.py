
import os
import glob
import json
import trafilatura
import lancedb
import pandas as pd
from tqdm import tqdm

# --- CONFIGURATION ---
DB_PATH = os.path.expanduser("~/Documents/rag_data/lancedb")
RAW_DATA_DIR = os.path.expanduser("~/Documents/rag_data/sources")
TABLE_NAME = "knowledge_brain"

def update_metadata():
    print("--- EFFICIENT METADATA UPDATE ---")
    
    # 1. Load Existing Data
    print(f"Loading table '{TABLE_NAME}' into memory...")
    db = lancedb.connect(DB_PATH)
    
    try:
        tbl = db.open_table(TABLE_NAME)
    except Exception as e:
        print(f"Table '{TABLE_NAME}' not found or error opening: {e}")
        return
        
    df = tbl.to_pandas()
    print(f"Loaded {len(df)} rows.")
    
    # 2. Scan Files for Dates
    print("Scanning source files for dates...")
    files = glob.glob(os.path.join(RAW_DATA_DIR, "**", "*.html"), recursive=True)
    
    # Create a map: Source URL -> Date
    # We use Source URL because that's what we have in the DB (df['source'])
    # But we need to link File -> URL first. 
    # Actually, simpler: df has 'file_path' (if we saved it? Let's check vectorise.py)
    # Checking vectorise.py... it saves 'file_path'.
    
    # Let's verify if 'file_path' is in the DF. 
    # If not, we have to map via source URL or just re-scan everything.
    # scan_dates.py showed we can get date from file.
    
    file_date_map = {}
    
    print(f"Parsing {len(files)} files (Metadata only)...")
    for file_path in tqdm(files):
        try:
            # Fast extraction of just metadata
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                html = f.read()
            
            extract = trafilatura.extract(
                html, 
                include_comments=False, 
                output_format='json', 
                with_metadata=True,
                only_with_metadata=True # FAST MODE
            )
            
            if extract:
                data = json.loads(extract)
                date = data.get('date')
                if date:
                    # Normalize absolute path for matching
                    abs_path = os.path.abspath(file_path)
                    file_date_map[abs_path] = date
                    
        except Exception:
            continue
            
    print(f"Found dates for {len(file_date_map)} files.")
    
    # 3. Merge into DataFrame
    print("Merging dates completely...")
    
    # Helper to lookup date by path
    def get_date(row):
        # Try exact match on file_path
        path = row.get('file_path')
        if path and pd.notna(path):
            return file_date_map.get(os.path.abspath(path))
        return None

    # Apply
    # Note: If 'date' column doesn't exist, this creates it.
    df['date'] = df.apply(get_date, axis=1)
    
    found_count = df['date'].notna().sum()
    print(f"Matched dates for {found_count} vectors.")
    
    # 4. Save Back
    print("Overwriting database with new schema...")
    # overwrite is safe here because we have the full data in 'df'
    db.create_table(TABLE_NAME, data=df, mode="overwrite")
    
    print("--- SUCCESS ---")
    print("Database updated. No re-embedding was required.")

if __name__ == "__main__":
    update_metadata()
