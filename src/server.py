# // project/server.py
from mcp.server.fastmcp import FastMCP
import lancedb
from sentence_transformers import SentenceTransformer
import os

# --- CONFIGURATION ---
DB_PATH = os.path.expanduser("~/Documents/rag_data/lancedb")
BOOKMARKS_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "bookmarks.txt")
TABLE_NAME = "knowledge_brain"

# 1. INITIALIZE SERVER
# "FastMCP" handles all the protocol handshake complexity for you
mcp = FastMCP("Bookmark Brain")

# 2. LOAD RESOURCES (Global Scope)
# 2. LOAD RESOURCES (Global Scope)
# We load these once when the server starts
model = SentenceTransformer('all-MiniLM-L6-v2')
db = lancedb.connect(DB_PATH)
tbl = db.open_table(TABLE_NAME)

# Load tags for the internal router
known_tags = set()
if os.path.exists(BOOKMARKS_FILE):
    with open(BOOKMARKS_FILE, 'r') as f:
        for line in f:
            parts = line.strip().split(" ")
            if len(parts) > 1: known_tags.update(parts[1:])

# Helper: Read raw file for source-of-truth
def get_raw_bookmarks():
    bookmarks = []
    if os.path.exists(BOOKMARKS_FILE):
        with open(BOOKMARKS_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.strip().split(" ")
                if len(parts) > 0:
                    bookmarks.append({
                        "url": parts[0],
                        "tags": parts[1:] if len(parts) > 1 else []
                    })
    return bookmarks

# --- TOOL 2: BROWSE ALL ---
@mcp.tool()
def browse_library(limit: int = 20, offset: int = 0) -> str:
    """
    List all bookmarks in the library with pagination.
    Use this to browse recently saved items or get a broad overview.
    Default limit is 20.
    """
    raw_data = get_raw_bookmarks()
    total_count = len(raw_data)
    
    # Slice the list
    end = min(offset + limit, total_count)
    page_items = raw_data[offset:end]
    
    output = f"Displaying items {offset+1} to {end} of {total_count}:\n\n"
    for item in page_items:
        tags_str = ", ".join(item['tags']) if item['tags'] else "(No tags)"
        output += f"- URL: {item['url']}\n  Tags: {tags_str}\n"
    
    if end < total_count:
        output += f"\nTo see more, use: browse_library(limit={limit}, offset={end})"
        
    return output

# --- TOOL 3: LIST TAGS ---
@mcp.tool()
def list_all_tags() -> str:
    """Return a summary of all unique tags and how often they appear."""
    raw_data = get_raw_bookmarks()
    tag_counts = {}
    
    for item in raw_data:
        for tag in item['tags']:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
            
    # Sort by frequency (descending)
    sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)
    
    output = "Tag Taxonomy (Count):\n"
    for tag, count in sorted_tags:
        output += f"- {tag}: {count}\n"
        
    return output

# 3. DEFINE THE TOOL
@mcp.tool()
def search_knowledge_base(query: str) -> str:
    """
    Search the user's saved local bookmarks and documents.
    Use this when the user asks about saved articles, 2026 predictions, or technical guides.
    """
    
    # --- ROUTER LOGIC (From Phase 3) ---
    
    # --- ROUTER LOGIC (From Phase 3) ---
    query_words = set(query.lower().replace("?", "").split())
    detected_tags = [t for t in known_tags if t in query_words]
    
    vec = model.encode(query)
    results = None
    mode = "Vector"

    # A. Try Filtered Search
    if detected_tags:
        tag = detected_tags[0]
        try:
            results = tbl.search(vec) \
                .where(f"array_contains(tags, '{tag}')") \
                .limit(5) \
                .to_pandas()
            if not results.empty:
                mode = f"Filtered ({tag})"
        except Exception as e:
            print(f"Filter Error: {e}")

    # B. Fallback to Pure Vector
    if results is None or results.empty:
        results = tbl.search(vec).limit(5).to_pandas()
        mode = "Vector (Fallback)"
    
    # C. Format Output for Claude
    # Claude needs a clear string to read
    output = f"Search Mode: {mode}\n\n"
    for i, row in results.iterrows():
        output += f"--- RESULT {i+1} ---\n"
        output += f"Title: {row['title']}\n"
        output += f"Source: {row['source']}\n"
        output += f"Tags: {row['tags']}\n"
        output += f"Content: {row['text']}\n\n"
        
    return output

if __name__ == "__main__":
    # This runs the server over Stdio (Standard Input/Output)
    # which is exactly what Claude Desktop expects.
    mcp.run()